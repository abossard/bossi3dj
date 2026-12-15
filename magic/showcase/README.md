# Night Orchard

## Goal

Play an entire DJ set from one AKAI MIDImix. A listener at the back of the room should be able to see what the kick did, what the performer did, and when the track changed character. Faders shape a scene over a phrase. Buttons can fracture it on one kick, repeat an accent with the groove, and bring the unbroken picture back for the next vocal. The master fader always owns the final light level.

[Play Edition V from the seven-bank visual atlas](edition5/review/instrument/index.html) · [Instrument plan and show criteria](edition5/INSTRUMENT.md) · [Perform the Goliath eclipse](edition5/README.md#destroyer-passage--solar-eclipse)

## The plan

1. **Give each chapter a recognizable world.** Work in opposites: wet heliconia and cut lacquer, a flooded sluice and a fractured quarry, suspended metal and a forging press, open water and a jellyfish bloom. Review each at five positions on the Opposite fader. A good midpoint should be playable for a whole phrase.
2. **Make the surface playable by touch.** Keep the established eight fader strips. Put six distinct hits, a combined explosion and a clear button on the Mute row. Use the Rec Arm row for movement rate, beat sync, quantization, repeat, tap tempo and a held motion freeze. All actions get named Magic Globals so another controller can learn them.
3. **Give motion musical timing.** Use Magic's beat detector to drive travel and effect durations. Provide half, normal and double speed, an immediate or next-beat trigger, and a manual tap for loose intros. Changing rate should change velocity without teleporting the picture. A held button must have an intentional release.
4. **Rehearse it like an instrument.** Play one real 2026 crate track per chapter. Check hits, chords, quick repeats, silence, release, clear and master blackout. Read the pixels at the Syphon output and record a short performance with its audio. Verify the physical controller separately from simulated notes.
5. **Iterate one cue at a time.** After a set, note the track, chapter, control gesture and what looked wrong. Pick one new idea, keep the previous edition playable, capture the same musical phrase before and after, and decide what earns a spot. A visually impressive still is only half the decision; the movement into and out of it matters.

### Edition V · Outer Rim

Fly past an escorted capital ship, cross a glacier with a six-legged walker, follow a single freight crawler into a desert valley or align a station with an eclipse. The bottom knob on strip 1 brings a swimming mechanical cuttlefish into the flyby. Fader 5 pulls the camera wide enough to see the surrounding terrain. The five Outer Rim subjects have generative environments, focus and aperture. The seven banks include the twenty Synesthesia pairings and the original chapters. [Outer Rim performance guide](edition5/README.md) · [Watch the performances with music](edition5/review/comparisons.html)

### Edition IV · Space Opera

Twenty new scenes each have two authored faces and a playable middle. Start on **Twin Suns**. Press **Bank Right** or **Bank Left** to cycle the six banks. Fader 1 selects one of four scenes within the bank. Use the bottom stop, one third, two thirds and the top stop. Fader 2 plays the opposite. The bottom knob on strip 8 brings in the scene’s Synesthesia archive shader. Turn the bottom knob on strip 1 for **Structure**, then hit **Mute 7** for the beat-timed Supernova. The Bank Monitor tab names the selected scene. The first scene tab carries the finished program.

| Bank | Fader 1 down | One third | Two thirds | Fader 1 up |
|---|---|---|---|---|
| Space Opera | Twin Suns | Trench Run | Hyperdrive | Cloud City |
| Orbital Astronomy | Ring Shepherd | Solar Sail | Singularity | Magnetar |
| Alien Biology | Mycelium Relay | Reef Engine | Glass Hive | Spore Fleet |
| Orbital Machines | Asteroid Foundry | Gravity Loom | Ion Choir | Clockwork Eclipse |
| Material Collisions | Lava Ballet | Paper Comet | Velvet Radar | Porcelain Storm |
| Night Orchard | Disco Jungle | Dark Buildup | Peak | Release |

For twenty independent controls, use the Magic Globals named after each scene, such as **TwinSunsFader**, **ReefEngineFader** and **PorcelainStormFader**. A value from 0 to 1 sets that scene's opposite independently, even while the scene is off air. The authored value of −1 hands control to the shared Opposite fader. Unlink a learned input and reset to −1 to give it back. Bank Left and Right use MIDI notes 25 and 26 on channel 1. Holding a bank button selects once. The performance buttons keep their original functions.

[Play the five-bank rehearsal and jump to any scene](edition4/review/index.html) · [Read the scene and fader guide](edition4/README.md)

### Edition III rehearsal

The musical goal is to move from a room-scale silhouette into a close view where the material still holds up. In Disco Jungle, leave **Opposite** down and turn **Structure** (strip 1, bottom knob) clockwise from 58% to 92%. The red heliconia gives way to a sundew. A kick bends its blade and the tiny drops follow the hairs. In Peak, the same turn takes the teal and copper braid into a hollow lined with folded ivory fibres. Raise Opposite for the cutting lathe or the strike press. Centre Structure to return to the wide views.

In Dark Buildup, bass moves the shutter across the sluice gate. Turn Structure up to see a wooden stage relief catch the projected drawings. In Release, raise Opposite to pass below the waterline, then raise Structure to move into the overlapping moon jellies. Lower Opposite to surface again. Mute 7 still plays Supernova on every chapter.

[Compare the artist references with both editions](edition3/review/references/index.html) · [Play the set with the four tracks](review/local/edition3/Night%20Orchard%20with%20music.mp4) · [Play the four material studies with music](review/local/edition3/studies/Night%20Orchard%20with%20music.mp4)

For the Edition III comparisons run `make orchard-studio STUDIO=tools/orchard_studio.json` and open its loopback URL. Pause at a crossing or a glint, move Opposite, then edit the ISF. Both canvases share the playhead and stage finish. On the Aurelia comparison, set Opposite to 1 to bring the earlier underwater scene into view. The browser supplies repeatable impulses. The two music recordings above use Magic’s live analysis of the four tracks.

**What the reference comparison showed.** Fold’s clipped foreground strands, middle crossings and dark central opening come closest to the depth in *Chromos*. Its front strands are thicker and smoother. Drosera’s highlights stay with the bending hairs, though the drops are larger and more golden than the Biolapse footage. Relief’s lines turn across the front block and break in its shadow. The ISAM stage leaves more darkness between its lit edges. [Five artist comparisons](edition3/review/references/index.html) · [Four live frames](edition3/review/Live%20studies.jpg)

The final Aurelia take shows a continuous curled rim and clean water between the bells. Its even violet lip and bright organs still look more graphic than the aquarium footage. The show publishes at 1920×1080. Aurelia renders internally at 1280×720. In the 960×540, 24 fps Syphon recording, Drosera, Relief and Fold each supplied 288 fresh frames over 12 seconds. Aurelia supplied 177. All four routes returned to their opposing wide view with zero measured pixel difference at a held clock. [Frame and audio measurements](edition3/review/macro-motion.json) · [Routing measurements](edition3/review/macro-routing.json)

**Next ideas to audition**

- **One-bar recall.** Record a four-beat phrase of hand-played hits, then replay it while both hands ride colour and framing. At 128 BPM, a pair struck together must stay together, and an eighth-note answer must land 234 ms later. Clear must silence a scheduled hit even when the roll is held.
- **Buildup into peak.** Carry the sluice's amber floor reflection into the glowing billet as one continuous line. Audition an eight-bar approach with “Your Mind”, and land the first press stroke on the downbeat of “The Pull”.
- **An opposite for the explosion.** Pull fragments back into the still water on “Renaissance”. Keep the horizon visible through the gather. A separate experiment could send the impact across LED zones instead of across the whole screen.

These are future rehearsal candidates. The one-bar timing experiment and the sluice-to-press visual match came from independent Copilot CLI reviews with GPT-6.2 Sol and Claude Sonnet 5.5.

**What sets the visual bar.** The DJ picked the twisting metal braid and the sunset as the two pictures to build around. The next two cues are a single kick travelling through a wet heliconia and a descent from that sunset into a school of jellyfish. Judge both in motion at show size. A plant should carry weight after the kick ends. Underwater, it should be possible to tell which bell is close and where the surface lies, even on a quiet passage.

- **Follow a continuous form.** Andy Lomas and Max Cooper let the viewer follow a chromosome as it folds. Use that kind of legible movement as the benchmark for Torsion. [Watch *Chromos*](https://www.youtube.com/watch?v=oyxwoLHFv_U)
- **Give each organism its own movement.** In Maxime Causeret’s marine sequence, living forms develop and gather as the percussion finds a grid. Watch how the group changes while individual silhouettes stay readable. [Watch *Order From Chaos*](https://maxcooper.net/order-from-chaos)
- **Study the actual materials.** Watch a moon jelly contract while its fringe follows the current. Look at where beads cling to a sundew and how little light it takes to reveal their curvature. [Monterey Bay Aquarium’s Moon Jelly Cam](https://www.montereybayaquarium.org/cams-videos/live-cams/moon-jelly-cam) · [Biolapse’s *Terracotta Drosera*](https://vimeo.com/262848171)

[Open the earlier Edition II reference review.](edition2/review/references/index.html)

**Iteration log · 20 November 2026.** The first pass rebuilt the record, hall, quarry and peak. The second exposed the stylus and made the press pinch the ribbon halfway up the fader. The third added both button rows and a performance clock. The current pass gives the flower two coupled springs and takes the release below a moving waterline. The sunset matched the previous version byte-for-byte in six comparisons. [Eight looks](edition2/looks.jpg) · [Play the button solo on “The Pull”](review/local/Night%20Orchard%20II%20-%20Button%20Solo.mp4)

**Watch the revision.** The 12-second comparison plays the same “Stayin Alive” and “Renaissance” phrases on the previous and revised scenes, side by side. The 36-second performance is the actual Syphon program from Magic, with the four original track excerpts and the button score. [Side-by-side material and motion study](review/local/Night%20Orchard%20II%20-%20Motion%20Comparison.mp4) · [Music rehearsal](review/local/edition2/Night%20Orchard%20with%20music.mp4) · [Syphon capture without music](edition2/review/Night%20Orchard%20II.mp4)

## Open the instrument

A Magic 3 performance project for a disco/jungle opening, dark buildup, peak and release. The current project is **Night Orchard VI**. The Bank Monitor shows which of the eight banks is selected. Start on its first scene tab. The project publishes the finished 1920×1080 picture as `Night Orchard - Magic`. Stereo input comes from BlackHole 2ch.

[Open the offline scene and control handbook](edition6/handbook/index.html). Run `make orchard-handbook` to regenerate its embedded video excerpts.

**Edition VI adds Lantern Run.** From the opening Outer Rim bank, tap Bank Left once for the four pixel-art scenes. [Play guide and rehearsal](edition6/README.md)

Connect the MIDImix before launching Magic. If you plug it in later, use **Re-Scan MIDI Devices** in Input Sources. On this Mac, use the [MIDImix and BlackHole bridge project](edition6/Night%20Orchard%20VI%20MIDImix%20Audio%20Bridge.magic). For native audio, choose the [factory MIDImix project](edition6/Night%20Orchard%20VI%20MIDImix.magic) or [MIDI Learn project](edition6/Night%20Orchard%20VI.magic). The factory layout expects channel 1 on `MIDI Mix`. Each control starts at its authored setting until its first nonzero message, then follows the full range back to zero. Bring the master fader up before sending a hardware snapshot.

On this Mac, [Play Night Orchard.command](Play%20Night%20Orchard.command) opens the factory-mapped audio bridge edition and listens to BlackHole. Leave its Terminal window open for the set. It measures the five bands and volume in each stereo channel, plus brightness, and sends them over localhost to Magic. Magic runs the kick, snare, hat, beat, build, drop, breakdown and routing logic. Ctrl-C stops the bridge. The launcher uses this checkout’s Python venv and ffmpeg.

## Play the original Night Orchard bank

[Compare the eight stage looks](edition3/review/Edition%20comparison.jpg) or [inspect the four material studies](edition3/review/Macro%20studies.jpg). Fader 1 selects the chapter. Fader 2 plays the transition within it.

| Chapter fader | Opposite down | Opposite up | A gesture to try |
|---|---|---|---|
| CC 0–21 | **Heliconia** | **Cutting Room** | Let a kick bend the flower, then watch the tips and their dewdrops rebound. Ride Opposite to the turning record. Raise Shape for colder light and follow the cue mark beneath the pickup. |
| CC 22–63 | **Sluice Hall** | **Black Quarry** | Hold the wet threshold on a sustained bass note. Open the quarry with Opposite and follow the haul road past the pale exposed rock faces. |
| CC 64–105 | **Torsion** | **Strike Press** | Let the bass open the hanging braid. On the drop, push Opposite halfway so the jaws catch the ribbons. Complete the stroke to work the glowing billet. |
| CC 106–127 | **Tidal Glass** | **Night Bloom** | Hold the sunset through the vocal. On the quieter bridge, ease Opposite up through the waterline. Watch the near bell pass the distant swimmers under the light from the surface. |

**Chapter** cues one of four destinations. Two InputSelectors alternate under a native Mix, so a jump from the opener to release crossfades those two pictures directly. **FadeTime** sets 0.12–2.12 seconds. During a fade the router holds its two sources and queues the latest request. **Opposite** travels within a chapter, including all of the intermediate images. **MotionSpeed** integrates velocity into a shared clock, so changing speed does not jump to a different point in the movement. At zero speed you can still play the artwork with percussion. With **React** and **MotionSpeed** both at zero you can hold the composition.

**AutoDirector** takes chapter selection above the halfway point. It starts from your current chapter, listens through eight seconds of music, picks buildup or release on a bar line, and cues peak on a low-end drop. It holds the current chapter through silence. Pull AutoDirector below halfway for immediate control of the next destination. **Structure** gives the buildup, drop and breakdown detectors a separate say in the geometry, including during manual chapter selection.

## MIDImix strip card

The CC numbers in each cell are the AKAI factory assignments. Values use Magic's normalized 0–1 range. At their middle positions, Zoom, CenterX/Y, Rotation, Saturation and Contrast reproduce the authored framing and grade.

| Strip | Fader | Top knob | Middle knob | Bottom knob |
|---|---|---|---|---|
| 1 · Cue | Chapter · 19 | AutoDirector · 16 | FadeTime · 17 | Structure · 18 |
| 2 · Drawing | Opposite · 23 | Shape · 20 | Detail · 21 | MotionSwing · 22 |
| 3 · Transients | React · 27 | BassGain · 24 | KickGain · 25 | SnareGain · 26 |
| 4 · Motion | MotionSpeed · 31 | HatGain · 28 | EnergyGain · 29 | WidthGain · 30 |
| 5 · Framing | Zoom · 49 | CenterX · 46 | CenterY · 47 | Rotation · 48 |
| 6 · Zone | ZoneMix · 53 | ZonePosition · 50 | ZoneWidth · 51 | ZoneAngle · 52 |
| 7 · Colour | Saturation · 57 | BodyHue · 54 | AccentHue · 55 | ZoneHue · 56 |
| 8 · Finish | Contrast · 61 | ZoneSoftness · 58 | ZoneShape · 59 | InkLift · 60 |
| Master | MasterLight · 62 | | | |

BodyHue and AccentHue turn the two authored colour families around the colour wheel. ZoneHue chooses a third ink. Raise ZoneMix to print it through a slit, rotate the slit with ZoneAngle, slide it with ZonePosition, or turn ZoneShape up to close it into an iris. Detail controls the linework, Shape alters the large forms, and InkLift lifts the dark ink toward violet. MotionSwing adds a small kick-driven change in velocity. MasterLight is last in the chain and reaches full black.

## Play the buttons

Use the two rows without holding Solo. The top row fires on the press. The lower row changes how the clock and the gestures play. Notes below are the factory MIDI assignments on channel 1. [Akai user guide](https://cdn.inmusicbrands.com/akai/attachments/MIDIMIX/MIDImix-UserGuide-v1.0.pdf) · [Measured MIDI protocol](https://multeemedia.ca/voicemeeter/2022/%28Unofficial%29%20Communications%20Protocol%20for%20Akai%20MidiMix%20Controller.pdf)

The connected physical MIDImix returned its current preset on request. All sixteen button assignments matched this table. In an off-air replay of four 36-second tracks, the instrument's estimated tempo was within 0.6 BPM of the independent onset grid on three tracks. “The Pull” ran about 2.1 BPM fast over seconds 24–30. Use Tap Tempo when the detected groove feels off. [Hardware readback](edition2/review/controller.json) · [Clock replay](edition2/review/clock-model.json)

| Strip | Mute row | Rec Arm row |
|---|---|---|
| 1 | **Blast** · note 1. A refractive shock front tears outward through the picture. | **Half speed** · note 3. |
| 2 | **Shards** · 4. The picture breaks into prism facets. | **Normal speed** · 6. |
| 3 | **Echo** · 7. Three stepped zoom exposures stretch the image into depth. | **Double speed** · 9. |
| 4 | **Iris** · 10. Six blades fold the source around the aperture. | **Sync / free** · 12. Toggles whether movement follows the beat. |
| 5 | **Orbit** · 13. Twists the source around the frame center. | **Quantize** · 15. Toggles immediate hits or the next whole beat. |
| 6 | **Flare** · 16. A narrow travelling slit relights edges. | **Roll** · 18. Hold to repeat the last hit every half beat. |
| 7 | **Supernova** · 19. Blast, fracture, light and echo land in sequence. | **Tap tempo** · 21. Tap at least twice to override the detector for eight seconds. |
| 8 | **Clear** · 22. Cancels the current hit, compound tails and waiting hits. | **Freeze** · 24. Hold to stop scene travel. Release to continue from the held position. |

Beat sync starts on, quantization starts off, and the fallback clock starts at 120 BPM. During a track, Magic follows its estimated period and gently corrects phase. Through silence, the clock retains the last usable period. Fader 4 scales travel continuously in either mode. The three rate buttons affect travel only; a one-beat hit keeps its musical duration. The **Performance Monitor** tab shows the active tempo, sync, quantize, tap override, roll, freeze and six effect envelopes.

Try this on “The Pull.” Select Peak, park Opposite halfway and leave the master up. Press **Blast** on a kick, add **Shards** on a snare, then hold **Roll** briefly. Release the roll, hit **Supernova** on the drop, and hit **Clear** for the first exposed vocal. Fader 2 still closes the press while the hit plays.

## What Magic hears

Magic measures five frequency bands in both channels. The shared analysis bank separates a kick from sustained bass, a snare from paired midrange onsets, and hats from high-frequency onsets. A bank of 24 resonators and a beat clock track dance tempos from 90 to 180 BPM. A clock pulse supplements the kick only as confidence rises. The energy control compares current loudness with the track's own 45-second average. Width measures left/right band-level differences in the mids and highs relative to the sub. The build detector listens for receding sub and rising brightness or hit density. The drop detector listens for returning bass.

The **Soundcheck** scene contains native Magic meters for input, the six drawing signals and the three structure signals. Preview that tab to check the feed while the main scene stays on air. To rebind a control, use MIDI/OSC Learn on its Global. [Magic User's Guide](https://magicmusicvisuals.com/downloads/Magic_UsersGuide.html)

## Sources and rebuilding

The second edition studies reflected strip lights on curved lacquer, occlusion between bent sheets, and raking light on mineral faces. The local Synesthesia shaders `glassblower.txt`, `moltenmetal.txt`, `TwistyColoredBars.fs` and `Coil.fs` informed those studies. A Copilot CLI critique flagged the overhead record, disconnected light sources and identical repeated blades. The new shaders use a low camera, a supported stylus and a press that visibly closes on the material. [Original edition II shaders](edition2/shaders/)

The design references were how the ISAM team composed for viewing angles and depth, how ART+COM and Selux made movement part of the light source, and how Richard Serra used changes of curvature to shape a visitor's sightline. The narrow groove reflections draw on the directional roughness described in PBRT. [ISAM production interview](https://derivative.ca/community-post/visualizing-amon-tobins-isam-v-squared-team/60785) · [Manta Rhei](https://artcom.de/en/?project=manta-rhei) · [The Matter of Time](https://www.guggenheim-bilbao.eus/en/the-collection/works/the-matter-of-time) · [PBRT on roughness](https://www.pbr-book.org/4ed/Reflection_Models/Roughness_Using_Microfacet_Theory)

All five ISFs in [shaders](shaders/) are original. The starter and buildup draw on the layering, record grooves and receding ribs studied in `junglenightcutout.txt`, `redvinylspin2.txt` and `hextunnel.txt` under `synesthesia-visuals/swift-vj/Shaders/glsl/`. The peak and release draw on angular segmentation, face tint, depth by occlusion and luminous curves studied in `BetterBitWheel.fs`, `TwistyColoredBars.fs`, `Linescape.fs` and `Wisps.fs` under `synesthesia-visuals/magic/Layers/`. Copilot's creative critique informed the sun/spindle and sun/bell matches and the choice to localize percussion accents. The Magic graph builds on the mmv-skills VJ Toolbox router and this repository's EDM analysis bank.

Magic stores absolute paths to the ISFs. After moving the checkout, regenerate the projects from its root. A custom device name and a local audio file are also supported.

```sh
python3 magic/night_orchard.py --edition 2
python3 magic/night_orchard.py --edition 2 --midimix
python3 magic/night_orchard.py --edition 2 --midimix --bridge
python3 magic/night_orchard.py --midimix "My MIDI Port" --device "My Audio Interface" -o /tmp/my-show.magic
python3 magic/night_orchard.py --audio "/path/to/song.wav" -o /tmp/song-rehearsal.magic
```

For a file rehearsal, open the generated project and press Shift–Cmd–Space to play or pause. If playback shows Playing but stays at 0:00, open the small **▼** menu beside the speaker in **Input Sources** and choose **Restart Output Device**. For live input, play a track into BlackHole and watch **INPUT** in the native project's **Soundcheck** scene. If the meter stays dark, launch [Play Night Orchard.command](Play%20Night%20Orchard.command) to use the verified audio bridge.

## Rehearsing with the 2026 crates

The rehearsal uses four local excerpts. Each row pairs one passage with both ends of its Opposite fader.

| Chapter | Track | Excerpt starts |
|---|---|---|
| Disco Jungle | Richard Grey ft Lissat & Kamafro — Stayin Alive (Afro Disco Mix) | 1:12 |
| Dark Buildup | Adam Beyer & Bart Skils — Your Mind (Massano & Doriann Remix) | 1:40 |
| Peak | Alex Stein — The Pull | 1:52 |
| Release | Maxim Lany — Renaissance | 1:12 |

To repeat the bridge rehearsal, use separate terminals from the repository root. The generated test project has its own Syphon name and uses localhost UDP 19346 for input and 19347 for measurement. The normal show publishes only the program picture.

```sh
python3 magic/night_orchard.py --edition 2 --probe --bridge -o /tmp/night-orchard-rehearsal.magic
open -a /Applications/Magic.app /tmp/night-orchard-rehearsal.magic
.venv/bin/python tools/orchard_audio_input.py --port 19346
```

```sh
.venv/bin/python tools/showcase_rehearsal.py live --out /tmp/night-orchard-capture
.venv/bin/python tools/showcase_rehearsal.py record --play-buttons --out /tmp/night-orchard-capture --local-audio magic/showcase/review/local/edition2
```

The first run compares the eight fixed-clock images during silence and music. The second records the moving program and its matching audio. Each recording segment crosses the Opposite fader halfway through. Stop the bridge after the run.

## What the second-edition rehearsal measured

The four-song Syphon recording is 36 seconds at 24 fps. All eight looks responded to music with travel held still. On “Stayin Alive,” Magic reported a signed tip displacement from −0.22 to 1.00 and a stem displacement from −0.01 to 0.88 in the opener. In a separate isolated-kick test, the tip peaked about an eighth of a second after the stem. The camera stayed still and the spring motion settled close to rest within 1.5 seconds. [Live Syphon readings](edition2/review/live.json) · [Motion comparison readings](edition2/review/materials.json)

The live button rehearsal passed 20 checks. It measured each of the six effects in Syphon, simultaneous hits, Clear, tap tempo at 120 and 150 BPM, all three travel rates, freeze and release, quantization, half-beat rolls, and Supernova's four stages. These repeated checks use the dedicated OSC rehearsal inputs. The factory project binds the same gesture Globals to MIDI notes. [Button measurements](edition2/review/buttons.json)

During the hands-on soundcheck on 20 November 2026, the performer pressed and released **Mute 7** on the physical MIDImix and confirmed that Supernova worked.

## First-edition rehearsal

[Watch the 36-second rehearsal with the songs](review/local/Night%20Orchard%20with%20music.mp4) or [open the silent Syphon capture](review/Night%20Orchard.mp4). The music copy stays in the local checkout. [Eight endpoint frames](review/contact-sheet.jpg)

All eight looks changed between silence and music with their travel clock held still. The average RGB change ranged from 2.30/255 on Tidal Glass to 20.39/255 on Strike Press. The moving preview was captured from a 1920×1080 program and encoded at 960×540. Its longest held image within a chapter was 83 ms. The recording tool uses PortAudio to match the excerpts to the device playback clock. [Music measurements](review/live.json) · [Recording measurements](review/motion.json)

A virtual CoreMIDI source exercised all 33 factory CCs, including returns to zero. MasterLight at zero produced a black Syphon frame and restoring it brought the image back. In a separate live check with the physical AKAI MIDImix, **Re-Scan MIDI Devices** picked up the hot-plugged controller. Moving fader 2 sent channel 1 CC 23 through its full range. Magic reported 0–1 on `CCOpposite`, `Opposite` and `FaceMix`, the value that reaches the shader. [Full virtual map check](review/midi.json)

During the first rehearsal, Magic's file playback clock stayed at 0:00. After **Restart Output Device**, the live BlackHole feed measured 0.443 left and 0.446 right RMS during music, while Magic's native input readings stayed at their silence baseline. The launcher uses the verified BlackHole bridge. A repeat of “Stayin Alive” through the bridge drove `KickDrive` to 0.935 and `HatDrive` to 0.927 in Magic.

Percussion responds while the tempo clock acquires a new track. At the end of the four short excerpts, the clock read 117.6, 129.9, 130.4 and 129.5 BPM. On the transition into the 123 BPM release it briefly held the previous tempo. A separate 36-second pass of Renaissance measured 123.0 BPM independently and 122.95 BPM in Magic over seconds 24–30. [Release tempo check](review/release-tempo.json)
