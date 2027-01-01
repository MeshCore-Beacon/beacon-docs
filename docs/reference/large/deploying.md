# Deploying a release

Checks and optional preparation for a server release, for large databases in particular. On a small
server, [back up](../server/running.md#backing-up) and run the first check. The server does the rest
when it starts.

## Before deploying a release

Migrations run when the server starts, and some need a lock on a busy table. Check two things
in `psql` before you pull a new image:

```bash
docker compose exec db psql -U beacon -d beacon
```

```sql
-- No transaction older than five minutes. This must return no rows.
SELECT pid, now()-xact_start, state, left(query,80) FROM pg_stat_activity WHERE xact_start < now() - interval '5 minutes';

-- No anti-wraparound autovacuum on the tables the release touches.
SELECT pid, now()-xact_start, query FROM pg_stat_activity WHERE query LIKE 'autovacuum:%to prevent wraparound%';
```

A long transaction holds back the locks a migration waits for. An anti-wraparound autovacuum
does not give way to a lock request the way an ordinary autovacuum does, so a migration on
that table waits until the vacuum ends. Let either finish, or end a stuck client session with
`SELECT pg_cancel_backend(<pid>);`, then deploy.

If you run the [daily plan check](plan-checks.md#turning-on-the-daily-check), also confirm its report is clean
before and after the deploy. Maintainers run the plan checks before every server release; see
[Before a release](plan-checks.md#before-a-release).

For [2.3.5](../versions/2.3.md#upgrading-to-235-from-234), consider building the first-hop index
before the upgrade. Migrations `062` to `097` (through 2.3.4, with no `088`) need no pre-build.
Of those, `086` builds an index on a large existing table, `packets`. See
[Upgrading to 2.3.0](../versions/2.3.md#upgrading-to-230-from-220). The notes on migrations `004`
through `061` apply only if you are upgrading from 2.0.x.

### Pre-building the first-hop index

Migration `099` scans `packet_observations` to build the index used for repeater reach. To
shorten the startup pause on a large server, run the checks above and build the index off-peak
on 2.3.4. Use `psql` as the table owner. Run the following statement on its own in autocommit
mode. It allows writes during the build but adds disk and CPU load.

```sql
CREATE INDEX CONCURRENTLY idx_observations_first_hop ON packet_observations
  (date_bin('1 hour', heard_at, TIMESTAMPTZ '2000-01-01 00:00:00+00'), substring(path_bytes from 1 for hash_size))
  WHERE hop_count >= 1 AND path_bytes IS NOT NULL AND payload_type IS DISTINCT FROM 9;
```

Check that the result is `t | t` before upgrading.

```sql
SELECT indisvalid, indisready FROM pg_index
WHERE indexrelid = 'idx_observations_first_hop'::regclass;
```

Use the exact name and definition above. The migration accepts a valid index by name alone.
If the build was interrupted and left an invalid index, the server drops and rebuilds it at
startup. Leave the migration record to the server.

### How startup migrations wait for locks

Each migration statement runs with `lock_timeout = 30s`. When a statement times out on a lock,
the server logs a `migration lock wait timed out` warning listing the sessions that blocked it
(pid, state, `xact_start` and the first 200 characters of the query), waits, and tries the
file again: three attempts in all, 10 s after the first and 20 s after the second. A file
still blocked after about two minutes stops startup with `migrations failed`, the server exits
with status 1, and Docker restarts it (`restart: unless-stopped`), which starts the same check
again. A restart loop with these warnings means a session in the blocker list is holding the
lock; deal with it and the next start goes through.

Retrying is safe. A file without `CONCURRENTLY` runs in one transaction and rolls back whole.
An interrupted `CREATE INDEX CONCURRENTLY` leaves an invalid index, which the server drops and
rebuilds on the next attempt. An interrupted `DROP INDEX CONCURRENTLY` is finished by the
`IF EXISTS` drop on the next attempt.

Migration `004_drop_known_routes_iata_last_seen.sql` drops `idx_known_routes_iata_last_seen`,
which no query reads and which can reach about 10 GB on a large deployment. If you already
dropped it by hand (see below), the migration does nothing.

Migrations `011` to `024` (the small-table release) are one statement per file: one small
`CREATE INDEX CONCURRENTLY` on `node_iatas`, eleven small index drops on `node_iatas`, `nodes`,
`observers` and `channels`, one rename, and `fillfactor = 50` on `observers` and `channels`.
Together they take seconds at boot. Each drop needs a brief lock on its table, so run the
check above first and don't start an external `pg_dump` or a long transaction against those
four tables during the upgrade; a blocked drop stops startup after about two minutes as
described above, and the next start resumes where it stopped. Afterwards, compact the two
tables once; see [Compacting observers and channels](#after-upgrading-compacting-observers-and-channels).

Migration `058` sets `fillfactor = 50` on `nodes`. It only changes the table's settings (no
rewrite, a lock that does not block reads or writes), and applies to pages written from then on;
the same compaction section covers `nodes`.

Migration `060` widens `nodes.device_clock_drift_seconds` to `bigint`. Before it, a device clock
more than about 68 years ahead wrapped to a large negative drift. It rewrites `nodes` once under
an `ACCESS EXCLUSIVE` lock at startup: about 0.1 s for 70,000 nodes, so no pre-build is needed.
A read-only server already connected to the same database may log one error per cached statement
that reads `nodes` while the column changes type; it recovers by itself. Rolling back past `060`
needs one `UPDATE` first; see [Rolling back from 2.1](../versions/2.1.md#rolling-back-from-21).

Migrations `025` to `033` (2.1.0) change `packets`:

- `025` and `027` add the checks `packets_payload_type_domain` (`payload_type` 0 to 15) and
  `packets_route_type_domain` (`route_type` 0 to 3) without checking existing rows. Each needs
  a brief lock on `packets`.
- `026` and `028` validate them. Each scans `packets`; writes continue meanwhile.
- `029` to `032` build four indexes with `CREATE INDEX CONCURRENTLY`; see
  [Pre-building the packets indexes](#pre-building-the-packets-indexes).
- `033` creates the statistics object `packets_heard_inverted_stat` and runs `ANALYZE packets`.

Ingest only stores types decoded from the packet header, which always fit, so only rows
changed by hand can fail the checks. Before upgrading, confirm none exist; when none do, this
reads the whole table, so run it off-peak:

```sql
SELECT EXISTS (SELECT 1 FROM packets WHERE payload_type NOT BETWEEN 0 AND 15 OR route_type NOT BETWEEN 0 AND 3);
```

It must return `f`. Otherwise `026` or `028` fails and stops startup on every attempt; fix or
delete those rows first.

Migration `034_observations_adverts.sql` builds the partial index `idx_observations_adverts` on
`packet_observations` with `CREATE INDEX CONCURRENTLY`; see
[Pre-building the observer adverts index](#pre-building-the-observer-adverts-index). The same
release starts a background job that fills in missing observation payload types; see
[After upgrading: observation payload types](#after-upgrading-observation-payload-types).

Migrations `035` to `041` add the channel message read model; see
[Read models: channel messages by site](read-models.md#read-models-channel-messages-by-site).

- `035` creates the table `channel_message_iatas`.
- `036` to `040` build its five indexes with `CREATE INDEX CONCURRENTLY` on the empty table,
  which is instant.
- `041` builds `idx_channel_messages_channel_id` on `channel_messages` with
  `CREATE INDEX CONCURRENTLY`. `channel_messages` is small (about 200,000 rows on a large
  deployment), so it takes well under a second and needs no pre-build.

To pre-build `041` anyway, run the pre-deploy check above, then this text exactly, on its own
in autocommit mode:

```sql
CREATE INDEX CONCURRENTLY idx_channel_messages_channel_id ON channel_messages USING btree (channel_id, id DESC);
SELECT indisvalid AND indisready FROM pg_index WHERE indexrelid = 'idx_channel_messages_channel_id'::regclass;
```

The second statement must print `t`. The migration then records the existing valid index
instead of building it again. After the deploy, check every new index:

```sql
SELECT c.relname, i.indisvalid AND i.indisready FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid
WHERE c.relname IN ('channel_message_iatas_pkey', 'idx_cmi_channel_site', 'idx_cmi_site', 'idx_cmi_channel_site_scope',
                    'idx_cmi_channel_scope', 'idx_cmi_scope', 'idx_channel_messages_channel_id');
```

It must return 7 rows, all `t`.

Migrations `042` to `045` add the region packet read model; see
[Read models: packets by site](read-models.md#read-models-packets-by-site).

- `042` creates the table `packet_sites`. Its foreign key to `packets` takes a brief lock on
  `packets`, so run the pre-deploy check above first.
- `043` to `045` build `idx_packet_sites_site`, `idx_packet_sites_site_type` and
  `idx_packet_sites_site_scope` with `CREATE INDEX CONCURRENTLY` on the empty table, which
  takes seconds. No pre-build is needed.

After the deploy, check the table's seven indexes (four from `042` to `045`, three from `054`,
`055` and `059` below):

```sql
SELECT c.relname, i.indisvalid AND i.indisready AS ok
FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid
WHERE i.indrelid = 'packet_sites'::regclass ORDER BY 1;
```

It must return 7 rows, all `ok = t`.

Migrations `047` to `053` finish the cleanup; see
[Lookup-table indexes and the route stamp column](database.md#lookup-table-indexes-and-the-route-stamp-column).

- `047` to `052` drop six cold indexes on small lookup tables with
  `DROP INDEX CONCURRENTLY IF EXISTS`: milliseconds each, plus any wait for a lock.
- `053` drops the column `known_routes.last_reconfirmed_at` in a transaction. It is a catalog
  change, not a rewrite (179 ms on a 10.5-million-row copy), but it takes an `ACCESS EXCLUSIVE`
  lock on `known_routes`, so run the pre-deploy check above, and make sure no `pg_dump` is
  running: the drop waits for it. While it waits (up to 30 s, three attempts), every other
  session's reads of `known_routes`, read-only servers' included, queue behind it. The
  column's space (about 8 bytes a route, some 80 MB on 10.5 million routes) is reclaimed only
  when the table is next rewritten (`VACUUM FULL` or `pg_repack`); new and updated rows no longer
  carry it. **It is a one-way door for older images**; see
  [Update Beacon](../../admin/maintain/update.md).

### Indexes for deep region and message pages (`054` to `057`, `059`)

Migrations `054` to `057` and `059` add five indexes for region and message pages that reach far
back or filter sparsely; see [Deep region and message pages](read-models.md#deep-region-and-message-pages).
Each is one `CREATE INDEX CONCURRENTLY`:

- `054` `idx_packet_sites_late` and `055` `idx_packet_sites_early` on `packet_sites`: partial
  indexes on the rows heard at a site more than 30 minutes after, or before, their packet's
  first hearing (about 0.8 % of the rows, 4 MB on a large deployment; the second stays about
  empty).
- `056` `idx_cmi_site_scope` on `channel_message_iatas` (6 MB on a large deployment).
- `057` `idx_channel_messages_sent` on `channel_messages` (4 MB on a large deployment).
- `059` `idx_packet_sites_site_scope_type` on `packet_sites`: one range per site, scope and type
  pair, on the scoped rows (61 MB on a large deployment).

Upgrading from 2.0.x, `054` to `056` and `059` build on tables the same startup created and
filled nothing into yet, so they are instant, and `057` reads `channel_messages` (about 200,000
rows on a large deployment) in well under a second. No pre-build is needed. To pre-build them anyway, run
the pre-deploy check above, then each statement on its own in autocommit mode, exactly as written
(`054`, `055` and `059` only where `packet_sites` exists, `056` only where
`channel_message_iatas` exists):

```sql
CREATE INDEX CONCURRENTLY idx_packet_sites_late ON packet_sites USING btree (iata, site_heard_at DESC, packet_hash DESC) INCLUDE (first_heard_at, payload_type, route_type, scope_id) WHERE ((site_heard_at - first_heard_at) > '00:30:00'::interval);
CREATE INDEX CONCURRENTLY idx_packet_sites_early ON packet_sites USING btree (iata, first_heard_at) INCLUDE (site_heard_at, packet_hash, payload_type, route_type, scope_id) WHERE ((first_heard_at - site_heard_at) > '00:30:00'::interval);
CREATE INDEX CONCURRENTLY idx_cmi_site_scope ON channel_message_iatas USING btree (iata, scope_id, message_id DESC) WHERE (scope_id IS NOT NULL);
CREATE INDEX CONCURRENTLY idx_channel_messages_sent ON channel_messages USING btree (sent_at);
CREATE INDEX CONCURRENTLY idx_packet_sites_site_scope_type ON packet_sites USING btree (iata, scope_id, payload_type, route_type, site_heard_at DESC, packet_hash DESC) INCLUDE (first_heard_at) WHERE (scope_id IS NOT NULL);
SELECT c.relname, i.indisvalid AND i.indisready FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid
WHERE c.relname IN ('idx_packet_sites_late', 'idx_packet_sites_early', 'idx_cmi_site_scope', 'idx_channel_messages_sent',
                    'idx_packet_sites_site_scope_type');
```

Every row of the last statement must read `t`. When the server finds a valid index with one of
these names, it records that migration as applied without building anything.

### Pre-building the route hop index

Migration `006_known_routes_hop_iata.sql` builds `idx_known_routes_hop_iata`, which `/routes`
uses when a request filters by `hopCount`. The server builds it with `CREATE INDEX
CONCURRENTLY` during startup and does not serve the API until it finishes. On a large
`known_routes` table (tens of millions of rows) that takes 10 to 25 minutes and needs 0.2 to
0.4 GB of disk. To keep that out of the upgrade, build it yourself off-peak before deploying,
in `psql` as above:

```sql
CREATE INDEX CONCURRENTLY idx_known_routes_hop_iata ON known_routes (hop_count, iata);
SELECT indisvalid, indisready FROM pg_index WHERE indexrelid = 'idx_known_routes_hop_iata'::regclass;
```

Run the `CREATE` on its own in autocommit mode, not inside a transaction block. The check must
return `t | t`. Anything else means the build was interrupted and left an invalid index; drop
it and build again:

```sql
DROP INDEX CONCURRENTLY idx_known_routes_hop_iata;
CREATE INDEX CONCURRENTLY idx_known_routes_hop_iata ON known_routes (hop_count, iata);
```

When the server starts and finds a valid index with that name, it records the migration as
applied without building anything. If you skip this step, the migration still works; startup
just takes longer. Run the pre-deploy check above before either.

### Pre-building the packets indexes

Migrations `029` to `032` build four indexes on `packets` with `CREATE INDEX CONCURRENTLY`
while the API and ingest wait. On a small database that is seconds. On a large one, build them
yourself off-peak before deploying, in `psql` as above, each statement on its own in
autocommit mode. Use exactly these names and definitions:

```sql
CREATE INDEX CONCURRENTLY idx_packets_last_heard_hash ON packets USING btree (last_heard_at DESC, packet_hash DESC);
CREATE INDEX CONCURRENTLY idx_packets_type_last_heard ON packets USING btree (payload_type, route_type, last_heard_at DESC, packet_hash DESC);
CREATE INDEX CONCURRENTLY idx_packets_scope_last_heard ON packets USING btree (scope_id, last_heard_at DESC, packet_hash DESC) INCLUDE (payload_type, route_type, first_heard_at) WHERE (scope_id IS NOT NULL);
CREATE INDEX CONCURRENTLY idx_packets_heard_inverted ON packets USING btree (first_heard_at) INCLUDE (last_heard_at, packet_hash, payload_type, route_type, scope_id) WHERE ((first_heard_at > last_heard_at) IS TRUE);
```

Then check them. Every row must read `t | t`:

```sql
SELECT c.relname, i.indisvalid, i.indisready, pg_size_pretty(pg_relation_size(c.oid)) AS size
FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid
WHERE c.relname IN ('idx_packets_last_heard_hash', 'idx_packets_type_last_heard',
                    'idx_packets_scope_last_heard', 'idx_packets_heard_inverted');
```

An invalid index means the build was interrupted; drop it with `DROP INDEX CONCURRENTLY` and
build it again. When the server finds a valid index with one of these names, it records that
migration as applied without building anything. It checks only the name, so a different
definition under the same name is kept as it is.

Pre-build only these indexes. Don't create the two checks or `packets_heard_inverted_stat`
yourself: migrations `025`, `027` and `033` fail on an object that already exists, and
startup stops.

To go back to the previous server image, deploy it. It ignores the new indexes, checks and
statistics. Leave them in place: their migrations stay recorded, so a later upgrade would not
build them again.

### Pre-building the observer adverts index

Migration `034` builds `idx_observations_adverts`, which `/observers/{observerId}/adverts` reads
once the [payload-type backfill](#after-upgrading-observation-payload-types) is done. The
server builds it at startup while the API and ingest wait. On a large `packet_observations`
table (hundreds of millions of rows) that should take a minute or two and about 150 MB of
disk, so build it yourself off-peak before deploying. Run the
[pre-deploy check](#before-deploying-a-release) first: the long-transaction query must return
no rows. Then, in `psql` as above, on its own in autocommit mode, run exactly this text, byte
for byte the same as the migration:

```sql
CREATE INDEX CONCURRENTLY idx_observations_adverts ON packet_observations (observer_id, id) WHERE payload_type = 4;
```

Then check it:

```sql
SELECT indisvalid, indisready, pg_get_indexdef(indexrelid), pg_size_pretty(pg_relation_size(indexrelid))
FROM pg_index WHERE indexrelid = 'idx_observations_adverts'::regclass;
```

It must read `t | t`, with the definition
`CREATE INDEX idx_observations_adverts ON public.packet_observations USING btree (observer_id, id) WHERE (payload_type = 4)`.
If `indisvalid` is `f`, the build was interrupted; drop the index and build it again:

```sql
DROP INDEX CONCURRENTLY idx_observations_adverts;
```

When the server starts and finds a valid index with that name, it records migration `034` as
applied without building anything, so startup is instant. If you skip this step, the same
build runs at startup instead, and the API and ingest wait for it.

Turn on the [daily plan check](plan-checks.md#turning-on-the-daily-check) only after migration `034` is
recorded. Some of its adverts checks need this index; without it they take 1 to 16 seconds
instead of 78 ms. To confirm:

```sql
SELECT filename FROM schema_migrations WHERE filename = '034_observations_adverts.sql';
```

To go back to the previous server image, deploy it. The index stays and nothing reads it: about
150 MB, plus one entry for each advert observation stored. You can leave it. If you drop it
(`DROP INDEX CONCURRENTLY idx_observations_adverts;`), also delete its migration record, so a
later upgrade builds it again:

```sql
DELETE FROM schema_migrations WHERE filename = '034_observations_adverts.sql';
```

### After upgrading: route maintenance

The release that adds migration 006 changes how known routes are cleaned up. Deploy it
off-peak and expect the following.

- Route retention runs every `background.reconfirm` (default `1h`). Its first run after the
  upgrade is a full pass over the grace window (routes under `routes.min_observations` older
  than `routes.grace`). On a table of about 30 million routes that takes 12 to 14 minutes, in
  statements of a minute or less. The clock hour of that first run becomes the hour of a weekly
  full pass; a change to `routes.grace` or `routes.min_observations` also triggers one. Other
  runs only cover what aged out since the previous run.
- Stale neighbor edges are cleared at the end of every retention run. The first run may
  delete a backlog; later runs take a few seconds.
- The route recheck (routes with a hop that has departed or become ambiguous) runs every 5
  minutes and works through the table at `routes.reconfirm_rows_per_hour` (default `81000`). A
  full cycle takes the route count divided by that rate: about 16 days for 32.5 million routes.
  The first cycle reaches routes older releases never got to, and deletes the ones the same
  rule already condemned, typically a few percent of the table. About half of those come back
  the next time they are heard.

At info level, `route reconfirm` reports a cycle wrap or a sweep that encountered a statement
timeout. `timed_out` counts timed-out statements, including the smaller retry. `skipped`
counts routes deferred to a later cycle. A successful smaller retry can leave `skipped` at zero.
`completed` records whether the sweep returned successfully. Ordinary five-minute slices are
logged at debug level.

For the hourly pass, `route retention` with `neighbors_reconfirmed=true` confirms that neighbor
cleanup completed. The `routes_grace` checkpoint is saved just before that cleanup. If the
checkpoint advances without a completion entry, check for `task failed` with
`task=route_retention` and make sure the log covers the same running process and time window.

### After upgrading: observation payload types

Observations stored by servers older than the observation `payload_type` column have no payload
type of their own. The release with migration `034` adds a background job, on the `maint` pool,
that gives each of them its own packet's payload type. It walks `packet_observations` by id in
spans of one million ids, up to ten spans a minute, so at most about 10 million ids a minute;
after each span it pauses as [`readmodels.fill`](read-models.md#pacing-the-backfills) sets, by default as
long as the span took, so expect about half that. Each statement
writes at most 50,000 rows, and the job saves its position after every span, so a restart
resumes where it stopped. When the walk passes the highest id it read at the start of its run,
it records `done`. Rows stored later are typed by ingest.

How long it takes depends on the id range, not on how many rows need a type: a database whose
ids run to about 830 million needed about 80 minutes before the pacing, so expect up to twice
that at the default `duty: 0.5`. On a database whose observations are all
typed, each statement reads its span and updates nothing.

Until a server process reads `done`, `/observers/{observerId}/adverts` answers `503` with
`Retry-After: 30` (the statement that served those pages before `done` is gone). The job logs
`observation payload type backfill progress: observer advert pages answer 503 until it is done`
with `next_id`, `max_id`, `ids_done`, `ids_remaining`, `observations_done`,
`observations_remaining` and `eta` once a minute while it walks. The observation counts are the
planner's estimates from the table statistics, and `eta` follows them, so a long, nearly empty
old id range does not count as work. Once a server process reads `done`,
it serves the pages from `idx_observations_adverts` and keeps that until restart. On a database
whose observations already all carry a payload type (every deployment that started on a release
with the column), the job's first run finds no untyped row and records `done` at once
(`observation payload types complete ... probe=true`), so the pages are back within a minute of
boot. There is no switch for this gate.

Check progress, read-only:

```sql
SELECT value, updated_at FROM background_state WHERE key = 'observation_payload_type';
```

`next_id` climbs about 10 million a minute, and the value ends as `{"next_id": ..., "done": true}`.

**Marking it done by hand.** You can skip the walk on a database that has no untyped
observations. First check, read-only. This reads all of `packet_observations` once, so run it
off-peak:

```sql
BEGIN READ ONLY;
SET LOCAL statement_timeout = '10min';
SELECT EXISTS (SELECT 1 FROM packet_observations WHERE payload_type IS NULL) AS any_untyped;
ROLLBACK;
```

Only if it prints `f`, and after the job's first run has created the key (the progress query
returns a row), run:

```sql
UPDATE background_state SET value = '{"next_id": 0, "done": true}'::jsonb, updated_at = now()
WHERE key = 'observation_payload_type';
```

It should report `UPDATE 1`. A run that was already in flight can write `"done": false` once
more, so run the progress query again two minutes later and repeat the `UPDATE` if needed. Each
server process picks up `done` on its next adverts request; no restart is needed.

On a deployment that had untyped observations, the backfill corrects two things: the
per-observer payload breakdown's unknown (`-1`) bucket shrinks into the real types, and route
evidence starts to include those rows.

Migration `046` drops `idx_observations_observer_id`, so a server upgraded straight from before
`034` gets both in one start. The adverts pages answer `503` until the progress query shows
`"done": true`.

Going back to the previous server image needs nothing here. Older servers ignore the
`observation_payload_type` key, and rows the job typed stay typed, which older servers read the
same way.

### After upgrading: stats and traces on the custom pool

In the release with migration `034`, five statements move from the `api_legacy` pool to
`api_custom`, under both `custom_all` and `split`: `GetTopNodes`, `GetStatsTopAdvertisers`,
`GetPathStats`, `GetStatsSeries` and `ListTraceTags`. That pool has a 35 s statement timeout,
`jit=off` and no parallel workers (see [Database pools and connections](database.md#database-pools-and-connections)).
They are also guarded, but a guard's deadline applies only if its family is listed in
`guards.enforce`, which is empty by default.

For top nodes, top advertisers and paths, requests with at most 32 distinct IATAs and
whole-hour bounds use new statements that read the hourly rollups one hour and IATA at a time.
Top nodes with no IATA filter run their own statement over the whole window: the only API
statement allowed parallel workers. The server raises `max_parallel_workers_per_gather` to 2 for
that statement alone, inside its own transaction (with 2 workers it took 300-400 ms instead of
620-850 ms over 7 days on the same copy; it is cached for an hour). If the server has no free
worker, the statement runs without one, at the speed shown below. Lists of more than 32 IATAs
still run the previous statements, without parallel workers. Measured over all 625 IATAs for
7 days on a copy of a large production database, they stay far inside the timeout:

| Statement | With parallel workers | Without |
|---|---:|---:|
| top nodes | 276 ms | 556 ms |
| top advertisers | 1.47 s | 3.63 s |
| paths | 1.63 s | 1.58 s |

Responses are unchanged. Under `split`, `ListObserverAdverts` and `GetObserverTelemetrySince`
run on cached generic plans; see [Database and read model settings](settings.md#database-pools-and-cost-guards).

### After upgrading: stats rollup row order

2.1 writes each hourly rollup in its primary-key order, so one hour's rows for an IATA sit on a
few adjacent pages. Older servers wrote them in hash order: one page per row. The per-(hour, IATA)
reads (top nodes, top advertisers and paths with up to 32 IATAs) read about a tenth of the pages
on the new layout: for a 13-IATA region over 7 days, about 11,000 buffers instead of about 116,000.

Rows written before the upgrade keep the old layout, so these pages get faster as old hours leave
the requested window: fully within 7 days for the default 7-day view, and within 30 days for a
30-day one. Nothing needs to be done.

**Optional: heal at once.** Rewrite the two tables those reads use, off-peak:

```sql
CLUSTER analytics_hourly_advert_hearings USING analytics_hourly_advert_hearings_pkey;
CLUSTER analytics_hourly_paths USING analytics_hourly_paths_pkey;
```

- Each `CLUSTER` holds an `ACCESS EXCLUSIVE` lock for its whole run. Stats pages that read the
  table and the hourly rollup wait for it.
- It needs free disk for a full copy of the table and its indexes until it finishes.
- Measured: 9.6 s for 2.0 million rows (226 MB heap) on a fast workstation. Rollups are kept for
  90 days, so these tables grow by about 0.3 million rows a day on a large deployment. At about
  35 days, expect around 10 million rows (1.3 GB heap) for `analytics_hourly_advert_hearings` and
  1 to 3 minutes per table on a busy server.

### After upgrading: compacting observers and channels

The small-table release (migrations `011` to `024`) drops the indexes that made every observer
presence update and every channel hearing rewrite index entries, and sets `fillfactor = 50` on
`observers` and `channels` so those updates stay on the same page (HOT updates). The fillfactor
only applies to pages written from then on. A table that bloated before the upgrade keeps its
size until it is rewritten once: on a large deployment `observers` held about 4,000 rows in
52 MB, and about 6 MB after the rewrite.

2.1 also sets `fillfactor = 50` on `nodes` (migration `058`). Every node advert rewrites its
node's `last_seen` (about 1.1 million updates a day on a large deployment), and with packed pages
almost none of those updates could stay on their page. In a benchmark of 343,000 `last_seen`
updates over 68,700 nodes, fillfactor 50 made 60 % of them HOT instead of 0.5 %, with 47 % less
WAL and 37 % less time. Node page times did not change: the table is about twice its packed size
(about 23 MB instead of 11 MB for 68,700 nodes), a few more cached pages per read. Like the others,
the setting only applies to pages written from then on; the rewrite below compacts `nodes` too.

**When.** Once, off-peak, after the release is live and its last migration is recorded:

```sql
SELECT count(*) FROM schema_migrations WHERE filename LIKE '024_%';
SELECT count(*) FROM schema_migrations WHERE filename LIKE '058_%';
```

Both must return `1`. Not before: without the fillfactor and the dropped indexes, the tables
bloat again.

**Is it worth it?** Check the sizes in `psql` as above:

```sql
SELECT relname, relpages, pg_size_pretty(pg_relation_size(oid)) AS heap, reltuples::bigint AS rows
FROM pg_class WHERE relname IN ('observers', 'channels', 'nodes');
```

If they are already a few MB (`nodes` about twice its packed size), skip it.

**Run** as the table owner (the `beacon` user) or a superuser, each statement on its own in
autocommit mode, not inside a transaction block:

```sql
SET lock_timeout = '3s';
VACUUM FULL observers;
VACUUM FULL channels;
VACUUM FULL nodes;
```

- Each `VACUUM FULL` rewrites the table and its indexes under an `ACCESS EXCLUSIVE` lock, which
  blocks reads and writes on that table while it runs. On tables of this size that is a few
  seconds, so ingest's observer, channel and node updates and the observer, channel and node
  API pages wait that long.
- If it reports `canceling statement due to lock timeout`, another session held the table;
  run the same statement again.
- It needs free disk equal to the table's new size plus its indexes, a few MB here. The old
  files are freed when it finishes.

**Verify.** Re-run the size query: `relpages` and the heap size should drop. With fillfactor
50 a table is about twice its packed size, so `observers` ends near 6 MB for 4,000 rows. Then
check that updates are now HOT. The counters are cumulative, so take two samples an hour or so
apart and compare the change:

```sql
SELECT relname, n_tup_upd, n_tup_hot_upd,
       round(100.0 * n_tup_hot_upd / nullif(n_tup_upd, 0), 1) AS hot_pct
FROM pg_stat_user_tables WHERE relname IN ('observers', 'channels', 'nodes');
```

Between the two samples, nearly all new updates (`n_tup_hot_upd` growth over `n_tup_upd`
growth) should be HOT; before the small-table release only a few percent were. Sessions holding long
snapshots lower it somewhat.

**Rollback.** None needed for the rewrite; it changes no data.

Type-filtered node pages (`/nodes` with a node type) are slower since the small-table release,
on purpose. They read the whole `nodes` table like the unfiltered page: about 5-12 ms on a large
deployment's 68,000 nodes, against 1.4 ms with the dropped `(node_type, last_seen)` index. That
index held `last_seen`, which every node advert rewrites (about 1.1 million times a day on that
deployment). In a benchmark of 100,000 `last_seen` updates it added 31 % WAL and 22 % time, more
than doubled the table's index size, and stopped every one of those updates from being HOT.

To go back to the previous server image, just deploy it: it works without the dropped
indexes, but type-filtered node pages (`/nodes` with a node type) are slower until the indexes
are rebuilt. It ignores the channel id cache and goes back to using a sequence value per
channel hearing. If you want the indexes back, rebuild them with `CREATE INDEX CONCURRENTLY`
using the definitions in the server's `db/migrations/001_baseline.sql`, for example:

```sql
CREATE INDEX CONCURRENTLY idx_nodes_type_last_seen ON nodes USING btree (node_type, last_seen DESC);
```

The baseline's `idx_node_iatas_iata` on `(iata, last_heard DESC)` has been replaced by an index
of the same name on `(iata)`; leave it in place.
