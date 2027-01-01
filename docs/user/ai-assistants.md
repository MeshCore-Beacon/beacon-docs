# AI assistants

You can ask an AI assistant, such as Claude or ChatGPT, about the mesh, and it looks up the answer in Beacon.
It can only read, and only what anyone can see on the site.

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

Use the site's address followed by `/mcp`, for example `https://beacon.example.com/mcp`. Choose your
program:

=== "Claude"

    1. Open [Connectors](https://claude.ai/customize/connectors) and choose **Add**, then **Add custom
       connector**.
    2. Enter the address.
    3. Under **Sign-in method**, choose **No sign-in**. On a private server, choose **API key** and
       send the key as a bearer token.
    4. Choose **Add**.

=== "ChatGPT"

    1. On the web, open **Plugins**, press the plus button and choose **Add custom MCP server**.
    2. Enter a name and the address.
    3. Choose **No authentication**, accept the warning and create the plugin.
    4. Install the plugin. Type `@` in a chat to use it.

    This works with public servers. Your plan or workspace may not allow custom servers.

=== "Claude Code"

    ```bash
    claude mcp add --transport http beacon https://beacon.example.com/mcp
    ```

    On a private server, add the key:

    ```bash
    claude mcp add --transport http beacon https://beacon.example.com/mcp \
      --header "Authorization: Bearer <key>"
    ```

=== "VS Code"

    1. Run **MCP: Add Server** from the Command Palette.
    2. Choose **HTTP** and enter the address.
    3. Enter a name, such as `beacon`.

=== "Other clients"

    Add a remote MCP server that uses Streamable HTTP. On a private server, set the header
    `Authorization: Bearer <key>`. Clients that support only the older HTTP+SSE transport cannot
    connect.

Menus in these programs change often. If a step does not match, search the program's own help for
"remote MCP server".

## Before you rely on an answer

Assistants can misread data. Open the node or packet in Beacon to check anything that matters.
Beacon also knows only what observers heard, so a repeater that looks silent may be working.

Node names and channel messages are written by anyone on the radio network, and some may be written
to trick an assistant. Beacon marks this text as data. If you run a bot that posts in public, tell it
in its instructions to treat names and messages the same way.

What the connection offers to programs is described in the
[MCP reference](../reference/server/mcp.md#what-clients-get).
