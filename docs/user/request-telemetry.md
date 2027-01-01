# Request telemetry

If a repeater has no [telemetry](telemetry.md), you can ask for it. Beacon then lets a volunteer's
observer that can hear the repeater collect its readings. You need an [account](accounts.md), and the server has to offer
requests.

## Ask for a repeater

1. Open the repeater in the **Nodes** tab.
2. Choose **Request telemetry**.
3. Enter the repeater's guest password if it has one. Leave it empty if it does not.

![The request form in a repeater's panel](../assets/screenshots/request-telemetry.webp){ width="399" height="162" }

!!! warning "Never enter an admin password"

    The guest password is shared with the volunteer observer that polls the repeater. Beacon cannot
    tell a guest password from an admin one when you type it.

You can have 6 requests at a time unless the server sets another limit.

## Follow your request

Your requests are under **Telemetry requests** in your **Profile**.

![Three requests: one being polled, one waiting and one with a refused password](../assets/screenshots/requests.webp){ width="608" height="610" }

| Status | What to do |
|---|---|
| Waiting for an observer that can reach it | Nothing. It starts by itself when an observer that hears the repeater has room. |
| Being polled | Nothing. Readings are on their way. |
| Stopped: password refused | Enter the right guest password. |
| Stopped: admin password | Enter a guest password. Beacon has deleted the one you gave, because it gave admin access. |
| Paused: the repeater has not been heard recently | Choose **Re-enable** when the repeater is back. |
| Stopped: this radio is an observer | Remove the request. An observer reports its own telemetry. |

To stop, choose **Remove**. Beacon deletes the password you gave, and the repeater is no longer polled if
nobody else asked for it.

## Questions

/// details | Why does Beacon ask me to confirm?
    type: question

Someone else's observer already polls the repeater for another server, and your request adds a second poll.

///

/// details | Can I request a room server?
    type: question

Yes, but the current observer firmware polls repeaters only, so it will wait.

///

How requests are handed to observers is in the reference under
[Telemetry requests](../reference/server/telemetry-requests.md).
