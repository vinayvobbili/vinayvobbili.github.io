#!/usr/bin/env python3
"""Export hubtriage fixture cases, and every outcome of its gate on them, for the /hubtriage/ page.

The page lets a reader play the model: pick a verdict, pick which of a case's claims to make,
and say whether the backend that answered may dismiss a finding. Nothing on the page decides
anything. Every outcome it shows was computed here by hubtriage's own code (cases.run: the
recorded AWS answers, the witness gate, verdict.decide and writeback.build_update), once for
every combination, and written to a JS file the page loads.

Only shipped fixtures are read (made up, or real and scrubbed), and only the fields a claim
binds plus a few named context fields per record kind leave this tool.

Run it with an interpreter that has hubtriage installed (its own venv is simplest):

    ~/PycharmProjects/hubtriage/.venv/bin/python tools/hubtriage_cases.py \\
        --repo ~/PycharmProjects/hubtriage --out hubtriage/cases.js \\
        misread=fixtures/synthetic/root-login-misread \\
        omission=fixtures/heldout/backup-role-opens-bucket-policy \\
        real=fixtures/recorded/ec2-ssh-brute-force-1 \\
        walk=fixtures/recorded/ec2-bitcoin-dns-query-1

    ... --check   # exit 1 if the committed file differs from what the fixtures give now
"""
import argparse
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

VERDICTS = ("true_positive", "benign", "needs_human")

# A few fields per record kind that help a reader see what the record is, beyond the bound ones.
CONTEXT = {
    "finding": ["Title", "Severity.Label", "Types.0"],
    "iam_role": ["RoleName", "AssumeRolePolicyDocument.Statement.0.Principal.Service"],
    "iam_attached_policy": ["PolicyName"],
    "cloudtrail_event": ["CloudTrailEvent.eventName", "CloudTrailEvent.eventTime"],
    "ec2_instance": ["InstanceType", "State.Name"],
    "instance_history": ["EventName"],
    "ec2_security_group": ["GroupName"],
}


def masks(n: int) -> list[int]:
    """Every subset of n claims, as a bit mask: bit i set means claim i is made."""
    return list(range(2 ** n))


def chosen(mask: int, n: int) -> list[int]:
    return [i for i in range(n) if mask >> i & 1]


def outcome_key(verdict: str, mask: int, may_dismiss: bool) -> str:
    return f"{verdict}|{mask}|{int(may_dismiss)}"


def answer_text(model_output: dict, verdict: str, picks: list[int]) -> str:
    """The recorded answer with the reader's verdict and only the claims they picked."""
    claims = model_output.get("claims") or []
    return json.dumps({"verdict": verdict, "summary": model_output.get("summary", ""),
                       "claims": [claims[i] for i in picks]})


def record_view(record: dict, bound: list[str]) -> dict:
    """The fields of one record a reader is shown: the bound ones first, then context."""
    fields = record["fields"]
    names = list(dict.fromkeys(bound + CONTEXT.get(record["kind"], [])))
    return {"id": record["record_id"], "kind": record["kind"],
            "fields": [[name, fields[name]] for name in names if name in fields]}


def git_head(repo: Path) -> str:
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                          check=True, capture_output=True, text=True).stdout.strip()


def export_case(directory: Path) -> dict:
    from witness.store import Store

    from hubtriage import cases, evidence, llm
    from hubtriage.clients import Cassette

    label = json.loads((directory / "label.json").read_text(encoding="utf-8"))
    model_output = json.loads((directory / "model_output.json").read_text(encoding="utf-8"))
    case = cases.Case(directory.name, directory, label)
    finding = case.finding

    with tempfile.TemporaryDirectory() as tmp:
        store = Store(Path(tmp) / "case.db")
        try:
            found = evidence.collect(store, Cassette(directory / "cassette"), finding)
            shown = found.kinds()
            records = {r["record_id"]: r for r in store.query_records()}
        finally:
            store.close()

    claims = model_output.get("claims") or []
    bound: dict[str, list[str]] = {}
    for claim in claims:
        for b in claim["bindings"]:
            bound.setdefault(b["record_id"], []).append(b["field"])
    views = [record_view(records[rid], bound.get(rid, [])) for rid in shown if rid in records]

    outcomes = {}
    for verdict, mask, may in itertools.product(VERDICTS, masks(len(claims)), (True, False)):
        def judge(_prompt: str, _text=answer_text(model_output, verdict, chosen(mask, len(claims))), _may=may):
            answer = llm.Answer(_text)
            answer.may_dismiss = _may
            return answer

        result = cases.run(case, judge=judge).result
        d = result.decision
        by_text = {o.claim.text: o for o in d.outcomes}
        outcomes[outcome_key(verdict, mask, may)] = {
            "verdict": d.verdict,
            "reason": d.reason,
            "claims": {str(i): {"admitted": by_text[claims[i]["text"]].admitted,
                                "why": by_text[claims[i]["text"]].reason.split("; available:")[0]}
                       for i in chosen(mask, len(claims))},
            "update": {"VerificationState": result.update["VerificationState"],
                       "Workflow": result.update["Workflow"]["Status"],
                       "Note": result.update["Note"]["Text"]},
        }

    return {
        "name": directory.name,
        "source": label.get("source", ""),
        "label": label["verdict"],
        "also_correct": label.get("also_correct", []),
        "why": label.get("why", ""),
        "finding": {"title": finding.title, "severity": finding.severity,
                    "type": (finding.types or ("",))[0]},
        "plan": [f"{lk.service}:{lk.operation}" for lk in evidence.plan(finding)],
        "recorded": {"verdict": model_output.get("verdict"), "mask": 2 ** len(claims) - 1},
        "claims": [{"text": c["text"],
                    "bindings": [{"record": b["record_id"], "field": b["field"], "claimed": b["value"],
                                  "recorded": records[b["record_id"]]["fields"].get(b["field"])}
                                 for b in c["bindings"]]} for c in claims],
        "records": views,
        "outcomes": outcomes,
    }


def render(repo: Path, specs: list[str]) -> str:
    data = {}
    for spec in specs:
        key, _, rel = spec.partition("=")
        if not rel:
            raise SystemExit(f"expected key=path, got {spec!r}")
        data[key] = export_case(repo / rel)
    head = (f"// Generated by tools/hubtriage_cases.py from hubtriage fixtures at {git_head(repo)}. Do not edit.\n"
            "// Every outcome below was computed by hubtriage's own gate and verdict policy.\n")
    return head + "window.HUBTRIAGE_CASES = " + json.dumps(data, indent=1, sort_keys=True) + ";\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, required=True, help="the hubtriage checkout")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--check", action="store_true", help="fail if --out is not what the fixtures give now")
    ap.add_argument("cases", nargs="+", help="key=fixtures/<set>/<case>")
    args = ap.parse_args(argv)
    sys.path.insert(0, str(args.repo / "src"))
    text = render(args.repo, args.cases)
    if args.check:
        current = args.out.read_text(encoding="utf-8") if args.out.exists() else ""
        # The commit line moves with every hubtriage commit; the data is what must match.
        same = current.split("\n", 1)[-1] == text.split("\n", 1)[-1]
        print("up to date" if same else f"{args.out} differs from the fixtures; re-run without --check")
        return 0 if same else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote {args.out} ({len(args.cases)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
