# Check its health

Run the commands from the folder with your `docker-compose.yml`.

## Is it working?

| Check | What you should see |
|---|---|
| `docker compose ps` | Every container says `Up` |
| The **Packets** tab on your site | New packets arrive |
| `https://<your-domain>/api/v1/brokers` | Each broker is connected |

If something is wrong, see [Troubleshooting](troubleshooting.md).

## Read the log

```bash
docker compose logs -f app    # Beacon itself
docker compose logs -f caddy  # HTTPS
```

Press ++ctrl+c++ to stop. A quiet log is normal, because Beacon does not log each packet.

To see more, set `LOG_LEVEL=debug` in `.env` and [apply it](../setup/settings.md#apply-a-change). Old
log files are removed automatically.

## Stop and start

```bash
docker compose stop
docker compose start
```

Nothing is lost when you stop it, but Beacon misses packets sent while it is off. Stopping can take up
to a minute.

## What is in the folder

| Path | What it is |
|---|---|
| `.env` and `data/app/config.yaml` | Your settings. Keep a copy elsewhere. |
| `data/postgres/` | The database. **If you delete it, all history is gone.** |
| `data/redis/` | A cache. Beacon builds it again if it is missing. |
| `data/Caddy/` | Certificates, the access log and the block list |

For a server with a lot of traffic there are also [metrics](../../reference/large/monitoring.md).
Startup, shutdown and background jobs are described in
[Running the server](../../reference/server/running.md).
