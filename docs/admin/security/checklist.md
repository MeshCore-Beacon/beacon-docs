# Security checklist

Go through this once after you install Beacon.

- [ ] **Use strong, unique passwords** for the database and your broker account.
- [ ] **Keep `.env` private.** It holds all your passwords and keys. Run `chmod 600 .env`, and never put
  it in a public repository or backup.
- [ ] **Open only ports 80 and 443.** The containers make the API and the database available only on the
  server itself. Keep it that way.
- [ ] **Check your channels.** Anyone who opens your site can read the channels you have added keys for.
- [ ] **Keep Beacon [up to date](../maintain/update.md)**, and the server itself too.
- [ ] **Keep [backups](../maintain/backup.md) private.** They contain everything in the database.

## Set an admin key

You need an admin key to manage users, approve observers or download a backup through the API. If you
do none of that, skip it. Without a key those functions are turned off.

1. Create a key with `openssl rand -hex 32`.
2. Add it to `.env`:

    ```bash title=".env"
    BEACON_API_KEY=the-key-you-created
    ```

3. Apply it:

    ```bash
    docker compose up -d app
    ```

Anyone with the key can change your server. To use it in the commands in this guide, first set it in
your terminal:

```bash
export BEACON_API_KEY=the-key-you-created
```

## Limits for visitors

Beacon allows each visitor 600 requests a minute and 5 live connections. That is enough for normal
use. If someone keeps overloading the server, [block them](block-clients.md).

How passwords, sessions and keys are protected is described in
[How Beacon protects data](../../reference/server/security.md).
