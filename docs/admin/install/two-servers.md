# Install on two servers

Here the website runs on one server and the API and database on another. Most people do not need
this. Use it if the website has to be somewhere else than the database, or if several websites will
share one API. Otherwise [install on one server](one-server.md).

```mermaid
flowchart TD
  B[Browser] -- loads the site --> W["Web server<br>beacon.example.com"]
  B -- loads the data --> A["API server<br>api.example.com"]
  A --> DB[(Database)]
  A -- reads packets --> M[MQTT broker]
```

## What you need

- Two servers with Docker and its Compose plugin. Both need TCP ports 80 and 443 and UDP port 443
  open to the internet.
- Two domain names, each pointing at its own server. This page uses `api.example.com` and
  `beacon.example.com`. If you want [user accounts](../features/accounts.md), both must be under the same
  domain.
- A [broker account](broker.md).

## The API server

1. Download the files:

    ```bash
    git clone https://github.com/MeshCore-Beacon/beacon-docs.git
    cd beacon-docs/docker-deployment-type2/server
    cp ../../config-examples/.env.example .env
    ```

2. Fill in `.env`:

    ```bash title=".env"
    POSTGRES_DSN=postgres://beacon:your-password@db:5432/beacon?sslmode=disable

    MQTT_BROKER_1_URL=wss://mqtt1.example.com:443
    MQTT_BROKER_1_USERNAME=your-name
    MQTT_BROKER_1_PASSWORD=your-password
    MQTT_BROKER_2_URL=

    DOMAIN=api.example.com
    WEB_DOMAIN=beacon.example.com
    ```

    In `POSTGRES_DSN`, replace `CHANGE_DB_PASS` with a strong password of letters and digits. Leave
    `MQTT_BROKER_2_URL` empty if you have one broker. Remove the `#` in front of `WEB_DOMAIN`.

    The `VITE_*` lines are not used here, except `VITE_APP_NAME`, which names your site in mail.

3. Put the same database password after `POSTGRES_PASSWORD` in `docker-compose.yml`.

4. In `data/app/config.yaml`, set your country under `ingest` and let the website open a live
    connection. The file already has a `websocket` block, so add the line to it:

    ```yaml title="data/app/config.yaml"
    websocket:
      allowed_origins: [https://beacon.example.com]
    ```

5. Start it:

    ```bash
    docker compose up -d
    ```

    Open `https://api.example.com/api/v1/brokers`. It should list your broker.

## The web server

1. Download the files:

    ```bash
    git clone https://github.com/MeshCore-Beacon/beacon-docs.git
    cd beacon-docs/docker-deployment-type2/web
    cp .env.example .env
    ```

2. Fill in `.env`:

    ```bash title=".env"
    DOMAIN=beacon.example.com
    VITE_API_BASE=https://api.example.com/api/v1
    VITE_WS_URL=wss://api.example.com/ws
    ```

3. Start it, and open `https://beacon.example.com`:

    ```bash
    docker compose up -d
    ```

If the page opens but nothing moves, see
[Why does the page load but nothing moves?](../maintain/troubleshooting.md#the-page-loads-but-nothing-is-live)

## Using the rest of this guide

- Settings in `config.yaml`, and passwords and keys in `.env`, belong on the API server.
- Settings that start with `VITE_` belong on the web server. The website's container is called
  `beacon-web` there, and `web` on a single server.
- Keep both servers on the same version.
