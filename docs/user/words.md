# Words in Beacon

## Radios

**Node**
:   Any MeshCore radio: companion, repeater, room server or sensor.

**Companion**
:   The radio a person uses with the MeshCore app.

**Repeater**
:   A radio that passes packets on, so they reach further.

**Room server**
:   A radio that stores messages, so people can read them later.

**Sensor**
:   A radio that reports measurements, such as temperature.

**Public key**
:   A long code that identifies one radio. Names can be the same on several radios, but the key is not.

**Observer**
:   A radio that reports every packet it hears to the server. All data in Beacon comes from observers.

**Broker**
:   The server on the internet that observers send their reports to. Beacon reads them from there.

**Telemetry**
:   What a repeater reports about itself, such as its battery level and temperature.

**Poller**
:   An observer that also asks repeaters for their [telemetry](telemetry.md).

## Packets

**Packet**
:   One transmission on the mesh, such as a message or an advert.

**Observation**
:   One observer hearing one packet. A packet heard by 12 observers has 12 observations.

**Advert**
:   A packet in which a node announces its name, key and often its position.

**Flood and direct**
:   A flood packet is passed on by every repeater that hears it. A direct packet follows a given path.

**Trace**
:   A packet that someone sends along a path they chose, to measure the signal at each repeater.

**Scope**
:   A name that limits which repeaters pass a flood packet on, such as `#alps`.

**Packet hash**
:   A short code that identifies a packet. Every copy of the same packet has the same hash.

## Paths and signal

**Hop**
:   One repeater passing the packet on.

**Path hash**
:   The first 1, 2 or 3 bytes of a repeater's key. Packets use it to record their path. A short one can
    match more than one repeater.

**SNR and RSSI**
:   How well the packet was received. SNR compares it with the noise, and RSSI is its strength. Higher is
    better for both, so an RSSI of -80 dBm is stronger than -110 dBm. They describe the last hop only.

**Noise floor**
:   How much radio noise there is where the radio stands. A lower value, such as -115 dBm, is better.

**Airtime**
:   The share of time a radio spends sending or receiving.

## Places

**Area**
:   Where an observer is, written as the code of a nearby airport, such as `ZRH`.

**Region**
:   Several areas under one name. The server's admin decides which regions there are.
