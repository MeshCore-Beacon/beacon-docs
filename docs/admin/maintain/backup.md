# Back up and restore

A full backup is three things: the database, `.env` and `data/app/config.yaml`. Run the commands from
the folder with your `docker-compose.yml`.

## Back up

```bash
docker compose exec -T db pg_dump -U beacon -d beacon -Fc \
  > beacon-$(date +%F).dump
cp .env data/app/config.yaml /path/to/a/safe/place/
```

You can do this while Beacon is running. Copy the files to another machine, and keep them private:
they contain channel messages, your passwords and keys, and the details of anyone with an account.

To back up every night, save the first command in a script and run it with cron.

## Restore

!!! danger "This replaces the whole database"

    Everything in the current database is deleted. If Beacon still works, take a backup first.

1. Put back `.env` and `data/app/config.yaml` if you need to.
2. Load the backup, with the name of your own file:

    ```bash
    docker compose stop app
    docker compose exec -T db psql -U beacon -d postgres \
      -c 'DROP DATABASE beacon;' \
      -c 'CREATE DATABASE beacon;' &&
    docker compose exec -T db pg_restore -U beacon -d beacon \
      < beacon-2026-09-13.dump &&
    docker compose start app
    ```

3. Open the site and check that your data is there.

If a step reports an error, Beacon is not started. Read the error before you try again. A backup from
Beacon 1.x cannot be restored into version 2.

## Move to a new server

1. [Install Beacon](../install/one-server.md) on the new server, but use your saved `.env` and
   `config.yaml`, and the same database password in `docker-compose.yml`.
2. Start it, and restore the backup as above.
3. Point your domain at the new server.

There is also a way to download a checked backup through the admin API. See
[Backup archive](../../reference/server/backup-archive.md).
