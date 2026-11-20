# Night Orchard

A Magic 3 performance project for a disco/jungle opening, dark buildup, peak and release. Start on the **Night Orchard** tab. The project publishes its finished 1920×1080 picture as `Night Orchard - Magic`. Stereo input comes from the left and right channels of BlackHole 2ch.

Connect the MIDImix before launching Magic. If you plug it in later, use **Re-Scan MIDI Devices** in Input Sources. Open [Night Orchard MIDImix.magic](Night%20Orchard%20MIDImix.magic) for the AKAI factory CC layout, channel 1, device name `MIDI Mix`. Open [Night Orchard.magic](Night%20Orchard.magic) for the same show with 33 named controls ready for MIDI Learn. In that edition, learn the names in the table below. In the factory edition, remap the corresponding `CC` names if needed. Every strip starts at the authored setting in the factory edition until it receives its first nonzero value, then follows the full physical range back to zero. Bring the master fader up before sending a hardware snapshot.

On this Mac, [Play Night Orchard.command](Play%20Night%20Orchard.command) opens the factory-mapped audio bridge edition and listens to BlackHole. Leave its Terminal window open for the set. It measures the five bands and volume in each stereo channel, plus brightness, and sends them over localhost to Magic. Magic runs the kick, snare, hat, beat, build, drop, breakdown and routing logic. Ctrl-C stops the bridge. The launcher uses this checkout’s Python venv and ffmpeg.

## Play the set

| Chapter fader | Opposite down | Opposite up | A gesture to try |
|---|---|---|---|
| CC 0–21 | **Palm House** | **Lacquer Club** | Start on the layered fronds. As the disco groove settles, ride Opposite and keep your eye on the sun as it becomes the spindle. Bring up HatGain for foil glints. |
| CC 22–63 | **Sluice Hall** | **Fault Choir** | Let bass lift the floodgate. Pull MotionSpeed down as concrete gives way to rock, then bring up KickGain to heat the exposed fissure. |
| CC 64–105 | **Corona Engine** | **Strike Press** | The bass opens the turbine vanes. Push Opposite through the first downbeat to close the steel teeth around the seam. |
| CC 106–127 | **Tidal Glass** | **Night Bloom** | Ease off the transient gains for the horizon. Open the jellyfish bell during the vocal or a quieter bridge, then bring up WidthGain to spread the group. |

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

## What Magic hears

Magic measures five frequency bands in both channels. The shared analysis bank separates a kick from sustained bass, a snare from paired midrange onsets, and hats from high-frequency onsets. A bank of 24 resonators and a beat clock track dance tempos from 90 to 180 BPM. A clock pulse supplements the kick only as confidence rises. The energy control compares current loudness with the track's own 45-second average. Width measures left/right band-level differences in the mids and highs relative to the sub. The build detector listens for receding sub and rising brightness or hit density. The drop detector listens for returning bass.

The **Soundcheck** scene contains native Magic meters for input, the six drawing signals and the three structure signals. Preview that tab to check the feed while the main scene stays on air. To rebind a control, use MIDI/OSC Learn on its Global. [Magic User's Guide](https://magicmusicvisuals.com/downloads/Magic_UsersGuide.html)

## Sources and rebuilding

All five ISFs in [shaders](shaders/) are original. The starter and buildup draw on the layering, record grooves and receding ribs studied in `junglenightcutout.txt`, `redvinylspin2.txt` and `hextunnel.txt` under `synesthesia-visuals/swift-vj/Shaders/glsl/`. The peak and release draw on angular segmentation, face tint, depth by occlusion and luminous curves studied in `BetterBitWheel.fs`, `TwistyColoredBars.fs`, `Linescape.fs` and `Wisps.fs` under `synesthesia-visuals/magic/Layers/`. Copilot's creative critique informed the sun/spindle and sun/bell matches and the choice to localize percussion accents. The Magic graph builds on the mmv-skills VJ Toolbox router and this repository's EDM analysis bank.

Magic stores absolute paths to the ISFs. After moving the checkout, regenerate the projects from its root. A custom device name and a local audio file are also supported.

```sh
python3 magic/night_orchard.py
python3 magic/night_orchard.py --midimix
python3 magic/night_orchard.py --midimix --bridge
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
python3 magic/night_orchard.py --probe --bridge -o /tmp/night-orchard-rehearsal.magic
open -a /Applications/Magic.app /tmp/night-orchard-rehearsal.magic
.venv/bin/python tools/orchard_audio_input.py --port 19346
```

```sh
.venv/bin/python tools/showcase_rehearsal.py live --out /tmp/night-orchard-capture
.venv/bin/python tools/showcase_rehearsal.py record --out /tmp/night-orchard-capture --local-audio magic/showcase/review/local
```

The first run compares the eight fixed-clock images during silence and music. The second records the moving program and its matching audio. Each recording segment crosses the Opposite fader halfway through. Stop the bridge after the run.

## Observed on this Mac

[Watch the 36-second rehearsal with the songs](review/local/Night%20Orchard%20with%20music.mp4) or [open the silent Syphon capture](review/Night%20Orchard.mp4). The music copy stays in the local checkout. [Eight endpoint frames](review/contact-sheet.jpg)

All eight looks changed between silence and music with their travel clock held still. The average RGB change ranged from 2.30/255 on Tidal Glass to 20.39/255 on Strike Press. The moving preview was captured from a 1920×1080 program and encoded at 960×540. Its longest held image within a chapter was 83 ms. The recording tool uses PortAudio to match the excerpts to the device playback clock. [Music measurements](review/live.json) · [Recording measurements](review/motion.json)

A virtual CoreMIDI source exercised all 33 factory CCs, including returns to zero. MasterLight at zero produced a black Syphon frame and restoring it brought the image back. In a separate live check with the physical AKAI MIDImix, **Re-Scan MIDI Devices** picked up the hot-plugged controller. Moving fader 2 sent channel 1 CC 23 through its full range. Magic reported 0–1 on `CCOpposite`, `Opposite` and `FaceMix`, the value that reaches the shader. [Full virtual map check](review/midi.json)

During the first rehearsal, Magic's file playback clock stayed at 0:00. After **Restart Output Device**, the live BlackHole feed measured 0.443 left and 0.446 right RMS during music, while Magic's native input readings stayed at their silence baseline. The launcher uses the verified BlackHole bridge. A repeat of “Stayin Alive” through the bridge drove `KickDrive` to 0.935 and `HatDrive` to 0.927 in Magic.

Percussion responds while the tempo clock acquires a new track. At the end of the four short excerpts, the clock read 117.6, 129.9, 130.4 and 129.5 BPM. On the transition into the 123 BPM release it briefly held the previous tempo. A separate 36-second pass of Renaissance measured 123.0 BPM independently and 122.95 BPM in Magic over seconds 24–30. [Release tempo check](review/release-tempo.json)
