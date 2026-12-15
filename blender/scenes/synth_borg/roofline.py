"""Roof compounds in survey metres on the occupied upper surface."""

from math import atan2, cos, sin, sqrt, tau
from random import Random


def build(batch, lot, use, seed, detail):
    """Append a works, residential or market compound. The lane passes through the pad centre."""
    rng = Random(f"{seed}:{lot.id}")
    ax, ay = rng.choice(((1, 0), (0, 1), (-1, 0), (0, -1)))
    angle = atan2(ay, ax)
    width, depth = (lot.width, lot.depth) if ax else (lot.depth, lot.width)
    height = lot.top - lot.bottom
    lane = rng.uniform(8.4, 13.1)
    bank = .486 * width - lane
    shade = rng.choice(("hull", "iron", "industrial"))
    finish = rng.choice(("metal", "edge", "brass"))
    light = rng.choice((("amber", "service"), ("bay", "cabin"), ("amber", "cyan", "magenta"))[use])

    def point(u, v, z):
        return lot.x + ax*u - ay*v, lot.y + ay*u + ax*v, lot.bottom + z

    def block(mat, x, y, low, high, w, d, cut=.15, taper=1., roof="roof"):
        batch.box(mat, *point(x, y, low), w, d, high-low, angle, cut, taper, roof)

    def shell(mat, x, y, low, high, w, d, shape, taper, roof="roof"):
        if shape == "court":
            outline = ((-.5,-.21), (-.45,-.38), (-.31,-.48), (-.12,-.50), (.28,-.49),
                       (.45,-.4), (.50,-.25), (.46,.37), (.34,.5), (-.29,.5), (-.49,.40))
        elif shape == "flue":
            outline = [(cos(tau*i/20)*(.5 if i%2 else .429), sin(tau*i/20)*(.5 if i%2 else .429))
                       for i in range(20)]
        elif shape == "keel":
            outline = ((-.48,-.35), (-.18,-.5), (.28,-.5), (.5,-.16), (.45,.35),
                       (.16,.5), (-.34,.44), (-.5,.26))
        else:
            outline = ((-.5,-.32), (-.32,-.5), (.42,-.5), (.5,-.42), (.5,.21),
                       (.31,.5), (-.44,.5), (-.5,.43))
        batch.prism(mat, [point(x+a*w, y+b*d, 0)[:2] for a,b in outline],
                    lot.bottom+low, high-low, taper=taper, roof=roof)

    def arcade(mat, x, y, radius, length, floor, lift, thickness, hollow):
        n = 10 if use == 2 else 6
        lower, upper = [], []
        for i in range(n + 1):
            t = 2*i/n - 1
            bend = (1-abs(t)) if use == 0 else sqrt(max(0., 1-t*t))
            base = floor + (lift*bend if hollow else 0)
            crown = floor + thickness + lift*(1 if hollow and use == 1 else bend)
            lower.append((x+radius*t, base))
            upper.append((x+radius*t, crown))
        rim = lower + upper[::-1]
        m = len(rim)
        vertices = [point(u, y+v, z) for v in (-length/2, length/2) for u,z in rim]
        faces = [(i, i+m, (i+1)%m+m, (i+1)%m) for i in range(m)]
        skin = [mat if i <= n or i == m-1 else "roof" for i in range(m)]
        for i in range(n):
            face = i, i+1, m-2-i, m-1-i
            faces.extend((face, tuple(k+m for k in reversed(face))))
            skin.extend((mat, mat))
        batch.mesh(vertices, faces, skin)

    def lamp(x, y, z, w, d, mat):
        block("black", x, y, z-2.4, z+.94, w, d, .22, .88, "iron")
        block(finish, x, y, z+.62, z+1.11, w*.74, d*.62, .21, .93, mat)

    def foundation(side, rise):
        """Sample the long walls so the chord of a warped street cannot cut across the lane."""
        u = side * (lane+bank/2)
        cut = rng.uniform(.11, .31)
        taper = rng.uniform(.94, .995)
        n = 9
        ring = []
        for sign in (-1, 1):
            for i in range(n+1):
                t = sign*(2*i/n-1)
                ring.append((sign*bank*(.5-cut*.61*t**12), t*depth*.487))
        m = len(ring)
        vertices = [point(u+x*scale, y*scale, z) for scale,z in ((1, -1.2), (taper, rise)) for x,y in ring]
        faces = [(i,(i+1)%m,(i+1)%m+m,i+m) for i in range(m)]
        materials = [cladding]*m
        for i in range(n):
            slab = i, m-1-i, m-2-i, i+1
            faces.extend((slab, tuple(k+m for k in reversed(slab))))
            materials.extend(("industrial", "roof"))
        batch.mesh(vertices, faces, materials)

    podium = (height*rng.uniform(.36,.46), height*rng.uniform(.28,.40))
    profiles = (("flue", "keel", rng.choice(("flue", "slab")), "shed"),
                ("court", "slab", rng.choice(("court", "keel")), "keel"),
                ("keel", "shed", rng.choice(("court", "slab")), "shed"))[use]
    cladding = ("industrial", "tower", "tower")[use]
    for i, side in enumerate((-1, 1)):
        foundation(side, podium[i])

    gate = depth * rng.uniform(-.31, .27)
    spring = min(12., min(podium)*.58)
    lift = (5.5, 7.5, 10.4)[use]
    shell_depth = depth * rng.uniform(.12, .23)
    thickness = rng.uniform(3.1, 6.2)
    arcade(("industrial", "tower", "panel")[use], 0, gate, lane+13.5, shell_depth,
           spring, lift, thickness, True)

    stacks = []
    sign = rng.choice((-1, 1))
    for i, profile in enumerate(profiles):
        base = podium[i//2]
        side = (-1, -1, 1, 1)[i]
        x = side*(lane+bank*rng.uniform(.436, .564))
        y = sign * (-1 if i in (0, 3) else 1) * depth * rng.uniform(.104,.269)
        fraction = (1., rng.uniform(.51,.85), rng.uniform(.62,.91), rng.uniform(.37,.68))[i]
        rise = (height-base) * fraction
        w = min(bank*.815, max(bank*.36, rise / rng.uniform(1.42, 2.36)))
        d = min(depth*.41, max(w*.9, depth*rng.uniform(.206,.36)))
        top = base + (rise*.775 if i == 0 else rise)
        mat = cladding if i in (0, 2) else shade
        if profile == "shed":
            barrel = min(rise*.63, w*.48)
            arcade(mat, x, y, w/2, d, base-3.8, barrel, top-base+3.8-barrel, False)
        else:
            shell(mat, x, y, base-3.8, top, w, d, profile, rng.uniform(.72,.93))
        stacks.append((x,y,w,d,top))

    x, y, w, d, peak = stacks[0]
    cap = ("flue", "court", "keel")[use]
    band = rng.choice((shade, "panel", "hull"))
    shell(band, x+w*.046, y-d*.054, peak-2.7,
          height, w*.638, d*.62, cap, (.82, .93, .63)[use], "deck")
    if not detail:
        return

    shell("iron", x, y, peak-3.6, peak+.43, w*.875, d*.89, profiles[0], .986)
    for i in (1, 2):
        u, v, a, b, z = stacks[i]
        shell(band, u, v, z-4.8, z+.79, a*.87, b*.88, profiles[i], .96, "deck")
        lamp(u, v, z+.65, min(14, a*.47), min(8, b*.26), light if i == 1 else "service")
    for i in (0, 1):
        side = 2*i - 1
        x = side*(lane+bank*.53)
        z = podium[i]
        shell(shade, x, 0, z-3.4, z+rng.uniform(6, 12), bank*.68, depth*.23,
              ("keel", "court", "slab")[use], .78)
    threshold = spring + lift + thickness
    block("black", 0, gate, threshold-.68, threshold+1.84, lane*.54, shell_depth*.97, .34, .88)

    if detail < 2:
        return
    x, y, w, d, peak = stacks[0]
    if use == 0:
        for j in range(6):
            theta = tau*j/6
            batch.beam(finish, point(x+.474*w*cos(theta), y+.474*d*sin(theta), podium[0]-1.8),
                       point(x+.401*w*cos(theta), y+.401*d*sin(theta), peak-1), 1.59)
    elif use == 1:
        for j in range(3):
            z = podium[0] + (peak-podium[0])*(.19+.31*j)
            shell("deck", x, y, z-.96, z+.72, 1.015*w, 1.06*d, "court", .99)
            shell("hull", x, y, z+.45, z+1.58, .979*w, 1.033*d, "court", 1)
    else:
        x, y, w, d, peak = stacks[3]
        for j in range(3):
            v = y + d*(j-1)*.176
            arcade("metal", x, v, w*.43, d*.087, peak-5.8, 4.8, 1.84, False)
            block(light, x, v, peak+.36, peak+1.19, w*.22, d*.05, .19)

    for i in range(2):
        side = 2*i-1
        px = side*(lane+bank*.59)
        z = podium[i]
        house = depth*.414*side*sign
        lamp(px, house, z, min(13, bank*.28), 5.92, light)
        for j in range(3):
            block("iron", px + (j-1)*2.32, house, z+.85, z+1.65, .35, 5.5)
        for j in (-1, 1):
            batch.beam("hull", point(side*(lane+4.3), gate+j*shell_depth*.29, -.82),
                       point(side*(lane-3.9), gate+j*shell_depth*.29, spring+lift*.97), 2.15)
        block("iron", side*lane, gate, -.96, spring+2.5, 2.11, shell_depth*.92, .22)
        block("black", side*(lane-.97), gate, -.83, 4.84, .65, 6.2, .13)
        block(light, side*(lane-1.29), gate, 3.96, 4.5, .31, 5.8, .12)
    block("brass", 0, gate, threshold+.42, threshold+1.94, lane*.26, shell_depth*.86, .13, .91, "bay")
