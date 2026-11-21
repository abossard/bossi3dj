"""MIDImix performance buttons and tempo engine for Night Orchard II."""

HITS = ("Blast", "Shards", "Echo", "Iris", "Orbit", "Flare", "Supernova")
TRANSPORT = ("HalfRate", "NormalRate", "DoubleRate", "ToggleBeatSync",
             "ToggleQuantize", "HoldRoll", "TapTempo", "HoldFreeze")
NOTES = {name: 1 + 3 * i for i, name in enumerate([*("Hit" + v for v in HITS), "ClearHits"])}
NOTES.update({name: 3 + 3 * i for i, name in enumerate(TRANSPORT)})
STAGE_PINS = {"blast": "Blast", "shards": "Shards", "echo": "Echo", "irisHit": "IrisHit",
              "orbitHit": "OrbitHit", "flare": "Flare", "beatPhase": "InstrumentPhase", "beatPulse": "StageBeat"}
PROBE_OUTPUTS = ("Blast", "Shards", "Echo", "IrisHit", "OrbitHit", "Flare", "BeatSeconds",
                 "InstrumentPhase", "RateFactor", "QuantizeHits", "FreeSpeedMode")
TOTALITY_NOTE = 27  # Standalone physical SOLO key, channel 1, momentary Note On/Off.


def eclipse_controls(builder, *, osc=False, comparison=None):
    """Give the selected Destroyer a held eclipse, leaving both transport clocks running."""
    builder.glob("HoldTotality", 0, "osc:/orchard/pad/HoldTotality" if osc else None)

    def signal(name, expression, default=0):
        builder.glob(name, default, "calc", [("Expression", expression)])

    # In a comparison the master addresses the subject directly, bypassing the router.
    context = ("EncounterMix<0.999" if comparison == "destroyer" else
               "0" if comparison else "RouteTarget==0 and EncounterMix<0.999")
    signal("PrevHoldTotality", "HoldTotality")
    edge = "HoldTotality>0 and PrevHoldTotality<=0"
    signal("EclipseKnobAtPress", f"if(({context}) and ({edge}),EclipsePhase,y)", -1)

    # moonAt() uses radians from the nearest native conjunction. At manual
    # phase 1 the moon is +.18 rad. An extra .02 accommodates observer parallax.
    # Both visible world lanes must be past egress before handing back the moon.
    def outgoing(clock):
        angle = f"(({clock}-44)*0.0034)"
        return f"({angle}-2*pi*floor({angle}/(2*pi)+0.5)>=0.20)"

    clear = (outgoing("TravelClock") if comparison else
             f"(WorldMix>=1 or {outgoing('WorldClockA')}) and "
             f"(WorldMix<=0 or {outgoing('WorldClockB')})")
    signal("EclipseAutoClear", clear)

    # -1 means the knob or native orbit owns the moon. A fresh press acquires
    # the cue, so a button held while switching onto Destroyer cannot acquire it.
    # Fixed-wall-time egress is intentionally independent of the travel fader.
    # After an early drop stay on the departing limb until natural egress.
    # A deliberately moved manual knob can take over once the drop has cleared.
    handoff = ("if(EclipsePhase<0,EclipseAutoClear,"
               "EclipsePhase>=1 or abs(EclipsePhase-EclipseKnobAtPress)>0.00001)")
    step = (f"if(({context}),"
            f"if(HoldTotality>0,if(({edge}) or EclipseGesturePhase>=0,0.5,-1),"
            f"if(EclipseGesturePhase<0,-1,if(EclipseGesturePhase>=1 and ({handoff}),"
            "-1,min(1,EclipseGesturePhase+max(0,Clock-ClockPrev))))),-1)")
    signal("EclipseGesturePhase", step, -1)
    # Magic reads the previous frame's Globals. Evaluate the same next state
    # for the pin so Note Off and egress share a calculation frame.
    signal("EclipseEffectivePhase", f"var cue := {step}; if(cue<0,EclipsePhase,cue)", -1)


def add_buttons(b, *, osc=False):
    def signal(name, expression):
        b.glob(name, 0, "calc", [("Expression", expression)])

    for name in NOTES:
        b.glob(name, 0, "osc:/orchard/pad/" + name if osc else None)
        if name in ("ClearHits", "HoldFreeze", "HoldRoll"):
            continue
        signal("Prev" + name, name)
        signal("Press" + name, f"if({name} > 0 and Prev{name} <= 0, 1, 0)")

    signal("RateFactor", "if(PressNormalRate, 1, if(PressHalfRate, 0.5, if(PressDoubleRate, 2, if(y > 0, y, 1))))")
    signal("FreeSpeedMode", "if(PressToggleBeatSync, 1-y, y)")
    signal("QuantizeHits", "if(PressToggleQuantize, 1-y, y)")
    signal("TapLastTime", "if(PressTapTempo, Clock, y)")
    signal("TapInterval", "var gap := Clock-TapLastTime; if(PressTapTempo, "
           "if(TapLastTime > 0 and gap >= 0.28 and gap <= 1, gap, 0), y)")
    signal("TapActive", "if(TapInterval > 0 and Clock-TapLastTime < 8, 1, 0)")
    signal("AudioLocked", "if(Live > 0.5 and aConf > 0.3 and aPer >= 0.30 and aPer <= 0.70, 1, 0)")
    # The PLL bends its phase on onsets. Its emitted tick spacing includes that
    # correction; its uncorrected oscillator period alone can run slightly fast.
    signal("AudioTickAt", "if(aTick and AudioLocked,Clock,y)")
    signal("MeasuredBeat", "var gap := Clock-AudioTickAt; if(AudioLocked < 0.5,0,"
           "if(aTick and AudioTickAt > 0 and gap > 0.7*aPer and gap < 1.3*aPer,"
           "if(y > 0.25,y+0.24*(gap-y),gap),y))")
    signal("BeatSeconds", "if(TapActive, TapInterval, if(AudioLocked,"
           "if(MeasuredBeat > 0.25,MeasuredBeat,aPer),if(y > 0.25,y,0.5)))")
    # Pull toward the song on the shortest circular path. The bounded correction
    # keeps phase travelling forward even while the audio detector reacquires.
    signal("InstrumentPhase", "var step := Dt/max(0.28,BeatSeconds); var err := aPhase-y; "
           "var pull := min(step*0.5,max(-step*0.5,Dt*3*(err-floor(err+0.5)))); "
           "var phase := y+step+if(AudioLocked and TapActive < 0.5,pull,0); "
           "if(PressTapTempo,0,phase-floor(phase))")
    signal("PrevStagePhase", "InstrumentPhase")
    signal("StageTick", "if(InstrumentPhase < PrevStagePhase-0.5 or PressTapTempo,1,0)")
    signal("HalfTick", "if(StageTick or (PrevStagePhase < 0.5 and InstrumentPhase >= 0.5),1,0)")
    signal("StageBeat", "exp(-7*InstrumentPhase)")

    last = "if(y >= 1, y, 1)"
    for i, voice in enumerate(HITS, 1):
        last = f"if(PressHit{voice},{i},{last})"
    signal("LastVoice", last)
    signal("RollCleared", "if(ClearHits,1,if(HoldRoll,y,0))")

    for i, (voice, beats) in enumerate(zip(HITS, (1.5, 1.25, 2, 1, 2, 1.25, 2.5)), 1):
        press = "PressHit" + voice
        pending = "Pending" + voice
        signal(pending, f"if(ClearHits or StageTick or QuantizeHits < 0.5,0,max(y,{press}))")
        signal("Fire" + voice, f"if(ClearHits,0,if((HoldRoll and RollCleared < 0.5 and HalfTick and LastVoice == {i}) or "
               f"((QuantizeHits < 0.5 or StageTick) and max({press},{pending})),1,0))")
        signal("Env" + voice, f"if(ClearHits,0,if(Fire{voice},1,max(0,y-Dt/({beats}*max(0.28,BeatSeconds)))))")

    # Pressing the compound hit launches a front, a fracture, a light slit and
    # an afterimage in succession. Each manual voice can still be played over it.
    for voice, output, delay, duration, level in (
            ("Blast", "Blast", 0.0, 1.5, 1.0), ("Shards", "Shards", 0.3, 1.25, 0.95),
            ("Echo", "Echo", 1.0, 1.5, 0.75), ("Iris", "IrisHit", 0, 1, 0.0),
            ("Orbit", "OrbitHit", 0, 1, 0.0), ("Flare", "Flare", 0.65, 1.25, 0.94)):
        combo = (f"if(EnvSupernova > 0 and age >= {delay},max(0,1-(age-{delay})/{duration})*{level},0)"
                 if level else "0")
        signal(output, f"var age := (1-EnvSupernova)*2.5; if(ClearHits,0,max(Env{voice},{combo}))")


TRAVEL = ("var clockRate := if(FreeSpeedMode,1,1/max(0.28,BeatSeconds)); "
          "var swing := if(FreeSpeedMode,0.8*KickDrive,0.55*sin(2*pi*InstrumentPhase)); "
          "y+if(HoldFreeze,0,Dt*4*MotionSpeed*MotionSpeed*RateFactor*clockRate*(1+MotionSwing*swing))")
