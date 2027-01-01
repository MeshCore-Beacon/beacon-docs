# Brokers and topics

To connect to a broker, see [Connect to a broker](../../admin/install/broker.md).

Beacon does not listen to the radio. It subscribes to one or two MeshCore MQTT brokers that
observers publish into and stores what it receives. Without a broker, Beacon has no data to show.

## How packets reach Beacon

```mermaid
flowchart TD
  R[Radios on the mesh] -- LoRa --> O1[Observer]
  R -- LoRa --> O2[Observer]
  O1 -- MQTT --> B[Broker]
  O2 -- MQTT --> B
  B -- "MQTT over wss://" --> S[Beacon server]
  S --> W[Web and app]
```

An observer is a MeshCore device, or a bridge next to one, with a network link. It hears a LoRa
packet, notes the signal strength, and publishes it to a broker under its own IATA (airport
code) and public key. Beacon connects to the broker over MQTT on a secure WebSocket (`wss://`), decodes each
packet, works out whether it has already seen it through another observer or broker, stores it,
and streams it to anyone connected to the web app.

Two brokers can be configured. A packet heard by observers on both is stored once, with one
observation per observer.

## Which broker

- **Use an existing community broker.** The MeshCore Canada brokers (`mqtt1.meshcore.ca` and
  `mqtt2.meshcore.ca`) feed the public Beacon instances. Ask on the
  [MeshCore Canada Discord](https://discord.gg/Gz3KvJx2hf) for a subscriber account.
- **Run your own** with [meshcore-mqtt-broker](https://github.com/michaelhart/meshcore-mqtt-broker)
  and point your observers at it. Beacon only needs a subscriber account on it.

If you run the broker, serve it with an RSA certificate. Most observers are ESP32 devices,
and an ESP32 verifies an RSA certificate chain much faster than an ECDSA one. The same goes
for the Beacon site when observers poll repeaters, which is where it was measured; see
[An RSA certificate for the devices](polling.md#an-rsa-certificate-for-the-devices).

A broker can also be a rebroadcaster: one that forwards what other MeshCore brokers carry. Beacon
reads it like any other, and with `MQTT_BROKER_n_REBROADCAST=true` it also learns which broker each
message first arrived on. See [Behind a rebroadcaster](environment.md#behind-a-rebroadcaster).

## The account Beacon needs

The broker defines three subscriber roles:

| Role | Sees | Notes |
|---|---|---|
| 1, admin | Everything, including `/internal` topics and `$SYS` | Carries observer owners' personal data. Beacon does not need it. |
| 2, full | All public topics, nothing stripped | **This is the one Beacon needs.** |
| 3, limited | Public topics with `snr`, `rssi`, `score`, `stats`, `model` and `firmware_version` removed | Not enough: Beacon stores SNR and RSSI per observation. |

Signal data also decides who polls a repeater. An observer whose packets only arrive without
`snr` and `rssi` can still poll, but [repeater polling](polling.md#evidence-without-signal-data)
picks it only when no observer with signal data hears the repeater. The observer view marks a
broker that strips signal data with a yellow dot and an exclamation mark.

Ask the broker operator for a Role 2 subscriber username and password. Put them in
`MQTT_BROKER_1_USERNAME` and `MQTT_BROKER_1_PASSWORD` (and `_2_` for a second broker), and the
broker's WebSocket endpoint in `MQTT_BROKER_1_URL`, for example `wss://mqtt1.example.com:443`.
See [Environment variables](environment.md#server-environment-variables).

## Topics

Observers publish under `meshcore/{IATA}/{observer public key}/`:

| Subtopic | Contents | What Beacon does with it |
|---|---|---|
| `packets` | Raw LoRa packets with SNR and RSSI | Decode, dedupe, store, stream |
| `status` | Observer health, position and firmware | Update the observer record |
| `neighbors` | The observer's neighbour list | Update neighbour links |
| `polling` | An observer's claim: the repeaters it polls and how its polls went | Store it for [repeater polling](polling.md) and pick a poller per repeater. Ignored unless `polling.enabled` is true. |
| `telemetry` | A repeater reading from an observer | Store it when the observer has a live claim for that repeater. With `polling.foreign_claims: check`, a reading with no claim behind it is stored as foreign instead of dropped. Ignored unless polling is on. |
| `battery` | The same reading in the older format | Handled like `telemetry`. |
| `internal` | Owner details from the broker login | Ignored. A Role 2 account is not sent it anyway. |

Beacon subscribes to `meshcore/#` and routes by subtopic. The IATA in the topic is where the
observer says it is. Beacon creates an IATA the first time it sees one; `iatas:` in
`config.yaml` only adds a name, coordinates and an optional border.

## Checking it works

- `GET /api/v1/brokers` shows each broker and whether it is connected.
- `docker compose logs -f app` shows a `connected` line per broker. Packets are not logged at
  the default level, so do not wait for them there.
- `GET /api/v1/observers` fills in as observers publish.
- Within a few minutes the web app's Packets tab should be moving. If it is not, see
  [Troubleshooting](../../admin/maintain/troubleshooting.md#no-packets-are-arriving).
