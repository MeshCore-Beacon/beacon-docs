"""A demo Beacon: serves a beacon-web build against an invented mesh network.

Every name, key, position and message here is made up. Nothing is read from a real server.
See https://mcbeacon.net/project/screenshots/.
"""

import asyncio
import json
import math
import random
import sys
import time
import uuid
from pathlib import Path

from aiohttp import WSMsgType, web

HOUR, DAY = 3_600_000, 86_400_000
RADIO = "869.618,62.5,8"
TYPES = {0: "request", 1: "response", 2: "text_message", 3: "acknowledgement", 4: "advert", 5: "group_text", 6: "group_data", 8: "path", 9: "trace", 11: "control"}
ROUTES = {0: "TRANSPORT_FLOOD", 1: "FLOOD", 2: "DIRECT"}
ROLES = {1: "companion", 2: "repeater", 3: "room_server", 4: "sensor"}
AREAS = [("ZRH", "Zurich", 47.35, 8.55), ("BRN", "Bern", 46.95, 7.45), ("LUG", "Lugano", 46.25, 8.95),
         ("GVA", "Geneva", 46.4, 6.6), ("SMV", "Engadin", 46.65, 9.8), ("INN", "Innsbruck", 47.2, 11.2)]
WORDS = "Aspen Birch Cedar Falcon Granite Heron Juniper Kestrel Lantern Maple Nimbus Osprey Pine Quartz Raven Summit Timber Umber Willow Zephyr".split()
PLACES = {2: ["Ridge", "Tower", "Peak", "Hill", "Pass", "Lookout"], 3: ["Room", "Board"], 1: ["Handheld", "Mobile"], 4: ["Weather", "Station"]}
SCOPES = ["#alps", "#north", "#south"]
CHAT = [("Alpha", "Morning all. New antenna is up, can anyone hear me?"), ("Bravo", "Loud and clear, two hops via Falcon Ridge."),
        ("Charlie", "Three hops here. SNR is up 4 dB since yesterday."), ("Alpha", "Great, leaving it up there then!"),
        ("Delta", "Granite Peak is back on solar after the snow."), ("Echo", "Nice. Battery looks healthy on the Atlas too."),
        ("Bravo", "Mesh walk on Saturday, meet at 10 by the cable car."), ("Charlie", "I'll bring the spare repeater."),
        ("Foxtrot", "First message from the valley. Hello mesh!"), ("Delta", "Welcome! You are coming in over four hops.")]

R = random.Random(7)


def now():
    return int(time.time() * 1000)


T0 = now()


def hexes(n):
    return R.randbytes(n).hex()


def uid():
    return str(uuid.UUID(bytes=R.randbytes(16), version=4))


def km(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 111, (a["lng"] - b["lng"]) * 76)


def wave(t, low, high, noise=0.06, seed=0):
    """A daily rhythm with uneven days, the same for the same hour."""
    x = (t % DAY) / DAY * 2 * math.pi
    d = random.Random(t // DAY * 17 + seed)
    day = 0.46 + 0.3 * math.sin(x - 2.2) + 0.09 * math.sin(2 * x + 0.8) + 0.07 * math.sin(5 * x + seed) + d.uniform(-0.07, 0.07)
    jitter = random.Random(t // HOUR * 31 + seed).uniform(-noise, noise)
    return low + (high - low) * max(0, min(1, day + jitter))


# ---- the network -----------------------------------------------------------------------------

def build():
    nodes, used = [], set()
    kinds = [2] * 118 + [1] * 22 + [3] * 8 + [4] * 6
    for i, kind in enumerate(kinds):
        area = AREAS[i % len(AREAS)]
        while True:
            name = f"{R.choice(WORDS)} {R.choice(PLACES[kind])}"
            if name in used:
                name += f" {R.randint(2, 9)}"
            if name not in used:
                break
        used.add(name)
        seen = T0 - R.randint(20_000, 5 * HOUR)
        nodes.append({"id": uid(), "publicKey": hexes(32), "nodeType": kind, "nodeTypeName": ROLES[kind], "name": name,
                      "lat": round(area[2] + R.gauss(0, 0.2), 5), "lng": round(area[3] + R.gauss(0, 0.3), 5), "radio": RADIO,
                      "defaultScope": R.choice(SCOPES), "iatas": [{"iata": area[0], "lastHeard": seen}], "isObserver": False,
                      "isPoller": False, "lastSeen": seen, "stale": False, "possiblyForeign": False})
    hubs = [n for n in nodes if n["nodeType"] == 2]
    links = {n["id"]: set() for n in nodes}
    for n in nodes:
        near = sorted((h for h in hubs if h is not n), key=lambda h: km(n, h))
        for h in near[:R.randint(3, 5)] if n["nodeType"] == 2 else near[:1]:
            links[n["id"]].add(h["id"])
            links[h["id"]].add(n["id"])
    # a few long mountain links join the areas
    for _ in range(26):
        a = R.choice(hubs)
        b = R.choice([h for h in hubs if 50 < km(a, h) < 130])
        links[a["id"]].add(b["id"])
        links[b["id"]].add(a["id"])
    for n in nodes:
        n["neighborIds"] = sorted(links[n["id"]])
        n["knownNeighborCount"] = len(n["neighborIds"])
    observers = []
    for i, n in enumerate(R.sample(hubs, 24)):
        o = {"id": uid(), "displayName": n["name"] + " Observer", "observerType": "meshcore", "iata": n["iatas"][0]["iata"],
             "status": "offline" if i == 23 else "online", "radio": RADIO, "scopes": SCOPES[:2], "observationCount": int(52000 * 0.9 ** i),
             "publicKey": n["publicKey"], "node": n["id"]}
        n.update(isObserver=True, isPoller=i < 6, observerId=o["id"])
        observers.append(o)
    return nodes, {n["id"]: n for n in nodes}, hubs, observers


NODES, BY_ID, HUBS, OBSERVERS = build()
POLLED = [n for n in HUBS if not n["isObserver"]][:12]


def resolved(n):
    return {"id": n["id"], "name": n["name"], "publicKey": n["publicKey"], "latitude": n["lat"], "longitude": n["lng"]}


def hop(n, snr=None):
    return {"confidence": "high", "nodes": [resolved(n)], "hashBytes": n["publicKey"][:4], "snr": snr}


def walk(start, length):
    path = [start]
    while len(path) < length:
        nxt = [BY_ID[i] for i in path[-1]["neighborIds"] if BY_ID[i] not in path and BY_ID[i]["nodeType"] == 2]
        if not nxt:
            break
        path.append(R.choice(nxt))
    return path


def advert_payload(n, t):
    lat, lng = (int(v * 1e6).to_bytes(4, "little", signed=True).hex() for v in (n["lat"], n["lng"]))
    sig = hexes(64)
    flags = 0x90 | n["nodeType"]
    raw = n["publicKey"] + (t // 1000).to_bytes(4, "little").hex() + sig + f"{flags:02x}" + lat + lng + n["name"].encode().hex()
    return raw, {"publicKey": n["publicKey"], "signature": sig, "timestamp": t // 1000, "appData": {
        "flags": {"raw": f"{flags:02x}", "deviceRole": n["nodeType"], "deviceRoleName": n["nodeTypeName"], "hasLocation": True,
                  "hasFeature1": False, "hasFeature2": False, "hasName": True},
        "latitude": n["lat"], "longitude": n["lng"], "name": n["name"]}}


def packet(t, kind=None, heard=None):
    kind = R.choices([4, 5, 2, 9, 3, 8, 0, 1, 6], [30, 18, 12, 8, 8, 8, 6, 6, 4])[0] if kind is None else kind
    src = R.choice(HUBS)
    route = 2 if kind in (3, 9) or kind in (0, 1, 2) and R.random() < 0.7 else R.choice([0, 1])
    heard = heard if heard else R.randint(1, 2) if route == 2 else R.choice([1, 2, 4, 6, 9, 12, 16, 21])  # most packets reach few observers, some reach many
    obs = []
    for i, o in enumerate(R.sample(OBSERVERS[:23], heard)):
        path = walk(src, R.choice([1, 2, 3, 4, 5, 6, 7, 9, 11]))[1:]
        obs.append({"id": R.randint(10**6, 10**8), "observerId": o["id"], "observerName": o["displayName"], "iata": o["iata"],
                    "heardAt": t + i * R.randint(120, 900), "pathLength": {"raw": f"{0x40 | len(path):02x}", "hashSize": 2, "hopCount": len(path)},
                    "pathBytes": "".join(p["publicKey"][:4] for p in path), "rssi": R.randint(-124, -48), "snr": R.randint(-44, 54) / 4,
                    "radio": {"freqMhz": 869.618, "spreadFactor": 8, "bandwidthKhz": 62.5, "codingRate": 8}, "sourceBroker": "demo",
                    "resolvedPath": [hop(p, R.randint(-20, 48) / 4) for p in path], "resolvedSource": hop(src)})
    dst = R.choice(HUBS)
    summary = src["name"] if kind == 4 else f"TRACE {hexes(4)}" if kind == 9 else f"ACK {hexes(4)}" if kind == 3 else None
    raw, parsed = advert_payload(src, t) if kind == 4 else (hexes(48), None)
    if kind in (0, 1, 2, 8):
        for x in obs:
            x["resolvedDestination"] = hop(dst)
    elif kind != 4:
        for x in obs:
            x.pop("resolvedSource")
    last = obs[-1]
    return {"packetHash": hexes(8), "payloadType": kind, "payloadTypeName": TYPES[kind], "routeType": route, "routeTypeName": ROUTES[route],
            "firstHeardAt": t, "lastHeardAt": last["heardAt"], "observationCount": len(obs), "scope": R.choice(SCOPES) if route == 0 else None,
            "summary": summary, "obs": obs, "raw": raw, "parsed": parsed}


def summary(p):
    o = p["obs"][0]
    latest = {"id": o["observerId"], "displayName": o["observerName"], **{k: o[k] for k in ("iata", "pathLength", "pathBytes", "resolvedSource", "resolvedDestination") if k in o}}
    return {k: v for k, v in p.items() if k not in ("obs", "raw", "parsed") and v is not None} | {"latestObserver": latest}


PACKETS = [packet(T0 - 1500 - i * 2300, *((4, 9) if i == 3 else ())) for i in range(160)]


def packet_detail(p):
    head = p["payloadType"] << 2 | p["routeType"]
    d = {"packetHash": p["packetHash"], "header": {"raw": f"{head:02x}", "routeType": p["routeType"], "routeTypeName": p["routeTypeName"],
         "payloadType": p["payloadType"], "payloadTypeName": p["payloadTypeName"], "payloadVersion": 0}, "rawPayload": p["raw"],
         "decrypted": False, "firstHeardAt": p["firstHeardAt"], "lastHeardAt": p["lastHeardAt"], "firstToLastMs": p["lastHeardAt"] - p["firstHeardAt"],
         "observationCount": p["observationCount"], "brokers": ["demo"], "observations": p["obs"]}
    if p["parsed"]:
        d |= {"parsedPayload": p["parsed"], "originPubkey": p["parsed"]["publicKey"]}
    if p["scope"]:
        d["scope"] = p["scope"]
    return d


ROUTE_ROWS = []
for _i in range(60):
    _p = walk(R.choice(HUBS), R.randint(3, 7))
    ROUTE_ROWS.append({"id": 900 - _i, "pathKey": hexes(8), "iata": _p[0]["iatas"][0]["iata"], "hopCount": len(_p),
                       "hops": [{"nodeId": n["id"], "hashBytes": n["publicKey"][:4], "node": resolved(n)} for n in _p],
                       "firstSeen": T0 - R.randint(5, 80) * DAY, "lastSeen": T0 - _i * 9000, "observationCount": int(math.exp(R.uniform(0, 7.8)))})
TRACE_ROWS, TRACE_PATHS = [], {}
for _i in range(40):  # about half are pings of one repeater
    _ping = R.random() < 0.45
    _p = walk(R.choice(HUBS), 1 if _ping else R.choice([3, 3, 4, 5, 5, 7]))
    TRACE_ROWS.append({"traceTag": hexes(4), "firstHeardAt": T0 - _i * 240_000 - 9000, "lastHeardAt": T0 - _i * 240_000, "packetCount": R.randint(1, 2) if _ping else R.randint(1, 4),
                       "iataCount": 1, "traceType": "PING" if _ping else "TRACE", "pathHashes": [n["publicKey"][:4] for n in _p],
                       "snrValues": [R.randint(-20, 50) / 4 for _ in _p]})
    TRACE_PATHS[TRACE_ROWS[-1]["traceTag"]] = _p
CHANNELS = [{"id": i + 1, "name": n, "channelHash": hexes(1), "lastSeen": T0 - i * 400_000 - 30_000, "isHashtag": n.startswith("#"), "keyKnown": True}
            for i, n in enumerate(["Public", "#alps", "#weather", "#hiking", "#test"])]


# ---- the signed-in user ----------------------------------------------------------------------

USER = {"id": uid(), "username": "alpha", "displayName": "Alpha", "email": "alpha@example.com", "emailVerified": True, "pendingEmail": None,
        "provider": "local", "createdAt": T0 - 60 * DAY}
PINS = [{"kind": "node", "id": n["id"], "publicKey": n["publicKey"], "name": n["name"], **({"view": "telemetry"} if i % 2 == 0 else {})}
        for i, n in enumerate(POLLED[:6])]
REQUESTED = {n["id"] for n in POLLED[1::3]}
UNPOLLED = [n for n in HUBS if not n["isObserver"] and n not in POLLED]


def account(path):
    match path:
        case "me":
            return {"user": USER}
        case "me/sessions":
            return {"sessions": [{"id": str(i), "kind": kind, "label": label, "current": i == 0, "createdAt": now() - days * DAY, "lastUsedAt": now() - i * 3 * HOUR,
                                  "expiresAt": now() + 30 * DAY} for i, (kind, label, days) in enumerate([("web", "Firefox on Linux", 12), ("app", "Beacon app on Android", 40)])]}
        case "me/atlas":
            return {"revision": 1, "range": "24h", "limit": 20, "pins": [{"observerId": None, **p} for p in PINS]}
        case "me/telemetry-requests":
            active = next(n for n in POLLED if n["id"] in REQUESTED)
            poller = polling(active)["poller"]
            rows = [(active, "active", "", True, {"observerId": poller["observerId"], "name": poller["name"], "state": "ok", "stateAt": now()}, now() - 700_000),
                    (UNPOLLED[1], "waiting", "no_observer", False, None, None), (UNPOLLED[2], "login_failed", "login_failed", True, None, now() - 4 * DAY)]
            return {"limit": 6, "requests": [{"id": str(i), "node": {k: n[k] for k in ("id", "publicKey", "name")}, "status": status, "statusReason": "", "statusReasonCode": code,
                                             "hasPassword": password, "createdAt": T0 - 9 * DAY, "updatedAt": T0 - 2 * DAY, "poller": by, "latestReadingAt": read}
                                            for i, (n, status, code, password, by, read) in enumerate(rows)]}
        case "me/alerts":
            kinds = ["gone_quiet", "back_online", "telemetry_stopped", "battery_low", "battery_falling", "rebooted", "temperature", "noise_high", "clock"]
            rules = [[("gone_quiet", 12, "ok"), ("back_online", None, "ok"), ("battery_low", 3500, "ok")], [("battery_low", 3900, "firing")], [("gone_quiet", 24, "ok")]]
            return {"channels": {"email": {"available": True, "enabled": True, "reason": ""}, "push": {"available": True, "enabled": True, "hasDevice": True}},
                    "targets": [{"id": p["id"], "kind": "node", "publicKey": p["publicKey"], "name": p["name"], "polled": True, "available": kinds, "unavailable": {}, "unavailableCodes": {},
                                 "rules": [{"id": f"{i}-{k}", "kind": k, "threshold": v, "thresholdHigh": None, "enabled": True, "state": state,
                                            "stateChangedAt": now() - 3 * HOUR, "lastSentAt": None} for k, v, state in (rules[i] if i < len(rules) else [])]} for i, p in enumerate(PINS)]}
    raise web.HTTPNotFound(text=json.dumps({"error": {"code": "not_found", "message": "not in the demo"}}), content_type="application/json")


# ---- answers ---------------------------------------------------------------------------------

def hours(q, default=DAY):
    """Whole hours covered by a since/until or range query."""
    end = now() // HOUR * HOUR
    if "since" in q:
        end = int(q.get("until", end)) // HOUR * HOUR
        start = int(q["since"]) // HOUR * HOUR
    else:
        start = end - (int(q["range"].rstrip("hd")) * (DAY if q["range"].endswith("d") else HOUR) if "range" in q else default)
    return list(range(start, end, HOUR))


def page(items, **extra):
    return {"items": items, "nextCursor": None, "hasMore": False, **extra}


def in_area(q, iata):
    want = q.get("iatas") or q.get("iata")
    return not want or iata in want.split(",")


def series(q):
    def vals(h):
        n = int(wave(h, 5200, 14800))
        return {"observations": n, "uniquePackets": n // 6, "activeObservers": int(wave(h, 20, 24, 0.3)), "activeIatas": 6, "scopedPackets": n // 14,
                "activeScopes": 3, "maxPathEntries": int(wave(h, 9, 17, 0.3)), "snrSum": n * 5.6, "snrSamples": n, "rssiSum": n * -81, "rssiSamples": n}
    hs = hours(q)
    rows = [{"hour": h, "status": "complete", "values": vals(h)} for h in hs]
    total = {k: sum(r["values"][k] for r in rows) for k in rows[0]["values"]} if rows else {}
    total |= {"activeObservers": 24, "activeIatas": 6, "activeScopes": 3, "maxPathEntries": 17}
    return {"since": int(q["since"]), "until": int(q["until"]), "revision": 1, "earliestComplete": T0 - 90 * DAY, "completeHours": len(hs), "hours": rows, "summary": total}


def signal(q):
    hs = hours(q)
    n = sum(int(wave(h, 5200, 14800)) for h in hs)

    def hist(lo, hi, step, mid, sd):
        w = [math.exp(-((x + step / 2 - mid) / sd) ** 2 / 2) for x in range(lo, hi, step)]
        return [{"lower": x, "upper": x + step, "count": int(n * v / sum(w))} for x, v in zip(range(lo, hi, step), w)]
    return {"since": int(q["since"]), "until": int(q["until"]), "receptions": n,
            "snr": {"samples": n, "average": 5.6, "histogram": hist(-20, 20, 5, 5, 6)},
            "rssi": {"samples": n, "average": -81, "histogram": hist(-130, -30, 10, -84, 17)},
            "hourly": [{"hour": h, "receptions": int(wave(h, 5200, 14800)), "snrSamples": 900, "snrAverage": round(wave(h, 4.6, 6.8, 0.2), 2),
                        "rssiSamples": 900, "rssiAverage": round(wave(h, -85, -77, 0.2, 3), 1)} for h in hs]}


def node_points(n, q):
    seed = int(n["publicKey"][:4], 16)
    step = {"1h": 1, "6h": 6, "24h": 24}[q.get("interval", "1h")]
    base = R.randint(0, 0) + seed % 40
    out = []
    for i, h in enumerate(hours(q)[::step]):
        out.append({"t": h, "readings": step, "batteryMv": int(wave(h + 7 * HOUR, 3880 + base, 4120, 0.05, seed)), "temperatureC": round(wave(h + 6 * HOUR, -4, 9, 0.05, seed), 1),
                    "noiseFloorDb": round(wave(h, -117, -110, 0.15, seed)), "lastRssiDb": -84, "lastSnrDb": 7.5, "uptimeSeconds": 200_000 + seed * 31 + i * step * 3600, "queueLength": 0,
                    "airtimeTxSecs": int(wave(h, 20, 75, 0.1, seed)) * step, "airtimeRxSecs": int(wave(h, 120, 330, 0.1, seed)) * step, "counterSpanSecs": 3600 * step,
                    "packetsReceived": int(wave(h, 300, 900, 0.1, seed)) * step, "packetsSent": int(wave(h, 90, 300, 0.1, seed)) * step, "receiveErrors": 2,
                    "sensors": [{"channel": 2, "humidityPct": round(wave(h, 48, 86, 0.08, seed), 1), "pressureHpa": round(wave(h, 938, 946, 0.08, seed), 1)}]})
    return out


def node_activity(n, q):
    seed = int(n["publicKey"][4:8], 16)
    hs = hours(q)
    pts = [{"t": h, "observations": int(wave(h, 0, 8 + seed % 24, 0.3, seed)), "snrAvg": round(wave(h, 1, 9, 0.2, seed), 1), "rssiAvg": round(wave(h, -101, -84, 0.2, seed)), "hopAvg": 2.1} for h in hs]
    end = now()
    return {"windowStart": hs[0], "windowEnd": end, "generatedAt": end, "rolledUntil": end // HOUR * HOUR, "rawFrom": end - DAY, "range": q["range"],
            "summary": {"observations": sum(p["observations"] for p in pts), "snrAvg": 2 + seed % 60 / 10, "rssiAvg": -86 - seed % 15, "hopAvg": 1 + seed % 20 / 10}, "points": pts,
            "latest": {"packetHash": PACKETS[3]["packetHash"], "heardAt": n["lastSeen"]}}


def polling(n):
    if n not in POLLED:
        return {"polled": False, "latestReadingAt": None, "poller": None, "standbys": [], "foreign": []}
    o = min(OBSERVERS[:6], key=lambda o: km(n, BY_ID[o["node"]]))
    return {"polled": True, "latestReadingAt": now() - 12 * 60_000, "poller": {"observerId": o["id"], "name": o["displayName"], "access": "read_only", "keyMode": "own"}, "standbys": [], "foreign": []}


def observer_full(o):
    return {k: v for k, v in o.items() if k != "node"} | {"softwareVersion": "demo", "hardwareModel": "Demo board", "firmwareVersion": "1.18.0", "radioFreqMhz": 869.618,
        "radioSf": 8, "radioBwKhz": 62.5, "radioCr": 8, "batteryLevel": 4.08, "uptimeSeconds": 1_210_000, "firstSeen": T0 - 80 * DAY, "lastSeen": now() - 20_000,
        "lastStatusAt": now() - 20_000, "brokers": [{"name": "demo", "lastSeenAt": now(), "lastPacketAt": now() - 4000, "stripsSignal": False}]}


def observer_activity(o, q):
    seed = int(o["publicKey"][:4], 16)
    step = {"1h": 1, "6h": 6, "24h": 24}.get(q.get("interval", "1h"), 1)
    hs, scale = hours(q) + [now() // HOUR * HOUR], o["observationCount"] / 52000
    pts = [{"t": h, "observations": int(wave(h, 180, 560, 0.1, seed) * scale * step), "airtimeMs": int(wave(h, 90_000, 260_000, 0.1, seed) * scale * step),
            "snrAvg": round(wave(h, 3, 8, 0.2, seed), 1), "snrMin": -14, "rssiAvg": round(wave(h, -92, -80, 0.2, seed))} for h in hs[::step]]
    end = now()
    return {"windowStart": hs[0], "windowEnd": end, "generatedAt": end, "source": "hourly", "rolledUntil": end // HOUR * HOUR, "rawFrom": end - DAY,
            "summary": {"recordedPackets": sum(p["observations"] for p in pts), "lastCompleteHour": pts[-1]["observations"], "lastCompleteHourStart": hs[-1],
                        "lastCompleteHourEnd": hs[-1] + HOUR, "latestRecordedAt": end - 4000}, "range": q["range"], "interval": q.get("interval", "1h"),
            "radio": {"freqMhz": 869.618, "sf": 8, "bwKhz": 62.5, "cr": 8, "preambleSymbols": 16}, "payloadTypes": breakdown(sum(p["observations"] for p in pts)), "points": pts}


def observer_telemetry(o, q):
    seed = int(o["publicKey"][4:8], 16)
    return {"range": q["range"], "interval": q.get("interval", "1h"), "points": [
        {"t": h, "batteryMv": int(wave(h + 7 * HOUR, 3900, 4150, 0.05, seed)), "airtimeTxSecs": 400 + i * 48, "airtimeRxSecs": 2000 + i * 260,
         "noiseFloorDb": round(wave(h, -117, -110, 0.15, seed)), "uptimeSeconds": 900_000 + i * 3600, "queueLength": 0, "receiveErrors": i}
        for i, h in enumerate(hours(q))]}


def breakdown(total):
    share = {5: .26, 4: .2, 2: .15, 0: .1, 1: .09, 8: .08, 3: .06, 9: .04, 6: .02}
    return [{"payloadType": k, "payloadTypeName": TYPES[k], "count": int(total * v)} for k, v in share.items()]


def directory(q):
    rows = [{k: v for k, v in o.items() if k not in ("node", "publicKey")} for o in OBSERVERS if in_area(q, o["iata"]) and q.get("name", "").lower() in o["displayName"].lower()]
    if q.get("sort") == "name":
        rows.sort(key=lambda o: o["displayName"])
    return {"items": rows, "hasMore": False, "generatedAt": now(), "windowStart": now() - 7 * DAY, "windowEnd": now(), "sort": q.get("sort", "traffic"),
            "effectiveSort": q.get("sort", "traffic"), "coverage": {"status": "complete", "expectedHours": 168, "completeHours": 168, "partialHours": 0, "missingHours": 0},
            "maxObservationCount": OBSERVERS[0]["observationCount"], "observerTypes": ["meshcore"]}


def nodes(q):
    rows = [n for n in NODES if in_area(q, n["iatas"][0]["iata"]) and q.get("name", "").lower() in n["name"].lower()
            and q.get("typeName", n["nodeTypeName"]) == n["nodeTypeName"] and n["publicKey"].startswith(q.get("pubkey", q.get("pubkeyPrefix", "")).lower())
            and q.get("poller", str(n["isPoller"]).lower()) == str(n["isPoller"]).lower()]
    sort, order = q.get("sort", "lastSeen"), q.get("order", "desc")
    key = {"name": "name", "type": "nodeTypeName", "neighbors": "knownNeighborCount"}.get(sort, "lastSeen")
    rows.sort(key=lambda n: n[key], reverse=order == "desc")
    return page(rows, sort=sort, order=order)


def meshmapper(n):
    """What the MeshMapper import adds to a repeater."""
    return {"iata": n["iatas"][0]["iata"], "fetchedAt": now() - 2 * HOUR, "carpeater": False, "admins": ["Alpha", "Delta"],
            "site": {"hardware": "Demo board", "power": "1W", "powerSource": "solar", "antenna": "5.8 dBi fibreglass", "heightM": 12, "heightAslM": 640,
                     "notes": "On the old water tower, south face."},
            "scopes": [{"scope": "alps", "observedAt": now() - 3 * HOUR, "observedPackets": 214, "proof": "multibyte", "reportedAt": now() - 9 * HOUR},
                       {"scope": "north", "observedAt": now() - 5 * HOUR, "observedPackets": 37, "proof": "multibyte"}],
            "scopesCheckedAt": now() - 9 * HOUR, "defaultScope": {"name": "alps", "state": "named", "updatedAt": now() - 4 * HOUR, "source": "advert"},
            "range": {"computedAt": now() - 6 * HOUR, "disc": {"n": 412, "newest": now() - 7 * HOUR, "p50Km": 3.7, "p80Km": 9.2, "p95Km": 21.4, "maxKm": 55}}}


def node_full(n):
    return n | ({"meshmapper": meshmapper(n)} if n in POLLED else {}) | {"locationSource": "advert", "lastAdvertAt": n["lastSeen"], "supportsMultibytePaths": True, "supportsMultibyteTraces": True, "minFirmwareVersion": "1.14.0",
                "firstSeen": T0 - 80 * DAY, "metadata": None, "clockDriftSeconds": 2, "clockOutOfSync": False, "clockCheckedAt": n["lastSeen"]}


def neighbors(n):
    return [{k: m[k] for k in ("id", "name", "publicKey", "nodeType", "nodeTypeName", "lat", "lng")} | {"iata": m["iatas"][0]["iata"],
            "observationCount": 40 + int(m["publicKey"][:3], 16), "firstSeen": T0 - 60 * DAY, "lastSeen": m["lastSeen"]} for m in (BY_ID[i] for i in n["neighborIds"])]


def messages(channel):
    return page([{"id": 500 - i, "packetHash": hexes(8), "channelHash": CHANNELS[channel - 1]["channelHash"], "senderName": s, "content": c, "sentAt": T0 - 60_000 - i * 420_000,
                  "observationCount": 23 - i, "scope": "#alps", "scopeStatus": "matched"} for i, (s, c) in enumerate(reversed(CHAT))])


def paths(q):
    hs = hours(q)
    received = [int(wave(h, 5200, 14800)) for h in hs]
    share = {"empty": .26, "oneByte": .11, "twoByte": .25, "threeByte": .37, "trace": .01}
    n = {k: int(sum(received) * v) for k, v in share.items()}
    fall = [math.exp(-x / 5.2) for x in range(1, 22)]
    hashed = n["oneByte"] + n["twoByte"] + n["threeByte"]
    return {"since": int(q["since"]), "until": int(q["until"]), "receptions": sum(received), "hashed": hashed, "empty": n["empty"], "trace": n["trace"], "unclassified": 0,
            "hashWidths": [{"bytes": b, "receptions": n[k]} for b, k in ((1, "oneByte"), (2, "twoByte"), (3, "threeByte"))],
            "pathLengths": [{"entries": 0, "receptions": n["empty"]}] + [{"entries": i + 1, "receptions": int(hashed * f / sum(fall))} for i, f in enumerate(fall)],
            "hourly": [{"hour": h, "receptions": r, "unclassified": 0, "maxEntries": 17, **{k: int(r * v) for k, v in share.items()}} for h, r in zip(hs, received)]}


def scope_stats(q):
    return [{"name": s, "packetCount": n, "observerCount": o, "nodeCount": k, "hourly": [{"hour": h, "packets": int(wave(h, n / 50, n / 14, 0.1, i)), "observers": o - 2, "nodes": k // 4} for h in hours(q)]}
            for i, (s, n, o, k) in enumerate([("#alps", 8400, 22, 61), ("#north", 3100, 14, 48), ("#south", 1250, 9, 45)])]


def trace_detail(tag):
    row = find(TRACE_ROWS, tag.lower(), "traceTag")
    path = TRACE_PATHS[row["traceTag"]]
    packets = []
    for i in range(row["packetCount"]):
        known = len(path) * (i + 1) // row["packetCount"]  # every packet has come one leg further
        snr = [s if k < known else None for k, s in enumerate(row["snrValues"])]
        packets.append({"packetHash": PACKETS[8 + i]["packetHash"], "routeType": 2, "routeTypeName": "DIRECT", "firstHeardAt": row["firstHeardAt"] + i * 1400, "lastHeardAt": row["firstHeardAt"] + i * 1400 + 600,
                        "rawPath": [{"hash": n["publicKey"][:4], "snr": s} for n, s in zip(path, snr)], "resolvedRoute": [hop(n, s) for n, s in zip(path, snr)]})
    return {"traceTag": row["traceTag"], "packets": packets}


def find(rows, value, key="id"):
    row = next((r for r in rows if r[key] == value), None)
    if row is None:
        raise web.HTTPNotFound(text=json.dumps({"error": {"code": "not_found", "message": "not found"}}), content_type="application/json")
    return row


def answer(path, q):
    match path.split("/"):
        case ["info"]:
            return {"minAppVersion": None, "minWebVersion": None, "serverVersion": "2.3.5", "features": {"polling": True, "accounts": "local", "registration": True, "telemetryRequests": True, "alerts": True,
                    "alertChannels": {"email": True, "push": True}, "atlasTelemetry": True, "atlas7d": True,
                    "sensors": True, "atlasPoller": True, "mapTelemetry": True}, "display": {"temperatureUnit": "c", "distanceUnit": "metric"}, "limits": {"atlas": 20}}
        case ["iatas"]:
            return [{"iata": a, "displayName": n, "lat": la, "lon": lo} for a, n, la, lo in AREAS]
        case ["iatas", _, "border"]:
            return None
        case ["regions"]:
            return [{"id": 1, "slug": "alps", "name": "Alps", "centerLat": 46.8, "centerLng": 8.8, "zoomLevel": 7, "iatas": [a[0] for a in AREAS]}]
        case ["regions", _]:
            return answer("regions", q)[0]
        case ["brokers"]:
            return [{"name": "demo", "connected": True}]
        case ["brokers", "sources"]:
            return [{"name": "demo"}]
        case ["scopes"]:
            return SCOPES
        case ["channels"]:
            return page(CHANNELS)
        case ["channels", i]:
            return CHANNELS[int(i) - 1] | {"hashtag": None, "keyFingerprint": None, "messageCount": len(CHAT)}
        case ["channels", i, "messages"]:
            return messages(int(i))
        case ["packets"]:
            kinds = [int(k) for k in q.get("payloadTypes", "").split(",") if k]
            return page([summary(p) for p in PACKETS if not kinds or p["payloadType"] in kinds][:int(q.get("limit", 50))])
        case ["packets", h]:
            return packet_detail(find(PACKETS, h.lower(), "packetHash"))
        case ["nodes"]:
            return nodes(q)
        case ["nodes", "telemetry", "latest"]:
            return {"generatedAt": now(), "items": [{"nodeId": n["id"], "sampledAt": now() - 700_000, "batteryMv": 4060, "temperatureC": 3.5} for n in POLLED]}
        case ["nodes", i]:
            return node_full(find(NODES, i))
        case ["nodes", i, "neighbors"]:
            return neighbors(find(NODES, i))
        case ["nodes", i, "activity"]:
            return node_activity(find(NODES, i), q)
        case ["nodes", i, "telemetry"]:
            n = find(NODES, i)
            return {"range": q["range"], "interval": q["interval"], "polled": n in POLLED, "untrustedReadings": 0, "foreign": "none", "points": node_points(n, q) if n in POLLED else []}
        case ["nodes", i, "polling"]:
            return polling(find(NODES, i))
        case ["nodes", i, "poller"]:
            o = find(OBSERVERS, find(NODES, i)["id"], "node")
            held = [n for n in POLLED if polling(n)["poller"]["observerId"] == o["id"]]
            asked = [n for n in held if n["id"] in REQUESTED]
            return {"claim": {"receivedAt": now() - 600_000, "live": True, "acceptsRequests": True, "pollIntervalMinutes": 60, "signed": True,
                              "slots": {"max": 8, "used": len(held), "own": len(held) - len(asked), "requested": len(asked), "free": 8 - len(held)}}, "readings24h": 24 * len(held),
                    "targets": [{"nodeId": n["id"], "publicKey": n["publicKey"], "name": n["name"], "requested": n in asked, "role": "poller", "rank": 0, "state": "ok", "misses": 0,
                                 "lastAttempt": now() - 700_000, "lastOk": now() - 700_000, "claimedSnr": 7.5 - 2 * i, "evidenceSnr": 7.2 - 2 * i, "evidenceCount": 14 + 9 * i,
                                 "latestReadingAt": now() - 700_000, "latestReadingRssi": -84 - 5 * i, "latestReadingSigned": True} for i, n in enumerate(held)]}
        case ["nodes", i, "observations"]:
            n = find(NODES, i)
            return page([{"id": 9000 - k, "packetHash": PACKETS[3]["packetHash"], "payloadType": 4, "payloadTypeName": "ADVERT", "iata": n["iatas"][0]["iata"],
                          "heardAt": n["lastSeen"] - k * 900_000, "rssi": -88 - k % 9, "snr": 6.5 - k % 5, "hopCount": k % 4} for k in range(20)])
        case ["observers", "directory"]:
            return directory(q)
        case ["observers"]:
            return page(directory(q)["items"])
        case ["observers", i]:
            return observer_full(find(OBSERVERS, i))
        case ["observers", i, "activity"]:
            return observer_activity(find(OBSERVERS, i), q)
        case ["observers", i, "telemetry"]:
            return observer_telemetry(find(OBSERVERS, i), q)
        case ["observers", i, "adverts"]:
            o = find(OBSERVERS, i)
            return page([{"id": 7000 - k, "packetHash": PACKETS[3]["packetHash"], "payloadType": 4, "payloadTypeName": "ADVERT", "iata": o["iata"], "heardAt": T0 - k * 70_000,
                          "rssi": -70 - k, "snr": 9 - k % 12, "hopCount": k % 5, "nodeName": n["name"], "nodePublicKey": n["publicKey"]} for k, n in enumerate(HUBS[:30])])
        case ["routes"]:
            return [r for r in ROUTE_ROWS if in_area(q, r["iata"])]
        case ["routes", _, key, "observations"]:
            route = find(ROUTE_ROWS, key, "pathKey")
            heard = [o for o in OBSERVERS if o["iata"] == route["iata"]]
            return {"route": route, "windowStart": now() - 30 * DAY, "windowEnd": now(), "generatedAt": now(), "matchType": "saved_path_prefixes", "matchAvailable": True, "hashSize": 2,
                    "items": [{"id": 5000 - k, "packetHash": PACKETS[10 + k]["packetHash"], "observerId": heard[k % len(heard)]["id"], "observerName": heard[k % len(heard)]["displayName"],
                               "heardAt": route["lastSeen"] - k * 1_900_000, "payloadType": t, "payloadTypeName": TYPES[t], "rssi": -88 - k * 3, "snr": 7.5 - k}
                              for k, t in enumerate((5, 4, 5, 2, 4, 5)[:route["observationCount"]])], "hasMore": False}
        case ["routes", _]:
            return []
        case ["traces"]:
            return [t for t in TRACE_ROWS if q.get("type", t["traceType"]) == t["traceType"]]
        case ["traces", tag]:
            return trace_detail(tag)
        case ["stats", "series"]:
            return series(q)
        case ["stats", "signal"]:
            return signal(q)
        case ["stats", "paths"]:
            return paths(q)
        case ["stats", "scopes"]:
            return scope_stats(q)
        case ["stats", "observer-comparison"]:
            return {"observerA": q["observerA"], "observerB": q["observerB"], "since": int(q["since"]), "until": int(q["until"]), "totalPackets": 3184, "onlyA": 731, "onlyB": 402, "both": 2051}
        case ["stats", "top-talkers"]:
            return [{"senderName": s, "messageCount": n, "lastSent": T0 - i * 900_000} for i, (s, n) in enumerate(zip(["Bravo", "Alpha", "Delta", "Charlie", "Echo", "Foxtrot"], [51, 33, 29, 27, 24, 11]))]
        case ["stats", "top-advertisers"]:
            return [{"nodeId": n["id"], "publicKey": n["publicKey"], "nodeName": n["name"], "nodeType": 2, "nodeTypeName": "repeater", "iata": n["iatas"][0]["iata"], "advertCount": 64 - i * 4,
                     "floodAdvertCount": 46 - i * 3, "directAdvertCount": 18 - i, "lastHeard": n["lastSeen"]} for i, n in enumerate(HUBS[30:42])]
        case ["stats", "clock-drift"]:
            return [{"nodeId": n["id"], "nodeName": n["name"], "nodeType": 2, "nodeTypeName": "repeater", "clockDriftSeconds": d, "clockCheckedAt": n["lastSeen"], "iatas": n["iatas"]}
                    for n, d in zip(HUBS[50:], [-83_038_630, -850_386, 86_912, -43_120, 7_204, -3_660, 1_530, -940])]
        case ["stats", "observations"]:
            return [{"hour": h, "iata": a[0], "observationCount": int(wave(h, 900, 2500, 0.1, i))} for h in hours(q) for i, a in enumerate(AREAS)]
        case ["stats", "payload-breakdown"]:
            return breakdown(sum(int(wave(h, 5200, 14800)) for h in hours(q)))
        case ["stats", "top-nodes"]:
            return [{"nodeId": n["id"], "publicKey": n["publicKey"], "nodeName": n["name"], "nodeType": 2, "nodeTypeName": "repeater", "iata": n["iatas"][0]["iata"],
                     "observationCount": int(9800 * 0.9 ** i), "lastHeard": n["lastSeen"]} for i, n in enumerate(HUBS[20:30])]
        case ["stats", "top-observers"]:
            return [{"observerId": o["id"], "displayName": o["displayName"], "observerType": "meshcore", "iata": o["iata"], "observationCount": o["observationCount"]} for o in OBSERVERS[:10]]
        case ["stats", "node-types"]:
            return [{"nodeType": k, "nodeTypeName": v, "count": sum(n["nodeType"] == k for n in NODES)} for k, v in ROLES.items()]
        case ["stats", "radio-presets"]:
            return [{"preset": RADIO, "iata": "ZRH", "sourceType": "node", "count": len(NODES)}]
        case ["stats", _]:
            return []
    raise web.HTTPNotFound(text=json.dumps({"error": {"code": "not_found", "message": "not in the demo"}}), content_type="application/json")


# ---- web server ------------------------------------------------------------------------------

async def api(request):
    path = request.match_info["path"]
    if path.startswith("me"):
        if "demo" not in request.cookies:
            raise web.HTTPUnauthorized(text=json.dumps({"error": {"code": "not_signed_in", "message": "signed out"}}), content_type="application/json")
        return web.json_response(account(path))
    return web.json_response(answer(path, dict(request.query)))


async def sign_in(request):
    """Any name and password will do."""
    response = web.json_response({"user": USER})
    response.set_cookie("demo", "1")
    return response


async def sign_out(request):
    response = web.Response(status=204)
    response.del_cookie("demo")
    return response


async def socket(request):
    """Just enough of the live feed: a new packet about once a second."""
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    await ws.send_json({"v": 1, "type": "hello", "serverTime": now(), "connectionId": "demo"})

    async def feed():
        while True:
            await asyncio.sleep(R.uniform(0.6, 1.8))
            p = packet(now(), R.choice([4, 4, 5, 9]))  # kinds whose whole path Live Map can draw
            PACKETS.insert(0, p)
            for i, o in enumerate(p["obs"][:3]):
                await ws.send_json({"v": 1, "type": "event", "event": "packetObservation", "data": {"packetHash": p["packetHash"], "packet": {
                    **{k: p[k] for k in ("payloadType", "payloadTypeName", "routeType", "routeTypeName", "scope", "summary") if p[k] is not None},
                    "isFirstObservation": i == 0, "observationCount": i + 1}, "observation": o}})
    task = None
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            m = json.loads(msg.data)
            if m["type"] == "ping":
                await ws.send_json({"v": 1, "type": "pong", "id": m["id"]})
            elif m["type"] == "configure":
                await ws.send_json({"v": 1, "type": "configured", "id": m["id"], "resolvePath": True})
            elif m["type"] == "subscribe":
                await ws.send_json({"v": 1, "type": "subscribed", "id": m["id"], "subscriptionId": "demo"})
                task = task or asyncio.create_task(feed())
    finally:
        if task:
            task.cancel()
    return ws


def app(dist):
    dist = Path(dist).resolve()

    async def config(request):
        host = request.host
        env = {"VITE_API_BASE": f"http://{host}/api/v1", "VITE_WS_URL": f"ws://{host}/ws", "VITE_MAP_CENTER": "46.8,8.8", "VITE_MAP_ZOOM": "7", "VITE_SKIP_SPLASH": "true"}
        return web.Response(text=f"window.__BEACON_CONFIG__ = {json.dumps(env)};", content_type="application/javascript")

    async def static(request):
        f = (dist / request.match_info["path"]).resolve()
        return web.FileResponse(f if f.is_relative_to(dist) and f.is_file() else dist / "index.html")
    a = web.Application()
    a.add_routes([web.get("/config.js", config), web.get("/ws", socket), web.post("/api/v1/auth/login", sign_in), web.post("/api/v1/auth/logout", sign_out),
                  web.get("/api/v1/{path:.+}", api), web.get("/{path:.*}", static)])
    return a


if __name__ == "__main__":
    web.run_app(app(sys.argv[1]), host="127.0.0.1", port=8090)
