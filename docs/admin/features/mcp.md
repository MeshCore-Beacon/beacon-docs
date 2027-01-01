# AI assistants (MCP)

Beacon can let AI assistants such as Claude and ChatGPT look things up on your server, so people can
ask about the network in plain words. They can only read, and they see only what is already public on
your site.

## Turn it on

1. Add this to `config.yaml`:

    ```yaml title="data/app/config.yaml"
    mcp:
      enabled: true
    ```

    Apply it:

    ```bash
    docker compose restart app
    ```

2. Check that your proxy sends `/mcp` to the API. The Caddy, nginx and Apache files in the repo
    already do. If yours is older, add the lines from
    [Reverse proxy](../../reference/server/proxy.md#mcp).

Anyone can now connect an assistant to `https://<your-domain>/mcp`.

## Require a key

With at least one key, only those who have a key can connect. Create one for each person or bot with
`openssl rand -hex 32`, and add them to `.env` with a name in front:

```bash title=".env"
BEACON_MCP_KEYS=discord-bot:<key>,sam:<another key>
```

Apply it:

```bash
docker compose up -d app
```

Some assistants in the browser cannot send a key. They can connect only if you have no keys at all.

## Check that it works

```bash
curl -s https://<your-domain>/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'Authorization: Bearer <key>' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

Leave out the `Authorization` line if you have no keys. You should get a list of tools.

| You get | What to do |
|---|---|
| A web page | The proxy does not send `/mcp` to the API. Go back to step 2. |
| `404` | Check `enabled: true` and restart `app`. |
| `401` | The key is missing or wrong. |
| `429` | Too many requests. Wait a minute, or [raise the limit](../../reference/server/mcp.md#limits). |

## More

- [AI assistants](../../user/ai-assistants.md), the page for your users
- [MCP endpoint](../../reference/server/mcp.md): limits, live updates and metrics
