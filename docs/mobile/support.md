# BEACON Mobile Support

BEACON Mobile is the iOS and Android app for Beacon, a packet analyzer for MeshCore.

[:fontawesome-brands-app-store-ios: App Store](https://apps.apple.com/app/id6818921013){ .md-button .md-button--primary }
[:fontawesome-brands-google-play: Google Play](https://play.google.com/store/apps/details?id=meshcorebeacon.app){ .md-button .md-button--primary }

## Getting started

1. Open the app and tap **Add server**.
2. Enter the address of a Beacon server, such as `https://beacon.example.com`. It is the same address
   you use in a browser.

The app has no server of its own. Ask your local MeshCore community for the address, or
[run your own](../admin/install/one-server.md).

To add more servers, open **Settings → Servers**. Switch between them with the server button at the
top.

## Using the app

The app has the same pages as the website, and the [user guide](../user/index.md) covers both.

- **Sign in** opens the website in your browser. Choose **Continue** there to return to the app. See
  [Your account](../user/accounts.md#sign-in).
- **Notifications** need an account on a server that offers them. Turn on alerts for radios in your
  Atlas as described in [Alerts](../user/alerts.md).
- **Theme and language** are in **Settings**.
- New packets arrive only while the app is open. When you return to it, the app fetches what you
  missed.

## Problems

| What you see | What to do |
|---|---|
| This address did not return Beacon API data | Check the address. It should be the site itself, without a path after the name. |
| Could not connect to this server | Open the address in your phone's browser. If that fails too, the server is down or your connection is. |
| Update BEACON to continue | The server needs a newer app. Update it, or choose another server. |
| No notifications | Check that push is on in your profile and that the phone allows notifications from BEACON. |

If that does not help, [open an issue on GitHub](https://github.com/MeshCore-Beacon/beacon-flutter-app/issues).
Include your phone model, its system version, the app version from **Settings → About** and what
happened.

## Beta testing

- **iPhone and iPad:** join through the public TestFlight link. To send feedback with a picture, take
  a screenshot in the app.
- **Android:** join the testing program on Google Play from the opt-in link, then leave feedback on
  the app's page.

## Contact

Email [MrAlders0n@smal.ca](mailto:MrAlders0n@smal.ca).

## Privacy

See the [privacy policy](privacy.md).
