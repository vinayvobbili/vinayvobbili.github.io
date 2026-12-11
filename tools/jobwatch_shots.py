#!/usr/bin/env python3
"""Retake the jobwatch intro post's screenshots from a jobwatch checkout, on its made-up demo data.

    /path/to/jobwatch/.venv/bin/python tools/jobwatch_shots.py /path/to/jobwatch

Welcome, Today, Quick triage and Insights are taken light and dark from `jobwatch ui` on a freshly seeded demo
(scripts/demo/seed.py) in a temporary folder. The form picture is the first Chrome Web Store image
(chrome-extension/tools/store_assets.py): a made-up application with its suggestions and the real side panel.
Everything is headless. Each picture lands as assets/img/posts/meet-jobwatch-*-shot.webp.

Needs the checkout's Python (jobwatch, Playwright, websockets, Pillow) and cwebp.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import optimize_images

PREFIX = "meet-jobwatch"
APP_SHOTS = ("welcome", "today", "triage", "insights")
THEMES = ("light", "dark")
VIEW = {"width": 1280, "height": 800}
TRIAGE_VIEW = {"width": 1440, "height": 900}  # the same shape; at 800 high the card's last line is cut off


def names() -> list[str]:
    """Every picture this makes, as optimize_images names it (without -shot.webp)."""
    return [f"{PREFIX}-{shot}-{theme}" for shot in APP_SHOTS for theme in THEMES] + [f"{PREFIX}-form"]


def app_shots(checkout: Path, tmp: Path) -> dict[str, Path]:
    sys.path[:0] = [str(checkout), str(checkout / "scripts"), str(checkout / "scripts" / "demo")]
    import screenshots
    import seed
    from playwright.sync_api import sync_playwright

    demos = {"welcome": seed.seed(tmp / "fresh", fresh=True),
             "today": seed.seed(tmp / "more", more=True),
             "insights": seed.seed(tmp / "insights", insights=True)}
    demos["triage"] = demos["today"]
    made = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for shot in APP_SHOTS:
            with screenshots.serving(demos[shot], band=False) as url:
                for theme in THEMES:
                    page = browser.new_page(viewport=TRIAGE_VIEW if shot == "triage" else VIEW,
                                            device_scale_factor=2, color_scheme=theme)
                    tab = "insights" if shot == "insights" else "today"
                    page.goto(url if shot == "welcome" else f"{url}#{tab}")
                    page.wait_for_load_state("networkidle")
                    # the page's own theme choice wins over the system scheme (a demo can carry one), so set it
                    page.evaluate("t => { document.documentElement.dataset.theme = t; }", theme)
                    if shot == "triage":
                        page.locator(".tri-open").first.click()
                        page.wait_for_selector(".tri-dialog")
                    page.wait_for_timeout(2500)  # entrance animations settle
                    name = f"{PREFIX}-{shot}-{theme}"
                    made[name] = tmp / f"{name}.png"
                    page.screenshot(path=str(made[name]))
                    page.close()
        browser.close()
    return made


def form_shot(checkout: Path, tmp: Path) -> dict[str, Path]:
    store = tmp / "store"
    subprocess.run([sys.executable, str(checkout / "chrome-extension" / "tools" / "store_assets.py"),
                    "--out", str(store)], check=True, env={"PYTHONPATH": str(checkout), "PATH": "/usr/bin:/bin",
                                                           "HOME": str(Path.home())})
    return {f"{PREFIX}-form": store / "screenshot-1-on-form.png"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("checkout", type=Path, help="a jobwatch checkout")
    ap.add_argument("--keep", type=Path, help="also keep the full-size PNGs in this folder")
    args = ap.parse_args(argv)
    checkout = args.checkout.expanduser().resolve()
    with tempfile.TemporaryDirectory() as tmp:
        work = args.keep.expanduser().resolve() if args.keep else Path(tmp)
        work.mkdir(parents=True, exist_ok=True)
        made = app_shots(checkout, work) | form_shot(checkout, work)
        status = 0
        for name, png in made.items():
            status |= optimize_images.main(["--screenshot", str(png), name])
    return status


if __name__ == "__main__":
    sys.exit(main())
