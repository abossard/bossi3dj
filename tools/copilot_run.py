"""Run the Copilot worker (gemini-4-neon, xhigh, long_context) on a brief, fresh each time.

    python3 tools/copilot_run.py deepen docs/port/briefs/X.md   # metaprompt + draft, tools denied -> X-deep.md
    python3 tools/copilot_run.py work docs/port/briefs/X-deep.md  # the brief's "Rewritten prompt" section (or all), scoped tools
    python3 tools/copilot_run.py work docs/port/briefs/X-deep.md 'shell(vork:*)' ...  # plus tools this brief needs
    python3 tools/copilot_run.py pane NAME 'PROMPT' ['shell(vork:*)' ...]  # the same worker as a tuios pane

deepen and work write the log and usage JSON to docs/port/runs/<name>-{copilot.log,usage.json} and print the
credits (totalNanoAiu / 1e9) and premium requests. pane starts the worker in the caller's tuios session and returns
when it is at its prompt; the person sees it, and the caller asks it again with `tuios ask-agent -w NAME`.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "docs", "port", "runs")
META = os.path.join(ROOT, "docs", "port", "briefs", "metaprompt.md")
MODEL = ["--model", "gemini-4-neon", "--reasoning-effort", "xhigh", "--context", "long_context", "--no-ask-user"]
WORK_TOOLS = ["write", "shell(cargo:*)", "shell(node:*)", "shell(npm run:*)", "shell(python3:*)", "shell(make status)",
              "shell(make test)", "shell(make osc-sync)", "shell(make osc-test)", "shell(make magic-test)",
              "shell(clang:*)", "shell(git status:*)", "shell(git diff:*)", "shell(git log:*)", "shell(ls:*)",
              "shell(cat:*)", "shell(head:*)", "shell(tail:*)", "shell(wc:*)", "shell(jq:*)", "shell(find:*)",
              "shell(grep:*)", "shell(rg:*)", "shell(sed -n:*)", "shell(mkdir:*)", "shell(test:*)", "shell(until:*)",
              "shell(pgrep:*)", "shell(pkill -f three-host:*)", "shell(lsof:*)", "shell(otool:*)", "shell(file:*)",
              "shell(three/host/target/release/three-host:*)", "shell(three/tests/dist/syphon_probe:*)",
              "shell(xcrun:*)", "shell(du:*)", "shell(ps:*)", "shell(kill:*)", "shell(sleep:*)",
              "shell(codesign -dv:*)", "shell(sw_vers)", "shell(log show:*)", "shell(footprint:*)", "shell(vmmap:*)",
              "shell(sample:*)", "shell(xctrace:*)", "shell(curl:*)"]
WORK_DENY = ["shell(git commit:*)", "shell(git push:*)", "shell(git reset:*)", "shell(git stash:*)",
             "shell(git checkout:*)", "shell(git switch:*)", "shell(rm -rf:*)", "shell(open -a:*)",
             "shell(osascript:*)", "shell(blender:*)", "shell(/Applications/Blender.app/Contents/MacOS/Blender:*)",
             "shell(make blender-open)", "shell(make blender-rebuild)"]


def rewritten(text):
    mark = "## Rewritten prompt"
    return text[text.index(mark) + len(mark):].lstrip() if mark in text else text


def work_tools(extra=()):
    return [a for t in (*WORK_TOOLS, *extra) for a in ("--allow-tool", t)] + [a for t in WORK_DENY for a in ("--deny-tool", t)]


def pane(name, prompt, extra=()):
    cmd = ["tuios", "start-agent", "copilot", "--name", name, "--cwd", ROOT]
    if prompt:
        cmd += ["--prompt", prompt]
    # .venv/bin/python links out of the repo, and a pane asks the person about every path outside it
    python = os.path.realpath(os.path.join(ROOT, ".venv", "bin", "python"))
    dirs = ["--add-dir", os.path.dirname(os.path.dirname(python))] if os.path.exists(python) else []
    return subprocess.run([*cmd, "--", *MODEL, *dirs, *work_tools(extra)]).returncode


def run(mode, brief, extra=()):
    name = os.path.splitext(os.path.basename(brief))[0]
    text = open(os.path.join(ROOT, brief)).read()
    tag = ("meta-" if mode == "deepen" else "") + name
    usage = os.path.join(RUNS, tag + "-usage.json")
    log = os.path.join(RUNS, tag + "-copilot.log")
    if mode == "deepen":
        meta = open(META).read()
        quote = meta[meta.index(">"):].split("\n\n")[0].lstrip("> ").strip()
        prompt = quote + "\n\nMy prompt:\n\n" + text
        tools = ["--deny-tool", "shell", "--deny-tool", "write"]
    else:
        prompt = rewritten(text)
        tools = work_tools(extra)
    cmd = ["copilot", "-p", prompt, *MODEL, *tools, "--usage-output-file", usage]
    with open(log, "w") as out:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT).returncode
    if mode == "deepen":
        body = open(log).read()
        start = body.find("### 1.")
        deep = os.path.join(ROOT, os.path.dirname(brief), name + "-deep.md")
        with open(deep, "w") as f:
            f.write(body[start:] if start >= 0 else body)
        print("deep brief:", os.path.relpath(deep, ROOT))
    u = json.load(open(usage)) if os.path.exists(usage) else {}
    print(json.dumps({"brief": brief, "mode": mode, "exit": rc, "credits": round(u.get("totalNanoAiu", 0) / 1e9, 1),
                      "premium_requests": u.get("totalPremiumRequestCost"), "log": os.path.relpath(log, ROOT)}))
    return rc


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "pane":
        sys.exit(pane(sys.argv[2], sys.argv[3], sys.argv[4:]))
    if len(sys.argv) < 3 or sys.argv[1] not in ("deepen", "work") or (sys.argv[1] == "deepen" and len(sys.argv) > 3):
        sys.exit(__doc__)
    sys.exit(run(sys.argv[1], sys.argv[2], sys.argv[3:]))
