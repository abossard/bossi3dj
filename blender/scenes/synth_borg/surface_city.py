"""The occupied upper surface and the inhabited sides of deep cuts."""
from math import hypot
from random import Random

from .architecture import Batch
from .relief import sites,crowns,corners,arcade,stock,walls,galleries
from . import frontage
from .traffic import BLOCK


def district(b,cell):
    i,j=cell
    site=sites()[cell]
    p=site.pad
    rng=Random(site.seed+965)
    close=hypot(p.x,p.y)<1400
    tint=("amber","service","cyan")[site.use]
    first,other,mass=arcade()[cell]
    for v in (first,other):
        b.box("industrial",v.x,v.y,v.bottom,v.width,v.depth,v.top-v.bottom,cut=.36,taper=.93)
        b.box("hull",v.x,v.y,v.top-24,v.width*1.43,v.depth*1.19,24.,cut=.27)
        b.box("iron",v.x,v.y,v.top-11,v.width*1.86,v.depth*1.36,13.,cut=.27)
    for stage in walls(cell):
        span=stage.top-stage.bottom
        count=max(1,round(span/rng.uniform(194,420)))
        cuts=[stage.bottom]+[stage.bottom+span*(row+rng.uniform(-.23,.23))/count
                             for row in range(1,count)]+[stage.top]
        w,d=stage.width,stage.depth
        for row,(z,top) in enumerate(zip(cuts,cuts[1:])):
            rise=top-z
            hollow=stage.x!=mass.x or stage.y!=mass.y
            setback=rng.uniform(.92,.994) if top==mass.top else rng.uniform(.77,.958)
            chamfer=rng.uniform(.09,.48)
            skin="industrial" if (row+site.use)%3==0 else "tower"
            lip=rng.uniform(6,21)
            b.box(skin,stage.x,stage.y,z-1,w*setback,d*setback,rise-lip+2,cut=chamfer,taper=rng.uniform(.84,1.))
            b.box("hull" if hollow else skin,stage.x,stage.y,top-lip-2,w*.948,d*.948,
                  lip+1,cut=chamfer,taper=1.054)
            b.box("panel",stage.x,stage.y,top-2.7,w,d,2.56,cut=chamfer,roof="deck")
            if not hollow and (close or rng.random()<.44):
                axis=rng.randrange(2)
                side=rng.choice((-1,1))
                width,depth=(d,w) if axis else (w,d)
                def strip(key,along,length,extent,out,floor,height):
                    u,v=(side*out,along) if axis else (along,side*out)
                    b.box(key,p.x+u,p.y+v,floor,extent if axis else length,
                          length if axis else extent,height,cut=.14)
                offset=width*rng.uniform(-.18,.18)
                strip("hull",offset,width*.41,34,depth*.417,top-44,41.5)
                strip("edge",offset,width*.41,8.6,depth*.488,top-31,4.16)
                strip(tint,offset,width*.36,2.3,depth*.509,top-30,1.06)
                if close:
                    for s in (-1,1):
                        strip("panel",offset+s*width*.121,5.37,24.,depth*.426,z+5,rise-29)
    for floor,venue,facing,use in galleries().get(cell,()):
        gallery(b,site,floor,venue,facing,use,close)
    street(b,cell)
    if cell not in crowns():
        from .roofline import build
        build(b,stock(cell),site.use,site.seed,2 if hypot(p.x,p.y)<960 else 1 if hypot(p.x,p.y)<2150 else 0)


def gallery(b,site,floor,venue,facing,use,close):
    dx,dy=facing
    h=floor.top
    depth=floor.width if dx else floor.depth
    origin=site.pad
    def point(t,u,z):
        return origin.x+dx*u-dy*t,origin.y+dy*u+dx*t,z
    def front(t):
        return 42+depth-15*(t/101)**2
    n=10 if close else 6
    for k in range(n):
        a=201*(k/n-.5)
        c=201*((k+1)/n-.5)
        for lo,hi in ((42,79),(79,None)):
            ring=[point(a,lo,h),point(a,hi or front(a),h),point(c,hi or front(c),h),point(c,lo,h)]
            b.prism("tower",[(x,y) for x,y,_ in ring],floor.bottom,h-floor.bottom,roof="express")
        u,v=ring[1:3]
        b.beam("metal",u,v,1.69)
        if k%4!=1:
            b.beam(("amber","service","bay")[use],(*u[:2],h+.84),(*v[:2],h+.84),.44)
        if k%2==0:
            mid=(a+c)/2
            b.beam("hull",point(mid,59,h-49),point(mid,front(mid)-9,h-7),8.4)
    frontage.build(b,venue,use,facing,site.seed+int(h),2 if close else 1 if hypot(origin.x,origin.y)<2400 else 0)


def street(b,cell):
    """The four streets share the same boundary positions with neighbouring districts."""
    p=sites()[cell].pad
    i,j=cell
    h=p.top
    w,d=p.width,p.depth
    for a in range(4):
        for c in range(4):
            x,y=p.x+(a-1.5)*w/4,p.y+(c-1.5)*d/4
            b.box("industrial",x,y,p.bottom,w/4,d/4,h-p.bottom,roof="deck")
    edge=((0,0),(1,0),(1,1),(0,1))
    rim=[((i+x)*BLOCK,(j+y)*BLOCK,corners()[i+x,j+y]) for x,y in edge]
    verge=[(p.x+(x-.5)*(BLOCK-25),p.y+(y-.5)*(BLOCK-25),z)
           for (x,y),(_,_,z) in zip(edge,rim)]
    inner=[(p.x+(x-.5)*w,p.y+(y-.5)*d,h) for x,y in edge]
    def split(points,q,t):
        return tuple(x+(y-x)*t for x,y in zip(points[q-1],points[q]))
    for q in range(4):
        for step in range(4):
            start,end=step/4,(step+1)/4
            for outer,inside,wall,finish in ((rim,verge,"industrial","express"),
                                             (verge,inner,"panel","industrial")):
                top=[split(outer,q,start),split(outer,q,end),split(inside,q,end),split(inside,q,start)]
                bottom=[(x,y,z-32) for x,y,z in top]
                profile=(wall,"hull","industrial","hull","iron",finish)
                b.mesh(bottom+top,((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)),profile)
            if step in (0,2):
                a,c=top[3],top[2]
                u,v=split((a,c),1,.06),split((a,c),1,.91)
                b.beam("edge",u,v,.91)
                if step==0 or hypot(p.x,p.y)<1400:
                    b.beam(("amber","service","bay")[sites()[cell].use],
                           (u[0],u[1],h+.41),(v[0],v[1],h+.41),.25)


def build():
    city=Batch()
    for cell in sites():district(city,cell)
    return city
