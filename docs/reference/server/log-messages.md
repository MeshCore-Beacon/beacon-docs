# Log messages

What the messages in `docker compose logs app` mean. For problems you can see on the site, start with
[Troubleshooting](../../admin/maintain/troubleshooting.md).

## Startup errors

Beacon refuses to run with a setting it cannot honour. The message names the key:

| Message | Fix |
|---|---|
| `scope "x" needs a region` | Add `region: <slug>` to that `scopes:` entry. |
| `scope "x" region "y" is not a configured region` | Use a slug that appears under `regions:`. |
| `netip.ParsePrefix("10.0.0.5"): no '/'` | Write `10.0.0.5/32`, not `10.0.0.5`. An empty entry fails with `server.trusted_proxies[0] must be a valid CIDR` instead. |
| `packets.retention must be at least 24h` | Raise it. Same for `analytics.rollup_retention`. |
| `meshmapper.scopes.refresh_interval must be between 1h and 24h` | Set it inside that range. Repeaters is also 1h to 24h; zones and channels intervals are 24h to 168h. |
| `nodes.mark_foreign requires an iatas.*.borderFile or meshmapper.zones` | Add a border source or turn `mark_foreign` off. |
| `not a well-formed GeoJSON Feature`, `ring 0 is not closed`, `geometry must be Polygon or MultiPolygon` | The border file is invalid. It must be a single GeoJSON Feature with a closed Polygon or MultiPolygon in longitude, latitude order. |
| `log level must be debug, info, warn or error` | Check `log.level` and `LOG_LEVEL`. `log format must be text or json` is the same for format. |
| `auth.api_key / BEACON_API_KEY must be at least 16 characters` | Use a longer key, with no whitespace inside it. |
| `invalid polling configuration`, for example `polling.mqtt_hosts: required when polling.enabled is true` | Fix the key the error names. See [Repeater polling](config-file.md#repeater-polling). |
| `invalid accounts configuration`, for example `mail.host: required when accounts.mode is local` or `DOMAIN: required when accounts.mode is local` | Fix the key the error names. See [User accounts](config-file.md#user-accounts). |
| `accounts.smtp has moved: put those settings in a top-level mail block` | Move the block. It stops startup even with `accounts.mode: off`. |
| `invalid alerts configuration`, for example `alerts.push.id: required when alerts.push.enabled is true` | Fix the key the error names. See [Alerts](alerts.md#turn-them-on). |
| `alerts.delivery has been replaced: set alerts.email.enabled and alerts.push.enabled instead` | Replace the old key with the two switches. |
| `invalid secret key` | `BEACON_SECRET_KEY` is set but not usable. See [Turn it on](telemetry-requests.md#turn-it-on). |
| `DOMAIN: "..." is not a usable public address; use a plain host name`, or `DOMAIN: the public address must have no path, query, fragment or credentials` | With accounts on, `DOMAIN` (or `WEB_DOMAIN`) must be one host name, with an optional port. A Caddy address such as `:80`, or a list of hosts, does not work. |
| `DOMAIN: required when polling.foreign_claims is check`, or `polling.foreign_claims must be off or check` | Set `DOMAIN` in the server's environment, or fix the key. This is checked even with `polling.enabled: false`. |
| `invalid broker name`, with `MQTT_BROKER_1_NAME must be 1 to 64 characters of a-z, 0-9, underscore or hyphen` or `MQTT_BROKER_1_NAME and MQTT_BROKER_2_NAME must differ` | Fix the name in `.env`. |
| `MQTT_BROKER_1_REBROADCAST must be true or false` | Set it to `true` or `false`, or remove it. |

## Push messages

Look for `component=alerts` in `docker compose logs app`.

| Message | Meaning |
|---|---|
| `push server hello failed: alert push notifications will be retried` | Beacon could not reach the push server or was not accepted. Check `alerts.push.id` and `BEACON_PUSH_SECRET`, and that the host can reach the push server. |
| `push server reports this server is <status>: alert push notifications cannot be sent` | The registration is not active. Check it where you registered the server. |
| `this server is banned from the push server: alert push notifications cannot be sent` | Contact the push server's operator. |
| `the push server terms have changed: review and accept them where you registered this server` | Accept the new terms. |
| `push server rate limited this server: alert push notifications wait` | The server is over its quota. Notices are held, not dropped, until the time in `until`. |
| `push server refused this server: alert push notifications will be retried`, `alert push not sent` | One send failed and is retried. The `err` field says why. |

A startup `WARN` that `BEACON_PUSH_CREDENTIALS is unused since 2.3.0` means the old Firebase key
is still in `.env`; remove it. A phone is registered for push when its user signs in on the
app, so someone who has not signed in there gets none. See [Push](alerts.md#push).

## MeshMapper messages

Read `docker compose logs app` for `component=meshmapper`, `meshmapper.zones`,
`meshmapper.scopes`, `meshmapper.channels`, or `meshmapper.repeaters`. Refresh records include `last_error`,
`next_attempt`, and, for regional imports, `checked_at`.

| Message | Fix |
|---|---|
| `unconfigured: MeshMapper API key is missing` | Set `MESHMAPPER_API_KEY` in the backend environment. An explicitly empty environment value overrides a YAML key. |
| `unconfigured: MeshMapper API key contains invalid characters` | Re-enter the key supplied by your local MeshMapper regional or grouped-region admin; remove embedded whitespace or control characters. |
| `authentication failed (HTTP 401)` | Check that you are using the correct regional or grouped-region API key and that MeshMapper Server supports `X-API-Key`. Do not use the mobile App key. |
| `permission denied (HTTP 403)` | Ask the MeshMapper admin to check access to the requested API and IATA. A group key needs every member IATA, including members added by `import_groups`. |
| `HTTP 429` or `HTTP 503` | Wait until `next_attempt`. Beacon honours longer `Retry-After` delays and its existing refresh limits. Do not shorten polling intervals or repeatedly restart to force a request. |

After changing `.env`, run `docker compose up -d --force-recreate app` from the backend
deployment folder. A plain restart does not reload container environment variables.
Persisted backoff still applies after a restart. Never paste the key into logs, URLs, or
support messages.

Beacon keeps the last successful cached data and freshness timestamp after a failed
refresh, including an authentication failure. It does not replace imports with empty
lists or retry anonymously. See [MeshMapper API key](environment.md#meshmapper-api-key)
for setup and rollout requirements.
