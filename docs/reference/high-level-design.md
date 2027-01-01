# Beacon: High Level Design

Beacon reads MeshCore packets that observers publish to MQTT brokers. It decodes and stores them, keeps track of nodes and observers, and serves the result to web and mobile clients. It only listens: it sends nothing to the mesh.

This page is the overview of how Beacon is built and why. The detail lives in the pages it links to: the [API contract](api-contract.md) for every endpoint and field, [config.yaml](server/config-file.md) for every setting, and [Running the server](server/running.md) for running it. Where a default or a field name here disagrees with those pages or with the code, they are right and this page is behind.

## System overview

### Stack

- **Backend:** Single Go binary, pgx + pgxpool + sqlc for Postgres, `github.com/meshcore-go/meshcore-go` for packet decoding, internal Go channels for live WebSocket fanout
- **Database:** Postgres with BRIN + composite indexes, hourly rollup tables for historical stats
- **Cache:** Redis for hot reads (recent packets, region stats, node metadata) plus small in-process caches in Go in front
- **Web client:** React 19 + Vite + TypeScript + Tailwind 4 + TanStack Query/Virtual, MapLibre GL for the map, ECharts for analytics charts, i18next for translations
- **Mobile client:** Flutter (native iOS + Android)
- **Edge:** Caddy for TLS and reverse proxy
- **Deployment:** Docker Compose with five services (app, db, redis, web, caddy), or the same split over two hosts
- **Observability:** structured `slog` logs (text or JSON); opt-in, time-boxed CPU profiles written to a private directory ([CPU profiling](large/profiling.md)). There is no HTTP profiling endpoint.
- **MQTT brokers:** one or two MeshCore brokers over WSS, each with a Role 2 SUBSCRIBER account (see Broker authentication below). The public instances read mqtt1.meshcore.ca and mqtt2.meshcore.ca. A broker can also be a rebroadcaster that forwards from other brokers (see [Source brokers](#source-brokers)).
- **Outbound, all optional:** an SMTP server for account and alert mail, the MeshCore Beacon push server for push alerts, and the MeshMapper API for imports

### Flow

The single Go binary connects to its MQTT brokers (one or two) over WSS with SUBSCRIBER credentials. It decodes each incoming packet, dedupes via a content-based packet hash (plus a UNIQUE constraint that keeps one observation per observer and packet, whichever broker delivers it), writes to Postgres, updates Redis caches, and fans out to connected WebSocket clients via internal Go channels.

The same binary serves REST API endpoints for historical queries, hitting Redis first and falling back to Postgres on misses. Caddy terminates TLS and reverse-proxies HTTP and WebSocket traffic to the Go binary. Web and mobile clients connect through Caddy.

Three optional paths are not in the diagram below. With repeater polling on, observer firmware calls the same binary over HTTPS at `/api/guest-polling` for its policy and role, and publishes claims and readings on the brokers alongside packets. With accounts on, clients sign in under `/api/v1/auth` and `/api/v1/me`. With alerts on, the binary sends mail through your SMTP server and makes outbound calls to the push server. See [Accounts, polling, telemetry requests and alerts](#accounts-polling-telemetry-requests-and-alerts).

### Diagram

```mermaid
flowchart TD
  B1[MQTT broker 1] -- "wss://, subscriber account" --> G
  B2[MQTT broker 2] -- "wss://, subscriber account" --> G
  G["Go server<br>ingest, API and WebSocket"]
  G --> P[("Postgres<br>all stored data")]
  G --> R[("Redis<br>cached reads")]
  C["Caddy<br>TLS and proxy"] --> G
  C --> W["Web app files"]
  X[Web client] --> C
  M[Mobile app] --> C
```

### Broker authentication

The MeshCore MQTT broker (`michaelhart/meshcore-mqtt-broker`) defines three subscriber roles in its `.env` config:

- **Role 1 (Admin):** full access including `/internal` topics (which contain PII) and `$SYS/*` system topics
- **Role 2 (Full access):** all public topics, no data filtering
- **Role 3 (Limited):** public topics only, with `snr`, `rssi`, `score`, `stats`, `model`, and `firmware_version` stripped from messages

We need Role 2 because the analyzer relies on SNR and RSSI per observation. Coordinate with the broker operator to provision a Role 2 SUBSCRIBER account for the ingest service; the username and password go in our `.env`.

### What keeps it fast

- Ingest, API and live feed are one process, so a live packet makes no extra network hops.
- Most queries are answered from Redis or memory.
- BRIN indexes keep time-range scans cheap as the observation table grows.
- The web app draws only the rows that are on screen.

## Core design insights

### Packets vs observations

The MeshCore packet wire format is:

```
[header (1)][transport_codes (4, optional)][path_length (1)][path (0-64)][payload (0-184)]
```

Maximum total packet size is 255 bytes (LoRa MTU constraint).

**Header byte** is bit-packed as `VVPPPPRR`:

- Bits 0-1: Route type (4 values)
- Bits 2-5: Payload type (16 values, see payload type reference below)
- Bits 6-7: Payload version (4 values)

**Transport codes** (optional 4 bytes) follow the header only when route_type is `TRANSPORT_FLOOD` or `TRANSPORT_DIRECT`. They contain `[region_code (uint16 LE)][sub_region_code (uint16 LE)]` and let repeaters do geographic flood suppression. Note: this `region_code` is MeshCore's radio region, not our IATA-based logical region.

**Path length byte** encodes BOTH the hash size and the hop count:

- Top 2 bits: `hash_size - 1` (so values 0, 1, 2, 3 mean 1, 2, 3, or 4 bytes per hop hash)
- Bottom 6 bits: hop count (0-63)
- Effective path bytes = `hash_size * hop_count`

**Path bytes** are accumulated as the packet hops. Each forwarding repeater appends its truncated node hash. Regular (non-trace) packets use 1, 2, or 3 byte hashes. Trace packets (`0x09`) encode a power-of-two hash width in payload flags: 1, 2, 4 or 8 bytes. Their wire path carries SNR bytes, separately from requested payload hashes. Which sizes a given repeater is capable of emitting depends on its firmware version (see Node firmware capability detection below).

**Payload** is the actual content, type-specific.

A MeshCore packet can be any payload type: adverts, acknowledgments, requests, responses, traces, plain text messages, group text messages, and so on. Chat messages (plain text and group text) are just two of the payload types. Everything we ingest is a packet.

The MeshCore decoder computes a content-based hash from the payload. This hash is the same across all observers of a single packet, regardless of which path each saw. We dedupe and identify packets by this hash.

This means:

- `packets` table: one row per unique packet (keyed on packet_hash), holds the invariant content (route_type, payload, transport codes if present)
- `packet_observations` table: one row per (packet, observer) hearing, holds the per-observation path data, SNR, RSSI, radio params (path bytes accumulate as the packet hops, so they differ per observation)

### Path resolution scope

MeshCore path hashes are 1, 2, 3, or 4 byte truncations of a node's public key. The hash size used is signaled by the top 2 bits of the path_length byte. Regular packets use 1, 2, or 3 byte hashes; trace packets (`0x09`) use payload widths of 1, 2, 4 or 8 bytes and keep consumed-hop SNR bytes in the wire path.

- 1 byte: 256 possible IDs (collisions guaranteed globally)
- 2 bytes: 65,536 possible IDs (collisions at scale)
- 3 bytes: 16.7M possible IDs (still possible at high density)
- 4 bytes: 4.3 billion possible IDs (collisions rare)

We store a single 4-byte prefix per (node, IATA) in `node_short_ids`. Generated columns expose 1, 2, 3, and 4 byte prefixes with their own indexes for fast lookups regardless of which hash size a given packet uses.

All path resolution must be scoped to an IATA or a set of IATAs. Even at 4 bytes, a path entry can only be confidently resolved against nodes known in the observer's geographic area.

The scope rule is:

- Default narrow scope: just the observer's IATA. The repeaters that forwarded this packet are physically near the observer, so they almost certainly live in the same IATA.
- Broader scope when viewing through a super-region: all IATAs that belong to that super-region (via `region_iatas`).

In both cases, the actual lookup runs against `node_short_ids` filtered to `iata IN (...)`. The function takes the list of IATAs and the hash size, and returns one resolution per hop with a confidence level.

If a prefix is ambiguous within the chosen scope, the UI shows "unresolved" rather than guessing.

### Node discovery via adverts

MeshCore payload type `0x04` is a Node Advertisement. The decoded advert contains:

- Full 32-byte Ed25519 public key
- Device role (1 = companion, 2 = repeater, 3 = room server)
- Optional latitude/longitude (self-reported)
- Optional node name
- Timestamp + Ed25519 signature

When we ingest an advert, we upsert the `nodes` row by public key (updating name/role/location), then upsert the corresponding `node_iatas` and `node_short_ids` rows for the IATA the advert was heard in. This is the authoritative way to populate the node map.

### Cross-IATA node propagation

Long-range LoRa propagation means the same physical node can be heard from multiple IATAs. A node is not tagged with a single IATA. The `node_iatas` join table tracks which IATAs each node has been heard in, with first-heard / last-heard / observation-count per pair. `node_short_ids` carries the same prefix per IATA, so path resolution against any of the node's known IATAs lights up the same node.

### Observer types and detection

An "observer" in this system is any client that authenticates to the MeshCore MQTT broker with its own MeshCore keypair and publishes packets. Observers come in several forms: a repeater running MQTT-enabled firmware, a script or bridge connected to a radio over serial, a Home Assistant plugin talking to a companion device, and others.

The observer's type is free text that the observer reports about itself. Beacon does not keep a fixed list.

1. A new observer starts as `unknown`.
2. When its `/status` message has a `source` field, the type is that value with any path prefix and version suffix removed: `meshcore-dev/meshcore-ha` becomes `meshcore-ha`, and `meshcoretomqtt:1.1.0` becomes `meshcoretomqtt`.
3. With no `source`, the type is the raw `client_version` string, which is how custom firmware usually shows up.

A status message that carries neither leaves the stored type alone, so a known type is never downgraded to `unknown`. The observer list can be filtered by type, and the API returns the distinct types it has seen.

Observers publish under `meshcore/{IATA}/{pubkey}/`:

| Subtopic | What Beacon does with it |
|---|---|
| `packets` | The raw packet stream. Decode, dedupe, store, stream. |
| `status` | Periodic observer health (battery, uptime, queue depth, radio stats, software identity). Updates the observer row and its telemetry history. |
| `neighbors` | The observer's zero-hop neighbour list. Updates `node_neighbors`. |
| `polling` | A repeater polling claim. Handled only with `polling.enabled`. |
| `telemetry`, `battery` | A repeater reading from polling, in the current and the older format. Handled only with `polling.enabled`. |
| `internal` | PII (owner email and name from the broker login). Admin-only on the broker. Beacon uses Role 2 and ignores it. |

The ingest service subscribes to `meshcore/#` and routes by subtopic. [Brokers and topics](server/mqtt.md#topics) has the operator's view of the same table.

### Source brokers

Each broker connection has a name, `mqtt1` and `mqtt2` unless `MQTT_BROKER_n_NAME` sets another. The name is stored on every observation (`source_broker`), on the packet (`brokers`, every broker it arrived through) and per observer (`observer_brokers`), and the clients show it as a badge and a filter.

A connection marked `MQTT_BROKER_n_REBROADCAST=true` reads a rebroadcaster: a broker that forwards what other MeshCore brokers carry. Beacon then connects with MQTT 5 and reads two user properties the rebroadcaster sets on each message, `source-broker` (a short name) and `source-host` (the host the message first arrived on). The stored broker name becomes the source broker's, so one connection can show many brokers. The source host is what lets repeater polling tell which broker an older observer's claim came through. A message without the properties is still accepted under the connection's own name. See [Behind a rebroadcaster](server/environment.md#behind-a-rebroadcaster).

### Node firmware capability detection

Two MeshCore firmware features that affect path encoding landed in known releases:

- **Multi-byte trace paths**: introduced in **1.11.0+**. Trace packets (payload type `0x09`) can use 1, 2, or 4 byte hashes. Old firmware can only emit 1-byte traces; new firmware lets the user choose 1, 2, or 4. So observing a node in a 2 or 4 byte trace conclusively proves the node is on 1.11.0+. Observing it in a 1-byte trace tells us nothing about firmware version.
- **Multi-byte packet paths**: introduced in **1.14.0+**. Regular (non-trace) packets can use 1, 2, or 3 byte hashes. Old firmware can only emit 1-byte regular paths; new firmware lets the user choose 1, 2, or 3. So observing a node in a 2 or 3 byte regular path conclusively proves 1.14.0+. Observing it in a 1-byte regular path tells us nothing.

We track these as two boolean flags on `nodes`:

- `supports_multibyte_paths` → directly observed in a 2 or 3 byte regular packet path
- `supports_multibyte_traces` → directly observed in a 2 or 4 byte trace path

A generated column `min_firmware_version` derives the strongest minimum version we can prove from observation:

- `supports_multibyte_paths = TRUE` → `'1.14.0+'`
- `supports_multibyte_traces = TRUE` (and not multibyte_paths) → `'1.11.0+'`
- Neither → `NULL` (could be old, could just be unobserved at multi-byte sizes)

We only flip a flag when we observe the node in an unambiguous multi-byte path of the relevant kind, and we never downgrade once set. A node currently showing `1.11.0+` could actually be on 1.14.0+ but just hasn't been observed forwarding a multi-byte regular packet yet; it'll get bumped automatically the next time we see it in one. A node showing NULL could be on old firmware, or could be on new firmware that has only ever forwarded 1-byte paths so far.

**Rules per incoming observation:**

- If `hash_size == 1`: do nothing (1-byte is valid on all firmware versions, proves nothing)
- If the path has duplicate hash prefixes within itself: skip entirely (collision suspicion or routing weirdness)
- Otherwise, for each hop that resolves to exactly one node in the observer's IATA:
    - If `payload_type != 0x09` (any non-trace packet) and `hash_size` is 2 or 3: set `supports_multibyte_paths = TRUE` for that node
    - If `payload_type == 0x09` (trace) and `hash_size` is 2 or 4: set `supports_multibyte_traces = TRUE` for that node

This lets the UI show which repeaters have proven minimum firmware versions and helps spot upgrade candidates (NULL firmware tier), while being honest that NULL is "unknown", not "definitely old".

### MeshCore decoder

We use **`github.com/meshcore-go/meshcore-go`** (MIT, pure Go, v1.0.8) for all packet decoding. It implements the actual LoRa over-the-air protocol that we receive via MQTT, not the host-to-device companion protocol. Key features for our purposes:

- **`PacketFromBytes([]byte)`** parses the full wire format: header byte → optional transport codes (FLOOD/DIRECT) → path_length byte (hash_size + hop_count) → path bytes → payload
- **`PacketHash()`** computes the canonical content-based dedup hash: SHA256(payload_type + [path_length for traces] + payload) truncated to 8 bytes. Matches the firmware's `Packet::calculatePacketHash`. This is exactly the `packet_hash` column in our `packets` table.
- **`PathHashes()`** returns the per-hop hashes already split by hash_size, ready to feed into our path resolution function
- **Per-payload-type sub-packages** for all 13 payload types: `Advert`, `TextMessage`, `GroupText`, `Trace`, `Ack`, `MultiPart`, `Path`, `Control`, `Request`, `Response`, `AnonReq`, `GroupData`, `RawCustom`
- **`crypto.go`** provides everything needed for group chat decryption with our channel keys: `DeriveSharedSecret`, `EncryptThenMAC`, `MACThenDecrypt`, AES-128-ECB
- **`identity.go`** handles Ed25519 keys and signature verification on adverts
- **`region.go`** derives MeshCore radio region keys and transport codes
- Each source file has a `_test.go` counterpart; the library is well-tested

What our wrapper code does around it:

- Subscribe to MQTT and pass hex payloads through `PacketFromBytes`
- Map the decoded `*Packet` and per-payload structs into our DB rows (packets, packet_observations, nodes, channel_messages)
- Apply our capability detection logic from `PathHashes()` against the observer's IATA
- Keep the channel keys (from `config.yaml` and the MeshMapper import) and pass them to `GroupText.Decrypt` when needed
- Compute and store the `packet_hash` returned by `PacketHash()`

What we don't need to use from the library:

- The `companion/` subpackages (USB/BLE/TCP host protocol for talking to a physical device); not relevant to our ingest path
- The `hardware/` subpackages (KISS modem framing); not relevant
- The `node/` runtime (routing, peer tracking, TX engine); that's for building a mesh node, not analyzing one

Reference: `github.com/michaelhart/meshcore-decoder` (TypeScript, used by letsmesh). If our pipeline produces different results from it for the same hex, we likely have a bug worth investigating.

## MeshCore payload types

| Hex    | Name                | Notes                                              |
|--------|---------------------|----------------------------------------------------|
| `0x00` | Request             | dest/source hashes + MAC                           |
| `0x01` | Response            | response to req/anon_req                           |
| `0x02` | Plain text message  | unencrypted                                        |
| `0x03` | Acknowledgment      |                                                    |
| `0x04` | Node advertisement  | **node discovery, has pubkey + role + location**   |
| `0x05` | Group text message  | **encrypted, decryptable with channel key**        |
| `0x06` | Group datagram      | encrypted                                          |
| `0x07` | Anonymous request   |                                                    |
| `0x08` | Returned path       | route discovery                                    |
| `0x09` | Trace               | path tracing with SNR per hop                      |
| `0x0A` | Multi-part packet   | sequence of packets exceeding MTU                  |
| `0x0B` | Control             | control and discovery packets                      |
| `0x0F` | Custom packet       | raw, custom encryption                             |

## Database schema

The DDL below shows the core tables: the columns, keys and indexes as they stand after migration
`097`, without storage settings. It is a reading aid, not something to run. The schema itself is the
numbered migration files in beacon-server's `db/migrations/`, which the server applies at startup.
The tables left out are listed after the block.

```sql
-- ============================================================
-- IATA CODES (the primary geographic grouping)
-- ============================================================
-- Every observation, node, and path resolution is anchored to an IATA.
-- Super-regions (below) are virtual overlays that group IATAs together,
-- but the IATA is what owns the data.

CREATE TABLE iata_codes (
  iata          CHAR(3) PRIMARY KEY,
  display_name  TEXT,
  approx_lat    DOUBLE PRECISION,
  approx_lng    DOUBLE PRECISION,
  added_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  border        JSONB                  -- outline for the border map, from a border file or MeshMapper
);

-- ============================================================
-- REGIONS (virtual super-region groupings of IATAs)
-- ============================================================
-- Operator-managed virtual containers that group one or more IATAs together
-- for display and filtering. Many-to-many: an IATA can belong to multiple
-- regions (e.g. YVR could be in both "BC Coast" and "Pacific Northwest").
-- Creating, modifying, or deleting a region does not touch any underlying
-- IATA-scoped data.

CREATE TABLE regions (
  id            SERIAL PRIMARY KEY,
  slug          TEXT UNIQUE NOT NULL,
  name          TEXT NOT NULL,
  description   TEXT,
  display_order INT DEFAULT 0,
  center_lat    DOUBLE PRECISION,
  center_lng    DOUBLE PRECISION,
  zoom_level    INT DEFAULT 8,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  imported      BOOLEAN NOT NULL DEFAULT FALSE   -- true for a region made from a MeshMapper zone group
);

-- Many-to-many association between regions and IATAs
CREATE TABLE region_iatas (
  region_id  INT NOT NULL REFERENCES regions(id) ON DELETE CASCADE,
  iata       CHAR(3) NOT NULL REFERENCES iata_codes(iata) ON DELETE CASCADE,
  added_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (region_id, iata)
);

-- ============================================================
-- OBSERVERS
-- ============================================================

-- An observer is any client that authenticates to the MeshCore MQTT broker with a
-- MeshCore keypair and publishes packets. observer_type is free text taken from the
-- observer's /status message (see "Observer types and detection"), for example
-- "meshcoretomqtt" or "meshcore-ha". A new observer starts as "unknown".
CREATE TABLE observers (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  public_key        BYTEA UNIQUE NOT NULL,
  display_name      TEXT,                  -- best-effort name from /status or packets
  observer_type     TEXT,
  software_version  TEXT,                  -- version of the observer client (script or native firmware)
  -- Hardware and MeshCore firmware of the underlying repeater (for non-native observers
  -- this is the connected device, not the observer process). All from /status.
  hardware_model    TEXT,                  -- e.g. "Roba Stick-E22-30dBm (Gen_ref52)"
  firmware_version  TEXT,                  -- MeshCore firmware version, e.g. "v1.14.1"
  firmware_build    TEXT,                  -- build identifier, e.g. "20 Mar 2026"
  radio_freq_mhz    REAL,                  -- e.g. 910.525
  radio_sf          SMALLINT,              -- spread factor, e.g. 7
  radio_bw_khz      REAL,                  -- bandwidth, e.g. 62.5
  radio_cr          SMALLINT,              -- coding rate, e.g. 5
  -- Latest snapshot of mutable observer state
  battery_level     REAL,                  -- convenience copy of latest telemetry battery
  uptime_seconds    BIGINT,                -- convenience copy of latest telemetry uptime
  status_metadata   JSONB,                 -- full latest /status payload for forward-compat
  last_status_at    TIMESTAMPTZ,
  -- Activity tracking
  first_seen        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  observation_count BIGINT DEFAULT 0,
  metadata          JSONB,
  region_scope      TEXT,                  -- the observer's own transport scope, from its /neighbors report
  last_iata         CHAR(3),               -- the IATA it last published packets under
  last_iata_at      TIMESTAMPTZ
);

CREATE INDEX idx_observers_last_iata ON observers(last_iata) WHERE last_iata IS NOT NULL;

-- Which broker(s) we've seen each observer publishing to.
-- An observer can be configured to publish to multiple brokers simultaneously.
-- broker_name is the connection's name ("mqtt1", "mqtt2", or MQTT_BROKER_n_NAME), or
-- behind a rebroadcaster the name of the broker the message first arrived on.
CREATE TABLE observer_brokers (
  observer_id     UUID NOT NULL REFERENCES observers(id) ON DELETE CASCADE,
  broker_name     TEXT NOT NULL,
  first_seen      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_packet_at  TIMESTAMPTZ,             -- last actual /packets message via this broker
  auth_ok         BOOLEAN DEFAULT TRUE,
  PRIMARY KEY (observer_id, broker_name)
);

-- Not written today; an observer's place is its last_iata.
CREATE TABLE observer_locations (
  observer_id   UUID NOT NULL REFERENCES observers(id) ON DELETE CASCADE,
  iata          CHAR(3) REFERENCES iata_codes(iata),
  latitude      DOUBLE PRECISION,
  longitude     DOUBLE PRECISION,
  reported_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (observer_id, reported_at)
);

CREATE INDEX idx_observer_locations_recent ON observer_locations(observer_id, reported_at DESC);

-- Time series of observer telemetry: one row per stored /status snapshot, at most one per
-- telemetry.resolution (default 15m) for each observer. Kept for telemetry.retention.
-- Used to graph metrics over time on the observer detail page.
CREATE TABLE observer_telemetry (
  id                  BIGSERIAL PRIMARY KEY,
  observer_id         UUID NOT NULL REFERENCES observers(id) ON DELETE CASCADE,
  reported_at         TIMESTAMPTZ NOT NULL,
  battery_voltage_mv  INT,
  airtime_tx_secs     REAL,
  airtime_rx_secs     REAL,
  noise_floor_db      REAL,
  uptime_seconds      BIGINT,
  queue_length        INT,
  debug_flags         INT,
  receive_errors      INT,
  UNIQUE (observer_id, reported_at)
);

CREATE INDEX idx_telemetry_reported_brin ON observer_telemetry USING BRIN (reported_at);
CREATE INDEX idx_telemetry_observer_recent ON observer_telemetry(observer_id, reported_at DESC);

-- Private owner mapping for each observer. NEVER exposed via the public API; this
-- data is internal-only and reserved for future features (see "Remote observer
-- console" in Future Features). When that feature ships, this table will be
-- populated from the broker's /internal subtopic (which carries PII and is Role 1
-- only), so the analyzer would need a Role 1 SUBSCRIBER account for the privileged
-- ingest path. owner_node_id optionally links the observer to an actual MeshCore
-- node (typically the operator's companion device).
CREATE TABLE observer_owners (
  observer_id   UUID PRIMARY KEY REFERENCES observers(id) ON DELETE CASCADE,
  owner_node_id UUID REFERENCES nodes(id),
  owner_pubkey  BYTEA,           -- the auth pubkey for future remote-console feature
  contact_name  TEXT,
  contact_email TEXT,
  notes         TEXT,
  source        TEXT,            -- "internal_mqtt", "manual", future sources
  added_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_observer_owners_node ON observer_owners(owner_node_id) WHERE owner_node_id IS NOT NULL;

-- ============================================================
-- NODES (Repeaters, Room Servers, Companions)
-- ============================================================

CREATE TABLE nodes (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  public_key      BYTEA UNIQUE NOT NULL,
  node_type       SMALLINT NOT NULL,    -- 1=companion, 2=repeater, 3=room_server
  name            TEXT,                  -- from advert payload
  latitude        DOUBLE PRECISION,      -- from advert payload
  longitude       DOUBLE PRECISION,
  location_source TEXT,                  -- "advert", "manual"
  last_advert_at  TIMESTAMPTZ,
  -- Firmware capability flags, set when we observe the node in unambiguous multi-byte paths.
  -- These map to MeshCore firmware features that landed in known releases.
  supports_multibyte_paths  BOOLEAN NOT NULL DEFAULT FALSE,  -- seen in 2 or 3 byte regular packet paths (firmware 1.14.0+)
  supports_multibyte_traces BOOLEAN NOT NULL DEFAULT FALSE,  -- seen in 2 or 4 byte trace paths (firmware 1.11.0+)
  default_scope_id INT REFERENCES transport_scopes(id),
  -- Derived minimum firmware version from the capability flags above.
  -- Reports the strongest minimum we can prove from direct observation.
  min_firmware_version TEXT GENERATED ALWAYS AS (
    CASE
      WHEN supports_multibyte_paths  THEN '1.14.0+'
      WHEN supports_multibyte_traces THEN '1.11.0+'
      ELSE NULL
    END
  ) STORED,
  first_seen      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  radio_freq_mhz  REAL,
  radio_sf        SMALLINT,
  radio_bw_khz    REAL,
  metadata        JSONB,                 -- raw appData from advert
  -- How far the node's advert timestamp was from server time, for the newest advert and
  -- the one before it. node_clock_drifts keeps the last 16 for the clock alert.
  device_clock_drift_seconds BIGINT,
  prev_clock_drift_seconds   BIGINT
);

-- Tracks which IATAs have heard each node. A node can be heard from many IATAs
-- (e.g. a Vancouver repeater heard by observers in both YVR and YYJ).
CREATE TABLE node_iatas (
  node_id           UUID NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
  iata              CHAR(3) NOT NULL REFERENCES iata_codes(iata) ON DELETE CASCADE,
  first_heard       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_heard        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  observation_count BIGINT DEFAULT 0,
  PRIMARY KEY (node_id, iata)
);

CREATE INDEX idx_node_iatas_iata ON node_iatas(iata);

-- Pre-computed 4-byte prefix of each node's hash, per IATA they've been heard in.
-- The single 4-byte prefix covers all path hash sizes used by MeshCore (1, 2, 3, or 4 bytes).
-- Generated columns expose shorter prefixes for fast indexed lookups.
CREATE TABLE node_short_ids (
  node_id   UUID NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
  iata      CHAR(3) NOT NULL REFERENCES iata_codes(iata) ON DELETE CASCADE,
  prefix_4  BYTEA NOT NULL,    -- first 4 bytes of node hash
  prefix_1  BYTEA GENERATED ALWAYS AS (substring(prefix_4 from 1 for 1)) STORED,
  prefix_2  BYTEA GENERATED ALWAYS AS (substring(prefix_4 from 1 for 2)) STORED,
  prefix_3  BYTEA GENERATED ALWAYS AS (substring(prefix_4 from 1 for 3)) STORED,
  PRIMARY KEY (node_id, iata)
);

CREATE INDEX idx_short_ids_p1 ON node_short_ids(iata, prefix_1);
CREATE INDEX idx_short_ids_p2 ON node_short_ids(iata, prefix_2);
CREATE INDEX idx_short_ids_p3 ON node_short_ids(iata, prefix_3);
CREATE INDEX idx_short_ids_p4 ON node_short_ids(iata, prefix_4);

-- ============================================================
-- PACKETS (unique content, deduped by content hash)
-- ============================================================

CREATE TABLE packets (
  packet_hash             BYTEA PRIMARY KEY,    -- content-based hash from decoder
  payload_type            SMALLINT NOT NULL CHECK (payload_type BETWEEN 0 AND 15),  -- bits 2-5 of header
  payload_version         SMALLINT NOT NULL,    -- bits 6-7 of header
  route_type              SMALLINT NOT NULL CHECK (route_type BETWEEN 0 AND 3),     -- bits 0-1 of header
  -- Transport codes (only present for TRANSPORT_FLOOD or TRANSPORT_DIRECT)
  transport_codes_present BOOLEAN DEFAULT FALSE,
  region_code             INT,                  -- uint16 LE, optional
  sub_region_code         INT,                  -- uint16 LE, optional
  scope_id                INT REFERENCES transport_scopes(id),  -- the transport scope the codes matched, if any
  -- Content
  origin_pubkey           BYTEA,                -- if extractable (e.g. from advert payload)
  raw_payload             BYTEA NOT NULL,
  raw_header              BYTEA NOT NULL,       -- the header byte, then the transport codes when present
  parsed_payload          JSONB,                -- decoded structured data
  decrypted               BOOLEAN DEFAULT FALSE,
  channel_hash            BYTEA,                -- 1-byte channel ID, if group/channel packet
  trace_tag               BYTEA,                -- the trace's tag, if a trace packet
  first_heard_at          TIMESTAMPTZ NOT NULL,
  last_heard_at           TIMESTAMPTZ NOT NULL,
  observation_count       BIGINT NOT NULL DEFAULT 0,   -- denormalized count for UI
  brokers                 TEXT[] NOT NULL DEFAULT '{}' -- brokers the packet arrived through; empty for packets stored before this column
);

CREATE INDEX idx_packets_first_heard_brin ON packets USING BRIN (first_heard_at);
CREATE INDEX idx_packets_last_heard ON packets(last_heard_at DESC);
CREATE INDEX idx_packets_last_heard_hash ON packets(last_heard_at DESC, packet_hash DESC);
CREATE INDEX idx_packets_payload_type ON packets(payload_type, first_heard_at DESC);
CREATE INDEX idx_packets_route_type ON packets(route_type, first_heard_at DESC);
CREATE INDEX idx_packets_type_last_heard ON packets(payload_type, route_type, last_heard_at DESC, packet_hash DESC);
CREATE INDEX idx_packets_origin ON packets(origin_pubkey, first_heard_at DESC)
  WHERE origin_pubkey IS NOT NULL;
CREATE INDEX idx_packets_origin_last_heard ON packets(origin_pubkey, last_heard_at DESC)
  WHERE origin_pubkey IS NOT NULL;
CREATE INDEX idx_packets_channel ON packets(channel_hash, first_heard_at DESC)
  WHERE channel_hash IS NOT NULL;
CREATE INDEX idx_packets_scope ON packets(scope_id) WHERE scope_id IS NOT NULL;
CREATE INDEX idx_packets_scope_last_heard ON packets(scope_id, last_heard_at DESC, packet_hash DESC)
  INCLUDE (payload_type, route_type, first_heard_at) WHERE scope_id IS NOT NULL;
CREATE INDEX idx_packets_trace_tag ON packets(trace_tag) WHERE trace_tag IS NOT NULL;
CREATE INDEX idx_packets_heard_inverted ON packets(first_heard_at)
  INCLUDE (last_heard_at, packet_hash, payload_type, route_type, scope_id)
  WHERE (first_heard_at > last_heard_at) IS TRUE;

-- ============================================================
-- PACKET OBSERVATIONS (per-observer hearings)
-- ============================================================

CREATE TABLE packet_observations (
  id                  BIGSERIAL PRIMARY KEY,
  packet_hash         BYTEA NOT NULL REFERENCES packets(packet_hash) ON DELETE CASCADE,
  observer_id         UUID NOT NULL REFERENCES observers(id),
  iata                CHAR(3) NOT NULL REFERENCES iata_codes(iata),
  heard_at            TIMESTAMPTZ NOT NULL,
  -- Per-observation path data (varies per hop as packet propagates)
  path_length_byte    SMALLINT NOT NULL,    -- raw path_length byte (encodes hash_size + hop_count)
  hash_size           SMALLINT NOT NULL,    -- derived: 1, 2, 3, or 4
  hop_count           SMALLINT NOT NULL,    -- derived: 0-63
  path_bytes          BYTEA,                -- raw path bytes (hash_size * hop_count bytes)
  -- Reception quality
  rssi                SMALLINT,
  snr                 REAL,
  propagation_time_ms INT,
  -- Radio parameters
  radio_freq_mhz      REAL,
  spread_factor       SMALLINT,
  bandwidth_khz       REAL,
  coding_rate         SMALLINT,
  -- Origin tracking
  source_broker       TEXT,                 -- the broker this hearing arrived through
  payload_type        SMALLINT,             -- copy of the packet's type, for per-observer queries
  airtime_ms          REAL,                 -- time on air; NULL when the observer never reported usable radio settings
  -- One hearing per observer per packet, whichever broker delivers it first
  UNIQUE (packet_hash, observer_id)
);

CREATE INDEX idx_observations_heard ON packet_observations(heard_at);
CREATE INDEX idx_observations_iata_heard ON packet_observations(iata, heard_at DESC);
CREATE INDEX idx_observations_observer ON packet_observations(observer_id, heard_at DESC);
CREATE INDEX idx_observations_packet ON packet_observations(packet_hash);
CREATE INDEX idx_observations_adverts ON packet_observations(observer_id, id) WHERE payload_type = 4;
CREATE INDEX idx_observations_route_evidence ON packet_observations
  (iata, hash_size, decode(md5(path_bytes), 'hex'), heard_at DESC, id DESC)
  WHERE path_bytes IS NOT NULL AND payload_type IS NOT NULL AND payload_type <> 9 AND hop_count >= 2;

-- ============================================================
-- CHANNELS AND CHAT MESSAGES (group text)
-- ============================================================

-- A 1-byte channel hash is shared by many channels, so a channel is identified by its
-- hash together with the fingerprint of its key. One row with no fingerprint per hash
-- holds the messages no known key decrypts.
CREATE TABLE channels (
  id              SERIAL PRIMARY KEY,
  channel_hash    BYTEA NOT NULL,
  key_fingerprint BYTEA,
  name            TEXT,
  hashtag         TEXT UNIQUE,
  is_hashtag      BOOLEAN DEFAULT FALSE,
  is_public       BOOLEAN DEFAULT FALSE,
  key_known       BOOLEAN DEFAULT FALSE,
  first_seen      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  message_count   BIGINT NOT NULL DEFAULT 0,
  UNIQUE (channel_hash, key_fingerprint)
);

CREATE INDEX idx_channels_hash ON channels(channel_hash);
CREATE UNIQUE INDEX idx_channels_hash_no_key ON channels(channel_hash) WHERE key_fingerprint IS NULL;
CREATE INDEX idx_channels_hashtag ON channels(hashtag) WHERE hashtag IS NOT NULL;

-- Which IATAs each channel has been heard in, maintained at ingest and
-- pruned on the packet retention cutoff. Backs the channel list IATA
-- filter without touching packet_observations. trace_iatas does the
-- same for trace tags.
CREATE TABLE channel_iatas (
  channel_hash BYTEA NOT NULL,
  iata         CHAR(3) NOT NULL REFERENCES iata_codes(iata) ON DELETE CASCADE,
  last_heard   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (channel_hash, iata)
);

CREATE TABLE trace_iatas (
  trace_tag  BYTEA NOT NULL,
  iata       CHAR(3) NOT NULL REFERENCES iata_codes(iata) ON DELETE CASCADE,
  last_heard TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (trace_tag, iata)
);

CREATE INDEX idx_trace_iatas_iata ON trace_iatas(iata);

-- Not written today. Channel keys are held in memory: the ones in config.yaml are read
-- at startup (adding or rotating one needs a restart) and MeshMapper's are swapped in as
-- they are imported. A channel row keeps only its key's fingerprint.
CREATE TABLE channel_keys (
  channel_id      INT PRIMARY KEY REFERENCES channels(id) ON DELETE CASCADE,
  key_bytes       BYTEA NOT NULL,
  key_fingerprint BYTEA NOT NULL,
  added_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  added_by        TEXT
);

CREATE TABLE channel_messages (
  id            BIGSERIAL PRIMARY KEY,
  channel_id    INT NOT NULL REFERENCES channels(id),
  packet_hash   BYTEA NOT NULL REFERENCES packets(packet_hash) ON DELETE CASCADE,
  sender_name   TEXT,             -- decrypted, from message body
  sender_pubkey BYTEA,            -- if known/resolvable
  content       TEXT,             -- decrypted message body
  sent_at       TIMESTAMPTZ NOT NULL,
  UNIQUE (packet_hash)
);

CREATE INDEX idx_channel_messages_channel ON channel_messages(channel_id, sent_at DESC);
CREATE INDEX idx_channel_messages_channel_id ON channel_messages(channel_id, id DESC);
CREATE INDEX idx_channel_messages_sent ON channel_messages(sent_at);
CREATE INDEX idx_channel_messages_sent_brin ON channel_messages USING BRIN (sent_at);

-- ============================================================
-- HOURLY ROLLUPS
-- ============================================================
-- Historical stats read hourly rollup tables, never packet_observations.
-- Each family table leads its primary key with `hour` (UTC) and has no
-- foreign keys, so history outlives deleted observers, nodes and IATAs.
-- `*_sets` tables group each distinct packet, advert or message under the
-- exact sorted set of IATAs that heard it that hour (`iatas char(3)[]`), so
-- distinct counts are exact for one IATA, a region or all IATAs.
-- `analytics_rollup_hours` tracks each hour as missing, complete or partial.
-- Full contract: beacon-server docs/historical-stats.md.
```

Tables not shown above:

| Area | Tables |
|---|---|
| Routes and neighbours | `known_routes` (resolved multi-hop paths per IATA), `node_neighbors` (links between nodes, from trace hops and observers' `/neighbors` reports) |
| Traces | `trace_tags` (one summary row per trace tag) |
| Transport scopes | `transport_scopes`, `observer_scopes`, `channel_config_scopes` |
| Read models for region pages | `packet_sites` (one row per packet and IATA that heard it), `channel_message_iatas` (the same for channel messages). See [Read models](large/read-models.md#read-models-packets-by-site). |
| Hourly rollups | The `analytics_hourly_*` tables and their bookkeeping (`analytics_rollup_hours`, `analytics_dirty_hours`, `analytics_state`, `analytics_raw_state`) |
| MeshMapper imports | `meshmapper_scope_catalogues`, `meshmapper_zone_lists`, `meshmapper_zone_boundaries`, `meshmapper_channel_catalogues`, `meshmapper_channel_members`, `meshmapper_repeater_sources`, `meshmapper_repeaters` |
| Housekeeping | `background_state` (positions and watermarks of background jobs), `accounts` (operator records for the admin API, not user accounts) |
| Accounts, polling, requests and alerts | Listed under [Accounts, polling, telemetry requests and alerts](#accounts-polling-telemetry-requests-and-alerts) |

## Operations and configuration

### Retention

All retention runs in the server's cleanup task, every `background.cleanup` (default `1h`), in
bounded batches:

| Data | Setting | Default |
|---|---|---|
| Packets, observations, channel messages | `packets.retention` (minimum `24h`) | `168h` (7 days) |
| Hourly analytics rollups | `analytics.rollup_retention` (minimum `24h`) | `2160h` (90 days) |
| Observer telemetry | `telemetry.retention` | `744h` (31 days) |
| Repeater readings from polling | `polling.reading_retention` (minimum `1h`), enforced by the hourly polling cleanup task | `744h` (31 days) |
| Nodes not heard from | `nodes.delete_after` | `720h` (30 days) |
| Observers not heard from | `observers.delete_after` | off (opt in; only with one ingest process per database) |
| Known routes | `routes.retention` / `routes.grace` / `routes.min_observations` | `336h` / `168h` / `3`, enforced by the route retention task, run every `background.reconfirm` |

Changing a value needs a restart.

### Hourly analytics rollups

Historical stats never scan raw observations per request. One advisory-locked background task rolls
each closed UTC hour into rollup tables about 95 minutes after it ends (ingest clamps `heard_at` to
±30 minutes of server time, so nothing late can land in it). Rollups have no foreign keys, so they
outlive deleted packets, nodes and observers, and are kept for `analytics.rollup_retention`.

Cleanup holds raw rows back for hours not rolled yet, for at most 24 hours. An hour whose raw rows
went first is marked `partial` and reported without values. Cache keys for rollup-backed endpoints
carry a revision counter, so a newly rolled hour invalidates them. Full contract: beacon-server
`docs/historical-stats.md`.

### Presence coalescing

Observer `last_seen`, observer-broker rows and packet `last_heard_at` bumps are batched in memory
and flushed every `presence.flush_interval` (default `30s`) instead of one write per observation. A
packet with no re-hearings writes through again after `presence.packet_ttl` (default `30s`). An
unclean shutdown loses at most one interval of freshness, never packets or observations.

### MeshMapper integration

Optional, all under `meshmapper:` and off by default. Refreshes need a MeshMapper API key in
`MESHMAPPER_API_KEY`; see [MeshMapper API key](server/environment.md#meshmapper-api-key).

- `scopes` imports each known IATA's transport scope names from its MeshMapper site
  (`get_scopes.php`). Manual `scopes:` stay authoritative. Refresh `1h` to `24h`, default `24h`.
- `zones` imports each IATA's boundary (`get_geojson.php`), overriding `iatas.*.borderFile` on the
  border map and for `nodes.mark_foreign`. `import_groups` turns MeshMapper zone groups into
  regions. Refresh `24h` to `168h`, default `24h`.
- `channels` imports each IATA's public hashtag channels (`get_channels.php`); each key is checked
  against its name before use and history is backfilled when a key first appears. Refresh `24h` to
  `168h`, default `24h`.
- `repeaters` imports the site details MeshMapper admins entered for each repeater
  (`get_repeaters.php`: power, hardware, antenna, heights, notes, confirmed scopes), shown on node
  detail and matched by full public key. Refresh `1h` to `24h`, default `6h`.

Sources are discovered per known IATA from MeshMapper's per-country zone list; there is nothing to
list by hand. Imports and ETags persist in Postgres, and a failed refresh keeps the last good data.
Out-of-range intervals fail startup.

### Accounts, polling, telemetry requests and alerts

All optional and off by default. They arrived in 2.3.0 and grew through 2.3.4. Each has its own
page; this is only how they fit together.

- **[User accounts](server/accounts.md).** `accounts.mode: local` gives sign-up by email, sessions and
  password reset. Routes are under `/api/v1/auth` and `/api/v1/me`. The web app signs in with a
  session cookie; the mobile app opens the server's web sign-in page and gets its own app token
  back. Account mail goes out through the `mail` block, and its links use the server's public
  address from `DOMAIN` (or `WEB_DOMAIN` when the web app is on another host).
- **Atlas sync.** A signed-in user's Atlas is stored on the server and follows the account
  ([Atlas](atlas.md#sync-to-an-account)).
- **[Repeater polling](server/polling.md).** Observer firmware asks Beacon for its policy and
    role over HTTPS (`/api/guest-polling/policy` and `/owners`), publishes a claim of the repeaters
    it can poll and then the readings, both over MQTT. Beacon elects one poller per repeater every
    minute and stores the readings. It never talks to a repeater itself.
    - *Readings.* A reading carries battery, temperature and the repeater's counters. From 2.3.4 it
        also carries whatever sensor channels the repeater sends (humidity, pressure, gas, power
        monitors), decoded when the reading is stored into `repeater_readings.sensors`. Node telemetry
        returns them as `sensors`, and `/api/v1/info` says so with `features.sensors`.
    - *Trust.* Only trusted readings are charted and alerted on: the observer was assigned to the
        repeater, and Beacon had itself heard the repeater directly through that observer.
    - *Own, foreign and local observers.* By default every claim is treated as this server's own.
        With `polling.foreign_claims: check`, a claim is the server's own only when its signed
        `poll_url` names this server's `DOMAIN`, or, for older firmware, when a rebroadcaster says it
        arrived on one of `polling.mqtt_hosts`. Any other observer is foreign: it is never elected and
        never handed a request, but its readings are stored, marked foreign, and shown once Beacon has
        heard it receive the repeater directly. An observer that sends readings and no claim at all, as
        the firmware's local mode does, is a local poller. Foreign claims live in their own tables so no
        election ever sees them.
    - *Signatures and limits.* Current firmware signs its claims and readings, and a signed message
        that fails the check is dropped. A claim can also report how many repeaters the observer can
        hold and how often it polls each. Beacon stores both, and counts the limit when it hands out
        requested repeaters.
- **[Requested telemetry](server/telemetry-requests.md).** A signed-in user asks for a repeater to be
  polled. Beacon hands it to an observer that hears it, with the guest password sealed under
  `BEACON_SECRET_KEY` and encrypted to that observer.
- **[Alerts](server/alerts.md).** Rules on a user's Atlas radios are evaluated every 5 minutes and sent
  every minute, by email and by push. Rules that read telemetry need trusted readings: the
  repeater has a polling assignment, or a trusted reading of it under 36 hours old.
  `telemetry_stopped` fires when those readings stop arriving.

#### How push reaches a phone

Only the app's publisher can send push notifications to BEACON Mobile, so no Beacon server talks
to Apple or Google. Every server sends through the MeshCore Beacon push server
(`https://push.meshcorebeacon.ca`, the [beacon-push](https://github.com/MeshCore-Beacon/beacon-push)
relay), which holds the Apple and Firebase keys.

1. The operator registers the server with the push server once and gets a Push ID
   (`alerts.push.id`) and a Push secret (`BEACON_PUSH_SECRET`).
2. The app reads the push server's address and the Push ID from `/api/v1/info`, gets a push token
   from Apple or Google, and registers it with the push server. The push server answers with a
   device handle that works for that one Beacon server.
3. The app gives its Beacon server the handle and a 32-byte key it made. Beacon stores both in
   `user_devices`, tied to the app session.
4. When an alert fires, Beacon encrypts the notice with that device's key and posts it to the push
   server with the handle, in batches of up to 100. The push server forwards it to Apple (APNs) or
   Firebase and cannot read it. The app decrypts it and writes the sentence the user sees.
5. The push server reports each message as delivered, to retry, limited, refused, or the handle
   gone. Beacon tracks delivery per device (`alert_outbox_devices`), retries push and email
   separately, and deletes a device whose handle is gone.

While push is on, Beacon also answers `GET /.well-known/beacon-push`, which the push server checks
daily to confirm the server's public URL and raise its sending limits. Limits, retries and what
the push server records are in [Alerts](server/alerts.md#push); the message format is in the
[API contract](api-contract.md#push-delivery).

Tables these add, in migrations `064` to `097`:

| Area | Tables |
|---|---|
| Polling | `polling_claims`, `polling_candidates`, `polling_assignments`, `polling_targets`, `polling_observers`, `polling_state`, `polling_other_states`, `polling_admin_stops`, `polling_served_versions`, `polling_foreign_claims`, `polling_foreign_targets`, `repeater_readings` |
| Accounts | `users`, `user_sessions`, `user_tokens`, `portal_states` |
| Atlas sync | `user_atlas`, `user_atlas_pins` |
| Telemetry requests | `telemetry_requests` |
| Alerts | `user_alert_rules`, `user_devices`, `alert_outbox`, `alert_outbox_devices`, `alert_passes`, `node_clock_drifts` |

Their background jobs are listed in
[Running the server](server/running.md#accounts-polling-requests-and-alerts).

### Configuration

Operational state that isn't derived from MQTT traffic comes from two places, read at startup;
changes need a restart.

**Environment variables** (`.env`) carry connection details and secrets:

```
LISTEN_ADDR=:8080
POSTGRES_DSN=postgres://...
REDIS_ADDR=...                # optional; unset = no cache
MQTT_BROKER_1_URL=wss://mqtt1.meshcore.ca:443
MQTT_BROKER_1_USERNAME=...
MQTT_BROKER_1_PASSWORD=...
MQTT_BROKER_1_NAME=...        # optional, shown instead of mqtt1
MQTT_BROKER_1_REBROADCAST=... # optional, true when this broker is a rebroadcaster
MQTT_BROKER_2_URL=...         # optional second broker, with the same five variables
DOMAIN=beacon.example.com     # the server's public host: mail links and polling.foreign_claims
WEB_DOMAIN=...                # optional, the web app's host when it differs from DOMAIN
BEACON_API_KEY=...            # optional admin bearer key
MESHMAPPER_API_KEY=...        # optional, for MeshMapper imports
BEACON_SECRET_KEY=...         # optional, seals guest passwords for telemetry requests
BEACON_SMTP_PASSWORD=...      # optional, SMTP login for account and alert mail
BEACON_PUSH_SECRET=...        # optional, push alerts
LOG_LEVEL=info                # optional, overrides log.level
LOG_FORMAT=text               # optional, overrides log.format
```

**YAML config** (`config.yaml`, snake_case keys) for everything else: IATA overrides, regions,
channel keys, transport scopes, retention, rate limits, WebSocket limits, trusted proxies, CORS,
cache TTLs, MeshMapper imports, the ingest geo filter, and the optional `polling`, `mail`,
`accounts`, `alerts`, `atlas` and `display` blocks. A short sample:

```yaml
regions:
  - slug: ottawa
    name: Ottawa Mesh
    description: National Capital Region
    center_lat: 45.42
    center_lng: -75.69
    zoom_level: 9
    iatas: [YOW]

channel_keys:
  hashtags:
    - ottawa              # key derived from "#ottawa"
  keys:
    "11":
      key: "8b3387e9c5cdea6ac9e5edbaa115cd72"
      name: "Public"

scopes:
  - name: ottawa
    region: ottawa        # required, a slug from regions

server:
  trusted_proxies: [172.30.0.0/24]   # proxies allowed to set X-Real-IP
```

Every environment variable is in [Environment variables](server/environment.md#server-environment-variables). The
full reference with every `config.yaml` key and default is [`config-examples/config.yaml.example`](server/example-files.md#configyaml).
Invalid values (bad CIDRs, out-of-range MeshMapper intervals, scopes without a configured region,
retention under 24h) fail startup rather than being ignored.

IATAs are still auto-created when packets arrive from unrecognized codes. The config file is only needed to override the default display name/coordinates, or to assign an IATA to a super-region.

Channel hashes also auto-populate as messages arrive; adding a key in the config decrypts the stored hash-only rows for that channel after the next startup, in the background.

### Admin API and access control

Public reads and the WebSocket need no credentials. The `/api/v1/admin/*` subtree requires
`Authorization: Bearer <key>` with the key from `BEACON_API_KEY` or `auth.api_key`; with no key set it
returns 503. It covers inspecting the running config and replacing CORS origins at runtime
(`/admin/config`), operator account records (`/admin/accounts`; operators have no login of their
own, the key is the only admin credential), user management (`/admin/users`), the polling pause,
exclusions and observer flags (`/admin/polling`), statement statistics and plan checks
(`/admin/db`), and the backup download below (`/admin/backup`).

User sign-in is separate: with accounts on, `/api/v1/auth` and `/api/v1/me` use a session cookie
or an app token, not the admin key. See [User accounts](server/accounts.md).

`/api/v1/*` is rate limited per client IP (`ratelimit:`, 600/min by default, IPv6 grouped by /64).
WebSocket upgrades have their own per-IP rate and concurrency limits and a same-origin check
(`websocket:`). The client IP is the TCP peer, or `X-Real-IP` when the peer is listed in
`server.trusted_proxies`; `X-Forwarded-For` and `True-Client-IP` are never trusted.

### Backup export

With `backup.enabled: true` and an admin key configured, `GET /api/v1/admin/backup` streams a private
`.tar.gz` holding a `pg_dump` of the database and the saved config. It needs a `pg_dump` at least as
new as the Postgres server inside the app's runtime (the Docker image ships PostgreSQL 16's client);
if that check fails at startup the endpoint stays unavailable and everything else runs normally. A
standalone `beacon-backup` command can also export a bundle and verify one offline. Details:
[Backup archive](server/backup-archive.md).

### IATA and super-region seeding

IATA codes are auto-created on first sight: when a packet arrives from an unrecognized IATA, the ingest service creates the `iata_codes` row and logs it. No operator action is needed for the data to start flowing.

Super-regions (the virtual containers in the `regions` table) are defined in the server config file. The operator creates a region entry, then attaches one or more IATAs to it. A single IATA can belong to multiple super-regions simultaneously (e.g. YVR could be in both "BC Coast" and "Pacific Northwest"), and creating, deleting, or reshuffling a super-region does not touch any of the IATA-scoped data underneath.

## Ingestion pipeline

The ingest service subscribes to `meshcore/#` on each broker and routes incoming messages by subtopic. A topic whose IATA or observer key is malformed is dropped, and so is one whose IATA falls outside the `ingest` geographic filter when that is set.

### For `/packets` messages

1. Parse the MQTT topic to extract `iata` and `publisher_pubkey`
2. Decode the raw hex packet from the MQTT JSON:
    - Parse the bit-packed header (route_type, payload_type, payload_version)
    - If route_type is TRANSPORT_FLOOD or TRANSPORT_DIRECT, parse the 4-byte transport codes
    - Parse path_length byte → extract hash_size and hop_count
    - Read hash_size × hop_count path bytes
    - The remainder is the payload
3. Upsert the `observers` row (by publisher_pubkey), the `observer_brokers` row for the source broker, and the `iata_codes` row if this IATA hasn't been seen before
4. Compute the content-based packet hash from the payload
5. For TRANSPORT_FLOOD and TRANSPORT_DIRECT packets, match the transport codes against the known transport scopes
6. UPSERT into `packets` ON CONFLICT (packet_hash), bumping `last_heard_at` and adding the broker to `brokers`
7. Take `heard_at` from the observer's timestamp, or server time when it is missing or more than 30 minutes off
8. INSERT into `packet_observations` with the per-observation path data, RSSI, SNR, radio params. ON CONFLICT (packet_hash, observer_id) DO NOTHING, which is the cross-broker dedup
9. **Capability detection:** if the observation INSERT succeeded and `hash_size >= 2`, attempt path resolution against `node_short_ids` for the observer's IATA. If every hop resolves to exactly one node AND no two hops share the same hash prefix, then for each resolved node:
    - If `payload_type != 0x09` and `hash_size` is 2 or 3: set `supports_multibyte_paths = TRUE`
    - If `payload_type == 0x09` (trace) and `hash_size` is 2 or 4: set `supports_multibyte_traces = TRUE`

    Skip silently if the path has duplicate hashes or any ambiguous hops. Never downgrade an existing TRUE.

10. A fully resolved multi-hop path is recorded in `known_routes`. For a trace, each pair of consecutive resolved hops also becomes a `node_neighbors` link with the SNR the trace measured
11. If payload_type is `0x04` (advert), upsert `nodes` with pubkey/name/role/location and update `node_iatas` + `node_short_ids` for the observer's IATA
12. If payload_type is `0x05` (group text), try to decrypt with known channel keys, store in `channel_messages` on success
13. If the observation INSERT actually succeeded (no conflict), fan out to live WebSocket subscribers via internal Go channel

### For `/status` messages

1. Parse MQTT topic to extract `publisher_pubkey`
2. Upsert `observers` row, updating:
    - `status_metadata` with the full JSON payload
    - `last_status_at` with current time
    - `battery_level`, `uptime_seconds` if present in the payload
    - `software_version` if present
    - `observer_type` from `source`, or `client_version` when there is no `source` (never downgraded from known to unknown)
    - `display_name`, hardware model, firmware version and radio settings if present
3. Store a telemetry snapshot in `observer_telemetry`, at most one per `telemetry.resolution`
4. Fan out an `observerStatus` event to live WebSocket subscribers

### For `/neighbors` messages

Record the observer's own transport scope, then upsert a `node_neighbors` link for each zero-hop neighbour it reports, when both ends are known nodes. A neighbour missing from a report is not removed, because the report can be cut short.

### For `/polling`, `/telemetry` and `/battery` messages

Handled only when `polling.enabled` is true. A `/polling` message is an observer's claim and replaces its previous one. `/telemetry` and `/battery` carry repeater readings, which are checked (observer, claim, timestamps, signature when present) and stored in `repeater_readings`. See [Repeater polling](server/polling.md#what-beacon-stores).

### For `/internal` messages
Not handled (Role 2 access does not receive them).

## Path resolution function

```
function resolvePath(pathBytes, hashSize, iatas):
    # Inputs:
    #   pathBytes  - raw bytes from the packet observation (length = hashSize * hopCount)
    #   hashSize   - 1, 2, 3, or 4 (derived from the path_length byte during decoding)
    #   iatas      - set of IATA codes to scope the lookup
    #                  narrow scope: { observerIata }
    #                  super-region scope: all IATAs from region_iatas for the region
    #
    # Returns: ordered list of hops, one per hash chunk in pathBytes
    #   { confidence: HIGH,      node: <node>        }   exactly one match
    #   { confidence: AMBIGUOUS, candidates: [<n>+], idBytes: <bytes> }   multiple matches
    #   { confidence: NONE,      idBytes: <bytes>    }   no match in scope

    hops := []
    for each chunk of size hashSize in pathBytes:
        matches := lookup nodes where
            node_short_ids.iata is in iatas
            AND node_short_ids.prefix_<hashSize> equals chunk
            return distinct nodes

        if matches.count == 1:
            append { confidence: HIGH, node: matches[0] } to hops
        else if matches.count > 1:
            append { confidence: AMBIGUOUS, candidates: matches, idBytes: chunk } to hops
        else:
            append { confidence: NONE, idBytes: chunk } to hops

    return hops
```

The implementation picks the correct prefix column based on `hashSize` (`prefix_1`, `prefix_2`, `prefix_3`, or `prefix_4`), and the lookup must return distinct nodes because a single node heard in multiple IATAs has multiple `node_short_ids` rows that would otherwise be counted separately when the scope spans those IATAs.

**Resolution philosophy:** when ambiguous, we never guess and we never smooth it over. We return all candidates and the UI shows them honestly so the user can see what's actually happening on their mesh. Working around ambiguity for users reduces their incentive to fix the underlying cause (which is generally firmware needing to be upgraded so multi-byte paths become the norm). Visibility is the point. Scoping by IATA keeps the candidate set small enough that listing them is useful rather than overwhelming.

**UI rule:** render the path on the map only if every hop has confidence HIGH. For AMBIGUOUS hops, show the candidates in a list. For NONE hops, show the raw byte ID with a "not found in this scope" note.

## API contract

Moved to its own document: **[API Contract](api-contract.md)**

Covers REST endpoints (`/api/v1/`), auth and rate limits, WebSocket protocol (`/ws`), backpressure/reconnection, and mobile-specific concerns.

## Feature to schema mapping

### Live Packets Channel

- **Top-level view:** one row per packet, showing summary from the most recent observation. Click to expand.
- **Live updates:** WebSocket pushes new observations. UI either bumps the existing packet row's observation count or inserts a new packet row at the top.
- **Filtering:** by IATA (direct), by super-region (expands to `WHERE iata IN (SELECT iata FROM region_iatas WHERE region_id = $X)`), payload_type, route_type, time range. All filters server-enforced.
- **Per-row data:** `(packet_hash, payload_type, parsed_payload.sub_type, latest observer name, latest IATA, observation_count, last_heard_at)`

### Expanded packet view (per-packet detail)

- Top: invariant packet info from `packets` (payload type, parsed content, channel if applicable)
- Tabs or stacked sections:
    - "Observations" list of all `packet_observations` for this packet, each row showing observer name, IATA, heard_at, RSSI, SNR, propagation_time, path_bytes, resolved path
    - "Byte breakdown" visual byte-level layout (matches the screenshot UI)
    - "Map" for each observation with a high-confidence resolved path, render its hops. Path bytes resolve against the observer's IATA (or the active super-region's IATA set if the user is viewing through that lens).

### Packet analyzer drawer

- Slide-out from clicked observation row
- Header byte breakdown (route_type, payload_type, version)
- Path length and path bytes with IATA-scoped resolution
- Payload byte breakdown
- Payload-type-specific section: for advert show pubkey/name/role/location, for group text show decrypted sender/content if key available, for control show flags/sub-type/tag

### Node Map

- `SELECT * FROM nodes WHERE latitude IS NOT NULL AND longitude IS NOT NULL`
- Filter by IATA or super-region via `node_iatas` join (and `region_iatas` for super-regions)
- Click marker opens panel with name, role, pubkey (truncated), last seen, IATAs heard in, recent packet count
- Marker styling encodes node_type and recency

### Channels

- List: `SELECT * FROM channels ORDER BY last_seen DESC`
- Per-channel page: paginated `channel_messages` with decrypted content where `key_known`. These are the actual chat messages (payload type 0x05) sent to a channel, distinct from other packet types.
- **Key management:** channel keys are defined in the server config file, and can also be imported from MeshMapper. Adding or rotating a key in the config requires a restart. After startup, the service decrypts, in the background, any stored packets that now have a known key.

### Nodes List

- Three tabs filtered by `node_type`: Repeaters, Room Servers, Companions
- Columns: name, public key (truncated), IATAs heard in (chip list from `node_iatas`), location (if known), last seen, observation contribution count, **firmware tier** (from `min_firmware_version`: `1.14.0+`, `1.11.0+`, or "Unknown")
- Filter pills: "1.14.0+ only", "1.11.0+ and above", "Unknown firmware" (the inverse query, surfaces likely upgrade candidates and unobserved nodes); IATA / super-region scoping pills

### Observers List

- `SELECT * FROM observers ORDER BY last_seen DESC` with `observer_brokers` joined for broker badges
- Per-observer columns: name, public key (truncated), **type** (as the observer reports it, or unknown), **broker badges** (one per broker it publishes through, by broker name), current IATA, last status time, observation count, last seen
- Per-observer page: payload type breakdown of their contributions, recent observations, battery and uptime curves from `status_metadata` history (if we capture deltas), software version
- Filter pills: by observer type, by broker, by IATA or super-region

### Routes

- `known_routes`: fully resolved multi-hop paths per IATA, every hop high confidence. Listed by IATA and hop count, searchable between two node hashes, and across IATA boundaries.
- Route detail pages the retained observations whose path matches the route exactly (`/routes/{iata}/{pathKey}/observations`).

### Traces

- One row per trace tag from the `trace_tags` summary kept at ingest: type (TRACE or PING), packet count, IATAs heard, first and last heard.
- Detail shows each packet's raw hops with per-hop SNR and the resolved route.

### Observer page

- Observer summary, telemetry curves (battery, airtime, noise floor) from the telemetry history, and an activity chart of what it heard, read from raw observations for sub-hour buckets and the hourly rollups otherwise.
- A page of the adverts the observer heard.

### Stats

- Queries against the hourly rollup tables. Regions expand to their IATAs through `region_iatas`; distinct counts come from the IATA-set tables, so a packet heard in several IATAs counts once.
- Top-line: total packets last 24h, total observations last 24h, active observers, active IATAs, unique nodes seen
- Charts: observations over time by IATA (with optional super-region rollup), payload type breakdown, top contributing observers, top contributing nodes
- The web Analytics tab adds signal and path-length distributions, per-scope activity, clock drift, radio presets, an observer comparison and the neighbour graph, with hourly sparklines from `/stats/series`
