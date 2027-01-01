# Common questions

Click a question to open the answer.

## Missing radios and packets

/// details | Why is my radio not in Beacon?
    type: question
    attrs: {id: radio-missing}

A radio appears when an observer hears its advert. Send an advert from it, and check under [Observers](observers.md)
that there is an observer within reach.

Also check the **Region** menu at the top. Choose all regions while you look.

///

/// details | Why is my radio in the list but not on the map?
    type: question
    attrs: {id: not-on-the-map}

It has sent no position in its adverts. Set a position on the radio and send a new advert.

///

/// details | Why does it say my repeater was last seen hours ago?
    type: question
    attrs: {id: last-seen}

"Last seen" is when an observer last heard it. A quiet repeater is heard only when it advertises, so it
can be working and still go unseen for hours.

///

/// details | Why can I not find an old packet or message?
    type: question
    attrs: {id: old-packets}

Packets and messages are deleted after 7 days, unless the server sets another time.

///

/// details | Why is there no tab for something in this guide?
    type: question
    attrs: {id: missing-tab}

The server has it turned off. Accounts, alerts, telemetry and AI assistants are optional, and tabs can be
hidden. Ask the server's admin.

///

## Channels

/// details | Why can I not read the messages in a channel?
    type: question
    attrs: {id: channel-key}

Beacon shows messages only from channels it has the key for. Ask the server's admin to add the channel.
Everyone who can open the site can then read it.

///

/// details | Can Beacon read my direct messages?
    type: question
    attrs: {id: direct-messages}

No. They are encrypted, and only the two people in the conversation can read them. Beacon does show that a
packet was sent, and the sender and the recipient when they are known.

///

/// details | Why does a message come from someone who did not write it?
    type: question
    attrs: {id: sender-name}

A sender's name is part of the message and is not verified. Anyone with the channel key can write under any
name.

///

## Telemetry

/// details | Why does my repeater have no battery or temperature?
    type: question
    attrs: {id: no-telemetry}

Somebody's observer has to ask the repeater for it. You can
[request telemetry](request-telemetry.md), or [let your own observer do it](observer-polling.md).

///

/// details | Why are there gaps in a chart?
    type: question
    attrs: {id: gaps}

No usable value arrived for that time. The observer missed a poll, the repeater does not report that value,
or it is polled only every few hours. It does not mean that the repeater was down.

///

## Account and alerts

/// details | Why did I get no mail when I created an account?
    type: question
    attrs: {id: no-mail}

Check the spam folder, and then choose **Send it again**. Beacon shows the same message whether or not the
address can be used.

///

/// details | Why can I not sign in?
    type: question
    attrs: {id: cannot-sign-in}

After 10 wrong passwords in 15 minutes, sign-in is blocked for 15 minutes. **Forgot password?** lifts the
block. An account works only on the server where you created it.

///

/// details | Why do I get no notifications on my phone?
    type: question
    attrs: {id: no-notifications}

Check that you are signed in to the app, that push is on under **How alerts reach you** in your profile, and
that the phone allows notifications from BEACON.

///

/// details | Where did my Atlas go?
    type: question
    attrs: {id: atlas-gone}

Without an account it is saved in your browser, and disappears if you clear the site's data. If you
[sign in](accounts.md), it is saved to your account.

///

## Still stuck

Ask the admin of the server you use. For the phone app, see
[BEACON Mobile support](../mobile/support.md#problems). If you run the server yourself, see
[Troubleshooting](../admin/maintain/troubleshooting.md).
