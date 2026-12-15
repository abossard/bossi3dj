"""Paint the Lantern Courier cast directly into 32-pixel cells.

    .venv/bin/python tools/orchard_retro_sprites.py --proof /tmp/Lantern-sprite-proof.png

Geometry uses integer paper coordinates, y down. The PNG stores the courier in
its lowest band, so an ordinary ISF texture import puts the courier at UV row 0.
A right-facing actor registers to (16, 2) above the cell's lower-left corner.
"""

import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

CELL = 32
GROUND = 29
PIVOT_X = 16
ATLAS = Path(__file__).resolve().parents[1] / "magic/showcase/edition6/shaders/LanternSprites.png"

PALETTE = {
    "ink": "17151f",
    "soot": "25212c",
    "umber": "49313b",
    "hide": "754854",
    "oil": "23424d",
    "deep": "285866",
    "sea": "367983",
    "leaf": "62a7a0",
    "foam": "afd1ad",
    "fog": "d6dfbc",
    "sash": "a54540",
    "wax": "ef794b",
    "wood": "584251",
    "plane": "796170",
    "edge": "b29791",
    "ivory": "e5cba4",
    "reed": "c69b64",
    "brass": "9a6a3c",
    "ochre": "d19646",
    "fire": "f69c39",
    "amber": "ffce62",
    "core": "fff2bc",
    "violet": "433954",
    "plum": "70506b",
    "rose": "aa7584",
    "wing": "80687c",
    "moth": "bca3a0",
    "mint": "9ec3b2",
}
COLORS = {name: tuple(bytes.fromhex(value)) + (255,) for name, value in PALETTE.items()}
TRANSPARENT = (0, 0, 0, 0)
NAMES = (
    (
        "Courier · waiting",
        "Run · reach",
        "Run · plant",
        "Run · push",
        "Run · reach II",
        "Run · plant II",
        "Run · push II",
        "Airborne",
    ),
    (
        "Gauge hound · waiting",
        "Chase · reach",
        "Chase · plant",
        "Chase · push",
        "Chase · reach II",
        "Chase · plant II",
        "Chase · push II",
        "Split-bill lunge",
    ),
    (
        "Reed firefly",
        "Marionette bat · up",
        "Bat · open",
        "Bat · down",
        "Stilts · left",
        "Stilts · plant",
        "Stilts · right",
        "Stilts · push",
    ),
    (
        "Courier's lantern",
        "Impact · struck",
        "Impact · break",
        "Impact · fly",
        "Impact · embers",
        "Ferry bell",
        "White Usher",
        "Broken lantern",
    ),
)


class Cell:
    def __init__(self):
        self.image = Image.new("RGBA", (CELL, CELL), TRANSPARENT)
        self.draw = ImageDraw.Draw(self.image)

    def polygon(self, color, points, outline=None):
        self.draw.polygon(points, fill=COLORS[color], outline=COLORS[outline] if outline else None)

    def line(self, color, points, width=1):
        self.draw.line(points, fill=COLORS[color], width=width)

    def dot(self, color, *points):
        self.draw.point(points, fill=COLORS[color])


def shifted(points, x, y):
    return [(sx + x, sy + y) for sx, sy in points]


def small_lamp(cell, x, y):
    """Marine lantern with a continuous iron rim; x,y is the glass light."""
    cell.line("ink", [(x - 1, y - 3), (x - 1, y - 5), (x + 1, y - 5), (x + 1, y - 3)])
    cell.dot("brass", (x, y - 5))
    cell.polygon(
        "brass",
        shifted([(-2, -3), (1, -3), (3, -1), (3, 2), (1, 4), (-2, 4), (-4, 1), (-4, -1)], x, y),
        "ink",
    )
    cell.line("ochre", [(x - 2, y - 2), (x + 1, y - 2)])
    cell.polygon("amber", shifted([(-2, -1), (1, -1), (1, 1), (0, 2), (-2, 1)], x, y))
    cell.line("fire", [(x - 2, y), (x - 2, y + 1)])
    cell.line("core", [(x - 1, y), (x, y), (x, y + 1)])
    cell.line("brass", [(x - 1, y + 3), (x + 1, y + 3)])


# Hips share a fixed x origin, and each planted sole reaches paper row 29.
# The heels pass one another once per half-cycle. The raised knee overlaps
# the coat on the second reach, where the leg crossing reverses in depth.
COURIER_POSES = (
    # shift x/y, rear knee/heel, near knee/heel, hanging lamp x/y, pennant lift
    (0, 0, (12, 24), (11, 28), (17, 24), (17, 28), (25, 21), 0),
    (0, 0, (10, 24), (7, 27), (19, 23), (20, 28), (26, 20), 1),
    (1, 1, (10, 24), (8, 22), (17, 25), (15, 28), (26, 21), 2),
    (1, -1, (13, 21), (9, 21), (14, 24), (11, 28), (25, 19), 3),
    (0, 0, (20, 24), (21, 28), (11, 25), (7, 26), (24, 19), 2),
    (1, 1, (17, 25), (15, 28), (11, 24), (10, 21), (24, 20), 1),
    (1, -1, (13, 24), (10, 28), (18, 21), (15, 20), (25, 18), 3),
    (0, -2, (10, 23), (6, 22), (19, 19), (20, 22), (27, 16), 4),
)


def courier_leg(c, hip, knee, heel, near):
    x, y = heel
    c.line("ink", [hip, knee, heel], 4)
    c.line("wood" if near else "umber", [hip, knee, heel], 2)
    c.dot("edge" if near else "hide", knee)
    c.polygon(
        "umber",
        [(x - 1, y - 2), (x + 1, y - 2), (x + 2, y - 1), (x + 3, y), (x + 3, y + 1), (x - 2, y + 1)],
        "ink",
    )
    c.line("reed" if near else "hide", [(x, y - 1), (x + 1, y - 1)])


def courier(pose):
    c = Cell()
    dx, dy, back_knee, back_heel, near_knee, near_heel, lamp, lift = COURIER_POSES[pose]

    def shape(color, points, outline=None):
        c.polygon(color, shifted(points, dx, dy), outline)

    def seam(color, points):
        c.line(color, shifted(points, dx, dy))

    courier_leg(c, (13 + dx, 19 + dy), back_knee, back_heel, False)
    courier_leg(c, (16 + dx, 19 + dy), near_knee, near_heel, True)
    # A waterproof dispatch case behind the hip. Its scarlet wax seal and the
    # hood's split swallowtail give the courier a recognizable profile in shadow.
    shape("hide", [(7, 14), (11, 13), (13, 17), (10, 21), (6, 20), (6, 16)], "ink")
    seam("reed", [(7, 15), (9, 14), (10, 14)])
    c.polygon(
        "sash",
        [
            (12 + dx, 14 + dy),
            (9 + dx, 17 + dy),
            (4, 18 - lift),
            (2, 18 - lift),
            (6, 21 - lift),
            (4, 23 - lift),
            (11, 21 + dy),
            (14 + dx, 17 + dy),
        ],
        "ink",
    )
    c.line("wax", [(4, 19 - lift), (7, 20 - lift), (10, 18 + dy)])
    shape(
        "deep",
        [
            (12, 12),
            (17, 11),
            (19, 14),
            (18, 17),
            (21, 21),
            (17, 21),
            (16, 23),
            (12, 21),
            (8, 22),
            (10, 17),
        ],
        "ink",
    )
    shape("sea", [(13, 14), (16, 14), (15, 17), (12, 20), (10, 20)])
    seam("leaf", [(13, 15), (12, 18), (11, 19)])
    seam("oil", [(17, 16), (16, 19), (17, 20)])
    seam("reed", [(16, 13), (15, 15), (13, 17), (12, 18)])
    c.dot("wax", (10 + dx, 18 + dy))
    # Broad triangular oilskin hood: raised crown, knife-edge brim, shadowed
    # opening, and a single pale square eye. A second blue facet catches the sky.
    shape(
        "oil",
        [
            (7, 3),
            (11, 4),
            (15, 5),
            (19, 8),
            (23, 10),
            (19, 11),
            (18, 15),
            (15, 16),
            (11, 14),
            (8, 14),
            (9, 10),
        ],
        "ink",
    )
    shape("sea", [(8, 4), (12, 5), (16, 7), (19, 9), (14, 10), (11, 13), (10, 12), (10, 8)])
    shape("deep", [(10, 6), (13, 7), (15, 9), (13, 10), (11, 11)])
    # Two clustered planes survive reduction to an auditorium-sized thumbnail.
    shape("leaf", [(8, 4), (11, 5), (14, 5), (18, 8), (15, 8), (12, 7), (10, 7)])
    seam("foam", [(8, 4), (10, 5), (12, 5), (14, 6)])
    c.dot("foam", (10 + dx, 6 + dy), (11 + dx, 6 + dy))
    shape("soot", [(15, 10), (20, 10), (18, 12), (17, 14), (14, 14), (14, 12)])
    seam("leaf", [(15, 10), (18, 9), (20, 10)])
    c.dot("fog", (17 + dx, 11 + dy))
    seam("oil", [(12, 14), (14, 15), (17, 15)])
    # Front sleeve sits over the satchel strap; the warm cuff holds the real
    # lantern hanging on the end of the changing arm, at the handle itself.
    lx, ly = lamp
    hand = (lx, ly - 5)
    elbow = (20 + dx, 17 + dy)
    c.line("ink", [(17 + dx, 14 + dy), elbow, hand], 4)
    c.line("deep", [(17 + dx, 14 + dy), elbow, (hand[0] - 1, hand[1])], 2)
    c.line("leaf", [(18 + dx, 14 + dy), (19 + dx, 15 + dy)])
    c.line("ochre", [(hand[0] - 1, hand[1]), hand])
    small_lamp(c, lx, ly)
    return c.image


HOUND_LEGS = (
    ((10, 22), (8, 28), (22, 23), (20, 28)),
    ((9, 22), (4, 26), (23, 22), (26, 28)),
    ((11, 22), (7, 21), (21, 24), (18, 28)),
    ((7, 22), (3, 28), (18, 20), (22, 21)),
    ((15, 23), (18, 28), (18, 24), (12, 26)),
    ((11, 24), (8, 28), (21, 20), (19, 20)),
    ((8, 23), (4, 28), (23, 22), (26, 25)),
    ((8, 17), (3, 20), (21, 17), (28, 19)),
)
HOUND_BOB = (0, 0, 1, -1, 0, 1, -1, -2)


def hound(pose):
    c = Cell()
    dy = HOUND_BOB[pose]
    k1, h1, k2, h2 = HOUND_LEGS[pose]
    for hip, knee, heel, near in (((10, 17 + dy), k1, h1, False), ((18, 17 + dy), k2, h2, True)):
        c.line("ink", [hip, knee, heel], 3)
        c.line("plane" if near else "violet", [hip, knee, heel])
        hx, hy = heel
        c.line("ink", [(hx - 1, hy), (hx + 2, hy + 1), (min(30, hx + 4), hy)])
        c.dot("ivory" if near else "plum", knee)

    def plate(color, points, outline=None):
        c.polygon(color, shifted(points, 0, dy), outline)

    def cut(color, points):
        c.line(color, shifted(points, 0, dy))

    # A bent river depth gauge has become a predator: tapering bill jaws,
    # punched ruler teeth, sprung cheek hinge and a ratchet mounted on its back.
    plate(
        "violet",
        [
            (2, 13),
            (6, 13),
            (9, 10),
            (13, 8),
            (14, 5),
            (16, 6),
            (16, 9),
            (20, 9),
            (23, 11),
            (21, 17),
            (17, 19),
            (13, 19),
            (10, 17),
            (6, 18),
            (7, 15),
        ],
        "ink",
    )
    plate("plum", [(7, 13), (12, 10), (17, 10), (16, 12), (11, 13), (9, 15)])
    cut("edge", [(8, 13), (11, 11), (13, 10)])
    for x, y in ((10, 14), (13, 13), (16, 13)):
        cut("wood", [(x, y), (x + 2, y + 3)])
        c.dot("edge", (x, y + dy))
    plate(
        "wood",
        [
            (15, 10),
            (18, 5),
            (19, 3),
            (20, 6),
            (23, 5),
            (22, 9),
            (29, 10),
            (30, 12),
            (23, 12),
            (20, 16),
            (16, 15),
        ],
        "ink",
    )
    plate("plane", [(19, 6), (19, 8), (22, 9), (28, 10), (25, 11), (20, 10), (17, 12)])
    cut("ivory", [(20, 8), (22, 9), (26, 9)])
    c.dot("fog", (21, 10 + dy))
    jaw = 2 if pose == 7 else (1 if pose in (1, 4) else 0)
    plate("wood", [(18, 12), (22, 13), (29, 12 + jaw), (26, 15 + jaw), (22, 15 + jaw), (19, 16)], "ink")
    cut("edge", [(22, 14 + jaw), (25, 14 + jaw), (27, 13 + jaw)])
    c.dot("reed", (18, 13 + dy))
    cut("brass", [(13, 8), (13, 5), (14, 5)])
    return c.image


def firefly():
    c = Cell()
    c.polygon("mint", [(14, 14), (11, 9), (13, 9), (16, 13)], "deep")
    c.polygon("fog", [(15, 14), (18, 9), (20, 9), (19, 12), (17, 14)], "deep")
    c.line("ink", [(18, 13), (18, 15), (16, 17), (13, 18)], 3)
    c.line("amber", [(16, 15), (14, 17)])
    c.dot("core", (14, 16))
    return c.image


BAT_WINGS = (
    [(14, 16), (10, 11), (7, 5), (4, 3), (4, 9), (6, 14), (6, 17), (9, 15), (10, 18)],
    [(15, 16), (9, 12), (1, 11), (4, 15), (5, 19), (8, 17), (11, 20)],
    [(14, 14), (11, 16), (6, 20), (5, 25), (8, 22), (10, 23), (12, 19), (15, 19)],
)


def bat(pose):
    c = Cell()
    for reverse in (False, True):

        def side(points):
            return [(31 - x, y + (1 if reverse else 0)) if reverse else (x, y) for x, y in points]

        c.polygon("plum", side(BAT_WINGS[pose]), "ink")
        tip = BAT_WINGS[pose][2]
        c.line("moth", side([(15, 16), BAT_WINGS[pose][1], tip]))
        c.line("wing", side([BAT_WINGS[pose][1], BAT_WINGS[pose][5]]))
    c.polygon("wood", [(12, 11), (15, 13), (18, 11), (19, 15), (18, 19), (15, 21), (13, 18)], "ink")
    c.line("ivory", [(13, 14), (15, 15), (17, 14)])
    c.dot("ink", (15, 15))
    c.line("edge", [(15, 18), (15, 19)])
    return c.image


STILTS = (
    ((9, 21), (6, 29), (21, 20), (24, 27)),
    ((11, 22), (11, 29), (21, 18), (17, 25)),
    ((10, 18), (8, 25), (21, 21), (23, 29)),
    ((10, 18), (13, 24), (19, 22), (19, 29)),
)


def stilt(pose):
    c = Cell()
    bob = (0, 1, 0, 1)[pose]
    for x, k, h, near in (
        (12, STILTS[pose][0], STILTS[pose][1], False),
        (18, STILTS[pose][2], STILTS[pose][3], True),
    ):
        c.line("ink", [(x, 14 + bob), k, h], 3)
        c.line("reed" if near else "plane", [(x, 14 + bob), k, h])
        c.dot("ivory", k)
        c.line("ink", [(h[0] - 1, h[1]), (h[0] + 1, h[1])])
    c.polygon(
        "violet",
        [
            (9, 12 + bob),
            (17, 11 + bob),
            (21, 13 + bob),
            (19, 17 + bob),
            (17, 15 + bob),
            (16, 18 + bob),
            (14, 16 + bob),
            (11, 17 + bob),
        ],
        "ink",
    )
    c.line("rose", [(10, 13 + bob), (14, 12 + bob), (16, 13 + bob)])
    c.polygon(
        "ivory",
        shifted(
            [
                (10, 5),
                (12, 6),
                (13, 3),
                (16, 5),
                (19, 4),
                (18, 7),
                (22, 8),
                (18, 9),
                (17, 12),
                (14, 13),
                (11, 11),
            ],
            0,
            bob,
        ),
        "ink",
    )
    c.line("edge", shifted([(11, 6), (13, 7), (13, 10), (15, 11)], 0, bob))
    c.line("ink", shifted([(15, 7), (17, 7)], 0, bob))
    c.dot("brass", (16, 10 + bob))
    return c.image


def prop(idx):
    c = Cell()
    if idx == 0:
        c.line("ink", [(12, 11), (12, 7), (14, 5), (18, 5), (20, 7), (20, 11)], 3)
        c.line("brass", [(12, 10), (12, 7), (15, 5), (18, 6)])
        c.polygon(
            "brass",
            [(12, 10), (19, 10), (22, 13), (21, 21), (18, 25), (13, 25), (10, 21), (9, 13)],
            "ink",
        )
        c.polygon("fire", [(12, 14), (19, 14), (19, 20), (17, 23), (13, 22)], "ochre")
        c.line("amber", [(14, 15), (14, 20), (16, 21)], 3)
        c.line("core", [(16, 15), (15, 18), (16, 20)])
        c.line("reed", [(10, 12), (15, 11), (19, 12)])
        c.line("brass", [(17, 13), (18, 20), (17, 22)])
        c.line("ink", [(12, 23), (18, 23)])
    elif idx in (1, 2, 3, 4):
        # Shards follow separate paths. Clusters dwindle and the core opens.
        rays = (
            [((14, 17), (17, 14), "core"), ((14, 16), (10, 12), "ochre"), ((17, 15), (20, 14), "fire")],
            [
                ((12, 16), (6, 13), "amber"),
                ((14, 13), (12, 7), "fire"),
                ((18, 14), (23, 9), "core"),
                ((19, 17), (24, 19), "amber"),
                ((15, 19), (13, 23), "fire"),
            ],
            [
                ((9, 15), (4, 13), "fire"),
                ((11, 10), (9, 6), "ochre"),
                ((21, 11), (25, 7), "amber"),
                ((23, 18), (28, 19), "fire"),
                ((14, 22), (12, 26), "amber"),
            ],
            [
                ((5, 16), (3, 15), "ochre"),
                ((8, 9), (7, 7), "brass"),
                ((25, 10), (27, 8), "fire"),
                ((27, 21), (29, 22), "ochre"),
                ((12, 25), (11, 27), "brass"),
            ],
        )
        for start, end, color in rays[idx - 1]:
            c.line("umber", [start, end], 3 if idx < 4 else 1)
            c.line(color, [start, end], 2 if idx in (2, 3) else 1)
        if idx == 1:
            c.polygon("amber", [(12, 16), (15, 12), (18, 14), (18, 18), (14, 20)], "ink")
            c.line("core", [(14, 17), (16, 14)])
        if idx == 2:
            c.dot("core", (16, 16), (16, 17))
    elif idx == 5:
        c.line("ink", [(15, 6), (18, 6), (19, 9), (16, 11)], 3)
        c.line("reed", [(15, 6), (17, 6)])
        c.polygon(
            "brass",
            [
                (13, 9),
                (18, 9),
                (21, 12),
                (22, 18),
                (25, 21),
                (24, 23),
                (9, 23),
                (7, 21),
                (10, 18),
                (11, 12),
            ],
            "ink",
        )
        c.polygon("ochre", [(12, 12), (15, 10), (15, 12), (13, 17), (10, 20), (13, 16)])
        c.line("ivory", [(13, 12), (12, 14)])
        c.line("reed", [(10, 20), (15, 21), (22, 20)])
        c.polygon("wood", [(14, 23), (19, 23), (17, 26), (15, 26)], "ink")
    elif idx == 6:
        # A bleached glove sits on a tiny ferry stool. One rigid index rises
        # well above the three folded knuckles. The audience is being hushed.
        c.line("ink", [(12, 21), (9, 29)], 3)
        c.line("ink", [(18, 21), (22, 29)], 3)
        c.line("plane", [(12, 22), (10, 27)])
        c.line("reed", [(19, 23), (21, 27)])
        c.line("wood", [(14, 22), (14, 26)], 2)
        c.polygon("wood", [(9, 20), (19, 19), (22, 20), (20, 22), (10, 22)], "ink")
        c.line("edge", [(10, 20), (17, 20)])
        c.polygon("moth", [(11, 15), (17, 14), (19, 18), (21, 19), (19, 20), (11, 20), (9, 18)], "ink")
        c.polygon(
            "fog",
            [
                (8, 9),
                (10, 9),
                (12, 11),
                (12, 7),
                (14, 7),
                (15, 8),
                (16, 7),
                (18, 8),
                (19, 9),
                (19, 3),
                (20, 1),
                (22, 2),
                (21, 11),
                (20, 14),
                (18, 16),
                (17, 18),
                (12, 18),
                (12, 16),
                (10, 15),
                (8, 12),
            ],
            "ink",
        )
        c.line("ivory", [(9, 10), (11, 12), (13, 12)])
        c.line("edge", [(14, 9), (14, 11), (15, 12)])
        c.line("edge", [(17, 9), (17, 11)])
        c.line("core", [(20, 4), (20, 7)])
        c.line("mint", [(14, 16), (17, 15), (19, 13)])
        c.line("ivory", [(12, 18), (16, 18)])
        c.dot("ink", (15, 14))
    else:
        c.line("brass", [(9, 18), (7, 16), (8, 13), (10, 13)])
        c.polygon("brass", [(9, 18), (12, 14), (15, 17), (17, 16), (19, 20), (17, 24), (12, 23)], "ink")
        c.line("umber", [(11, 18), (14, 20), (13, 22)])
        c.line("fire", [(15, 18), (16, 20)])
        c.line("reed", [(11, 16), (12, 15)])
        c.polygon("oil", [(20, 21), (23, 18), (22, 22)], "leaf")
        c.line("ochre", [(23, 24), (26, 23)])
    return c.image


def cast():
    return [
        [courier(i) for i in range(8)],
        [hound(i) for i in range(8)],
        [firefly(), *[bat(i) for i in range(3)], *[stilt(i) for i in range(4)]],
        [prop(i) for i in range(8)],
    ]


def atlas_image(rows):
    image = Image.new("RGBA", (CELL * 8, CELL * 4), TRANSPARENT)
    for uv_row, row in enumerate(rows):
        for col, frame in enumerate(row):
            image.paste(frame, (CELL * col, CELL * (3 - uv_row)))
    return image


def audit(image, rows):
    if image.mode != "RGBA" or image.size != (256, 128):
        raise ValueError("Atlas must be straight RGBA, 256 × 128")
    if {value for _, value in image.getchannel("A").getcolors()} != {0, 255}:
        raise ValueError("Partial alpha")
    if {value for _, value in image.getcolors()} - ({TRANSPARENT} | set(COLORS.values())):
        raise ValueError("Unknown palette pixels")
    changes = []
    for row, frames in enumerate(rows):
        for i, frame in enumerate(frames):
            box = frame.getbbox()
            if box is None or box[2] - box[0] < 4 or box[3] - box[1] < 4:
                raise ValueError(f"Unreadable footprint at {row}/{i}")
            if row < 2 and (box[0] < 1 or box[1] < 1 or box[2] > 31 or box[3] > 31):
                raise ValueError(f"Actor lost its transparent safety border at {row}/{i}")
            encoded = image.crop((32 * i, 32 * (3 - row), 32 * i + 32, 32 * (4 - row)))
            if encoded.tobytes() != frame.tobytes():
                raise ValueError("UV row inversion")
            if row < 2 and i < 7 and box[3] - 1 != GROUND:
                raise ValueError(f"Planted foot lifts at {row}/{i}: {box}")
            if row < 2 and i == 7 and box[3] - 1 >= GROUND - 1:
                raise ValueError(f"Air/lunge frame not clear of the sole line at {row}/{i}")
        changes.append(
            [
                sum(
                    count
                    for count, rgba in ImageChops.difference(f1, f2).getcolors(1024)
                    if rgba != TRANSPARENT
                )
                for f1, f2 in zip(frames, frames[1:])
            ]
        )
    if min(changes[0] + changes[1]) < 35:
        raise ValueError("Repeated action pose")
    for col, frame in enumerate(rows[0]):
        if sum(count for count, pixel in frame.getcolors() if pixel == COLORS["core"]) < 2:
            raise ValueError(f"Lantern missing from courier {col}")
    return changes


def proof_sheet(rows, path):
    # A paper-colored column ground keeps the deepest puppet shapes readable.
    large = 6 * CELL
    pad = 12
    tile = large + 2 * pad
    top = 64
    high = large + 48
    img = Image.new("RGB", (8 * tile, top + 4 * high), (27, 29, 39))
    d = ImageDraw.Draw(img)
    title = ImageFont.load_default(size=22)
    label = ImageFont.load_default(size=15)
    d.text((pad, 7), "The Lantern Courier", font=title, fill=(240, 227, 197))
    d.text(
        (pad, 35),
        "32-pixel cells at 6×  ·  top two rows face right  ·  horizontal marks indicate the planted sole line",
        font=label,
        fill=(191, 184, 171),
    )
    for r, frames in enumerate(rows):
        for col, frame in enumerate(frames):
            x = col * tile + pad
            y = top + r * high
            d.rectangle((x, y, x + large - 1, y + large - 1), fill=(62, 65, 78))
            if r < 2:
                sy = y + 6 * (GROUND + 1)
                d.line((x, sy, x + 12, sy), fill=(157, 149, 137))
                d.line((x + large - 13, sy, x + large - 1, sy), fill=(157, 149, 137))
            scaled = frame.resize((large, large), Image.Resampling.NEAREST)
            img.paste(scaled, (x, y), scaled)
            native_x = x + large - 34
            native_y = y + large + 2
            img.paste(frame, (native_x, native_y), frame)
            d.text((x, y + large + 8), NAMES[r][col], font=label, fill=(235, 220, 191))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def stage_proof(shader, atlas_path, path):
    """Render the actual scene, then inspect the full composition at 120 pixels."""
    import tempfile
    from orchard_art_review import OffscreenRenderer

    # A copy in a scratch directory lets this check use the exact atlas just
    # painted, while leaving the working shader and its imports untouched.
    samples = [(0.0, 0.0, 1.45), (1.0, 0.0, 2.35), (2.0, 0.0, 3.82), (3.0, 1.0, 4.70)]
    states = [
        dict(
            episode=e,
            opposite=o,
            motionClock=t,
            lantern=0.0,
            leap=0.0,
            picked=1.0,
            cameraZoom=0.5,
            cameraX=0.5,
            cameraY=0.5,
        )
        for e, o, t in samples
    ]
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        copy = folder / shader.name
        source = shader.read_text()
        copy.write_text(source)
        (folder / "LanternSprites.png").write_bytes(atlas_path.read_bytes())
        # Removing UV row zero only isolates the exact actor pixels, including
        # scene foreground occlusion and nearest sampling, against its set.
        sig = "float row,float size,float light){"
        if source.count(sig) != 1:
            raise ValueError("Could not locate LanternRun's sprite blitter")
        empty = folder / "WithoutCourier.fs"
        empty.write_text(source.replace(sig, sig + "if(row<0.5)return;"))
        with OffscreenRenderer(accelerated=True) as native:
            rendered = native.render(copy, states, size=(320, 180))
            bare = native.render(empty, states, size=(320, 180))

    sheet = Image.new("RGB", (960, 4 * 301), (24, 25, 34))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    for idx, (live, background) in enumerate(zip(rendered, bare)):
        frame = Image.fromarray(live)
        thumb = frame.resize((120, 68), Image.Resampling.BOX)
        bare_thumb = Image.fromarray(background).resize(thumb.size, Image.Resampling.BOX)
        diff = ImageChops.difference(thumb, bare_thumb)
        strong = sum(count for count, pixel in diff.getcolors(120 * 68) if max(pixel) >= 16)
        if strong < 9:
            raise ValueError(
                f"Courier loses its silhouette at 120 px in tableau {idx + 1}: {strong} pixels"
            )
        y = idx * 301
        sheet.paste(frame.resize((480, 270), Image.Resampling.NEAREST), (0, y))
        sheet.paste(thumb.resize((480, 272), Image.Resampling.NEAREST), (480, y))
        sheet.paste(thumb, (350, y + 3))
        draw.text((10, y + 277), f"Tableau {idx + 1}  /  320 logical pixels", font=font, fill="#ede6d3")
        draw.text(
            (490, y + 277),
            f"120 px auditorium view  /  {strong} visible courier pixels",
            font=font,
            fill="#ede6d3",
        )
        print(
            f"Tableau {idx + 1}: {strong} courier pixels changed by ≥16/255 at 120 px; bounds {diff.getbbox()}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ATLAS)
    parser.add_argument("--proof", type=Path)
    parser.add_argument(
        "--stage-proof",
        type=Path,
        help="Optional 120px contact sheet of this atlas inside the current LanternRun shader",
    )
    args = parser.parse_args()
    rows = cast()
    image = atlas_image(rows)
    changes = audit(image, rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.out, compress_level=9)
    if args.proof:
        proof_sheet(rows, args.proof)
    if args.stage_proof:
        stage_proof(ATLAS.parent / "LanternRun.fs", args.out, args.stage_proof)
    print(
        f"{args.out} · {image.width}×{image.height} RGBA · {len(image.getcolors()) - 1} opaque colors; alpha 0/255"
    )
    print("Changing pixels between actor frames:", changes[:2])
    print("Ground registration (16,2) from lower-left; all 14 grounded poses meet the sole line.")
    print("Pixel SHA-256", hashlib.sha256(image.tobytes()).hexdigest())


if __name__ == "__main__":
    main()
