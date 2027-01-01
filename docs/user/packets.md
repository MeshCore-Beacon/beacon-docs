# Packets

Everything a radio sends is a packet: messages, adverts, replies and traces. Here you can see whether
something you sent got through, which observers heard it and which repeaters carried it.

![The packet list](../assets/screenshots/packets.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The packet list, on a phone](../assets/screenshots/packets-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

The newest packets are at the top. Click a row to see each observer that heard the packet. If you scroll down, the list stops moving and a bar
tells you how many new packets have arrived. Click the bar to go back to the top.

To follow a message you sent in a channel, it is easier to
[start in Channels](start.md#see-how-far-a-message-got).

## Find a packet

- **By hash:** write it in the search field.
- **By path:** switch the field to **Latest path** and enter whole hop hashes, such as `7f a4`. This looks
  only through the packets that are loaded, so scroll down first to include older ones.
- **By type, route, observer or scope:** use the menus. On a phone they are under **Filters**.

## What the columns mean

| Column | Meaning |
|---|---|
| Hash | Identifies the packet. |
| Type | What it carries. See below. |
| Route | `FLOOD` is passed on by every repeater that hears it. `DIRECT` follows a given path. `TRANSPORT_` in front means that the packet has a [scope](words.md#packets), which is shown below. |
| Obs | How many times it was heard. |
| Hops | Repeaters passed on the way to the latest observer. |
| Hash size | Bytes per path hash. |
| Summary | The sender and the recipient, when they are known. |
| Area | Where it was last heard. |

The most common types are `ADVERT` (a radio announces itself), `GRP_TXT` (channel message), `TXT_MSG`
(direct message), `ACK` (a message arrived) and `TRACE`.

## Open a packet

Choose an observer in the opened row to see the whole packet in the packet analyzer.

![The packet analyzer](../assets/screenshots/analyzer.webp){ width="400" height="810" loading="lazy" }

- **Map all paths** draws the paths on a map. At least two repeaters on the path need a known position.
- **Observations** groups the observers by the path their copy took, with SNR and RSSI. **Map path** draws
  one of them.
- **Raw packet** and **Packet structure** show the bytes and what each one means.
- **Payload breakdown** shows the contents. Direct messages are encrypted, and only the two people in the
  conversation can read them.

/// details | Why does a hop have several names?
    type: question

A path hash is short and can match several nodes. Beacon then lists the candidates.

///

/// details | Does a line on the map mean that two radios reach each other?
    type: question

No. The lines join the repeaters in path order.

///
