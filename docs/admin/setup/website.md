# Change how the site looks

Set the ones you want in `.env`. These are examples:

```bash title=".env"
# The name in the top left corner
VITE_APP_NAME=Ottawa Mesh

# A notice above every page
VITE_BANNER=Maintenance tonight. [Details](https://example.com)

# Where the map starts
VITE_MAP_CENTER=45.4,-75.7
VITE_MAP_ZOOM=8

# Tabs to hide
VITE_DISABLED_TABS=Routes,Traces

# The only themes people can choose
VITE_ENABLED_THEMES=meshmapper_dark,meshmapper_light

# No loading screen
VITE_SKIP_SPLASH=true
```

Then apply them:

=== "One server"

    ```bash
    docker compose up -d app web
    ```

=== "Two servers"

    On the web server:

    ```bash
    docker compose up -d beacon-web
    ```

    `VITE_APP_NAME` is also used in the mail Beacon sends. If you have mail turned on, set it on the
    API server too, and run `docker compose up -d app` there.

## Fahrenheit and miles

Units are set in `config.yaml` and are the same for everyone:

```yaml title="data/app/config.yaml"
display:
  temperature_unit: f
  distance_unit: imperial
```

Apply it:

```bash
docker compose restart app
```
