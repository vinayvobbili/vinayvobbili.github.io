#!/usr/bin/env python3
"""Check a page's layout at several window widths, light and dark.

    uv run --no-project --with playwright --with pillow python tools/width_check.py \\
        http://blog.localhost:8888 / /posts/meet-jobwatch/ --out /tmp/widths [--compare /tmp/widths-before]

For each path, width and scheme it saves a screenshot of the first screen and prints the reading column's
width and body font size, then any problem: a horizontal scroll, the column under the sidebar or past the
window, the contents panel overlapping it or floating away from it. With --compare, it also says how many
pixels differ from the screenshot of the same name in that folder (to show a width was left as it was).
"""
import argparse
import sys
from pathlib import Path

WIDTHS = (1366, 1728, 2048, 2560)
HEIGHT = 1100
MAX_PANEL_GAP = 120

SCROLL_THROUGH = """async () => {
  const pause = () => new Promise((done) => setTimeout(done, 120));
  for (let y = 0; y < document.documentElement.scrollHeight; y += window.innerHeight / 2) {
    window.scrollTo({top: y, behavior: 'instant'});
    await pause();
  }
  window.scrollTo({top: 0, behavior: 'instant'});
}"""

MEASURE = """() => {
  const box = (s) => {
    const el = document.querySelector(s);
    if (!el || !el.getClientRects().length) return null;
    const r = el.getBoundingClientRect();
    return {left: r.left, right: r.right, width: r.width};
  };
  const text = document.querySelector('main article > .content') || document.querySelector('main');
  return {
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth,
    sidebar: box('#sidebar'),
    main: box('main'),
    panel: box('#panel-wrapper'),
    column: box('main article > .content') || box('#post-list') || box('main'),
    font: getComputedStyle(text).fontSize,
    wide: [...document.querySelectorAll('body *')]
      .filter((e) => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1
        && !e.closest('.text-truncate, pre, table'))
      .slice(0, 4)
      .map((e) => `${e.tagName.toLowerCase()} class="${e.className}" parent="${e.parentElement.className}" `
        + `src="${(e.getAttribute('src') || '').split('/').pop()}" loading=${e.getAttribute('loading')} `
        + `complete=${e.complete} right=${Math.round(e.getBoundingClientRect().right)} `
        + ['display', 'width', 'maxWidth', 'minWidth', 'flex'].map((k) => `${k}=${getComputedStyle(e)[k]}`).join(' ')
        + ` parentWidth=${e.parentElement.getBoundingClientRect().width} `
        + `before=${e.parentElement.previousElementSibling && e.parentElement.previousElementSibling.tagName}`),
    images: [...document.querySelectorAll('main article > .content img')]
      .map((i) => Math.round(i.getBoundingClientRect().width)),
  };
}"""


def problems(m):
    """What is wrong with one measured layout (the dict MEASURE returns), as a list of sentences."""
    found = []
    if m["scroll"] > m["client"]:
        found.append(f"horizontal scroll: {m['scroll']} px of page in a {m['client']} px window")
    main, panel, sidebar = m["main"], m["panel"], m["sidebar"]
    if sidebar and sidebar["right"] > 0 and main["left"] < sidebar["right"] - 1:
        found.append("the main column is under the sidebar")
    if main["right"] > m["client"] + 1:
        found.append("the main column runs past the window")
    if panel:
        if panel["left"] < main["right"] - 1:
            found.append("the contents panel overlaps the main column")
        elif panel["left"] - m["column"]["right"] > MAX_PANEL_GAP:
            found.append(f"the contents panel is {panel['left'] - m['column']['right']:.0f} px from the text")
        if panel["right"] > m["client"] + 1:
            found.append("the contents panel runs past the window")
    return found


def changed_pixels(a, b):
    """How many pixels differ between two screenshots, or None if their sizes differ."""
    from PIL import Image, ImageChops

    one, two = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if one.size != two.size:
        return None
    red, green, blue = ImageChops.difference(one, two).split()
    worst = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return sum(worst.histogram()[1:])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("base")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--compare", type=Path)
    ap.add_argument("--widths", type=int, nargs="+", default=list(WIDTHS))
    args = ap.parse_args(argv)
    from playwright.sync_api import sync_playwright

    args.out.mkdir(parents=True, exist_ok=True)
    bad = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for path in args.paths:
            name = path.strip("/").replace("/", "_") or "home"
            for width in args.widths:
                for scheme in ("light", "dark"):
                    ctx = browser.new_context(viewport={"width": width, "height": HEIGHT}, color_scheme=scheme,
                                              reduced_motion="reduce", service_workers="block")
                    page = ctx.new_page()
                    page.goto(args.base.rstrip("/") + path, wait_until="networkidle", timeout=60000)
                    page.evaluate(SCROLL_THROUGH)  # as a reader would, so lazy images load the way they really do
                    page.wait_for_function("[...document.images].every(i => !i.getClientRects().length || i.complete)")
                    page.wait_for_timeout(1500)  # the theme eases every image size change over 0.35s
                    m = page.evaluate(MEASURE)
                    shot = args.out / f"{name}_{width}_{scheme}.png"
                    page.screenshot(path=shot)
                    ctx.close()
                    found = problems(m)
                    bad += len(found)
                    line = (f"{path} {width} {scheme}: column {m['column']['width']:.0f}px, font {m['font']}, "
                            f"images {sorted(set(m['images']))}")
                    if args.compare and (args.compare / shot.name).is_file():
                        n = changed_pixels(shot, args.compare / shot.name)
                        line += f", changed pixels {'(size differs)' if n is None else n}"
                    if m["scroll"] > m["client"]:
                        found += [f"past the window: {w}" for w in m["wide"]]
                    print(line + "".join(f"\n  PROBLEM: {f}" for f in found))
        browser.close()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
