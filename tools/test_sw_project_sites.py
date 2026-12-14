"""The blog's service worker covers the whole domain, and once served the jobwatch try page from empty
cached copies. assets/js/sw-project-sites.js keeps it off the project sites; this runs it in Node with a
made-up worker scope."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")

HARNESS = """
const listeners = {}, deleted = [], navigated = [];
const store = {old: ['https://a.example/posts/x/', 'https://a.example/jobwatch/try/try.css'], now: []};
globalThis.self = {
  addEventListener: (type, fn) => { listeners[type] = fn; },
  skipWaiting: () => { listeners.skipped = true; },
  clients: {matchAll: async () => ['https://a.example/jobwatch/try/', 'https://a.example/posts/x/']
    .map((url) => ({url, navigate: async (to) => navigated.push(to)}))},
};
globalThis.caches = {
  keys: async () => Object.keys(store),
  open: async (name) => ({keys: async () => store[name].map((url) => ({url}))}),
  delete: async (name) => deleted.push(name),
};
globalThis.swconf = {cacheName: 'now', purge: false, interceptor: {paths: ['/jobwatch']}};
require(process.argv[1]);
const stopped = (type, url) => {
  let stop = false;
  listeners[type]({request: {url}, stopImmediatePropagation: () => { stop = true; },
                   waitUntil: (p) => { listeners.done = p; }});
  return stop;
};
const left = ['/jobwatch', '/jobwatch/try/', '/posts/meet-jobwatch/', '/jobwatcher/']
  .filter((path) => stopped('fetch', 'https://a.example' + path));
listeners.install();
stopped('activate');
listeners.done.then(() => console.log(JSON.stringify({left, skipped: listeners.skipped, deleted, navigated})));
"""


@pytest.mark.skipif(not NODE, reason="no node on PATH")
def test_project_sites_are_left_alone_and_their_old_copies_dropped():
    script = str(ROOT / "assets" / "js" / "sw-project-sites.js")
    out = subprocess.run([NODE, "-e", HARNESS, script], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == {
        "left": ["/jobwatch", "/jobwatch/try/"],
        "skipped": True,
        "deleted": ["old"],
        "navigated": ["https://a.example/jobwatch/try/"],
    }


def test_every_project_site_is_listed_and_the_worker_imports_the_script():
    config = yaml.safe_load((ROOT / "_config.yml").read_text())
    assert {"/jobwatch", "/taxtrace", "/witness"} <= set(config["pwa"]["cache"]["deny_paths"])
    assert "sw-project-sites.js" in (ROOT / "assets" / "js" / "data" / "swconf.js").read_text()
