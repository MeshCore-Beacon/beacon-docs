# Running the server

Startup, shutdown, logs, retention and background jobs. For daily use, see
[Check its health](../../admin/maintain/health.md).

Everything here assumes the all-in-one Docker stack. The commands translate to the split
deployment by running them on the server host.

## Checking it is healthy

Beacon has no health endpoint yet. Use these instead:

- `docker compose ps` shows every container `Up`. `db` and `redis` have health checks; `app`
  waits for both before it starts.
- `curl -s https://<your-domain>/api/v1/brokers` lists each MQTT broker with its connection
  status. A broker that never connects is a URL or credentials problem; see
  [Brokers and topics](mqtt.md).
- Open `wss://<your-domain>/ws` in a WebSocket client. The first frame is `hello`.
- `docker compose logs -f app` shows a `connected` line per broker. Individual packets are
  not logged at the default `info` level, so a quiet log after that is normal; use the
  observers endpoint or the web app to see traffic.

## Logs

Logs go to stderr and Docker collects them. Docker's default `json-file` driver does not
rotate on its own, so the deployment templates cap every service at three files of 10 MB (see
[Bounded container logs](#bounded-container-logs)). To keep more, change the `logging` block in
`docker-compose.yml` and recreate the container:

```yaml
    logging:
      driver: json-file
      options: { max-size: "50m", max-file: "5" }
```

A compose file of your own without that block does not rotate at all; add it, or set the cap
for every container in `/etc/docker/daemon.json`.

Set `log.level` (`debug`, `info`, `warn`, `error`; default `info`) and `log.format` (`text` or
`json`) in `config.yaml`, or override them with `LOG_LEVEL` and `LOG_FORMAT`. Invalid values
stop startup.

Every record has a `component`. Ingest records add the broker name; HTTP completion records
add the validated client address, route, status and duration. Query strings and WebSocket
hello payloads are never logged. Expected ingest skips and routine WebSocket lifecycle events
are at debug level.

At startup the server logs one line for each optional feature, which is the quickest way to see
what is on: `accounts` and `accounts mode`, `repeater polling`, `telemetry requests` (or
`telemetry requests are off` with a `reason`), `alerts` and `alert channels`. See
[Accounts, polling, requests and alerts](#accounts-polling-requests-and-alerts).

```bash
docker compose logs -f app      # the API and ingest
docker compose logs -f caddy    # the proxy
```

Caddy also writes a JSON access log to `data/Caddy/logs/access.json`, which the fail2ban rules
in [Abuse controls and fail2ban](fail2ban.md) read. Caddy rolls that file itself,
at 100 MiB, and keeps 20 files.

### Bounded container logs

The deployment templates rotate each service's Docker `json-file` logs at 10 MB
per file and retain three files. This does not rotate PostgreSQL data, Caddy access
files, backups or source archives. An existing container adopts the policy only
when it is recreated; inspect `HostConfig.LogConfig` before and afterward and keep
all data-volume mounts unchanged. Do not delete a live container log file by hand.

## Where the data lives

Everything persistent is under `data/` next to `docker-compose.yml`:

- `data/postgres/` is the database. Deleting it deletes all history.
- `data/redis/` is the cache. It can be removed while the stack is down; Beacon rebuilds it.
- `data/Caddy/data/` holds TLS certificates. Deleting it means a new certificate request on
  the next start, which counts against Let's Encrypt rate limits.
- `data/app/config.yaml` and `.env` are your configuration. Keep copies of both somewhere
  else; no backup below includes `.env`. With the optional features on, `.env` also holds
  `BEACON_SECRET_KEY`, `BEACON_PUSH_SECRET` and `BEACON_SMTP_PASSWORD`, which exist nowhere
  else.

## Changes without a restart

Beacon reads `config.yaml` once, at startup. Two groups of settings can also change while it runs,
through the admin API:

- CORS origins and the enforced guard families (`guards.enforce`), with `PUT /api/v1/admin/config`.
  Nothing is written to the file, so a restart goes back to what the file says. Make the same change
  in `config.yaml` to keep it.
- The polling pause, exclusions and blocked observers, with `/api/v1/admin/polling`. These are stored
  in the database and survive a restart. See
  [Pause, exclude and block](polling.md#pause-exclude-and-block).

## Stopping the server

On `SIGTERM` (`docker compose stop`, a redeploy) the server stops in order, so nothing it has
accepted is lost:

1. It stops taking HTTP requests and lets the ones in flight finish (up to 30 s). At the same
   time, ingest stops reading MQTT and stores what it has queued (up to 20 s).
2. Background jobs (rollups, retention, read-model upkeep, the channel message backfill, imports)
   stop on their next check; a statement in flight finishes or is cancelled. With accounts on,
   the mail worker sends the account mail still queued, for up to 10 s. Shutdown waits up
   to 15 s for all of them, then logs `shutdown: background jobs still running` and goes on.
3. Observer and packet presence held in memory is written out (up to 15 s), then the database
   connections close.

A normal stop takes a few seconds; the worst case is about 60 s. Docker sends `SIGKILL` after the
service's `stop_grace_period`, 10 s by default, which can cut any step short. The example compose
files set `stop_grace_period: 75s` on the `app` service; set the same on your own. A server killed
before step 1 ends loses the MQTT messages still queued for storage (the broker does not resend
them). One killed later loses at most the last presence interval (`last_seen` freshness). Either
way, a background job resumes where it stopped.

## Retention

Everything below is a duration in `config.yaml`. Shorten them if disk is tight, lengthen them
if you want more history.

| Setting | Default | What it covers |
|---|---|---|
| `packets.retention` | `168h` (7 days) | Packets, observations and channel messages |
| `analytics.rollup_retention` | `2160h` (90 days) | Hourly stats rollups. Also the longest window the stats endpoints accept |
| `telemetry.retention` | `744h` (31 days) | Observer telemetry snapshots |
| `polling.reading_retention` | `744h` (31 days) | Repeater readings from [repeater polling](polling.md). At least `1h`. Readings are never deleted sooner than four times `polling.direct_window` (4 hours by default, 48 hours at most), which the poller checks need |
| `routes.retention` | `336h` (14 days) | Known routes, counted from when a route was last seen |
| `nodes.delete_after` | `720h` (30 days) | Nodes not heard from |
| `observers.delete_after` | off | Observers not heard from. Opt in by setting a duration |

Historical stats read the hourly rollups, not raw packets. Each UTC hour is rolled about 95
minutes after it closes, and packet cleanup holds back up to 24 hours of raw rows until their
hours are rolled, so raw data lives a little longer than `packets.retention` says. An hour
whose raw rows were deleted first is reported as partial, with no values.

`packets.retention` counts from the last time any observer heard a packet, and a packet goes
together with all its observations and its channel message. A packet that is still being heard
keeps its older observations, so `packet_observations` always holds a small tail of rows older
than the retention, with ids far below the current range. Most of it is byte-identical packets
that nodes send again and again, such as adverts from nodes whose clock was never set (their
advert timestamp stays the same, so every advert has the same hash). A later hearing by an
observer that already reported the packet stores no new observation, but it still counts as
heard. On a 72 h retention this tail was about 0.5 % of observations.

Account data has its own hourly cleanup with fixed windows (ended sessions, spent links,
sign-ups never confirmed); see [Cleanup](accounts.md#cleanup).

## Accounts, polling, requests and alerts

These features are off by default and each has its own page: [User accounts](accounts.md),
[Repeater polling](polling.md), [Requested telemetry](telemetry-requests.md) and
[Alerts](alerts.md). What they add to day-to-day running is a set of background jobs. Their
names are the `job` label on `beacon_job_duration_seconds` and the `task` in a `task failed`
log line. There are no other metrics for these features.

| Job | Every | Runs when | What it does |
|---|---|---|---|
| `users_cleanup` | 1 hour | accounts are on | Removes ended sessions, spent or expired links and stale unconfirmed sign-ups |
| `polling_election` | 1 minute | polling is on | Picks the poller and standbys for each repeater |
| `polling_corroborate` | 5 minutes | polling is on | Counts how many other observers heard each reading's reply |
| `polling_cleanup` | 1 hour | always | Removes claims (foreign ones included) a day after they were received, assignments whose observer no longer claims the repeater, and readings older than `polling.reading_retention`. It runs with polling off too, so what an earlier run stored still ages out |
| `requests_offline` | 1 hour | telemetry requests are on | Turns off requests for repeaters no observer has heard for `polling.offline_disable_days` days, and for repeaters that are themselves observers |
| `alerts_eval` | 5 minutes | an alert channel can send | Evaluates the alert rules |
| `alerts_send` | 1 minute | an alert channel can send | Sends queued alert mail and push notices. A notice not delivered within 2 hours is dropped |

None of these jobs run on a [read-only server](../large/settings.md#read-only-mode).

Account mail (confirmation, reset and notice mail) is not a job. A worker sends it as it is
queued, and a failure is logged as `mail not sent`.

## Backing up

Two options.

**A plain `pg_dump`** from the host, which is enough for most operators:

```bash
docker compose exec -T db pg_dump -U beacon -d beacon -Fc > beacon-$(date +%F).dump
```

Keep `data/app/config.yaml` and `.env` with it. The dump holds message data and anything you
have decrypted. With accounts on it also holds user email addresses, password hashes, sessions,
alert rules, push device keys and the sealed guest passwords of telemetry requests, so treat it
as private. The sealed passwords can only be read with `BEACON_SECRET_KEY` from `.env`; see
[If BEACON_SECRET_KEY is lost or changed](telemetry-requests.md#if-beacon_secret_key-is-lost-or-changed).

**The admin backup endpoint** produces an archive of the database and the saved
`config.yaml`, with a manifest and checksums, and a command-line tool that verifies it. It is
off by default and needs the admin key. See [Backup archive](backup-archive.md).

## Restoring

Restore into an empty database, never over live data. With the stack running and the app
stopped, drop and recreate the database, load the dump, and only then start the app:

```bash
docker compose stop app
docker compose exec -T db psql -U beacon -d postgres -c 'DROP DATABASE beacon;' -c 'CREATE DATABASE beacon;' \
  && docker compose exec -T db pg_restore -U beacon -d beacon < beacon-YYYY-MM-DD.dump \
  && docker compose start app
```

If `pg_restore` reports errors the app is not started; read them before trying again.

A 1.x dump cannot be restored into 2.0.0; the server refuses the old schema. See
[Beacon 2.0](../versions/2.0.md#upgrading-to-200-from-1x).
