# Traces

Someone who runs a trace from their MeshCore app sends a packet along a path they chose, and each repeater
adds the SNR it measured. Here you can see the
result, and find the weak step in a path.

![A trace with the signal at each hop](../assets/screenshots/traces.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![A trace with the signal at each hop, on a phone](../assets/screenshots/traces-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

- **Trace** shows those with several hops, and **Ping** those to a single repeater.
- **Click a trace** to see each packet that belongs to it. Under each repeater is the SNR it measured.

/// details | Why does a hop have no SNR value?
    type: question

The packet had not reached that repeater when this copy was heard.

///
