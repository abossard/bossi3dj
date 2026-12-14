"""Build the SYNTH-BORG fleet in metres. +Y is forward, +X is right, +Z is up."""

from math import cos, sin, tau


VEHICLE_SIZE = {
    "car": (4.6, 8.8, 2.4),
    "transit": (8.5, 22.0, 4.5),
    "freight": (13.0, 30.0, 6.0),
    "ground": (4.6, 8.8, 2.4),
}


class _Mesh:
    def __init__(self):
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


def _loop(mesh, y, x, half_width, low, high, chamfer):
    cut_x = chamfer * half_width
    cut_z = chamfer * (high - low)
    return tuple(mesh.vertex((x + dx, y, z)) for dx, z in (
        (-half_width + cut_x, low),
        (half_width - cut_x, low),
        (half_width, low + cut_z),
        (half_width, high - cut_z),
        (half_width - cut_x, high),
        (-half_width + cut_x, high),
        (-half_width, high - cut_z),
        (-half_width, low + cut_z),
    ))


def _loft(mesh, sections, skin, rear=None, front=None, x=0, chamfer=0.18):
    rings = [_loop(mesh, y, x, width, low, high, chamfer)
             for y, width, low, high in sections]
    for k, (back, forward) in enumerate(zip(rings, rings[1:])):
        colors = skin if isinstance(skin, str) else skin[k]
        for i in range(8):
            j = (i + 1) % 8
            mesh.face((back[i], forward[i], forward[j], back[j]),
                      colors if isinstance(colors, str) else colors[i])
    mesh.face(rings[0], rear or (skin if isinstance(skin, str) else "hull"))
    mesh.face(rings[-1][::-1], front or (skin if isinstance(skin, str) else "hull"))


def _block(mesh, x, y, z, w, length, h, material, bevel=False, tip=None):
    a, b = y - length / 2, y + length / 2
    low, high = z - h / 2, z + h / 2
    if bevel:
        cut = min(w * 0.065, h * 0.32, length * 0.2)
        stations = (
            (a, w / 2 - cut * 0.65, low + cut * 0.37, high - cut * 0.37),
            (a + cut, w / 2, low, high),
            (b - cut, w / 2, low, high),
            (b, w / 2 - cut * 0.65, low + cut * 0.37, high - cut * 0.37),
        )
    else:
        stations = ((a, w / 2, low, high), (b, w / 2, low, high))
    _loft(mesh, stations, material, tip, tip, x=x, chamfer=0.22)


def _lens(mesh, x, y, z, width, height, color, side, sweep=0.015):
    edge = width / 2
    y2 = y - side * sweep
    points = [
        (x - edge, y, z - height / 2),
        (x + edge, y, z - height / 2),
        (x + edge, y, z),
        (x - edge, y, z),
        (x + edge, y2, z + height / 2),
        (x - edge, y2, z + height / 2),
    ]
    ring = tuple(mesh.vertex(point) for point in points)
    lower, upper = ring[:4], (ring[3], ring[2], ring[4], ring[5])
    mesh.face(lower if side < 0 else lower[::-1], color)
    mesh.face(upper if side < 0 else upper[::-1], color)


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
    if detail == 1:
        profile = ((-depth, r1 * 0.84, r2 * 0.84), (0, r1, r2),
                   (0.004, r1 * 0.68, r2 * 0.68), (-depth * 0.25, r1 * 0.51, r2 * 0.51))
        _axial(mesh, center, axis, profile, ("hull", "edge", "black"), 8, "black", light)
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
    _axial(mesh, center, axis, profile, bands, 24, "black", "edge")


def _strip(mesh, x, y0, y1, z, width, material):
    indices = [mesh.vertex(point) for point in (
        (x - width / 2, y0, z),
        (x + width / 2, y0, z),
        (x + width / 2, y1, z),
        (x - width / 2, y1, z),
    )]
    mesh.face(indices, material)


def _car_shell(mesh, ground, detail):
    if detail == 0:
        _loft(mesh, (
            (-0.494, 0.35, -0.32, 0.12),
            (-0.24, 0.5, -0.5, 0.452 if ground else 0.31),
            (0.18, 0.435, -0.34, 0.5),
            (0.494, 0.26, -0.19, 0.02),
        ), ("hull", "panel", ("hull", "panel", "glass", "glass", "glass", "glass", "glass", "panel")),
            "black", "black")
        return
    _loft(mesh, (
        (-0.494, 0.35, -0.268, 0.075),
        (-0.44, 0.432, -0.32, 0.14),
        (-0.27, 0.455, -0.352, 0.17),
        (0.04, 0.414, -0.34, 0.186),
        (0.30, 0.38, -0.26, 0.12),
        (0.458, 0.289, -0.20, 0.035),
        (0.494, 0.234, -0.155, -0.054),
    ), ("black", "panel", "hull", "hull", "panel", "edge"), "black", "black")
    _loft(mesh, (
        (-0.305, 0.25, 0.10, 0.20),
        (-0.184, 0.318, 0.12, 0.417),
        (0.048, 0.303, 0.143, 0.467 if not ground else 0.5),
        (0.177, 0.265, 0.14, 0.398),
        (0.297, 0.213, 0.104, 0.126),
    ), ("glass", ("black", "panel", "glass", "glass", "hull", "glass", "glass", "panel"),
        "glass", "glass"), "panel", "black", chamfer=0.145)
    if not ground:
        _block(mesh, -0.068, -0.003, 0.454, 0.125, 0.073, 0.092, "amber", detail == 2)
    if detail == 1:
        return
    _loft(mesh, (
        (-0.412, 0.249, -0.365, -0.29),
        (-0.323, 0.34, -0.45, -0.27),
        (0.28, 0.285, -0.42, -0.245),
        (0.421, 0.192, -0.24, -0.18),
    ), ("edge", "black", "panel"), chamfer=0.24)
    _loft(mesh, (
        (0.098, 0.107, 0.154, 0.195),
        (0.292, 0.145, 0.103, 0.139),
        (0.443, 0.123, 0.021, 0.067),
    ), ("edge", "panel"))
    for side in (-1, 1):
        x = side * 0.358
        _loft(mesh, (
            (-0.433, 0.081, -0.046, 0.02),
            (-0.386, 0.102, -0.126, 0.106),
            (-0.17, 0.075, -0.132, 0.092),
            (0.082, 0.067, -0.094, 0.065),
            (0.345, 0.052, -0.156, -0.022),
            (0.421, 0.025, -0.144, -0.069),
        ), ("edge", "panel", "hull", "hull", "edge"), x=x)
        _block(mesh, side * 0.29, -0.031, 0.337, 0.041, 0.12, 0.03, "cabin", True)
        _block(mesh, side * 0.288, 0.041, 0.313, 0.044, 0.023, 0.072, "panel", True)
        _block(mesh, side * 0.274, 0.104, 0.293, 0.038, 0.019, 0.12, "edge", True)
        _block(mesh, side * 0.338, 0.034, 0.189, 0.049, 0.085, 0.024, "cabin", True)
        _block(mesh, side * 0.421, -0.004, 0.158, 0.013, 0.19, 0.073, "edge", True)
        for i in range(5):
            _strip(mesh, side * (0.344 + 0.012 * i), -0.29, -0.26, 0.184, 0.004, "ivory")
        _strip(mesh, side * 0.352, 0.265, 0.374, 0.095, 0.0075, "cyan" if not ground else "amber")
        for i in range(4):
            _block(mesh, side * 0.273, -0.424 + 0.018 * i, 0.132, 0.085, 0.006, 0.009, "black")
    if not ground:
        _block(mesh, -0.094, -0.308, 0.189, 0.062, 0.149, 0.062, "panel", True, "amber")
        _block(mesh, 0.046, -0.055, 0.458, 0.041, 0.051, 0.047, "hull", True)
        _block(mesh, 0.195, -0.147, 0.395, 0.028, 0.063, 0.1, "black", True, "blue")


def _car_gear(mesh, ground, detail):
    if detail == 0:
        return
    for side in (-1, 1):
        if ground:
            for y in (-0.27, 0.278):
                center = side * 0.431, y, -0.28
                if detail == 1:
                    profile = ((-0.058, 0.053, 0.21), (0.045, 0.057, 0.22),
                               (0.067, 0.048, 0.199))
                    bands = "black", "panel"
                else:
                    profile = ((-0.066, 0.043, 0.185), (-0.044, 0.059, 0.22),
                               (0.044, 0.059, 0.22), (0.067, 0.052, 0.205),
                               (0.069, 0.037, 0.165), (0.058, 0.024, 0.111))
                    bands = "black", "black", "panel", "edge", "brass"
                _axial(mesh, center, "right" if side > 0 else "left", profile, bands,
                       12 if detail == 1 else 24, "black", "hull")
            continue
        for y in (-0.228, 0.212):
            r = 0.105 if y < 0 else 0.089
            if y < 0:
                _block(mesh, side * 0.388, y, -0.151, 0.224, 0.231, 0.34, "panel", detail == 2)
            _duct(mesh, (side * 0.373, y, -0.496), "lower",
                  r, 0.098 if y < 0 else 0.076, 0.163, detail, "cyan" if y < 0 else "blue")
            if detail == 2:
                _block(mesh, side * 0.436, y, -0.178, 0.09, 0.058, 0.34, "brass", True)
                _block(mesh, side * 0.432, y + 0.023, -0.117, 0.112, 0.041, 0.46, "edge", True)
                _block(mesh, side * 0.382, y, -0.31, 0.204, 0.031, 0.094, "black", True)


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
    if detail == 0:
        _loft(mesh, (
            (-0.494, 0.5, -0.41, 0.28),
            (-0.22, 0.5, -0.5, 0.5),
            (0.295, 0.406, -0.39, 0.45),
            (0.494, 0.226, -0.16, 0.053),
        ), ("panel", "hull", "glass"), "black", "panel")
        return
    _loft(mesh, (
        (-0.494, 0.234, -0.31, 0.24),
        (-0.462, 0.288, -0.401, 0.351),
        (-0.27, 0.421, -0.5, 0.379),
        (0.16, 0.401, -0.4, 0.389),
        (0.321, 0.374, -0.31, 0.31),
        (0.441, 0.293, -0.23, 0.21),
        (0.494, 0.211, -0.137, 0.029),
    ), ("panel", "hull", "panel", "hull", "edge", "hull"), "black", "panel")
    _loft(mesh, (
        (-0.414, 0.255, 0.26, 0.325),
        (-0.28, 0.317, 0.29, 0.474),
        (0.159, 0.328, 0.301, 0.493),
        (0.28, 0.293, 0.232, 0.453),
        (0.441, 0.219, 0.122, 0.206),
    ), ("panel", ("hull", "edge", "glass", "panel", "glass", "panel", "glass", "edge"),
        "glass", "glass"), "black", "glass", chamfer=0.14)
    for side in (-1, 1):
        _block(mesh, side * 0.39, -0.263, -0.07, 0.22, 0.34, 0.455, "hull", detail == 2)
        _block(mesh, side * 0.377, -0.263, 0.242, 0.16, 0.28, 0.053, "edge", detail == 2)
        _duct(mesh, (side * 0.383, -0.488, -0.078), "aft", 0.103, 0.17, 0.068, detail, "cyan")
        _block(mesh, side * 0.235, 0.135, 0.488, 0.068, 0.06, 0.023, "black", detail == 2)
        _block(mesh, side * 0.235, 0.144, 0.497, 0.041, 0.029, 0.006, "amber", detail == 2)
        if detail == 1:
            _block(mesh, side * 0.322, -0.023, 0.398, 0.021, 0.33, 0.026, "cabin")
            continue
        _loft(mesh, (
            (-0.424, 0.055, -0.479, -0.295),
            (-0.274, 0.1, -0.5, -0.272),
            (0.164, 0.091, -0.477, -0.28),
            (0.327, 0.06, -0.377, -0.27),
        ), ("panel", "black", "edge"), x=side * 0.313)
        _duct(mesh, (side * 0.272, 0.236, -0.473), "lower", 0.121, 0.128, 0.16, 2, "blue")
        _block(mesh, side * 0.22, 0.334, 0.32, 0.048, 0.029, 0.074, "cabin", True)
        for i in range(10):
            y = -0.247 + 0.041 * i
            _block(mesh, side * 0.322, y, 0.40, 0.021, 0.025, 0.08,
                   "cabin" if i in (1, 3, 4, 8) else "glass", True)
            _block(mesh, side * 0.327, y + 0.017, 0.398, 0.022, 0.008, 0.109, "edge")
        for i in range(3):
            _block(mesh, side * 0.388, -0.393 + 0.031 * i, 0.285, 0.114, 0.009, 0.03, "black")
        bay_x = side * 0.382
        _block(mesh, bay_x, 0.183, -0.055, 0.094, 0.087, 0.367, "black", True)
        _block(mesh, bay_x + side * 0.047, 0.183, -0.052, 0.012, 0.066, 0.315, "panel", True)
        _block(mesh, bay_x + side * 0.053, 0.183, 0.122, 0.016, 0.059, 0.022, "cabin")
        _block(mesh, bay_x + side * 0.053, 0.181, -0.229, 0.016, 0.074, 0.025, "ivory")
        _block(mesh, side * 0.228, -0.225, 0.477, 0.111, 0.088, 0.025, "black", True)
        for i in range(4):
            _block(mesh, side * 0.229, -0.249 + 0.014 * i, 0.49,
                   0.083, 0.004, 0.004, "edge")
    if detail == 2:
        for y in (-0.166, -0.082, 0.002, 0.086):
            roof = 0.474 + (y + 0.28) * (0.019 / 0.439)
            _block(mesh, 0, y, roof + 0.002, 0.53, 0.01, 0.012, "brass", True)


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


def _freight_shell(mesh, detail):
    if detail == 0:
        _loft(mesh, (
            (-0.494, 0.435, -0.41, 0.276),
            (-0.27, 0.5, -0.5, 0.5),
            (0.161, 0.471, -0.398, 0.475),
            (0.494, 0.242, -0.205, 0.119),
        ), ("panel", "hull", "hull"), "black", "glass")
        return
    _loft(mesh, (
        (-0.494, 0.249, -0.264, 0.196),
        (-0.447, 0.306, -0.36, 0.241),
        (-0.239, 0.46, -0.349, 0.276),
        (0.128, 0.46, -0.361, 0.277),
        (0.322, 0.353, -0.277, 0.219),
        (0.469, 0.246, -0.207, 0.147),
        (0.494, 0.215, -0.143, 0.099),
    ), ("edge", "panel", "black", "hull", "panel", "edge"), "black", "panel")
    _loft(mesh, (
        (0.131, 0.198, 0.195, 0.313),
        (0.211, 0.229, 0.173, 0.384),
        (0.362, 0.193, 0.131, 0.334),
        (0.463, 0.141, 0.089, 0.178),
    ), ("panel", ("black", "panel", "glass", "edge", "hull", "edge", "glass", "panel"),
        "glass"), "hull", "glass")
    for side in (-1, 1):
        x = side * (0.195 if side < 0 else 0.151)
        _loft(mesh, (
            (-0.429, 0.128, 0.197, 0.301),
            (-0.363, 0.151, 0.168, 0.454),
            (-0.254, 0.159, 0.167, 0.5 if side < 0 else 0.456),
            (0.068, 0.144, 0.167, 0.462),
            (0.154, 0.128, 0.19, 0.36),
        ), ("edge", "panel", "hull", "panel"), "black", "hull", x=x, chamfer=0.153)
        _loft(mesh, (
            (-0.462, 0.072, -0.416, 0.215),
            (-0.286, 0.087, -0.5, 0.28),
            (-0.08, 0.087, -0.49, 0.27),
            (0.219, 0.075, -0.406, 0.226),
        ), ("hull", "panel", "hull"), "black", "edge", x=side * 0.413)
        if detail == 1:
            continue
        _duct(mesh, (side * 0.391, -0.493, -0.097), "aft", 0.103, 0.149, 0.029, 2, "cyan")
        _duct(mesh, (side * 0.375, 0.123, -0.48), "lower", 0.116, 0.121, 0.192, 2, "blue")
        _block(mesh, side * 0.381, -0.238, -0.42, 0.193, 0.386, 0.16, "black", True)
        for i in range(5):
            y = -0.31 + i * 0.077
            _block(mesh, x, y, 0.443, 0.267, 0.025, 0.076, "black", True)
            _block(mesh, x + side * 0.13, y + 0.02, 0.374, 0.033, 0.034, 0.172, "edge", True)
            _block(mesh, x + side * 0.155, y + 0.021, 0.337, 0.024, 0.016, 0.038, "cabin", True)
        for i in range(4):
            y = -0.293 + i * 0.091
            _block(mesh, side * 0.456, y, 0.182, 0.056, 0.036, 0.199, "brass", True)
            _block(mesh, side * 0.463, y + 0.024, 0.105, 0.057, 0.056, 0.121, "edge", True)
        _block(mesh, side * 0.214, 0.264, 0.281, 0.051, 0.052, 0.033, "cabin", True)
        _block(mesh, side * 0.274, 0.324, 0.184, 0.071, 0.071, 0.097, "black", True)
        _strip(mesh, side * 0.261, 0.335, 0.423, 0.198, 0.014, "ivory")
    if detail == 2:
        _block(mesh, 0.016, -0.16, 0.306, 0.101, 0.467, 0.06, "edge", True)
        _block(mesh, 0.016, -0.17, 0.268, 0.058, 0.411, 0.039, "black", True)
        _block(mesh, 0.09, 0.096, 0.388, 0.057, 0.058, 0.134, "panel", True)
        _block(mesh, 0.09, 0.096, 0.459, 0.051, 0.043, 0.008, "magenta", True)
        _block(mesh, 0, 0.349, -0.253, 0.316, 0.252, 0.071, "black", True)


def _freight_lamps(mesh, detail):
    for side in (-1, 1):
        _lens(mesh, side * 0.322, -0.5, 0.116, 0.097, 0.12, "tail", -1, 0.013)
        _lens(mesh, side * 0.156, 0.5, 0.001, 0.076, 0.049, "headlamp", 1, 0.014)
        if detail:
            _lens(mesh, side * 0.205, -0.498, -0.109, 0.073, 0.066, "cyan", -1, 0.015)
            _lens(mesh, side * 0.377, -0.488, 0.202, 0.032, 0.058, "amber", -1, 0.009)
        if detail == 2:
            _lens(mesh, side * 0.309, -0.5, 0.038, 0.084, 0.026, "tail", -1, 0.005)
            _lens(mesh, side * 0.23, 0.488, -0.049, 0.027, 0.017, "amber", 1, 0.008)
    _lens(mesh, 0, -0.497, -0.151, 0.055, 0.037, "blue", -1, 0.012)


def vehicle(kind, detail):
    """Return vertices, polygon indices and one material key per polygon.

    Use detail 0 for distant traffic, 1 for street traffic and 2 for a close view.
    Put the centre of a ground vehicle 1.2 m above the street.
    """
    if kind not in VEHICLE_SIZE:
        raise ValueError(f"Unknown vehicle class {kind!r}")
    if detail not in (0, 1, 2):
        raise ValueError(f"Invalid vehicle detail {detail!r}")
    mesh = _Mesh()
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
