# MeshCore Beacon

Beacon watches a MeshCore mesh from above. It listens to the MQTT brokers that observers publish
into, decodes every LoRa packet it hears, stores it, and shows the network live on a map and in
lists.

Read the [Beacon documentation](https://mcbeacon.net/) or browse the deployment files here.

- [Deploy Beacon](https://mcbeacon.net/admin/install/one-server/)
- [Upgrade](https://mcbeacon.net/admin/maintain/update/)
- [Troubleshooting](https://mcbeacon.net/admin/maintain/troubleshooting/)

## Read the docs locally

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed:

```bash
uv run zensical serve
```

Open `http://localhost:8000/`. The pages are in `docs/` and the navigation is in `zensical.toml`.

## Contributing

See [Contributing](https://mcbeacon.net/project/contributing/) and the [Code of Conduct](https://mcbeacon.net/project/code-of-conduct/).
Report security issues as described in the [Security Policy](https://mcbeacon.net/project/security-policy/), not in
public channels.

## License

[GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0).
