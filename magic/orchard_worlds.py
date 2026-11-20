"""Two forward-travelling camera lanes for Night Orchard's continuously running worlds.

Call add_globals(builder) after installing the instrument and WorldSeed. On each
lane, wire the same WorldClockA/WorldSeedA (or B) to beauty and depth. WorldMix
is the weight of B. WorldPowerA and WorldPowerB include the hidden pre-roll.
They gate the entire lane, including its finite-aperture pass.

One production leg lasts 2,048 travel units. A new lane spends 4 units off
after its reset, 4 running behind the outgoing picture, then 12 dissolving in.
A starts visible at zero. The short verification timing uses legs of 8 units,
a 2.25-unit guard, a 2.25-unit pre-roll and a 2-unit dissolve. Freeze and all
transport controls act on the exact same frames as the instrument's TravelClock.
"""
from dataclasses import dataclass
import re

import orchard_instrument


@dataclass(frozen=True)
class Timing:
    leg: int
    guard: float
    preroll: float
    dissolve: float


SHOW = Timing(2048, 4, 4, 12)
SHORT = Timing(8, 2.25, 2.25, 2)

# Odd stride visits all 2^22 locations. Even the largest addition fits in the
# exact integer range of a 32-bit float. At 1 travel unit/s, one tour is 272 years.
SITES = 2**22
STRIDE = 2_592_223
DUNE_PERIOD = 4096
DUNE_LEG = 64
DUNE_TRANSITION = 14


def rows(short=False):
    """Return builder.glob(name, initial, source, modifiers) arguments, in graph order."""
    time = SHORT if short else SHOW
    ring = 2*time.leg
    # Preserve the transport's full right-hand side, including tempo, kick/swing,
    # rate buttons and freeze. Replace only the accumulator. The small fraction
    # still accumulates a very slow fader movement when a large float would stall.
    preamble, final = orchard_instrument.TRAVEL.rsplit(";", 1)
    advance = re.sub(r"\by\b", "WorldFraction", final.strip())
    tick = f"{preamble}; var tick := {advance}; "
    cells = tick+"var cells := WorldWhole+floor(tick); "
    phase = cells+f"var half := floor(cells/{time.leg}); var lane := half-2*floor(half/2); "
    position = phase+f"var age := (cells-{time.leg}*half)+(tick-floor(tick)); "
    crossed = f"half>floor(WorldWhole/{time.leg})"
    new_site = f"var nextSite := WorldSite+{STRIDE}; var site := nextSite-{SITES}*floor(nextSite/{SITES}); "
    start = time.guard+time.preroll
    end = start+time.dissolve

    def signal(name, expr, initial=0):
        return name, initial, "calc", [("Expression", expr)]

    def clock(index):
        age = f"age+{time.leg}*"+("lane" if index == 0 else "(1-lane)")
        # A stored fractional Global can differ by half an ulp from last frame's
        # expression-local tick. Keep exact holds and monotonically increasing
        # output between the deliberately hidden resets.
        return position+f"if(tick==WorldFraction,y,if(({crossed}) and lane=={index},age,max(y,{age})))"

    # Magic reads one immutable previous-frame snapshot for *all* expressions.
    # Each output projects the same new subsecond + cell position. Chaining its
    # clocks through other Globals would shift the freeze or mix by one frame.
    result = [
        signal("WorldFraction",tick+"tick-floor(tick)"),
        signal("WorldWhole",cells+f"cells-{ring}*floor(cells/{ring})"),
        signal("WorldHasSecond",cells+f"max(y,if(cells>={time.leg},1,0))"),
        signal("WorldSite",phase+new_site+f"if({crossed},site,y)"),
        signal("WorldClockA",clock(0)),
        signal("WorldClockB",clock(1),time.leg),
        signal("WorldMix",position+
               f"var blend := min(1,max(0,(age-{start:g})/{time.dissolve:g})); "
               "var eased := blend*blend*(3-2*blend); "
               "if(tick==WorldFraction,y,if(lane>0.5,eased,if(WorldHasSecond>0.5,1-eased,0)))"),
        signal("WorldPowerA",position+
               f"if(lane>0.5,if(age<{end:g},1,0),if(WorldHasSecond<0.5 or age>={time.guard:g},1,0))",1),
        signal("WorldPowerB",position+
               f"if(lane>0.5,if(age>={time.guard:g},1,0),if(WorldHasSecond>0.5 and age<{end:g},1,0))")]
    for index,name in enumerate(("A","B")):
        offset = "WorldOffset"+name
        result.append(signal(offset,phase+new_site+f"if(({crossed}) and lane=={index},2*site/{SITES},y)"))
        # A mirrored interval keeps the artist's knob continuous across a seed
        # boundary. The hidden lane's offset is already settled before pre-roll.
        result.append(signal("WorldSeed"+name,
                             f"var base := min(1,max(0,WorldSeed)); var z := base+{offset}; "
                             f"if({offset}==0,base,1-abs(1-(z-2*floor(z/2))))",.37))

    # One freight vehicle travels on one clock through a series of basins.
    # The two atmosphere keys alternate so the unused key can be replaced at
    # zero weight. Route geometry uses the enduring WorldSeed and DuneLap.
    road = tick+"var whole := DuneWhole+floor(tick); "
    sector = road+f"var region := floor(whole/{DUNE_LEG}); var odd := region-2*floor(region/2); "
    crossed_region = f"region>floor(DuneWhole/{DUNE_LEG})"
    site = sector+f"var rawSite := DuneSite+if({crossed_region},{STRIDE},0); var site := rawSite-{SITES}*floor(rawSite/{SITES}); "
    result.extend((
        signal("DuneWhole",road+f"whole-{DUNE_PERIOD}*floor(whole/{DUNE_PERIOD})"),
        signal("DuneClock",road+f"if(tick==WorldFraction,y,(whole-{DUNE_PERIOD}*floor(whole/{DUNE_PERIOD}))+(tick-floor(tick)))"),
        # Label successive stretches of road without feeding a large odometer to
        # GLSL. The lap and local clock advance from the same transport sample.
        signal("DuneLap",road+f"var lap := y+floor(whole/{DUNE_PERIOD}); lap-{SITES}*floor(lap/{SITES})"),
        signal("DuneSite",site+"site"),
        signal("DuneMix",sector+f"var age := whole-{DUNE_LEG}*region+(tick-floor(tick)); "
               f"var w := min(1,max(0,(age-{DUNE_LEG-DUNE_TRANSITION})/{DUNE_TRANSITION})); "
               "var ease := w*w*(3-2*w); if(tick==WorldFraction,y,if(odd>0.5,1-ease,ease))"),
    ))
    for index,lane in enumerate(("A","B")):
        key = site+f"var rawKey := site+if(odd=={index},0,{STRIDE}); var key := rawKey-{SITES}*floor(rawKey/{SITES}); "
        fold = f"var z := min(1,max(0,WorldSeed))+2*key/{SITES}; 1-abs(1-(z-2*floor(z/2)))"
        result.append(signal("DuneSeed"+lane, key+fold, .37))
    return result


def add_globals(builder, short=False):
    for row in rows(short):
        builder.glob(*row)
