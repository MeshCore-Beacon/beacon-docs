# Install on one server

This sets up everything on one machine: the website, the API, the database and HTTPS.

??? warning "Coming from Beacon 1.x?"

    Version 2 needs a new, empty database. Read [Beacon 2.0](../../reference/versions/2.0.md) first.

## What you need

- A Linux server with [Docker](https://docs.docker.com/engine/install/) and its Compose plugin.
- A domain name you can point at the server, such as `beacon.example.com`.
- TCP ports 80 and 443 open to the internet, and UDP port 443.
- A [broker account](broker.md).

## 1. Point your domain at the server

Create an `A` record for your domain with the server's public IP address, or an `AAAA` record for
IPv6. Do this first, because Beacon needs it to get an HTTPS certificate.

## 2. Download the files

```bash
git clone https://github.com/MeshCore-Beacon/beacon-docs.git
cd beacon-docs/docker-deployment-type1
cp ../config-examples/.env.example .env
```

Run all the commands below from this folder.

## 3. Fill in `.env`

Open the file with `nano .env` and set these:

```bash title=".env"
POSTGRES_DSN=postgres://beacon:your-password@db:5432/beacon?sslmode=disable

MQTT_BROKER_1_URL=wss://mqtt1.example.com:443
MQTT_BROKER_1_USERNAME=your-name
MQTT_BROKER_1_PASSWORD=your-password
MQTT_BROKER_2_URL=

DOMAIN=beacon.example.com
VITE_API_BASE=https://beacon.example.com/api/v1
VITE_WS_URL=wss://beacon.example.com/ws
```

- In `POSTGRES_DSN`, replace `CHANGE_DB_PASS` with a strong password. Use only letters and digits.
- The first `MQTT_BROKER` lines are your broker account. Leave `MQTT_BROKER_2_URL` empty if you have one
  broker.
- Use your own domain in the last three.

You can leave the rest of the file as it is.

## 4. Set the database password

Open `docker-compose.yml` and replace `CHANGE_DB_PASS` after `POSTGRES_PASSWORD` with the same
password you put in `POSTGRES_DSN`. Do this before the first start. The database keeps the password it
was created with, so editing the files later does not change it.

## 5. Set your country

Open `data/app/config.yaml` and find `ingest`. It is set to Canada, and packets from observers in
other countries are thrown away. Change `CA` to your
[country code](https://en.wikipedia.org/wiki/ISO_3166-1_alpha-2):

```yaml title="data/app/config.yaml"
ingest:
  allow_countries: [SE]
```

The areas, regions and channels in the same file are also examples from Canada. You can
[replace them](../setup/network.md) now or once Beacon is running.

## 6. Start Beacon

```bash
docker compose up -d
docker compose ps
```

Every container should say `Up`. Open `https://beacon.example.com`, and packets should start to
appear within a few minutes.

![The Packets tab on a working server](../../assets/screenshots/packets.webp)

If something is wrong, see [Troubleshooting](../maintain/troubleshooting.md).

## What to do next

1. [Describe your network](../setup/network.md)
2. [Go through the security checklist](../security/checklist.md)
3. [Set up backups](../maintain/backup.md)
