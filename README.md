# MeshCore Beacon

Beacon watches a MeshCore mesh from above. It listens to the MQTT brokers that observers publish
into, decodes every LoRa packet it hears, stores it, and shows the network live on a map and in
lists.

Read the [Beacon documentation](https://mcbeacon.net/) or browse the deployment files and guides here.

- [Deploy Beacon](docs/admin/install/one-server.md)
- [Upgrade](docs/admin/maintain/update.md)
- [Troubleshooting](docs/admin/maintain/troubleshooting.md)
- [All documentation](docs/index.md)

## Read the docs locally

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed:

```bash
uv run zensical serve
```

Open `http://localhost:8000/`. The pages are in `docs/` and the navigation is in `zensical.toml`.

## Contributing

See [Contributing](docs/project/contributing.md) and the [Code of Conduct](docs/project/code-of-conduct.md).
Report security issues as described in the [Security Policy](docs/project/security-policy.md), not in
public channels.

## License

[GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0).
