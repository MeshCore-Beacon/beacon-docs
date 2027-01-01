# Choose how long to keep data

Beacon deletes old data by itself. If the disk fills up, or if you want a longer history, change these
in `config.yaml`. The values below are the defaults, and times are written in hours:

```yaml title="data/app/config.yaml"
# Packets and channel messages, 7 days
packets:
  retention: 168h

# The charts under Analytics, 90 days
analytics:
  rollup_retention: 2160h

# Telemetry from observers, 31 days
telemetry:
  retention: 744h

# Telemetry from repeaters, 31 days
polling:
  reading_retention: 744h

# Routes, 14 days after they were last used
routes:
  retention: 336h

# Nodes, 30 days after they were last heard
nodes:
  delete_after: 720h
```

Packets take the most space. Packets and analytics must be kept for at least `24h`. Observers are kept
until you set `delete_after` under `observers`.

Apply the change:

```bash
docker compose restart app
```

## See how much space is used

```bash
du -sh data/postgres
df -h .
```

Deleted data leaves room inside the database that Beacon uses again, so the folder does not shrink
straight away after you lower a setting.

What exactly is deleted and when is described in
[Running the server](../../reference/server/running.md#retention).
