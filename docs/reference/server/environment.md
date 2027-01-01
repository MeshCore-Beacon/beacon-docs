# Environment variables

Secrets and addresses go in environment variables. The Docker deployments read them from `.env`.
Everything that describes your network goes in [config.yaml](config-file.md).

## Server environment variables

beacon-server reads these at startup. A missing value that the server needs is logged as a
warning, and the first thing that needs it fails (ingest fails to connect, the database fails
to open).

| Variable | Default | What it does |
|---|---|---|
| `POSTGRES_DSN` | none, required | PostgreSQL connection string, for example `postgres://beacon:password@db:5432/beacon?sslmode=disable`. In the Docker stack the password must match `POSTGRES_PASSWORD` in `docker-compose.yml`. |
| `REDIS_ADDR` | unset | Redis `host:port`. Leave it unset to run without the cache; every read then goes to PostgreSQL. |
| `REDIS_PASSWORD` | unset | Redis password, if the server has one. |
| `REDIS_DB` | `0` | Redis database index. |
| `LISTEN_ADDR` | `:8080` | Address and port the HTTP server listens on. |
| `CONFIG_PATH` | `config.yaml` | Path to the YAML config file. Beacon starts without one, with every setting at its default. |
| `MQTT_BROKER_1_URL` | unset | WebSocket URL of your first MeshCore MQTT broker, for example `wss://mqtt1.example.com:443`. |
| `MQTT_BROKER_1_USERNAME` | unset | Subscriber username for broker 1. See [Brokers and topics](mqtt.md) for the account type you need. |
| `MQTT_BROKER_1_PASSWORD` | unset | Subscriber password for broker 1. |
| `MQTT_BROKER_2_URL`, `_USERNAME`, `_PASSWORD` | unset | The same for an optional second broker. A packet heard through both brokers is stored once. |
| `MQTT_BROKER_1_NAME`, `MQTT_BROKER_2_NAME` | `mqtt1`, `mqtt2` | The name each broker is stored and shown under: on a packet's brokers, an observer's brokers, the broker filter and `GET /brokers`. 1 to 64 characters of `a-z`, `0-9`, `_` or `-`; the two must differ. Anything else stops startup. Data received before a change keeps its old name: a packet for good, an observer's broker list until the old name is 30 days unseen. |
| `MQTT_BROKER_1_REBROADCAST`, `MQTT_BROKER_2_REBROADCAST` | unset | `true` when that broker is a rebroadcaster. Beacon then connects to it with MQTT 5 and reads the source of each message. Unset or empty means `false`; a value that is not a boolean stops startup. See [Behind a rebroadcaster](#behind-a-rebroadcaster). |
| `DOMAIN` | unset | The host observers and browsers reach the server at. The Docker stacks already set it for Caddy; the server reads the same value. Needed for [user accounts](config-file.md#user-accounts) and for `polling.foreign_claims: check`. One host name, with an optional port; a scheme or trailing slash left on it is dropped. |
| `WEB_DOMAIN` | unset | The web app's host when it is not `DOMAIN` (two servers). Used for the links in mail and for the origin check on signed-in requests. |
| `BEACON_API_KEY` | unset | Bearer key for `/api/v1/admin/*`. When set, even to an empty string, it replaces `auth.api_key` from the config file. See [Admin API key](#admin-api-key). |
| `MESHMAPPER_API_KEY` | unset | Regional or grouped-region key for enabled MeshMapper imports. When set, even to an empty string, it replaces `meshmapper.api_key`. Missing keys leave imports unconfigured while Beacon keeps running. See [MeshMapper API key](#meshmapper-api-key). |
| `BEACON_MCP_KEYS` | unset | Keys for the [MCP endpoint](mcp.md) in private mode, as `name:key` pairs separated by commas. Adds to `mcp.keys`; a name already in the file takes the key from here. See [config.yaml](config-file.md#mcp-endpoint). |
| `BEACON_STATISTICS_KEY` | unset | Dedicated bearer key for the [advanced statistics export](config-file.md#advanced-statistics). Without it the export routes stay off. |
| `BEACON_SECRET_KEY` | unset | 32 random bytes in base64. Seals the guest passwords of [telemetry requests](telemetry-requests.md). See [BEACON_SECRET_KEY](#beacon_secret_key). |
| `BEACON_PUSH_SECRET` | unset | The Push secret from registering the server with the push server. Required when `alerts.push.enabled` is true; has no YAML key. See [Alerts](alerts.md#push). |
| `BEACON_SMTP_PASSWORD` | unset | Password for `mail.username`. Read only when `accounts.mode` is `local`; it has no YAML key. See [User accounts](config-file.md#user-accounts). |
| `BEACON_PORTAL_SECRET` | unset | This server's client secret at the sign-in portal. Required when `accounts.mode` is `portal`, where a missing one stops startup; it has no YAML key. See [User accounts](config-file.md#user-accounts). |
| `LOG_LEVEL` | `info` | `debug`, `info`, `warn` or `error`. Overrides `log.level`. Anything else stops startup. |
| `LOG_FORMAT` | `text` | `text` or `json`. Overrides `log.format`. Anything else stops startup. |
| `BEACON_CPU_PROFILE_DIR`, `BEACON_CPU_PROFILE_UNTIL` | unset | Enable a bounded CPU capture in production. See [CPU profiling](../large/profiling.md). |
| `PGDATABASE` | unset | Used only by the admin backup export. See [Backup archive](backup-archive.md). |

## Web environment variables

The web container reads these every time it starts and writes them to `/config.js`, which the
browser loads fresh on each visit. To change one, edit `.env` and run `docker compose up -d web` (`beacon-web` in the two-server setup).
Visitors get the new values on their next page load. Any characters are fine in values.

| Variable | Required | What it does |
|---|---|---|
| `VITE_API_BASE` | yes | REST base URL as the browser sees it, for example `https://beacon.example.com/api/v1`. It must be the public address, never `localhost`. |
| `VITE_WS_URL` | yes | WebSocket URL as the browser sees it, for example `wss://beacon.example.com/ws`. |
| `VITE_MAP_CENTER`, `VITE_MAP_ZOOM` | no | Fallback map view as decimal `lat,lon` and a zoom from 0 to 22, used before airports load or when the selected region has no location. Unset is a world view. |
| `VITE_DISABLED_TABS` | no | Comma-separated tabs to hide. Options: `Packets,Channels,Map,Nodes,Observers,Routes,Traces,Analytics,Atlas`. |
| `VITE_ENABLED_THEMES` | no | Comma-separated theme ids. When set, only these themes are offered. Listing `meshmapper_dark` or `meshmapper_light` is the only way to enable those two. |
| `VITE_APP_NAME` | no | Wordmark text in the top left. Default `BEACON`. The server also reads it as the instance name in the mail it sends: the sender name (when `mail.from` is a bare address), the subjects and the bodies. Unset, blank or `BEACON` in any case reads as `Beacon` in mail; other values are used as written, with control characters removed, spaces collapsed and the length capped at 60 characters. The server container must receive the variable too, which it does when it shares the web container's `.env`. |
| `VITE_SKIP_SPLASH` | no | `true` skips the once-per-session loading splash. |
| `VITE_BANNER` | no | Notice shown above the header on every page, for example on a test instance. `[label](url)` and bare URLs become links. |

## Deployment variables

These are read by `docker-compose.yml` and Caddy. The server reads `DOMAIN` and `WEB_DOMAIN` too
(see above); the rest it does not.

| Variable | Used by | What it does |
|---|---|---|
| `DOMAIN` | Caddy and the server, both deployments | The public hostname Caddy serves and requests a certificate for. |
| `WEB_DOMAIN` | Caddy and the server, type 2 server host only | The web frontend's hostname. The supplied proxy redirects requests there except for `/api/*`, `/ws`, `/mcp` and `/.well-known/beacon-push`. |
| `BEACON_WEB_IMAGE` | type 2 web host | The image to run, for example `ghcr.io/meshcore-beacon/beacon-web:2.3`. Keep its `X.Y` equal to the server's. |
| `POSTGRES_PASSWORD` | the `db` service | Set in `docker-compose.yml`, not `.env`. It must match the password inside `POSTGRES_DSN`. |

## Admin API key

The `/api/v1/admin/*` endpoints need `Authorization: Bearer <key>`. Everything else, including
the WebSocket, is public.

- Set the key with `BEACON_API_KEY` or `auth.api_key`. If the environment variable is set, it
  wins, and setting it to an empty string turns admin access off even if the file has a key.
  Beacon never generates a key for you; `openssl rand -hex 32` makes a good one.
- The key must be at least 16 characters with no whitespace inside it. Surrounding whitespace
  is trimmed. A key that breaks these rules stops startup. Changing the key needs a restart.
- With no key, admin requests return `503`. A missing, wrong or duplicated header returns `401`.
- Send the key only in the header, never in a URL or body, and keep it out of source control
  and logs.

## MeshMapper API key

MeshMapper APIs require either a regional API key or a grouped-region API key covering
multiple regions. Your local MeshMapper regional or grouped-region admin can generate
these keys. Request a key for the APIs Beacon uses, covering your IATA or every member IATA
in your group, including members added by `meshmapper.zones.import_groups`.

Set `MESHMAPPER_API_KEY` in the deployment's private `.env` or backend environment. Each
Beacon deployment can use a different key. It overrides `meshmapper.api_key` in
`config.yaml`, even when the environment value is empty. Both examples leave the key empty.
Do not use the mobile app's App key, `BEACON_API_KEY`, or a Coverage API key for this setting.
Never put it in a `VITE_*` value, browser configuration, logs, or git.

After changing `.env`, recreate the backend container from the deployment folder
(`docker-deployment-type2/server` for the two-server setup):

```bash
docker compose up -d --force-recreate app
```

A plain `docker compose restart app` does not load changed container environment variables.
If you use the YAML setting instead, restarting Beacon is enough. Prefer the environment
setting when using [backups](backup-archive.md): exports refuse a nonempty
`meshmapper.api_key` in the saved YAML so the key cannot enter a download.

Beacon sends `X-API-Key` to `get_zones.php`, `get_geojson.php`, `get_scopes.php`,
`get_channels.php`, and `get_repeaters.php`. Requests use trusted HTTPS MeshMapper
endpoints and do not follow redirects. `get_zones.php` still needs its `country` parameter;
a key covering multiple regions does not change the request shape or remove rate limits.
IP exemptions are not authentication.

With no key, MeshMapper imports report unconfigured and make no requests. Beacon keeps
running and restores saved imports. Failed refreshes keep the last successful cached data
and its freshness timestamp; 401 reports authentication failure and 403 reports permission
failure, without falling back to anonymous requests. Existing backoff and longer
`Retry-After` delays on 429/503 remain in effect. See
[MeshMapper troubleshooting](../../admin/maintain/troubleshooting.md#meshmapper-imports-are-unconfigured-or-stale).

### Coordinate the MeshMapper rollout

Before enforcement, confirm with the MeshMapper admin that Server supports `X-API-Key`,
that the key covers the required APIs and IATAs, and that these calls do not consume Coverage
quota. Header support must not be assumed deployed. The first four endpoints can require
keys before the app rollout; repeater enforcement waits for app 1.4.1 and its forced update.
Key issuance, permissions, quotas, and enforcement switches are handled in MeshMapper Server.

Existing `coverage.php` consumers keep their own keys, scopes, quotas, and supported
`?key=` authentication. Do not move them to header-only authentication without confirmed
server support; Beacon's importer does not call `coverage.php`.

## BEACON_SECRET_KEY

`BEACON_SECRET_KEY` seals the guest passwords users enter for [telemetry requests](telemetry-requests.md)
before they are stored (AES-256-GCM). Generate it once:

```bash
openssl rand -base64 32
```

Put it in `.env` as `BEACON_SECRET_KEY=...`. It must decode to exactly 32 bytes (standard or URL
base64, padded or not). The key is read only after the other gates pass (`polling.enabled` on,
`polling.requests_per_user` above `0`, accounts on). Then a value that is not valid stops startup;
when any of those gates fails, a malformed key is ignored and Beacon starts. When the key is unset,
Beacon starts with telemetry requests off and logs why (except with polling off, which logs no
reason). See [Requested telemetry](telemetry-requests.md#turn-it-on).

Back it up with your other secrets. If you lose it or change it, stored passwords cannot be opened:
Beacon stops sending those repeaters' passwords to observers and logs "requested password does not
open". Users enter their guest passwords again, which seals them under the new key. Requests that
use no password are not affected. Nothing else Beacon stores is sealed with it, so it does not
protect or affect accounts, sessions or any other data.

## Behind a rebroadcaster

A rebroadcaster is a broker that forwards messages from other MeshCore brokers and tags each one
with the broker it originally came from:

```text
observers -> MeshCore broker -> rebroadcaster <- Beacon subscribes here
```

Set `MQTT_BROKER_1_REBROADCAST=true` (or `_2_`) for such a broker. Leave it unset for a MeshCore
broker that observers publish to directly; nothing about that connection changes.

- With it set, Beacon connects to that broker with MQTT 5, the only version that carries the tags.
  A broker that refuses MQTT 5 is logged as an error and retried. Beacon does not fall back to the
  older protocol, because it would then lose the source of every message without saying so.
- Over `ws://` or `wss://` this needs server 2.3.2 or later. Server 2.3.1 connects and is then
  dropped by mosquitto 2.1 on subscribe, every 5 seconds, and ingests nothing.
- The rebroadcaster must leave topic and payload unchanged and set two MQTT 5 user properties on
    every message it forwards:

    | Property | Value |
    |---|---|
    | `source-broker` | A short name for the source broker: `a-z`, `0-9`, `_` or `-`, up to 64 characters. For example `letsmesh`. |
    | `source-host` | The host the message arrived on, lowercase, no port. For example `mqtt.example.net`. |

- `source-broker` becomes the broker name shown for packets and observers, in place of this
  connection's own name (`mqtt1`, `mqtt2`, or its `MQTT_BROKER_n_NAME`). `source-host` is what
  [`polling.foreign_claims: check`](config-file.md#repeater-polling) compares with `polling.mqtt_hosts` for a
  claim from older observer firmware.
- A message without the properties is still accepted and shows the connection's own name. A value
  that does not fit is ignored. If a property appears twice the first one counts.
- Only the rebroadcaster should be able to publish to that broker. Anyone who can publish to it can
  set the properties.
- Each rebroadcaster connection accepts at most 256 different `source-broker` names. Past that, new
  names are recorded under the connection's own name and an error is logged once for that connection.
