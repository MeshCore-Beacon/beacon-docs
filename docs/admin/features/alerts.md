# Alerts

Signed-in users can be told when a radio on their Atlas goes quiet, runs low on battery or restarts.
You choose whether the server offers mail, push notifications to the phone app, or both.

You need [user accounts](accounts.md) on first.

## Mail

Alerts use the mail server you set up for accounts. Add this to `config.yaml`:

```yaml title="data/app/config.yaml"
alerts:
  email:
    enabled: true
```

Apply it:

```bash
docker compose restart app
```

## Push

Push notifications go through the project's own push server, so you have to register there once. It
cannot read the notifications.

1. Register at [push.meshcorebeacon.ca/register](https://push.meshcorebeacon.ca/register). Enter the
   address of your server, such as `https://beacon.example.com`. This raises how many notifications
   you can send. On two servers, enter the API address.
2. Open the link in the mail you get. It shows a **Push ID** and a **Push secret**. Save the secret,
   because it is shown only once.
3. Put the secret in `.env`:

    ```bash title=".env"
    BEACON_PUSH_SECRET=your-secret
    ```

4. Put the ID in `config.yaml`:

    ```yaml title="data/app/config.yaml"
    alerts:
      push:
        enabled: true
        id: inst_7f3k2m9qxa
    ```

5. Apply both:

    ```bash
    docker compose up -d --force-recreate app
    ```

To offer mail and push, put `email` and `push` under the same `alerts` block.

If you lose the secret, get a new one at
[push.meshcorebeacon.ca/manage](https://push.meshcorebeacon.ca/manage).

## Check that it works

Sign in on the site and open **Profile**. It now has an **Alerts** section. For push, also sign in on
the phone app.

![The Alerts section in a user's profile](../../assets/screenshots/alerts.webp){ width="340" height="443" }

If notifications do not arrive, see
[Why do push notifications not arrive?](../maintain/troubleshooting.md#push-notifications-are-not-arriving)

## More

- [Alerts](../../user/alerts.md), the page for your users
- [How alerts work](../../reference/server/alerts.md): when each alert fires, limits and delivery
