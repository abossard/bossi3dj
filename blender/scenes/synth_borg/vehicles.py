"""Build the SYNTH-BORG fleet in metres. +Y is forward, +X is right, +Z is up."""

from math import cos, sin, tau


VEHICLE_SIZE = {
    "car": (4.6, 8.8, 2.4),
    "transit": (8.5, 22.0, 4.5),
    "freight": (13.0, 30.0, 6.0),
    "ground": (4.6, 8.8, 2.4),
}


class _Mesh:
    def __init__(self, detail):
        self.detail = detail
        self.vertices = []
        self.faces = []
        self.materials = []

    def vertex(self, point):
        self.vertices.append(point)
        return len(self.vertices) - 1

    def face(self, indices, material):
        self.faces.append(tuple(indices))
        self.materials.append(material)

    def result(self, kind):
        width, length, height = VEHICLE_SIZE[kind]
        vertices = [(x * width, y * length, z * height) for x, y, z in self.vertices]
        return vertices, self.faces, self.materials


def _curve(stations, k, t):
    a, b = stations[k:k + 2]
    left = stations[max(0, k - 1)]
    right = stations[min(k + 2, len(stations) - 1)]
    step = b[0] - a[0]
    values = []
    for i in range(1, 4):
        slope = (b[i] - a[i]) / step
        u = (a[i] - left[i]) / (a[0] - left[0]) if k else slope
        v = (right[i] - b[i]) / (right[0] - b[0]) if b != right else slope
        begin = 2 * u * slope / (u + slope) if u * slope > 0 else 0
        end = 2 * slope * v / (slope + v) if slope * v > 0 else 0
        values.append(a[i] + (b[i] - a[i]) * t*t*(3 - 2*t)
                      + step*t*(1-t) * ((1-t)*begin - t*end))
    return values


def _section(style, count):
    foot, waist, eave, crown = {
        "hull": (.77, .42, .19, .81),
        "glass": (.86, .23, .22, .56),
        "pod": (.59, .47, .255, .65),
        "tank": (.64, .50, .31, .68),
    }[style]
    half = []
    for i in range(count):
        t, u = i / count, 1 - i / count
        half.append((3*u*u*t*foot + 3*u*t*t + t**3, 3*u*t*t*(waist-eave) + t**3*waist))
    for i in range(count):
        t, u = i / count, 1 - i / count
        half.append((u**3 + 3*u*u*t + 3*u*t*t*crown, u**3*waist + 3*u*u*t*(waist+eave) + 3*u*t*t + t**3))
    return half + [(0., 1.)] + [(-x, z) for x, z in reversed(half[1:])]


def _join(mesh, rings, colors, rear, front, reverse=False):
    for back, forward, color in zip(rings, rings[1:], colors):
        for i in range(len(back)):
            j = (i + 1) % len(back)
            face = back[i], forward[i], forward[j], back[j]
            mesh.face(face[::-1] if reverse else face, color if isinstance(color, str) else color[i])
    mesh.face(rings[0][::-1] if reverse else rings[0], rear)
    mesh.face(rings[-1] if reverse else rings[-1][::-1], front)


def _loft(mesh, stations, skin, x=0, style="hull", ribs=(), rear="black", front="panel"):
    detail = mesh.detail
    count = (3 if style in ("glass", "tank") else 2, 3, 6)[detail]
    steps = (1, 1, 3)[detail]
    section = _section(style, count)
    changes = set()
    for a, b in zip(stations, stations[1:]):
        changes.update(a[0] + (b[0] - a[0]) * i / steps for i in range(steps))
    changes.add(stations[-1][0])
    if detail:
        for y, width, _ in ribs:
            changes.update((y - width, y + width))
            if detail == 2:
                changes.update((y - width * .57, y + width * .57))
    colors, rings = [], []
    previous = None
    k = 0
    for y in sorted(changes):
        if previous is not None and y - previous < .00008:
            continue
        while y > stations[k + 1][0]:
            k += 1
        a, b = stations[k:k + 2]
        width, low, high = _curve(stations, k, (y - a[0]) / (b[0] - a[0]))
        color = skin[k] if not isinstance(skin, str) else skin
        if style == "glass" and detail:
            side = ("black",) * count + ("edge",) + (color,) * (count - 1)
            color = side + side[::-1]
        if detail and previous is not None:
            for centre, span, finish in ribs:
                if abs((previous + y) / 2 - centre) < span:
                    color = finish
                if detail == 2 and abs(centre - y) < span * .6:
                    width = min(.5 - abs(x), width * 1.024)
                    high = min(.5, high + .008)
                    low = max(-.5, low - .006)
        rings.append(tuple(mesh.vertex((x + u*width, y, low + v*(high-low))) for u, v in section))
        if previous is not None:
            colors.append(color)
        previous = y
    _join(mesh, rings, colors, rear, front)


def _rim(mesh, x, y, z, width, height, radius, steps):
    rx, rz = width * radius, height * radius
    ring = []
    for i, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(steps + 1):
            t = (i + j / steps) * tau / 4
            ring.append(mesh.vertex((x + a * (width / 2 - rx) + rx * cos(t), y,
                                     z + b * (height / 2 - rz) + rz * sin(t))))
    return tuple(ring)


def _block(mesh, x, y, z, w, length, h, material, bevel=False, tip=None):
    a, b = y - length / 2, y + length / 2
    if bevel:
        profile = ((a, .88), (a + length * .13, 1), (b - length * .13, 1), (b, .88))
        rings = [_rim(mesh, x, v, z, w*m, h*m, .22, 2) for v, m in profile]
    else:
        rings = [_rim(mesh, x, v, z, w, h, .16, 1) for v in (a, b)]
    _join(mesh, rings, [material] * (len(rings) - 1), tip or material, tip or material)


def _lens(mesh, x, y, z, width, height, color, side, depth=0.015):
    depth = max(depth, .012)
    if mesh.detail == 0:
        profile = ((depth, 1.08), (0, 1.0))
        colors = ("black",)
    elif mesh.detail == 1:
        profile = ((depth, 1.19), (0, 1.15), (.00078, 1.0))
        colors = "black", "edge"
    else:
        profile = ((depth, 1.21), (.0021, 1.22), (0, 1.16), (.00015, 1.045), (.00082, 1.0))
        colors = "black", "panel", "edge", "black"
    rings = [_rim(mesh, x, y - side * d, z, width * scale, height * scale, .172, (1, 2, 4)[mesh.detail])
             for d, scale in profile]
    _join(mesh, rings, colors, "black", color, reverse=side < 0)


def _axial(mesh, center, axis, profile, bands, sides, start, end):
    x, y, z = center
    rings = []
    for depth, radius_1, radius_2 in profile:
        ring = []
        for i in range(sides):
            angle = tau * i / sides
            a, b = radius_1 * cos(angle), radius_2 * sin(angle)
            if axis == "aft":
                point = x + a, y - depth, z + b
            elif axis == "lower":
                point = x + a, y - b, z - depth
            elif axis == "right":
                point = x + depth, y + a, z + b
            else:
                point = x - depth, y - a, z + b
            ring.append(mesh.vertex(point))
        rings.append(ring)
    mesh.face(rings[0][::-1], start)
    for k, (outer, inner) in enumerate(zip(rings, rings[1:])):
        for i in range(sides):
            j = (i + 1) % sides
            mesh.face((outer[i], outer[j], inner[j], inner[i]), bands[k])
    mesh.face(rings[-1], end)


def _duct(mesh, center, axis, r1, r2, depth, detail, light):
    if detail == 0:
        _axial(mesh, center, axis, ((-depth, r1*.86, r2*.86), (.004, r1*.78, r2*.78)),
               ("panel",), 8, "black", "black")
        return
    if detail == 1:
        profile = ((-depth, r1 * 0.84, r2 * 0.84), (0, r1, r2),
                   (0.004, r1 * 0.68, r2 * 0.68), (-depth * 0.25, r1 * 0.51, r2 * 0.51))
        _axial(mesh, center, axis, profile, ("hull", "edge", "black"), 12, "black", light)
        return
    profile = (
        (-depth, r1 * 0.76, r2 * 0.76),
        (-depth * 0.72, r1 * 0.9, r2 * 0.9),
        (-depth * 0.16, r1, r2),
        (0, r1 * 0.94, r2 * 0.94),
        (0.004, r1 * 0.78, r2 * 0.78),
        (-depth * 0.68, r1 * 0.62, r2 * 0.62),
        (-depth * 0.71, r1 * 0.55, r2 * 0.55),
        (-depth * 0.70, r1 * 0.43, r2 * 0.43),
        (-depth * 0.64, r1 * 0.295, r2 * 0.295),
    )
    bands = ("hull", "panel", "edge", "black", "brass", light, "black", "panel")
    _axial(mesh, center, axis, profile, bands, 32, "black", "edge")


def _car_exhaust(mesh, side):
    x, z = side * .258, -.286
    profile = (
        (-.411, .77, .91), (-.460, .98, 1.01), (-.4859, 1.05, 1.05),
        (-.4886, .94, .94), (-.4886, .76, .79), (-.4826, .69, .72),
        (-.4655, .62, .63),
    )
    bands = ("black", "hull", "panel", "edge", "black", "iron")
    rings = [_rim(mesh, x, y, z, .114 * w, .108 * h, .24, 3 if mesh.detail == 2 else 1)
             for y, w, h in profile]
    _join(mesh, rings, bands, "black", "black", reverse=True)
    vanes = (-.021, 0., .021) if mesh.detail == 2 else (0.,)
    for offset in vanes:
        _block(mesh, x, -.475 + offset * .11, z + offset, .091, .013, .009, "panel", mesh.detail == 2)
    if mesh.detail == 2:
        for offset in (-.051, .051):
            _axial(mesh, (x + offset, -.485, z + .023), "aft",
                   ((-.008, .0076, .013), (.0018, .006, .010), (.0031, .0035, .006)),
                   ("iron", "edge"), 10, "black", "black")


def _car_shell(mesh, ground, detail):
    width = .421 if ground else .399
    _loft(mesh, (
        (-.491, .337, -.261, .088),
        (-.435, .433, -.313, .147),
        (-.285, .455, -.356, .189),
        (-.033, width, -.346, .184),
        (.226, width, -.32, .123),
        (.394, .348, -.239, .078),
        (.465, .294, -.192, .022),
        (.491, .242, -.157, -.024),
    ), ("black", "panel", "hull", "hull", "panel", "panel", "edge"), front="black")
    if ground:
        canopy = ((-.392, .255, .07, .134), (-.319, .312, .094, .401), (-.139, .343, .119, .5),
                  (.083, .324, .105, .467), (.224, .279, .095, .304), (.311, .238, .059, .095))
        seals = ((-.285, .009, "panel"), (-.138, .009, "hull"), (.038, .012, "hull"), (.165, .009, "black"))
    else:
        canopy = ((-.341, .251, .087, .167), (-.194, .313, .095, .378), (-.028, .326, .105, .464),
                  (.119, .291, .096, .422), (.208, .261, .09, .301), (.324, .184, .059, .102))
        seals = ((-.233, .009, "panel"), (-.105, .006, "edge"), (.087, .012, "hull"), (.221, .007, "black"))
    _loft(mesh, canopy, "glass", style="glass", ribs=seals, front="black")
    _loft(mesh, (
        (-.391, .253, -.351, -.216), (-.318, .329, -.422, -.217),
        (.122, .308, -.406, -.216), (.341, .247, -.325, -.18), (.422, .202, -.202, -.138),
    ), ("edge", "black", "black", "panel"))
    if not ground:
        _block(mesh, -.068, -.003, .435, .153, .092, .08, "black", detail == 2)
        _block(mesh, -.068, -.003, .454, .125, .073, .092, "amber", detail == 2)
    if not detail:
        return
    for side in (-1, 1):
        _loft(mesh, (
            (-.453, .027, -.031, .073), (-.347, .084, -.21, .127),
            (-.199, .094, -.268, .151), (.093, .062, -.202, .09),
            (.288, .059, -.177, .021), (.405, .023, -.123, -.048),
        ), ("edge", "hull", "panel", "hull", "edge"), x=side*.361, style="pod")
        _block(mesh, side*.364, -.087, .075, .051, .132, .048, "cabin")
        if detail == 2:
            _block(mesh, side*.357, -.092, .042, .064, .171, .041, "black", True)
            _block(mesh, side*.389, .038, .071, .045, .075, .044, "edge", True)
            _block(mesh, side*.322, .334, .014, .037, .094, .026, "amber" if ground else "cyan", True)
            for i in range(4):
                _block(mesh, side*.237, -.407 + .02*i, .118 + .014*i, .125, .008, .027, "black")
            for i in range(3):
                _block(mesh, side*(.327 + .018*i), -.31, .122 - i*.012, .006, .061, .026, "ivory")
    if detail == 2:
        _loft(mesh, ((.233, .087, .081, .153), (.301, .115, .072, .132),
                     (.392, .102, .044, .085), (.453, .076, .002, .041)), "panel", front="edge")
        if not ground:
            _block(mesh, -.094, -.308, .189, .062, .149, .062, "panel", True, "amber")
            _block(mesh, .195, -.147, .354, .028, .063, .182, "black", True, "blue")


def _car_gear(mesh, ground, detail):
    for side in (-1, 1):
        if ground:
            for y in (-.27, .278):
                center = side*.431, y, -.28
                profile = ((-.072, .05, .203), (.047, .06, .22), (.069, .047, .173))
                bands = "black", "hull"
                if detail == 2:
                    profile = ((-.08, .05, .183), (-.054, .06, .22), (.039, .06, .22),
                               (.061, .054, .198), (.069, .042, .155), (.052, .034, .124),
                               (.057, .017, .063), (.061, .015, .055))
                    bands = "black", "black", "black", "edge", "panel", "black", "brass"
                _axial(mesh, center, "right" if side > 0 else "left", profile, bands,
                       (8, 16, 32)[detail], "black", "hull")
                if detail:
                    _loft(mesh, ((y-.083, .031, -.213, -.143), (y-.047, .074, -.157, .017),
                                 (y, .079, -.086, .056), (y+.051, .072, -.147, .023),
                                 (y+.087, .032, -.231, -.122)), "panel", x=side*.418, style="pod")
            continue
        _loft(mesh, (
            (-.397, .036, -.24, -.096), (-.311, .095, -.385, -.02),
            (-.236, .111, -.401, .052), (-.109, .064, -.362, -.077),
            (.081, .052, -.29, -.092), (.208, .091, -.393, -.032),
            (.282, .076, -.331, -.103), (.343, .033, -.205, -.126)
        ), ("edge", "hull", "panel", "black", "panel", "hull", "edge"), x=side*.389, style="pod",
            ribs=((-0.291, .007, "edge"), (-.143, .006, "brass"), (.238, .006, "edge")))
        if detail:
            _car_exhaust(mesh, side)
        for y, radius, length, color in ((-.228, .105, .098, "cyan"), (.212, .089, .076, "blue")):
            _duct(mesh, (side*.373, y, -.496), "lower", radius, length, .163, detail, color)
            if detail == 2:
                _block(mesh, side*.436, y, -.191, .083, .058, .299, "brass", True)
                _block(mesh, side*.432, y+.023, -.174, .104, .041, .37, "edge", True)


def _car_lamps(mesh, ground, detail):
    for side in (-1, 1):
        _lens(mesh, side * 0.184, -0.5, -0.083, 0.16, 0.087, "tail", -1, 0.011)
        _lens(mesh, side * 0.162, 0.5, -0.071, 0.083, 0.05, "headlamp", 1, 0.01)
        if detail == 2:
            _lens(mesh, side * 0.254, -0.495, 0.014, 0.07, 0.052, "amber", -1, 0.012)
            _lens(mesh, side * 0.158, -0.499, -0.17, 0.056, 0.024, "tail", -1, 0.004)
            _lens(mesh, side * 0.096, 0.499, -0.103, 0.016, 0.036, "white", 1, 0.003)
    if not ground:
        _lens(mesh, 0, -0.497, -0.192, 0.13, 0.048, "cyan", -1, 0.012)


def _transit_shell(mesh, detail):
    _loft(mesh, (
        (-.491, .306, -.277, .209), (-.459, .343, -.36, .298),
        (-.363, .395, -.441, .356), (-.257, .421, -.5, .372),
        (.122, .413, -.427, .372), (.281, .392, -.318, .303),
        (.388, .341, -.251, .217), (.456, .279, -.218, .112), (.491, .219, -.154, .034),
    ), ("black", "hull", "panel", "panel", "hull", "hull", "panel", "edge"),
        ribs=((-0.378, .005, "edge"), (-.113, .004, "black"), (.257, .006, "hull")))
    frames = [(-.331, .005, "edge"), (.223, .01, "black"), (.382, .005, "panel")]
    if detail == 2:
        frames.extend((y, .004, "brass") for y in (-.166, -.082, .002, .086))
    _loft(mesh, (
        (-.445, .207, .167, .25), (-.361, .29, .172, .40), (-.241, .34, .191, .481),
        (.054, .344, .187, .5), (.171, .321, .179, .483), (.291, .292, .143, .41),
        (.384, .246, .099, .272), (.45, .176, .059, .119),
    ), ("panel", "glass", "glass", "glass", "glass", "glass", "glass"), style="glass",
        ribs=frames, front="glass")
    for side in (-1, 1):
        _loft(mesh, (
            (-.439, .088, -.262, .158), (-.409, .11, -.321, .233),
            (-.327, .117, -.35, .287), (-.198, .114, -.334, .259),
            (-.082, .09, -.273, .179), (.064, .045, -.209, .086),
            (.144, .018, -.126, .023),
        ), ("black", "edge", "hull", "panel", "hull", "panel"), x=side*.383, style="pod",
            ribs=((-0.349, .007, "edge"), (-.251, .005, "black"), (-.143, .006, "brass")))
        _duct(mesh, (side*.383, -.488, -.078), "aft", .103, .17, .068, detail, "cyan")
        _loft(mesh, (
            (-.421, .05, -.413, -.236), (-.277, .094, -.5, -.191),
            (.078, .101, -.481, -.172), (.205, .096, -.46, -.199),
            (.344, .044, -.291, -.158)
        ), ("hull", "black", "panel", "edge"), x=side*.313, style="pod")
        _duct(mesh, (side*.272, .236, -.473), "lower", .121, .128, .16, detail, "blue")
        if detail:
            _block(mesh, side*.382, .183, -.055, .094, .087, .367, "black", detail == 2)
            _block(mesh, side*.429, .183, -.052, .012, .066, .315, "panel")
            _block(mesh, side*.427, .183, .122, .032, .059, .022, "cabin")
            _block(mesh, side*.421, .181, -.229, .044, .074, .025, "ivory")
            _loft(mesh, ((-.317, .018, .279, .338), (-.213, .044, .255, .443),
                         (.123, .044, .254, .445), (.209, .016, .225, .339)),
                  "panel", x=side*.295, style="pod")
            _block(mesh, side*.235, .135, .43, .068, .06, .123, "black", detail == 2)
            _block(mesh, side*.235, .144, .494, .041, .029, .012, "amber")
        if detail == 2:
            for i in range(10):
                y = -.247 + .041*i
                _block(mesh, side*.321, y, .393, .045, .031, .078,
                       "cabin" if i in (1, 3, 4, 8) else "glass", True)
                _block(mesh, side*.323, y+.018, .386, .04, .004, .118, "edge")
            for i in range(4):
                _block(mesh, side*.385, -.36 + .033*i, .252, .092, .012, .032, "black", True)
            _block(mesh, side*.188, -.229, .416, .112, .097, .067, "black", True)
            for i in range(4):
                _block(mesh, side*.192, -.252 + .015*i, .453, .095, .005, .009, "edge")


def _transit_lamps(mesh, detail):
    for side in (-1, 1):
        _lens(mesh, side * 0.290, -0.5, 0.122, 0.095, 0.105, "tail", -1, 0.021)
        _lens(mesh, side * 0.139, 0.5, -0.043, 0.102, 0.049, "headlamp", 1, 0.014)
        if detail:
            _lens(mesh, side * 0.19, -0.497, 0.107, 0.038, 0.039, "amber", -1, 0.012)
            _lens(mesh, side * 0.143, -0.498, -0.164, 0.071, 0.033, "blue", -1, 0.018)
        if detail == 2:
            _lens(mesh, side * 0.174, 0.497, -0.094, 0.04, 0.023, "white", 1, 0.007)
    _lens(mesh, 0, -0.5, 0.06, 0.215, 0.027, "tail", -1, 0.018)


def _freight_fittings(mesh, side):
    _loft(mesh, (
        (-.318, .017, .012, .102), (-.266, .043, -.015, .158),
        (-.062, .045, .003, .155), (.113, .014, .044, .095),
    ), ("black", "iron", "panel"), x=side * .443, style="pod")
    axis = "right" if side > 0 else "left"
    for y, z, w, h in ((-.258, .085, .028, .061), (-.099, .101, .017, .042), (.065, .077, .022, .054)):
        _axial(mesh, (side * .436, y, z), axis,
               ((-.016, w * .82, h * .86), (.024, w, h), (.034, w * .82, h * .79),
                (.044, w * .65, h * .61), (.048, w * .57, h * .53), (.040, w * .36, h * .34),
                (.043, w * .26, h * .25)),
               ("black", "iron", "panel", "edge", "black", "brass"), 16, "hull", "panel")
    for low, high, z in ((-.252, -.102, .084), (-.098, .054, .075)):
        length = high - low
        _axial(mesh, (side * .475, high, z), "aft",
               ((0, .0047, .012), (length * .16, .0047, .012), (length * .22, .0031, .008),
                (length * .77, .0031, .008), (length * .83, .0046, .012), (length, .0046, .012)),
               ("iron", "edge", "brass", "edge", "iron"), 10, "black", "black")


def _freight_shell(mesh, detail):
    _loft(mesh, (
        (-.491, .269, -.279, .217), (-.443, .336, -.334, .257),
        (-.252, .456, -.378, .288), (.084, .46, -.356, .281),
        (.244, .409, -.336, .248), (.366, .314, -.265, .19),
        (.463, .253, -.198, .132), (.491, .211, -.147, .074),
    ), ("edge", "hull", "black", "hull", "panel", "hull", "edge"))
    _loft(mesh, ((.093, .173, .154, .249), (.194, .233, .139, .374),
                 (.287, .217, .116, .387), (.359, .188, .094, .337), (.46, .142, .063, .142)),
          ("panel", "glass", "glass", "glass"), style="glass", ribs=((.225, .009, "edge"), (.355, .008, "hull")))
    for side in (-1, 1):
        x = -.194 if side < 0 else .157
        cap = .5 if side < 0 else .455
        straps = tuple((-.312 + i*.09, .009, "black" if i % 2 else "edge") for i in range(5))
        _loft(mesh, (
            (-.429, .09, .19, .299), (-.384, .138, .131, cap-.053),
            (-.25, .153, .12, cap), (.056, .148, .128, cap-.024),
            (.13, .117, .163, .354), (.152, .082, .191, .282),
        ), ("black", "panel", "hull", "panel", "edge"), x=x, style="tank", ribs=straps)
        _loft(mesh, (
            (-.469, .091, -.351, .197), (-.416, .105, -.452, .226),
            (-.272, .109, -.5, .266), (-.085, .103, -.489, .251),
            (.142, .092, -.429, .196), (.227, .077, -.335, .115), (.286, .034, -.214, .035)
        ), ("black", "edge", "hull", "panel", "hull", "panel"), x=side*.391, style="pod",
            ribs=((-0.38, .009, "brass"), (-.161, .011, "edge"), (.029, .01, "black")))
        _duct(mesh, (side*.391, -.493, -.097), "aft", .103, .149, .029, detail, "cyan")
        if detail:
            _duct(mesh, (side*.375, .123, -.48), "lower", .116, .121, .192, detail, "blue")
            _block(mesh, side*.214, .264, .281, .057, .052, .056, "cabin", detail == 2)
        if detail == 2:
            for i in range(5):
                y = -.312 + i*.09
                _block(mesh, x + side*.139, y, .305, .039, .033, .158, "edge", True)
                _block(mesh, x + side*.157, y, .302, .019, .019, .044, "cabin")
            _freight_fittings(mesh, side)
            _block(mesh, side*.237, .339, .189, .02, .122, .021, "ivory")
            _block(mesh, side*.27, .303, .176, .078, .066, .092, "black", True)
    if detail:
        _block(mesh, -.018, -.158, .282, .097, .467, .084, "edge", detail == 2)
        _block(mesh, -.018, -.17, .325, .049, .399, .04, "black", detail == 2)
    if detail == 2:
        _block(mesh, .085, .088, .334, .063, .068, .149, "panel", True)
        _block(mesh, .085, .088, .411, .041, .046, .009, "magenta")
        _block(mesh, 0, .349, -.244, .286, .212, .091, "black", True)


def _freight_lamps(mesh, detail):
    for side in (-1, 1):
        _lens(mesh, side * 0.322, -0.5, 0.116, 0.097, 0.12, "tail", -1, 0.043)
        _lens(mesh, side * 0.156, 0.5, 0.001, 0.076, 0.049, "headlamp", 1, 0.014)
        if detail:
            _lens(mesh, side * 0.205, -0.498, -0.109, 0.073, 0.066, "cyan", -1, 0.015)
            _lens(mesh, side * 0.377, -0.488, 0.202, 0.032, 0.058, "amber", -1, 0.034)
        if detail == 2:
            _lens(mesh, side * 0.309, -0.5, 0.038, 0.084, 0.026, "tail", -1, 0.005)
            _lens(mesh, side * 0.23, 0.488, -0.049, 0.027, 0.017, "amber", 1, 0.008)
    _lens(mesh, 0, -0.497, -0.151, 0.055, 0.037, "blue", -1, 0.012)


def lamp_mounts(points,faces,materials):
    mounts={}
    for face,material in zip(faces,materials):
        if material not in ("tail","headlamp"):continue
        x,y,z=(sum(axis)/len(face) for axis in zip(*(points[i] for i in face)))
        key=material+("_left" if x<0 else "_right")
        if key not in mounts or abs(x)>abs(mounts[key][0]):
            mounts[key]=(x,y,z)
    return mounts


def vehicle(kind, detail):
    """Return vertices, polygon indices and one material key per polygon.

    Use detail 0 for distant traffic, 1 for street traffic and 2 for a close view.
    Put the centre of a ground vehicle 1.2 m above the street.
    """
    if kind not in VEHICLE_SIZE:
        raise ValueError(f"Unknown vehicle class {kind!r}")
    if detail not in (0, 1, 2):
        raise ValueError(f"Invalid vehicle detail {detail!r}")
    mesh = _Mesh(detail)
    if kind in ("car", "ground"):
        ground = kind == "ground"
        _car_shell(mesh, ground, detail)
        _car_gear(mesh, ground, detail)
        _car_lamps(mesh, ground, detail)
    elif kind == "transit":
        _transit_shell(mesh, detail)
        _transit_lamps(mesh, detail)
    else:
        _freight_shell(mesh, detail)
        _freight_lamps(mesh, detail)
    return mesh.result(kind)
