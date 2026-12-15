"""Build the Night Exchange in absolute planar metres."""

from math import cos, hypot, radians, sin, sqrt, tau


CENTRE = (120.0, -120.0)


class _Exchange:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, vertices, faces, materials):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset + v for v in face) for face in faces)
        if isinstance(materials, str):
            self.materials.extend([materials] * len(faces))
        else:
            self.materials.extend(materials)

    def box(self, x, y, z, width, depth, height, material, angle=0):
        c, s = cos(angle), sin(angle)
        r=min(.34,width*.11,depth*.11,height*.23)
        outline=[]
        for i,(a,b) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            if r<.048:
                outline.append((a*width/2,b*depth/2))
            else:
                for j in range(4):
                    theta=tau*((i+2)+j/3)/4
                    outline.append((a*(width/2-r)+r*cos(theta),b*(depth/2-r)+r*sin(theta)))
        vertices=[(x+u*c-v*s,y+u*s+v*c,z+w) for w in (-height/2,height/2) for u,v in outline]
        n=len(outline)
        faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        faces.extend((tuple(reversed(range(n))),tuple(range(n,2*n))))
        self.add(vertices,faces,material)

    def tube(self, a, b, radius, material, sides=10, end_radius=None):
        dx, dy, dz = (v - u for u, v in zip(a, b))
        level = hypot(dx, dy)
        length = sqrt(dx * dx + dy * dy + dz * dz)
        u = (dy / level, -dx / level, 0) if level > 1e-8 else (1, 0, 0)
        v = ((dy * u[2] - dz * u[1]) / length, (dz * u[0] - dx * u[2]) / length,
             (dx * u[1] - dy * u[0]) / length)
        if radius>=.08:sides=max(sides,14 if radius<1 else 20)
        vertices = []
        for point, r in ((a, radius), (b, end_radius if end_radius is not None else radius)):
            for i in range(sides):
                angle = tau * i / sides
                vertices.append(tuple(value + r * (x * cos(angle) + y * sin(angle))
                                      for value, x, y in zip(point, u, v)))
        faces = [tuple(range(sides - 1, -1, -1))]
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((i, j, j + sides, i + sides))
        faces.append(tuple(range(sides, 2 * sides)))
        self.add(vertices, faces, material)

    def wall(self, x, y, start, end, profile, materials, caps="black"):
        count = max(3, round((end - start) / 4.5))
        angle_start = radians(start)
        increment = radians(end - start) / count
        vertices = [(x + radius * cos(angle_start + increment * i),
                     y + radius * sin(angle_start + increment * i), z)
                    for i in range(count + 1) for radius, z in profile]
        span = len(profile)
        faces, keys = [tuple(range(span))], [caps]
        for i in range(count):
            for j in range(span):
                k = (j + 1) % span
                faces.append((i * span + j, (i + 1) * span + j, (i + 1) * span + k, i * span + k))
                keys.append(materials if isinstance(materials, str) else materials[j])
        faces.append(tuple((count + 1) * span - 1 - i for i in range(span)))
        keys.append(caps)
        self.add(vertices, faces, keys)

    def band(self, center, a, b, inner, outer, low, high, fascia, lip="edge", bevel=0.8):
        bevel = min(bevel, (high - low) * 0.28, (outer - inner) * 0.27)
        profile = (
            (inner, low), (outer - bevel, low), (outer, low + bevel),
            (outer, high - bevel), (outer - bevel, high), (inner, high),
        )
        self.wall(*center, a, b, profile, ("black", lip, fascia, lip, "panel", "black"))


def _arc_point(center, radius, degrees):
    angle = radians(degrees)
    return center[0] + radius * cos(angle), center[1] + radius * sin(angle)


def _façade(exchange, center, start, end, outer, low, high, phase):
    height = high - low
    for k, a in enumerate(range(start + 3, end - 2, 6)):
        x, y = _arc_point(center, outer + 0.24, a)
        angle = radians(a + 90)
        footing = low + height * 0.13
        exchange.box(x, y, footing + height * 0.37, 1.06, 0.83, height * 0.74,
                     "edge" if k % 4 == 0 else "panel", angle)
        if (k + phase) % 3 == 0:
            exchange.box(x, y, low + height * 0.78, 3.6, 0.83, 0.64,
                         "service" if (k + phase) % 6 == 0 else "glass", angle)
        if (k + phase) % 11 == 0:
            vx, vy = _arc_point(center, outer + 0.78, a)
            exchange.box(vx, vy, low + height * 0.58, 2.5, 1.6, 2.7, "black", angle)
            for slit in range(3):
                exchange.box(vx, vy, low + height * 0.58 - 0.71 + slit * 0.68,
                             2.17, 1.66, 0.19, "edge", angle)


def _decks(exchange):
    tiers = (
        (126, 408, 36, 72.5, -2, 18, "hull"),
        (123, 413, 43, 70.5, 18, 32, "tower"),
        (135, 403, 48, 69.0, 34, 48, "black"),
        (121, 417, 43, 74.5, 47, 50, "panel"),
        (127, 367, 47, 68.8, 51, 69, "tower"),
        (141, 421, 48, 71.5, 69, 77, "panel"),
        (130, 405, 49, 65.8, 80, 103, "tower"),
        (134, 402, 47, 66.7, 100, 110, "hull"),
    )
    for k, (a, b, inner, outer, low, high, mat) in enumerate(tiers):
        exchange.band(CENTRE, a, b, inner, outer, low, high, mat)
        if high - low >= 12:
            _façade(exchange, CENTRE, a, b, outer, low, high, k)
    for i, (z, r, a, b) in enumerate((
        (30.7, 71, 124, 199), (33.6, 69.3, 238, 403), (50.8, 74.9, 145, 252),
        (66.5, 69, 258, 367), (76.1, 71.9, 142, 253), (102.4, 67.1, 287, 401),
    )):
        exchange.band(CENTRE, a, b, r - 0.36, r, z, z + (0.42 if i % 2 else 0.26),
                      "route" if i in (0, 2, 4) else "service", "black", 0.035)
    for a in (137, 164, 191, 223, 260, 308, 352, 391):
        x, y = _arc_point(CENTRE, 70.0, a)
        ix, iy = _arc_point(CENTRE, 65.6, a)
        exchange.box(x, y, 28, 4.9, 5.5, 54, "hull", radians(a + 90))
        exchange.tube((x, y, 44), (ix, iy, 80), 1.55, "edge", sides=6)
        exchange.box(ix, iy, 78, 6.2, 4.3, 4.0, "panel", radians(a + 90))
        exchange.box(x, y, 42.6, 2.4, 5.62, 1.1, "service", radians(a + 90))


def _drum(exchange):
    tiers = (
        ((121.0, -122.0), 132, 404, 38, 62.8, 105, 134, "tower"),
        ((122.0, -124.0), 143, 392, 33, 60.2, 136, 154, "tower"),
        ((120.0, -126.0), 131, 394, 34, 63.5, 152, 157, "hull"),
        ((119.0, -126.0), 139, 383, 33, 56.0, 158, 180, "tower"),
        ((117.0, -129.0), 134, 375, 27, 52.7, 181, 206, "tower"),
        ((119.0, -133.0), 161, 388, 23, 47.0, 207, 228, "tower"),
        ((127.0, -134.0), 157, 395, 20, 41.1, 229, 245, "hull"),
        ((134.0, -135.0), 151, 396, 18, 30.5, 246, 260, "tower"),
    )
    for i, (center, a, b, inner, outer, low, high, material) in enumerate(tiers):
        exchange.band(center, a, b, inner, outer, low, high, material, bevel=1.2)
        _façade(exchange, center, a, b, outer, low, high, i)
        if i not in (0, 2, 6):
            exchange.band(center, a + 3, b - 3, outer - 1.9, outer + 0.7,
                          low - 1.8, low + 1.28, "edge")
        if i in (1, 3, 5):
            exchange.band(center, a + 26, b - 9, outer - 0.26, outer + 0.45,
                          high - 2.6, high - 2.12, "route" if i == 3 else "service", "black", 0.04)
    exchange.band((106, -137), 143, 334, 43, 58, 205.6, 211.2, "panel", "hull", 0.56)
    exchange.band((136, -126), 236, 396, 32, 46, 231, 234.8, "edge", "black", 0.51)
    exchange.band((134, -138), 175, 366, 22, 37, 247, 253, "panel", "edge")
    exchange.band((134, -138), 245, 360, 36.88, 37.3, 251.15, 251.62, "service", "black", 0.045)
    exchange.tube((131, -139, 70), (131, -139, 255), 30.0, "hull", sides=12, end_radius=23.5)
    exchange.tube((136, -141, 249), (136, -141, 268), 20.4, "panel", sides=12, end_radius=17.1)
    crown = (139, -134)
    exchange.band(crown, 207, 416, 17, 33.5, 252.2, 259.6, "black", "hull", 1.45)
    exchange.box(139, -130, 259.6, 43, 30, 3.3, "black", radians(12))
    exchange.box(142, -130, 261.6, 37, 26, 1.2, "hull", radians(12))
    for x in (123, 127.5, 136.5, 145.5, 151, 155.5):
        y = -130 + (x - 139) * 0.21
        exchange.box(x, y, 262.53, 1.05, 25.4, 0.78, "panel", radians(12))
    for x in (129, 149):
        y = -115.9 + (x - 139) * 0.21
        exchange.box(x, y, 259.8, 6.2, 0.7, 0.94, "black", radians(12))
        for dx in (-1.75, 1.75):
            exchange.box(x + dx, y + 0.36, 259.79, 1.32, 0.11, 0.18, "amber", radians(12))
        exchange.tube((x, y - 2.3, 262), (x, y - 2.3, 264.45), 0.41, "edge", sides=8)
        exchange.tube((x, y - 2.3, 264.2), (x, y - 2.3, 264.75), 0.48, "tail", sides=8)
    exchange.tube((139, -140, 263), (139, -140, 291), 11.5, "hull", sides=10, end_radius=5.5)
    exchange.tube((139, -140, 289), (139, -140, 319.4), 2.3, "edge", sides=10, end_radius=0.68)
    exchange.tube((139, -140, 318.8), (139, -140, 320), 0.8, "amber", sides=8, end_radius=0.49)
    for x, y, z in ((147, -152, 281), (127, -137, 283), (130.6, -144, 309)):
        exchange.tube((x, y, z - 12), (x, y, z), 0.45, "panel", sides=7)
        exchange.tube((x, y, z - 0.35), (x, y, z + 0.42), 0.46, "tail", sides=7)
        exchange.tube((139, -140, z - 16), (x, y, z - 5), 0.38, "edge", sides=6)


def _recess(exchange):
    exchange.box(120, -110, 109, 41, 11, 153, "black")
    exchange.box(120, -105.7, 112, 24, 6, 126, "panel")
    exchange.box(120, -105.1, 92, 15.6, 6, 94.5, "black")
    exchange.box(120, -91, 72.25, 68, 36, 7, "black")
    exchange.box(120, -67, 73.25, 76, 24.0, 5, "panel")
    exchange.box(120, -70, 87.8, 57, 20, 5.4, "edge")
    exchange.box(120, -70, 84.9, 54, 20, 0.8, "black")
    for x, width in ((103, 11), (116, 8), (130, 12), (139, 4)):
        exchange.box(x, -62.3, 80.4, width, 2.6, 2.8, "glass")
        exchange.box(x - width * 0.21, -60.92, 79.8, width * 0.24, 0.17, 0.18, "bay")
    for x, cap in ((101.8, 196), (140.4, 179)):
        exchange.box(x, -96.1, (cap + 32) / 2, 10.8, 8.4, cap - 32, "black")
        exchange.box(x, -100.7, (cap + 32) / 2, 12.3, 2.4, cap - 24, "hull")
        for dx in (-5.2, 5.2):
            exchange.box(x + dx, -90.4, (cap + 29) / 2, 1.75, 4.45, cap - 29, "edge")
            exchange.tube((x + dx * 0.57, -87.9, 34), (x + dx * 0.57, -87.9, cap),
                          0.48, "brass", sides=8)
        for z in range(37, cap, 16):
            exchange.box(x, -89.4, z, 10.7, 2.4, 1.2, "panel")
            exchange.box(x, -88.14, z - 0.41, 3.05, 0.21, 0.19, "service")
        cage = 107 if x < 120 else 143
        exchange.box(x, -93.2, cage, 8.4, 8.5, 10.8, "hull")
        exchange.box(x, -88.9, cage + 1.2, 6.2, 0.45, 4.3, "glass")
        exchange.box(x, -88.63, cage - 2.8, 2.05, 0.24, 0.14, "bay")
        exchange.box(x, -94.5, cap, 15.7, 12.1, 4.5, "panel")
        exchange.box(x, -89.2, cap + 2.45, 7.5, 1.9, 0.64, "tail")
    for x in (88.1, 151.9):
        exchange.box(x, -64.9, 37.3, 8.9, 12.6, 72.6, "hull")
        exchange.box(x, -59.7, 40.7, 6.9, 3.6, 64.5, "panel")
        exchange.tube((x, -57.6, 23), (x, -57.6, 71), 0.85, "brass")
        exchange.tube((x, -57.6, 71), (x, -75.1, 82), 0.85, "brass")
        for i in range(4):
            exchange.box(x, -56.9, 30 + i * 10.8, 5.3, 0.57, 0.51, "edge")
    for i, z in enumerate((49, 92.5, 157)):
        exchange.box(121, -92.5, z, 34.5, 7.7, 4.7, "panel")
        exchange.box(121, -88.5, z + 0.84, 31, 0.64, 1.54, "glass")
        for x in (109.5, 120.7, 132.2):
            exchange.box(x, -88.2, z - 0.91, 5.7, 0.47, 0.18, "service" if i else "route")
    for x0, x1, sign in ((84, 106, 1), (157, 135, -1)):
        exchange.tube((x0, -78.8, 28.6), (x1, -78.8, 71.7), 1.72, "edge", sides=8)
        exchange.tube((x0, -79, 46), (x1 + sign * 3, -79, 86.2), 0.92, "brass", sides=8)
        exchange.tube((x0, -79, 21.8), (x1 + sign * 2, -79, 63.4), 0.57, "black", sides=8)


def _plant(exchange):
    tanks = ((73.2, -119.2, 21, 53, 6.8), (80, -133, 24, 61, 5.4),
             (171.8, -127.3, 31, 62, 7.2), (177.7, -143.2, 27, 53, 6.05),
             (96.5, -163.2, 111, 141, 5.2), (109.2, -170, 117, 149, 5.8))
    for i, (x, y, bottom, top, radius) in enumerate(tanks):
        exchange.tube((x, y, bottom), (x, y, bottom + 2), radius * 0.87, "edge",
                      sides=16, end_radius=radius)
        exchange.tube((x, y, bottom + 2), (x, y, top - 2.5), radius, "panel", sides=16)
        exchange.tube((x, y, top - 2.5), (x, y, top), radius, "hull",
                      sides=16, end_radius=radius * 0.76)
        for z in (bottom + 4, top - 4):
            exchange.tube((x, y, z), (x, y, z + 0.94), radius * 1.033, "black", sides=16)
        side = -1 if x < 120 else 1
        feed = ((x, y, top - 1), (x, y, top + 4.2), (x + side * 2.9, y, top + 7.0),
                (x + side * (radius + 2), y, top + 7.0), (x + side * (radius + 2), y, bottom - 7.4))
        for j, (a, b) in enumerate(zip(feed, feed[1:])):
            exchange.tube(a, b, 0.65 if i % 2 else 1.03, "brass" if j % 2 else "edge", sides=8)
        exchange.box(x, y - radius * 0.92, top - 5.8, 3.0, 1.8, 1.3, "black")
        exchange.box(x, y - radius * 0.92 - 0.91, top - 5.8, 1.34, 0.18, 0.44, "amber")
    for a in (157, 184, 214, 238, 265, 294, 317, 347, 375):
        x, y = _arc_point(CENTRE, 57.4, a)
        exchange.box(x, y, 50.44, 6.9, 3.8, 1.1, "hull", radians(a + 90))
        for i in range(4):
            exchange.box(x - 1.8 + i * 1.19, y, 51.05, 0.57, 2.7, 0.26, "edge", radians(a + 90))


def _canopy(exchange):
    profile = ((-57.8, 82.69), (-55.6, 83.51), (-33.9, 84.91), (-32.7, 84.48),
               (-32.7, 85.12), (-34.1, 86.0), (-55.6, 84.58), (-57.8, 83.32))
    vertices = [(x, y, z) for x in (82.4, 157.6) for y, z in profile]
    span = len(profile)
    faces = [tuple(range(span - 1, -1, -1))]
    for i in range(span):
        j = (i + 1) % span
        faces.append((i, j, j + span, i + span))
    faces.append(tuple(range(span, 2 * span)))
    exchange.add(vertices, faces, ("edge", "black", "panel", "edge", "edge", "panel",
                                    "hull", "hull", "black", "edge"))
    for x in range(84, 158, 6):
        exchange.tube((x, -57.7, 83.1), (x, -40.0, 84.65), 0.42, "edge", sides=6)
        exchange.tube((x, -40.0, 84.65), (x, -32.85, 84.71), 0.34, "panel", sides=6)
        exchange.box(x, -46, 83.51, 0.58, 8.6, 0.24, "black")
        if x in (96, 114, 126, 144):
            exchange.box(x, -48.8, 83.34, 0.31, 1.62, 0.11, "bay")
        if x % 12 == 0:
            for y in (-54.0, -35.0):
                exchange.box(x, y, 79.94, 0.58, 0.68, 8.38, "panel")
                exchange.box(x, y, 76.12, 1.01, 1.02, 0.7, "black")


def _waiting(exchange, x, y, angle, height, coat, seated=False):
    sole = 75.75
    top = sole + height
    hip = sole + height * 0.49
    if seated:
        hip = 76.22
        top = hip + height * 0.53
    c, s = cos(angle), sin(angle)

    def p(dx, dy, z):
        return x + dx * c - dy * s, y + dx * s + dy * c, z

    exchange.tube(p(0, 0, hip - 0.02), p(0, 0, top - 0.20), 0.147, coat, sides=7, end_radius=0.209)
    exchange.tube(p(0, 0, top - 0.29), p(0, 0.012, top - 0.13), 0.065, "hull", sides=6)
    exchange.tube(p(0, 0.025, top - 0.195), p(0, 0.044, top - 0.026), 0.099, "brass",
                  sides=8, end_radius=0.086)
    exchange.tube(p(0, 0.04, top - 0.071), p(0, 0.04, top), 0.103, "black",
                  sides=8, end_radius=0.058)
    for side in (-1, 1):
        knee = p(side * 0.111, 0.32 if seated else 0.077 * side, sole + 0.365)
        foot = p(side * 0.128, 0.41 if seated else 0.117 * side, sole + 0.053)
        exchange.tube(p(side * 0.082, 0, hip), knee, 0.085, "hull", sides=6, end_radius=0.069)
        exchange.tube(knee, foot, 0.071, "panel", sides=6, end_radius=0.056)
        exchange.box(*p(side * 0.129, (0.44 if seated else 0.11 * side), sole + 0.045),
                     0.14, 0.239, 0.09, "black", angle)
        exchange.tube(p(side * 0.17, 0, top - 0.235), p(side * 0.24, 0.075, top - 0.54),
                      0.057, coat, sides=6, end_radius=0.049)


def _platform(exchange):
    exchange.box(120, -45, 74.98, 76.0, 26.0, 1.54, "deck")
    exchange.box(120, -32.33, 75.63, 75.7, 0.51, 0.24, "edge")
    exchange.box(120, -33.35, 75.759, 75.6, 0.26, 0.018, "ivory")
    for x in (85, 94, 107, 118, 128, 140, 153):
        exchange.box(x, -35.1, 75.76, 4.2, 0.12, 0.02, "amber")
        exchange.box(x, -32.19, 74.93, 3.6, 0.12, 0.23, "black")
    for x in (85.2, 95.6, 103.8, 115.8, 125.4, 137.2, 146.2, 154.8):
        exchange.box(x, -57.46, 79.82, 3.9, 1.08, 8.15, "black")
        exchange.box(x, -56.83, 80.23, 2.7, 0.22, 4.66, "glass")
        if x != 125.4:
            exchange.box(x, -56.58, 77.95, 1.7, 0.26, 0.14, "service")
    exchange.box(125.4, -56.57, 78.93, 3.55, 0.58, 5.61, "panel")
    exchange.box(125.4, -56.21, 78.75, 2.12, 0.24, 4.72, "glass")
    exchange.box(125.4, -55.93, 81.37, 3.25, 0.65, 0.38, "black")
    exchange.box(125.4, -55.57, 81.39, 2.14, 0.14, 0.16, "bay")
    for x in (124.02, 126.78):
        exchange.box(x, -56.05, 78.47, 0.49, 0.57, 4.91, "brass")
        exchange.box(x, -55.75, 78.58, 0.18, 0.12, 2.07, "bay")
    exchange.box(139.3, -55.89, 78.34, 13.8, 1.14, 5.17, "black")
    exchange.box(139.3, -54.3, 80.9, 13.8, 3.65, 0.34, "panel")
    for x in (136.3, 140.4, 144.4):
        exchange.box(x, -55.27, 77.51, 2.24, 0.15, 0.73, "brass")
        exchange.box(x, -55.16, 77.65, 1.24, 0.12, 0.15, "bay")
    for x in (89, 100, 111, 122, 136, 140, 144, 153):
        exchange.box(x, -51.84, 76.19, 2.92, 0.51, 0.16, "ivory")
        exchange.box(x, -52.11, 76.53, 2.92, 0.1, 0.54, "panel")
        for dx in (-1.19, 1.19):
            exchange.box(x + dx, -51.87, 75.98, 0.16, 0.52, 0.46, "edge")
    for l, r in ((82.6, 91.9), (98.0, 104.9), (114.7, 125.6), (137, 142.8), (149.5, 157.4)):
        for z in (76.14, 76.86):
            exchange.tube((l, -32.46, z), (r, -32.46, z), 0.095, "edge", sides=6)
        for i in range(4):
            x = l + (r - l) * i / 3
            exchange.tube((x, -32.46, 75.75), (x, -32.46, 77.00), 0.089, "hull", sides=6)
    for i, (x, y, height, direction, seated) in enumerate((
        (89.3, -51.61, 1.78, 0.02, True), (91.0, -48.0, 1.69, -0.12, False),
        (97.4, -38.3, 1.76, -0.27, False), (106.1, -43.8, 1.81, 0.84, False),
        (108.3, -44.3, 1.72, -1.17, False), (119.0, -48.5, 1.64, -0.11, False),
        (122.6, -51.59, 1.84, 0.09, True), (130.6, -38.9, 1.73, -0.07, False),
        (136.8, -43.1, 1.77, -0.41, False), (144.3, -51.61, 1.66, 0.18, True),
        (140.1, -51.57, 1.72, -0.16, True), (124.8, -54.08, 1.81, 0.44, False),
        (149.8, -47.2, 1.83, -0.72, False), (151.2, -48.1, 1.67, 0.48, False),
    )):
        _waiting(exchange, x, y, direction, height, ("hull", "panel", "edge", "ivory")[i % 4], seated)
    _canopy(exchange)


def exchange():
    """Return vertices, polygon indices and one material key per polygon."""
    model = _Exchange()
    _decks(model)
    _drum(model)
    _recess(model)
    _plant(model)
    _platform(model)
    return model.vertices, model.faces, model.materials

def commuter(index):
    model=_Exchange()
    _waiting(model,0,0,0,1.66+.052*(index%4),("iron","hull","brass","panel","black")[index%5])
    return [(x,y,z-75.75) for x,y,z in model.vertices],model.faces,model.materials
