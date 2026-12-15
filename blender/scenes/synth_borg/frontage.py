"""Occupied street edges on an older roof. Dimensions and elevations are survey metres."""

from math import atan2, cos, sin, tau
from random import Random


def build(batch, lot, use, side, seed, detail):
    """Append a works, gallery court or market hall. The side vector points out to the street."""
    rng = Random(f"{seed}:{lot.id}")
    sx, sy = side
    w, d = (lot.depth, lot.width) if sx else (lot.width, lot.depth)
    height = lot.top - lot.bottom
    facing = atan2(sx, -sy)
    hand = rng.choice((-1, 1))

    def point(x, recess, z):
        return (lot.x + sx*(d/2-recess) - sy*hand*x,
                lot.y + sy*(d/2-recess) + sx*hand*x, lot.bottom + z)

    def wall(m, x, y, z, width, depth, rise, cut=0., taper=1., roof=None):
        batch.box(m, *point(x, y, z), width, depth, rise, facing, cut, taper, roof)

    def drum(m, x, y, z, radius, rise, taper=1.):
        batch.drum(m, *point(x, y, z), radius, rise, sides=14, taper=taper, roof="roof")

    def strut(m, a, b, size):
        batch.beam(m, point(*a), point(*b), size)

    def lamp(m, x, y, z, width, rise, depth=1.6):
        wall("black", x, y+depth/2-.155, z-.15, width+.34, depth, rise+.31)
        wall(m, x, y-.106, z, width, .23, rise)

    def sweep(m, outline, y, depth):
        n = len(outline)
        perimeter = outline if hand == 1 else outline[::-1]
        points = [point(x, v, z) for v in (y, y+depth) for x, z in perimeter]
        faces = [(i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n)]
        faces.extend((tuple(range(n)), tuple(reversed(range(n, 2*n)))))
        batch.mesh(points, faces, [m] * len(faces))

    def wheel(m, x, y, z, radius, depth):
        sweep(m, [(x+radius*cos(i*tau/16), z+radius*sin(i*tau/16)) for i in range(16)], y, depth)

    def vault(m, x, radius, low, rise, y, depth):
        sweep(m, [(x-radius, low), (x+radius, low)] +
              [(x+radius*cos(i*tau/20), low+.53+rise*sin(i*tau/20)) for i in range(11)], y, depth)

    half = w*.475
    front = rng.uniform(3.8, 4.3)
    back = d*rng.uniform(.49, .59)
    span = rng.uniform(.9, 1.09)*(12.7, 9.4, 16.4)[use]
    gate = rng.uniform(1.1, 2.7) if not use else rng.uniform(-1.35, 1.35)
    left, right = gate-span/2, gate+span/2
    west, east = (left-half)/2, (right+half)/2
    band = rng.choice(("hull", "iron", "panel"))
    accent = rng.choice((("service", "amber"), ("cabin", "bay"), ("magenta", "amber", "cyan"))[use])
    if use == 0:
        deck = rng.uniform(10.8, 12.4)
        stack = left - min(7.4, (half+left)*.36)
        radius = min(4.85, d*.122, (half+left)*.22)
        drum("iron", stack, back+3.3, -.45, radius, height+.45, .68)
        for a, b, peak, sign in ((-half, left, stack, -1), (right, half, right+6.2, 1)):
            eave = deck + (1.65 if sign < 0 else .47)
            high = min(height*.88, eave + rng.uniform(4.6, 9.4))
            sweep("industrial", [(a,-.45),(b,-.45),(b,eave),(peak,high),(a,eave)],
                  front + (2.1 if sign < 0 else .5), d-front-4)
        sweep("iron", [(left-5,deck),(right+5,deck),(right+5,deck+1.2),
                       (gate+1.5,deck+5.9),(left-5,deck+1.2)], 2.8, 8.3)
        drum("industrial", right+4.5, d*.72, -.45, radius*.67, height*.79+.45, .71)
    elif use == 1:
        deck = rng.uniform(4.12, 5.47)
        radius = span*.5 + 5.2
        terrace = max(11.4, height*rng.uniform(.23,.32))
        wall("tower", west+1, d*.743, -.45, (half+left)*.85, d*.428, height+.45, .73, .79, "roof")
        wall("tower", west, d*.42+3, -.45, half+left, d*.84-6, terrace+.45, .15, .95, "roof")
        wall(band, east, d*.44+3, -.45, half-right, d*.88-6, terrace*1.3+.45, .16, .96, "roof")
        drum("deck", gate, radius+.91, deck, radius, 1.22, 1.027)
        wall("tower", east-1, d*.72, -.45, (half-right)*.78, d*.48, height*.67+.45, .44, .72, "roof")
    else:
        deck = rng.uniform(8.7, 10.2)
        radius = span*.5 + 4.7
        vault("hull", 0, half*.88, -.45, height*.69, back, d-back-.6)
        for x, length, rise in ((west,half+left,height*.64), (east,half-right,height)):
            wall(band, x, d*.54, -.45, length, d*.65, rise+.45, .46, .72, "roof")
        vault("panel", gate, radius, deck, radius*.61, 1.7, d*.65)
        drum("hull", right+3.6, d*.48, -.45, 4.7, height*.83+.45, .65)
    if not detail:
        return

    wall("pavement", 0, d*.31, -.45, w*.983, d*.608, .62, .075)
    if use == 0:
        for x in (left+.53, right-.53):
            wall("iron", x, front+.53, -.45, 1.56, 3.4, deck+2.5, .24)
        lamp(accent, gate, 2.81, deck+.36, 6.8, .27, 5.1)
        turbine = left-3.35
        r = 4.63
        wheel("edge", turbine, 3.06, 5.49, r, 9.3)
        wheel("black", turbine, 2.72, 5.49, r*.89, .92)
        wheel("brass", turbine, .69, 5.49, r*.24, 2.8)
        wall("hull", turbine, 4, -.45, 7.2, 5.1, 4.2, .18)
        wall("hull", gate, front+.3, deck-1.27, span*.81, 2.2, 1.87)
        wall("brass", gate-1.7, front+.3, deck-1.91, 3.3, 2.6, .94, .21)
        entry = right+3.9
        face = front+.5
        wall("panel", entry, front+1.26, 4.32, 6.81, 5.2, 3.5, .22)
        lamp("cabin", entry, front-1.29, 5.21, 4.3, 1.47, 5.2)
        drum("black", stack, back+3.3, height-2.37, radius*.84, 1.91)
    elif use == 1:
        entry, face = gate, back-.86
        column, depth = left-3.2, 6.85
        drum("tower", column, depth+2.1, -.45, 3.9, terrace+4.3, .91)
        for n in range(3):
            z = 3.58*(n+1)
            drum("deck", column, depth, z, 6.19, .55)
            drum("hull", column, depth, z+.43, 6.06, .47)
        for x, span_x, y, z in ((west,half+left,d*.47,terrace), (east,half-right,d*.49,1.3*terrace)):
            wall("tower", x, y, z-1, span_x*.83, d*.309, 5.2, .56, .89, "roof")
        for side_x in (gate-1.28, gate+1.28):
            strut("iron", (side_x, 2.2, .05), (side_x, 9.31, deck+.6), .51)
        lamp(accent, gate, 1.02, deck+.24, 3.63, .29, 5.9)
        wall("black", gate, back+.14, -.45, 6.3, 3.2, 4.1, .08)
    else:
        entry, face = gate, back-.75
        for sign in (-1, 1):
            spring = gate+sign*span*.43
            wall("brass", spring, 5.6, -.45, 1.82, 9.2, deck+.95, .35)
            vault("iron", gate+sign*radius*.86, radius*.53, 5.57, 4.88, .82, d*.62)
        lamp(accent, gate, 1.75, deck+.45, 5.87, .31, 4.27)

        def edge(t, r):
            return gate+span*.43*r*cos(t), 3.21+(deck-2.4)*r*sin(t)

        for j in range(6):
            a, b = tau*j/12, tau*(j+1)/12
            sweep("ivory" if j%2 else "edge", [edge(a,.84), edge(a,1.07), edge(b,1.07), edge(b,.84)],
                  .85, 6.1)
        wall("black", gate, back, -.45, 10.23, 4.21, 7.04, .13)
        wall("glass", gate, back-2, .37, 8.73, 1.1, 5.86)
    if detail < 2:
        return

    wall("black", entry, face+.53, -.45, 4.31, 1.7, 4.08, .05)
    for sign in (-1, 1):
        wall("hull", entry+sign*1.98, face-.69, -.45, .48, 1.76, 4.06)
        wall("glass", entry+sign*.813, face-.38, .28, 1.54, .23, 2.92)
        wall("brass", entry+sign*.21, face-.524, 1.08, .086, .13, .74)
    wall("edge", entry, face-.67, 3.39, 4.92, 2.58, .29, .18)
    lamp("bay", entry, face-.88, 3.14, 2.32, .15)
    wall("deck", entry, face-1.3, -.45, 4.75, 2.75, .81, .12)
    for sign in (-1, 1):
        x = entry + sign*2.72
        wall("iron", x, face-2.64, -.45, .38, .38, 1.49, .42)
        wall("ivory", x, face-2.64, .77, .4, .4, .12, .38)

    if use == 0:
        for i in range(9):
            a = tau*i/9
            strut("iron", (turbine+.16*r*cos(a), 1.05, 5.49+.16*r*sin(a)),
                  (turbine+.89*r*cos(a+.36), 3.35, 5.49+.89*r*sin(a+.36)), r*.16)
        for i in range(8):
            a = tau*i/8
            strut("metal", (stack+.98*radius*cos(a), back+3.3+.98*radius*sin(a), .61),
                  (stack+.67*radius*cos(a), back+3.3+.67*radius*sin(a), height-1.4), .58)
        for sign in (-1, 1):
            x = gate-1.7+sign*.83
            strut("black", (x, front+.3, deck-1.4), (x, front+.3, 4.06), .13)
            strut("iron", (x, front+.3, 4.12), (gate-1.7, front+.3, 3.17), .19)
            strut("metal", (gate+sign*(span*.5-.5), front+.53, 7.12),
                  (gate+sign*1.2, front+.53, deck+.51), .69)
        wall("brass", gate-1.7, front+.3, 3.05, .61, .38, .41)
        for i in range(2):
            wall("panel", gate+2.35+i*1.22, front+.48, -.45, 1.17, 1.34, 1.83, .18)
            wall("brass", gate+2.35+i*1.22, front+.48, -.45, .18, 1.41, 1.93)
        lamp("amber", gate+span*.29, front-.55, deck-.84, 1.23, .18, 2.2)
    elif use == 1:
        def rail(t, z):
            return column+5.81*sin(t), depth-5.81*cos(t), z

        for floor in range(3):
            z = 3.58*(floor+1)
            for i in range(4):
                a = (i-2)*.55
                strut("edge", rail(a, z+1.43), rail(a+.55, z+1.43), .127)
                strut("metal", rail(a, z+.49), rail(a, z+1.47), .135)
            strut("metal", rail(1.1, z+.49), rail(1.1, z+1.47), .135)
        for j in range(3):
            strut("deck", (gate-1.4, 3.22+2.34*j, .69+deck*j/3),
                  (gate+1.4, 3.22+2.34*j, .69+deck*j/3), .54)
    else:
        for sign in (-1, 1):
            x = gate + sign*span*.316
            wall("hull", x, 8.3, -.45, span*.238, 1.84, 4.49, .19)
            vault("panel", x, span*.173, 3.36, .94, 1.25, 7.25)
            wall("iron", x, 3.75, -.45, span*.249, 1.27, 1.6, .13)
            for s in (-1, 1):
                wall("brass", x+s*span*.112, 1.86, -.45, .18, .18, 4.72)
            lamp("cabin", x, 1.26, 3.54, span*.224, .16, 3.75)
            for i in range(3):
                wall(rng.choice(("brass","ivory","black")), x+(i-1)*.81, 3.75, 1.05,
                     .74, .58, rng.uniform(.24, .52), .11)
        for j in range(5):
            x = gate + (j-2)*1.93
            wall("metal", x, 3.58, deck+1.4, .88, 5.13, 1.3+2.7*sin((j+1)*tau/12))
            wall(accent, x, 1.01, deck+1.59, .42, .39, 1.+2.7*sin((j+1)*tau/12))
