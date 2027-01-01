# Analytics

See how busy the network is, which repeaters and observers do the most, and how this changes over time. The
charts cover the chosen [region](first-look.md#choose-a-region).

![The Mesh section](../assets/screenshots/analytics.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The Mesh section, on a phone](../assets/screenshots/analytics-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

Choose a section at the top, and 24 hours, 7 days or 30 days beside it. Times in the charts are UTC.

| Section | What it shows |
|---|---|
| Mesh | Totals, busiest observers and nodes, packet types and radio settings |
| Traffic | Observations by area and by hour |
| RF / Signal | [SNR and RSSI](#signal) of what observers received |
| Paths & hashes | How long paths are, and how many packets use 1, 2 or 3-byte hashes |
| Scopes | Packets, observers and nodes for each scope |
| Talkers | The nodes that advertise most, and the names that write most in channels |
| Clock drift | Repeaters and room servers whose clock is wrong |
| Compare observers | What [two observers](observers.md#compare-two-observers) heard in common |
| Neighbor graph | [Which nodes are next to each other](#neighbor-graph) |

The info icon beside the sections explains what the numbers include.

## Signal

Signal is measured by the observer that received the packet, so it describes the last hop.

![The RF / Signal section](../assets/screenshots/signal.webp){ .bh-wide data-gallery="wide" width="2000" height="1520" loading="lazy" }
![The RF / Signal section, on a phone](../assets/screenshots/signal-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

## Neighbor graph

Choose a region first. Click a node to see only its neighbors, and click an empty spot to go back.

![The neighbor graph for a region](../assets/screenshots/graph.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The neighbor graph for a region, on a phone](../assets/screenshots/graph-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

## Questions

/// details | Why did the numbers go up when nobody sends more?
    type: question

Most counts are observations, so a new observer raises them. Use **Total packets** under Mesh to follow how
much is sent.

///

/// details | Why is an hour empty?
    type: question

No data was recorded. The network was quiet, an observer was offline or the server was stopped.

///
