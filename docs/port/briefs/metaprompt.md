# Deepening metaprompt

Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker) in the rewritten brief, and the shared machine rules: every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, three-host benchmark, Magic test) runs as `python3 tools/gpu_lock.py run --owner <name> -- <command>`, one at a time on the machine; no window takes focus; one shared three-host and one shared Chrome; no Blender.
