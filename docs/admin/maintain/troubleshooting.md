# Troubleshooting

Two commands help with almost everything:

```bash
docker compose ps
docker compose logs --tail 50 app
```

Click a question to open the answer.

## The server does not start

/// details | Why does Beacon stop on a setting?
    type: question
    attrs: {id: startup-fails-on-a-config-value}

Beacon stops if a setting is wrong, and the last lines of the log name it. These are the most common:

| The log says | What to do |
|---|---|
| `no '/'` and an address | Add `/32` to the address under `trusted_proxies`, as in `10.0.0.5/32`. |
| `scope "x" needs a region` | Add `region:` to that scope. |
| `is not a configured region` | Use a `slug` from your `regions:` list. |
| `must be at least 24h` | Raise that retention time. |
| `mail.host: required` | Fill in the [`mail` block](../features/accounts.md#turn-it-on). |
| `BEACON_API_KEY must be at least 16 characters` | Use a longer key, without spaces. |

Every message is listed under [Log messages](../../reference/server/log-messages.md#startup-errors).

///

/// details | What does `database schema predates Beacon 2.0.0` mean?
    type: question
    attrs: {id: startup-fails-with-database-schema-predates-beacon-200}

The database is from Beacon 1.x, and version 2 cannot read it. Start with an empty one as described in
[Beacon 2.0](../../reference/versions/2.0.md).

///

/// details | Why does `docker compose up` say `403 Forbidden`?
    type: question
    attrs: {id: docker-compose-up-fails-with-403-forbidden-pulling-an-image}

The image has been made private by mistake. You cannot fix this yourself. Report it on
[GitHub](https://github.com/MeshCore-Beacon/beacon-docs/issues).

///

/// details | Why does Caddy not get a certificate?
    type: question
    attrs: {id: caddy-never-gets-a-certificate}

Look at `docker compose logs caddy`. Check that your domain points at this server, and that ports 80
and 443 are open to the internet. Caddy tries again by itself.

///

## The site does not work

/// details | Why does the page load but nothing moves?
    type: question
    attrs: {id: the-page-loads-but-nothing-is-live}

The browser cannot open the live connection. Check these in order:

1. `VITE_WS_URL` in `.env` is `wss://<your-domain>/ws`, not `localhost`.
2. On two servers, the website's address is in `websocket.allowed_origins` on the API server.
3. With your own nginx or Apache, `/ws` is passed on as a WebSocket with the original `Host` header. See
   [Use your own web server](../install/proxy.md).
4. Visitors are not all counted as one. See
   [Why does everyone get error 429?](#everyone-is-getting-429)

///

/// details | Why does everyone get error 429?
    type: question
    attrs: {id: everyone-is-getting-429}

Beacon thinks all visitors are the same person, because it sees only your proxy's address.

1. In `config.yaml`, `server.trusted_proxies` must contain the proxy's address. For the standard
   installation that is `[172.30.0.0/24]`.
2. The proxy must set `X-Real-IP` to the visitor's address. The example files do.

///

/// details | I changed a `VITE_` setting. Why does the site look the same?
    type: question
    attrs: {id: i-changed-a-vite_-value-and-nothing-changed}

Run `docker compose up -d web` (`beacon-web` on two servers), and then reload the page with
++ctrl+shift+r++.

///

## Data is missing

/// details | Why are no packets arriving?
    type: question
    attrs: {id: no-packets-are-arriving}

Open `https://<your-domain>/api/v1/brokers`.

- **The broker is not connected.** Check the address, name and password in `.env`. The address is
  usually `wss://host:443`. The log shows why it failed.
- **The broker is connected.** Your country may be missing under
  [`ingest`](../setup/network.md#which-observers-to-accept). Otherwise no observers are sending to that
  broker.

///

/// details | Why do packets have no signal strength?
    type: question
    attrs: {id: packets-have-no-signal-strength}

Your broker account is Role 3, which removes it. [Ask for a Role 2 account](../install/broker.md#get-an-account).

///

/// details | Why do channel messages show a hash but no text?
    type: question
    attrs: {id: channel-messages-show-a-hash-but-no-text}

Beacon does not have the key for that channel. [Add it](../setup/network.md#channels).

///

/// details | Why does every path hop say `"confidence": "none"`?
    type: question
    attrs: {id: every-path-hop-says-confidence-none}

This is normal on a new server. Beacon learns which nodes exist from their adverts, so it gets better
over the first days.

///

/// details | Why is nothing imported from MeshMapper?
    type: question
    attrs: {id: meshmapper-imports-are-unconfigured-or-stale}

```bash
docker compose logs app | grep meshmapper
```

| The log says | What to do |
|---|---|
| `API key is missing` | Set `MESHMAPPER_API_KEY` in `.env` and run `docker compose up -d app`. |
| `HTTP 401` | The key is wrong. The key from the phone app does not work. |
| `HTTP 403` | The key does not cover your area. Ask the MeshMapper admin. |
| `HTTP 429` or `HTTP 503` | Wait. Beacon tries again by itself, and restarting does not help. |

///

## A feature does not work

/// details | Why is no mail sent?
    type: question
    attrs: {id: alert-or-account-mail-is-not-sent}

Look for `mail not sent` in the log. The `err` part is the mail server's answer. Check the `mail` block
in `config.yaml` and `BEACON_SMTP_PASSWORD` in `.env`.

///

/// details | Why do push notifications not arrive?
    type: question
    attrs: {id: push-notifications-are-not-arriving}

1. The user must be signed in on the phone app, with push on in their profile.
2. Check `push.id` in `config.yaml` and `BEACON_PUSH_SECRET` in `.env`.
3. Look for `component=alerts` in the log. The messages are explained under
   [Log messages](../../reference/server/log-messages.md#push-messages).

///

/// details | Why are telemetry requests off?
    type: question
    attrs: {id: telemetry-requests-are-off}

Look for `telemetry requests are off` in the log. It gives the reason:

| Reason | What to do |
|---|---|
| `accounts are off` | Turn on [User accounts](../features/accounts.md). |
| `BEACON_SECRET_KEY is not set` | [Add the key](../features/telemetry-requests.md#turn-it-on). |
| `polling.requests_per_user is 0` | Set it to 1 or more. |
| Nothing is logged | Turn on [Repeater polling](../features/polling.md). |

///

/// details | Why does an observer fail to fetch its policy, or keep losing its broker connection?
    type: question
    attrs: {id: an-observer-cannot-fetch-its-policy-or-keeps-dropping-its-broker-connection}

The certificate probably takes the device too long to check. Use an
[RSA certificate](../../reference/server/proxy.md#rsa-certificate-for-observers). For other problems
with polling, see [Polling problems](../../reference/server/polling.md#troubleshooting).

///

/// details | Why does the backup export refuse my MeshMapper key?
    type: question
    attrs: {id: backup-export-refuses-a-saved-meshmapper-key}

Move the key from `config.yaml` to `MESHMAPPER_API_KEY` in `.env`, and apply it:

```bash
docker compose up -d --force-recreate app
```

///

## Still stuck

[Open an issue on GitHub](https://github.com/MeshCore-Beacon/beacon-docs/issues) with your version, the
log lines and what you expected. Remove passwords and keys first.
