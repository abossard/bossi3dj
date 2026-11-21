"""Edition VII renderers and performance signals for the Lantern Run routes."""

from pathlib import Path


EDITION = Path(__file__).resolve().parent / "showcase" / "edition7"
RENDERERS = {
    "LanternVoxel": (
        "Destroyer Passage", "Echo Sounding", "Occultation Station", "Twin Suns",
        "Ring Shepherd", "Solar Sail", "Magnetar", "Gravity Loom",
    ),
    "LanternCircuit": (
        "Dune Freight", "Hyperdrive", "Spore Fleet", "Asteroid Foundry",
        "Clockwork Eclipse", "Lava Ballet", "Peak", "Puppet Mill",
    ),
    "LanternPassage": (
        "Trench Run", "Cloud City", "Singularity", "Reef Engine",
        "Glass Hive", "Ion Choir", "Dark Buildup", "Shadow Parade",
    ),
    "LanternQuarry": (
        "Mycelium Relay", "Paper Comet", "Velvet Radar", "Porcelain Storm",
        "Disco Jungle", "Release", "Lantern Fair", "Briar Causeway", "Bathyal Engine",
    ),
}
ROUTES = {title: (EDITION / "shaders" / f"{stem}.fs", index)
          for stem, titles in RENDERERS.items() for index, title in enumerate(titles)}
WORLD_INDEX = {title: index for index, title in enumerate(ROUTES)}
PROBE_OUTPUTS = ("LanternFireAge", "LanternBurst", "LanternFlare", "LanternFracture", "LanternTexels",
                 "LanternProjection", "LanternMiniature", "LanternJourneyClock", "LanternSmokeAge",
                 "LanternSmoke", "LanternWeather", "LanternStorm")


def world_shader(title):
    if title not in WORLD_INDEX:
        raise ValueError(f"Unknown Lantern world {title}")
    return EDITION / "shaders" / f"LanternWorldViews{title.replace(' ', '')}.fs"


def add_controls(builder, titles, *, probe=False, midimix=False):
    def knob(name, default):
        builder.glob(name, default, "osc:/orchard/" + name if probe and not midimix else None)

    def calc(name, expression, default=0):
        builder.glob(name, default, "calc", [("Expression", expression)])

    knob("LanternLensFlare", .35)
    knob("LanternCrackAmount", .5)
    knob("LanternTexelSize", .5)
    knob("LanternView", 0)
    knob("LanternMiniature", .3)
    knob("LanternJourney", .64)
    knob("LanternOriginal", 1)
    knob("LanternWeather", .52)
    knob("LanternSmoke", .65)
    knob("LanternStorm", .28)
    calc("LanternProjection", "min(3,max(0,floor(4*LanternView)))")
    calc("LanternWorldView", "if(LanternProjection>0,1,0)")
    calc("LanternSignatureGrid", "1-LanternWorldView", 1)
    calc("LanternUseOriginal", "if(LanternOriginal>=.5,1,0)")
    calc("LanternProgramMiniature", "LanternMiniature*(1-RetroMix*LanternUseOriginal*(1-LanternWorldView))")
    calc("LanternFlare", "min(1,LanternLensFlare+0.78*Flare)", .35)
    calc("LanternFracture", "min(1,LanternCrackAmount+0.78*Shards+0.22*IrisHit)", .5)
    calc("LanternTexels", "min(1,LanternTexelSize+0.38*ArchiveMix+0.26*StudyDepth)", .5)
    calc("LanternBurst", "if(ClearHits,0,max(max(Blast,Shards*0.85),max(EnvSupernova,Echo*0.62)))")
    calc("LanternPreviousRoute", "RouteTarget", -1)
    calc("LanternPreviousClock", "TravelClock")
    calc("LanternJourneyClock", "y+max(0,TravelClock-LanternPreviousClock)*LanternJourney")
    for route, title in enumerate(titles):
        entry = "LanternEntry"+title.replace(" ", "")
        calc(entry, f"if(RouteTarget=={route} and LanternPreviousRoute!=RouteTarget,LanternJourneyClock,y)")
    trigger = "FireBlast or FireShards or FireSupernova"
    calc("LanternFireAge", "if(ClearHits or LanternPreviousRoute != RouteTarget,4,"
         f"if(HoldFreeze,y,if({trigger},0,min(4,y+Dt))))", 4)
    calc("LanternSmokeAge", "if(ClearHits or LanternPreviousRoute != RouteTarget,9,"
         f"if(HoldFreeze,y,if({trigger},0,min(9,y+Dt))))", 9)
    calc("LanternShotClock", f"if(HoldFreeze,y,if({trigger},TravelClock,y))")
    calc("LanternShotJourney", f"if(HoldFreeze,y,if({trigger},LanternJourneyClock,y))")


def route_pins(title, family_pins, face):
    path, index = ROUTES[title]
    pins = {
        **family_pins, "vignette": index, "opposite": face,
        "cameraZoom": "Zoom", "cameraX": "CenterX", "cameraY": "CenterY",
        "fireAge": "LanternFireAge", "burst": "LanternBurst", "flare": "LanternFlare",
        "fracture": "LanternFracture", "texels": "LanternTexels", "worldSeed": "WorldSeed",
    }
    if path.stem == "LanternVoxel":
        pins["eclipsePhase"] = "EclipseEffectivePhase"
    if path.stem in ("LanternQuarry", "LanternPassage"):
        pins["shotClock"] = "LanternShotClock"
    if path.stem == "LanternQuarry":
        pins.update(leap="RetroLeap", lantern="RetroLantern", picked="RetroPicked")
    return path, pins


def world_pins(title, family_pins, face):
    _, pins = route_pins(title, family_pins, face)
    for key in ("vignette", "shotClock", "leap", "lantern", "picked"):
        pins.pop(key, None)
    route_title = "Destroyer Passage" if title == "Bathyal Engine" else title
    entry = "LanternEntry"+route_title.replace(" ", "")
    distance = [("Expression", f"max(0,x-{entry})")]
    pins.update(projection="LanternProjection",
                eclipsePhase="EclipseEffectivePhase", miniature="LanternMiniature",
                weather="LanternWeather", storm="LanternStorm", smoke="LanternSmoke",
                smokeAge="LanternSmokeAge",
                journeyClock=("global:LanternJourneyClock", distance),
                shotJourney=("global:LanternShotJourney", distance))
    return pins
