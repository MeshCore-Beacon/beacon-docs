# Describe your network

Beacon shows packets without this, but it does not know what your areas are called or how to read
your channels. All of it goes in `data/app/config.yaml`. The file comes with examples from Canada;
replace them with your own.

If MeshMapper covers your area, [import it](meshmapper.md) instead and add only what is missing.

## Areas

Every observer reports under an airport code (IATA), such as `YOW` for Ottawa. Beacon adds a code the
first time it hears it. Give it a name and a position here:

```yaml title="data/app/config.yaml"
iatas:
  YOW:
    name: Ottawa
    lat: 45.3225
    lng: -75.6692
```

## Regions

A region is a group of areas. Regions are what people choose in the **Region** menu.

```yaml title="data/app/config.yaml"
regions:
  - slug: eastern-canada # (1)!
    name: Eastern Canada
    center_lat: 45.0 # (2)!
    center_lng: -75.0
    zoom_level: 5
    iatas: [YOW, YYZ]
```

1.  A short name without spaces. It is used in links and in other places in this file.
2.  The centre and zoom decide what the map shows when someone picks the region.

## Channels

Beacon can show messages only from channels it has the key for.

```yaml title="data/app/config.yaml"
channel_keys:
  hashtags:
    - meshcore
    - ottawa
  keys:
    "11": # (1)!
      key: "8b3387e9c5cdea6ac9e5edbaa115cd72"
      name: "Public"
```

1.  The channel hash, two hexadecimal characters.

- **Hashtag channels** need only the name, without `#`.
- **Other channels** need the channel hash and the key.

Everyone who can open your site can read the channels you add. When you add a channel, Beacon also
decrypts the messages it already has stored.

## Scopes

Skip this if your mesh does not use transport scopes. Each scope belongs to one of your regions:

```yaml title="data/app/config.yaml"
scopes:
  - name: ottawa
    region: eastern-canada
```

## Which observers to accept

`ingest` limits Beacon to observers in some countries, continents or areas. An observer has to match
only one of the lines.

```yaml title="data/app/config.yaml"
ingest:
  allow_countries: [CA]
  allow_iatas: [PAE]
```

Remove the whole block to accept every observer on your broker.

## Apply it

```bash
docker compose restart app
```

Then open the site. Your regions should be in the **Region** menu and your channels under
**Channels**.
