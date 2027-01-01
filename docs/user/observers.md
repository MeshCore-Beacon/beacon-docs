# Observers

An observer is a radio that reports everything it hears to Beacon. If you run one,
you can check here that it works and how much it hears.

![The page for an observer](../assets/screenshots/observers.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The page for an observer, on a phone](../assets/screenshots/observers-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

Choose an observer in the list. Its page has:

- how many packets it heard over 24 hours, 7 days or 30 days, and of what type
- SNR and RSSI of what it received
- battery, uptime, noise floor, airtime and receive errors, if the observer reports them
- the adverts it has heard
- its model, firmware, radio settings and brokers

An observer is **Online** if it sent a status report in the last 5 minutes.

## Compare two observers

Choose **Compare with…** on an observer's page, or **Compare observers** under Analytics.

![A comparison of two observers](../assets/screenshots/compare.webp){ .bh-wide data-gallery="wide" width="2000" height="1600" loading="lazy" }
![A comparison of two observers, on a phone](../assets/screenshots/compare-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

This counts the flood packets that only one of them heard, and those both heard. Packets that both missed are
not counted, so it does not show packet loss.

## Questions

/// details | Why do packets arrive from an observer that is offline?
    type: question

Only its status reports are missing. Packets are sent separately.

///

/// details | Why are SNR and RSSI missing?
    type: question

A broker between the observer and the server may be removing them. The page says so when that is the case.

///

/// details | How do I add my own observer?
    type: question
    attrs: {id: add-your-own-observer}

The server's admin decides which brokers Beacon reads from. Ask them where your observer should send its
packets.

///
