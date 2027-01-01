# Design history

Ideas that are not built, an early sketch of the packet list, and answers to questions from when
Beacon was designed. For how Beacon works
today, read the [high level design](high-level-design.md).

## Future features

These are out of scope for v1 but worth keeping in mind so the schema and architecture don't paint us into a corner.

Already shipped from this list: the trace explorer (Traces tab, with per-hop SNR), live packet flow on the map, and the neighbour graph (map overlay and Analytics).

### Web-based admin UI
The admin API exists (see [Admin API and access control](high-level-design.md#admin-api-and-access-control)), but there is
no operator login or browser UI yet; users can sign in, operators still use the admin key. A
future version could add:

- Operator login and sessions built on the existing account records
- Write endpoints for regions, channel keys, and retention overrides
- A web UI for these operations so the operator doesn't need shell access
- Audit log of who changed what, when

The config file should remain the primary source of truth; admin UI writes would update the file (or a parallel DB table that overlays it) so a snapshot of operational state is always version-controllable.

### Live neighbor activity graph
Different from the live packet flow on the map: less detail, more focused on local pathing. Shows live packet activity flowing node-to-node so users can answer "did my local pathing go the way I wanted?" Less about flood visualization, more about understanding whether a specific node's traffic is taking the expected routes through nearby repeaters.

### Mobile push notifications
Part of this exists now as [Alerts](server/alerts.md): a signed-in user sets rules on the radios on their Atlas (gone quiet, low battery, rebooted, an observer offline and more), and Beacon sends the notices by email and as push notifications to the app. Every Beacon server sends push through the MeshCore Beacon push server, which forwards them to the phones (iPhones straight through Apple APNs, Android through Firebase); no Beacon server talks to Firebase or APNs itself.

Not built yet: notifications for a keyword in a specific channel, a specific node starting to talk, or a packet matching arbitrary filter criteria. The `channelMessage` and `packetObservation` WebSocket events already carry what such rules would need, and they could go out through the same alert channels.

### Remote observer console
Letsmesh has a feature where users can remote console into their own observer and run commands via MQTT, useful for diagnosing a misbehaving repeater or just managing it without going onsite. The auth flow uses the public key set as the owner on the observer: users authenticate to the web UI by signing a challenge with their companion device (USB-to-web), proving they own the pubkey, and the server then proxies a console session to the observer over MQTT.

For Beacon, this requires a few things we don't have yet:

- A privileged ingest path that subscribes to the broker's `/internal` subtopic to populate the private `observer_owners` table with the canonical owner pubkey for each observer. This requires a Role 1 SUBSCRIBER account.
- A companion-device WebAuthn-style flow on the web frontend for signing the owner challenge.
- An MQTT command path back to the observer (so we'd be publishing as well as subscribing, a change from our current Role 2 read-only stance).
- A scoped command surface on the console (which commands are safe to expose, rate limits, audit logging).

The `observer_owners` table in the schema is already shaped to support this. It's intentionally never exposed via the public API since the owner pubkey is private auth material until the console feature ships.

## UI pattern: collapsed vs expanded packet rows

```
┌─────────────────────────────────────────────────────────────────────────┐
│ ▸ 9E9B7D6A91CAB445  Advert "WW7STR/PugetMesh Cougar"  Heard by 15       │
│   route=Flood  type=Advert  latest: 02:37 PM by FlightlessDt in KEH     │
└─────────────────────────────────────────────────────────────────────────┘

(clicked, expanded:)

┌─────────────────────────────────────────────────────────────────────────┐
│ ▾ 9E9B7D6A91CAB445  Advert "WW7STR/PugetMesh Cougar"  Heard by 15       │
│                                                                         │
│   ┌─ Observation by FlightlessDt (KEH) at 02:37:36 ─────────────────┐  │
│   │ Path: [AE]  RSSI: -98  SNR: 10.75  Prop: 1.936s                 │  │
│   │ [Open analyzer]  [Show on map]                                  │  │
│   └─────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│   ┌─ Observation by NodeRunner (SEA) at 02:37:38 ───────────────────┐  │
│   │ Path: [AE, BF]  RSSI: -105  SNR: 7.20  Prop: 4.122s             │  │
│   │ [Open analyzer]  [Show on map]                                  │  │
│   └─────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│   ... 13 more observations ...                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

New observations of the same packet arrive via WebSocket and appear inline in the expanded view in real time, without re-fetching.

## Questions and Answers

Responses to dev feedback on this design. Captures decisions and rationale for things that came up after the initial draft was circulated.

### Q: Docker stack, all 4 under one stack, or 4 containers on the same docker network?

**A:** One stack, one compose file. I like the idea of shipping everything required in a single file. Makes setup turnkey and avoids the "did you bring up the right networks first" problem.

### Q: pprof endpoints, internal only with auth middleware, or exposed for perf stats?

**A:** Neither, as it turned out. There is no pprof HTTP endpoint; CPU profiling is opt-in and time-boxed, and writes profile files to a private directory ([CPU profiling](large/profiling.md)).

### Q: MQTT brokers, internal WSS to our own broker for distribution? Should we include Mosquitto or EMQX as a deploy option for other communities?

**A:** Honestly we likely need to change the MQTT brokers from the letsmesh one to support exposing a single IATA worth of data, or fork his. But we can worry about this later. Nobody has actually asked for that yet, so I don't want to design around it preemptively.

### Q: How should we create Role 2 accounts for the broker? Manually in .env? Onboarding form for trust?

**A:** Manually for now. I think it's out of scope of Beacon, it's a side thing we should support but it's broker config, not Beacon config. Don't want to mix concerns.

### Q: Path resolution scoped to IATA is great. Should we lean heavily on observers to provide confidence? Ambiguous prefix is the CoreScope killer that we need to solve.

**A:** I think this is a much easier problem to solve than people think. We've done it with MeshMapper. I don't want to make guesses, and I also don't want to over-engineer around ambiguity. The more we work around it for users, the less incentive anyone has to fix the underlying problem (upgrading firmware so multi-byte paths become the norm). Show the ambiguous candidates clearly so the user understands what's actually happening on their mesh, and let that visibility push the community toward fixing it. No guessing, no smoothing it over.

### Q: When the path has duplicate hash prefixes within itself, do we dump the path compute, log it as ambiguous, or suppress to encourage upgrades?

**A:** We say ambiguous and show the possible matching repeaters. Scoping by IATA/region makes this way more tractable; the candidate set is small enough that listing them is useful information rather than overwhelming.

### Q: Using multi-byte traces and paths to determine firmware looks like a good way to set a pre-1.14 / pre-1.11 baseline. Never downgrading once a flag is set seems safe, who reflashes old firmware on new devices?

**A:** Yeah, the "never downgrade" rule is safe in practice. We frame it as "based on observed data, we assume X" so users understand it's an inference from what we've seen, not a definitive read from the device itself. NULL firmware tier means unknown, not old.

### Q: `michaelhart/meshcore-decoder`, should we peek deeper?

**A:** Don't need to. I just often reference it because he has already decoded most things. We're using the `github.com/meshcore-go/meshcore-go` Go library directly; meshcore-decoder is just our behavioral reference if we ever need to sanity-check output.

### Q: "There's no replay buffer for missed events, REST is the source of truth for history." Does this prevent thousands of concurrent open connections calling for stale data?

**A:** Yeah, exactly. WS is for live, REST is for history, that's it. If you reconnect after a dropped connection you don't get a replay, you just hit REST for whatever you missed and resume streaming from now. Keeps the server stateless per-connection, no per-client buffers piling up in memory, and reconnection is cheap. If we tried to replay we'd have to track per-client cursors and hold events in memory waiting for slow clients.

### Q: SSE as a WebSocket fallback?

**A:** Skip. WS should work for 99% of users. We'll deal with it if we ever see real evidence someone's blocked.

### Q: Per-subscription rate limiting? Limit big drawdowns by connection, or by Role 2 sub? Or just restrict to the IATA/super-region that's relevant for the Role 2 sub?

**A:** Nobody will be DB-calling; we only grant access to regions to read off the MQTT bus, to keep load off live.meshcore.ca. So the rate-limiting concern is really about runaway WS subscriptions, not abusive queries. A simple per-connection event cap (with `lagged` overflow) is enough.

### Q: Mobile push notifications for keywords in channel messages?

**A:** Yeah, this would be awesome. Setting up a notify on the Flutter app when a specific keyword appears in a specific channel, or when a specific node starts talking. Added to Future Features.

Since then, [Alerts](server/alerts.md) on Atlas radios have been built, delivered by email and push. Keyword and channel notifications are still not built.

### Q: Neighbor graph, live packet activity flowing node-to-node, less detail than pew pew, more "did my local pathing go the way I wanted"?

**A:** Yes, added to Future Features. Different from pew pew (which is about live flood propagation). This one is about understanding the local routing topology and whether traffic is taking the paths you'd expect.

### Q: Compose default vs with-broker variants?

**A:** I think MQTT is separate and shouldn't be included in Beacon. One default compose, Beacon-only services (app + db + redis + web + caddy). Bring your own broker.

### Q: pprof protection, auth middleware, IP allowlist, separate port, or behind admin auth?

**A:** Not needed: there is no pprof endpoint to protect. See the previous answer.

### Q: Add scoped auth earlier than planned?

**A:** Open to this if we think a web admin panel will add value sooner rather than later. Worth a separate discussion. What specifically would the admin panel do in v1 that the config file doesn't? If there's a strong answer, let's move it up.

### Q: Add observationId / afterId REST backfill so WS recovery is deterministic?

**A:** Yes, sounds good. Lets clients say "I last saw observation 12345, give me everything since then" without needing a timestamp. Simpler reconnection logic and no edge cases around clock skew between server and client. Now reflected in the Backpressure and reconnection section.
