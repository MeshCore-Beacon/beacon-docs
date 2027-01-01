# Atlas

Atlas is your own page for the radios you want to keep an eye on. Each one gets a card with its recent
activity.

![Atlas cards](../assets/screenshots/atlas.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![Atlas cards, on a phone](../assets/screenshots/atlas-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

## Add a radio

1. Search by name or public key, or switch to observers.
2. Choose **Add**.

The start of the public key is shown beside each node, in case two have the same name. You can save 20
radios unless the server sets another limit.

## Read a card

The dot before the name is green if the radio was heard recently and amber if not. For an observer it shows
whether the observer is online.

The icons below the name open different tabs. A card has only the tabs that apply to that radio.

| Tab | What it shows |
|---|---|
| Analytics | How often the node was heard, its mean SNR and RSSI, and the hours it was active |
| Heard by | The observers that heard its latest packet |
| Observer | What it received as an observer, and its own battery, airtime and noise floor |
| Telemetry | Battery, noise floor, uptime, airtime and more from a [polled repeater](telemetry.md) |
| Poller | The repeaters it polls, and how many more it can take |

Choose 24 hours, 3 days or 7 days at the top of the page. Click a graph to open a larger one with exact
values.

## Change the values on a card

On the Observer and Telemetry tabs, click a label such as **Battery** and choose another value. **Reset
tiles** brings back the original four.

![The list of values on a Telemetry card](../assets/screenshots/atlas-tiles.webp){ width="400" height="297" loading="lazy" }

## Arrange your cards

Press **Edit**, which is a pencil on a phone.

![The Atlas while editing](../assets/screenshots/atlas-edit.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The Atlas while editing, on a phone](../assets/screenshots/atlas-edit-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }

- **Move a card** by dragging the dots.
- **Choose the tab it opens on** with the pin.
- **Remove it** with the x. This also deletes its [alerts](alerts.md).

## Keep your Atlas

Without an account, the cards are saved in your browser and disappear if you clear its site data. If you
[sign in](accounts.md), they follow you to every device, including the phone app.

**Export** saves the cards to a file, and **Import** loads one. Importing replaces your current cards.

/// details | What happens to my cards when I sign in?
    type: question

They are added to your account the first time.

///

/// details | What if I change my Atlas on two devices at once?
    type: question

The change that was saved first is kept, and Beacon tells you on the other device.

///

/// details | Can I use my cards on another Beacon server?
    type: question

Nodes work on another server if you export and import them. Saved observers belong to the server they came
from.

///

How each value is calculated is in the [Atlas reference](../reference/atlas.md).
