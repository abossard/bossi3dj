"""Controls for the four Lantern Run scenes in Night Orchard VI."""

BANK = ("Lantern Run", ("Lantern Fair", "Briar Causeway", "Puppet Mill", "Shadow Parade"))
JUMP_SECONDS = 0.70
TOKEN_CLOCK = 5.0
METERS = (
    "RetroMix", "RetroJumpTime", "RetroLeap", "RetroTokenPhase", "RetroPicked",
    "RetroLantern", "HoldFreeze", "PressHitBlast",
)
OPTICAL_CONTROLS = (
    "PracticalGlow", "ChromaticAberration", "Aperture",
    "Blast", "Shards", "Echo", "IrisHit", "OrbitHit", "Flare",
)


def shader_pins(episode, family_pins):
    return {**family_pins, "episode": episode, "leap": "RetroLeap",
            "lantern": "RetroLantern", "picked": "RetroPicked",
            "cameraZoom": "Zoom", "cameraX": "CenterX", "cameraY": "CenterY"}


def add_controls(builder, first_route):
    """Read one router snapshot to keep takeoff, pickup and reset local to a scene."""
    def signal(name, expression, default=0):
        builder.glob(name, default, "calc", [("Expression", expression)])

    active = f"RouteTarget >= {first_route} and RouteTarget < {first_route + len(BANK[1])}"
    # The router already crossfades both decks. Grade each source cleanly while
    # keeping the pixel treatment proportional to the visible retro picture.
    signal("RetroMix", f"(1-Crossfade)*(DeckA>={first_route})+Crossfade*(DeckB>={first_route})")
    for name in OPTICAL_CONTROLS:
        signal("Program" + name, f"{name}*(1-RetroMix)")
    signal("RetroPreviousRoute", "RouteTarget", -1)
    launch = "if(PressHitBlast > 0 and HoldFreeze <= 0,0,-1)"
    signal("RetroJumpTime",
           f"if({active},"
           f"if(RetroPreviousRoute!=RouteTarget,{launch},"
           f"if(HoldFreeze>0,y,if(y<0,{launch},"
           f"if(y+Dt>={JUMP_SECONDS},-1,y+Dt)))),-1)", -1)
    signal("RetroLeap",
           f"var flight := RetroJumpTime/{JUMP_SECONDS}; "
           "if(flight<0,0,4*flight*(1-flight))")

    # The window is the actual intersection of the level token with the
    # airborne courier's reach. At running height this zone never scores.
    signal("RetroTokenCycle", f"floor(TravelClock/{TOKEN_CLOCK})")
    signal("RetroPreviousCycle", "RetroTokenCycle")
    signal("RetroTokenPhase", f"TravelClock/{TOKEN_CLOCK}-floor(TravelClock/{TOKEN_CLOCK})")
    signal("RetroPicked",
           f"if(({active}) and RetroPreviousRoute==RouteTarget, "
           "if(RetroLeap>=0.42 and abs(RetroTokenPhase-0.5)<=0.07,1,"
           "if(RetroTokenCycle==RetroPreviousCycle,y,0)),0)")
    signal("RetroPreviousPicked", "RetroPicked")
    signal("RetroTokenFlash",
           f"if(({active}) and RetroPreviousRoute==RouteTarget,"
           "if(RetroPicked>0 and RetroPreviousPicked<=0,1, max(0,y-Dt/0.60)),0)")
    signal("RetroLantern",
           f"if({active},max(max(RetroTokenFlash,0.68*HoldTotality),"
           "max(EnvSupernova,0.24*KickDrive)),0)")
