#!/usr/bin/env python3
"""Visit pages in one kept browser profile and report what the blog's service worker does with them.

    uv run --no-project --with playwright python tools/sw_check.py /tmp/profile URL [URL ...]

The profile folder is kept between runs, so a run before a deploy and one after it shows what a returning
visitor gets. For each URL: the page's title, how many form fields it shows and how many hold a value or
a placeholder, then the worker's caches and any cached address under a project site (there should be none).
"""
import argparse
import sys
from urllib.parse import urlparse

PROJECT_SITES = ("/jobwatch", "/taxtrace", "/witness")

LOOK = """async () => {
  const fields = [...document.querySelectorAll('input:not([type=hidden]), textarea, select')];
  const reg = navigator.serviceWorker && await navigator.serviceWorker.getRegistration('/').catch(() => null);
  const cached = {};
  for (const name of await caches.keys()) {
    const cache = await caches.open(name);
    cached[name] = [];
    for (const request of await cache.keys()) {
      const body = await (await cache.match(request)).arrayBuffer();
      cached[name].push([request.url, body.byteLength]);
    }
  }
  return {
    title: document.title,
    fields: fields.length,
    filled: fields.filter((f) => f.value).length,
    text: document.body.innerText.trim().length,
    controlled: !!(navigator.serviceWorker && navigator.serviceWorker.controller),
    waiting: !!(reg && reg.waiting),
    cached,
  };
}"""


def project_urls(urls):
    """The addresses among `urls` that belong to a project site, not to the blog."""
    return [u for u in urls if any(urlparse(u).path == p or urlparse(u).path.startswith(p + "/")
                                   for p in PROJECT_SITES)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("profile")
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--shot", help="save a screenshot of the last page here")
    ap.add_argument("--no-worker", action="store_true", help="block service workers, to see the pages without one")
    args = ap.parse_args(argv)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(args.profile, viewport={"width": 1366, "height": 1000},
                                                   service_workers="block" if args.no_worker else "allow")
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        for url in args.urls:
            page.goto(url, wait_until="load", timeout=60000)
            page.wait_for_timeout(6000)  # long enough for a new worker to install, take over and reload the page
            page.wait_for_load_state("load")
            m = page.evaluate(LOOK)
            print(f"{url}\n  title {m['title']!r}, {m['fields']} fields ({m['filled']} filled), "
                  f"{m['text']} characters of text, controlled={m['controlled']}, waiting={m['waiting']}")
            for name, entries in m["cached"].items():
                sizes = dict(entries)
                kept = project_urls(sizes)
                print(f"  cache {name}: {len(sizes)} addresses, {len(kept)} from project sites")
                for u in kept:
                    print(f"    {sizes[u]:>8} bytes  {u}")
            for e in errors[:5]:
                print(f"  console error: {e[:300]}")
            errors.clear()
        if args.shot:
            page.screenshot(path=args.shot)
        ctx.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
