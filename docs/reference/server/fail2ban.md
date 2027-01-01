# Abuse controls and fail2ban

To block a single address, see [Block unwanted visitors](../../admin/security/block-clients.md).

Requests are logged first. beacon-server then answers clients over its rate limit with `429`, and
fail2ban blocks the ones that keep going at the firewall. Many mobile users share one address
behind their carrier, so the thresholds are high and the bans short.

Use the files that match your proxy:

| Shape | Edge | Files |
|---|---|---|
| Caddy in Docker (type 1, e.g. dev.meshcore.ca; the type 2 server host has the same Caddy files under `docker-deployment-type2/server/`) | `docker-deployment-type1/data/Caddy/…` | `config-examples/fail2ban/caddy/` |
| Host Apache in front of the containers (analyzer.meshmapper.net) | `config-examples/apache/analyzer-vhost.snippet.conf` | `config-examples/fail2ban/apache/` |

## 1. Access log, client address and block list

=== "Caddy"

    `Caddyfile.proxy` writes a JSON access log to `data/Caddy/logs/access.json`, overwrites
    `X-Real-IP` with the connecting address on the way to the app, and 403s anything listed in
    `data/Caddy/conf.d/blocklist.caddy`. beacon-server takes the client IP only from `X-Real-IP`, and only
    when the request comes from an address in `server.trusted_proxies` (the compose subnet,
    `172.30.0.0/24`); it drops `X-Forwarded-For` and `True-Client-IP` from every request. With
    `trusted_proxies` empty, every client is keyed by Caddy's address and shares one rate limit. The compose
    file mounts `conf.d` and `logs`; new mounts need one `docker compose up -d caddy`, after that:

    ```bash
    docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile
    docker compose exec caddy caddy reload   --config /etc/caddy/Caddyfile
    ```

=== "Apache"

    Apply the snippet to the `*:443` vhost and create `/etc/apache2/beacon-blocklist.conf`
    and `/etc/apache2/beacon-blocklist-ua.conf`, then `apachectl configtest && systemctl reload apache2`.

**Behind a CDN** (e.g. Cloudflare) the edge sees the CDN's addresses: follow the note at the top of
`Caddyfile.proxy` so the app and the block list see the real client. The firewall jails can't help
there (every connection comes from the CDN, so a ban hits all users); block at the CDN instead.

**Two ways to block.** By source IP (`remote_ip` / `Require not ip`) or by User-Agent signature
(`@blocked_ua` / `SetEnvIfNoCase`). A scraper that identifies itself, like the
`mesh.example.net status-checker` client in this example, is better blocked by UA: it survives an
IP change and leaves the operator's own browser alone. Both apply to `/api/*`, `/ws` and `/mcp` only.

Smoke test on either box (the app's request log line must show your real IP as `client_ip`, not 1.2.3.4):

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H 'True-Client-IP: 1.2.3.4' -H 'X-Real-IP: 1.2.3.4' https://$DOMAIN/api/v1/scopes
docker compose logs --tail 5 app
```

## 2. fail2ban

Three jails per box, same thresholds:

| Jail | Counts | Trips at | Why |
|---|---|---|---|
| `beacon-api-flood` | every `/api/` request | 900 in 60 s | a browser session peaks ~150 in its first 30 s (auto-chained pages), then ~2/min; 15 req/s for a full minute is no browser |
| `beacon-api-429` | `/api/` responses with status 429 | 300 in 10 min | only fires on clients that keep hammering through the server's throttle |
| `beacon-api-sustained` | every `/api/` request | 1,000 in 1 h | a paced scraper (the day-0 Pi ran ~135/min for hours) never trips the flood rule; real sessions peak ~300/h |

All three use `backend = polling` (the Debian default `systemd` cannot tail files) and a flat 10 min ban.
The jail files expect the log at `/opt/docker/beacon/data/Caddy/logs/access.json` (Caddy) or
`/var/log/apache2/analyzer-ssl-access.log` (Apache); change `logpath` in `jail.d/beacon-http.conf`
if yours is elsewhere. Install from `config-examples/fail2ban/caddy/` or
`config-examples/fail2ban/apache/`, whichever matches the box ([the jail files](example-files.md#fail2ban-jails)):

```bash
sudo cp filter.d/*.conf /etc/fail2ban/filter.d/
sudo cp jail.d/beacon-http.conf /etc/fail2ban/jail.d/
# Caddy box only: the ban chain must come up after dockerd
sudo install -D fail2ban.service.d/after-docker.conf /etc/systemd/system/fail2ban.service.d/after-docker.conf
sudo systemctl daemon-reload && sudo systemctl restart fail2ban
sudo fail2ban-regex <logpath> /etc/fail2ban/filter.d/beacon-api-flood.conf   # date hits > 0, matches == /api/ lines
sudo fail2ban-client status beacon-api-flood
```

!!! warning "Observe first"

    Both jail files ship with `banaction = dummy`. Would-be bans land in
    `/var/run/fail2ban/fail2ban.dummy`. Run it for 3 to 7 days. Every IP there must be an obvious scraper, otherwise raise `maxretry`.

**Enforce.** Caddy box: traffic to Docker-published ports is DNAT'ed through the FORWARD path, which
the default nftables action (input hook) never sees, so switch to
`banaction = nftables[type=allports, protocol="tcp,udp", chain=f2b-forward, chain_hook=forward]`
(a second chain in the existing `f2b-table`;
`iptables-allports[chain=DOCKER-USER, protocol="tcp,udp"]` is equivalent). The action bans TCP
only by default; `protocol="tcp,udp"` also stops a banned address reaching Caddy over HTTP/3 on
UDP 443. Apache box: remove the `dummy` line, the inherited nftables input-hook action works
because Apache listens on the host.
Then:

```bash
sudo fail2ban-client reload
sudo nft list table inet f2b-table          # addr-set-beacon-api-flood present
sudo fail2ban-client set beacon-api-flood banip <phone-on-cellular>   # site unreachable from it
sudo fail2ban-client set beacon-api-flood unbanip <phone-on-cellular>
```

beacon-server's own per-IP limit (`ratelimit.requests_per_minute`, 600 by default) answers first
with 429s; the flood `maxretry` of 900 sits 1.5× above that allowance, so only a client that keeps
going after its 429s gets banned (the web app waits out Retry-After). Re-derive it if you change the
server limit. Consider `bantime.increment` only after a clean week.

### MCP endpoint

The three jails above match `/api/` only. The optional [MCP endpoint](mcp.md) at `/mcp`
has two of its own, in the same jail files and with the same conventions (observe mode first, flat
10 min ban):

| Jail | Counts | Trips at | Why |
|---|---|---|---|
| `beacon-mcp-flood` | every `/mcp` request | 1,800 in 60 s | 30 requests a second for a full minute; three times a 600-a-minute key's allowance |
| `beacon-mcp-429` | `/mcp` responses with status 429 | 600 in 10 min | one throttled request a second for ten minutes: a client that never backs off |

They are loose on purpose, and there is no hourly jail for `/mcp`. An assistant that reaches you
through a model provider arrives from that provider's addresses, shared with every other user of
that provider, so one IP can be many unrelated people. Banning it cuts them all off, your own bot
included. beacon-server's limits (`mcp.requests_per_minute`, per key in private mode) are the real
control; these jails only stop a client that ignores them at volume.

Before you enforce them:

- Add the address ranges of the provider your own bot uses to `ignoreip`, if it publishes them.
- If you raise a key above 600 requests a minute, raise the flood `maxretry` to about three times
  the largest key.
- In public mode, all assistants behind one provider share one `mcp.requests_per_minute` budget.
  When it is spent they all get 429s, and `beacon-mcp-429` counts every one. Watch the dummy log
  for a week first, and leave that jail in observe mode if a provider address shows up there.

`filter.d/beacon-mcp-auth.conf` matches `/mcp` requests refused for a missing or wrong key (401).
No jail ships for it. A stranger can send keyless requests through the same provider your bot
uses; the 401s come from the shared addresses, and a jail would ban your bot along with them. A
401 costs the server almost nothing. Add a jail for it only if every legitimate caller has its own
fixed address, and list those in `ignoreip`.

## 3. Finding scrapers by hand

=== "Caddy"

    Caddy JSON (`LOG=/opt/docker/beacon/data/Caddy/logs/access.json`):

    ```bash
    # top IPs, last hour
    jq -r 'select(.ts > (now-3600)) | .request.remote_ip' "$LOG" | sort | uniq -c | sort -rn | head -20
    # IPs with >200 /api/ hits and zero /ws upgrades, last 24h (the SPA always opens a socket)
    jq -r 'select(.ts > (now-86400)) | [.request.remote_ip, (.request.uri|startswith("/api/")|tostring), (.request.uri=="/ws"|tostring)] | @tsv' "$LOG" \
     | awk -F'\t' '{a[$1]+=($2=="true"); w[$1]+=($3=="true")} END {for (ip in a) if (a[ip]>200 && w[ip]==0) print a[ip], ip}' | sort -rn | head
    # IPs asking limit= above 200 (the SPA never does)
    jq -r '(.request.uri|capture("[?&]limit=(?<n>[0-9]+)")?) as $c | select($c != null and ($c.n|tonumber) > 200) | .request.remote_ip' "$LOG" | sort | uniq -c | sort -rn | head
    # Referer / Origin hosts hitting /api/ (a reverse-proxying site usually forwards its visitors' Referer)
    jq -r 'select(.request.uri|startswith("/api/")) | [(.request.headers.Referer[0] // "-"), (.request.headers.Origin[0] // "-")] | @tsv' "$LOG" \
     | sed -E 's#(https?://[^/[:space:]]+)[^[:space:]]*#\1#g' | sort | uniq -c | sort -rn | head -30
    # IPs with >50 /api/ hits and no SPA/asset fetch, last 24h (a native app looks like this too)
    jq -r 'select(.ts > (now-86400)) | [.request.remote_ip, (.request.uri|startswith("/api/")|tostring), ((.request.uri|startswith("/api/")|not) and .request.uri!="/ws"|tostring)] | @tsv' "$LOG" \
     | awk -F'\t' '{a[$1]+=($2=="true"); s[$1]+=($3=="true")} END {for (ip in a) if (a[ip]>50 && s[ip]==0) print a[ip], ip}' | sort -rn | head
    # peak /api/ requests per IP per minute: calibrate maxretry / the server limit at ~3x the largest legitimate bucket
    jq -r 'select(.request.uri|startswith("/api/")) | "\(.request.remote_ip) \((.ts/60)|floor)"' "$LOG" | sort | uniq -c | sort -rn | head -20
    # spoof attempts (client-sent IP headers are logged as received)
    jq -r 'select(.request.headers["True-Client-IP"] or .request.headers["X-Real-IP"]) | [.request.remote_ip, (.request.headers["True-Client-IP"][0]//"-")] | @tsv' "$LOG" | sort | uniq -c | sort -rn | head
    ```

=== "Apache"

    Apache combined (`LOG=/var/log/apache2/analyzer-ssl-access.log`, run with sudo; `$7` is the request
    path, `$11` the quoted Referer):

    ```bash
    awk '{print $1}' "$LOG" | sort | uniq -c | sort -rn | head -20
    awk '$7 ~ /^\/api\// {a[$1]++} $7=="/ws" {w[$1]++} END {for (ip in a) if (a[ip]>200 && !(ip in w)) print a[ip], ip}' "$LOG" | sort -rn | head
    awk '$7 ~ /^\/api\/.*[?&]limit=/ {match($7,/[?&]limit=[0-9]+/); n=substr($7,RSTART+7,RLENGTH-7); if (n+0>200) print $1}' "$LOG" | sort | uniq -c | sort -rn | head
    awk '$7 ~ /^\/api\// {print $11}' "$LOG" | sed -E 's#"(https?://[^/"]+).*#\1#' | sort | uniq -c | sort -rn | head -30
    awk '$7 ~ /^\/api\// {a[$1]++} $7 !~ /^\/api\// && $7!="/ws" {s[$1]++} END {for (ip in a) if (a[ip]>50 && !(ip in s)) print a[ip], ip}' "$LOG" | sort -rn | head
    awk '$7 ~ /^\/api\// {print $1, substr($4,2,17)}' "$LOG" | sort | uniq -c | sort -rn | head -20
    ```

A site that reverse-proxies the API shows up as one high-volume, API-only IP with no `/ws` and
usually a foreign Referer. Put it in the block list and reload.

Operations: `fail2ban-client status <jail>`, `fail2ban-client get <jail> banip --with-time`,
`fail2ban-client set <jail> unbanip <ip>`, `fail2ban-client reload <jail>` after editing a filter.
