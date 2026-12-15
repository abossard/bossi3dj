"""The inhabited cores and their high crossings, in survey metres."""

from collections import defaultdict
from math import copysign, cos, sin, tau
from random import Random

from .architecture import Batch
from .section import spans, towers


# The upper profiles vary by district. Every base has the full survey footprint.
PROFILES = (
    ((.045,.96),(.21,.91),(.235,.79),(.55,.72),(.575,.63),(.83,.56),(.94,.32),(.989,.13),(1,.049)),
    ((.054,.99),(.20,.94),(.35,.93),(.39,.81),(.71,.75),(.73,.66),(.946,.65),(.95,.58),(1,.52)),
    ((.034,.98),(.16,.92),(.40,.78),(.44,.62),(.67,.6),(.72,.81),(.92,.79),(.97,.71),(1,.59)),
    ((.041,.95),(.18,.94),(.20,.9),(.50,.88),(.525,.84),(.89,.81),(.94,.73),(.989,.71),(1,.58)),
)


def _ends(span):
    _, cell, direction = span.id.split(":")
    i, j = map(int, cell.split(","))
    axis = int(direction)
    return (i, j), (i + 1 - axis, j + axis), axis


def _guard_levels():
    result = defaultdict(float)
    for span in spans():
        a, b, _ = _ends(span)
        for cell in (a, b):
            result[cell] = max(result[cell], span.top + 3)
    return result


def _profile(cell, core, guard):
    i, j = cell
    rng = Random(1979 + 56339 * i + 14033 * j)
    cluster = (round(i / 5) + 3 * round(j / 4)) % len(PROFILES)
    design = (cluster + (1 if rng.random() < .24 else 0)) % len(PROFILES)
    samples = 16 if design in (0, 2) else 12
    shape = (.58, .49, .84, .46)[design]
    outline = []
    for k in range(samples):
        angle = tau * k / samples
        a, b = cos(angle), sin(angle)
        outline.append((copysign(abs(a) ** shape, a), copysign(abs(b) ** shape, b)))
    height = core.top - core.bottom
    crown=.73+.48*rng.random()
    curve=[(0.,1.)]+[(t,min(1.,r*(1+(crown-1)*t*t))) for t,r in PROFILES[design]]
    if guard:
        phase = (guard - core.bottom) / height
        if all(abs(t - phase) > 1e-6 for t, _ in curve):
            for k, ((t0, r0), (t1, r1)) in enumerate(zip(curve, curve[1:])):
                if t0 < phase < t1:
                    radius = r0 + (r1 - r0) * (phase - t0) / (t1 - t0)
                    curve.insert(k + 1, (phase, radius))
                    break
    dx = rng.uniform(-.15, .15) * core.width
    dy = rng.uniform(-.115, .115) * core.depth
    aspect = rng.uniform(-.15, .14)
    level = []
    for t, radius in curve:
        z = core.bottom + t * height
        under_bridge = guard and z <= guard + 1e-6
        curve_shift = 0. if under_bridge else max(0., (t - .62) / .38) ** 2
        rx = min(.5 * core.width - abs(dx * curve_shift),
                 .5 * core.width * radius * (1 + aspect * t))
        ry = min(.5 * core.depth - abs(dy * curve_shift),
                 .5 * core.depth * radius * (1 - aspect * t))
        if under_bridge:
            rx = max(rx, core.width * .272)
            ry = max(ry, core.depth * .272)
        level.append((core.x + dx * curve_shift, core.y + dy * curve_shift, z, rx, ry))
    return level, outline, design, rng


def _ring(profile, outline):
    x, y, z, width, depth = profile
    return [(x + u * width, y + v * depth, z) for u, v in outline]


def _loft(batch, a, b, panels, ends="iron"):
    count = len(a)
    faces = [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count)]
    faces.extend((tuple(range(count - 1, -1, -1)), tuple(range(count, count * 2))))
    batch.mesh(a + b, faces, [*panels, ends, ends])


def _sample(levels, z):
    for a, b in zip(levels, levels[1:]):
        if a[2] <= z <= b[2]:
            t = (z - a[2]) / (b[2] - a[2])
            return tuple(u + (v-u) * t for u, v in zip(a, b))
    return levels[-1]


def _shaft(batch, core, levels, side, direction, stop, width, material):
    # The shaft rises from the base and follows the core through the service levels.
    rise = stop - core.bottom
    levels = [levels[0], *(_sample(levels, core.bottom + rise * t) for t in (.25, .62, 1.))]
    sections = []
    for i, (x, y, z, rx, ry) in enumerate(levels):
        radius = min(width, .29 * min(rx, ry)) * (1 - .3 * i / (len(levels) - 1))
        cx = x + side * (rx - .57 * radius) if direction == 0 else x
        cy = y + side * (ry - .57 * radius) if direction == 1 else y
        cx = min(core.x + core.width / 2 - radius, max(core.x - core.width / 2 + radius, cx))
        cy = min(core.y + core.depth / 2 - radius, max(core.y - core.depth / 2 + radius, cy))
        sections.append((cx, cy, z, radius, radius))
    outline = [(cos(tau * i / 6), sin(tau * i / 6)) for i in range(6)]
    for a, b in zip(sections, sections[1:]):
        _loft(batch, _ring(a, outline), _ring(b, outline), [material, "black", material, material, "edge", material])


def _band(batch, core, levels, outline, t, height, glow):
    z = core.bottom + t * (core.top - core.bottom)
    a = _sample(levels, z)
    b = _sample(levels, z + height)

    def ledge(row):
        x, y, z, width, depth = row
        return (x, y, z, min(width * 1.065, core.width / 2 - abs(x - core.x)),
                min(depth * 1.065, core.depth / 2 - abs(y - core.y)))

    count = len(outline)
    _loft(batch, _ring(ledge(a), outline), _ring(ledge(b), outline),
          [glow if i % (count // 4) == 1 else "iron" for i in range(count)])


def _crown(batch, core, levels, rng, material):
    # Narrow, offset machinery vanes rise from the solid upper part of the tower.
    height = core.top - core.bottom
    z = core.bottom + height * .845
    x, y, _, rx, ry = _sample(levels, z)
    sides = (-1, 1) if height > 1540 else (1,)
    for side in sides:
        u = x + side * .48 * rx
        v = y + side * .26 * ry
        w, d = rx * rng.uniform(.25, .37), ry * rng.uniform(.24, .43)
        top = z + height * rng.uniform(.038, .085)
        top = min(top, core.top - 3)
        batch.box(material, u, v, z, w, d, top-z, cut=.36, taper=.47)
        batch.box("service", u, v, top-.8, w*.31, d*.32, .88, cut=.22)


def _core(batch, cell, core, guard):
    levels, outline, design, rng = _profile(cell, core, guard)
    count = len(outline)
    rings = [_ring(level, outline) for level in levels]
    dark = ("panel", "iron", "hull", "industrial")[design]
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        if i == 0:
            panels = ["industrial" if k % 3 else "iron" for k in range(count)]
        elif i == len(rings) - 2:
            panels = ["industrial" if k % 3 else "brass" for k in range(count)]
        else:
            facade="industrial" if i in (3,6) and design!=2 else "tower"
            panels = [facade if k % (count // 4) else dark for k in range(count)]
        _loft(batch, a, b, panels)
    height = core.top - core.bottom
    stop = core.bottom + height * (.76 if design in (0, 1) else .86)
    _shaft(batch, core, levels, -1, design % 2, stop, 5.7, "hull")
    _shaft(batch, core, levels, 1, design % 2, stop - height * .081, 4.4, "industrial")
    light = ("service", "amber", "cyan", "magenta")[design]
    _band(batch, core, levels, outline, .175 + design * .012, 2.2, light)
    if height > 1150:
        t=.49+design*.034+.05*rng.random()
        _band(batch, core, levels, outline, t, 14., "industrial")
        _band(batch, core, levels, outline, t+14./height, 1.24, "service")
    if height > 955:
        _crown(batch, core, levels, rng, dark)


def _span_geometry(batch, span, axis):
    # Keep the bridge inside the section rectangle, including its load-bearing ends.
    length = span.depth if axis else span.width
    sections = 5
    step = length / sections
    for i in range(sections):
        along = (i + .5) * step - length / 2
        x = span.x + (0 if axis else along)
        y = span.y + (along if axis else 0)
        w, d = (17, step) if axis else (step, 17)
        z = span.bottom
        batch.box("iron", x, y, z, w, d, 3.25, roof="panel")
        batch.box("tower", x, y, z + 3.25, w if axis == 0 else 11.6, d if axis else 11.6, 8.55)
        batch.box("hull", x, y, z + 11.8, w, d, span.top - z - 11.8, roof="roof")
        for side in (-1, 1):
            dx, dy = (side * 6.65, 0) if axis else (0, side * 6.65)
            along_x, along_y = (0, step * .48) if axis else (step * .48, 0)
            if i % 2:
                along_x, along_y = -along_x, -along_y
            batch.beam("panel", (x + dx - along_x, y + dy - along_y, z + 1.7),
                       (x + dx + along_x, y + dy + along_y, z + 11.95), 1.66)
            if i % 2 == 0:
                w,d=(.48,step*.36) if axis else (step*.36,.48)
                batch.box("metal",x+dx*.88,y+dy*.88,z+7.14,w,d,.97)
                for sign in (-1,1):
                    a,c=sign*along_x*.159,sign*along_y*.159
                    sw,sd=(.19,step*.123) if axis else (step*.123,.19)
                    batch.box("service",x+dx*.924+a,y+dy*.924+c,z+7.41,sw,sd,.32)


def stacks():
    guards=_guard_levels()
    for (i,j),core in towers().items():
        if (i*13+j*7)%7 or core.top-core.bottom<155:continue
        levels,_,_,_=_profile((i,j),core,guards[i,j])
        z=core.bottom+.803*(core.top-core.bottom)
        x,y,_,rx,ry=_sample(levels,z)
        reach=min(86.,(core.top-z)*.53)
        yield core.id,(x+.81*rx,y,z+reach),min(rx*.186,5.1),reach


def build():
    """Build a single mesh batch from the section's core and crossing volumes."""
    batch = Batch()
    guards = _guard_levels()
    for cell, core in towers().items():
        _core(batch, cell, core, guards[cell])
    for span in spans():
        _, _, axis = _ends(span)
        _span_geometry(batch, span, axis)
    for _,(x,y,top),r,h in stacks():
        batch.drum("iron",x,y,top-h-2,r*1.26,h+1.5,12,taper=.82)
        batch.drum("brass",x,y,top-h*.37,r*1.14,1.09,12)
        batch.drum("amber",x,y,top-3.29,r*1.1,.62,12)
        batch.drum("edge",x,y,top-2.8,r*1.12,2.8,12,roof="black")
    return batch
