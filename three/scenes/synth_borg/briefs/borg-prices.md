# Pane borg-prices: item effect-prices

You build the item `effect-prices` of `three/scenes/synth_borg/project/TODO.md`: the price of each effect in milliseconds.

1. Read `three/scenes/synth_borg/briefs/wave-1-rules.md`. Then `project/BRIEF.md` (section 2), and in `TODO.md` the sections "How an item closes", "Limits for builders", the order paragraph (a price is a report, not a gate) and the entry `effect-prices`.
2. Read `project/frame-budget/proof/PROOF.md` and its review (the budget at machine load 10 to 60: no 60 fps budget, 7.75 ms at 30 fps). Read the accepted scene: `project/kit-scene/proof/PROOF.md` and `HANDOVER.md` (the dev table: orbit 1,566 draw calls), `tools/borg_page.mjs` and `three/kit/API.md` ("What the kit owns").
3. Build each candidate effect in `prices.js`, switched by a query parameter and off by default: shadows, reflections, ambient light, temporal anti-aliasing, atmosphere, many lights, lens. Use the kit's own form where the kit owns the effect. Each candidate is a fair, simple form of the effect, not the final look: name its settings in the proof.
4. Write the one command under `three/scenes/synth_borg/tools/effect_prices*`. It renders one district on the kit with each effect off and on, and prints the GPU time difference of each: median and 95th percentile of 600 frames, with `load_1m`. Then the sum of the selected set against the budget of `frame-budget`, and the trade in numbers.
5. Run the command twice. Write `project/effect-prices/proof/PROOF.md`. Mail `PROOF READY effect-prices`. Then wait for mail from the lead.
