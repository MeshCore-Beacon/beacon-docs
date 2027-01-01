# Version notes

What to check when you move between versions. The normal procedure is in
[Update Beacon](../../admin/maintain/update.md).

- [Beacon 2.3](2.3.md)
- [Beacon 2.1](2.1.md)
- [Beacon 2.0](2.0.md)

The changes below concern installations that were set up before them. Newer ones already have them.

## MeshMapper API authentication rollout

When upgrading to a Beacon build with MeshMapper API authentication, configure the key
before relying on imports. Ask your local MeshMapper regional or grouped-region admin
for a key covering the required APIs and your region or all member regions. Confirm
MeshMapper Server supports `X-API-Key` before enforcement; see
[MeshMapper API key](../server/environment.md#meshmapper-api-key) for the rollout details.

Set `MESHMAPPER_API_KEY` in the backend `.env`, then recreate the `app` container:

```bash
docker compose up -d --force-recreate app
```

Without a key, Beacon keeps running and retains saved imports, but MeshMapper refreshes
are unconfigured. Existing IP exemptions are not a substitute for a key. After configuring
one, check the MeshMapper logs for successful refreshes; existing backoff still applies.
If you use backups, leave `meshmapper.api_key` empty in the saved YAML and keep the key in
the environment. Exports refuse a nonempty saved YAML key.

## REST rate limit raised to 600

Newer builds default `ratelimit.requests_per_minute` (and `burst`) to 600 a minute instead
of 300. Opening the Map and Nodes tabs on a region of a few thousand nodes could run past
300 and leave the map half loaded. The shipped `config.yaml` templates set the value
explicitly, so an existing deployment keeps 300 until you change it:

```yaml
ratelimit:
  enabled: true
  requests_per_minute: 600
  burst: 600
```

Then run `docker compose restart app`. If you run the [fail2ban jails](../server/fail2ban.md),
the flood jail's `maxretry` of 900 still sits above the new limit.

## HTTP/3 needs UDP 443

The compose files now publish UDP 443 so Caddy can serve HTTP/3. An existing deployment keeps
its own `docker-compose.yml`, so add the UDP line to the `caddy` service by hand (on both hosts
of a two-server setup):

```yaml
  caddy:
    ports:
      - "80:80"
      - "443:443"
      - "443:443/udp"
```

Open UDP 443 in the host firewall and any cloud security group, then run
`docker compose up -d caddy`, which recreates the Caddy container. [HTTP/3](../server/proxy.md#http3)
shows how to check it. If you enforce the [fail2ban jails](../server/fail2ban.md),
add `protocol="tcp,udp"` to the ban action as shown there: the default bans TCP only, so a
banned address could still reach the site over HTTP/3.
