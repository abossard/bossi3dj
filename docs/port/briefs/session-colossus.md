# Session brief: new scene in the Colossus slot

Repo bossi3dj, branch `integration/presentable`, main checkout. Read `AGENTS.md`, issue #33 (body, decisions of 2026-12-02, last 3 comments), `docs/port/gate0b-notes.md`.

The old Colossus scene (Godot) is not the target and not a reference: the user is "not a fan" of it and wants a new three.js scene that far outperforms it. You write only `three/scenes/colossus/` (rename the folder when the concept has a name). Shared code (host, `three/kit/`, control page, contract, Magic generator) belongs to the kit session: send it requests.

Steps:
1. Concept round: 3 distinct concepts for a music-driven live VJ scene, each anchored in named high-end references (film, games, motion design), each shown to the user as one quick three.js frame (1920x1080) rendered by the Copilot worker, plus the rows it would want (shared core plus its own). The two slots are mixed live by Magic: make your concepts contrast with the other slot's (ask its session for its concepts). Stop and ask the user to pick.
2. Build the picked concept at production quality (WebGPU/TSL, HDR, bloom, tone mapping, AA, rich detail) at 60 fps output 1080p (internal resolution may scale), driven only by OSC rows; Magic decides what the music means.
3. Done: OSC replay conformance (every row of the scene moves pixels measurably), frame budget met under `fps_trustworthy`, a frozen rubric from the picked references scored by the `shot-reviewer` on Syphon grabs from Magic on a real song, then the user's live call.

Use the Copilot worker (`gemini-4-neon`, xhigh, long_context) heavily for visual and UX work; each worker brief names its acceptance test, goes through `docs/port/briefs/metaprompt.md` first, uses scoped `--allow-tool`, runs fresh; review every diff; log credits per brief in a #33 comment. Images only through the `shot-reviewer`. One live GPU app at a time; test ports and test Syphon names only. Commit only your files by path, no push.
