#!/usr/bin/env python3
"""Screenshot one or more pages from a locally-served preview and report any
failed / external-font requests — a self-review pass before pushing.

Pairs with tools/preview.sh:
    tools/preview.sh &                 # serve ./.preview on :8888
    python tools/shot.py http://localhost:8888 /posts/foo/ /attestq/

For each path it writes .preview/shot_<name>.png and prints, per page:
  - the computed font-family of the first <h1>
  - whether "Space Grotesk" actually loaded (catches broken @font-face)
  - any requests to fonts.googleapis.com / gstatic (should be none once
    fonts are self-hosted) and any failed requests.

Light and dark are both captured (?mode via prefers-color-scheme).

Requires Playwright (pip install playwright && playwright install chromium).
If it's not on PATH, run with an explicit interpreter, e.g.
    /path/to/venv/bin/python tools/shot.py ...
"""
import os
import sys

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("Playwright not found. `pip install playwright && playwright install chromium`")

OUTDIR = os.path.join(os.path.dirname(__file__), "..", ".preview")


def main(argv):
    full = "--full" in argv  # the whole page, top to bottom, not just the first screen
    screens = "--screens" in argv  # and the whole page a screen at a time (shot_<name>_<scheme>_p1.png...), to read
    argv = [a for a in argv if a not in ("--full", "--screens")]
    full = full or screens
    if len(argv) < 2:
        sys.exit("usage: shot.py [--full] [--screens] <base_url> <path> [path ...]")
    base, paths = argv[0], argv[1:]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for path in paths:
            name = path.strip("/").replace("/", "_") or "index"
            for scheme in ("light", "dark"):
                ctx = browser.new_context(
                    viewport={"width": 1280, "height": 1300},
                    color_scheme=scheme,
                    reduced_motion="reduce",
                )
                pg = ctx.new_page()
                bad = []
                pg.on("requestfailed", lambda r: bad.append("FAILED " + r.url))
                pg.on("request", lambda r: bad.append("GOOGLE " + r.url)
                      if "googleapis" in r.url or "gstatic" in r.url else None)
                pg.goto(base + path, wait_until="networkidle", timeout=30000)
                pg.wait_for_timeout(600)
                info = pg.eval_on_selector(
                    "h1",
                    "el => getComputedStyle(el).fontFamily.split(',')[0] + "
                    "' | SpaceGrotesk-loaded=' + document.fonts.check('700 16px \"Space Grotesk\"')",
                )
                out = os.path.join(OUTDIR, f"shot_{name}_{scheme}.png")
                if full:  # bring every lazy image in before the picture is taken
                    pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i => i.loading = 'eager')")
                    pg.wait_for_load_state("networkidle")
                pg.screenshot(path=out, full_page=full)
                if screens:
                    tall = pg.evaluate("document.documentElement.scrollHeight")
                    for n in range(-(-tall // 1300)):
                        pg.screenshot(path=out.replace(".png", f"_p{n + 1}.png"),
                                      clip={"x": 0, "y": n * 1300, "width": 1280, "height": min(1300, tall - n * 1300)},
                                      full_page=True)
                flags = f"  !! {bad}" if bad else ""
                print(f"[{scheme}] {path}: h1 {info}{flags} -> {out}")
                ctx.close()
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
