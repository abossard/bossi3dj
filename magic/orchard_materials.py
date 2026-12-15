"""Local material accents for the Edition V performance routes."""

# Each pair names the shader input that takes a sustained load and the
# input that takes the release. Both keep their existing live audio source.
VOICES = {
    "Echo Sounding": ("bass", "kick"),
    "Dune Freight": ("bass", "kick"),
    "Occultation Station": ("energy", "hats"),
    "Bathyal Engine": ("bass", "hats"),
    "Twin Suns": ("bass", "hats"),
    "Trench Run": ("bass", "snare"),
    "Hyperdrive": ("bass", "kick"),
    "Cloud City": ("width", "hats"),
    "Ring Shepherd": ("bass", "kick"),
    "Solar Sail": ("bass", "snare"),
    "Singularity": ("bass", "kick"),
    "Magnetar": ("bass", "snare"),
    "Mycelium Relay": ("bass", "kick"),
    "Reef Engine": ("bass", "snare"),
    "Glass Hive": ("bass", "hats"),
    "Spore Fleet": ("bass", "hats"),
    "Asteroid Foundry": ("bass", "kick"),
    "Gravity Loom": ("bass", "kick"),
    "Ion Choir": ("bass", "kick"),
    "Clockwork Eclipse": ("energy", "hats"),
    "Lava Ballet": ("bass", "hats"),
    "Paper Comet": ("bass", "kick"),
    "Velvet Radar": ("bass", "snare"),
    "Porcelain Storm": ("bass", "snare"),
    "Disco Jungle": ("bass", "kick"),
    "Dark Buildup": ("bass", "snare"),
    "Peak": ("bass", "kick"),
    "Release": ("bass", "hats"),
}
AUDIO = dict(
    bass="BassDrive",
    kick="KickDrive",
    snare="SnareDrive",
    hats="HatDrive",
    energy="EnergyDrive",
    width="WidthDrive",
)


def add_material_controls(builder):
    """Give the standalone SOLO key a local attack, stored load and damped release."""

    def signal(name, expression, start=0):
        builder.glob(name, start, "calc", [("Expression", expression)])

    # A route change cancels ownership, including the switch to the cuttlefish.
    # A button carried in from another scene must be released before it can arm.
    scene = "if(RouteTarget==0 and EncounterMix>=0.999,28,RouteTarget)"
    down = "HoldTotality>0 and PrevHoldTotality<=0"
    up = "HoldTotality<=0 and PrevHoldTotality>0"
    signal(
        "MaterialOwner",
        f"var scene := {scene}; if(scene>0 and ({down}),scene,if(y==scene,y,-1))",
        -1,
    )
    builder.glob("MaterialDepth", 1)
    # Exact critically damped spring step x(t), v(t). Edge changes the target
    # while preserving position and velocity, including a rapid second press.
    # Previous-frame globals are a simultaneous state snapshot in Magic.
    context = (
        f"var scene := {scene}; var owned := scene>0 and (MaterialOwner==scene or ({down})); "
        "var elapsedFrame := max(0,min(12,Clock-ClockPrev)); "
    )
    spring = (
        context + "var target := if(HoldTotality>0,min(1,max(0,MaterialDepth)),0); "
        "var displacement := MaterialPressure-target; "
        "var w := 5.2; var q := MaterialVelocity+w*displacement; var damp := exp(-w*elapsedFrame); "
    )
    signal(
        "MaterialPressure",
        spring + "if(owned,target+(displacement+q*elapsedFrame)*damp,0)",
    )
    signal(
        "MaterialVelocity",
        spring + "if(owned,(MaterialVelocity-w*q*elapsedFrame)*damp,0)",
    )
    # Two decays receive the same impulse at note-off. Their difference begins
    # at zero, rises quickly and trails the release. A retrigger retains the tail.
    for envelope, rate in (("MaterialTail", 4.0), ("MaterialTip", 36.0)):
        signal(
            envelope,
            context + f"var impulse := if({up},MaterialPressure*(1-MaterialTail),0); "
            f"if(owned,y*exp(-{rate}*elapsedFrame)+impulse,0)",
        )
    signal(
        "MaterialRelease",
        context + "if(owned,min(1,max(0,1.49*(MaterialTail-MaterialTip))),0)",
    )
    for gesture, index in (("Pressure", 0), ("Release", 1)):
        for pin in sorted({pair[index] for pair in VOICES.values()}):
            raw = AUDIO[pin]
            signal(gesture + raw, f"1-(1-{raw})*(1-Material{gesture})")


def voiced_pins(title, pins):
    if title not in VOICES:
        return pins
    pressure, release = VOICES[title]
    return {
        **pins,
        pressure: "Pressure" + AUDIO[pressure],
        release: "Release" + AUDIO[release],
    }
