# Alerts

Beacon can tell you when a radio on your [Atlas](atlas.md) needs attention, by email or as a
notification on your phone. You need an [account](accounts.md), and the server has to offer alerts.

## Turn on an alert

1. Add the radio to your Atlas.
2. Open the alerts with the bell on the radio's card, or under **Alerts** in your **Profile**.
3. Turn on the alerts you want and set their limits.

![The alerts for one radio, opened with the bell](../assets/screenshots/alerts-bell.webp){ width="400" height="1036" }

## Choose email or push

Open your **Profile** and find **How alerts reach you**. Choose email, push or both. Push needs the Beacon
app signed in on your phone. Email needs a confirmed address.

![The Alerts section in the profile, with switches for email and push and a list of radios](../assets/screenshots/alerts.webp){ width="608" height="793" }

## The alerts

For every radio:

| Alert | You are told when |
|---|---|
| Gone quiet | it has not been heard for 3 to 48 hours |
| Back online | it is heard again. Needs **Gone quiet** on. |

For radios that report the value:

| Alert | You are told when |
|---|---|
| Battery low | the battery stays below a voltage you set |
| Battery falling | the battery drops faster than you allow in a day |
| Rebooted | it restarts |
| Temperature | it goes below your low limit or above your high limit |
| Noise high | the noise floor stays above a level you set |

For repeaters and room servers:

| Alert | You are told when |
|---|---|
| Telemetry stopped | no telemetry has arrived for 3 to 48 hours |
| Clock drift | its clock is off by more than you allow |

For observers:

| Alert | You are told when |
|---|---|
| Observer offline | it sends no status report for 30 minutes to 6 hours |

You are also told when one of your [telemetry requests](request-telemetry.md) needs attention. That needs no
setup.

!!! tip "Repeaters that nobody polls"

    They are heard only when they advertise. Choose a long time for **Gone quiet**, or you may get false
    alarms.

## Questions

/// details | Why can I not turn on battery alerts for my repeater?
    type: question

Beacon gets no telemetry from it. [Request telemetry](request-telemetry.md) first.

///

/// details | How fast do alerts arrive?
    type: question

Beacon checks every 5 minutes. Battery low, temperature and noise alerts need two readings in a row past the
limit, so one odd reading does not alert you.

///

/// details | How often is the same alert repeated?
    type: question

At most once every 6 hours.

///

/// details | What happens if I change a limit?
    type: question

Beacon starts from that moment. It does not alert you about the past.

///

/// details | What happens to my alerts if I take the radio off my Atlas?
    type: question

They are deleted.

///

/// details | Who can see my notifications?
    type: question

Push notifications go through the MeshCore Beacon push server. It sees which Beacon server sent a
notification, but not what it says.

///

The exact rules are in the reference under [Alerts](../reference/server/alerts.md#alert-kinds).
