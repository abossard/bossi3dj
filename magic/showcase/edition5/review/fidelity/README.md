# Six scenes pushed further

The November 21 finish pass uses the previous edition as a picture baseline. The first review gave too much weight to recognizing the subject and running the controls. For the new review, each face has to hold at a 480-pixel tile long enough for the eye to find scale, surface detail and a motion it can follow. The alternate must earn its own place in a set.

[Watch the six comparisons with Goliath](../../../review/local/edition5/Six%20scenes%20with%20Goliath.mp4) · [Read the independent visual review](../instrument/REVIEW.md#six-redesigns-under-a-stricter-visual-review)

| Scene | First direction | The opposite proposed in review | What to watch |
|---|---|---|---|
| Disco Jungle, Cutting Room | A warm analog record macro | A cold radio desk with matte lacquer and a visible cue mark | Raise Opposite for the deck. Strip 2’s top knob cools the key. Follow the white mark past the pickup. |
| Dark Buildup, Black Quarry | A deep, wet working mine | A shallow, abandoned chalk cut with one path and long shadows | Follow the pale haul road around the excavation. The light and wheel stance on the road establish depth. |
| Reef Engine | A broad living reef under daylight | A single colony in a cobalt midnight crevice | Ride Opposite across the shelf. Watch which parts of the colony draw in first as the accent travels. |
| Spore Fleet | A migration over an open valley | One rain-dark seed case releasing a single wing | Establish the wide view. Move to the close study and hold long enough to see the wing clear the opening. |
| Gravity Loom | A powered textile mill | A nearly monochrome sheet and a single hung load | Start with the cloth feeding onto the roller. Hold SOLO on the opposite face and follow the fold into the weight. |
| Clockwork Eclipse | Exposed brass astronomical machinery | A cold shutter with one dropping counterweight | Raise Opposite to bring the shutter into the light. Watch the silver rim vanish behind the nearer blade. |

The old and revised frames use the same lens, clock and audio controls. [Cutting Room](HeliconiaCut.jpg) · [Record rotation](Record%20rotation.jpg) · [Warm and cold record light](Record%20lighting.jpg) · [Black Quarry](QuarryHall.jpg) · [Reef Engine](ReefEngine.jpg) · [Spore Fleet](SporeFleet.jpg) · [Gravity Loom](GravityLoom.jpg) · [Clockwork Eclipse](ClockworkEclipse.jpg)

The vinyl wipe now has clear holds at its two ends. The surface calculation uses explicit slopes for the bracts and a projected pixel footprint for the lacquer grooves. Five independent repeat renders at the same in-between fader position exercise the moving matte and both materials. [Matched-frame measurements](finish.json)

The first Magic rehearsal received an out-of-range volume reading. The long energy average suppressed the energy drive for eleven cues even while bass, kicks and playback continued. Edition V’s bridge now holds the last valid reading when an OSC audio sample falls outside 0–1. Valid silence still reaches the detector. [First rehearsal trace summary](First%20take%20audio%20fault.json)

The final 2:54 rehearsal passed all 29 cues. The recorder received 4,152 fresh frames out of 4,176 and the take contains zero black frames. The 36-second comparison uses six matching musical passages from two actual Magic takes. [Show acceptance](../instrument/acceptance.json) · [Matched cue times](film.json)

From the workspace root, `.venv/bin/python tools/orchard_fidelity_review.py` rebuilds the native comparison sheets using the last performance commit. `.venv/bin/python tools/orchard_fidelity_review.py --performance` pairs the actual Magic takes at matching times in *Goliath* and writes a local listening copy. [Player’s atlas](../instrument/index.html) · [Material rehearsal and controller map](../../INSTRUMENT.md)
