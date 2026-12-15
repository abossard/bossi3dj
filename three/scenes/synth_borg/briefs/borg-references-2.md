# Pane borg-references-2: item references, round 3

Read `three/scenes/synth_borg/project/TODO.md` ("How an item closes", "Limits for builders", item `references`), then `project/references/proof/HANDOVER.md`, then the two review files `project/references/proof/review-1.md` and `review-2.md` (findings only).

## What changed

The user changed the bar after round 2: "just look at images from Corruscant at Night or Blade Runner dark city theme". A band can now reach its five pictures with film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city. The item text in `TODO.md` is the bar of round 3.

## Do

1. Give each mood folder file a kind and, where the camera height is clear, a band. Today they have the band `none`.
2. Fetch more film pictures of the two themes from the web into `project/references/artifacts/film-<theme>/`, with a `SOURCE.json` as for the Commons files: page URL, rights holder where known, licence text "rights not cleared, local study only". Prefer large originals. Target: 6 or more pictures for roof height, and 5 or more film pictures for each other band where the themes have them.
3. Keep the accepted real photographs and their bands (orbit 5, high flight 6, roof height 4, street 6).
4. Extend `reference_index.py` with the kind column and `reference_stats.py` with separate rows for photographs and film pictures in each band. Change no number of the photograph rows without a cause that you name.
5. Check band and night for each film picture with `shot-reviewer` and the frozen rubric of the hand-over. The night test by number can fail on a film picture with a bright sky glow: report the value, and let the eye check decide for film pictures. Say this in `PROOF.md`.
6. Run the one command twice, write `PROOF.md` for round 3, mail `PROOF READY references` to `borg-lead`.

## Limits

- The mood folder files and `studio/local/synth-borg/city-references` stay on this machine: send them to no outside service, copy them to no tracked folder. Film pictures that you fetch stay in `artifacts/` (ignored by Git).
- Stop and mail the lead if a band cannot reach five pictures.
