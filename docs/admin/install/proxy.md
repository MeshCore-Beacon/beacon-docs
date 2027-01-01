# Use your own web server

The standard installation includes Caddy, which handles HTTPS for you. Read this page only if the
server already runs nginx or Apache, or if you put Beacon behind Cloudflare.

## nginx or Apache

1. In `docker-compose.yml`, remove the `caddy` service. Give `web` a port that only the server
    itself can reach:

    ```yaml title="docker-compose.yml"
      web:
        ports:
          - "127.0.0.1:8081:80"
    ```

2. Set up your web server from the example file:

    === "nginx"

        Copy [`config-examples/nginx/beacon.conf`](../../reference/server/example-files.md#nginx) to
        `/etc/nginx/conf.d/` and set your domain and certificate paths.

        ```bash
        sudo nginx -t && sudo systemctl reload nginx
        ```

    === "Apache"

        Add the lines from
        [`config-examples/apache/analyzer-vhost.snippet.conf`](../../reference/server/example-files.md#apache)
        to your HTTPS virtual host, and these after them:

        ```apache
        ProxyPreserveHost On
        ProxyPass        /api http://127.0.0.1:8080/api
        ProxyPassReverse /api http://127.0.0.1:8080/api
        ProxyPass        /ws  ws://127.0.0.1:8080/ws
        ProxyPass        /    http://127.0.0.1:8081/
        ProxyPassReverse /    http://127.0.0.1:8081/
        ```

        The example includes two block list files. Create them, and reload Apache:

        ```bash
        echo "Require not ip 192.0.2.0/24" | sudo tee /etc/apache2/beacon-blocklist.conf
        sudo touch /etc/apache2/beacon-blocklist-ua.conf
        sudo apachectl configtest && sudo systemctl reload apache2
        ```

3. Apply the change to the containers:

    ```bash
    docker compose up -d --remove-orphans
    ```

If you write your own configuration, these paths go to the API on port 8080, and everything else to
the website:

| Path | For |
|---|---|
| `/api/` | The API |
| `/ws` | Live updates. This is a WebSocket. |
| `/mcp` | [AI assistants](../features/mcp.md), if you turn them on |
| `/.well-known/beacon-push` | [Push alerts](../features/alerts.md), if you turn them on |

It must also send the original `Host` header, and replace `X-Real-IP` with the visitor's address.

## Let Beacon see visitor addresses

Beacon limits how many requests each visitor can make, so it has to know who is asking.
`server.trusted_proxies` in `config.yaml` says which web server it can believe. The standard value is
right for the containers, also with nginx or Apache on the same machine:

```yaml title="data/app/config.yaml"
server:
  trusted_proxies: [172.30.0.0/24]
```

If this is wrong, all visitors count as one, and the site starts to answer
[429 errors](../maintain/troubleshooting.md#everyone-is-getting-429).

## Behind Cloudflare or another CDN

Every visitor then seems to come from the CDN. The comment at the top of
[`Caddyfile.proxy`](../../reference/server/example-files.md#caddyfile) shows how to pass on the real
address.

Connection limits, HTTP/3 and certificates for observers are covered in
[Reverse proxy](../../reference/server/proxy.md).
