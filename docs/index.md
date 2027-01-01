---
hide:
  - navigation
  - toc
---

<div class="bh-hero" markdown>

![](assets/logo.svg){ .bh-logo width="96" height="96" }

# A packet analyzer for MeshCore

Beacon stores and decodes the packets your observers hear. You can browse them on the web or in the
iOS and Android app. It is open source, and you run the server yourself.
{ .bh-lead }

[Install Beacon](admin/install/one-server.md){ .md-button .md-button--primary }
[User guide](user/index.md){ .md-button }

</div>

<div class="bh-show" markdown>
<div class="bh-slides" tabindex="0" role="region" aria-label="What Beacon can do" markdown>

<div class="bh-feature" data-label="Live Map" markdown>
<div markdown>

## Live Map

Shows each packet moving between repeaters on the map when an observer reports it. Packets
with a hop that Beacon can't identify are left out. Start it with the **Live Map** button on the map.

</div>

<video autoplay muted loop playsinline width="1200" height="750" poster="assets/screenshots/live-map.webp" aria-label="Live Map, with packets moving between repeaters and lighting them up">
<source src="assets/screenshots/live-map.webm" type="video/webm">
</video>

</div>

<div class="bh-feature" data-label="Packets" markdown>
<div markdown>

## Packets

A list of packets, updated live. Open a packet to see which observers heard it, the path to each of
them, SNR and RSSI, and the decoded fields next to the raw bytes.

[How Beacon stores packets](reference/high-level-design.md#packets-vs-observations)

</div>

![A packet opened in the analyzer, with the observers that heard it, their paths and the raw bytes](assets/screenshots/packet.webp){ width="2000" height="1250" loading="lazy" }

</div>

<div class="bh-feature" data-label="Atlas" markdown>
<div markdown>

## Atlas

A page for the nodes you choose to save. Each card shows how often the node is heard and at what
signal. Repeaters that are polled also show battery, noise floor, uptime and airtime.

If you sign in, the list follows your account and you can set up alerts.

[Atlas](user/atlas.md) · [Alerts](user/alerts.md) · [Telemetry](user/telemetry.md)

</div>

![The Atlas, with six repeater cards showing battery, signal and activity](assets/screenshots/atlas.webp){ width="2000" height="1250" loading="lazy" }

</div>

<div class="bh-feature" data-label="Analytics" markdown>
<div markdown>

## Analytics

Charts of traffic, signal, path lengths, scopes and clock drift for the last 24 hours, 7 days or 30
days. You can also compare observers.

[What the API offers](reference/api-contract.md#stats)

</div>

![The Analytics page, with a week of traffic, the busiest observers and packet types](assets/screenshots/analytics.webp){ width="2000" height="1250" loading="lazy" }

</div>

<div class="bh-feature" data-label="Observers" markdown>
<div markdown>

## Observers

Every observer has a page with its packet count, radio settings, battery, uptime and noise floor. If
it polls repeaters, they are listed there too.

[Connect to a broker](admin/install/broker.md)

</div>

![An observer page, with packets heard, battery, uptime and signal charts](assets/screenshots/observers.webp){ width="2000" height="1250" loading="lazy" }

</div>

<div class="bh-feature" data-label="Channels" markdown>
<div markdown>

## Channels

Messages from channels the server has a key for, with the number of times each message was heard.
Other channels are listed, but their messages stay encrypted.

[Configure channel keys](reference/server/config-file.md#configyaml)

</div>

![A channel conversation with the number of times each message was heard](assets/screenshots/channels.webp){ width="2000" height="1250" loading="lazy" }

</div>

<div class="bh-feature bh-narrow" data-label="MeshMapper" markdown>
<div markdown>

## MeshMapper

Beacon can import data from [MeshMapper](https://meshmapper.net) in regions it covers: repeater
hardware and antennas, measured range, area borders, scopes and public channels. The server needs a
key from the regional MeshMapper admin.

[Set up MeshMapper](reference/server/environment.md#meshmapper-api-key)

</div>

![MeshMapper details for a repeater, with its hardware, antenna, height, range and confirmed scopes](assets/screenshots/meshmapper.webp){ width="798" height="674" loading="lazy" }

</div>

<div class="bh-feature" data-label="AI assistants" markdown>
<div markdown>

## AI assistants

Beacon has an MCP server, so an assistant that supports MCP can look up nodes, packets, routes and
telemetry. Access is read-only and limited to public data. It is off until the admin turns it on.

[Connect an assistant](user/ai-assistants.md) · [Turn on MCP](admin/features/mcp.md)

</div>

<div class="bh-chat" markdown>

Is Nimbus Tower up?
{ .bh-ask }

:lucide-wrench: Used MeshCore Beacon :lucide-chevron-right:
{ .bh-tool }

Yes. It last answered a poll 12 minutes ago. Battery 4.02 V, noise floor -111 dBm, uptime 7 days
and 6 hours.
{ .bh-answer }

</div>

</div>

<div class="bh-feature bh-phone" data-label="Mobile" markdown>
<div markdown>

## Mobile

The web app works in a phone browser. There is also an app, BEACON Mobile, for iOS and Android. It
connects to the same server and can receive alerts as push notifications.

[:fontawesome-brands-app-store-ios:](https://apps.apple.com/app/id6818921013){ title="App Store" aria-label="BEACON Mobile on the App Store" }
[:fontawesome-brands-google-play:](https://play.google.com/store/apps/details?id=meshcorebeacon.app){ title="Google Play" aria-label="BEACON Mobile on Google Play" }
{ .bh-stores }

</div>
<div class="bh-phones" markdown>

![The map on a phone](assets/screenshots/phone-map.webp){ width="780" height="1600" loading="lazy" }
![The Atlas on a phone](assets/screenshots/phone-atlas.webp){ width="780" height="1600" loading="lazy" }

</div>
</div>

</div>
</div>

<div class="bh-center" markdown>

## Run a server

The standard setup is a single Docker Compose stack with the API, database, web app and HTTPS.

</div>

<div class="grid cards" markdown>

-   :lucide-download:{ .bh-icon } **Install**

    Set up Beacon on one server.

    [Install on one server](admin/install/one-server.md)

-   :lucide-sliders-horizontal:{ .bh-icon } **Optional features**

    Accounts, alerts, repeater polling, telemetry requests and MCP.

    [Admin guide](admin/index.md)

-   :lucide-plug:{ .bh-icon } **API**

    REST endpoints and a WebSocket feed.

    [API contract](reference/api-contract.md)

</div>

<div class="bh-center" markdown>

## Source code

Beacon is open source. Each part has its own repository on GitHub.

</div>

<div class="grid cards" markdown>

-   :lucide-server:{ .bh-icon } **Server**

    Receives and stores the packets, and has the API.

    [beacon-server](https://github.com/MeshCore-Beacon/beacon-server)

-   :lucide-globe:{ .bh-icon } **Website**

    The web app you open in a browser.

    [beacon-web](https://github.com/MeshCore-Beacon/beacon-web)

-   :lucide-smartphone:{ .bh-icon } **Phone app**

    BEACON Mobile for iOS and Android.

    [beacon-flutter-app](https://github.com/MeshCore-Beacon/beacon-flutter-app)

-   :lucide-bell-ring:{ .bh-icon } **Push server**

    Forwards alerts to the phone app.

    [beacon-push](https://github.com/MeshCore-Beacon/beacon-push)

-   :lucide-book-open:{ .bh-icon } **Documentation**

    This site and the files for installing Beacon.

    [beacon-docs](https://github.com/MeshCore-Beacon/beacon-docs)

-   :lucide-heart-handshake:{ .bh-icon } **Help out**

    Report a problem or send in a change.

    [Contributing](project/contributing.md)

</div>
