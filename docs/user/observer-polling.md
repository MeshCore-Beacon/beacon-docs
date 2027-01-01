# Run a polling observer

If you own an observer, it can ask nearby repeaters for their telemetry and send the answers to Beacon.

## What you need

- An ESP32 board with PSRAM.
- The polling version of the MeshCore repeater observer firmware. In the
  [observer flasher](https://observer.gessaman.com), pick the version tagged `-poll`. It is still a test
  build, and the room server firmware has no polling.
- The MQTT bridge on, publishing to a broker that Beacon reads.
- A Beacon server with [repeater polling](../admin/features/polling.md) on. Ask its admin.

## Set it up

Enter these in the device's command line.

1. Enter the address of the Beacon site, with `https://` and no path:

    ```text
    set poll.url https://beacon.example.com
    ```

2. Add a repeater with its public key. Repeat this for each one:

    ```text
    poll add <repeater public key>
    ```

    The repeater has to be a direct neighbor that your observer heard in the last day.

3. Turn polling on:

    ```text
    set poll on
    ```

## Check that it works

```text
get poll
get poll.status
```

The first shows whether polling is on and whether the clock is set. The second has one line for each repeater
with its last result. `poll now <key>` polls one right away.

If nothing is polled, see [Polling problems](../reference/server/polling.md#troubleshooting).

## Accept requests from other users

Signed-in users can [ask for a repeater to be polled](request-telemetry.md). To let your observer take such
requests:

```text
set poll.requests on
```

Requested repeaters use your free slots only, so they never push out one you added yourself.

## Questions

/// details | What if the repeater has a guest password?
    type: question

The device tries a blank password and then `hello`. For another password, run:

```text
poll pw <key> set <password>
```

It can have 1 to 15 printable characters, and is then the only one tried. `poll pw <key> auto` goes back to
blank and `hello`. Never give it an admin password.

///

/// details | Why did the device stop polling a repeater?
    type: question

If the repeater answers with admin access, the device stops, discards the password you set and removes the
access it was given. Fix the password, and then run `poll enable <key>`.

///

/// details | How often is a repeater polled?
    type: question

Every 60 minutes by default. Change it with `set poll.interval`, from 30 to 1440 minutes. The server also has
a shortest time between polls, and the longer of the two applies.

///

/// details | Why does nothing happen after a restart?
    type: question

The device waits until it has set its clock from the internet (NTP).

///

/// details | How many repeaters can I add?
    type: question

8, unless the limit has been changed on the device.

///

/// details | Can I use the start of a key instead of the whole key?
    type: question

Yes, if it matches exactly one neighbor the device has heard.

///

/// details | What if my observer sends to several brokers?
    type: question

It picks the one that Beacon reads. To choose yourself, name its MQTT slot with `set poll.slot`.

///
