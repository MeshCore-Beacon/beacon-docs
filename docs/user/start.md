# New to Beacon

## What Beacon is

[MeshCore](https://meshcore.io) is a way to send messages between small radios, without the internet or a
mobile network. If two radios are too far apart, other radios called repeaters pass the message on.
Together they form a mesh.

Your own radio tells you little about how far a message got, or which repeaters carried it. Beacon is a
website that shows this.

```mermaid
flowchart TB
    A[Your radio] --> B[Repeater]
    B --> C[Observer]
    C -->|internet| D[Beacon]
```

An **observer** is a radio that someone has set up to report everything it hears. Beacon collects the reports
from all observers in the area. If no observer hears a message, Beacon does not know about it.

Each Beacon site covers its own area and is run by people there. If you do not know the address of yours, ask
in your local MeshCore group.

## Try it

You need no account for this.

### Find your radio

1. Open the **Nodes** tab and search for your radio's name.
2. Click it. You see its type, when it was last heard and which radios are next to it.

Is it not there? See [Why is my radio not in Beacon?](questions.md#radio-missing)

### See how far a message got

1. Send a message in a public channel from your MeshCore app.
2. Open the **Channels** tab and choose the channel. The number on your message, such as **×17**, is how many
   times it was heard.
3. Choose **View packet** to see which observers heard it, and through which repeaters.

### Watch the mesh

Open the **Map** tab and press **Live Map**. You see messages and other traffic move between the repeaters as
it happens.

## What to read next

- [Finding your way around](first-look.md) explains the parts of the screen.
- [Words in Beacon](words.md) explains words such as node, hop and SNR.
- [Atlas](atlas.md) is where you save the radios you care about.
