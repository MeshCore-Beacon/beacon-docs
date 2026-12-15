# Reverse proxy

However you front Beacon, the proxy has the same three jobs:

- Send `/api/*`, `/ws` and `/.well-known/beacon-push` to beacon-server (port `8080`) and everything
  else to beacon-web. Add `/mcp` if you turn on the [MCP endpoint](#mcp). The last one is the push server's daily [domain check](alerts.md#push). `/ws`
  is a WebSocket, so the proxy must pass the upgrade through and keep idle sockets open for more
  than 90 seconds (the browser pings every 30 seconds; the server drops a socket after 90 seconds
  of silence).
- Overwrite `X-Real-IP` with the connecting client's address and pass the original `Host`
  header. beacon-server ignores `X-Forwarded-For` and `True-Client-IP` entirely.
- Be listed in beacon-server's `server.trusted_proxies` (CIDR: `/32` for one IPv4 host, `/128`
  for IPv6). Only those peers may set `X-Real-IP`. Get this wrong and every visitor shares the
  proxy's rate limit and WebSocket connection cap.

`VITE_API_BASE` and `VITE_WS_URL` then point at the public paths, for example
`https://beacon.example.com/api/v1` and `wss://beacon.example.com/ws`.

## Caddy

Caddy is the default in both Docker deployments:
[`Caddyfile.proxy`](../docker-deployment-type1/data/Caddy/CaddyFile/Caddyfile.proxy). The
relevant part:

```caddy
handle /api/* {
	reverse_proxy app:8080 {
		header_up X-Real-IP {remote_host}
	}
}
handle /ws {
	reverse_proxy app:8080 {
		header_up X-Real-IP {remote_host}
	}
}
handle /.well-known/beacon-push {
	reverse_proxy app:8080 {
		header_up X-Real-IP {remote_host}
	}
}
handle {
	reverse_proxy web:80
}
```

Caddy handles the WebSocket upgrade and keeps the `Host` header by itself. It reaches the app
over the compose network, so `data/app/config.yaml` trusts that subnet:

```yaml
server:
  trusted_proxies: [172.30.0.0/24]
```

### HTTP/3

Caddy serves HTTP/3 (QUIC) by default and announces it in an `alt-svc` header. QUIC runs on
UDP, so the compose files publish `443:443/udp` next to `443:443`. Open UDP 443 wherever TCP
443 is open: the host firewall and the cloud provider's security group. HTTP/3 helps most on
lossy mobile links: a lost packet no longer holds up every request on the connection, and
connections start faster and survive a change of network.

After `docker compose up -d`, responses carry the header:

```bash
curl -sI https://beacon.example.com/ | grep -i alt-svc
# alt-svc: h3=":443"; ma=2592000
```

Caddy sends it even when UDP is blocked, so it only shows that HTTP/3 is on. To see HTTP/3 get
through, open the browser's network panel and reload the page, more than once if needed: the
Protocol column shows `h3`. A curl built with HTTP/3 (`curl -V` lists `HTTP3`) checks it
directly with `curl --http3-only -sI https://beacon.example.com/`.

Nothing breaks where UDP is blocked, by your firewall or the visitor's network: browsers fall
back to HTTP/2. The nginx and Apache setups below have no HTTP/3.

### RSA certificate for observers

Observers that [poll repeaters](repeater-polling.md) call this site over HTTPS from an ESP32
chip, which verifies an RSA certificate chain much faster than an ECDSA one. Caddy asks for
an ECDSA certificate by default. If you run polling, ask for RSA in the site block:

```caddy
beacon.example.com {
	tls {
		key_type rsa2048
	}
	# handle blocks as above
}
```

Caddy keeps the certificate it already has, so on a site that is already running the setting
alone changes nothing. Remove the stored certificate for that site from Caddy's data
directory and restart the Caddy container. A reload is not enough. See
[An RSA certificate for the devices](repeater-polling.md#an-rsa-certificate-for-the-devices)
for why. With nginx or Apache, issue the certificate with an RSA key in your ACME client.

## Behind a CDN

Behind Cloudflare or another CDN, `{remote_host}` is the CDN, not the visitor. The comment at
the top of `Caddyfile.proxy` shows how to trust the CDN's ranges and forward `{client_ip}`
instead. The same idea applies to nginx and Apache: trust the CDN at the edge and pass its
validated client address, never a header the client could have set.

## nginx

[`app_config/nginx/beacon.conf`](../app_config/nginx/beacon.conf) is a complete server block for
nginx on the host in front of the containers. The essentials:

```nginx
location /api/ {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
location = /ws {
    proxy_pass http://127.0.0.1:8080;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $connection_upgrade;   # map is in the example file
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_read_timeout 120s;
}
location = /.well-known/beacon-push {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
location / {
    proxy_pass http://127.0.0.1:8081;   # beacon-web published on loopback
}
```

nginx sends the upstream address as `Host` by default, which fails the WebSocket origin check,
so keep `proxy_set_header Host $host`. When nginx reaches the containers through published
ports, the app sees the Docker network's gateway as the peer, so trust the compose subnet
(`[172.30.0.0/24]`). For a beacon-server running directly on the host, use
`["127.0.0.1/32", "::1/128"]`.

## Apache

Apache works the same way. [`app_config/apache/analyzer-vhost.snippet.conf`](../app_config/apache/analyzer-vhost.snippet.conf)
is a working virtual host snippet, including the `RequestHeader set X-Real-IP` line that
replaces whatever the client sent. Proxy `/.well-known/beacon-push` to beacon-server next to
your `/api` and `/ws` rules:

```apache
ProxyPass        /.well-known/beacon-push http://127.0.0.1:8080/.well-known/beacon-push
ProxyPassReverse /.well-known/beacon-push http://127.0.0.1:8080/.well-known/beacon-push
```

## MCP

The optional [MCP endpoint](mcp.md) lives at `/mcp` on beacon-server. A proxy set up before it
existed sends `/mcp` to the web app, so add the route when you enable it. The example files
already have it. The route needs the same `X-Real-IP` handling as `/api`, and two more things for
live update streams: no response buffering, and a read timeout longer than
`mcp.subscriptions.max_duration` (30 minutes by default).

Caddy, next to the other `handle` blocks:

```caddy
handle /mcp {
	reverse_proxy app:8080 {
		header_up X-Real-IP {remote_host}
		flush_interval -1
	}
}
```

nginx:

```nginx
location = /mcp {
    proxy_pass http://127.0.0.1:8080;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_buffering off;
    proxy_read_timeout 1900s;
}
```

Apache:

```apache
ProxyPass        /mcp http://127.0.0.1:8080/mcp flushpackets=on timeout=1900
ProxyPassReverse /mcp http://127.0.0.1:8080/mcp
```

Reload the proxy, then run the check in [Checking it works](mcp.md#checking-it-works). On a split
deployment the route goes on the server host.

## Rate limits and connection caps

REST requests under `/api/v1` are rate limited per client IP, 600 a minute by default. IPv6
clients share one budget per /64. A client over the limit gets `429` with `rate_limited` in the
body and a `Retry-After` header.

WebSocket has two separate limits. At most 5 open connections per IP: a connection over the cap
is accepted and then closed with code `1013` (try again later) before `hello`. At most 10
upgrade attempts per IP per minute: beyond that the handshake gets `429` with `Retry-After: 60`.
Both are set under `websocket:` in `config.yaml`.

Behind a reverse proxy all of these only work with `server.trusted_proxies` set. Without it
every visitor counts as the proxy's IP and shares one budget, and the site gets 429s under
normal load. Beacon logs a warning at startup when limits are on and no
proxy is trusted, and once at runtime when a request carries forwarding headers it is ignoring.

## Split origins

When the web app and the API are on different hosts, browsers may only open `/ws` from the
page's own host unless the web origin is listed in `websocket.allowed_origins`
(`https://*.example.com` covers every subdomain). REST CORS allows any origin by default, which
is enough for the public read-only API. With [user accounts](accounts.md) on, signed-in requests
from the other origin also need the CORS settings in
[Same site, and a web app on another origin](accounts.md#same-site-and-a-web-app-on-another-origin).

## Abuse controls

Access logs, a manual block list and fail2ban jails for both Caddy and Apache are in
[`app_config/fail2ban/`](../app_config/fail2ban/README.md).
