# Import from MeshMapper

If [MeshMapper](https://meshmapper.net) covers your area, Beacon can fetch your network's details
from there, so you do not have to write them yourself.

| Import | What you get |
|---|---|
| `zones` | Area names, positions and borders on the map. With `import_groups`, regions too. |
| `scopes` | The names of your transport scopes |
| `channels` | The public hashtag channels |
| `repeaters` | Hardware, antenna, height and notes on a repeater's page |

![A repeater's MeshMapper details in Beacon](../../assets/screenshots/meshmapper.webp){ width="420" }

## Turn it on

1. Ask your local MeshMapper admin for a **regional API key**. If you cover several regions, ask for
   a key for the group. The key from the MeshMapper phone app does not work.
2. Add it to `.env`:

    ```bash title=".env"
    MESHMAPPER_API_KEY=your-key
    ```

3. Choose what to import in `config.yaml`:

    ```yaml title="data/app/config.yaml"
    meshmapper:
      zones:
        enabled: true
        import_groups: true
      scopes:
        enabled: true
      channels:
        enabled: true
      repeaters:
        enabled: true
    ```

4. Apply both changes:

    ```bash
    docker compose up -d --force-recreate app
    ```

## Good to know

- What you write in `config.yaml` comes first. MeshMapper fills in the rest. Borders are the
  exception: an imported border replaces yours.
- Beacon fetches repeater details every 6 hours and the rest once a day.
- If MeshMapper cannot be reached, Beacon keeps what it fetched last.

If nothing is imported, see
[Why is nothing imported from MeshMapper?](../maintain/troubleshooting.md#meshmapper-imports-are-unconfigured-or-stale)
