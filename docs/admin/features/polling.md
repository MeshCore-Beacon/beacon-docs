# Repeater polling

Repeaters do not send their battery level or temperature by themselves. With polling on, observers
ask them over the radio, and Beacon shows the answers as charts.

```mermaid
flowchart TD
  B[Beacon] -- "says who asks which repeater" --> O[Observer]
  O -- asks over the radio --> R[Repeater]
  R -- answers --> O
  O -- sends the reading through the broker --> B
```

When several observers can hear the same repeater, Beacon picks one of them. The others take over if
it stops answering.

## Turn it on

1. Add this to `config.yaml`. `mqtt_hosts` is the broker your **observers** publish to, without
    `wss://` or a port:

    ```yaml title="data/app/config.yaml"
    polling:
      enabled: true
      mqtt_hosts: [mqtt1.example.com]
    ```

2. Apply it:

    ```bash
    docker compose restart app
    ```

3. Give your site an RSA certificate. Observers are small devices, and the standard certificate can
    take them too long to check. Follow
    [RSA certificate for observers](../../reference/server/proxy.md#rsa-certificate-for-observers).

4. Ask the people who run observers to set them up. They follow
    [Run a polling observer](../../user/observer-polling.md).

Readings show up on the repeater's page and on its Atlas card. Some values come only every few hours,
so it takes a while before every chart is filled.

![Telemetry charts for a repeater](../../assets/screenshots/telemetry.webp){ width="320" height="517" }

## Change how often repeaters are polled

Each repeater is asked about once an hour. To spend less airtime, make the time longer:

```yaml title="data/app/config.yaml"
polling:
  direct_window: 3h
```

It can be from `30m` to `24h`.

## Pause polling

This tells every observer to stop:

```yaml title="data/app/config.yaml"
polling:
  paused: true
```

To leave out single repeaters, list their public keys under `excluded_nodes`. There is room for 16.
Both also work without a restart, through the
[admin API](../../reference/server/polling.md#pause-exclude-and-block).

## Decide who can poll

Anyone who runs an observer on your broker can take part, and a dishonest one could send made-up
readings. If you do not know everyone, accept only observers you have approved:

```yaml title="data/app/config.yaml"
polling:
  authority: approved
```

Then approve each observer with your [admin key](../security/checklist.md#set-an-admin-key):

```bash
curl -X PUT https://beacon.example.com/api/v1/admin/polling/observers/<public key> \
  -H "Authorization: Bearer $BEACON_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"approved":true,"blocked":false,"note":"run by Sam"}'
```

To block an observer, send `"blocked":true` instead.

## If other Beacon servers use the same broker

Set `foreign_claims: check`, so Beacon does not hand work to observers that follow another server.
Read [Foreign observers](../../reference/server/polling.md#foreign-observers) before you do.

## More

- [Polling problems](../../reference/server/polling.md#troubleshooting)
- [How polling works](../../reference/server/polling.md): how observers are ranked, limits and trust
- [Every polling setting](../../reference/server/config-file.md#repeater-polling)
