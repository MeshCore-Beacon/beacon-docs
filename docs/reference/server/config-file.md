# config.yaml

Everything that describes your network and the features you turn on. Secrets and addresses go in
[environment variables](environment.md).

## config.yaml

[`config-examples/config.yaml.example`](example-files.md#configyaml) documents every key with
its default and is the file to copy from. This is a map of what each block is for, so you know
which ones to read.

| Block | What it controls | Worth reading when |
|---|---|---|
| `auth` | The admin API key, if you would rather keep it in the file than in `BEACON_API_KEY`. | You want the admin endpoints. |
| `log` | Log level and format. | You want JSON logs for a collector. |
| `server` | `trusted_proxies`: the proxy addresses allowed to tell Beacon the real client IP. `admin_listen`: an optional private listener for Prometheus `/metrics`. `read_only`: boot a server that never writes, for comparing two builds (default `false`). | Always, if Beacon sits behind a proxy. See [Reverse proxy](proxy.md) and [Read-only mode](../large/settings.md#read-only-mode). |
| `ratelimit` | Per-client REST limits for `/api/v1/*`. On by default at 600 requests a minute. | You get 429s you did not expect. |
| `database` | `api_plan_layout`: how API statements are spread over database connection pools. | You check `max_connections`, or need the rollback layout. See [Database pools and cost guards](../large/settings.md#database-pools-and-cost-guards). |
| `planguard` | `daily_check`: a daily read-only check that the database still plans Beacon's queries the way they were designed. Off by default. | You run a large deployment. See [Daily plan check](../large/settings.md#daily-plan-check). |
| `readmodels` | `cmi.enabled`: whether region and scope channel message pages may read the `channel_message_iatas` read model. `packet_sites.enabled`: whether region packet pages may read the `packet_sites` read model. Both default to `true`. `fill`: how hard the one-off backfills may work the disk. | You suspect a read model serves wrong pages, or a backfill starves a small server's disk. See [Read models](../large/settings.md#read-models). |
| `guards` | Which request families the cost guards may refuse. All of them only observe by default. | After a week of observing. See [Database pools and cost guards](../large/settings.md#database-pools-and-cost-guards). |
| `meshmapper` | Import transport scopes, IATA borders, region groups and public channels from MeshMapper instead of listing them by hand, and add repeater site details to node detail. Requires a [MeshMapper API key](environment.md#meshmapper-api-key). | You are in a region MeshMapper covers. |
| `iatas` | Display names, coordinates and optional border files for airport codes. IATAs are created automatically when traffic arrives; this block only decorates them. A `borderFile` path is relative to `config.yaml`; in Docker the compose file mounts only `config.yaml`, so add a mount for the folder too (`- ./data/app/borders:/app/borders:ro` under the `app` service). | You want names on the map or a border drawn. |
| `regions` | Groups of IATAs with a name, map centre and zoom. | Always, unless MeshMapper imports them. |
| `channel_keys` | Hashtag channels and explicit keys for decrypting group messages. | Always. Without keys, channel messages are stored as hashes only. |
| `scopes` | Transport scope names for matching `TRANSPORT_FLOOD` packets. Each needs a `region`. | Your mesh uses transport scopes. |
| `telemetry` | How long observer telemetry snapshots are kept and how often one is stored. | Disk is tight. |
| `polling` | Repeater polling: whether Beacon coordinates observers polling repeaters, which broker hosts they publish to, and how long readings are kept. Off by default. | You want [Repeater polling](polling.md). See [Repeater polling](#repeater-polling). |
| `mail` | The outgoing SMTP server for account mail and email alerts. The password is `BEACON_SMTP_PASSWORD`. | You use `accounts.mode: local`. See [User accounts](#user-accounts). |
| `accounts` | User accounts: sign-in for Beacon Web and BEACON Mobile. Off by default; with it off no account route is served. `local` needs the `mail` block. | You want people to have accounts. See [User accounts](#user-accounts). |
| `alerts` | The alert channels: `email.enabled` and `push.enabled`, with `push.id`. Off by default. Needs accounts. | You want [Alerts](alerts.md). See [Alerts](#alerts). |
| `display` | The units clients show: `temperature_unit` and `distance_unit`. | You want Fahrenheit or miles. See [Display units](#display-units). |
| `atlas` | `limit`: how many cards one Atlas holds. Default 20. | You want larger or smaller Atlases. See [Atlas size](#atlas-size). |
| `mcp` | The optional [MCP endpoint](mcp.md) at `/mcp` for AI assistants: on or off, keys for private mode, its own rate limits. Off by default. | You want assistants or a bot to read this server. See [MCP endpoint](#mcp-endpoint). |
| `backup` | Turns on the admin backup download. Off by default. | You want [Backup archive](backup-archive.md). |
| `packets` | How long packets, observations and channel messages are kept. Default 7 days. | Disk is tight, or you want more history. |
| `analytics` | How long hourly stats rollups are kept. Default 90 days. They outlive raw packets. | You want longer stats windows. |
| `analytics.advanced` | Optional [advanced statistics](#advanced-statistics). Collection and export default off. | You need sealed aggregates for another service. |
| `presence` | How observer and packet last-seen timestamps are batched before writing. | Rarely. |
| `routes` | How long known routes are kept, with a shorter window for routes seen only a few times, and `reconfirm_rows_per_hour`: how many routes an hour are rechecked for a departed or now-ambiguous hop (default `81000`, run in 5-minute slices; `0` or omitted means the default). | Rarely. |
| `websocket` | Connections per client, upgrade attempts per minute, the live-event send budget per connection, which other sites may open `/ws`, and `require_origin`: whether a client with no `Origin` needs a ticket from `/api/v1/ws-ticket` (off by default; BEACON Mobile sends one from 2.1.1, which the built-in minimum app version already covers). | The web app is served from a different host than the API, real clients keep getting `lagged` notices from the send budget, or scripts with no `Origin` read the live feed. |
| `nodes` | When a node is marked stale, when it is deleted, the clock-drift threshold, and the optional foreign repeater flag. | You want `possiblyForeign` on repeaters. |
| `observers` | Optional deletion of observers not seen for a long time. Off by default. | Rarely. |
| `mobile` | `min_app_version`: the oldest BEACON Mobile release allowed to use this server. Older apps show an update screen. The server has a built-in floor (2.3.4 today); this can raise it, not lower it. | You need users on a newer app release. |
| `web` | `min_web_version`: the oldest Beacon Web release allowed to use this server. Older web builds show a blocking "reload" screen. The server has a built-in floor (2.3.4 today); this can raise it, not lower it. | Your web container lags the server and you want stale browsers to reload. |
| `cors` | Browser cross-origin rules for REST: `allowed_origins`, `allowed_methods`, `allowed_headers`, `allow_credentials`, `max_age`. Default allows any origin, read-only methods, no credentials. | You are building an admin UI on another origin, or the web app is on another origin than the API and uses accounts (see [Same site](accounts.md#same-site-and-a-web-app-on-another-origin)). |
| `cache` | Redis TTLs per response category. | Rarely. |
| `ingest` | Only store packets from observers in listed countries (`allow_countries`), continents (`allow_continents`) or single IATAs (`allow_iatas`). An observer passes if it matches any of them. | You run a regional instance and want to ignore the rest of the world. |
| `background` | How often cleanup, route retention and preset rebuilds run. `reconfirm` (default `1h`) sets the route retention run, which also clears stale neighbor edges; the route recheck itself always runs every 5 minutes at `routes.reconfirm_rows_per_hour`. | Rarely. |

### Things that stop startup

Beacon checks the file when it starts and refuses to run rather than run with a setting it
cannot honour. These are the ones people hit:

- A manual `scopes:` entry without `region:`, or with a slug that is not under `regions:`.
- `server.trusted_proxies` entries that are not CIDRs. One host is `10.0.0.5/32`, not `10.0.0.5`.
- `packets.retention` or `analytics.rollup_retention` under `24h`, or any negative duration
  (`observers.delete_after` is the exception: zero or negative turns it off).
- A MeshMapper refresh interval outside its range on an import that is enabled:
  `scopes.refresh_interval` and `repeaters.refresh_interval` 1h to 24h, `zones.refresh_interval`
  and `channels.refresh_interval` 24h to 168h. Also `meshmapper.zones.import_groups: true`
  without `meshmapper.zones.enabled`.
- A `borderFile` that is missing or not a valid GeoJSON Polygon or MultiPolygon Feature, or
  `nodes.mark_foreign: true` with no border source at all.
- `display.temperature_unit` other than `c` or `f`, or `display.distance_unit` other than `metric` or `imperial`.
- `log.level` or `log.format` set to anything other than the listed values.
- `mobile.min_app_version` or `web.min_web_version` that is not a plain `X.Y.Z` release (`v1.2.3` and `1.2.3-beta` are rejected).
- An admin key under 16 characters or containing whitespace.
- `database.api_plan_layout` other than `custom_all`, `split` or `single`; a `guards.enforce`
  entry that is not a family name; `guards.budget` other than `shadow`; `server.admin_listen`
  that is not `host:port` with a port from 1 to 65535.
- `planguard.daily_check: true` together with `server.read_only: true`. A read-only server runs
  no background jobs, so it cannot run the check.
- A negative `ratelimit.requests_per_minute`, `ratelimit.burst`, `websocket.max_connects_per_minute`,
  `websocket.max_send_bytes_per_second`, `websocket.send_burst_bytes` or
  `routes.reconfirm_rows_per_hour`.
  A negative `websocket.max_connections_per_ip` is not caught at startup and rejects every
  connection instead, so leave it at a positive number.
- A `websocket.allowed_origins` entry that is not `scheme://host[:port]` or
  `scheme://*.domain[:port]`, or an `ingest.allow_iatas` entry that is not a three-letter code.
- A value out of range in `readmodels.fill`, `polling`, `accounts`, `mail`, `alerts` or `atlas`.
  The sections below give each range. The removed keys `accounts.smtp` and `alerts.delivery`
  also stop startup.
- In the environment: `MQTT_BROKER_n_NAME` with characters outside `a-z`, `0-9`, `_` and `-`, two
  brokers with the same name, `MQTT_BROKER_n_REBROADCAST` that is not a boolean, or a
  `BEACON_SECRET_KEY` that does not decode to 32 bytes while telemetry requests are on.

The error names the key. See
[Why does Beacon stop on a setting?](../../admin/maintain/troubleshooting.md#startup-fails-on-a-config-value)

## User accounts

The `accounts` block turns on [User accounts](accounts.md). It is off by default. A value out of range
stops startup with an error naming the key. With `mode: off` the rest of the block is not read,
except a leftover `smtp` block, which always stops startup (it moved to the top-level `mail` block).

| Key | Default | What it does |
|---|---|---|
| `mode` | `off` | `off`, `local` or `portal`. |
| `registration` | `open` | `open` or `closed`. Sign-up is always closed in `portal` mode, whatever this says. |
| `portal.url` | none | Required with `portal`. The portal's base address: an `https` URL with no credentials, query or fragment. |
| `portal.client_id` | none | Required with `portal`. The id the portal knows this server by. |

Accounts need the server's public address, for the links in mail and the cookie's `Secure` flag. It
is `https://` followed by `WEB_DOMAIN` from the environment, or `DOMAIN` when `WEB_DOMAIN` is not
set (plain `http` for `localhost` and `127.0.0.1`). The Docker stacks already set `DOMAIN`. With
neither set, `mode: local` or `mode: portal` stops startup with an error naming `DOMAIN`. The old
`accounts.public_url` key is no longer read; a leftover one is ignored with a warning at startup.

`portal` is designed to work only with the project's own MeshMapper instance: users sign in at
the MeshMapper portal and Beacon keeps no password or email address. The portal is not part of
Beacon and is not documented here. It is not supported for other deployments: use `local`. The client secret is `BEACON_PORTAL_SECRET` in
the environment, never in the file. `portal` does not read the `mail` block, and
`alerts.email.enabled: true` stops startup with it. See
[Portal sign-in](accounts.md#portal-sign-in).

```yaml
accounts:
  mode: portal
  portal:
    url: https://portal.example.org
    client_id: beacon-example
```

`local` sends its mail through the top-level `mail` block, which email alerts share. It is checked only
when `accounts.mode` is `local`.

| Key | Default | What it does |
|---|---|---|
| `mail.host` | none | Required with `local`. |
| `mail.port` | `587` | 1 to 65535. |
| `mail.username` | empty | Empty means no authentication. |
| `mail.from` | none | Required with `local`. One address, for example `"Beacon <no-reply@example.org>"`. |
| `mail.starttls` | `true` | When true the send fails unless the server offers STARTTLS. |
| `mail.tls_skip_verify` | `false` | `true` accepts a certificate that cannot be verified (self-signed, private CA). Encrypted, but the server is not checked. See [User accounts](accounts.md#turn-them-on). |

The SMTP password is `BEACON_SMTP_PASSWORD` in the environment, never in the file.

```yaml
mail:
  host: smtp.example.org
  username: beacon@example.org
  from: "Beacon <no-reply@example.org>"

accounts:
  mode: local
```

A web app on another origin than the API also needs `cors.allowed_methods`, `cors.allowed_headers`
(with `X-Beacon-CSRF`) and `cors.allow_credentials`. Same origin needs nothing. See
[User accounts](accounts.md#same-site-and-a-web-app-on-another-origin).

## Alerts

The `alerts` block turns on [Alerts](alerts.md). It needs [User accounts](accounts.md).

| Key | Default | What it does |
|---|---|---|
| `email.enabled` | `false` | Send alerts by email. Needs `accounts.mode: local` and the `mail` block; any other mode stops startup. |
| `push.enabled` | `false` | Send alerts as push notifications to the Beacon app, through the push server. Needs accounts on, `push.id` and `BEACON_PUSH_SECRET`; startup fails without them. |
| `push.id` | empty | Required with `push.enabled`. The Push ID from registering the server at `https://push.meshcorebeacon.ca/register`: at most 64 characters, with no dot, space or non-ASCII character. |
| `push.server` | `https://push.meshcorebeacon.ca` | The push server. You must use the official one: the Beacon app only receives notifications sent through it. Only change it if the project announces a new address. Must be https with no path, query or credentials; any other server logs a warning. |

Each user picks which of the offered channels reach them. The old `alerts.delivery` key stops
startup with a message saying what replaced it.

```yaml
alerts:
  email:
    enabled: true
  push:
    enabled: true
    id: inst_7f3k2m9qxa
```

`BEACON_PUSH_SECRET` is the Push secret, in the environment, never in the file. See
[Push](alerts.md#push).

## Repeater polling

The `polling` block turns on [Repeater polling](polling.md). It is off by default.
Zero or omitted values use the default, except `requests_per_user`, where `0` turns requests off.
A value out of range stops startup with an error naming the key.

| Key | Default | Range | What it does |
|---|---|---|---|
| `enabled` | `false` | | Turns polling on. Needs `mqtt_hosts`. |
| `mqtt_hosts` | none | 1 to 4 hosts when enabled | Broker hosts observers publish to. Plain hostnames of 1 to 63 letters, digits, dots or hyphens, no port. Sent to observers so they pick the matching MQTT slot. |
| `direct_window` | `1h` | `30m` to `24h` | How old the newest reading may get before the poller asks again. |
| `grace` | `30m` | `10m` to `2h` | The extra wait for each standby rank. |
| `max_requests` | `2` | 1 to 3 | Poll starts per repeater per window, sent to observers. |
| `reading_retention` | `744h` | at least `1h` | How long readings are kept, but never less than the freshness window of the working-poll check (4 hours by default, four times `direct_window`, at most 48 hours). A shorter value is raised to it. |
| `min_client_version` | empty | `X.Y.Z` | The oldest observer firmware allowed to poll. Empty allows all. Observer firmware that sends no version fails the check when this is set. Any other value stops Beacon at startup. |
| `excluded_nodes` | none | up to 16 | Repeater public keys, 64 hex characters each, that are never polled. |
| `paused` | `false` | | Tells every observer to stop. Overrides the admin route. |
| `authority` | `evidence` | `evidence` or `approved` | Who can be elected to poll. `evidence`: any observer, ranked on the advert evidence it reports. `approved`: only observers approved through the admin route. See [Trust](polling.md#trust). |
| `evidence_window` | `168h` | `24h` to `720h` | How far back a repeater's zero-hop adverts count as advert evidence that an observer hears it. Adverts older than `packets.retention` are gone, so a longer window adds nothing. Raise both if your repeaters advert less than weekly. |
| `requests_per_user` | `6` | 0 to 20 | How many [telemetry requests](telemetry-requests.md) one user may hold. `0` turns requests off. |
| `offline_disable_days` | `7` | 1 to 365 | Days no observer hears a repeater before its requests are turned off. |
| `foreign_claims` | `off` | `off` or `check` | Whether claims can come from observers this server does not manage. `off`: every claim is taken as this server's own. `check`: see [Foreign observers](polling.md#foreign-observers). Needs `DOMAIN`, and that is checked even while `enabled` is `false`. |
| `request_observers` | `all` | `all` or `approved` | Which observers may be handed a requested repeater and its guest password. `all`: any observer with advert evidence for the repeater. `approved`: only observers you approved. Advert evidence is required in both modes. Set `approved` if you want to vet observers first. See [Approve observers](telemetry-requests.md#approve-observers). |

The number of repeaters one observer polls is not a server setting. Each observer reports its own
limit (`max_slots`), 8 unless changed on the device, and Beacon believes at most 32. See
[Fixed limits](polling.md#fixed-limits).

Telemetry requests also need accounts on and `BEACON_SECRET_KEY`; see
[Requested telemetry](telemetry-requests.md#turn-it-on). The gates are checked in this order:
polling on, `requests_per_user` above `0`, accounts on, then the key. The first one that fails turns
requests off (with accounts off the request routes answer `accounts_disabled`); polling off logs no
reason, the others log one line.

```yaml
polling:
  enabled: true
  mqtt_hosts: [mqtt1.example.com]
```

Pause, exclusions and blocked observers can also change at runtime through
`/api/v1/admin/polling`, with no restart. Config and runtime exclusions are added together and
may name at most 16 different repeaters between them; the admin route refuses a list that would
go over.

## MCP endpoint

The `mcp` block turns on the read-only [MCP endpoint](mcp.md) at `/mcp`. It is optional and off by
default. Your reverse proxy must also forward `/mcp` to beacon-server; see
[Reverse proxy](proxy.md#mcp).

| Key | Default | What it does |
|---|---|---|
| `enabled` | `false` | Serve `/mcp`. While it is off the path answers `404`. |
| `keys` | none | Named callers. With any key set the endpoint is private and every request needs one. Each entry has a `name` (1 to 32 of `a-z`, `0-9`, `-`, `_`), a `key` of at least 32 characters with no whitespace, and an optional `requests_per_minute`. Keys can also come from `BEACON_MCP_KEYS`. |
| `requests_per_minute` | `120` | Budget per client in a one-minute window: per key in private mode, per IP address otherwise. A request costs one and so does each lookup it makes. |
| `max_concurrent` | `16` | Tool calls and resource reads running at once, all clients together. |
| `max_concurrent_per_client` | `8` | The same, for one client. |
| `allowed_origins` | none | Extra browser origins, as `scheme://host[:port]` with no path, that may call `/mcp`. |
| `subscriptions.enabled` | `true` | Offer change notices for nodes and observers. |
| `subscriptions.traffic` | `false` | Also offer them for packets and channels. |
| `subscriptions.max_streams` | `64` | Open notice streams, all clients together. |
| `subscriptions.max_streams_per_client` | `4` | Open notice streams for one client. |
| `subscriptions.max_duration` | `30m` | How long one stream may stay open, 1m to 24h. |
| `subscriptions.debounce` | `500ms` | At most one notice per resource in this interval, 0 to 10s. |

```yaml
mcp:
  enabled: true
  keys:
    - name: discord-bot
      requests_per_minute: 600
```

with the key itself in `.env`:

```
BEACON_MCP_KEYS=discord-bot:<64 hex characters>
```

The section is checked even while `enabled` is false. These stop startup: a key shorter than 32
characters or with whitespace in it, a key or a name used twice, a name with other characters, a
count outside 1 to 100000, a duration outside its range, an origin with a path, and a
`BEACON_MCP_KEYS` entry that is not `name:key`. A key written in `config.yaml` is copied into
[backups](backup-archive.md) with the rest of the file, so prefer the environment variable.

## Atlas size

The `atlas` block sets how many cards one [Atlas](../../user/atlas.md) holds. It is optional.

| Key | Default | Range | What it does |
|---|---|---|---|
| `limit` | `20` | 1 to 100 | The most cards in one Atlas, in the browser or synced to an account. Anything outside the range stops startup. |

```yaml
atlas:
  limit: 30
```

Clients read it from `limits.atlas` in [Server info](../api-contract.md#server-info). Lowering it deletes nothing: an Atlas
already over the new cap still loads, but takes no new cards, and a signed-in user cannot sync it until they remove some.

## Display units

The `display` block sets the units this instance shows. It is optional and the same for every user.

| Key | Default | What it does |
|---|---|---|
| `temperature_unit` | `c` | `c` or `f`. Case does not matter. Anything else stops startup. |
| `distance_unit` | `metric` | `metric` or `imperial`. Case does not matter. Anything else stops startup. |

```yaml
display:
  temperature_unit: f
  distance_unit: imperial
```

Clients read both from `display` in [Server info](../api-contract.md#server-info). On `f`, the web and the app show temperatures in degrees F, and [alert](alerts.md) mail and push text give temperatures in F. Users also type and see temperature alert limits in whole degrees F. On `imperial`, the web map's scale bar shows miles and feet; the app shows no distances yet. The API does not change: it still stores and sends Celsius and metric.

## Advanced statistics

Leave `analytics.advanced.enabled` off unless another service needs the extra statistics.
The ordinary stats pages work without them. To collect hourly summaries and advertiser totals
locally, add `advanced` to the existing `analytics` block in `config.yaml` and restart the server.

```yaml
analytics:
  advanced:
    enabled: true
    export: false
```

The worker keeps results in PostgreSQL. Allow space for staging tables, temporary files and
WAL. Start with the defaults and watch the logs for `advanced statistics backlog` before
adding packet analysis. The settings below are under `analytics.advanced`.

| Key | Default | What it does |
|---|---|---|
| `enabled` | `false` | Collect advanced statistics. |
| `retention` | `720h` | Keep completed batches for 1 to 8,784 hours. |
| `staging` | `96h` | Keep temporary inputs for 1 to 744 hours. |
| `jobs_per_pass` | `6` | Attempt 1 to 120 jobs per pass. |
| `budget` | `5m` | Time shared by the jobs in one pass, from `1s` to `1h`. |
| `packets` | `false` | Stage packet and hearing data for regional, load and traffic reports. Requires at least `80h` each for `staging` and `retention`. |
| `paths`, `requests`, `comparisons` | `false` each | Add path analysis, request timing or traffic comparisons. Each requires `packets: true`. |
| `missing_request_ms` | `0` | Estimated airtime for a missing discovery request in comparisons, up to 60,000 ms. Zero omits the estimate. |
| `rules` | `[]` | Classify decoded channel messages by channel ID and case-sensitive literal prefix. The first match wins. |
| `export` | `false` | Make completed batches available to an authenticated reader. Requires collection and a separate key. |
| `public_labels` | `false` | Include public advertiser names and candidate lists in the results. |

A rule looks like `{id: station, channel_id: 7, prefix: "station/"}`. Use up to 16 rules,
each with a unique ID of 1 to 40 ASCII letters, digits, hyphens or underscores, a positive local
channel ID and a nonblank prefix of at most 64 bytes.

For [export](../api-contract.md#advanced-statistics-export), set `export: true` and put
`BEACON_STATISTICS_KEY` in the server's `.env`. Generate a separate value with
`openssl rand -hex 32`. Use at least 32 characters with no spaces, tabs, line breaks or commas.
If the key is missing, invalid or the same as the admin key, the export routes stay off.
Recreate the app container with `docker compose up -d --force-recreate app` after editing
`.env`. Send the key only over HTTPS and keep it out of browser settings.

To stop collection and export, set `enabled: false` and restart. Cleanup continues for
previously collected data. Keep the retention settings in place until that data expires.
