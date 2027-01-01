# Connect to a broker

Beacon does not listen to the radio itself. Observers hear packets and send them to an MQTT broker,
and Beacon reads them from there.

```mermaid
flowchart TD
  R[Radios on the mesh] -- LoRa --> O[Observers]
  O -- MQTT --> B[Broker]
  B -- "wss://" --> S[Your Beacon server]
  S --> W[Website and app]
```

You need a **subscriber account** on a broker that observers in your area already use.

## Get an account

Ask the people who run the MeshCore broker in your area. You can also run your own with
[meshcore-mqtt-broker](https://github.com/michaelhart/meshcore-mqtt-broker) and point your observers
at it.

Ask for a **Role 2 (full)** account. A Role 3 account works, but it removes the signal strength from
every packet.

## Add it to Beacon

Put the account in `.env`:

```bash title=".env"
MQTT_BROKER_1_URL=wss://mqtt1.example.com:443
MQTT_BROKER_1_USERNAME=your-name
MQTT_BROKER_1_PASSWORD=your-password
```

For a second broker, fill in the same three lines with `_2_`. If you have only one, leave
`MQTT_BROKER_2_URL` empty. A packet heard through both is stored once.

If you have not installed Beacon yet, continue with [Install on one server](one-server.md).
Otherwise apply the change:

```bash
docker compose up -d app
```

## Check that it works

Open `https://<your-domain>/api/v1/brokers`. Each broker should show as connected. Packets should
appear on the site within a few minutes. If they do not, see
[Why are no packets arriving?](../maintain/troubleshooting.md#no-packets-are-arriving)

Topics, account roles and brokers that forward from other brokers are described in
[Brokers and topics](../../reference/server/mqtt.md).
