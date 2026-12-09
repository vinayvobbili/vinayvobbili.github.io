import re
from pathlib import Path

import jobwatch_shots

POST = Path(__file__).resolve().parent.parent / "_posts" / "2026-12-14-meet-jobwatch.md"


def test_every_screenshot_the_post_shows_is_one_the_command_makes():
    shown = set(re.findall(r"/assets/img/posts/(meet-jobwatch[\w-]*)-shot\.webp", POST.read_text()))
    assert shown and shown <= set(jobwatch_shots.names())
