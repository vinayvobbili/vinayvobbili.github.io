"""One browser test for the /hubtriage/ page: the game, the pipeline walk and the themes work, with no console errors.

Needs a served preview (tools/preview.sh) and Playwright; skips without them.

    tools/preview.sh --host --port 8890 &
    BLOG_URL=http://blog.localhost:8890 python -m pytest tools/test_hubtriage_page.py
"""
import os
import urllib.request

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

BASE = os.environ.get("BLOG_URL", "http://blog.localhost:8890")


def served() -> bool:
    try:
        with urllib.request.urlopen(f"{BASE}/hubtriage/", timeout=3) as r:
            return r.status == 200
    except OSError:
        return False


@pytest.mark.skipif(not served(), reason=f"no preview served at {BASE}")
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_play_the_model_walk_and_theme(scheme):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(color_scheme=scheme, viewport={"width": 1366, "height": 900})
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{BASE}/hubtriage/")
        assert page.get_attribute("html", "data-theme") == scheme

        verdict = page.locator("#vbadge")
        # The misread: the recorded benign rests on two fields the record contradicts.
        assert "Needs a human" in verdict.inner_text()
        assert page.locator(".res .m.r").count() == 2
        assert "record says '198.51.100.7'" in page.locator("#results").inner_text()

        # True, not the whole story: purpose alone goes to a person; with the call cited, the dismissal stands.
        page.click(".ctab[data-i='1']")
        assert "Needs a human" in verdict.inner_text()
        assert "what happened" in page.locator("#vreason").inner_text()
        page.click(".claim[data-j='1']")
        assert "Benign" in verdict.inner_text()
        assert "wrong dismissal got through" in page.locator("#key").inner_text()
        page.click("#mseg button[data-m='0']")
        assert "Needs a human" in verdict.inner_text()
        assert "may not dismiss" in page.locator("#vreason").inner_text()

        # Nothing it writes ever closes a finding.
        assert "NOTIFIED" in page.locator("#wb").inner_text()

        # The walk reaches the write-back stop.
        for _ in range(7):
            page.click("#wnext")
        assert page.locator("#wcount").inner_text() == "8 / 8"
        assert "TRUE_POSITIVE" in page.locator("#wrec").inner_text()

        # The theme switch overrides the system and is remembered.
        other = "light" if scheme == "dark" else "dark"
        page.click(f".themes button[data-t='{other}']")
        assert page.get_attribute("html", "data-theme") == other
        page.reload()
        assert page.get_attribute("html", "data-theme") == other

        assert errors == []
        browser.close()
