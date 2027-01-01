# Example files

The files in the repo that other pages refer to, shown as they are in this version.

## config.yaml

Every `config.yaml` key with its default. [config.yaml](config-file.md#configyaml) is the map
of what each block does.

```yaml title="config-examples/config.yaml.example"
--8<-- "config-examples/config.yaml.example"
```

## .env

The template for `.env` in both the all-in-one stack and the split server host.

```bash title="config-examples/.env.example"
--8<-- "config-examples/.env.example"
```

## Split web host .env

The template for the web host in a [two-server setup](../../admin/install/two-servers.md#the-web-server).

```bash title="docker-deployment-type2/web/.env.example"
--8<-- "docker-deployment-type2/web/.env.example"
```

## Caddyfile

The proxy config the all-in-one stack runs.

```text title="docker-deployment-type1/data/Caddy/CaddyFile/Caddyfile.proxy"
--8<-- "docker-deployment-type1/data/Caddy/CaddyFile/Caddyfile.proxy"
```

## nginx

See [nginx](proxy.md#nginx).

```nginx title="config-examples/nginx/beacon.conf"
--8<-- "config-examples/nginx/beacon.conf"
```

## Apache

See [Apache](proxy.md#apache).

```apache title="config-examples/apache/analyzer-vhost.snippet.conf"
--8<-- "config-examples/apache/analyzer-vhost.snippet.conf"
```

## fail2ban jails

Read [Abuse controls and fail2ban](fail2ban.md) before you enforce these.

=== "Caddy"

    ```ini title="config-examples/fail2ban/caddy/jail.d/beacon-http.conf"
    --8<-- "config-examples/fail2ban/caddy/jail.d/beacon-http.conf"
    ```

=== "Apache"

    ```ini title="config-examples/fail2ban/apache/jail.d/beacon-http.conf"
    --8<-- "config-examples/fail2ban/apache/jail.d/beacon-http.conf"
    ```
