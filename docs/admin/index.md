# Admin guide

How to install Beacon, set it up for your network and keep it running.

## Install Beacon

1. [Get an account on a MeshCore MQTT broker](install/broker.md). Beacon gets its packets there.
2. [Install on one server](install/one-server.md). It takes one Docker Compose stack and a domain name.
3. [Describe your network](setup/network.md): your areas, regions and channels.

## Add to it later

Each of these is off until you turn it on.

<div class="grid cards" markdown>

-   [**MeshMapper import**](setup/meshmapper.md)

    Borders, scopes, channels and repeater details.

    Needs a MeshMapper API key.

-   [**User accounts**](features/accounts.md)

    Sign-in, and an Atlas that follows people between devices.

    Needs a mail server.

-   [**Alerts**](features/alerts.md)

    Mail or push when a radio needs attention.

    Needs user accounts.

-   [**Repeater polling**](features/polling.md)

    Battery, temperature and other telemetry from repeaters.

    Needs observers that can poll.

-   [**Telemetry requests**](features/telemetry-requests.md)

    People can ask for a repeater to be polled.

    Needs user accounts and repeater polling.

-   [**AI assistants**](features/mcp.md)

    Questions about the network from Claude, ChatGPT and others.

    Needs nothing else with the standard installation.

</div>

## Keep it running

- [Change a setting](setup/settings.md)
- [Check its health](maintain/health.md)
- [Update Beacon](maintain/update.md)
- [Back up and restore](maintain/backup.md)
- [Go through the security checklist](security/checklist.md)
- [Troubleshooting](maintain/troubleshooting.md)

Every setting, and how each part works inside, is in the [Reference](../reference/index.md).
