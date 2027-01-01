# Update Beacon

1. Look in the [version notes](../../reference/versions/index.md) for anything you have to change.
   Read the notes for every version between yours and the new one. Your version is in the bottom left
   corner of the site.
2. [Back up the database](backup.md#back-up). You cannot always go back to an older version without
   it.
3. Download and start the new version:

    ```bash
    docker compose pull
    docker compose up -d
    ```

4. Check that it started:

    ```bash
    docker compose ps
    docker compose logs --tail 30 app
    ```

Beacon updates the database by itself when it starts. On a small server this is quick. With a large
database it can take minutes, and the site is down meanwhile. See
[Deploying a release](../../reference/large/deploying.md) for how to shorten it.

On [two servers](../install/two-servers.md), update both. The website and the API have to be on the
same version.

If you use push alerts, [check the relay address](../features/alerts.md#move-an-existing-server-to-pushmcbeaconnet)
after updating. Keep the same Push ID and secret.

## Decide when to move to a new version

The installation follows `latest`, so step 3 always brings the newest release. To stay on one series,
change both images in `docker-compose.yml`, for example to 2.3:

```yaml title="docker-compose.yml"
  app:
    image: ghcr.io/meshcore-beacon/beacon-server:2.3
  web:
    image: ghcr.io/meshcore-beacon/beacon-web:2.3
```

All tags are listed in [Releases and versioning](../../reference/releases.md#image-tags).
