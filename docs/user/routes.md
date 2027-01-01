# Routes

A route is a chain of repeaters that a packet has passed through. Here you can see which repeaters connect two
places, and how often that path is used.

![A route with its repeaters](../assets/screenshots/routes.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![A route with its repeaters, on a phone](../assets/screenshots/routes-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

Click a route to see the names of its repeaters, how often it has been heard and the latest packets that
took it.

## Find the path between two repeaters

1. Open each repeater under [Nodes](nodes.md) and note the first characters of its public key.
2. Enter them in **Find path**. Use 2, 4, 6 or 8 characters. More characters give fewer false matches.
3. Choose **Areas** if you want to limit the search, and then **Search**.

/// details | Why is a path I know of not in the list?
    type: question

Beacon saves a route only when every hop matches a single known node. Routes that have not been seen for 14
days are removed by default.

///
