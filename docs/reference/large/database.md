# Database tuning

PostgreSQL settings, connections and upkeep for busy servers. The defaults suit most servers.

## Postgres settings

The stacks in this repo run stock `postgres:16-alpine` with no tuning. The settings below suit
a busy deployment. Run them as the database superuser (`POSTGRES_USER`, `beacon` in the shipped
compose files) in `psql`:

```bash
docker compose exec db psql -U beacon -d beacon
```

### Command line or `ALTER SYSTEM`

A setting passed on the Postgres command line (`postgres -c name=value`, in the `command:` of
the `db` service) wins over `ALTER SYSTEM`, and `ALTER SYSTEM` cannot change it. Check where
each setting comes from first:

```sql
SELECT name, setting, source FROM pg_settings WHERE name IN ('jit','wal_compression','max_wal_size','checkpoint_timeout','checkpoint_completion_target','bgwriter_lru_maxpages','bgwriter_lru_multiplier','bgwriter_delay','track_io_timing','session_preload_libraries','log_autovacuum_min_duration','log_lock_waits','log_temp_files','log_min_duration_statement');
```

For a row whose `source` is `command line`, change the value in the container command instead;
it takes effect at the next Postgres restart. The shipped compose files set no command, so
there everything comes from `ALTER SYSTEM` or the defaults.

### Settings that apply on reload

These take effect without a restart. Two checks first:

- `docker compose exec db pg_test_timing` must report a per-loop time under 100 ns. If it is
  higher, skip `track_io_timing`; timing every read would cost more than it tells you.
- `LOAD 'auto_explain';` must succeed in `psql`. If it fails, do not set
  `session_preload_libraries`: a library that cannot load there breaks every new connection,
  Beacon's included.

Then:

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;      -- track=top, max=5000 are already the defaults
ALTER SYSTEM SET jit = off;
ALTER SYSTEM SET max_wal_size = '16GB';
ALTER SYSTEM SET checkpoint_timeout = '30min';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET bgwriter_lru_maxpages = 1000;
ALTER SYSTEM SET bgwriter_lru_multiplier = 4;
ALTER SYSTEM SET bgwriter_delay = '100ms';
ALTER SYSTEM SET log_autovacuum_min_duration = '60s';
ALTER SYSTEM SET log_lock_waits = on;
ALTER SYSTEM SET log_temp_files = '64MB';
ALTER SYSTEM SET log_min_duration_statement = '5s';
ALTER SYSTEM SET wal_compression = 'zstd';               -- only if its source is not 'command line'
LOAD 'auto_explain';                                     -- must succeed first: a bad name breaks every new connection
ALTER SYSTEM SET session_preload_libraries = 'auto_explain';
ALTER SYSTEM SET auto_explain.log_min_duration = '2s';
ALTER SYSTEM SET auto_explain.log_format = 'json';
ALTER SYSTEM SET auto_explain.log_analyze = off;
ALTER SYSTEM SET track_io_timing = on;                   -- only after pg_test_timing in the container shows < 100 ns
SELECT pg_reload_conf();
DROP INDEX CONCURRENTLY idx_known_routes_iata_last_seen;
```

Notes:

- `max_wal_size = '16GB'` lets WAL grow that far between checkpoints. Make sure the volume
  under `data/postgres/` has the room, or pick a smaller value on a small host.
- `pg_stat_statements` only collects once it is in `shared_preload_libraries`, which needs a
  restart. If it is not there yet, add it at the restart in the next section. Beacon's
  migration 010 creates the extension itself where it can; see
  [Statement statistics](#statement-statistics).
- `DROP INDEX CONCURRENTLY` cannot run inside a transaction block; run it on its own in
  autocommit mode, as `psql` does by default. It takes a brief `SHARE UPDATE EXCLUSIVE` lock
  and waits for older transactions, so run the
  [pre-deploy check](deploying.md#before-deploying-a-release) first. It frees about
  10 GB on a large deployment. Leave `idx_packets_payload_type` and `idx_packets_route_type`
  alone; packet queries still use them.

Verify:

```sql
SELECT name, setting, source, pending_restart FROM pg_settings WHERE name IN ('jit','wal_compression','max_wal_size','checkpoint_timeout','checkpoint_completion_target','bgwriter_lru_maxpages','bgwriter_lru_multiplier','bgwriter_delay','track_io_timing','session_preload_libraries','log_autovacuum_min_duration','log_lock_waits','log_temp_files','log_min_duration_statement');
SELECT to_regclass('idx_known_routes_iata_last_seen');  -- NULL once the index is gone
```

`pending_restart` must be false on every row. Open a new `psql` session and run
`SHOW session_preload_libraries;`; it should connect and show `auto_explain`. Statements over
2 s then appear in `docker compose logs db` with their plans as JSON.

Rollback: `ALTER SYSTEM RESET <name>;` for each setting, then `SELECT pg_reload_conf();`. If
new connections fail after the `session_preload_libraries` change, reset that one first from a
session that is still open. The dropped index had no readers; if you ever want it back, build
it with `CREATE INDEX CONCURRENTLY idx_known_routes_iata_last_seen ON known_routes (iata, last_seen DESC);`.

### Settings that need a restart

Raise the freeze ages, so autovacuum starts its anti-wraparound passes later and less often:

```sql
ALTER SYSTEM SET autovacuum_freeze_max_age = 400000000;
ALTER SYSTEM SET vacuum_freeze_table_age = 300000000;
```

`autovacuum_freeze_max_age` only changes at a restart, so restart Postgres off-peak. It takes
about 10 seconds; expect a short ingest catch-up after it.

At the same restart, apply anything from the reload step whose source is `command line`, for
example `wal_compression=zstd`, and `shared_preload_libraries=pg_stat_statements` if that is
not loaded yet. Put them in the `db` service's command:

```yaml
  db:
    image: postgres:16-alpine
    command: ["postgres", "-c", "wal_compression=zstd"]
```

If the service already has a `command:`, edit its `-c` values rather than adding a second one.
Then `docker compose up -d db` if you changed the command, or `docker compose restart db` if
you only ran the `ALTER SYSTEM` lines.

Verify:

```sql
SHOW autovacuum_freeze_max_age;
SHOW wal_compression;
SELECT max(age(datfrozenxid)) FROM pg_database;
```

Rollback: `ALTER SYSTEM RESET autovacuum_freeze_max_age; ALTER SYSTEM RESET vacuum_freeze_table_age;`,
put the old command back, and restart again.

## Database pools and connections

Beacon opens a separate connection pool per workload, sized by `database.api_plan_layout`
(see [Database and read model settings](settings.md#database-pools-and-cost-guards)). Each pool sets its own
session settings and an `application_name`, so `pg_stat_activity` shows which one a
connection belongs to:

| Pool | `application_name` | Size | Session settings |
|---|---|---:|---|
| `api_legacy` | `beacon-api_legacy` | 8, `single` only | Server defaults. The rollback layout's only API pool. |
| `api_custom` | `beacon-api_custom` | 8 (7 under `split`) | `plan_cache_mode=force_custom_plan`, `jit=off`, `max_parallel_workers_per_gather=0`, `statement_timeout=35s`, `idle_in_transaction_session_timeout=30s` |
| `api_cached` | `beacon-api_cached` | 5, `split` only | As `api_custom`, with `plan_cache_mode=force_generic_plan` |
| `ingest` | `beacon-ingest` | 6, or one per CPU above 6 | `plan_cache_mode=auto`, `jit=off`, no statement timeout: an ingest write waits out a lock rather than drop a packet |
| `maint` | `beacon-maint` | 4 | `plan_cache_mode=force_custom_plan`, `jit=off`, `max_parallel_workers_per_gather=0`. Background jobs, importers, backups and admin queries. |

The `single` layout opens only `api_legacy`, `ingest` and `maint`; the other layouts never open
`api_legacy`.

- **Headroom.** `SHOW max_connections;` must leave room for the total (18 by default on up to
  6 CPUs) plus every other client: `psql` sessions, backups, monitoring. If your deploy starts
  the new server before the old one stops, count both.
- **Checking.** Parallel workers carry their leader's `application_name`, so count client
    backends only:

    ```sql
    SELECT application_name, count(*) FROM pg_stat_activity
    WHERE application_name LIKE 'beacon-%' AND backend_type = 'client backend' GROUP BY 1;
    ```

    No pool should go above its size, `beacon-api_cached` should be absent under `custom_all`,
    and `beacon-api_legacy` absent except under `single`.

- **`pool_max_conns`.** A `pool_max_conns` in `POSTGRES_DSN` is overridden by the pool sizes;
  the server logs that at startup.
- **PgBouncer.** The session settings are sent as startup parameters. Behind PgBouncer,
  `ignore_startup_parameters` must list `plan_cache_mode`, `jit`, `statement_timeout`,
  `idle_in_transaction_session_timeout` and `max_parallel_workers_per_gather`, or connections
  are refused. PgBouncer then drops them, so the pools run on the server defaults; connect
  Beacon to Postgres directly where you can.
- **Background jobs** share the 4 `maint` connections without parallel plans, so a job may
  take a little longer than before. `beacon_job_duration_seconds` shows it.

### Small hosts

Each hourly analytics rollup sets `work_mem` to 256 MB for its own transaction, and Postgres
may use that much for every sort or hash step in it. On a host with little memory, watch the
`db` container's memory while rollups run (about 95 minutes past each hour).

## Statement statistics

`GET /api/v1/admin/db/statements` sums `pg_stat_statements` by statement name (format in the
[API contract](../api-contract.md#admin)). It needs the extension created and preloaded:

- **Created.** Migration `010_pg_stat_statements.sql` creates the extension when the server
  offers it and the database role may. If not, it logs a notice and is still recorded, so
  startup never fails over it. The shipped stacks connect as the superuser, so it is created.
  Otherwise run `CREATE EXTENSION pg_stat_statements;` as a superuser.
- **Preloaded.** It only collects once `shared_preload_libraries` includes it, which needs a
    Postgres restart. Add it to the `db` service's command at the next restart (see
    [Settings that need a restart](#settings-that-need-a-restart)), keeping any `-c` values
    already there:

    ```yaml
      db:
        command: ["postgres", "-c", "shared_preload_libraries=pg_stat_statements"]
    ```

Until both are true the endpoint returns `503`. Check with `SHOW shared_preload_libraries;`
and a request to the endpoint with the admin key.

Planning time (`plan_ms`) is only recorded while `pg_stat_statements.track_planning` is on. It
adds overhead, so turn it on for one day to measure, then off again; both apply on reload:

```sql
ALTER SYSTEM SET pg_stat_statements.track_planning = on;
SELECT pg_reload_conf();
-- a day later
ALTER SYSTEM RESET pg_stat_statements.track_planning;
SELECT pg_reload_conf();
```

API statements are planned on every call, so summed `plan_ms` should stay a small fraction of
summed `exec_ms`, under about 7%.

## Enforcing a guard family

Every guard family only observes until you enforce it (see
[Database and read model settings](settings.md#database-pools-and-cost-guards)). Observe for 7 days with
metrics on, then enforce a family only when all three hold for it over those 7 days. With
`routes` as the example (Prometheus needs at least 7 days of retention):

1. No would-refuse from any guard. Every series must be 0:

    ```promql
    sum by (guard) (increase(beacon_guard_would_refuse_total{family="routes"}[7d]))
    ```

2. The p99 database time of each class is at most a quarter of its limit: entity 1.25 s, list
    2.5 s, aggregation 7.5 s.

    ```promql
    histogram_quantile(0.99, sum by (le, class) (rate(beacon_guard_db_seconds_bucket{family="routes"}[7d])))
    ```

3. No request used more than half its limit. Histograms have no exact maximum, so check that
    no request landed above the bucket at or under half the limit: `le="2.5"` for entity,
    `le="5"` for list, `le="10"` for aggregation (stricter than 15 s, which has no bucket). Each
    must be 0:

    ```promql
    sum(increase(beacon_guard_db_seconds_count{family="routes",class="list"}[7d]))
      - sum(increase(beacon_guard_db_seconds_bucket{family="routes",class="list",le="5"}[7d]))
    ```

Then enforce it at runtime, listing every family that should enforce (the list replaces the
current one):

```bash
curl -s -X PUT https://<your-domain>/api/v1/admin/config \
  -H "Authorization: Bearer $BEACON_API_KEY" -H 'Content-Type: application/json' \
  -d '{"guards":{"enforce":["other","routes"]}}'
```

The response's `config.guards.enforce` shows the new list. Add the same list to
`guards.enforce` in `config.yaml`, or the next restart goes back to the old one. To stop
enforcing, `PUT` the list without that family (`[]` for none). `beacon_guard_refused_total`
then counts real refusals.

While a family is enforced, each of its requests that reaches the database (cache hits don't)
is held to three limits:

- **Per client.** One client IP has at most 4 such requests in the database at once. A fifth
  waits up to 5 s for a slot, then gets `429` `rate_limited` with `Retry-After: 1`.
- **Connection.** A statement waits at most 5 s for a pooled connection, then the request gets
  `503` `service_unavailable` with `Retry-After: 2`.
- **Database time.** The request's statements are cancelled once 5 s (entity), 10 s (list) or
  30 s (aggregation) have passed since its first statement began, and the request gets `503`
  `deadline_exceeded` with `Retry-After: 5`.

A family that is not enforced runs every request to the end and only counts, in
`beacon_guard_would_refuse_total`, the ones that would have been refused. The per-client
database time budget never refuses, enforced or not.

There are eight families, and each public `/api/v1` request belongs to exactly one:

| Family | Requests |
|---|---|
| `routes` | `/routes`, `/routes/cross`, `/routes/search`, a route's observations |
| `channel_messages` | `/messages`, `/messages/backfill`, `/channels/{id}/messages` |
| `packets_global` | `/packets` with no region and no `since` or `until`; `/packets/backfill` with no region |
| `packets_region` | `/packets` with a region (`iatas`, `iata`, `region` or `regionId`) and no `since` or `until`; `/packets/backfill` with a region |
| `packets_window` | `/packets` with `since` or `until`, with or without a region |
| `packet_detail` | `/packets/{hash}` |
| `stats` | `/stats/*` |
| `other` | everything else |

The class of each request is in the [API contract](../api-contract.md#cost-guards). Every family
can be enforced: the server accepts any of the eight names, and every statement of a guarded
request goes through the guards, the channel message pages included. None is enforced by
default, and the server does not mark any family as unsafe to enforce. The three checks above
are what decide it for your deployment, family by family. Under
`database.api_plan_layout: single` nothing is enforced, whatever the list says.

## Index health

Once an hour the server records each index's size (`beacon_index_bytes`) and its bytes per
row against a baseline (`beacon_index_bloat_ratio`). The baseline is taken the first time the
server sees the index and again whenever it is rebuilt, so the ratio is growth since the last
rebuild, not absolute bloat: 1 means as compact as then, 4 means four times the bytes per
row. An index that has never been analyzed has no ratio.

The four `packet_sites` indexes are never built fresh on a full table, so their first-seen size
would make a poor baseline. They start from the bytes per row of a fresh build instead, once
the table holds 100,000 rows; below that they have no ratio. A rebuild of one of them
re-baselines it from its measured size, as for any index.

The first run, and then one run a week, also logs `indexes with no scans since the last
statistics reset` with each unused non-unique index and its size. An index that stays on that
list for weeks is a candidate to drop; check that no rare job reads it first.

When `BeaconKeysetBloat` fires, rebuild that index as in
[Rebuilding the route keyset indexes](#rebuilding-the-route-keyset-indexes). The rebuild resets
its baseline, and the ratio drops back to about 1 on the next hourly run.

## Rebuilding the route keyset indexes

`/routes` paging and route retention read two indexes on `known_routes`,
`idx_known_routes_keyset` and `idx_known_routes_iata_keyset`. Steady deletes and upserts leave
them bloated, so rebuild them every 7 to 14 days, and once after upgrading to the release that
drops the unused route indexes (`idx_known_routes_last_seen`, `idx_known_routes_hop_count`
and `idx_known_routes_reconfirm`).

Rebuild one index at a time, off-peak. Each rebuild writes a full new copy before it drops
the old one, so check first that the volume under `data/postgres/` has more than twice the
index's size free:

```sql
SELECT pg_size_pretty(pg_relation_size('idx_known_routes_keyset')),
       pg_size_pretty(pg_relation_size('idx_known_routes_iata_keyset'));
```

```bash
df -h data/postgres
```

Then run the [pre-deploy check](deploying.md#before-deploying-a-release) and, in autocommit mode:

```sql
REINDEX INDEX CONCURRENTLY idx_known_routes_keyset;
```

When it has finished, check the disk again and run:

```sql
REINDEX INDEX CONCURRENTLY idx_known_routes_iata_keyset;
```

Reads and writes carry on during the rebuild. If one is interrupted (cancelled, connection
lost, server restarted), it leaves an invalid copy named after the index with a `_ccnew`
suffix. The original index is still in place and still used. Find the leftover and drop it
before trying again:

```sql
SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;
DROP INDEX CONCURRENTLY IF EXISTS idx_known_routes_keyset_ccnew;       -- or idx_known_routes_iata_keyset_ccnew
```

## Lookup-table indexes and the route stamp column

Migrations `047` to `052` drop six indexes that no statement's plan reads; every lookup they
served goes through a primary key or a table of a few hundred rows:

| Index | Table | Why it goes | Rebuild (seconds) |
|---|---|---|---|
| `idx_channel_iatas_iata` | `channel_iatas` | nothing looks up channel sites by IATA | `CREATE INDEX CONCURRENTLY idx_channel_iatas_iata ON channel_iatas USING btree (iata);` |
| `idx_node_neighbors_node` | `node_neighbors` | the primary key `(node_id, neighbor_id, iata)` serves every lookup by node | `CREATE INDEX CONCURRENTLY idx_node_neighbors_node ON node_neighbors USING btree (node_id, iata);` |
| `idx_transport_scopes_fingerprint` | `transport_scopes` | scopes are loaded whole | `CREATE INDEX CONCURRENTLY idx_transport_scopes_fingerprint ON transport_scopes USING btree (key_fingerprint);` |
| `idx_meshmapper_channel_members_fingerprint` | `meshmapper_channel_members` | channel pages read members by IATA through the primary key | `CREATE INDEX CONCURRENTLY idx_meshmapper_channel_members_fingerprint ON meshmapper_channel_members USING btree (key_fingerprint);` |
| `idx_region_iatas_iata` | `region_iatas` | regions are read by id; the IATA lookup reads a tiny table | `CREATE INDEX CONCURRENTLY idx_region_iatas_iata ON region_iatas USING btree (iata);` |
| `idx_trace_tags_first_heard` | `trace_tags` | trace pages walk the keyset index | `CREATE INDEX CONCURRENTLY idx_trace_tags_first_heard ON trace_tags USING btree (first_heard_at);` |

`idx_analytics_scope_sets_scope` stays: `/scopes/{name}` reads it twice, and without it a rare
scope's lookup becomes two full scans of the scope rollup table.

No older image needs the six indexes for its plans; rebuilding them after a rollback is
optional.

Migration `053` drops `known_routes.last_reconfirmed_at`. No statement reads it: route
reconfirm stopped stamping it and its index went in earlier releases. The old values
are gone for good (no client ever saw them). Every older image needs the column back before it
starts, because its route evidence statement lists it and 2.0.7's reconfirm writes it:

```sql
ALTER TABLE known_routes ADD COLUMN last_reconfirmed_at timestamp with time zone DEFAULT now() NOT NULL;
```

This is a catalog change, not a rewrite (8 ms on a 10.5-million-row copy), and takes an
`ACCESS EXCLUSIVE` lock on `known_routes` for that long. Every route reads the time of the
`ALTER`; 2.0.7 then walks routes in arbitrary order on its first reconfirm cycle, which changes
nothing it deletes. To roll forward again, the new image's migration `053` is already recorded,
so drop the column by hand with `ALTER TABLE known_routes DROP COLUMN last_reconfirmed_at;`, or
delete the `053_drop_known_routes_last_reconfirmed_at.sql` row from `schema_migrations` so the
migration runs again.

## Sequence headroom

`beacon_db_sequence_used_ratio{sequence}` is, for every sequence in Beacon's schema, the share
of its usable values already handed out: 0 when unused, 1 when exhausted. The usable range ends
at the sequence's own maximum or at its column's type limit, whichever is lower, so an
`integer` column on a `bigint` sequence counts against 2,147,483,647. A descending sequence
counts from its top. A `CYCLE` sequence wraps to its start instead of running out, so it is
reported by position with `cycle="true"`, and the example rules leave it out; Beacon creates
none.

On a large deployment `channels_id_seq` read about 0.02 and every `bigint` sequence about 0.
The `BeaconSequenceRunsOutIn90Days` rule in [Example alert rules](monitoring.md#example-alert-rules) warns
when one is being used up fast. An `integer` sequence
nearing 1 needs its column changed to `bigint`, a table rewrite to plan off-peak.

After deploying, check that `channels_id_seq` stays flat over an hour:
`delta(beacon_db_sequence_used_ratio{sequence="channels_id_seq"}[1h])` near 0.

## Rolling back the pool layout

If the new pools or plans misbehave, set this and restart the server:

```yaml
database:
  api_plan_layout: single
```

It puts every API statement, the slow ones included, on one pool (`api_legacy`, 8 connections,
the server's own settings, no statement limit) and makes every guard family observe, whatever
`guards.enforce` says. The alternative is the previous server
image. It ignores migration 010; the `pg_stat_statements` extension stays installed and
harmless.
