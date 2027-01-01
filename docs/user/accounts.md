# Your account

You do not need an account to look around. With one, you can:

- see your [Atlas](atlas.md) on all your devices
- get [alerts](alerts.md) about your radios
- [request telemetry](request-telemetry.md)

An account works only on the server where you created it. If there is no **Sign in** in the menu at the top
right, the server has accounts turned off.

## Create an account

1. Open the menu at the top right and choose **Sign in**, then **Create an account**.
2. Enter a username, your email and a password of at least 12 characters.
3. Open the link in the mail you get. It works for 24 hours, and the account exists only once you
   have used it.

/// details | Why did I get no mail?
    type: question

Check the spam folder, then choose **Send it again**. Beacon shows the same message whether or not the
address can be used, so it never reveals who has an account.

///

## Sign in

![The sign-in form](../assets/screenshots/sign-in.webp){ width="320" height="408" }

Use your username or your email. After 10 wrong passwords in 15 minutes, sign-in is blocked for 15
minutes. Resetting your password lifts the block.

### In the phone app

1. Choose **Sign in**. The app opens the website.
2. Sign in there and choose **Continue**. Do this only if you just started it yourself on the same phone.

Beacon mails you each time an app signs in.

## Reset a forgotten password

Choose **Forgot password?** and enter your email. The link works for one hour. Setting a new
password signs you out everywhere.

## Change your details

Open **Profile**:

- **Account:** change your display name or email. A new email takes effect once you open the link
  sent to it.
- **Password:** changing it signs you out of your other devices.
- **Devices:** see where you are signed in and sign out any device.
- **Delete account:** removes your account and everything saved to it, including your Atlas, alerts
  and telemetry requests. This cannot be undone.

## Questions

/// details | How long do I stay signed in?
    type: question

A browser stays signed in for 30 days after you last used it, and the phone app for 180 days. The app has to
sign in again after a year, however often you use it. You can have at most 10 app sign-ins, and a new one ends
the oldest.

///

/// details | Why does the button say Sign in with MeshMapper?
    type: question

Your sign-in is managed at the MeshMapper portal. Change your password and email there. Email alerts are not
available on such a server.

///

/// details | What does Beacon store about me?
    type: question

Your username, display name, email, a one-way hash of your password, and your sign-ins with their IP address
and browser. The full list is in
[What Beacon stores about a user](../reference/server/accounts.md#what-beacon-stores-about-a-user).

///
