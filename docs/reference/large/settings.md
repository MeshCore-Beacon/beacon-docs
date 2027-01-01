# Database and read model settings

Settings in `config.yaml` that matter on large or busy servers. The defaults suit everyone else.

## Database pools and cost guards

Beacon opens one PostgreSQL connection pool per workload. Pools open connections only when
needed, so these are peaks:

| `database.api_plan_layout` | `api_legacy` | `api_custom` | `api_cached` | `ingest` | `maint` | Total |
|---|---:|---:|---:|---:|---:|---:|
| `custom_all` (default) | - | 8 | - | 6 | 4 | 18 |
| `split` | - | 7 | 5 | 6 | 4 | 22 |
| `single` (rollback) | 8 | - | - | 6 | 4 | 18 |

`ingest` has one connection per CPU on hosts with more than 6 CPUs, which adds to each total.
The startup log line `database pools open` shows the real figure. Postgres `max_connections`
must cover it plus every other client. A `pool_max_conns` in `POSTGRES_DSN` is ignored; the
layout sets the sizes.

- **`custom_all`** plans every API statement for its own parameters on every call, so no
  statement can switch to a slow generic plan. Use it.
- **`split`** runs the statements the plan corpus admits as safe on cached generic plans, in
  the `api_cached` pool. The list is generated into beacon-server's
  `db/planpolicy/cached_gen.go`: today 16 statements, covering node detail, observer telemetry
  and adverts, known routes, and the packet and channel message pages.
  `ListObserverAdverts` runs there only once the
  [payload-type backfill](deploying.md#after-upgrading-observation-payload-types) is done. Keep
  `custom_all` unless the [plan check](plan-checks.md) has run clean against
  this deployment's database.
- **`single`** is the rollback: one API pool (`api_legacy`) on the server's own settings, and
  every guard family only observes, whatever `guards.enforce` says.

`database.slow_pool_size` is not read. A config that sets it still loads, and the server logs
`config: database.slow_pool_size is no longer used and is ignored; remove it` at `WARN` at
startup. Remove the key.

The layout changes at a restart. What each pool sets is in
[Database](database.md#database-pools-and-connections).

```yaml
database:
  api_plan_layout: custom_all

guards:
  enforce: []      # routes, channel_messages, packets_global, packets_region,
                   # packets_window, packet_detail, stats, other
  budget: shadow
```

The cost guards cover public `/api/v1` requests, not `/ws` or `/api/v1/admin/*`. Each request
belongs to a family and a class (the table is in the
[API contract](../api-contract.md#cost-guards)). Per family, three guards decide whether a request
may use the database: at most 4 database-backed requests at once per client IP, waiting up to
5 s for a slot; a database connection within 5 s; and a database time limit of 5 s (entity),
10 s (list) or 30 s (aggregation). A family listed in `guards.enforce` refuses with `429` or
`503`. Every other family only counts what it would have refused, in
`beacon_guard_would_refuse_total`. The default `[]` refuses nothing.

`guards.enforce` is the boot default. `PUT /api/v1/admin/config` replaces it at runtime, and a
restart goes back to the file, so make the same change in both. When to enforce a family is in
[Database](database.md#enforcing-a-guard-family).

`guards.budget` must be `shadow`. The per-client database time budget (30 s, refilling at one
second per second) only counts; it never refuses.

`server.admin_listen` (default empty, off) opens a second listener, for example
`127.0.0.1:9090`, that serves only `GET /metrics`. It has no authentication, so bind it to
loopback or a private network and never publish it through the proxy. See
[Monitoring](monitoring.md#metrics).

## Read models

```yaml
readmodels:
  cmi:
    enabled: true
  packet_sites:
    enabled: true
  fill:
    duty: 0.5
    min_pause: 100ms
    packet_sites_slice: 500000
    cmi_batch: 10000
```

`channel_message_iatas` holds one row for each channel message and each site that heard it.
Channel message pages filtered by `iatas`, or by `scope` without `since`, are served from it,
and only while the server process trusts the table. While it does not (the first fill after an
upgrade, a repair, a failed verification), those pages answer `503` with `Retry-After: 30`; see
[Read models](read-models.md#read-models-channel-messages-by-site).

`readmodels.cmi.enabled: false` is the kill switch, for when you suspect the table serves wrong
pages. It turns those pages off: they answer `503` until the key is `true` again. That is every
message page with `iatas`, and every page with `scope` and no `since`. Pages that do not read the
table (no `iatas` and no `scope`, or `scope` with `since` and no `iatas`) are not affected. The server still maintains and repairs the table, so
setting it back to `true` needs only a restart. Omitting the key means `true`. Like every key in
this file, a change needs a restart.

`packet_sites` holds one row for each packet and each site that heard it. `/packets` pages
filtered by `iatas`, `iata`, `region` or `regionId` are served from it, and only while the
server process trusts the table; until then they answer `503` with `Retry-After: 30`. See
[Read models](read-models.md#read-models-packets-by-site).

`readmodels.packet_sites.enabled: false` is its kill switch: region packet pages answer `503`
until it is `true` again. The server still maintains and sweeps the table, so setting it back
to `true` needs only a restart. Omitting the key means `true`.

Observer advert pages (`/observers/{id}/adverts`) have no switch: they answer `503` until the
[payload-type backfill](deploying.md#after-upgrading-observation-payload-types) is done, which
is at once on a deployment where every observation already carries its payload type.

On a [read-only server](#read-only-mode) both keys work the same way. Such a server never
writes the tables; it trusts each one only while the writing server keeps it up to date.

### Backfill pacing

`readmodels.fill` paces the one-off backfills: the `packet_sites` and `channel_message_iatas`
fills after an upgrade or a rebuild, and the
[payload-type backfill](deploying.md#after-upgrading-observation-payload-types). The
[channel message backfill](read-models.md#channel-message-backfill) after each start uses `duty`
only, with no `min_pause`. After each
slice or batch a fill sleeps `max(min_pause, elapsed × (1 − duty) / duty)`, where `elapsed` is
how long that slice took. A slow disk makes each slice take longer, so it stretches the pauses
on its own. Pacing changes only when the fills run, never what they write.

| Key | Default | Range | What it does |
|---|---|---|---|
| `duty` | `0.5` | 0.01 to 1 | The share of time a fill may be busy. `0.5` waits as long as each slice took; `0.25` waits three times as long; `1` waits only `min_pause`. No single pause is longer than 10 minutes. |
| `min_pause` | `100ms` | `0s` to `1m` | The shortest pause after a slice or batch. |
| `packet_sites_slice` | `500000` | 1 to 10,000,000 | Observations one `packet_sites` backfill slice covers, however far apart their ids are. |
| `cmi_batch` | `10000` | 1 to 1,000,000 | Message ids one `channel_message_iatas` backfill batch covers. |

The defaults suit a small server. On a slow (rotational or shared) disk, set `duty: 0.25`. A
value out of range stops the server at startup with an error naming the key. The startup log
line `config: loaded` shows the values in force (`fillDuty`, `fillMinPause`,
`fillPacketSitesSlice`, `fillCmiBatch`). See [Pacing the backfills](read-models.md#pacing-the-backfills).

## Daily plan check

```yaml
planguard:
  daily_check: false
```

`planguard.daily_check: true` makes the server check, once a day, that PostgreSQL still plans
each of Beacon's statements the way it was designed: the expected driving index and no
forbidden scans, in both custom and generic plan mode. The first run is about an hour after
startup. It plans only, with plain `EXPLAIN` on the maintenance pool, inside read-only
transactions with a 1 s lock timeout and 5 s per plan, so it never executes a statement or
changes data.

It is off by default because the expected plans assume production-sized tables. On a small
database the planner legitimately picks other plans, and the check would report failures that
are not real. Turn it on for a large deployment; see
[Plan checks](plan-checks.md#turning-on-the-daily-check). The report is served at
`GET /api/v1/admin/db/planguard` ([API contract](../api-contract.md#admin)) and exported as
metrics.

It cannot be combined with `server.read_only: true`; the server refuses to start with both.

## Read-only mode

```yaml
server:
  read_only: false
```

`server.read_only: true` boots a server that never writes to the database. It skips the
migrations, the seeding of configured IATAs, regions and scopes, the boot backfill of channel
messages, MQTT ingest, the presence writer, the rollup catch-up, every background job and the
MeshMapper imports. Every database session it opens is read-only
(`default_transaction_read_only`), so anything that would still write, such as
`POST /api/v1/admin/accounts`, fails with SQLSTATE `25006` instead of changing data. The server
logs a warning at startup saying so. The one thing it still runs is a read-only check of each
read model (channel messages and packets by site) every 5 minutes; see [Read models](#read-models).
When `meshmapper.scopes.enabled` is on, it also loads the writer's saved MeshMapper scope
catalogues once at boot, reading only, so region and IATA scope lists (`/scopes?region=`,
`/stats/scopes?region=`) match the writer's as of that boot. They don't refresh until the next
restart.

The REST API and `/ws` still serve what is in the database, but nothing new arrives. Because no
migrations run, the database must already be at the schema the build expects. Its use is
comparing two builds side by side against one copy of a database; see
[Plan checks](plan-checks.md#comparing-two-builds). Do not run it as a production instance.
