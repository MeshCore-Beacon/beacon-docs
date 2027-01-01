# Read models

Extra tables that the server keeps up to date so that region and scope pages load quickly. They fill
by themselves. Read this page when one is slow to fill, or when pages answer `503` while they wait.

## Read models: channel messages by site

`channel_message_iatas` is a small table with one row for each channel message and each site
that heard it. Each row also copies the message's channel and its packet's scope. Ingest keeps
it up to date, and a background reconcile repairs it every 5 minutes. On a large deployment it
takes about 125-155 MB with its seven indexes (the primary key and six more).

While the server process trusts the table, these channel message pages read it:

- `/channels/{id}/messages` with `iatas`, with `iatas` and `scope`, with `scope` alone, and
  with `since` and `iatas`;
- `/messages` with `iatas`, with `iatas` and `scope`, with `iatas` and `since`, and with
  `scope` alone.

Each such page reads about as many index entries as it returns, where the previous
statement read every observation of the channel. `/messages` with `iatas` and `scope` reads one
range per site and scope (`idx_cmi_site_scope`). `/messages` with `iatas` and `since` first
counts the messages sent since then, up to 5,001 (`idx_channel_messages_sent`): up to 5,000, it
reads exactly those and keeps the ones heard at a requested site. More, and it reads the newest
5,000 messages first, which fills the page for sites heard often; a page that leaves short is read
from all the messages sent since then, which is what it asked for. Sender clocks put
`sentAt` anywhere, so neither the message order nor a site's range bounds `since` by itself.
While the process does not trust the table, those pages answer `503` with `Retry-After: 30`.
The other pages (no `iatas` and no `scope`, or `scope` with `since` and no `iatas`) never read
the table and are not affected. Responses are the same as the previous statements' in every case.

On a production-size copy (warm): `/messages` with one busy site and a scope it never had went
from 241,633 buffers (916 ms) to 6 buffers; a busy site and its busiest scope, five pages, from
1,560,771 buffers to 3,606; the 13 busiest sites with a scope and `since` 3 days back, two
pages, from 438,827 buffers to 29,461; one busy site with `since` an hour back from 48,664
buffers to 3,255.

### Installing it

The release adds migrations `035` to `041`; see [Before deploying a release](deploying.md#before-deploying-a-release).
On the first start the server fills the table in the background:

1. It waits until every transaction that started before boot and holds a transaction id has
   finished, then runs one full reconcile.
2. It backfills the table oldest message first, in batches of 10,000 message ids
   (`readmodels.fill.cmi_batch`), pausing after each batch as
   [`readmodels.fill`](#pacing-the-backfills) sets: at least 0.1 s, and by default as long as
   the batch took. Once a minute the log shows a `cmi backfill progress` line with `ids_done`,
   `ids_remaining` and `eta`, then `cmi backfill complete`.
   On a deployment with about 200,000 messages this takes 3 to 5 minutes, mostly the pauses.
3. It runs a one-time verification: an exact check of two ranges of 2,000 messages, and a
   page-by-page comparison of the previous and the new statements on the busiest recent sites
   and scopes. On success it logs `cmi first-time verification passed` and records the time,
   so later starts skip it.
4. It logs `cmi trusted: region and scope message pages read channel_message_iatas`.

Until step 4, the pages above answer `503` with `Retry-After: 30`; the server logs
`cmi boot repair starting: region and scope message pages answer 503 until it is trusted` when
it begins. If the verification fails, the server logs
`cmi verification failed; region and scope message pages answer 503 until a later pass succeeds`
and tries again every 5 minutes. See [Pages that wait for a read model](#pages-that-wait-for-a-read-model)
for what users see.

Check progress, read-only:

```sql
SELECT value, updated_at FROM background_state WHERE key = 'cmi';
SELECT pg_size_pretty(pg_total_relation_size('channel_message_iatas'));
```

`complete` turns `true` within minutes, then `first_verified_at` appears. After that,
`updated_at` advances every 5 minutes.

### When pages use it

Trust is held in memory by each server process; nothing in the database marks the table as
exact. A process earns it at every start, once the boot reconcile has run, the backfill is
complete and the one-time verification has passed. It drops trust:

- after 3 reconciles in a row that each repaired at least one row. It logs
  `read model untrusted: repair runs fixed rows the writers missed`. Two clean reconciles in a
  row restore it;
- at once when ingest leaves a message without its sites: a failed site insert, a message
  stored without its sites, or any message insert error. It logs
  `read model untrusted until the next reconcile` with the reason. Trust returns after the
  next reconcile that started after the failure, so those pages answer `503` for at most about
  one interval;
- when the stored state is no longer complete and verified, for example after a rebuild.

Each restore after a drop logs `read model trusted again: its pages are served from it`.

A reconcile that repairs rows logs `cmi reconcile repaired N pair(s): a writer bypassed the read model`.
Something stored messages without recording their sites. On a single server that should not
happen. Running two server versions that both write to one database at
the same time is not supported; if it happens, the pairs the older one leaves out are repaired
within one reconcile interval.

A [read-only server](settings.md#read-only-mode) cannot repair anything. Every 5 minutes it
checks, read-only, that the writing server's saved state is complete and verified, that the
writer saved it within the last 10 minutes (two reconcile intervals, on the database clock), and
that the newest 2,000 messages pass the exact check. While all three hold it logs
`cmi trusted on this read-only server: region and scope message pages read channel_message_iatas`
and serves those pages from the table. Its trust ends on its own 10 minutes after the writer's
last save, unless a later check finds a newer one. A writer that is rolled back, stopped or keeps
failing stops saving, so on read-only servers those pages answer `503` within 10 minutes, and
they log `cmi not trusted on this read-only server: the writer has not saved its state recently`.

### Turning it off

Set `readmodels.cmi.enabled: false` in `config.yaml` and restart; see
[Database and read model settings](settings.md#read-models). This turns the pages that read the table off:
they answer `503` until the key is `true` again. Every other channel message page is
unaffected. The table is still maintained, so turning it back on needs only a restart.

### Metrics and alerts

On the [admin listener](monitoring.md#metrics):

- `beacon_readmodel_trusted{model="cmi"}` is 1 while this process serves pages from the table.
- `beacon_readmodel_repaired_rows_total{model="cmi"}` should stay flat.
- `beacon_readmodel_watermark_age_seconds{model="cmi"}` is the time since the last finished
  reconcile, or on a read-only server since the writer last saved its state. It stays under
  600 s.

Suggested rules are in [Example alert rules](monitoring.md#example-alert-rules): repaired rows in 3
consecutive 5-minute windows, trusted at 0 for more than 15 minutes (those pages are answering
`503`), and a watermark older than 15 minutes.

### Rolling back

Deploy the previous image. It ignores `channel_message_iatas`, and the table's rows are deleted
with their messages, so it does not grow stale rows. Leave the table and its indexes in place.

To roll forward again later, deploy the new image. Before it serves any page from the table,
the boot reconcile adds every site the older image stored, starting from the saved watermarks.
Those pages answer `503` meanwhile: about a second after a short rollback, a few minutes after
days. Nothing to do by hand.

Rebuild the table from scratch only if the verification keeps failing:

```sql
DELETE FROM background_state WHERE key = 'cmi';
TRUNCATE channel_message_iatas;
```

Then restart the server. It backfills and verifies again as on the first install.

The two older `channel_messages` indexes from the baseline schema are still present in 2.3.4;
no migration drops them. `idx_channel_messages_channel` (`channel_id, sent_at DESC`) is still
read: `/channels/{id}/messages` with `since` uses it when `since` leaves few of the channel's
messages. `idx_channel_messages_sent_brin` is not read by any statement in the server's plan
checks; `idx_channel_messages_sent` covers the same column. It only costs write time and a
little disk. Leave both in place.

## Read models: packets by site

`packet_sites` holds one row for each packet and each site (IATA) that heard it, at that site's
latest hearing. Each row also copies the packet's payload type, route type, scope and first
hearing. The observation insert writes the row in the same statement, so a stored observation
always has its row. Three background jobs look after it:

- a reconcile repairs the newest rows every 5 minutes;
- an hourly audit refills a random older slice of 500,000 observations (picked by row, so
  every observation is as likely to be audited however sparse the old ids are);
- a front sweep every 30 seconds keeps the newest index entries dense.

On a large deployment (about 7.4 million rows) the table takes about 1.6 GB:

| Part | Size |
|---|---:|
| Heap | 484 MB |
| Primary key | 285 MB |
| `idx_packet_sites_site` | 419 MB |
| `idx_packet_sites_site_type` | 353 MB |
| `idx_packet_sites_site_scope_type` | 61 MB |
| `idx_packet_sites_site_scope` | 53 MB |
| `idx_packet_sites_late` | 4 MB |
| `idx_packet_sites_early` (about empty) | 8 kB |

While the server process trusts the table, `/packets` pages with `iatas`, `iata`, `region` or
`regionId` (region pages) read it:

- one site: one range of the site's index;
- several sites: one range per site;
- payload and route types, up to 8 (payload, route) pairs: one exact range per site and pair;
- a `since`/`until` window, or scopes: each site's range (each site and scope's, with scopes;
  with a type filter, each type pair's range in it) from the page start down to the window; see
  [Deep region and message pages](#deep-region-and-message-pages);
- more than 8 type pairs without a window: bounded reads of each site range that continue,
  within the same request, until the page is full; if 8 reads do not fill it, one exact range
  per site and type pair answers it.

Unknown site codes are dropped by a cheap check first. Requests with `hashPrefix` never read
the table. A region page served from the table now returns `nextPageCursor`; see
[Exact page cursors](../api-contract.md#exact-page-cursors). While the process does not trust the
table, region pages answer `503` with `Retry-After: 30`.

Each page is the previous statement's page, except where that statement loses rows: when a
site's packets are heard by many observers, it can end a page short, end a walk early (an
empty page with `hasMore: false`) or jump `nextCursor` past rows. The new page is full and
skips nothing. Packets tied on their site time come out by packet hash, descending.

On a production-size copy, the heaviest region pages went from seconds to under a second: all
561 sites for the last hour from 19.5 s to 0.3 s, and the 13 busiest sites for the last 75 minutes at
limit 200 from 4.5 s to 31 ms. A filter of rare types on a very sparse site can read a few
buffers more than before.

### Ingest cost

The site row makes each observation insert about 15-21% slower (mean 104 µs to 119-125 µs)
and adds about 37-53% WAL per stored observation (1,425-1,470 B to 2,008-2,188 B), measured
over 100,000 inserts on a scratch database. Re-sends of an observation still write nothing.
The two partial indexes from `054` and `055` add about 1-6 % to the insert time and no
measurable WAL (three runs of 150,000 inserts with 1 % of the hearings arriving hours late:
within 0.4 %): only a row heard more than 30 minutes away from its first hearing enters them.
`059` adds no measurable insert time (-1.2 to +1.4 %) and 0.5-0.9 % WAL, with one packet in
eight scoped: only scoped rows enter it.

After the deploy, compare `InsertObservation` in `pg_stat_statements` (`mean_exec_time`, and
`wal_bytes / calls`) for the hour before and the hour after, and watch
`beacon_ingest_queue_depth`. `pg_stat_statements` is cumulative, so take this snapshot an hour
before the deploy, at the deploy and an hour after, and divide the differences:

```sql
SELECT now(), sum(calls) AS calls, sum(total_exec_time) AS exec_ms, sum(wal_bytes) AS wal_bytes
FROM pg_stat_statements WHERE query LIKE '-- name: InsertObservation :one%';
```

A growing ingest queue, or WAL beyond what you planned for, means rolling back.

### Installing it

The release adds migrations `042` to `045`; see [Before deploying a release](deploying.md#before-deploying-a-release).
On the first start the server fills the table in the background:

1. It waits until every transaction that started before boot and holds a transaction id has
   finished (`packet_sites boot repair waits for transactions from before boot` while it
   waits), then runs one reconcile from the saved watermark.
2. It backfills the table newest observation first, in slices of 500,000 observations
   (`readmodels.fill.packet_sites_slice`), pausing after each slice as
   [`readmodels.fill`](#pacing-the-backfills) sets: at least 0.1 s, and by default as long as
   the slice took, so the fill is busy at most half the time. A slice counts observations, not
   ids: the few old observations [retention keeps](../server/running.md#retention) spread over a long id range cost
   a few slices, not one per 500,000 ids. Once a minute the log shows a
   `packet_sites backfill progress` line with `ids_done`, `ids_remaining`,
   `observations_done`, `observations_remaining` and `eta`, then
   `packet_sites backfill complete`. The observation counts are the planner's estimates from
   the table statistics, and `eta` follows them, so empty ids do not count as work.
   On a large deployment (29.4 million observations over about 766 million ids) that is about
   60 slices; expect roughly twice the fill work, about 10 to 40 minutes, longer on a slow disk
   or a lower `duty`, and a few GB of WAL.
3. It runs a one-time verification. It first runs `VACUUM (ANALYZE) packet_sites` (a few
   minutes on a large deployment), then an exact check of the newest 500,000 observation ids
   and of a random 500,000 older observations (picked by row, like the audit), and a page-by-page
   comparison of region pages of
   the busiest recent sites with pages read straight from the observations. On success it logs
   `packet_sites first-time verification passed` and records the time, so later starts skip it.
4. It logs `packet_sites trusted: region packet pages read packet_sites`.

Until step 4, region pages answer `503` with `Retry-After: 30`; the server logs
`packet_sites boot repair starting: region packet pages answer 503 until it is trusted` when it
begins. If the verification fails, the server logs
`packet_sites verification failed; region packet pages answer 503 until a later pass succeeds`
and tries again every 5 minutes. See [Pages that wait for a read model](#pages-that-wait-for-a-read-model).

Check progress, read-only:

```sql
SELECT value, updated_at FROM background_state WHERE key = 'packet_sites';
SELECT pg_size_pretty(pg_total_relation_size('packet_sites'));
```

`complete` turns `true`, then `first_verified_at` appears. After that, `updated_at` advances
every 5 minutes.

### When pages use it

Trust is held in memory by each server process; nothing in the database marks the table as
exact. A process earns it at every start, once the boot reconcile has run, the backfill is
complete and the one-time verification has passed. It drops trust:

- at once when a reconcile or the hourly audit repairs any row: something bypassed the
  writer. Two clean reconciles in a row restore it. A repair logs
  `packet_sites reconcile repaired N row(s): a writer bypassed the read model` or
  `packet_sites audit repaired N row(s) below the watermark`, and the drop logs
  `read model untrusted: repair runs fixed rows the writers missed`;
- at once when an observation insert with its site row fails. Ingest never loses the
  observation: it logs `observation site row failed; storing the observation without it` and
  stores it without its row. Trust drops with
  `read model untrusted until the next reconcile` and the reason, and returns after the next
  reconcile that started after the failure, so region pages answer `503` for at most about one
  interval;
- after 3 failed reconciles in a row, until one succeeds;
- when the saved state is no longer complete and verified, for example after a rebuild.

Each restore after a drop logs `read model trusted again: its pages are served from it`.

On a single server, repairs should not happen. Running two server versions
that both write to one database at the same time is not supported; if it happens, the rows the
older one leaves out are repaired within one reconcile interval, and trust returns two clean
reconciles later.

A [read-only server](settings.md#read-only-mode) cannot repair anything. Every 5 minutes it
checks, read-only, that the writing server's saved state is complete and verified, that the
writer saved it within the last 10 minutes (two reconcile intervals), and that the newest
20,000 observations pass the exact check. While all three hold it logs
`packet_sites trusted on this read-only server: region packet pages read packet_sites` and
serves region pages from the table. Its trust ends on its own 10 minutes after the writer's last
save, unless a later check finds a newer one. Otherwise it logs one of:

- `packet_sites not trusted on this read-only server: backfill or first verification not done`
- `packet_sites not trusted on this read-only server: the writer has not saved its state recently`
- `packet_sites not trusted on this read-only server: the newest observations fail the exact check`

### Turning it off

Set `readmodels.packet_sites.enabled: false` in `config.yaml` and restart; see
[Database and read model settings](settings.md#read-models). This turns region packet pages off: they answer
`503` until the key is `true` again. The table is still maintained and swept, so turning it back
on needs only a restart.

### Metrics and alerts

On the [admin listener](monitoring.md#metrics):

- `beacon_readmodel_trusted{model="packet_sites"}` is 1 while this process serves region pages
  from the table.
- `beacon_readmodel_repaired_rows_total{model="packet_sites"}` should stay flat.
- `beacon_readmodel_watermark_age_seconds{model="packet_sites"}` is the time since the last
  finished reconcile, or on a read-only server since the writer last saved its state.
- `beacon_packet_sites_sweep_age_seconds` is the time since the last successful front sweep,
  and `beacon_packet_sites_sweep_plan_ok` is 1 while the sweep plans as index scans on the three
  time-ordered indexes. Without that plan the sweep marks no dead entries and the indexes bloat;
  the server logs `packet_sites sweep plan sets no dead-entry hints; the indexes will bloat`.
  Both are written only by the server that runs background jobs.
- `beacon_packet_sites_front_live{index}` is the entries the last sweep visited, and
  `beacon_packet_sites_bytes` the table's size with its indexes, hourly.
- `beacon_index_bloat_ratio` covers the four `packet_sites` indexes. Their baselines are the
  sizes of a fresh build, applied once the table holds 100,000 rows, so the ratio reads against
  a compact index rather than the size the server first saw.

Suggested rules are in [Example alert rules](monitoring.md#example-alert-rules): repaired rows in the last
10 minutes, trusted at 0 for more than 15 minutes, a watermark older than 15 minutes, a sweep older than
300 s or a sweep plan at 0, a bloat ratio of the three time-ordered indexes over 2.5 (warn) or
3, and the table over 2.5 GiB (warn; scale it for your deployment).

### Rolling back

Deploy the previous image. It ignores `packet_sites`, still has the previous release's
indexes, and the table's rows are deleted with their packets, so it does not grow stale rows.
Leave the table and its indexes in place.

To roll forward again later, deploy the new image. Before it serves any region page from the
table, the boot reconcile adds the rows written meanwhile, starting from the saved watermark;
region pages answer `503` until then. Nothing to do by hand.

Rebuild the table from scratch only if the verification keeps failing:

```sql
DELETE FROM background_state WHERE key = 'packet_sites';
TRUNCATE packet_sites;
```

Then restart the server. It backfills and verifies again as on the first install.

## Pages that wait for a read model

Three page families are served only from data the server prepares, and answer `503` with
`Retry-After: 30` and code `service_unavailable` while it is not ready:

| Pages | Ready when | Kill switch |
|---|---|---|
| `/packets` with `iatas`, `iata`, `region` or `regionId` | this process trusts `packet_sites` | `readmodels.packet_sites.enabled: false` |
| `/channels/{id}/messages` and `/messages` with `iatas` (with or without `since` or `scope`), or with `scope` and no `since` | this process trusts `channel_message_iatas` | `readmodels.cmi.enabled: false` |
| `/observers/{id}/adverts` | the [payload-type backfill](deploying.md#after-upgrading-observation-payload-types) is done | none |

A kill switch set to `false` keeps those pages off (`503`) until it is set back. Every other
page is unaffected. Each such `503` is counted in
`beacon_api_unavailable_total{reason="not_ready",model}`, `model` being `packet_sites`, `cmi` or
`observation_payload_types`.

**What users see.** The web app and the mobile app retry a `503` that carries `Retry-After`
three times, waiting up to 30 s each, so about 90 s in all, and then show an error. A first
fill or a repair that takes longer than that means users must retry by hand (reload the page,
or pull to refresh). On the first start of the release that adds a read model, expect those
pages to be unavailable for the whole fill: minutes for `channel_message_iatas` on a
200,000-message deployment, roughly 10 to 40 minutes for `packet_sites` on a large one (longer
with a lower [`readmodels.fill.duty`](#pacing-the-backfills)), both logged once a minute as
`... backfill progress` lines with an `eta`. Plan the upgrade for a quiet hour.

**Watching it.** `beacon_readmodel_trusted{model}` is 0 while the pages wait. Alert on it
staying 0 for more than 15 minutes, per model (the rules are in
[Example alert rules](monitoring.md#example-alert-rules)); it fires during a long first fill as well, which
is expected. The adverts gate has no trust gauge; alert on its `503`s instead
(`BeaconAdvertsNotReady`, two hours, longer than the backfill takes on a large deployment).

## Pacing the backfills

The one-off backfills (`packet_sites`, `channel_message_iatas` and observation payload types)
read and write a lot in a short time. Run flat out on a small server they can take the whole
disk: on an 8 vCPU, 3.8 GB RAM test server with a rotational disk, the first `packet_sites` fill
drove I/O pressure to `full avg10=78%` (`/proc/pressure/io`) and the whole machine stalled
twice, sshd and journald included, until it was rebooted.

Each fill paces itself by duty cycle. After each slice or batch it sleeps
`max(min_pause, elapsed × (1 − duty) / duty)`, where `elapsed` is how long that slice took, so
it is busy at most `duty` of the time. A slow disk makes each slice slower, which stretches the
pauses on its own. Pacing changes only when the fills run: they write the same rows, the
verification and trust rules are unchanged, and progress is saved after every slice as before.

The fill sessions also plan their statements with `plan_cache_mode = force_custom_plan` and,
when a read-model table has never been analyzed, run `ANALYZE` on it (at the session start if it
already holds rows, otherwise after the first slice). A generic plan built on a new table with no
statistics can turn a 14 s slice into one that runs for many minutes. A failed `ANALYZE` is
logged (`read-model ANALYZE failed; the fill goes on`) and the fill continues; a table that
already has statistics is left to autovacuum.

Measured on a laptop Postgres with 3 million synthetic observations (`packet_sites`, slices of
500,000 observations, dense ids):

| `duty` | Fill time | Busy in fill statements |
|---|---|---|
| `1` | 77 s | 99 % |
| `0.5` (default) | 153 s | 50 % |
| `0.25` | 316 s | 25 % |

Slices of 100,000 observations cost about 7 % more fill work (85 s at `duty: 1`) but cut the longest
burst from about 14 s to about 3 s.

Settings, under [`readmodels.fill`](settings.md#backfill-pacing) in `config.yaml`:

- `duty` (default `0.5`, at least `0.01`): the share of time a fill may be busy. No single pause
  is longer than 10 minutes.
- `min_pause` (default `100ms`): the shortest pause after a slice or batch.
- `packet_sites_slice` (default `500000`) and `cmi_batch` (default `10000`): the slice and batch
  sizes. A smaller slice gives shorter bursts at a small cost in total work.

**On a slow disk** (rotational, network or shared storage), set `duty: 0.25`, and consider
`packet_sites_slice: 100000` for shorter bursts. The startup line `config: loaded` shows the
values in force. While a fill runs, check `/proc/pressure/io` on the host: `full avg10` should
stay well below 50 %. Lower `duty` further if it does not. The reconcile and the hourly audit
are not paced: they cover only the observations since the last run, or one slice an hour.

## Deep region and message pages

Region `/packets` pages with a window, scopes or types, and `/messages` pages with `iatas` and
`since` or `scope`, read at most their page per index range (site, scope, type pair) or, for
`/messages` with `since`, at most the messages sent since then. The worst case is a quiet site
with `since` near the oldest retained message: it reads every message sent since then, which for an
old `since` is effectively the whole message history. On a production-size copy (196,000
messages) that took 2,907 buffers and 148 ms.

These pages run on the pool their plan class picks (`api_custom`, 35 s; `api_legacy` under the
`single` layout), like every other page.

**A window.** A region page with a window seeks from it. Its rows are first heard in
`[since, until]`, so almost all of them were heard at a site within 30 minutes of that: each
site's range is read from `until` + 30 minutes (or the page cursor, when lower) down to
`since` − 30 minutes, and stops at the page. Two partial indexes hold the only rows that can lie
outside those bounds:

- `idx_packet_sites_late`: the rows heard at a site more than 30 minutes after their packet was
  first heard (a re-hearing hours or days later; about 0.8 % of the rows).
- `idx_packet_sites_early`: the rows heard more than 30 minutes before it. Ingest clamps
  hearing times to 30 minutes of its own clock, so it stays about empty.

A page reads about its own rows, the 30 minutes above `until` and the late rows above that; a
sparse filter reads at most its window. Scoped pages do the same per site and scope.

**A type filter.** Each site's (or site and scope's) range is read per (payload type, route
type) pair instead, on `idx_packet_sites_site_type` or `idx_packet_sites_site_scope_type`, so a
rare type reads at most a page per pair: a page costs at most the pairs times its size, however
sparse the filter.

**Very large requests.** That holds up to 4,096 ranges (sites times scopes times type pairs; a
region page with up to 8 pairs is always under it). Above it the page reads each site or
site-and-scope range with the types as a filter, as an untyped page does: cheap while the
filter is dense, but a sparse filter then reads each range down to the window. Only requests
naming thousands of combinations get there. The worst measured, every known site (562) with
every scope (1,491) and one rare payload type, took 2.5 million buffers and 2.1 s without a
window and 5.0 million buffers and 3.0 s with `until` a day back, on a warm production-size
copy, nearly all of it probing the 838,000 mostly empty site-and-scope ranges.

**Results.** Pages are full until the last, and the rows, their order and `nextPageCursor` are
those of the observations. Where the previous statement had ended a page short at its scan
floor, the new page is full and the walk returns the same rows in the same order.

Measured on a copy of a large production database (29.4 million observations; warm; every region
and message statement a request runs, page by page):

| Request | Before: buffers, time | After |
|---|---:|---:|
| The busiest site, `until` 24 hours back, page 1 | 131,591, 2.1 s | 2,442, 47 ms |
| The same, 20 pages | 383,754, 3.8 s | 34,830, 434 ms |
| The 13 busiest IATAs, `until` 24 hours back, 10 pages | 4,431,750, 3.6 s | 45,140, 117 ms |
| The 13 busiest IATAs, a one-hour window 60 hours back | 3,694,758, 16.5 s | 2,326, 25 ms |
| Three sites and a scope, `until` 24 hours back, 3 pages | 1,294,780, 3.7 s | 6,766, 52 ms |
| The 13 busiest IATAs, the last 75 minutes, limit 200, 2 pages | 65,485, 826 ms | 14,361, 119 ms |

Message pages are in
[Read models: channel messages by site](#read-models-channel-messages-by-site).

A server whose `config.yaml` still sets `database.slow_pool_size` starts as before and logs
`config: database.slow_pool_size is no longer used and is ignored; remove it` at `WARN`.

## Channel message backfill

After every start, once the server listens, Beacon retries every stored channel message it
could not decrypt against the configured keys, so a key added to `config.yaml` surfaces its
channel's history. Keys a MeshMapper import adds queue their channels on the same background
job.

- **Pace.** It runs one pass at a time, in batches of 500 packets, paced by
  [`readmodels.fill.duty`](#pacing-the-backfills) alone (no `min_pause`).
- **Time limit.** A pass stops after 30 minutes, pauses included. Whatever it did not reach is
  retried after the next start. A packet it has started is finished (within 30 s), so a stop
  does not leave a message half stored.
- **Log.** `channel message backfill started` with `packets`, then
  `channel message backfill done: N previously-undecrypted channel message(s)` with `decrypted`
  and `duration`. A pass cut short logs a `WARN` that it stopped after 30 minutes, or
  `channel message backfill stopped by shutdown`.
- **What clients see.** Messages the backfill stores are not broadcast over the WebSocket, and
  their hours are re-rolled for the historical stats. A packet heard live before the backfill
  reaches it is decrypted by ingest instead: its message is stored once either way, its hours
  are re-rolled too, and, as a live message, it is broadcast over the WebSocket with its
  original `sentAt`.
