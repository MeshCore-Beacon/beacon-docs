# Telemetry requests

Signed-in users can ask for a repeater to be polled, even if no observer owner has added it. Beacon
gives the job to an observer that can hear the repeater and accepts requests.

![A user's list of requests](../../assets/screenshots/requests.webp){ width="400" height="401" }

## Turn it on

1. Turn on [User accounts](accounts.md) and [Repeater polling](polling.md).
2. Create a key. Beacon uses it to encrypt the repeater passwords people enter.

    ```bash
    openssl rand -base64 32
    ```

3. Put it in `.env`:

    ```bash title=".env"
    BEACON_SECRET_KEY=the-key-you-created
    ```

4. Apply it:

    ```bash
    docker compose up -d app
    ```

5. Ask observer owners to
    [accept requests](../../user/observer-polling.md#accept-requests-from-other-users). Requests wait
    until an observer nearby does.

Save the key somewhere safe. If you lose it, users have to enter their passwords again.

## Decide who gets the passwords

A user can enter a repeater's guest password, and Beacon passes it on, encrypted, to the observer
that does the polling. By default that can be any observer that hears the repeater. To allow only
observers you have approved:

```yaml title="data/app/config.yaml"
polling:
  request_observers: approved
```

[Approve them](polling.md#decide-who-can-poll) the same way as for polling.

!!! warning "Guest passwords only"

    Tell your users never to enter an admin password. Beacon deletes one as soon as it notices, but the
    observer has already used it.

## Limit the number of requests

Each user can have 6 requests. Change it with `polling.requests_per_user`, from 1 to 20. With `0`,
requests are turned off.

## More

- [Request telemetry](../../user/request-telemetry.md), the page for your users
- [Why are telemetry requests off?](../maintain/troubleshooting.md#telemetry-requests-are-off)
- [How requests work](../../reference/server/telemetry-requests.md): statuses, passwords and how an
  observer is chosen
