# Pane borg-moodboard: the target mood board as an interactive Claude Artifact

The user's words (2026-12-15): "please make a target mood board as reference as interactive Claude Artifact, so I can direct the artstyle". The user asked for the Blender reference pictures and for the Coruscant and Blade Runner pictures on it. With this page the user tells the builders which look the Three.js city must reach.

## Pictures

Read `three/scenes/synth_borg/project/references/proof/INDEX.md` for the rows of the reference files. Groups for the board, 36 pictures at most in version 1:

1. The user's mood folder `/Users/abossard/Downloads/mood` (11 files, Coruscant, Blade Runner and others): all of them. They are the most important group.
2. Film pictures of Coruscant at night and of the Blade Runner city in `project/references/artifacts/film-*`: the pane `borg-references-2` fetches them now. Take what is there. The lead mails you when more are accepted, for a second version.
3. `studio/local/synth-borg/city-references`: the pictures in it, if any.
4. The old Blender city: `project/specimen/artifacts/frame-a.png`, `frame-b.png`, `frame-c.png`, and up to 5 stills from `studio/local/synth-borg/flight/` that show different heights (select by eye).
5. Three.js now: `project/kit-scene/artifacts/dev/orbit.png`, `high.png`, `roof.png`, `street.png`.
6. Real night photographs: 2 for each height band from `project/references/artifacts/commons-*` (licences are in their `SOURCE.json`).

## What the page lets the user do

1. See the pictures in their groups, with the height band where one is known, and open one at full size.
2. Mark a picture as `target` or `avoid`, tick which aspects of it the mark means (colour, light density, haze and depth, architecture, darkness and contrast, wet surfaces and reflection, signs, traffic), and write a note.
3. Set the look on a small set of axes, each with two named ends, for example: warm sodium light to cyan and magenta neon, clear air to thick haze, few lights to dense lights, monument towers to street grit, dry to wet. Select the axes from what the pictures differ in.
4. Put "Three.js now" beside any picture, to compare.
5. Find the marks again on the next visit (the artifact's data store), and copy the whole direction as one text with one button.

The lead must be able to read the stored direction with the database tools of the artifact server. Say in your mail which tool and which key.

## Rules

- Use the tools of the MCP server `claude-artifacts`: call its `guide` first (with `intent`, then the topics `pages` and `design`), and `describe_capabilities` before you write the data part. If these tools are not in your session, stop and mail the lead.
- Look at every picture yourself with the Read tool before you publish it. Publish only what you have seen. Do not use `shot-reviewer` for that.
- Make copies for the page: longest side 1280 px, JPEG, into `three/scenes/synth_borg/project/moodboard/artifacts/board/` (ignored by Git). Never change an original. Read the copies, not the originals.
- The artifact stays private to the user. Never change who can see it. Put one line at the foot of the page: the pictures are a private reference, their rights are not cleared, do not share the page.
- Send the mood folder files to no other service than this artifact. Copy them to no tracked folder.
- Keep the page source in `three/scenes/synth_borg/project/moodboard/page/` and the one build command in `three/scenes/synth_borg/tools/moodboard_build.py`.
- All text on the page is short Simplified Technical English. A dark, quiet page: the pictures carry the colour.
- Start no Blender. Use no GPU job.

## Done

- Check after the publish: every picture file is in the artifact (list its files), and a test value that you write to the data store reads back.
- Mail `MOODBOARD READY <link>` to `borg-lead`, with the slug, the count of pictures in each group, and how the lead reads the stored direction.
- At 300k tokens of context write `project/moodboard/HANDOVER.md` and mail `HANDOVER moodboard`.
