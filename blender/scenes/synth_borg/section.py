"""The occupied cross-section of the city, measured in survey metres."""
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache
from math import cos, floor, hypot, sin
from random import Random

from .traffic import BLOCK, NODES, OPEN_LINKS
from .strata import HEIGHTS

STREETS=tuple(sorted((a,b) for a,b in OPEN_LINKS if a<b))
DECK=-.08
FOUNDATION=-10.
ARCADE_FLOOR=3.58
CROWN=3650.


@dataclass(frozen=True,slots=True)
class Volume:
    id: str
    x: float
    y: float
    bottom: float
    width: float
    depth: float
    top: float

    @property
    def bounds(self):
        return ((self.x-self.width/2,self.y-self.depth/2,self.bottom),
                (self.x+self.width/2,self.y+self.depth/2,self.top))

    def covers(self,x,y,margin=0.):
        return abs(x-self.x)<=self.width*.5+margin and abs(y-self.y)<=self.depth*.5+margin

    def cuts(self,a,b,margin=0.):
        start,end=0.,1.
        for p,q,lo,hi in zip(a,b,*self.bounds):
            lo-=margin
            hi+=margin
            if abs(p-q)<1e-8:
                if p<lo or p>hi:return False
            else:
                first,last=(lo-p)/(q-p),(hi-p)/(q-p)
                if first>last:first,last=last,first
                start,end=max(start,first),min(end,last)
                if start>end:return False
        return True


def street_point(edge,along=0.,across=0.):
    (i,j),(u,v)=edge
    return (((i+u)*BLOCK*.5)+(u-i)*along+(v-j)*across,
            ((j+v)*BLOCK*.5)+(v-j)*along+(u-i)*across)


@lru_cache(maxsize=1)
def trunk():
    """Route the primary light through the same open links that carry traffic."""
    end=max(i for i,j in NODES if j==0)
    queue=deque([((-end,0),)])
    visited={(-end,0)}
    while queue:
        path=queue.popleft()
        if path[-1]==(end,0):return path
        for target in sorted(NODES[path[-1]],key=lambda p:(abs(p[1]),-p[0])):
            if target not in visited:
                visited.add(target)
                queue.append((*path,target))
    raise ValueError("No connected city crossing")


@lru_cache(maxsize=1)
def guides():
    """Emitter centre lines, mounting heights, widths and relative radiance."""
    route=trunk()
    primary={tuple(sorted(edge)) for edge in zip(route,route[1:])}
    runs=[]
    for edge in STREETS:
        (i,j),(x,y)=edge
        axis=int(i==x)
        if edge in primary:
            runs.append((edge,"amber",0.,DECK,BLOCK,.46,3.1))
        for side in (-1,1):
            if (i*13+j*3+axis+2*side)%5<2:
                length=107+(i*11+j*41)%55
                runs.append((edge,"route" if axis else "amber",side*28.82,.74,length,.22,.62))
    return tuple(runs)


@lru_cache(maxsize=1)
def vaults():
    result={}
    for a,b in STREETS:
        x,y=street_point((a,b))
        rng=Random(15121*a[0]+1979*b[1]+139*(a[0]==b[0]))
        length=BLOCK-2*rng.uniform(10,37)
        width=78.
        floor_height=4.8*ARCADE_FLOOR+rng.uniform(0,4.6)
        w,d=(width,length) if a[0]==b[0] else (length,width)
        result[a,b]=Volume(f"vault:{a[0]},{a[1]}:{b[0]},{b[1]}",x,y,floor_height,w,d,floor_height+3.1)
    return result


def portals(edge):
    cover=vaults()[edge]
    half=min(78.,max(cover.width,cover.depth)*.5-4)
    return -half,-half/3,half/3,half


def ceiling_lights(edge):
    cover=vaults()[edge]
    for index,along in enumerate(portals(edge)):
        side=-1 if (index+edge[0][0]+edge[0][1])%2 else 1
        x,y=street_point(edge,along,12.7*side)
        yield x,y,cover.bottom-1.4,side


@lru_cache(maxsize=1)
def vents():
    outlets={}
    for edge,cover in vaults().items():
        if hypot(cover.x,cover.y)>810:continue
        outlets[edge]=tuple((*street_point(edge,along,side*27.22),DECK+.16)
                            for along,side in ((-48,-1),(35,1)))
    return outlets


@lru_cache(maxsize=1)
def towers():
    result={}
    for i in range(-15,15):
        for j in range(-15,15):
            rng=Random(1979+86117*i+2027*j)
            x,y=BLOCK*(i+.5)+rng.uniform(-9,9),BLOCK*(j+.5)+rng.uniform(-9,9)
            radius=hypot(x-120,y+100)
            if radius>3350 or radius<397 or rng.random()<.19:continue
            weight=.53+.28*sin(x/394+y/251)+.19*cos(y/281-x/427)
            taper=min(1,(3590-radius)/1080)
            inner=.56+.44*min(1,weight*1.18)
            height=taper*inner*(465+1980*weight*rng.uniform(.33,1)+1570*rng.random()**4)
            if (i,j)==(-3,2):height=CROWN
            height=round(min(height,CROWN)/ARCADE_FLOOR)*ARCADE_FLOOR
            w,d=rng.uniform(102,138),rng.uniform(87,140)
            result[i,j]=Volume(f"core:{i},{j}",x,y,FOUNDATION,w,d,height)
    return result


@lru_cache(maxsize=1)
def spans():
    links=[]
    cores=towers()
    for (i,j),start in cores.items():
        for axis in (0,1):
            end=cores.get((i+1-axis,j+axis))
            if end is None:continue
            rng=Random(331*i+7253*j+2387*axis)
            if rng.random()>.34:continue
            ceiling=min(start.top,end.top)-115
            if ceiling<680:continue
            h=round(rng.uniform(596,ceiling)/ARCADE_FLOOR)*ARCADE_FLOOR
            if any(level-44<h<level+42 for level in HEIGHTS):h-=26*ARCADE_FLOOR
            x,y=(start.x+end.x)/2,(start.y+end.y)/2
            w,d=(17,end.y-start.y) if axis else (end.x-start.x,17)
            links.append(Volume(f"link:{i},{j}:{axis}",x,y,h,w,d,h+13.6))
    return tuple(links)


@lru_cache(maxsize=1)
def sections():
    from .wards import volumes as inhabited
    cells=defaultdict(list)
    volumes=(*towers().values(),*spans(),*vaults().values(),*inhabited(),
             Volume("exchange:canopy",120,-45.25,83.3,75.2,25.1,85.6),
             Volume("exchange:spire",131,-138,-2,75,82,260))
    for body in volumes:
        a,b=body.bounds
        for i in range(floor(a[0]/BLOCK),floor(b[0]/BLOCK)+1):
            for j in range(floor(a[1]/BLOCK),floor(b[1]/BLOCK)+1):
                cells[i,j].append(body)
    return dict(cells)


def overhead(x,y,h):
    nearby=sections().get((floor(x/BLOCK),floor(y/BLOCK)),())
    return min((o.bottom for o in nearby if o.top>h and o.covers(x,y)),default=float("inf"))


def clear(a,b,margin=0.):
    cells=sections()
    def indices(x,y):
        return range(floor((min(x,y)-margin)/BLOCK),floor((max(x,y)+margin)/BLOCK)+1)
    for i in indices(a[0],b[0]):
        for j in indices(a[1],b[1]):
            for body in cells.get((i,j),()):
                if body.cuts(a,b,margin):return False
    return True
