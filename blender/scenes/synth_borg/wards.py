"""Streets and buildings on the roofs of older works, in survey metres."""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from math import hypot
from random import Random

import numpy as np

from .fabric import BLOCK,CENTRE,project
from .section import FOUNDATION,Volume,towers
from .strata import HEIGHTS,history
from .traffic import make_stops

USES=("works","habitat","market")
HALLS={(0,0):1,(-1,0):1,(1,0):2}
CUT={(-1,-1),(0,-1),(1,-1)}
EXCHANGE=(0,0,0)


@dataclass(frozen=True,slots=True)
class Ward:
    key: tuple
    use: int
    seed: int
    base: Volume
    lid: Volume
    hall: bool


@lru_cache(maxsize=1)
def wards():
    from .high_city import stacks
    cells=[(i,j) for i in range(-19,19) for j in range(-19,19)
           if hypot(i+.5,j+.5)*BLOCK<4510 and (i,j) not in CUT]
    radial=np.array([project((i+.5)*BLOCK,(j+.5)*BLOCK,0) for i,j in cells])-CENTRE
    counts,uses,age=history(radial/np.linalg.norm(radial,axis=1,keepdims=True))
    stock={c:HALLS.get(c,int(n)) for c,n in zip(cells,counts)}
    for name,(_,_,h),_,_ in stacks():
        cell=tuple(map(int,name.split(":")[1].split(",")))
        if cell in stock:stock[cell]=min(stock[cell],sum(level<h-26 for level in HEIGHTS))
    result={}
    for (i,j),use,density in zip(cells,uses,age):
        cell=i,j
        x,y=(i+.5)*BLOCK,(j+.5)*BLOCK
        seed=194417*i+31907*j+1093
        rng=Random(seed)
        hall=cell in HALLS or (stock[cell] and cell not in towers() and rng.random()<.046)
        count=stock[cell]
        while count and not any(stock.get(c,0)>=count for c in ((i-1,j),(i+1,j),(i,j-1),(i,j+1))):
            count-=1
        if cell in HALLS:count=HALLS[cell]
        w,d=(rng.uniform(148,161) for _ in range(2))
        if hall:w=d=162.
        previous=FOUNDATION
        for layer,h in enumerate(HEIGHTS[:count]):
            key=i,j,layer
            code=f"{i},{j}:{layer}"
            crown=hall and layer==count-1
            current=2 if crown else int(use if layer==count-1 else (layer+int(density>.64))%2)
            if layer:
                w=min(161,max(133,w+rng.uniform(-19,10)))
                d=min(161,max(133,d+rng.uniform(-19,10)))
            depth=rng.uniform(9,16)
            setback=(.91,.71,.58)[layer]
            inset=.16*rng.random() if layer else .045
            a,b=(setback-inset,setback) if (i+2*j)%3 else (setback,setback-inset)
            base=Volume("bank:"+code,x,y,previous,w*a,d*b,h-depth+2.5)
            lid=Volume("roof:"+code,x,y,h-depth,w,d,h)
            result[key]=Ward(key,current,seed+733*layer,base,lid,bool(crown))
            previous=h-1.1
    connected=set()
    queue=[EXCHANGE]
    while queue:
        key=queue.pop()
        if key in connected or key not in result:continue
        connected.add(key)
        i,j,k=key
        for x,y in ((i+1,j),(i,j+1),(i-1,j),(i,j-1)):
            if x==i and -4<=i<0 and {y,j}=={-1,0}:continue
            queue.append((x,y,k))
        queue.append((i,j,k+1))
    return {key:ward for key,ward in result.items() if key in connected}


@lru_cache(maxsize=1)
def crossings():
    """Span the shortest available gaps first. Give busy interchanges a second way out."""
    bank=wards()
    roots={key:key for key in bank}
    def root(key):
        while roots[key]!=key:
            roots[key]=roots[roots[key]]
            key=roots[key]
        return key
    stops={tuple(sorted(stop.edge)) for stop in make_stops().values()}
    options=[]
    for a,ward in bank.items():
        i,j,k=a
        for axis in (0,1):
            b=i+1-axis,j+axis,k
            if b not in bank:continue
            if axis and -4<=i<0 and j==-1:continue
            road=((b[0],b[1]),(i+1,j+1))
            hub=road in stops or ward.hall or bank[b].hall
            rng=Random(ward.seed+413*axis)
            priority=rng.random()-.45*hub-.23*(ward.use==bank[b].use)
            options.append((priority,a,b,axis,hub))
    links={}
    for score,a,b,axis,hub in sorted(options):
        ra,rb=root(a),root(b)
        if ra==rb and score>.04:continue
        roots[rb]=ra
        first,last=bank[a].lid,bank[b].lid
        rng=Random(bank[a].seed+971*axis)
        width=rng.uniform(48,78) if hub else rng.uniform(16,49)
        breadth=(first.depth,last.depth) if not axis else (first.width,last.width)
        shift=rng.uniform(-1,1)*(min(breadth)-width)*.37
        start=(first.y+first.depth/2 if axis else first.x+first.width/2)-10
        end=(last.y-last.depth/2 if axis else last.x-last.width/2)+10
        along=(start+end)*.5
        x,y=(first.x+shift,along) if axis else (along,first.y+shift)
        w,d=(width,end-start) if axis else (end-start,width)
        h=first.top
        code=f"walk:{a[0]},{a[1]}:{a[2]}:{axis}"
        links[a,b]=Volume(code,x,y,h-(17.5 if hub else 10.7),w,d,h)
    return links


@lru_cache(maxsize=1)
def neighbours():
    graph=defaultdict(list)
    for a,b in crossings():
        graph[a].append(b)
        graph[b].append(a)
    for i,j,k in wards():
        if k:
            graph[i,j,k].append((i,j,k-1))
            graph[i,j,k-1].append((i,j,k))
    return dict(graph)


@lru_cache(maxsize=1)
def forums():
    """A large concert roof needs four adjacent sites that can carry its ring."""
    result={}
    reserved=set()
    for i,j,layer in sorted(wards(),key=lambda k:(-k[2],hypot(k[0]+1,k[1]+1))):
        cells=tuple((x,y,layer) for x in (i,i+1) for y in (j,j+1))
        if any(c in reserved or c not in wards() or wards()[c].hall or
               (*c[:2],layer+1) in wards() or
               (c[:2] in towers() and towers()[c[:2]].top>HEIGHTS[layer]-10) for c in cells):
            continue
        if any(hypot(i+1-x,j+1-y)<5 for x,y,k in result):continue
        result[i+1,j+1,layer]=cells
        reserved.update(cells)
    return result


@lru_cache(maxsize=1)
def plots():
    result={}
    public={key for group in forums().values() for key in group}
    for key,ward in wards().items():
        i,j,k=key
        if (i,j,k+1) in wards():continue
        lid=ward.lid
        result[i,j]=[]
        core=towers().get((i,j))
        if key in public or ward.hall or (core and core.top>lid.top-2):continue
        rng=Random(ward.seed)
        radius=hypot(lid.x,lid.y)
        detail=2 if radius<920 else 1 if radius<2130 else 0
        edges=neighbours().get(key,())
        link=next((p for p in edges if p[2]==k),None)
        axis=(link[1]!=j) if link else rng.random()<.5
        along,across=(lid.width,lid.depth) if axis else (lid.depth,lid.width)
        n=1 if rng.random()<.39 else 2
        for part in range(n):
            side=1 if part else -1
            length=along*rng.uniform(.54,.78)
            depth=across*rng.uniform(.218,.316)
            dx,dy=rng.uniform(-.055,.055)*along,side*(across*.375-depth*.5) if n==2 else 0.
            if not axis:dx,dy=dy,dx
            pos=(lid.x+dx,lid.y+dy,lid.top)
            h=rng.uniform(38.,69. if k==0 else 127.)
            w,d=(length,depth) if axis else (depth,length)
            facing=(0,-side) if axis else (-side,0)
            result[i,j].append(dict(id=f"block:{i},{j}:roof{part}",parent=f"district:{i},{j}",
                        position=pos,size=(w,d,h),use=USES[ward.use],style="gallery",detail=detail,
                        seed=ward.seed+part,facing=facing))
    return result


def volumes():
    for i,j,k in forums():
        h=HEIGHTS[k]
        yield Volume(f"forum:{i},{j}:{k}",i*BLOCK,j*BLOCK,h,375,375,h+152)
    for ward in wards().values():
        yield ward.base
        yield ward.lid
        if ward.hall:
            lid=ward.lid
            yield Volume("hall:"+lid.id[5:],lid.x,lid.y,lid.top,137,137,lid.top+63)
    for blocks in plots().values():
        for lot in blocks:
            x,y,z=lot["position"]
            width,depth,h=lot["size"]
            yield Volume(lot["id"],x,y,z,width,depth,z+h)
    yield from crossings().values()
