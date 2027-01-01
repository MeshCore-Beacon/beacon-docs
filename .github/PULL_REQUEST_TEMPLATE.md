## What this PR does

A clear description of the change and why it was made.

## Type of change

- [ ] Documentation fix (typo, broken link, clarification)
- [ ] Documentation addition / restructure
- [ ] Deployment change (compose, config, Caddyfile)
- [ ] New deployment type
- [ ] Other:

## Checklist

- [ ] This PR targets `dev`, not `main`
- [ ] Docs match the actual files in `docker-deployment-*/` and `config-examples/`, and the code where the behaviour lives there
- [ ] Settings in `docs/admin/install/one-server.md` and `docs/reference/server/environment.md` are in sync with the example config files
- [ ] `uv run zensical build --clean --strict` reports no issues, and external links resolve
- [ ] Any changed `docker-compose.yml` passes `docker compose config`
- [ ] No real secrets, passwords, channel keys, or MQTT credentials committed
- [ ] No em dashes
- [ ] I have read [Contributing](https://mcbeacon.net/project/contributing/)

## Notes for reviewers

Anything specific reviewers should look at?
