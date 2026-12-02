#!/usr/bin/env python3
"""Check that a Copilot CLI model runs and read the limits Copilot serves for it.

Runs one tool-free prompt with the model, effort and context tier, logs at debug
level, then reads the model's catalog entry from the log (context window, prompt
and output limits, supported efforts) and the usage file (model that answered).

    python3 tools/copilot_model_check.py gemini-4-neon xhigh long_context
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_probe(model, effort, tier, work):
    cmd = ["copilot", "-p", "Reply OK.", "--model", model,
           "--reasoning-effort", effort, "--context", tier,
           "--deny-tool", "shell", "--deny-tool", "write", "--no-ask-user",
           "--log-level", "debug", "--log-dir", str(work / "log"),
           "--usage-output-file", str(work / "usage.json")]
    done = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=300)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines()[-3:]


def catalog_entry(log_text, model):
    decoder = json.JSONDecoder()

    def walk(node):
        if isinstance(node, dict):
            if node.get("id") == model and "capabilities" in node:
                yield node
            for value in node.values():
                yield from walk(value)
        elif isinstance(node, list):
            for value in node:
                yield from walk(value)
        elif isinstance(node, str) and model in node and node.lstrip()[:1] in "{[":
            try:
                yield from walk(json.loads(node))
            except ValueError:
                pass

    at = 0
    while (start := log_text.find("{", at)) >= 0:
        try:
            node, at = decoder.raw_decode(log_text, start)
        except ValueError:
            at = start + 1
            continue
        for entry in walk(node):
            return entry
    return None


def main(model, effort, tier):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        code, tail = run_probe(model, effort, tier, work)
        log_text = "".join(p.read_text(errors="replace") for p in (work / "log").rglob("*") if p.is_file())
        entry = catalog_entry(log_text, model)
        usage_file = work / "usage.json"
        usage = json.loads(usage_file.read_text()) if usage_file.exists() else {}
    caps = (entry or {}).get("capabilities", {})
    print(json.dumps({
        "asked": {"model": model, "effort": effort, "tier": tier},
        "exit": code,
        "tail": tail,
        "answered_by": sorted(usage.get("modelMetrics", {})),
        "premium_requests": usage.get("totalPremiumRequestCost"),
        "catalog_name": (entry or {}).get("name"),
        "limits": {k: v for k, v in caps.get("limits", {}).items() if k != "vision"},
        "efforts": caps.get("supports", {}).get("reasoning_effort"),
    }, indent=1))
    return 0 if code == 0 and entry else 1


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:4] + ["gemini-4-neon", "xhigh", "long_context"][len(sys.argv) - 1:])))
