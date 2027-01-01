# Push relay (push.mcbeacon.net)

The project's own [beacon-push](https://github.com/MeshCore-Beacon/beacon-push) relay. Self-hosted
Beacon servers send alerts here, and it forwards them to phones: iPhones straight to Apple (APNs),
Android through Firebase Cloud Messaging. Forks that ship their own app can use these files as a
starting point.

```text
/opt/docker/beacon-push/
├── docker-compose.yml   Caddy and beacon-push
├── Caddyfile            TLS for push.mcbeacon.net
├── backup.sh            daily database backup
├── .env                 relay settings, chmod 600
├── secrets/             firebase.json and apns.p8, readable by uid 10001 only
├── data/                SQLite database and backups, owned by uid 10001
└── caddy/               certificates
```

## What you need

- A host with Docker, TCP 80 and 443 and UDP 443 open, and DNS records for both names in the Caddyfile.
- The Firebase service-account key (Android) as `secrets/firebase.json`.
- The APNs auth key (`.p8`) from developer.apple.com > Keys, with its Key ID and Team ID, as
  `secrets/apns.p8`. One key works for both sandbox and production.
- An SMTP account for registration mail.

## Set up

1. Copy the `config-examples/push-relay/` folder from this repo to `/opt/docker/beacon-push` and create the folders the relay writes to. The
    container runs as uid 10001:

    ```bash
    sudo mkdir -p data secrets caddy
    sudo chown 10001:10001 data
    ```

2. Put the two keys in `secrets/`, then lock them down:

    ```bash
    sudo chown 10001:10001 secrets/firebase.json secrets/apns.p8
    sudo chmod 600 secrets/firebase.json secrets/apns.p8
    ```

3. Create `.env` from the relay's
   [`.env.example`](https://github.com/MeshCore-Beacon/beacon-push/blob/main/.env.example) and
   `chmod 600 .env`. The compose file already sets the listen address, database path and key
   paths. Set `PUSH_PUBLIC_URL=https://push.mcbeacon.net`, `PUSH_TRUST_PROXY=true`, the `PUSH_APNS_*` IDs and
   topic (`meshcorebeacon.app`), the `PUSH_SMTP_*` settings and `PUSH_ADMIN_EMAIL`.

4. Start it and check it:

    ```bash
    sudo docker compose up -d
    sudo docker compose logs beacon-push
    curl -fsS https://push.mcbeacon.net/healthz
    ```

    The log should show the relay starting with no config errors. `docker inspect` on the image
    shows the commit in the `org.opencontainers.image.revision` label.

5. Install the backup as a daily cron job:

    ```bash
    echo "17 3 * * * root /opt/docker/beacon-push/backup.sh >/dev/null 2>&1" | sudo tee /etc/cron.d/beacon-push-backup
    ```

    It keeps 14 days in `data/`. Copy them off the box as well; a backup on the same disk does not
    survive losing the box.

## Move the official relay to push.mcbeacon.net

These steps are for the relay operator. If you run a Beacon instance, see
[Move an existing server](../admin/features/alerts.md#move-an-existing-server-to-pushmcbeaconnet).

1. Point `push.mcbeacon.net` at the existing relay host. Keep DNS and TLS for
   `push.meshcorebeacon.ca` active for older servers and phones.
2. In `/opt/docker/beacon-push`, back up the database and replace the Caddyfile with the
   [updated Caddyfile](https://github.com/MeshCore-Beacon/beacon-docs/blob/dev/config-examples/push-relay/Caddyfile).
   Both names must proxy directly to the same
   service and database so existing Push IDs, secrets and device handles keep working.
   HTTP redirects can lose the authorization header on API requests.
3. Recreate Caddy to pick up the mounted file and check both names.

    ```bash
    sudo docker compose up -d --force-recreate caddy
    curl -fsS https://push.mcbeacon.net/healthz
    curl -fsS https://push.meshcorebeacon.ca/healthz
    ```

4. Once both return `ok`, set `PUSH_PUBLIC_URL=https://push.mcbeacon.net` in the relay's
   `.env` and run `sudo docker compose up -d --force-recreate beacon-push`. Check that a
   [management link](https://push.mcbeacon.net/manage) emailed to an existing operator uses
   the new name. Confirm delivery of a test alert to a registered phone before rolling out
   updated servers and apps.

## Update

```bash
cd /opt/docker/beacon-push
sudo docker compose pull beacon-push
sudo docker compose up -d beacon-push
```

## Restore

Stop the relay, put the backup in place of `data/beacon-push.db` (owned by uid 10001), and start it
again. Device handles registered after the backup are lost, so those phones get no notices until
they register again.

## Rotate a key

Put the new file in `secrets/` with the same name and owner, then `sudo docker compose restart
beacon-push`. Delete the old key at its source (Google Cloud IAM, or developer.apple.com > Keys)
only after the relay runs on the new one.
