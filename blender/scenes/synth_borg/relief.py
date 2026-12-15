"""The street beside each upper building is the local reference elevation."""
from dataclasses import dataclass
from functools import lru_cache
from heapq import heapify,heappop,heappush
from math import dist,hypot
from random import Random

import numpy as np

from .fabric import BLOCK,CENTRE,project
from .section import ARCADE_FLOOR,Volume
from .strata import history,surface


@dataclass(frozen=True,slots=True)
class Site:
    pad: Volume
    use: int
    prominence: float
    seed: int


def direction(points):
    xyz=np.array([project(x,y,0.) for x,y in points])-CENTRE
    return xyz/np.linalg.norm(xyz,axis=1,keepdims=True)


@lru_cache(maxsize=1)
def sites():
    from .wards import forums
    public={node[:2] for group in forums().values() for node in group}
    cells=[(i,j) for i in range(-18,18) for j in range(-18,18) if hypot(i+.5,j+.5)*BLOCK<=4210]
    centres=[((i+.5)*BLOCK,(j+.5)*BLOCK) for i,j in cells]
    normal=direction(centres)
    grades,cut,pressure=surface(normal)
    uses=history(normal)[1]
    result={}
    for cell,(x,y),grade,margin,strength,use in zip(cells,centres,grades,cut,pressure,uses):
        i,j=cell
        # The freight cut is the oldest transverse route to Night Exchange.
        if -6<=i<4 and j in (-1,0) or (i in (-2,0,1) and j==-2):continue
        if cell in public or (margin<0 and hypot(x,y)<3710):continue
        seed=39443*i+12071*j+982517
        rng=Random(seed)
        w,d=rng.uniform(160,193),rng.uniform(159,192)
        z=round(float(grade)/ARCADE_FLOOR)*ARCADE_FLOOR
        pad=Volume(f"grade:{i},{j}",x,y,z-44,w,d,z)
        result[cell]=Site(pad,int(use),float(strength),seed)
    reached=set()
    todo=[min(result)]
    while todo:
        cell=todo.pop()
        if cell in reached or cell not in result:continue
        reached.add(cell)
        i,j=cell
        todo.extend(((i-1,j),(i+1,j),(i,j-1),(i,j+1)))
    return {c:p for c,p in result.items() if c in reached}


@lru_cache(maxsize=1)
def crowns():
    result={}
    city=sites()
    anchor=max(city,key=lambda c:city[c].prominence+.00072*city[c].pad.top-.00004*hypot(*c)*BLOCK)
    for cell,site in city.items():
        pad=site.pad
        rng=Random(site.seed+147)
        i,j=cell
        p=site.prominence
        if cell!=anchor and rng.random()>.12+.32*p:continue
        w,d=rng.uniform(78,129),rng.uniform(76,133)
        scale=rng.uniform(.76,1.66)+p*rng.uniform(.64,2.18)
        if rng.random()<.068*p:scale+=rng.uniform(1.8,3.65)
        if cell==anchor:w,d,scale=138,133,7.26
        height=round(min(w,d)*scale/ARCADE_FLOOR)*ARCADE_FLOOR
        result[cell]=Volume(f"core:{i},{j}",pad.x+rng.uniform(-6,6),pad.y+rng.uniform(-6,6),
                            pad.top-3.2,w,d,pad.top+height)
    return result


@lru_cache(maxsize=1)
def corners():
    xy=sorted({(i+u,j+v) for i,j in sites() for u in (0,1) for v in (0,1)})
    relief=surface(direction((i*BLOCK,j*BLOCK) for i,j in xy))[0]
    graph={p:[] for p in xy}
    for i,j in xy:
        for a,b in ((1,0),(0,1)):
            q=i+a,j+b
            if q not in graph:continue
            steps=[project((i+a*t/4)*BLOCK,(j+b*t/4)*BLOCK,0) for t in range(5)]
            rise=.12*4*min(dist(u,v) for u,v in zip(steps,steps[1:]))
            graph[i,j].append((q,rise))
            graph[q].append(((i,j),rise))

    def envelope(sign):
        height=dict(zip(xy,map(float,sign*relief)))
        heap=[(h,p) for p,h in height.items()]
        heapify(heap)
        while heap:
            h,p=heappop(heap)
            if h>height[p]:continue
            for q,rise in graph[p]:
                if h+rise<height[q]:
                    height[q]=h+rise
                    heappush(heap,(h+rise,q))
        return height
    low,high=envelope(1),envelope(-1)
    return {p:(low[p]-high[p])*.5 for p in xy}


def bearing(i,j):
    pad=sites()[i,j].pad
    low=min(corners()[i+u,j+v] for u in (0,1) for v in (0,1))
    high=max(corners()[i+u,j+v] for u in (0,1) for v in (0,1))
    return Volume(pad.id,pad.x,pad.y,min(pad.bottom,low-35),BLOCK,BLOCK,max(pad.top,high))

@lru_cache(maxsize=1)
def arcade():
    from .wards import wards,plots
    bounds={}
    for cell,site in sites().items():
        i,j=cell
        banks=[w for k in range(3) if (w:=wards().get((i,j,k)))]
        planted=banks[-1].lid if banks else None
        floor=planted.top if planted else -8.
        width,depth=(planted.width,planted.depth) if planted else (179.,179.)
        houses=plots().get(cell)
        under=floor+175 if planted else 351.
        pad=site.pad
        if houses:axis=int(bool(houses[0]["facing"][0]))
        else:axis=site.seed%2
        banks=[]
        for sign in (-1,1):
            dx,dy=(0,sign*depth*.43) if axis else (sign*width*.43,0)
            w,d=(width*.73,depth*.124) if axis else (width*.124,depth*.73)
            banks.append(Volume(f"wall:{i},{j}:{sign}",pad.x+dx,pad.y+dy,
                                floor-2.1,w,d,under+6.3))
        banks.append(Volume(f"bank:{i},{j}:upper",pad.x,pad.y,under,214,214,pad.top-27))
        bounds[cell]=tuple(banks)
    return bounds


@lru_cache(maxsize=1)
def galleries():
    """The banks along one street share landings across several construction sites."""
    result={}
    for cell,(a,b,mass) in arcade().items():
        site=sites()[cell]
        i,j=cell
        rng=Random(site.seed+947)
        faces=[(dx,dy) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)) if (i+dx,j+dy) not in sites()]
        if not faces and rng.random()>.38:continue
        dx,dy=rng.choice(faces or ((0,-1),(1,0),(-1,0),(0,1)))
        along=i if dy else j
        side=(i if dx else j)
        phase=Random(503*(along//4)+7561*side+dx*37+dy*91)
        levels=[ARCADE_FLOOR*phase.randint(387,423)]
        if faces and mass.top>2060:levels.append(ARCADE_FLOOR*phase.randint(478,519))
        elif not faces and mass.top>2080 and rng.random()<.6:levels[0]+=ARCADE_FLOOR*91
        row=[]
        for k,z in enumerate(levels):
            depth=rng.uniform(30.,38.)
            width=rng.uniform(82.,137.)
            rise=rng.uniform(41,98)
            shift=rng.uniform(-17,17)
            setback=51.+depth*.5
            x,y=mass.x+dx*setback-dy*shift,mass.y+dy*setback+dx*shift
            w,d=(depth,width) if dx else (width,depth)
            venue=Volume(f"gallery:{i},{j}:{k}",x,y,z,w,d,z+rise)
            reach=rng.uniform(114,142) if faces else 109.
            extent=reach-42
            mid=(reach+42)/2
            w,d=(extent,201.) if dx else (201.,extent)
            floor=Volume(f"landing:{i},{j}:{k}",mass.x+mid*dx,mass.y+mid*dy,z-rng.uniform(9,16),w,d,z)
            row.append((floor,venue,(dx,dy),(site.use+k+1)%3))
        result[cell]=tuple(row)
    return result


def walls(cell):
    body=arcade()[cell][-1]
    low=body.bottom
    for floor,venue,(dx,dy),use in galleries().get(cell,()):
        yield Volume(body.id,body.x,body.y,low,body.width,body.depth,floor.top)
        low=venue.top+23
        yield Volume(body.id,body.x-26*dx,body.y-26*dy,floor.top,
                     body.width-52*abs(dx),body.depth-52*abs(dy),low)
    yield Volume(body.id,body.x,body.y,low,body.width,body.depth,body.top)


def stock(cell):
    site=sites()[cell]
    p=site.pad
    height=(65.+(73.+site.prominence*48)*Random(site.seed+81).random())
    return Volume("houses:"+p.id[6:],p.x,p.y,p.top,p.width*.935,p.depth*.935,p.top+height)


def volumes():
    for cell,pile in arcade().items():
        yield from pile[:2]
        yield from walls(cell)
        for floor,venue,_,_ in galleries().get(cell,()):
            yield floor
            yield venue
        yield bearing(*cell)
        if cell not in crowns():yield stock(cell)
