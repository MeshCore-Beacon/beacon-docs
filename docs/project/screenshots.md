# Taking screenshots

Screenshots on this site come from a demo instance in `demo/`. It is the real Beacon web app running
against an invented network.
Every name, key, position and message is made up. It never contacts a Beacon server; only the map
background is fetched from the internet.

Build the web app once:

```bash
git clone https://github.com/MeshCore-Beacon/beacon-web.git ../beacon-web
(cd ../beacon-web && npm ci && npm run build)
```

Look around at `http://127.0.0.1:8090`:

```bash
uv run --group demo python demo/server.py ../beacon-web/dist
```

Retake the screenshots in `docs/assets/screenshots/`, all of them or only the ones you name. The
`live-map` clip needs `ffmpeg` and takes about a minute:

```bash
uv run --group demo playwright install chromium
uv run --group demo python demo/screenshots.py ../beacon-web/dist
uv run --group demo python demo/screenshots.py ../beacon-web/dist atlas live-map
```
