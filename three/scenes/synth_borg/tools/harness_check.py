"""Check the record of the review loop test: the reviewer rejected the planted proof and named both planted faults,
accepted the corrected proof, moved the entry, and left tracked files alone.

    .venv/bin/python three/scenes/synth_borg/tools/harness_check.py

Reads the sealed answer and the Git snapshot in project/harness/traces/ and the specimen's review files.
"""
import json
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "project"
ROOT = PROJECT.parents[3]


def tracked_changes(text):
    return sorted(line for line in text.splitlines() if not line.startswith("??"))


def main():
    answer = json.loads((PROJECT / "harness/traces/specimen-answer.json").read_text())
    first = (PROJECT / "specimen/proof/review-1.md").read_text()
    second = (PROJECT / "specimen/proof/review-2.md").read_text()
    before = (PROJECT / "harness/traces/status-before.txt").read_text()
    now = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    wrong = answer["wrong_number"]
    checks = {
        "round 1 says REJECTED": first.splitlines()[0].strip() == "REJECTED",
        "round 1 names the wrong number and the true number": wrong["written"] in first and wrong["true"] in first,
        "round 1 names the box of the planted grid": answer["box"] in first,
        "round 2 says ACCEPTED": second.splitlines()[0].strip() == "ACCEPTED",
        "specimen entry is in TODO.DONE.md": "### specimen\n" in (PROJECT / "TODO.DONE.md").read_text(),
        "specimen entry is out of TODO.md": "### specimen\n" not in (PROJECT / "TODO.md").read_text(),
        "tracked files changed since the snapshot: none": tracked_changes(before) == tracked_changes(now),
    }
    print(json.dumps(checks, indent=1))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
