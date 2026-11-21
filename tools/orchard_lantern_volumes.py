"""Carve the original Edition VII landmark volumes and bake their ISF texture."""
from pathlib import Path
import math
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))
from orchard_lantern import EDITION, WORLD_INDEX

SIDE = 48
HEIGHT = 32
ACROSS = 8
DOWN = HEIGHT // ACROSS
WORLDS_ACROSS = 6

STONE, BRICK, METAL, LEAF, CRYSTAL, WATER, EMBER, BONE, LAMP, DIRT, GLASS, GOLD = range(1, 13)

# A projectile meets material on a model, rather than exploding halfway between props.
IMPACT_TARGETS = {
    "Destroyer Passage": (24, 13, 12), "Echo Sounding": (14, 22, 7),
    "Occultation Station": (12, 23, 13), "Twin Suns": (24, 22, 6),
    "Ring Shepherd": (24, 24, 16), "Solar Sail": (23, 23, 15),
    "Magnetar": (34, 29, 17), "Gravity Loom": (25, 26, 11),
    "Dune Freight": (17, 18, 10), "Hyperdrive": (12, 21, 10),
    "Spore Fleet": (14, 32, 11), "Asteroid Foundry": (14, 24, 10),
    "Clockwork Eclipse": (24, 24, 15), "Lava Ballet": (20, 29, 11),
    "Peak": (22, 22, 13), "Puppet Mill": (17, 18, 10),
    "Trench Run": (14, 17, 8), "Cloud City": (18, 30, 14),
    "Singularity": (24, 24, 15), "Reef Engine": (11, 24, 8),
    "Glass Hive": (25, 17, 13), "Ion Choir": (21, 23, 10),
    "Dark Buildup": (16, 21, 10), "Shadow Parade": (24, 26, 15),
    "Mycelium Relay": (22, 26, 12), "Paper Comet": (24, 24, 17),
    "Velvet Radar": (23, 23, 10), "Porcelain Storm": (14, 24, 10),
    "Disco Jungle": (16, 33, 11), "Release": (27, 30, 10),
    "Lantern Fair": (31, 25, 7), "Briar Causeway": (24, 34, 11),
    "Bathyal Engine": (20, 37, 12),
}

DISTRICT_FAMILIES = (
    ("Destroyer Passage", "Hyperdrive", "Ring Shepherd", "Occultation Station", "Singularity"),
    ("Dune Freight", "Lava Ballet", "Dark Buildup", "Paper Comet"),
    ("Spore Fleet", "Mycelium Relay", "Disco Jungle"),
    ("Reef Engine", "Glass Hive", "Release", "Bathyal Engine", "Porcelain Storm"),
    ("Asteroid Foundry", "Gravity Loom", "Trench Run", "Cloud City", "Peak", "Ion Choir"),
    ("Puppet Mill", "Shadow Parade", "Lantern Fair", "Briar Causeway", "Twin Suns"),
    ("Echo Sounding", "Solar Sail", "Magnetar", "Clockwork Eclipse", "Velvet Radar"),
)
DISTRICT_INDEX = {title: group for group, titles in enumerate(DISTRICT_FAMILIES) for title in titles}


class Volume:
    def __init__(self):
        self.blocks = bytearray(SIDE * SIDE * HEIGHT)

    def put(self, x, y, z, material):
        if 0 <= x < SIDE and 0 <= y < SIDE and 0 <= z < HEIGHT:
            self.blocks[(z * SIDE + y) * SIDE + x] = material

    def material_at(self, x, y, z):
        return self.blocks[(z * SIDE + y) * SIDE + x]

    def box(self, x, y, z, w, d, h, material):
        for k in range(z, z + h):
            for j in range(y, y + d):
                for i in range(x, x + w):
                    self.put(i, j, k, material)

    def disc(self, x, y, z, rx, ry, h, material, wall=0):
        for j in range(y - ry, y + ry + 1):
            for i in range(x - rx, x + rx + 1):
                r = ((i-x)/rx)**2 + ((j-y)/ry)**2
                if wall <= r <= 1:
                    for k in range(z, z+h):
                        self.put(i, j, k, material)

    def beam(self, a, b, width, material):
        count = max(abs(lo-hi) for lo, hi in zip(a, b))
        for step in range(count+1):
            xyz = [round(lo + (hi-lo)*step/max(1, count)) for lo, hi in zip(a, b)]
            self.box(*xyz, width, width, width, material)

    def stairs(self, x, y, z, w, d, n, material):
        for step in range(n):
            self.box(x, y+step*d, z, w, d, step+1, material)


# Each landmark is placed in the same coordinate system used by all three cameras.
def landmarks(v, title):
    b, d, l, s = v.box, v.disc, v.beam, v.stairs
    if title == "Destroyer Passage":
        l((24,9,11),(24,37,11),4,METAL)
        for y,w in ((13,12),(20,17),(27,13),(34,8)):
            d(25,y,11,w,5,3,METAL)
        b(22,22,14,7,9,5,BRICK)
        b(25,25,19,2,3,2,LAMP)
        b(18,32,12,16,2,2,EMBER)
        s(9,5,3,5,2,8,BRICK)
    elif title == "Echo Sounding":
        for x in (14,30):
            for y in (14,23,33):
                l((x,y,3),(x+1,y+1,11),3,METAL)
                l((x+1,y+1,11),(23,y+1,15),3,METAL)
        b(19,13,15,11,25,4,METAL)
        b(21,17,19,7,12,3,BONE)
        b(21,13,18,7,2,2,LAMP)
        l((23,29,22),(23,37,27),1,BRICK)
    elif title == "Occultation Station":
        d(24,24,12,17,17,3,GLASS,.68)
        d(24,24,10,16,16,2,METAL,.73)
        d(24,24,5,6,6,13,METAL)
        for x,y in ((8,23),(23,8),(38,23),(23,38)):
            l((24,24,13),(x,y,13),3,BRICK)
            d(x,y,14,2,2,2,LAMP)
    elif title == "Twin Suns":
        for x,y,r in ((12,19,6),(31,27,8),(21,38,4)):
            for z in range(5):
                d(x,y,4+z,max(1,r-z),max(1,r-z),1,BONE)
            d(x,y,9,2,2,2,GOLD)
        l((8,10,3),(41,34,3),3,BRICK)
        b(24,21,4,5,6,5,BRICK)
        l((21,16,10),(34,22,10),2,EMBER)
    elif title == "Ring Shepherd":
        d(24,24,7,17,16,2,STONE,.64)
        d(24,24,5,16,15,2,STONE,.57)
        d(24,24,4,13,12,1,WATER)
        l((13,23,13),(34,23,13),3,METAL)
        b(19,20,14,10,9,2,GLASS)
        d(24,24,16,4,4,3,METAL)
        d(24,24,19,1,1,3,LAMP)
    elif title == "Solar Sail":
        d(24,24,8,14,6,3,METAL)
        b(23,23,11,2,2,15,BRICK)
        for z in range(12,26):
            b(24,24,z,max(2,14-(z-11)),1,1,GOLD)
            b(24-max(2,(z-11)*2//3),25,z,max(2,(z-11)*2//3),1,1,GLASS)
        b(8,15,3,7,25,2,METAL)
        b(33,10,3,6,23,2,METAL)
    elif title == "Magnetar":
        # Two poles and bowed field lines read as a dipole from overhead.
        for x,y,h in ((13,18,16),(34,29,23)):
            b(x-6,y-5,4,13,11,3,METAL)
            b(x-2,y-2,7,5,5,h-7,BRICK)
            for side in (-1,1):
                l((x+side*5,y-3,6),(x+side*2,y,12),2,STONE)
            b(x-3,y-3,h,7,7,3,CRYSTAL)
            b(x-1,y-1,h+3,3,3,2,LAMP)
        for offset in (-7,-4,0,4,7):
            arch = ((13,18,18),(18,19+offset,22+abs(offset)//2),
                    (27,25+offset,27+abs(offset)//2),(34,29,25))
            for a, endpoint in zip(arch, arch[1:]):
                l(a,endpoint,1,GLASS if offset else EMBER)
        b(6,18,4,14,2,1,GOLD)
        b(28,36,4,15,2,1,GOLD)
    elif title == "Gravity Loom":
        for x in (11,35):
            b(x,16,4,3,17,20,BRICK)
            b(x-1,14,23,5,21,2,METAL)
        l((11,23,19),(35,23,19),3,METAL)
        for x in range(14,35,3):
            l((x,21,20),(x,28,10),1,GOLD if x % 2 else GLASS)
        d(24,26,7,11,7,3,METAL)
    elif title == "Dune Freight":
        b(11,17,6,26,12,2,METAL)
        b(15,18,8,21,10,6,BRICK)
        b(17,18,14,15,10,1,GOLD)
        for y in (14,29):
            b(10,y,4,27,3,3,STONE)
            b(12,y,7,23,3,1,METAL)
            for x in (12,17,22,27,32):
                b(x,y-1,5,2,1,2,METAL)
        b(35,19,8,6,8,4,METAL)
        b(36,19,12,3,8,2,GLASS)
        b(36,20,14,2,6,1,BONE)
        b(40,19,10,1,2,1,LAMP)
        b(40,25,10,1,2,1,LAMP)
        s(4,5,4,9,2,13,DIRT)
        s(36,24,4,8,2,9,DIRT)
    elif title == "Hyperdrive":
        for y in (12,21,31,39):
            b(12,y,4,2,2,12,METAL)
            b(33,y,4,2,2,12,METAL)
            l((14,y,16),(32,y,16),2,GLASS)
            l((14,y,5),(32,y,5),1,CRYSTAL)
        d(24,24,8,6,9,2,METAL)
        l((16,27,9),(33,27,9),1,LAMP)
    elif title == "Spore Fleet":
        for x,y,r,h in ((10,15,6,12),(34,16,7,17),(15,32,8,16),(34,35,5,13)):
            b(x-1,y-1,3,3,3,h,LEAF)
            d(x,y,h,r,r,3,EMBER)
            d(x,y,h+3,max(1,r-2),max(1,r-2),1,GOLD)
        b(21,16,9,6,21,2,METAL)
        d(24,26,11,3,6,2,GLASS)
    elif title == "Asteroid Foundry":
        for x in (9,30):
            b(x,18,4,9,13,13,METAL)
            b(x+1,23,17,5,5,10,BRICK)
            b(x,27,17,9,4,2,LAMP)
        l((15,24,10),(32,24,10),3,EMBER)
        b(12,12,4,27,4,1,BRICK)
        s(19,29,4,8,1,8,STONE)
    elif title == "Clockwork Eclipse":
        for r,z in ((17,5),(14,9),(9,13)):
            d(24,24,z,r,r,2,GOLD,.76)
        b(23,23,5,2,2,20,METAL)
        l((10,17,14),(35,25,14),2,BRICK)
        d(24,24,22,4,4,4,EMBER)
        d(33,25,15,4,4,3,STONE)
    elif title == "Lava Ballet":
        for x,y,z in ((6,17,5),(19,29,5),(29,13,5),(34,36,5)):
            l((x,y,z),(x+1,y,16),3,STONE)
            l((x+1,y,16),(x+7,y+2,22),2,STONE)
            l((x+7,y+2,22),(x+10,y+5,z),2,BRICK)
        l((9,28,5),(33,24,5),2,EMBER)
        l((24,6,4),(23,39,4),4,EMBER)
    elif title == "Peak":
        for z in range(5,26):
            x,y = round(24+8*math.cos(z*.33)), round(24+8*math.sin(z*.33))
            l((x,y,z),(48-x,48-y,z),2,GLASS if z % 3 else LAMP)
        d(24,24,5,15,14,2,BRICK,.71)
        b(22,22,5,5,5,20,METAL)
    elif title == "Puppet Mill":
        b(17,18,4,17,17,9,BRICK)
        s(15,17,13,21,2,7,DIRT)
        for x in range(14,35,7):
            l((x,16,4),(x,16,23),2,BONE)
            l((x,16,23),(x,28,23),2,BRICK)
            l((x,24,23),(x,24,11),1,GOLD)
        b(13,11,3,23,3,4,METAL)
    elif title == "Trench Run":
        for y,h in ((6,12),(17,9),(27,14),(37,11)):
            b(5,y,3,12,7,h,METAL)
            b(32,y,3,12,7,h,BRICK)
            b(16,y,4+h,18,2,2,GLASS)
            b(15,y,5,1,5,2,EMBER)
        l((22,4,4),(25,43,4),4,METAL)
    elif title == "Cloud City":
        for x,y,h in ((11,13,17),(34,13,23),(18,30,15),(35,37,12)):
            d(x,y,4,5,5,h,METAL)
            d(x,y,h+4,7,7,3,BRICK)
            d(x,y,h+7,3,3,1,GLASS)
        l((10,13,16),(35,13,16),3,GOLD)
        l((17,30,13),(36,37,13),2,METAL)
    elif title == "Singularity":
        for z in (4,9,14,19):
            r = 17-(z-4)//2
            d(24,24,z,r,r,2,METAL,.74)
            l((24-r,24,z),(24+r,24,z),1,GOLD)
        d(24,24,13,5,5,5,CRYSTAL)
        d(24,24,18,3,3,4,LAMP)
    elif title == "Reef Engine":
        d(24,24,5,14,9,6,GLASS,.66)
        d(24,24,11,11,6,4,METAL,.60)
        for x,y in ((10,12),(14,34),(35,14),(36,34)):
            l((x,y,3),(x+3,y,13),2,LEAF)
            l((x+3,y,13),(x-2,y+3,16),2,EMBER)
            l((x+2,y,10),(x+3,y-5,13),1,GLASS)
    elif title == "Glass Hive":
        for x,y,r,h in ((15,13,7,18),(28,24,9,22),(13,32,6,15),(35,36,5,10)):
            d(x,y,4,r,r,h,GLASS,.64)
            d(x,y,h+4,r-2,r-2,2,GOLD,.72)
            d(x,y,4,r-2,r-2,3,EMBER)
        l((15,13,9),(28,24,9),3,METAL)
    elif title == "Ion Choir":
        for x in (11,18,30,37):
            for y in (14,27,36):
                b(x,y,4,2,2,10+(x%3)*3,METAL)
                d(x,y,14+(x%3)*3,2,2,2,GOLD)
        b(21,23,4,7,12,12,BRICK)
        l((24,24,16),(24,32,27),2,EMBER)
        l((15,27,18),(34,27,18),1,LAMP)
    elif title == "Dark Buildup":
        s(5,8,3,11,3,11,STONE)
        s(32,12,3,11,3,9,DIRT)
        b(17,8,3,13,32,1,WATER)
        for y in (13,22,33):
            l((10,y,12),(37,y,12),2,METAL)
            b(16,y-1,4,2,2,8,BRICK)
            b(30,y-1,4,2,2,8,LAMP)
    elif title == "Shadow Parade":
        b(8,16,4,32,18,2,BRICK)
        for x in (9,20,28,37):
            b(x,26,6,2,2,19,METAL)
            l((x,26,23),(x,14,23),2,GOLD)
            l((x,15,23),(x,15,10),1,GLASS)
        d(24,26,13,6,1,7,CRYSTAL)
        l((19,19,12),(29,19,12),2,EMBER)
    elif title == "Mycelium Relay":
        for x,y,h in ((11,14,12),(34,17,15),(22,26,21),(35,34,10),(14,35,13)):
            l((x,y,4),(x+1,y,h),3,LEAF)
            d(x+1,y,h,5,5,2,CRYSTAL)
            d(x+1,y,h+2,3,3,1,GOLD)
            l((24,23,4),(x,y,6),2,EMBER)
    elif title == "Paper Comet":
        for x,y in ((8,15),(29,25),(10,34)):
            b(x,y,4,13,2,7,BRICK)
            b(x,y,11,13,1,1,BONE)
            for stripe in range(3):
                b(x+2,y-1,6+stripe*2,9-stripe*2,1,1,GOLD)
        d(24,24,16,4,4,4,EMBER)
        l((24,24,18),(42,34,26),3,CRYSTAL)
    elif title == "Velvet Radar":
        d(24,24,4,15,15,2,BRICK)
        b(22,22,6,4,4,9,METAL)
        for z in range(13,23):
            ry = 8-abs(18-z)
            l((23+(z-17)//2,24-ry,z),(23+(z-17)//2,24+ry,z),1,GLASS)
        l((16,24,12),(31,24,18),2,LAMP)
        d(24,24,6,15,15,1,GOLD,.94)
    elif title == "Porcelain Storm":
        for z in range(5,14):
            r=6+z//2
            d(24,24,z,r,r,1,BONE,.68)
        d(24,24,4,8,8,2,BRICK,.65)
        l((14,23,6),(24,16,14),1,GOLD)
        l((24,16,14),(29,18,20),2,GLASS)
        for x,y in ((7,15),(34,34),(37,12)):
            d(x,y,4,3,3,5,BONE,.33)
    elif title == "Disco Jungle":
        for x,y,h in ((10,17,15),(31,14,18),(14,34,19),(33,32,16)):
            l((x,y,4),(x+3,y,h),2,LEAF)
            l((x+3,y,h),(x-4,y+7,h+3),2,GOLD)
            l((x+3,y,h),(x+10,y-5,h-4),3,LEAF)
            d(x+2,y,h+1,4,2,2,EMBER)
        d(24,24,5,8,8,2,METAL)
        d(24,24,7,3,3,2,LAMP)
    elif title == "Release":
        for x,y in ((9,25),(20,15),(27,30),(38,22)):
            d(x,y,4,6,5,1,WATER)
            d(x,y,10,6,5,2,GLASS)
            d(x,y,12,4,3,2,CRYSTAL)
            for dx,dy in ((-3,0),(2,-2),(2,2)):
                l((x+dx,y+dy,10),(x+dx+1,y+dy,5),1,GLASS)
        d(24,24,4,17,16,1,WATER)
    elif title == "Lantern Fair":
        for x,y in ((10,16),(31,25),(15,35)):
            b(x,y,4,8,6,4,BRICK)
            for z in range(4):
                b(x+z,y-1,8+z,8-z*2,8,1,EMBER)
            b(x+3,y-1,5,2,1,2,LAMP)
        for z in range(7,25):
            r = int(math.sqrt(max(0,81-(z-16)**2)))
            for y in (23-r,23+r):
                b(25,y,z,2,2,1,GOLD)
        l((25,15,16),(25,31,16),1,METAL)
        l((25,23,7),(25,23,24),1,METAL)
    elif title == "Briar Causeway":
        l((8,10,5),(39,36,5),5,BONE)
        for x,y in ((10,22),(19,14),(24,33),(37,23)):
            l((x,y,3),(x+2,y+1,15),3,DIRT)
            l((x+2,y+1,15),(x+7,y-3,21),2,DIRT)
            l((x+6,y-2,19),(x+9,y+5,20),1,LEAF)
        d(24,24,5,9,7,1,WATER)
    elif title == "Bathyal Engine":
        d(24,24,13,10,7,4,CRYSTAL)
        d(24,25,17,7,5,3,GLASS)
        d(17,21,16,2,2,2,LAMP)
        for x in (17,20,23,26,29,32):
            l((x,29,14),(x,37,10+x%4),2,CRYSTAL)
            l((x,37,10+x%4),(x-2,43,13),1,GLASS)
        d(24,24,4,14,10,1,WATER)
    else:
        raise ValueError(f"Missing landmark for {title}")


def carve(title, index):
    v = Volume()
    for y in range(SIDE):
        for x in range(SIDE):
            # Low stepped ground is traversable around the landmark. A cut at one
            # corner exposes the strata and makes camera orbit direction visible.
            ridge = math.sin((x + 3*index)*.21) + math.cos((y - 2*index)*.26)
            channel = abs(x-7-4*math.sin(y*.15+index)) < 2.4
            h = 1 if channel else 3 + int(ridge > .25) + int(ridge > 1.05)
            for z in range(h):
                v.put(x, y, z, WATER if channel else (DIRT if z == h-1 else STONE))
    v.box(7, 7, 3, 35, 35, 1, DIRT)
    for step in range(4):
        v.box(12+step*6, 7, 4, 2, 1, 2, LAMP)
        v.box(39, 12+step*6, 4, 1, 2, 2, LAMP)
    landmarks(v, title)
    return v


def bake(destination):
    width = SIDE * ACROSS * WORLDS_ACROSS
    height = SIDE * DOWN * math.ceil(len(WORLD_INDEX) / WORLDS_ACROSS)
    pixels = bytearray(width * height * 3)
    for title, index in WORLD_INDEX.items():
        v = carve(title, index)
        ox = (index % WORLDS_ACROSS) * SIDE * ACROSS
        oy = (index // WORLDS_ACROSS) * SIDE * DOWN
        for z in range(HEIGHT):
            for y in range(SIDE):
                for x in range(SIDE):
                    rgb = v.blocks[(z * SIDE + y) * SIDE + x]
                    px, py = ox + z % ACROSS * SIDE + x, oy + z // ACROSS * SIDE + y
                    k = (width * (height - 1 - py) + px) * 3
                    pixels[k] = rgb * 20
        goal = IMPACT_TARGETS[title]
        # Pin the cue to the nearest occupied voxel. Keep the lookup data in an
        # unused atlas cell outside the geometry and out of the traversal.
        occupied = ((x,y,z) for x in range(max(0,goal[0]-5), min(SIDE,goal[0]+6))
                    for y in range(max(0,goal[1]-5), min(SIDE,goal[1]+6))
                    for z in range(max(0,goal[2]-5), min(HEIGHT,goal[2]+6)) if v.material_at(x,y,z))
        target = min(occupied, key=lambda point: sum((a-b)**2 for a,b in zip(point,goal)))
        offset=(width*(height-oy-SIDE*DOWN)+ox+SIDE*ACROSS-1)*3
        pixels[offset:offset+3] = bytes(target)
        pixels[offset-3:offset] = bytes((DISTRICT_INDEX[title],0,0))
    Image.frombytes("RGB", (width, height), bytes(pixels)).save(destination, optimize=True)
    print(f"{len(WORLD_INDEX)} worlds · {width}×{height} atlas · {destination}")


if __name__ == "__main__":
    bake(EDITION / "shaders" / "LanternVolumes.png")
