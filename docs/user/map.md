# Map

See which repeaters are near you, how they connect, and the traffic between them as it happens. The map has the
radios that have sent a position in their adverts.

![The map with grouped repeaters](../assets/screenshots/map.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The map with grouped repeaters, on a phone](../assets/screenshots/map-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

- **Click a number** to zoom in. It is a group of radios that are close together.
- **Click a radio** to open its [details](nodes.md#what-you-see-about-a-node) and draw lines to its
  neighbors.
- **Map Settings** is where you choose [what is shown](#map-settings).

The color of a line shows how many observations it is based on, from red (one) through yellow (about 20) to
green (150 or more). Fainter lines were heard longer ago.

## Live Map

Press **Live Map** at the bottom to see packets move between repeaters as observers report them.

<video class="bh-clip" autoplay muted loop playsinline width="1200" height="750" poster="../../assets/screenshots/live-map.webp" aria-label="Live Map, with packets moving between repeaters">
<source src="../../assets/screenshots/live-map.webm" type="video/webm">
</video>

Radios become small dots and light up when a packet passes. Beacon draws a packet only if it knows every hop
and its position, so part of the traffic never appears. Groups and neighbor lines are off meanwhile.

## Map settings

| Setting | What it does |
|---|---|
| Map Tiles | Changes the background map. |
| Node Type | Shows one type of node. |
| Pollers only | Shows observers that poll repeaters. |
| Clustering | Groups radios that are close together. |
| Neighbor Lines | Draws lines for all radios, for the one you chose or not at all. |
| Area Borders | Draws the outline of each area. |
| Terrain | Adds 3D terrain and hillshade. |
| Telemetry | Shows battery and temperature beside polled repeaters. |

**Pollers only**, **Area Borders** and **Telemetry** are there only if the server supports them.

/// details | Why is a radio missing from the map?
    type: question
    attrs: {id: nodes-that-are-missing}

It has sent no position, it was not heard in the chosen region, or Beacon has not heard it for a while.
Radios are removed after 30 days of silence by default.

///
