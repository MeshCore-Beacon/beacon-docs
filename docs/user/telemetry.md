# Repeater telemetry

Telemetry is what a repeater reports about itself, such as battery, temperature and noise floor. Beacon has
it only if an observer asks the repeater for it, which is called polling.

## Find it

- **On the repeater:** open it in the **Nodes** tab and then **Telemetry**. There is a chart for each value.
- **On your Atlas:** the repeater's card gets a [**Telemetry** tab](atlas.md#read-a-card).

![Battery, temperature and noise floor charts for a repeater](../assets/screenshots/telemetry.webp){ width="399" height="645" loading="lazy" }

No telemetry on a repeater you care about? [Request it](request-telemetry.md).

## See what an observer polls

Open an observer with the **Poller** tag and choose the **Poller** view. It shows how many more repeaters the
observer can take, and each one it polls with the latest result.

![The Poller view](../assets/screenshots/poller.webp){ width="400" height="809" loading="lazy" }

Anyone who can open the observer sees this, including which repeaters were requested.

## Questions

/// details | Why are there gaps in a chart?
    type: question
    attrs: {id: gaps-in-a-chart}

No usable value arrived for that time. The observer missed a poll, the repeater does not report that value, or
it is polled only every few hours. It does not mean that the repeater was down.

///

/// details | Why are the charts empty when the repeater is polled?
    type: question

Beacon charts only readings it trusts, and for that the observer must have heard the repeater directly.

///

/// details | What do the foreign and local labels mean?
    type: question
    attrs: {id: where-a-reading-comes-from}

| Label | Meaning |
|---|---|
| Foreign source | All the readings shown came from observers that belong to another server. |
| Includes foreign readings | Some of them did. |
| Local source, Includes local readings | The same, for observers that poll on their own without a server. |

///

/// details | Why is there no telemetry anywhere?
    type: question

The server has repeater polling turned off.

///

/// details | Is an observer polled too?
    type: question

No. It reports its own battery and noise floor.

///

The details are in the reference under
[Seeing the readings](../reference/server/polling.md#seeing-the-readings).
