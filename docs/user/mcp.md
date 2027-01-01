# Connect an MCP client

You can ask about your mesh in a chat app that supports the Model Context Protocol (MCP).
Beacon gives the app read-only access to the same data anyone can see on the site.

The server's admin has to [turn this on](../admin/features/mcp.md). If the server is private, you also need a
key from them.

## What you can ask

- Is Falcon Ridge up, and how is its battery?
- Who heard the last advert from Granite Peak?
- Which repeaters in Zurich have been quiet for more than 12 hours?
- How busy was the Alps region this week compared with last week?
- Which repeaters carry traffic between Bern and Lugano?
- Compare my two observers over the last 24 hours.
- What was said in #alps today?

If several radios share a name, the assistant gets a list of them and should ask which one you mean.
A public key always identifies one radio.

## Connect

1. In your client, add a remote MCP server and choose Streamable HTTP.
2. Enter your Beacon site's address followed by `/mcp`, for example `https://beacon.example.com/mcp`.
3. For public access, choose no authentication. For private access, enter your key as a bearer
   token. If the client asks for a header, use `Authorization: Bearer <key>`.
4. Save the connection and ask about a repeater you know.

Clients that support only the older HTTP+SSE transport cannot connect. A client that cannot send
a bearer token can connect only to a public endpoint.

## Before you rely on an answer

Assistants can misread data. Open the node or packet in Beacon to check anything that matters.
Beacon also knows only what observers heard, so a repeater that looks silent may be working.

Node names and channel messages are written by anyone on the radio network, and some may be written
to trick an assistant. Beacon marks this text as data. If you run a bot that posts in public, tell it
in its instructions to treat names and messages the same way.

What the connection offers to programs is described in the
[MCP reference](../reference/server/mcp.md#what-clients-get).
