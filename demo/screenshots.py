"""Takes the screenshots and the Live Map clip from the demo in server.py. See https://mcbeacon.net/project/screenshots/.
"""

import asyncio
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from aiohttp import web
from PIL import Image
from playwright.async_api import async_playwright

import server as demo

OUT = Path(__file__).parent.parent / "docs/assets/screenshots"
BASE = "http://127.0.0.1:8090/"
NODE, OBSERVER = demo.POLLED[0], demo.OBSERVERS[0]
STORAGE = {"beacon-theme": "neutral-blue", "beacon-map-settings-open": "false", "beacon-atlas-v2": json.dumps({"version": 2, "range": "24h", "pins": demo.PINS})}
POLLER = max(demo.OBSERVERS[:6], key=lambda o: len({n["id"] in demo.REQUESTED for n in demo.POLLED if demo.polling(n)["poller"]["observerId"] == o["id"]}))  # one with own and requested
ROUTE = next(r for r in demo.ROUTE_ROWS if r["hopCount"] == 5)
TRACE = next(t for t in demo.TRACE_ROWS if len(t["pathHashes"]) >= 4 and t["packetCount"] > 1)
HOURS = f"compareSince={demo.now() - demo.DAY}&compareUntil={demo.now()}"
MAP = "?tab=Map&lat=46.8&lng=8.5&zoom=7.6"
FOLD = "details:has(> summary:has-text('Telemetry'))"  # the telemetry section of the node panel
PANEL = "div:has(> div > span:text('Node Detail'))"  # the node panel
SECTION = "section:has(h2:text-is('{}'))"  # a section of the profile page
# name: (address, seconds to settle, what to click, the part to keep, signed in, window height)
# A name that starts with "phone-" is taken in a phone-sized window. So is a name from PHONES with
# "-phone" after it: it shows the same thing as its namesake, for readers on a phone.
SHOTS = {
    "packets": ("?tab=Packets", 5, [], None, False, 625),
    "overview": ("?tab=Packets", 5, [], None, False, 625),
    "packet": (f"?tab=Packets&hash={demo.PACKETS[3]['packetHash']}&analyze=1", 5, [], None, False, 900),
    "analyzer": (f"?tab=Packets&hash={demo.PACKETS[3]['packetHash']}&analyze=1", 5, [], PANEL.replace("Node Detail", "Packet Analyzer"), False, 1150),
    "map": (MAP + "&zoom=7.4&neighbor_lines=selected&clustering=1", 9, [], None, False, 625),
    "nodes": (f"?tab=Nodes&node={NODE['id']}", 5, [], None, False, 625),
    "channels": ("?tab=Channels", 3, ["text=/^#alps$/ >> nth=-1"], None, False, 625),
    "observers": (f"?tab=Observers&observerId={OBSERVER['id']}", 6, [f"text=/^{OBSERVER['displayName']}$/ >> nth=-1"], None, False, 625),
    "compare": (f"?tab=Analytics&statsTab=compare&compareA={OBSERVER['id']}&compareB={demo.OBSERVERS[1]['id']}&{HOURS}", 5, [], None, False, 800),
    "routes": (f"?tab=Routes&route={ROUTE['pathKey']}&routeIata={ROUTE['iata']}", 5, [], None, False, 625),
    "traces": ("?tab=Traces", 3, [f"text=/^{TRACE['traceTag']}$/i"], None, False, 625),
    "analytics": ("?tab=Analytics", 5, [], None, False, 625),
    "signal": ("?tab=Analytics&statsTab=signal", 5, [], None, False, 760),
    "graph": ("?tab=Analytics&statsTab=graph&regions=alps", 9, [], None, False, 625),
    "atlas": ("?tab=Atlas", 5, [], None, False, 625),
    "atlas-edit": ("?tab=Atlas", 3, ["[data-toolbar-edit] button"], None, False, 625),
    "atlas-tiles": ("?tab=Atlas", 3, ["[aria-label^='Change tile'] >> nth=0"], None, False, 625),
    "alerts-bell": ("?tab=Atlas", 3, ["[data-alert-state=on] >> nth=0"], "[role=dialog] .max-w-md", True, 1160),
    "sign-in": ("?view=signin", 3, [], "section:has(h1:text('Sign in'))", False, 700),
    "alerts": ("?view=profile", 4, [], SECTION.format("Alerts"), True, 1400),
    "requests": ("?view=profile", 4, [], SECTION.format("Telemetry requests"), True, 1400),
    "request-telemetry": (f"?tab=Nodes&node={demo.UNPOLLED[3]['id']}", 2, [FOLD + " > summary"], FOLD, True, 900),
    "telemetry": (f"?tab=Nodes&node={NODE['id']}", 4, [FOLD + " > summary"], FOLD, False, 2200),
    "poller": (f"?tab=Nodes&node={POLLER['node']}&view=poller", 4, [], PANEL, False, 920),
    "phone-map": ("?tab=Map&lat=46.8&lng=8.5&zoom=6.6&node_type=repeater&neighbor_lines=on&clustering=0", 9, [], None, False, 800),
    "phone-atlas": ("?tab=Atlas", 5, [], None, False, 800),
    "meshmapper": (f"?tab=Nodes&node={NODE['id']}", 4, [FOLD.replace("Telemetry", "MeshMapper") + " > summary"], FOLD.replace("Telemetry", "MeshMapper"), False, 1400),
}
PHONES = ["overview", "packets", "map", "nodes", "channels", "observers", "compare", "routes", "traces", "analytics", "signal", "graph", "atlas", "atlas-edit"]
SHOTS |= {f"{n}-phone": (*SHOTS[n][:5], 660) for n in PHONES}
MARKS = {  # what to put numbers on, and how far to move them from the lower left corner
    "overview": [("button:has-text('REGION')", 0, 0), ("text=/^LIVE$/", -14, 0), ("button[aria-label='Settings']", -2, 0), ("text=/^Packets$/", 0, 2), ("input >> nth=0", -6, 4), ("text=/^[0-9A-F]{8}$/ >> nth=0", -26, -2)],
    "overview-phone": [("button:has-text('REGION')", 0, 0), ("button[aria-label='Settings']", -32, -12), ("button[aria-label='Settings']", 0, 2), ("text=/^Packets$/", -2, -36), ("input >> nth=0", -40, 4), ("text=/^[0-9A-F]{8}$/ >> nth=0", 0, 0)],
}
MARK = """([n, x, y]) => { const d = document.createElement("div"); d.textContent = n; d.style.cssText = `position:fixed;z-index:9999;left:${x - 12}px;top:${y - 12}px;width:24px;height:24px;border-radius:50%;background:#facc15;color:#000;font:700 15px/24px sans-serif;text-align:center`; document.body.append(d) }"""
CROP = {"analyzer": (0, 0, 800, 1620), "atlas-tiles": (20, 282, 960, 980), "telemetry": (0, 0, 798, 1290)}  # pixels to keep
LIVE = "?tab=Map&lat=46.8&lng=8.7&zoom=7.6&node_type=repeater&neighbor_lines=off&clustering=0&flow=on"
FPS, SECONDS = 20, 10


async def shoot(browser, name):
    address, settle, clicks, part, user, height = SHOTS[name]
    phone = "phone" in name
    context = await browser.new_context(viewport={"width": 390 if phone else 1440 if part or user or name == "packet" else 1000, "height": height}, device_scale_factor=2, is_mobile=phone, has_touch=phone, color_scheme="dark", locale="en-CA")
    context.set_default_timeout(8000)
    if user:
        await context.add_cookies([{"name": "demo", "value": "1", "url": BASE}])
    await context.add_init_script(f"for (const [k, v] of Object.entries({json.dumps(STORAGE)})) localStorage.setItem(k, v)")
    page = await context.new_page()
    page.on("pageerror", lambda e: print("page error", name, str(e)[:200]))
    page.on("response", lambda r: r.status >= 400 and not r.url.endswith("/me") and print(r.status, name, r.url[:150]))
    try:
        await page.goto(BASE + address)
        for target in clicks:
            await page.wait_for_timeout(2000)
            await page.locator(target).click()
            if name.startswith("atlas-edit"):  # without the tooltip of the button
                await page.add_style_tag(content="[role=tooltip] { display: none }")
        await page.wait_for_timeout(settle * 1000)
        for n, (target, dx, dy) in enumerate(MARKS.get(name, []), 1):
            box = await page.locator(target).locator("visible=true").first.bounding_box()
            await page.evaluate(MARK, [n, max(box["x"] - 4 + dx, 14), box["y"] + box["height"] + 2 + dy])
        image = Image.open(io.BytesIO(await (page.locator(part) if part else page).screenshot())).convert("RGB")
    except Exception as e:  # name the shot, and take the others
        print(name, str(e)[:400])
        return await context.close()
    if name in CROP:
        image = image.crop(CROP[name])
    elif not part and not phone:
        image = image.resize((min(2000, image.width), image.height * min(2000, image.width) // image.width), Image.LANCZOS)
    image.save(OUT / f"{name}.webp", quality=82, method=6)
    await context.close()


async def film(browser):
    """Steps the page's clock one frame at a time, so the clip is smooth however slowly it renders."""
    context = await browser.new_context(viewport={"width": 1200, "height": 750}, color_scheme="dark", locale="en-CA")
    await context.add_init_script(f"for (const [k, v] of Object.entries({json.dumps(STORAGE)})) localStorage.setItem(k, v)")
    page = await context.new_page()
    page.on("pageerror", lambda e: print("page error live", str(e)[:200]))
    await page.clock.install()
    await page.goto(BASE + LIVE)
    await page.wait_for_timeout(9000)
    await page.clock.pause_at(await page.evaluate("Date.now()") + 1000)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(-3 * FPS, FPS * SECONDS):
            await page.clock.run_for(1000 // FPS)
            if i < 0:  # let traffic build up before the first frame
                await page.wait_for_timeout(100)
                continue
            await page.screenshot(path=f"{tmp}/{i:04}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%04d.png", "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-row-mt", "1",
                        "-pix_fmt", "yuv420p", str(OUT / "live-map.webm")], check=True)
        Image.open(f"{tmp}/{FPS * SECONDS // 2:04}.png").convert("RGB").save(OUT / "live-map.webp", quality=82, method=6)
    await context.close()


async def main(dist, names):
    OUT.mkdir(parents=True, exist_ok=True)
    runner = web.AppRunner(demo.app(dist))
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 8090).start()
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        gate = asyncio.Semaphore(4)

        async def one(name):
            async with gate:
                await shoot(browser, name)
        await asyncio.gather(*(one(n) for n in names or SHOTS if n in SHOTS))
        if not names or "live-map" in names:
            await film(browser)
        await browser.close()
    await runner.cleanup()


asyncio.run(main(sys.argv[1], sys.argv[2:]))
