# Session brief: three.js kit

Repo bossi3dj, branch `integration/presentable`, main checkout. Read `AGENTS.md`, issue #33 (body, decisions of 2026-12-02, last 3 comments), `docs/port/gate0b-notes.md`.

You own `three/host`, `three/kit/` (new), the shared control page, `osc/contract.json`, `osc/CONTROLS.md` (`make osc-sync`) and the Magic generator (`magic/`, `magicproj.py`). Two scene sessions (Planet slot, Colossus slot) write only `three/scenes/<name>/` and send you change requests; you serve both.

Goals:
1. Renderer: prove WebGPU (`navigator.gpu`, three.js WebGPURenderer with TSL) inside the Tauri host's WKWebView on this Mac; fall back to WebGL2 only with numbers that show why.
2. Syphon path: today readPixels plus IPC costs about 11 ms of the 16.7 ms frame. Cut it (WebGPU async copy, shared IOSurface / Metal texture, or ScreenCaptureKit) and report OSC-to-Syphon latency p50/p99 and frame interval p50/p99 at 1080p.
3. Kit: OSC intake (ordered per frame, trigger edges kept), control mapping generated from contract.json, a production post chain (HDR, bloom, tone mapping, AA, internal-resolution scaling with upscale to 1920x1080 at 60 fps), Syphon out, a replay tool that plays `docs/port/osc/*.jsonl.gz` or a generated sweep on test ports and measures per-row pixel change, and frame-time capture.
4. Contract: the scenes dictate the OSC now (everything open). Shape: a shared core every scene reads plus per-scene rows. Update contract.json, the Magic generator and tests when a scene asks; keep Robot rows working.
5. One shared control page served by the host on the scene's page port (9210 / 9211 today): faders grouped from the contract, presets, hold/release, beat simulator, live preview, Check all. New UX, designed with the Copilot worker.
6. Gate 0 (b) against Magic when Magic is free (`three/tests/gate0b_measure.py`).

Use the Copilot worker (`gemini-4-neon`, xhigh, long_context) heavily for implementation and UX; each worker brief names its acceptance test, goes through `docs/port/briefs/metaprompt.md` first, uses scoped `--allow-tool`, runs fresh; review every diff; log credits per brief in a #33 comment. Tests never bind show ports or publish show Syphon names. Commit only your files by path, no push.
