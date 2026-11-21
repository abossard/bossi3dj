"""The performer-facing Edition VI controls, in MIDImix surface order."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))

import night_orchard as show
import orchard_instrument as instrument


# Title, playing instruction and the conditions that matter on stage.
SURFACE_COPY = {
    "Chapter": ("Choose scene", "Select one of the four scenes in the current bank. The bottom, one-third, two-thirds and top positions land on scenes 1–4.",
                "Use with Auto Director below halfway. A move during a crossfade takes effect after the current fade finishes."),
    "AutoDirector": ("Auto Director", "Turn past halfway to let musical phrases choose the scene. A drop calls scene 3. A build or break can call scene 2 or 4 at a bar boundary.",
                     "It stays within the selected bank and holds its choice through silence. Turn down to return control to the Chapter fader."),
    "FadeTime": ("Scene fade time", "Set the time for a change of scene or bank, from 0.12 to 2.12 seconds.",
                 "Change Chapter or bank to see the fade. Opposite has its own smoothing."),
    "Structure": ("Structure and studies", "Change the scene’s construction and how far a build, drop or break pushes its Shape.",
                  "In Night Orchard, 58–92% brings in Drosera, Relief or Fold on face A, or Aurelia on Release face B. In Destroyer Passage, 70–96% brings in Bathyal Engine. StudyFader and EncounterFader can take over those mixes."),
    "Opposite": ("Opposite face", "Move from the first face of a scene to its opposing image. Pause midway to play the transition.",
                 "Each of the 24 space and cinema scenes can have its own fader. A scene fader set to −1 follows this strip. Bathyal Engine, Night Orchard and Lantern Run follow the strip directly."),
    "Shape": ("Shape", "Reshape the main form. In Lantern Fair this changes the wheel radius. In Cutting Room it changes the light on the record.",
              "The shape sent to the scene can also shift with a build, drop or break, according to React and Structure."),
    "Detail": ("Detail", "Change the scene’s fine detail. In Lantern Run, raising it adds small airborne sprites.",
               "The artwork determines which details change. Zoom still controls camera framing."),
    "MotionSwing": ("Motion swing", "Vary travel speed within each beat. Raise it for a stronger surge and ease.",
                    "In free-running mode the kick drives the surge. The Motion Speed fader sets the underlying speed."),
    "React": ("Audio response", "Scale the six musical signals sent to the artwork and the phrase contribution to Shape.",
              "At zero, automatic travel and manual gestures still work. The audio analyser, tempo detection and Auto Director operate independently."),
    "BassGain": ("Bass response", "Scale the mix of bass and sub-bass sent to the selected scene.",
                 "React and a live low-frequency signal are required. This sets visual response after audio analysis."),
    "KickGain": ("Kick response", "Scale the kick attack and the supporting pulse from a confident beat lock.",
                 "Look for the stem bending in Disco Jungle or the floor fixtures catching the kick in Lantern Run. React controls the overall response."),
    "SnareGain": ("Snare response", "Scale the midrange onset that the artwork receives as a snare accent.",
                  "Requires React and a transient in the track. In Lantern Run, look at the airborne sprites."),
    "MotionSpeed": ("Motion speed", "Set how quickly the scene travels. At the bottom the travel clock stops. The upper half gives progressively more speed.",
                    "Half, Normal and Double Rate multiply this speed. Beat Sync sets the clock source. Tap Tempo sets the beat interval."),
    "HatGain": ("Hi-hat response", "Scale the visual response to short high-frequency attacks and sustained high-frequency energy.",
                "React sets the overall strength. Look for small paper, leaf or foil movements in the Lantern Run scenes."),
    "EnergyGain": ("Musical energy response", "Scale the broader musical energy envelope sent to the artwork.",
                   "Use sustained and quieter passages to hear the difference in the source. The resulting motion or light depends on the scene."),
    "WidthGain": ("Stereo width response", "Scale how much measured left–right difference in the music reaches the artwork.",
                  "Try a stereo passage with React up. In Lantern Run it affects the width of the local light pool. Zoom controls the camera."),
    "Zoom": ("Camera zoom", "Pull down to see more of the world. Push up to bring the subject closer.",
             "The camera is applied inside the scene. Centre X and Y frame the subject within that view."),
    "CenterX": ("Camera centre X", "Pan the framing horizontally. Halfway centres the view.",
                "Available in Lantern Run as well as the cinema and space scenes."),
    "CenterY": ("Camera centre Y", "Pan the framing vertically. Halfway centres the view.",
                "Useful for following a foreground subject as you move Zoom."),
    "Rotation": ("Camera roll", "Roll the camera around its viewing axis. Halfway gives a level horizon.",
                 "Lantern Run keeps its pixel-art horizon level and uses Zoom, Centre X and Centre Y for framing."),
    "ZoneMix": ("Colour zone mix", "Fade a separately coloured area onto the picture. Pull fully down to use the three knobs on this strip for optics.",
                "On the factory mapping, below 1.5% the knobs set Focus Plane, Aperture and Laser Level. Raising Zone Mix keeps the last lens settings."),
    "ZonePosition": ("Zone position / focus", "With the zone open, move its centre along the selected angle. With the fader fully down, rack focus from the background toward the foreground.",
                     "The focus shift is visible in the depth-rendered Outer Rim scenes with Aperture open."),
    "ZoneWidth": ("Zone width / aperture", "With the zone open, change its width or radius. With the fader fully down, open the lens aperture for stronger defocus.",
                  "Outer Rim has depth-aware focus. Other non-pixel scenes have a subtler edge-softening response to Aperture."),
    "ZoneAngle": ("Zone angle / laser level", "With the zone open, turn the colour band or its centre’s travel axis. With the fader fully down, set the scene’s laser level.",
                  "Destroyer Passage, Echo Sounding and Dune Freight use Laser Level. Centre a circular zone to see why its angle has little effect there."),
    "Saturation": ("Colour saturation", "Move from grayscale at the bottom through the original colour at halfway to stronger colour at the top.",
                   "Grades the whole program after the zone tint."),
    "BodyHue": ("Body hue", "Rotate the main palette. In Lantern Run this changes the sky and scenery.",
                "The artwork assigns the main and accent colours separately. At zero the authored hue is preserved."),
    "AccentHue": ("Accent hue", "Rotate the accent palette. In Lantern Run this changes the colour of the flame.",
                  "Use Body Hue for the surrounding scenery. Which highlights receive the accent depends on the artwork."),
    "ZoneHue": ("Zone hue", "Choose the colour printed inside the selected zone. Bright highlights keep some of their original luminance.",
                "Raise Zone Mix and Saturation to make the selected colour visible."),
    "Contrast": ("Output contrast", "Reduce or increase contrast around the stage’s dark midtones. Halfway preserves the authored contrast.",
                 "Grades the whole program, including Lantern Run."),
    "ZoneSoftness": ("Zone edge softness", "Feather the border between the zone tint and the surrounding image.",
                     "Raise Zone Mix and choose a contrasting Zone Hue to see the edge."),
    "ZoneShape": ("Zone shape", "Morph the zone from a band to a round spot.",
                  "Zone Width sets its size. Zone Position and Angle place it in the picture."),
    "InkLift": ("Archive / science view / ink lift", "In the five space banks, mix the scene with its credited archive shader. In Outer Rim, bring up the subject’s science view. In Night Orchard, lift the dark ink.",
                "Lantern Run uses the separate SpaceInkLift Global for its black level. On the factory mapping ArchiveMix follows this knob."),
    "MasterLight": ("Master light", "Fade the final picture to black or return it to full output.",
                    "Covers all banks. The clocks, router and sound analysis keep running during a blackout."),
}

PIXEL_EFFECT = "The full Lantern Run picture bypasses this stage effect to keep the pixel grid intact."
BUTTON_COPY = {
    "HitBlast": ("Blast / courier jump", "Send a short refraction wave across the stage. In Lantern Run, launch the courier on the button press.",
                 "A jump lasts 0.70 seconds and can launch again after landing. Quantize and Roll apply to the stage hit. The courier takes off immediately, even with Quantize on."),
    "HitShards": ("Shards", "Break the image into briefly displaced facets.", PIXEL_EFFECT),
    "HitEcho": ("Echo", "Layer successively enlarged copies of the picture for a short visual echo.", PIXEL_EFFECT),
    "HitIris": ("Iris", "Close and reopen the stage’s six-blade aperture as a timed hit.", PIXEL_EFFECT),
    "HitOrbit": ("Orbit", "Twist the image around its centre, then let it unwind.", PIXEL_EFFECT),
    "HitFlare": ("Flare", "Sweep a bright slit across the scene and boost the beam in laser-equipped scenes.", PIXEL_EFFECT),
    "HitSupernova": ("Supernova / lantern burst", "Play a sequence of Blast, Shards, Flare and Echo. In Lantern Run, light the courier’s lantern instead.",
                     "The sequence lasts 2½ beats. With Quantize on, the burst waits for the beat."),
    "ClearHits": ("Clear effects", "Clear the active hit envelopes, pending quantized hits and the current roll.",
                  "If Roll is held, release it to arm the next roll. A courier already in the air completes the jump."),
    "HalfRate": ("Half speed", "Latch travel to half the current fader speed.",
                 "Tempo, effect durations and the spacing of roll repeats still use the instrument beat."),
    "NormalRate": ("Normal speed", "Return travel to the speed set by the Motion Speed fader.",
                   "This restores the multiplier to 1×. Beat Sync and the instrument tempo keep their current settings."),
    "DoubleRate": ("Double speed", "Latch travel to twice the current fader speed.",
                   "Use for a faster passage at the same musical tempo. A stopped travel fader stays stopped."),
    "ToggleBeatSync": ("Beat sync / free travel", "Toggle travel between musical beats and elapsed seconds. The show starts in beat-sync mode.",
                       "The instrument beat continues in either mode for roll, hit timing and quantization."),
    "ToggleQuantize": ("Quantize hits", "Toggle whether stage hits start immediately or wait for the next instrument beat.",
                       "The show starts with immediate hits. The Lantern Run jump always responds to the button edge."),
    "HoldRoll": ("Roll last hit", "Hold to repeat the last selected effect every half beat. Release to end the roll.",
                 "Blast is the initial voice. In Lantern Run a rolled Supernova can repeat the lantern burst. Repeated stage hits do not launch jumps."),
    "TapTempo": ("Tap tempo", "Tap twice, 0.28–1 second apart, to set the instrument beat. Further taps update it and align the beat to your press.",
                 "Tap tempo takes priority for eight seconds. A confident audio lock can then take over. The music playback speed stays unchanged."),
    "HoldFreeze": ("Hold travel", "Hold to stop the travel clock. Release to continue from the held position.",
                   "Also holds the courier in midair and pauses the Disco Jungle stem spring. Audio accents, beat timing and scene fades can continue."),
}

NAMED_COPY = {
    "PracticalGlow": ("Practical glow", "Set the optical bloom around bright scene lights.",
                      "Look around a bright lamp or engine. The Lantern Run bank bypasses this finish."),
    "ChromaticAberration": ("Chromatic aberration", "Separate red and blue slightly toward the edges while keeping the centre registered.",
                            "Look at a bright off-centre edge. Lantern Run bypasses this finish."),
    "FocusPlane": ("Focus plane", "Move the sharp plane from distant scenery to the foreground.",
                   "Outer Rim has depth-rendered focus, including Bathyal Engine. Open Aperture to see the rack. Factory shortcut is strip 6’s top knob with Zone Mix down."),
    "Aperture": ("Aperture", "Open the lens to increase blur away from the focus plane. Zero gives the sharpest depth pass.",
                 "Outer Rim has depth-rendered blur. Other non-pixel banks use it for subtle edge softness. Factory shortcut is strip 6’s middle knob with Zone Mix down."),
    "LaserLevel": ("Laser level", "Set the base intensity of the scene’s beams. Blast and Flare can add a short accent.",
                   "Used by Destroyer Passage, Echo Sounding and Dune Freight. Factory shortcut is strip 6’s bottom knob with Zone Mix down."),
    "MaterialDepth": ("SOLO material strength", "Set how much material pressure a sustained SOLO press can build and release.",
                      "Try a long hold on Solar Sail, then release to see the membrane respond. Destroyer totality and the courier’s lantern use separate gestures."),
    "StudyFader": ("Night Orchard study mix", "At 0–1, fade directly into the chapter’s Drosera, Relief, Fold or Aurelia study.",
                   "Set the Magic Global back to −1 to let Structure and Opposite place the study. The override applies to the four Night Orchard chapters."),
    "EncounterFader": ("Bathyal encounter mix", "At 0–1, fade Destroyer Passage into Bathyal Engine. At full level the cuttlefish fills the scene.",
                       "Set the Magic Global back to −1 to follow Structure. While the animal is fully selected, SOLO plays its material response."),
    "EclipsePhase": ("Destroyer eclipse phase", "Move the moon through approach at 0, totality at 0.5 and full sunlight at 1.",
                     "Set the Magic Global back to −1 for the natural orbit. A fresh SOLO press can hold totality and then play egress independently of travel speed."),
    "WorldSeed": ("World seed", "Choose a different arrangement of Outer Rim scenery while retaining the current scene’s subject.",
                  "The seed is repeatable at the same world time. Dune Freight retains its crawler and route while the landscape details change."),
    "ArchiveMix": ("Archive / science mix", "In the five space banks, blend from the original scene through a mixed treatment to the full archive source. In Outer Rim, reveal the science view.",
                   "Follows InkLift on the factory project. Assign this Global separately to control the mix independently of Night Orchard’s black level."),
    "SpaceInkLift": ("Space and Lantern black level", "Lift shadow detail with a slight coloured tint across Outer Rim, the five space banks and Lantern Run.",
                     "Night Orchard has its own ink lift on strip 8. Master Light still sets final output."),
}

SCENE_FACES = {
    "Destroyer Passage": ("the capital ship above the planetary limb", "its engine view"),
    "Echo Sounding": ("the survey walker on the ice", "the exposed vent"),
    "Dune Freight": ("the wide view of the freight crawler", "a closer tracking view of the cab and running gear"),
    "Occultation Station": ("the stellar approach", "the annular eclipse"),
    "Twin Suns": ("the binary-sun dunes", "the buried droid bazaar"),
    "Trench Run": ("the station trench", "the living canyon"),
    "Hyperdrive": ("the jumping cockpit", "the star archive"),
    "Cloud City": ("the gas refinery", "the inverted storm city"),
    "Ring Shepherd": ("the ringed orbit", "the crater flyby"),
    "Solar Sail": ("the gold membrane", "the drydock kite"),
    "Singularity": ("the accretion disk", "the four images of the Einstein Cross"),
    "Magnetar": ("the iron corona", "the reversed field"),
    "Mycelium Relay": ("the ghost veins", "the ember truffles"),
    "Reef Engine": ("the daylight reef shelf", "a colony in a dark blue crevice"),
    "Glass Hive": ("the amber vault", "the ice nursery"),
    "Spore Fleet": ("the airborne seed migration", "the opening seed capsule"),
    "Asteroid Foundry": ("the slag crucible", "the orbital saw"),
    "Gravity Loom": ("the powered textile mill", "the tensioned sheet with a hanging weight"),
    "Ion Choir": ("the brass pipe ranks", "the opposing electrodes"),
    "Clockwork Eclipse": ("the brass gear train", "the cold shutter and its counterweight"),
    "Lava Ballet": ("the basalt delta", "the organza folds"),
    "Paper Comet": ("the engraved atlas", "the comet’s cinder tail"),
    "Velvet Radar": ("the jacquard curtain", "the phosphor radar sweep"),
    "Porcelain Storm": ("the willow-pattern bowl", "the storm of separated shards"),
}


def inventory():
    """Return fresh handbook rows. IDs are the production Magic Global names."""
    rows = []

    def add(name, group, mapping, copy):
        title, description, context = copy
        rows.append(dict(id=name, title=title, group=group, mapping=mapping,
                         description=description, context=context))

    cc_by_name = {name: cc for name, _, cc in show.SURFACE}
    strip_groups = ("Router", "Scene", "Audio response", "Travel and audio",
                    "Camera", "Colour zone and optics", "Palette", "Stage finish")
    positions = ("fader", "top knob", "middle knob", "bottom knob")
    for number, (strip, group) in enumerate(zip(show.STRIPS, strip_groups, strict=True), 1):
        for (name, _), position in zip(strip, positions, strict=True):
            add(name, f"Strip {number} · {group}",
                f"Strip {number} {position} · CC {cc_by_name[name]} · channel 1", SURFACE_COPY[name])
    add("MasterLight", "Master", f"Master fader · CC {cc_by_name['MasterLight']} · channel 1",
        SURFACE_COPY["MasterLight"])

    for name, note in instrument.NOTES.items():
        row = "Rec Arm" if name in instrument.TRANSPORT else "Mute"
        strip = (note-1)//3 + 1
        add(name, f"{row} row", f"{row} {strip} · note {note} · channel 1", BUTTON_COPY[name])

    for name, note in show.BANK_NOTES.items():
        left = name == "BankLeft"
        label = "Bank Left" if left else "Bank Right"
        add(name, "Bank and SOLO", f"{label} · note {note} · channel 1",
            (label, f"Step one bank {'backward' if left else 'forward'} on each press. Keep the same scene position within the new bank.",
             "The eight banks wrap around. From Outer Rim, one press left reaches Lantern Run. Fade Time sets the transition."))
    add("HoldTotality", "Bank and SOLO", f"Standalone SOLO · note {instrument.TOTALITY_NOTE} · channel 1",
        ("SOLO · hold and release", "Hold a fresh press in Destroyer Passage for totality, then release for the return of sunlight. Other material scenes build pressure and respond on release.",
         "In Lantern Run, hold to brighten the courier’s own lantern. Mute 1 launches the jump. After changing scenes, release and press again to acquire a material or eclipse gesture."))

    for name, copy in NAMED_COPY.items():
        add(name, "Named show controls", "Magic Global · MIDI Learn", copy)
    for scene in (*show.CINEMA_SCENES, *show.SPACE_SCENES):
        start, end = SCENE_FACES[scene]
        add(scene.replace(" ", "") + "Fader", "Individual scene faders", "Magic Global · MIDI Learn",
            (f"{scene} · Opposite", f"Give {scene} its own control, from {start} at 0 to {end} at 1.",
             "At −1 this scene follows the shared Opposite fader on strip 2. A learned 0–1 control owns the sweep for this scene only."))
    return rows
