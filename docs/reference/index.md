# Reference

Details to look things up in. To install and run a server, start with the
[Admin guide](../admin/index.md).

## Settings

- [config.yaml](server/config-file.md) and [environment variables](server/environment.md)
- [Example files](server/example-files.md): the templates in full, with every default
- [Log messages](server/log-messages.md)

## How it works

- [High level design](high-level-design.md): the parts of Beacon and how a packet moves through them
- [Running the server](server/running.md): startup, shutdown, retention and background jobs
- [Brokers and topics](server/mqtt.md), [Reverse proxy](server/proxy.md)
- [User accounts](server/accounts.md), [Alerts](server/alerts.md),
  [Repeater polling](server/polling.md), [Telemetry requests](server/telemetry-requests.md),
  [MCP endpoint](server/mcp.md), [Atlas](atlas.md)
- [How Beacon protects data](server/security.md), [fail2ban](server/fail2ban.md),
  [Backup archive](server/backup-archive.md)

## API

- [API contract](api-contract.md): REST, WebSocket, admin endpoints and errors
- [Observer directory](observer-directory.md): the observer list with traffic counts

## Large servers

For servers with a lot of traffic or a database of many gigabytes.

- [Deploying a release](large/deploying.md), [Database tuning](large/database.md),
  [Settings](large/settings.md)
- [Read models](large/read-models.md), [Plan checks](large/plan-checks.md)
- [Monitoring](large/monitoring.md), [CPU profiling](large/profiling.md)

## Versions

- [Version notes](versions/index.md): what to change when you update
- [Releases and versioning](releases.md): version numbers and image tags
- [Design history](design-history.md): ideas that are not built, and old design questions
