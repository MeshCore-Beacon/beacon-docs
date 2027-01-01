# Change a setting

Beacon has two settings files, both in the folder you start it from:

| File | What is in it |
|---|---|
| `.env` | Passwords, keys, addresses and how the website looks |
| `data/app/config.yaml` | Your network, which features are on, and how long data is kept |

## Apply a change

Beacon reads both files when it starts. After you save, run the command for what you changed:

=== "One server"

    | You changed | Run |
    |---|---|
    | `config.yaml` | `docker compose restart app` |
    | A `VITE_` setting in `.env` | `docker compose up -d web` |
    | Anything else in `.env` | `docker compose up -d app` |
    | `docker-compose.yml` | `docker compose up -d` |

=== "Two servers"

    | You changed | Run | On |
    |---|---|---|
    | `config.yaml` | `docker compose restart app` | API server |
    | `.env` on the API server | `docker compose up -d app` | API server |
    | `.env` on the web server | `docker compose up -d beacon-web` | Web server |
    | `docker-compose.yml` | `docker compose up -d` | The server you changed |

Visitors see changes to the website the next time they load the page.

## Check that it worked

```bash
docker compose ps
docker compose logs --tail 30 app
```

If a value is wrong, `app` stops and the log names the setting. Fix it and run the command again. See
[Why does Beacon stop on a setting?](../maintain/troubleshooting.md#startup-fails-on-a-config-value)

!!! tip "Indentation matters in `config.yaml`"

    Use spaces, not tabs, and keep the indentation shown in the examples. If a block such as
    `websocket:` is already in the file, add your lines to it instead of writing the block twice.

## Find a setting

- [config.yaml](../../reference/server/config-file.md): what each block does.
- [Environment variables](../../reference/server/environment.md): everything that can go in `.env`.
- [Example files](../../reference/server/example-files.md): both files in full, with every default.
