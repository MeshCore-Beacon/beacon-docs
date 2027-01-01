# Block unwanted visitors

Beacon already slows down anyone who sends too many requests. You can also block an address by hand,
or let fail2ban do it.

## See who sends the most requests

On a server with the included Caddy, this lists the busiest addresses in the last hour. It needs `jq`.

```bash
jq -r 'select(.ts > (now-3600)) | .request.remote_ip' \
  data/Caddy/logs/access.json |
  sort | uniq -c | sort -rn | head
```

More ways to find scrapers, also for Apache, are in
[Finding scrapers by hand](../../reference/server/fail2ban.md#3-finding-scrapers-by-hand).

## Block an address

1. Open `data/Caddy/conf.d/blocklist.caddy` and add the address on its own line:

    ```text title="data/Caddy/conf.d/blocklist.caddy" hl_lines="3"
    @blocked_ip {
        remote_ip 192.0.2.0/24
        remote_ip 203.0.113.7
    }
    ```

2. Reload Caddy:

    ```bash
    docker compose exec caddy \
      caddy reload --config /etc/caddy/Caddyfile
    ```

The address can no longer use the API or live updates. To block a program by the name it sends, add
it under `@blocked_ua` in the same file.

!!! warning "Many people can share an address"

    Mobile operators, schools and hosted services put many people behind one address. Look at the
    traffic before you block it.

## Block automatically

The repo has ready-made fail2ban rules for Caddy and Apache. They start in a test mode that only
writes down who would have been blocked. Let them run like that for 3 to 7 days, and then turn on
blocking. Follow
[Abuse controls and fail2ban](../../reference/server/fail2ban.md#2-fail2ban).
