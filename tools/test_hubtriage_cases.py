"""The /hubtriage/ page shows only outcomes hubtriage's own code computed; these check the export.

Run: python -m pytest tools/test_hubtriage_cases.py

The export tests run the tool with hubtriage's own interpreter, so they need a hubtriage
checkout (HUBTRIAGE_REPO, default ~/PycharmProjects/hubtriage) and skip without one.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hubtriage_cases as hc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGE_DATA = ROOT / "hubtriage" / "cases.js"
REPO = Path(os.environ.get("HUBTRIAGE_REPO", Path.home() / "PycharmProjects" / "hubtriage"))
PYTHON = REPO / ".venv" / "bin" / "python"
SPECS = ["misread=fixtures/synthetic/root-login-misread",
         "omission=fixtures/heldout/backup-role-opens-bucket-policy",
         "real=fixtures/recorded/ec2-ssh-brute-force-1",
         "walk=fixtures/recorded/ec2-bitcoin-dns-query-1"]


def test_masks_cover_every_subset_and_chosen_reads_the_bits():
    assert hc.masks(2) == [0, 1, 2, 3]
    assert hc.chosen(5, 3) == [0, 2]
    assert hc.chosen(0, 3) == []


def test_answer_keeps_only_the_picked_claims_in_order():
    out = {"verdict": "true_positive", "summary": "s", "claims": [{"text": "a"}, {"text": "b"}, {"text": "c"}]}
    doc = json.loads(hc.answer_text(out, "benign", [0, 2]))
    assert doc == {"verdict": "benign", "summary": "s", "claims": [{"text": "a"}, {"text": "c"}]}


def test_record_view_puts_bound_fields_first_and_skips_missing_context():
    record = {"record_id": "r#0", "kind": "iam_role",
              "fields": {"RoleName": "nightly-copy", "Description": "Copies a bucket", "Arn": "arn:x"}}
    view = hc.record_view(record, ["Description"])
    assert view["fields"] == [["Description", "Copies a bucket"], ["RoleName", "nightly-copy"]]
    assert "Arn" not in json.dumps(view)


def _data(text: str) -> dict:
    return json.loads(text.split("window.HUBTRIAGE_CASES = ", 1)[1].rstrip().rstrip(";"))


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    if not PYTHON.exists():
        pytest.skip(f"no hubtriage checkout with a venv at {REPO}")
    out = tmp_path_factory.mktemp("export") / "cases.js"
    subprocess.run([str(PYTHON), str(ROOT / "tools" / "hubtriage_cases.py"), "--repo", str(REPO),
                    "--out", str(out), *SPECS], check=True, capture_output=True)
    return _data(out.read_text())


def test_a_dismissal_on_the_role_purpose_alone_goes_to_a_person(exported):
    o = exported["omission"]["outcomes"][hc.outcome_key("benign", 1, True)]
    assert o["verdict"] == "needs_human"
    assert "what happened" in o["reason"]


def test_the_gate_admits_a_wrong_dismissal_that_cites_what_happened_and_only_policy_stops_it(exported):
    case = exported["omission"]
    trusted = case["outcomes"][hc.outcome_key("benign", 3, True)]
    bedrock = case["outcomes"][hc.outcome_key("benign", 3, False)]
    assert case["label"] == "true_positive"
    assert trusted["verdict"] == "benign" and all(c["admitted"] for c in trusted["claims"].values())
    assert bedrock["verdict"] == "needs_human" and "may not dismiss" in bedrock["reason"]


def test_a_misread_dismissal_is_refused_field_by_field(exported):
    o = exported["misread"]["outcomes"][hc.outcome_key("benign", 7, True)]
    assert o["verdict"] == "needs_human"
    assert [c["admitted"] for _, c in sorted(o["claims"].items())] == [True, False, False]
    assert "record says '198.51.100.7'" in o["claims"]["1"]["why"]


def test_the_agent_never_closes_a_finding_in_any_outcome(exported):
    for case in exported.values():
        for o in case["outcomes"].values():
            assert o["update"]["Workflow"] == "NOTIFIED"


def test_the_page_data_is_what_the_fixtures_give_now(exported):
    assert _data(PAGE_DATA.read_text()) == exported
