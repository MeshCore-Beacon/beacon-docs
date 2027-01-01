# Nodes

A node is any radio on the mesh. Here you can look up your own radio or a repeater: when it was last heard, how
it is set up and which radios are next to it.

![A repeater opened in the node list](../assets/screenshots/nodes.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![A repeater opened in the node list, on a phone](../assets/screenshots/nodes-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

## Find a node

Search by name, or switch the field to **Public Key** and enter the start of the key. You can filter by
type, scope, multi-byte support or poller, and sort by any column with an arrow.

**CSV** saves the nodes that are loaded in the list. Scroll to the end first if you want all of them.

## What you see about a node

Click a node to open its panel.

| Section | What it has |
|---|---|
| Summary | Name, type, public key and when it was last seen |
| Details | Position, radio settings, default scope and clock drift. The minimum firmware is an estimate. |
| MeshMapper | Hardware, antenna, height and measured range, in regions that use [MeshMapper](https://meshmapper.net) |
| Telemetry | [Battery, temperature and other readings](telemetry.md), if the repeater is polled |
| Neighbors | Nodes next to this one on the paths Beacon has seen |
| Packets sent | Adverts and login requests. Other packets do not name their sender in full. |

If the node is also an observer, you can switch to an **Observer** view, and to a **Poller** view if it polls
repeaters.

## Tags

| Tag | Meaning |
|---|---|
| Observer | It reports what it hears to this server. |
| Poller | It asks repeaters for telemetry. |
| Foreign poller | It does so for another server. |
| Local poller | It does so on its own, without a server. |
| Possibly foreign | Its position is outside the server's local area. |

/// details | Why was a working repeater last seen hours ago?
    type: question

"Last seen" is when an observer last heard it. A quiet repeater is heard only when it advertises.

///
