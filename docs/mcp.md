# MCP endpoint

Beacon can serve its public data to AI assistants over the
[Model Context Protocol](https://modelcontextprotocol.io) (MCP). An assistant connected to
`https://<your-domain>/mcp` can answer questions such as "is this repeater up?", "who heard this
packet?" or "how busy was the region this week?" by calling tools on this server.

It is off by default. It is read-only and serves the same data as the public REST API under
`/api/v1`: no accounts, no Atlas, no alerts, no admin routes and no writes. Every tool is answered
by the same handlers that serve REST, so filters, limits and errors match.

## Turning it on

Two steps, both needed:

1. Set `mcp.enabled: true` in `config.yaml` and restart beacon-server.
2. Make your reverse proxy forward `/mcp` to beacon-server. Deployments set up before this
   feature send `/mcp` to the web app. See [Reverse proxy](reverse-proxy.md#mcp).

```yaml
mcp:
  enabled: true
```

The server logs one line at startup with the mode, the number of keys and the number of tools.
While it is off, `/mcp` answers `404`.

## Public or private

The same block decides who may connect.

| Setup | Who can connect |
|---|---|
| `enabled: false` (default) | No one. |
| `enabled: true`, no keys | Anyone. Public mode. |
| `enabled: true`, one or more keys | Only callers that send a key. Private mode. |

In private mode every request needs the header `Authorization: Bearer <key>`. A request without a
valid key gets `401` and learns nothing about the tools.

Give each caller its own named key, so you can see who is calling and revoke one without touching
the others. Put the keys in `BEACON_MCP_KEYS` in `.env`, as `name:key` pairs separated by commas:

```
BEACON_MCP_KEYS=discord-bot:3f9c...64 hex...,ops:a81d...64 hex...
```

`openssl rand -hex 32` makes a good key. A key must be at least 32 characters with no whitespace;
anything shorter stops startup. A name is 1 to 32 characters of `a-z`, `0-9`, `-` and `_`.

To give a key its own rate limit, name it in `config.yaml` and leave the key itself in `.env`:

```yaml
mcp:
  enabled: true
  keys:
    - name: discord-bot
      requests_per_minute: 600
```

A `key:` written in `config.yaml` also works, but that file is copied into
[backups](backup-export.md) as it is, so the environment is the better place. Send keys only over
HTTPS, and treat one like any API key: if it leaks, replace it and restart.

Private mode suits clients that can send a header or token: bots built on a model API, command-line
and desktop coding assistants, and your own scripts. Hosted chat apps that only accept connectors
with no sign-in, or with OAuth sign-in, cannot use a key. They work only with a server in public
mode.

## What a public endpoint exposes

Nothing new: MCP serves what `/api/v1` already serves to anyone. It does make that data easier to
collect and summarise, including node locations and the text of public channel messages. If you
would not want an outside party's assistant reading it, run private mode or leave MCP off.

## Limits

MCP has its own limits, separate from the REST rate limit.

| Setting | Default | What it does |
|---|---|---|
| `requests_per_minute` | `120` | Budget per client in a one-minute window. A client is a key in private mode, an IP address in public mode (IPv6 per /64). Over it: `429` with `Retry-After`. |
| `keys[].requests_per_minute` | the value above | Budget for one key. |
| `max_concurrent` | `16` | Tool calls and resource reads running at once, all clients together. |
| `max_concurrent_per_client` | `8` | The same, for one client. An assistant often makes several calls in parallel. |
| `allowed_origins` | none | Extra browser origins (`scheme://host[:port]`) allowed to call `/mcp`. |

Every limit is 1 to 100000; anything else stops startup.

Each request to `/mcp` costs one from the budget, and so does every lookup it leads to. A simple
tool call is one request and one lookup, so it costs two; a node health check reads four things and
costs five. One call may make at most 8 lookups, run for 25 seconds and return 96 KB. Past any
of those limits it fails with a message that says how to ask for less. Most lists return 20 rows
by default and 50 at most. The area tool lists up to 1,000 IATAs and 1,000 regions and tells
you when it has left some out.

Requests carrying an `Origin` header (browsers) are accepted only from the web app
(`https://` and `WEB_DOMAIN`, or `DOMAIN` when that is unset), from `allowed_origins`, and from
the server's own host when the scheme matches the connection; others get `403`. Requests without
one are not affected. Behind a proxy that terminates TLS, beacon-server sees plain HTTP, so a page
on `https://` and the server's own host passes only through `DOMAIN` or `allowed_origins`.
A browser-based client on another origin also needs `POST` in `cors.allowed_methods` and the MCP
request headers in `cors.allowed_headers`.

Assistants that reach your server through a model provider all arrive from that provider's
addresses. In public mode they share one IP budget, which is another reason to give your own bot a
key.

The [fail2ban jails](../app_config/fail2ban/README.md#mcp-endpoint) for `/api/` do not count
`/mcp`. Two looser ones do: a flood jail and one for clients that keep going through their 429s.
They ship in observe mode. Read the note there about shared provider addresses before enforcing
them.

## Live updates

Clients that support MCP subscriptions can ask to be told when a node or an observer changes, and
then read it again. The notice says only that something changed. Subscribing needs protocol
revision `2026-07-28`, which opens one stream for many resources. The endpoint has no sessions, so
older clients that subscribe one resource at a time are refused.

| Setting | Default | What it does |
|---|---|---|
| `subscriptions.enabled` | `true` | Offer change notices for nodes and observers. |
| `subscriptions.traffic` | `false` | Also offer them for packets and channels. Busy servers see a lot of these. |
| `subscriptions.max_streams` | `64` | Open streams, all clients together. |
| `subscriptions.max_streams_per_client` | `4` | Open streams for one client. |
| `subscriptions.max_duration` | `30m` | A stream is closed after this long (1m to 24h); the client opens a new one. |
| `subscriptions.debounce` | `500ms` | At most one notice per resource in this interval (0 to 10s). |

A stream watches at most 50 resources. A client that stops reading its stream is dropped after
about 30 seconds. Notices are best effort: one can be missed when the server
is busy, and nothing is replayed after a reconnect. The reverse proxy must not buffer `/mcp` and
must let a response stay open for longer than `max_duration`.

## What assistants get

- **40 read-only tools** cover areas, nodes, observers, polling, telemetry, network statistics,
  rankings, packets, channels, messages, routes, traces, brokers and scopes. You can compare two
  areas, nodes or observers, find the relays carrying traffic between areas, trace
  [crossings](api-contract.md#crossings) and check [repeater reach](api-contract.md#node-reach).
  Two of the tools let you list and call any of the 57 public read operations.
- **Resources** for single nodes, observers, packets, channels, traces, regions and IATA areas,
  under `beacon://` URIs.
- **11 prompts** for common tasks such as diagnosing a node or reporting on an area.
- **10 skills**, short guides the assistant can load, through the MCP skills extension.

Tools take a node or observer by UUID, name or public key. When a name matches several, the result
lists the candidates and the assistant calls again with the right one. See also
[Asking the user](#asking-the-user).

Times in tool results are ISO 8601 UTC. The two raw operation tools keep epoch milliseconds, as
REST does. A page cursor works only with the tool and the filters that produced it, and keeps a
relative window such as `24h` fixed across pages. Cursors from an earlier Beacon version are
refused; start the list again. A bot that parses results itself should expect both changes.

Node names, channel messages and similar text are written by anyone on the radio network. The
server strips control characters from them, marks results that contain them, and tells the
assistant to treat them as data. If you connect a bot that posts in public, tell it the same in its
own instructions.

## Asking the user

An assistant can ask for a choice instead of a candidate list by sending `onAmbiguous=ask_user`.
A client on protocol revision `2026-07-28` that supports forms then shows the user the candidates
and sends the answer back with the next call. Other clients get the candidate list as before.

The server keeps nothing between the two calls. The choice travels in a token signed with a key
that each process makes at start, and it expires after 10 minutes. With several replicas behind
one `/mcp`, set the same `BEACON_MCP_CHOICE_SIGNING_KEY` on all of them (see
[Configuration](configuration.md)); otherwise a choice made on one replica fails on another and
the assistant asks again.

## Connecting a client

Point the client at `https://<your-domain>/mcp` as a remote MCP server using Streamable HTTP. In
private mode add the key as a bearer token; most clients call the field "authorization token" or
let you set an `Authorization` header.

The endpoint speaks the current protocol revision (`2026-07-28`) and earlier ones back to
`2024-11-05`. It is a single `POST` endpoint with no sessions. Clients that only know the older
two-endpoint HTTP+SSE transport cannot connect.

Responses are plain JSON. With `mcp.progress: true`, a response may come as a stream (SSE)
instead, and the long tools (node diagnosis, crossings, repeater reach, the network overview and
the node and area comparisons) send progress on it to clients that ask for it. The proxy routes in
[Reverse proxy](reverse-proxy.md#mcp) already pass streams through.

The tool list is about 45 KB. A client sends it to its model with every request, so a bot on a
small budget should enable only the tools it needs, if its client can filter them.

## Checking it works

```sh
curl -s https://<your-domain>/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'Authorization: Bearer <key>' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

Leave the `Authorization` line out in public mode. You should get JSON listing the tools.

| You get | Cause |
|---|---|
| The web app's HTML, or its `404` page | The proxy does not forward `/mcp` yet. |
| `404` from beacon-server | `mcp.enabled` is not `true`, or the server was not restarted. |
| `401` | Private mode and the key is missing or wrong. |
| `403` | A browser request from an origin that is not allowed. |
| `429` | Over `requests_per_minute`. |

## Metrics

On the [admin listener](operations.md), all prefixed `beacon_mcp_`:

| Metric | What it counts |
|---|---|
| `tool_calls_total{tool,outcome}` | Tool calls by tool and outcome: `ok`, `not_found`, `ambiguous`, `asked` (the user was asked to choose) or an error code such as `INVALID_ARGUMENT`. |
| `tool_seconds{tool}` | How long tool calls take. |
| `reads_total{status}` | The REST reads made for MCP. |
| `rejected_total{reason}` | Requests turned away: `origin`, `key`, `rate` or `streams`. |
| `streams` | Open subscription streams. |

The log has one line per tool call with the tool, the caller (a key's name, or `public`), the
outcome, the duration and, when the request carries a W3C `traceparent` header, its trace ID.
Arguments, results and keys are never logged.
