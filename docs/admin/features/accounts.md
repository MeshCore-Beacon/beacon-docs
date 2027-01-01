# User accounts

With accounts on, people can sign in on the website and in the app, and their Atlas follows them
between devices. [Alerts](alerts.md) and [telemetry requests](telemetry-requests.md) need accounts.
Everything that is public stays public.

![The sign-in form](../../assets/screenshots/sign-in.webp){ width="320" height="408" }

## What you need

A mail server (SMTP) that Beacon can send through, because people confirm their address and reset
their password by mail. It must offer STARTTLS, usually on port 587.

## Turn it on

1. Add the mail password to `.env`:

    ```bash title=".env"
    BEACON_SMTP_PASSWORD=your-password
    ```

2. Add the mail server and accounts to `config.yaml`:

    ```yaml title="data/app/config.yaml"
    mail:
      host: smtp.example.org
      port: 587 # (1)!
      username: beacon@example.org
      from: "Beacon <no-reply@example.org>"

    accounts:
      mode: local # (2)!
    ```

    1.  Port 465 does not work.
    2.  `local` means that Beacon keeps the accounts itself. The other mode, `portal`, is only for the
        project's own MeshMapper site.

3. Apply both:

    ```bash
    docker compose up -d --force-recreate app
    ```

**Sign in** now appears on the site. Create an account for yourself to check that the mail arrives.
If it does not, see
[Why is no mail sent?](../maintain/troubleshooting.md#alert-or-account-mail-is-not-sent)

## On two servers

If you [installed on two servers](../install/two-servers.md), also let the website send signed-in
requests to the API. Use the address of your website:

```yaml title="data/app/config.yaml"
cors:
  allowed_origins: [https://beacon.example.com]
  allowed_methods: [GET, HEAD, OPTIONS, POST, PUT, PATCH, DELETE]
  allowed_headers: [Accept, Authorization, Content-Type, X-Beacon-CSRF]
  allow_credentials: true
```

## Stop new sign-ups

People who already have an account can still sign in.

```yaml title="data/app/config.yaml"
accounts:
  mode: local
  registration: closed
```

## Find, disable or delete a user

These commands need an [admin key](../security/checklist.md#set-an-admin-key).

=== "Find"

    Search for part of the name or email. The answer has the user's `id`.

    ```bash
    curl "https://beacon.example.com/api/v1/admin/users?search=ridge" \
      -H "Authorization: Bearer $BEACON_API_KEY"
    ```

=== "Disable"

    The user is signed out and cannot sign in again. Send `false` to undo it.

    ```bash
    curl -X PUT https://beacon.example.com/api/v1/admin/users/<id> \
      -H "Authorization: Bearer $BEACON_API_KEY" \
      -H "Content-Type: application/json" \
      -d '{"disabled":true}'
    ```

=== "Delete"

    This removes the user and everything they saved. It cannot be undone.

    ```bash
    curl -X DELETE https://beacon.example.com/api/v1/admin/users/<id> \
      -H "Authorization: Bearer $BEACON_API_KEY"
    ```

You cannot set a password for someone. They reset it themselves with **Forgot password?**.

## More

- [Your account](../../user/accounts.md), the page for your users
- [How accounts work](../../reference/server/accounts.md): what is stored, password rules, limits and
  cookies
