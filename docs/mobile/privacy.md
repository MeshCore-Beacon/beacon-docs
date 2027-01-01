# BEACON Mobile Privacy Policy

_Last updated: January 1, 2027_

BEACON Mobile ("the app") is an open-source iOS and Android client for Beacon, a
real-time analyzer for MeshCore radio mesh networks. This policy explains what
the app does and does not do with your information.

## The short version

- An account is optional. The app works fully without one.
- No analytics, advertising, tracking or crash-reporting SDKs.
- The app does not access your location, contacts, photos, microphone or
  camera.
- Your settings stay on your device.

## Optional accounts

Some Beacon servers offer accounts. You never need one to view packets, nodes, maps or statistics.
If you choose to sign in, you do it on the server operator's web page, and the app then holds a sign-in
token for that server.

- **What the server stores about you:** your username, display name, email address, a hash of your
  password (never the password itself), and your signed-in devices with a label, the IP address and
  app or browser name they connected from, and when they were last used. This is held by the
  operator of that server, under that operator's policies. The server sends you email to confirm your
  address, reset a password, tell you when a new app signs in or your password or email address
  changes, and deliver any email alerts you turn on.
- **What the app stores:** the sign-in token, kept in the platform's secure storage (the iOS Keychain or
  Android Keystore) and removed when you sign out. While you are signed in, the app also keeps your
  display name with its settings, so it can show which account each server uses. The app does not keep
  your password.
- **Ending it:** you can sign out of any device and delete your account in the app's profile screen or on
  the web. Deleting removes your user record, sessions and everything attached to the account from that
  server. A sign-in lasts at most a year, and you can end it earlier from the devices list.

### If the server turns on more features

A server operator can add more features for signed-in users. Each one is held by the operator of
that server, and deleting your account removes it.

- **Synced Atlas.** Your Atlas (your pinned nodes and observers, their names, the tiles you chose and
  the activity range) is stored on the server so your web and app lists match. Each server sets how
  many pins an Atlas holds, 20 by default.
- **Telemetry requests.** You can ask the server to have a repeater polled. The server stores which
  repeater you asked for. If you enter a guest password, it is stored encrypted and shared, sealed,
  with the observer that polls the repeater. Never enter an admin password.
- **Alert rules.** The server stores the alerts you set for radios on your Atlas and when each last
  fired.
- **Push notifications.** If the server sends alerts by push, the app gets a push token from Apple's or
  Google's notification service and registers it with the MeshCore Beacon push server, which the
  Beacon project runs and which every Beacon server sends push through. The push server gives the
  app a device handle for that one server, and the app gives the server the handle and a key it
  made for your device. The handle is tied to your account and signed-in device, is never shown
  back to you, stops being used when that app sign-in ends, and the server deletes it with your
  account. Each alert is encrypted with your device's key, so the push server cannot read it. To
  catch abuse it records which server sent a notification to which handle, when, its size and a
  hash of the encrypted message. The app keeps the handle and the key in the platform's secure storage.
  When you sign out or remove the server from the app, it asks the push server to delete the handle and
  removes its own copy. An alert names a radio and what happened to it. You choose in your profile
  whether alerts reach you by push, by email to your account's address, or both.
- **Sign-in through a portal.** Some servers sign you in through the MeshMapper portal. The server
  then stores only the username and display name the portal gives it, and no password or email
  address.

## What stays on your device

The app stores its settings locally, using the platform's standard app storage:
the Beacon servers you have added, your selected region, theme, language and map
preferences, and your Atlas for each server. This data never leaves your device
unless you back up your device through Apple or Google, with one exception: on a
server with synced Atlas, signing in stores your Atlas on that server (see Synced
Atlas above). Deleting the app deletes it.

## Network connections the app makes

To work, the app connects to:

1. **The Beacon servers you add.** The app has no built-in server: it only
   connects to servers whose address you enter, including ones you host. It
   requests packet, node, observer and statistics data from it over HTTPS or
   WebSocket. Like any web server, that server sees your IP address and the
   requests made. Each server is run by its own operator, under that operator's
   own policies.
2. **Map tile providers.** Map imagery is loaded from
   [OpenFreeMap](https://openfreemap.org) and elevation data from the public
   AWS Terrain Tiles dataset. These providers see your IP address and the map
   areas requested, as with any map.
3. **Push notifications.** Only on a server that sends alerts by push, and only
   while you are signed in there: the app gets a push token from Apple's or
   Google's notification service and registers it with the MeshCore Beacon push
   server at `push.mcbeacon.net` or its previous address, `push.meshcorebeacon.ca`, depending on the
   Beacon server's settings (see Push notifications above).

The app sends no personal information to these services beyond what any network
request carries, such as your IP address.

## Mesh data shown in the app

The app displays radio traffic that MeshCore devices broadcast publicly, as
collected by Beacon servers: node names, public keys, advertised positions,
packet routes, signal readings and messages on public channels. This is not
data about you as an app user. If you operate a MeshCore node and want data
about it removed from a Beacon server, contact that server's operator.

## Children

The app is not directed at children. It collects no personal information itself; an
account, if you create one, is held by the server operator.

## Changes

Updates to this policy will be published on this page with a new date.

## Contact

Questions about this policy: [MrAlders0n@smal.ca](mailto:MrAlders0n@smal.ca)
or [open an issue](https://github.com/MeshCore-Beacon/beacon-flutter-app/issues).
