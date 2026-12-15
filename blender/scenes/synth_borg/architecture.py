"""Street plans and construction in metres above the Planet."""
from collections import defaultdict
from math import cos, sin, pi, hypot
from random import Random

from .fabric import BLOCK, EXCHANGE, WORLD
from .traffic import make_stops, LANES, OPEN_LINKS
from .section import ARCADE_FLOOR, DECK, guides, street_point
from .exchange import exchange

TAU = 2*pi
METAL = ("iron", "hull", "panel", "black", "edge")
LAMPS = ("route","cyan","blue","service","amber","magenta")


class Batch:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.m=[]

    def mesh(self,points,faces,materials):
        offset=len(self.v)
        self.v.extend(points)
        self.f.extend(tuple(offset+i for i in face) for face in faces)
        self.m.extend(materials)

    def quad(self,mat,a,b,c,d):
        n=len(self.v)
        self.v.extend((a,b,c,d))
        self.f.append((n,n+1,n+2,n+3))
        self.m.append(mat)

    def prism(self,mat,loop,z,h,taper=1.,roof=None):
        n=len(self.v)
        k=len(loop)
        self.v.extend((x,y,z) for x,y in loop)
        if taper==1:
            self.v.extend((x,y,z+h) for x,y in loop)
        else:
            cx=sum(x for x,_ in loop)/k
            cy=sum(y for _,y in loop)/k
            self.v.extend((cx+(x-cx)*taper,cy+(y-cy)*taper,z+h) for x,y in loop)
        for i in range(k):
            j=(i+1)%k
            self.f.append((n+i,n+j,n+j+k,n+i+k))
        self.f.extend((tuple(range(n+k-1,n-1,-1)),tuple(range(n+k,n+2*k))))
        self.m.extend([mat]*(k+1))
        self.m.append(roof or mat)

    def box(self,mat,x,y,z,w,d,h,angle=0,cut=0,taper=1.,roof=None):
        if not angle and not cut and max(w,d)>65 and min(w,d)<20:
            count=int(max(w,d)/21)+1
            for i in range(count):
                shift=(i+.5)/count-.5
                self.box(mat,x+shift*w if w>d else x,y if w>d else y+shift*d,z,
                         w/count if w>d else w,d if w>d else d/count,h,roof=roof)
            return
        a,b=w*.5,d*.5
        if cut:
            c=min(a,b)*cut
            steps=3 if abs(x)+abs(y)<900 and c>.3 else 1
            corners=[]
            for i,(sx,sy) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
                for j in range(steps+1):
                    t=TAU*(i+2+j/steps)/4
                    corners.append((sx*(a-c)+c*cos(t),sy*(b-c)+c*sin(t)))
        else:
            corners=[(-a,-b),(a,-b),(a,b),(-a,b)]
        if angle:
            co,si=cos(angle),sin(angle)
            points=[(x+u*co-v*si,y+v*co+u*si) for u,v in corners]
        else:
            points=[(x+u,y+v) for u,v in corners]
        self.prism(mat,points,z,h,taper,roof)

    def drum(self,mat,x,y,z,r,h,sides=12,taper=1.,roof=None):
        self.prism(mat,[(x+cos(TAU*i/sides)*r,y+sin(TAU*i/sides)*r) for i in range(sides)],z,h,taper,roof)

    def beam(self,mat,a,b,width):
        ax,ay,az=a
        bx,by,bz=b
        dx,dy,dz=bx-ax,by-ay,bz-az
        span=hypot(dx,dy)
        length=hypot(span,dz)
        if not length:
            return
        u,v=(-dy/span,dx/span) if span else (1,0)
        p,q,r=-dz*v/length,dz*u/length,(dx*v-dy*u)/length
        n=len(self.v)
        for x,y,z in (a,b):
            for s,t in ((1,1),(-1,1),(-1,-1),(1,-1)):
                self.v.append((x+width*(s*u+t*p)*.5,y+width*(s*v+t*q)*.5,z+t*width*r*.5))
        self.f.extend((n+i,n+(i+1)%4,n+(i+1)%4+4,n+i+4) for i in range(4))
        self.f.extend(((n+3,n+2,n+1,n),(n+4,n+5,n+6,n+7)))
        self.m.extend([mat]*6)


def districts(seed=WORLD):
    from .wards import plots
    upper=plots()
    for i in range(-19,19):
        for j in range(-19,19):
            x,y=(i+.5)*BLOCK,(j+.5)*BLOCK
            distance=hypot(x,y)
            if distance>4560 or (i,j)==(0,-1):
                continue
            if (i,j) in upper:
                yield from upper[i,j]
                continue
            rng=Random(seed+1123*i+8111*j)
            pressure=max(0,1-distance/5100)
            intensity=.23+.65*pressure+.21*sin(.58*i-.27*j)
            activity=rng.random()
            kind="station" if abs(j+.5)<1 else "habitat" if activity<.54 else "works" if activity<.83 else "relay"
            detail=2 if distance<950 else 1 if distance<2210 else 0
            divisions=1 if detail==0 or kind=="relay" else (3 if rng.random()<.28 else 2)
            size=148/divisions
            for a in range(divisions):
                for b in range(divisions):
                    px=x-74+(a+.5)*size
                    py=y-74+(b+.5)*size
                    w=size*rng.uniform(.61,.94)
                    d=size*rng.uniform(.55,.94)
                    h=23+intensity*(67+246*rng.random()**2.1)
                    if kind=="works":h*=.46
                    if kind=="relay":h*=1.59
                    if (i,j) in ((-1,0),(0,0),(-1,-1)):h*=.48
                    if (i,j) in ((1,-1),(2,1),(-1,2)):h+=(.5+.5*rng.random())*223
                    if (i,j,a,b)==(1,0,0,0):h=487
                    style=rng.choice(("rib","step","spire","drum","blade","vault"))
                    if kind=="works":style=rng.choice(("drum","vault","step"))
                    px+=rng.uniform(-.43,.43)*(size-w)
                    py+=rng.uniform(-.43,.43)*(size-d)
                    yield {"id":f"block:{i},{j}:{a},{b}", "parent":f"district:{i},{j}",
                           "position":(px,py,0),"size":(w,d,h),"use":kind,"style":style,
                           "detail":detail,"seed":rng.getrandbits(31)}


def build_block(batch,lot):
    x,y,z=lot["position"]
    w,d,h=lot["size"]
    if "facing" in lot:
        from .frontage import build
        from .wards import USES,Volume
        site=Volume(lot["id"],x,y,z,w,d,z+h)
        build(batch,site,USES.index(lot["use"]),lot["facing"],lot["seed"],lot["detail"])
        return
    style,k=lot["style"],lot["detail"]
    rng=Random(lot["seed"])
    edge=min(w,d)
    base=lot["use"]
    cladding="tower" if base!="works" else "industrial"
    shade=rng.choice(METAL[:4])
    top="roof"
    lamp=rng.choices(LAMPS,(8,4,4,5,5,2))[0]
    cut=rng.uniform(.11,.37) if style in ("spire","blade","vault") else 0
    if not k:
        batch.box(cladding,x,y,-2,w,d,h,cut=cut,taper=.83 if cut else 1,roof=top)
        batch.box("roof",x,y,h-2,w*.54,d*.64,4)
        return
    podium=min(.28*h,16+rng.random()*19)
    batch.box("industrial",x,y,-1,w,d,podium+1,cut=.13,roof=top)
    batch.box(shade,x,y,podium-2,w*1.025,d*1.025,2.8,cut=.12,roof=top)
    if style=="drum":
        radius=edge*.43
        batch.drum(cladding,x,y,podium,radius,h-podium,20,roof=top)
        for a in (.31,.62,.89):
            height=podium+a*(h-podium)
            batch.drum(shade,x,y,height,radius*1.06,3,20)
            if a==.89:batch.drum(lamp,x,y,height+2.1,radius*1.07,.56,20)
        batch.drum("roof",x,y,h,radius*.69,6,20,taper=.87)
        if k==2:
            for i in range(18):
                a=TAU*i/18
                batch.box("iron",x+cos(a)*radius,y+sin(a)*radius,podium,2.4,1.6,h-podium+1,a)
    elif style=="step":
        section=(h-podium)/3
        for i in range(3):
            px=x+w*.058*i
            z=podium+i*section
            batch.box(cladding,px,y,z,w*(.94-.18*i),d*(.93-.15*i),section,roof=top)
            batch.box(shade,px,y,z+section-3.6,w*(.956-.18*i),d*(.945-.15*i),2.4)
            if k==2 and i==1:batch.box(lamp,px,y,z+section-3.9,w*.788,d*.804,.36)
    else:
        width=w*(.65 if style=="blade" else .85)
        depth=d*.83
        batch.box(cladding,x,y,podium,width,depth,h-podium,cut=cut,roof=top)
        batch.box(shade,x,y,h-4,width*1.04,depth*1.04,4.6,cut=cut,roof=top)
        if style=="spire":
            batch.box("industrial",x,y,h,width*.79,depth*.79,h*.12,cut=.34,taper=.56,roof=top)
            batch.box("edge",x,y,h*1.1,width*.21,depth*.23,h*.125,cut=.3,taper=.54)
        elif style=="vault":
            batch.box(shade,x,y,h-2,width*.77,depth*.78,h*.104,cut=.34,taper=.51,roof=top)
            batch.box(lamp,x,y,h-6.4,width*1.02,depth*1.02,.73,cut=cut)
        if k==2 or style=="rib":
            for side in (-1,1):
                for i in range(3 if k==1 else 5):
                    a=i/(2 if k==1 else 4)-.5
                    px=x+width*a*.75
                    batch.box(shade,px,y+side*depth*.501,podium,1.35,1.81,h-podium+3)
                batch.box("black",x+side*width*.485,y,podium,width*.08,depth*.18,h-podium)
                if k==2:
                    batch.box(lamp,x+side*width*.527,y,h*.52,.49,.69,h*.4)
                    batch.box("edge",x+side*width*.48,y,h*.88,3,depth*.27,2.4)
        if k==2:
            b=rng.choice((-1,1))
            for i in range(2):
                batch.box("service",x+width*.09,y+b*(depth*.5+.05),h-8.8-1.32*i,width*.44,.13,.56)
            for i in range(1+int(h/75)):
                z=podium+(h-podium)*rng.uniform(.19,.87)
                batch.box("iron",x,y,z,width*1.033,depth*1.036,rng.uniform(1.4,3.6),cut=cut)
    if h>135 and rng.random()<.85:
        for i in range(1+rng.randrange(3)):
            a=rng.uniform(-.13,.13)
            height=rng.uniform(5,37)+(.23*h if style=="spire" else 0)
            batch.box("edge",x+w*a,y-d*a,h-1,.72,.72,height)
            batch.box("tail",x+w*a,y-d*a,h-1+height,.89,.89,.75)
    if k==2:
        for i in range(rng.randint(4,10)):
            px=x+w*rng.uniform(-.24,.24)
            py=y+d*rng.uniform(-.29,.29)
            batch.box("roof",px,py,h,.08*w,.13*d,rng.uniform(1,8))
        if h>92 and rng.random()<.58:
            sign(batch,x-w*.43,y,h*.39,min(50,h*.38),lamp)


def sign(b,x,y,z,h,mat):
    size=h*.19
    b.box("black",x,y,z,1.55,size*1.21,h*1.09)
    b.box("iron",x,y,z-1,2,size*1.32,1.7)
    b.box(mat,x-.83,y-size*.54,z,.21,size*.037,h)
    for i in range(4):
        dz=z+(i+.65)*h/4
        a=size*.36
        b.box(mat,x-.856,y,dz,.23,a*1.76,.46)
        b.box(mat,x-.856,y-a*.59,dz-a*.51,.24,.43,a*1.71)
        b.box(mat,x-.856,y+a*.41,dz-a,.24,.43,a*(.86+(i%3)*.26))
        b.box(mat,x-.856,y+a*.11,dz+a*.78,.24,a*1.47,.43)

def avenues():
    b=Batch()
    for i in range(-10,11):
        for j in range(-10,11):
            for axis in (0,1):
                link=((i,j),(i+1-axis,j+axis))
                x,y=street_point(link)
                if link not in OPEN_LINKS:
                    if max(abs(i),abs(j))<=8:
                        rng=Random(35063*i+133*j+43*axis)
                        for k in range(4):
                            dx=(k-1.5)*36
                            lateral=rng.uniform(-19,19)
                            cx,cy=x+dx*(1-axis)+lateral*axis,y+dx*axis+lateral*(1-axis)
                            r=rng.uniform(11,19)
                            h=rng.uniform(28,168)
                            b.drum("industrial",cx,cy,-1,r,h,10,roof="roof")
                            b.drum("roof",cx,cy,h-1,r*.77,3,10)
                            if k%2:b.drum(rng.choice(LAMPS),cx,cy,h*.77,r*1.012,.64,10)
                    continue
                def slab(mat,lateral,z,w,h,length=239.9):
                    b.box(mat,x+lateral*axis,y+lateral*(1-axis),z,w if axis else length,length if axis else w,h)
                for s in (-1,1):
                    slab("pavement",s*36,.15,14,.65,167)
                    slab("edge",s*29,.0,.43,1.03,164)
                    if i in range(-4,4) and j in range(-4,4):
                        for k in range(8):
                            offset=(k-3.5)*24
                            dx=x+offset*(1-axis)+s*39.9*axis
                            dy=y+offset*axis+s*39.9*(1-axis)
                            b.box("iron",dx,dy,.62,.46,.46,7.7)
                            b.box("cabin" if s==1 else "service",dx,dy,8.3,.55,.55,.57)
                            if k%2==0:
                                b.box("black",dx,dy,.6,1.88,1.32,3.7)
                                b.box("cyan" if axis else "amber",dx,dy,4.3,1.94,1.4,.23)
    for edge,material,across,z,length,width,_ in guides():
        x,y=street_point(edge,across=across)
        w,d=(length,width) if edge[0][1]==edge[1][1] else (width,length)
        b.box(material,x,y,z,w,d,.108 if across==0 else .18)
    for i in range(-8,8):
        if ((i,0),(i+1,0)) not in OPEN_LINKS:continue
        x=BLOCK*i+120
        for s in (-1,1):
            y=18*s
            b.box("hull",x,y,54.4,240,5.5,3.9,roof="iron")
            b.box("black",x,y,53.1,240,3.7,1.3)
            b.box("route",x,y+2.82*s,56.1,240,.24,.63)
            b.box("cabin",x,y-2.82*s,56.5,240,.24,.32)
            if abs(i)<=8:
                for dx in (-60,60):
                    b.beam("iron",(x+dx,y,53.26),(x+dx,47*s,50),2.04)
                    b.box("iron",x+dx,46*s,0,3.42,3.71,54)
                for dx in range(-110,120,20):
                    b.box("edge",x+dx,y,54.1,1.54,6.01,4.48)
                    b.box("amber" if s<0 else "cyan",x+dx,y,54,.57,6.14,.42)
    for i in (-6,-4,-2,1,3,6):
        for j in (-4,-2,1,3):
            x=i*BLOCK
            y=(j+.5)*BLOCK
            h=66+((i+j)%3)*49
            if h>140:h=190
            b.box("hull",x,y,h,157,16,6,roof="roof")
            b.box("service",x,y,h+2,152,16.4,1.68)
            b.box("iron",x,y,h+5,159,17,1.5)
            for k in range(-6,7):
                b.box("panel",x+k*11,y,h,1.7,17.26,6.5)
                if k%3==1:b.box("tail",x+k*11,y,h+6.5,.57,.57,.94)
    return b


def platforms():
    b=Batch()
    for station in make_stops().values():
        if station.id==EXCHANGE:continue
        x,y=station.x,station.y
        heading=station.heading
        dx,dy=sin(heading),-cos(heading)
        z=max(.93,station.h-LANES[station.kind].height*.5)
        width={"ground":24,"car":32,"transit":68,"freight":78}[station.kind]
        x+=dx*12.8
        y+=dy*12.8
        if station.kind=="freight":
            x+=dx*2.2
            y+=dy*2.2
        b.box("hull",x,y,z-2.4,width,11,2.4,heading,cut=.23,roof="pavement")
        b.box("route",x,y,z-1.3,width+.3,11.32,.42,heading,cut=.23)
        b.box("edge",x+dx*5,y+dy*5,0,width*.18,5,z,heading)
        b.box("industrial",x+dx*4,y+dy*4,z,width*.83,1.6,4.4,heading)
        for span in (-.18,.03,.14):
            b.box("bay",x+dx*3.1+span*width*cos(heading),y+dy*3.1+span*width*sin(heading),z+.81,width*.074,.3,2.07,heading)
        b.box("iron",x,y,z+4.1,width*.95,10,1.14,heading,cut=.14)
        b.box("panel",x,y,z+4.7,width*.94,9,.66,heading,cut=.19)
        for k in (-.38,-.17,.17,.38):
            b.box("black",x+cos(heading)*width*k,y+sin(heading)*width*k,z,1.4,3,5,heading)
    return b


def corner():
    b=Batch()
    for x,y in ((-120,-119),(117,122),(360,122),(-350,120)):
        side=1 if y>0 else -1
        yy=side*45.8
        b.box("industrial",x,yy,0,137,8.5,32,cut=.12,roof="roof")
        for i in range(-4,5):
            px=x+15*i
            b.box("black",px,yy-3.9*side,0,13.8,1.24,8.3)
            b.box("bay" if i in (-2,1) else "glass",px,yy-4.6*side,1.27,9.3,.2,4.38)
            if i%2:
                for a in range(6):b.box("metal",px,yy-4.9*side,2+a*.62,11.21,.31,.32)
            if i in (-2,1):
                for a in range(9):b.box("brass",px-6.1+a*1.47,yy-side*8,7.31,.16,7.42,.21)
                b.box("hull",px,yy-side*7.27,7.67,14.79,11.28,.83,cut=.45)
                b.box("cabin",px,yy-side*12.76,7.78,8.67,.3,.29)
            for k in range(5):
                b.box("panel",px-5.3+2.65*k,yy-4.78*side,1.24,.21,.28,4.4)
            b.box("hull",px,yy-4.8*side,7.58,14.97,5,.94)
            b.box("black" if i%3 else "magenta",px,yy-7.36*side,7.74,10.33,.11,.19)
            b.box("edge",px+7.34,yy-5.1*side,0,1.3,2,32)
            for floor in (3,5,8):
                z=ARCADE_FLOOR*floor-.38
                b.box("hull",px,yy-4.5*side,z,15,2.25,.83)
                b.box("service",px,yy-5.72*side,z+.26,11.71,.2,.24)
        for step in range(4):
            b.box("panel",x,yy-side*(6.5+step*2.1),.86-.14*step,130,3,.25)
    for x in (-405,-302,-82,179,303,589):
        h=40+(x%7)*4.5
        side=-1 if x%2 else 1
        b.box("black",x,side*44,h,6,5,32,cut=.13)
        sign(b,x,side*44,h,30,"cyan" if x%3 else "magenta")
    return b

def old_quarter():
    b=Batch()
    rng=Random(WORLD+2)
    for ring,(r,h,begin,end) in enumerate(((176,193,-2.96,.38),(201,211,.61,2.73),(197,193,3.47,5.86))):
        count=int((end-begin)*r/10)
        for i in range(count):
            a=begin+(end-begin)*i/count
            t=begin+(end-begin)*(i+1)/count
            for radius,material,z,width in ((r,"hull",h,9),(r-5,"route",h+.32,.65),
                                           (r+4,"service" if i%5==1 else "panel",h+2,1.25)):
                pos=lambda theta:(120+radius*cos(theta),-120+radius*sin(theta),z)
                b.beam(material,pos(a),pos(t),width)
            if i%7==0:
                x,y=120+r*cos(a),-120+r*sin(a)
                b.box("industrial",x,y,h-8,19,11,13,a,cut=.3)
                b.box("amber",x,y,h+5,3.12,.57,.37,a)
    for j in range(87):
        a=rng.uniform(.56,2.18)
        x=120+94*cos(a)
        y=-120+94*sin(a)
        if y>-47 or not 48<x<192:continue
        h=rng.uniform(8,37)
        b.drum("iron",x,y,-.3,3.72,h)
        b.drum("amber",x,y,h-.46,3.82,.32)
    for i in range(4):
        last=None
        for j in range(28):
            t=j/27
            point=(-180+117*t,-42-1.83*i+1.4*sin(pi*t),19+1.25*i-5.57*sin(pi*t))
            if last:b.beam("black",last,point,.13)
            last=point
    for n in range(3):
        z=213+n*1.89
        b.beam(("iron","amber","panel")[n],(-105,-138,z),(124,113,z),(.91,.42,4)[n])
    return b


def tunnels():
    from .section import ceiling_lights,portals,vaults,vents

    b=Batch()
    runs=defaultdict(list)
    for edge,mat,across,_,span,_,power in guides():
        runs[edge].append((mat,across,span,power))
    for edge,vault in vaults().items():
        horizontal=edge[0][1]==edge[1][1]
        length=max(vault.width,vault.depth)
        near=hypot(vault.x,vault.y)<810
        height=vault.bottom
        def box(material,along,across,z,l,w,h,**shape):
            x,y=street_point(edge,along,across)
            l,w=(l,w) if horizontal else (w,l)
            b.box(material,x,y,z,l,w,h,**shape)
        for part in range(6):
            along=(part-2.5)*length/6
            box("iron",along,0,height,length/6+.02,78,3.1,roof="deck")
        for mat,across,span,power in runs[edge]:
            reach=min(length-.82,span)
            box("metal",0,across,vault.top-.22,reach,2.2,.46)
            box(mat,0,across,vault.top+.14,reach-.1,.41 if across else .91,.23)
        bays=portals(edge)
        for j,u in enumerate(bays):
            if not near and j in (1,2):continue
            for side in (-1,1):
                box("industrial",u,side*35,DECK-.3,4.2,4.4,height+.52,cut=.21,taper=.79)
                box("iron",u,side*35,DECK-.13,5.3,5.6,2.35,cut=.22)
                box("panel",u,side*35,height-4.5,4.6,4.9,4.71,cut=.15)
                if near:
                    box("edge",u,side*32.88,1.3,1.4,.39,height-3.15)
                    box("amber",u,side*32.65,2.1,.56,.17,1.17)
                    line=((35,height-6.2),(33,height-4.2),(30,height-2.82),(25,height-1.73),
                          (17,height-.98),(8,height-.53),(0,height-.4))
                else:
                    line=((35,height-4.6),(29,height-.68),(0,height-.39))
                for (a,h0),(c,h1) in zip(line,line[1:]):
                    start=(*street_point(edge,u,side*a),h0)
                    end=(*street_point(edge,u,side*c),h1)
                    b.beam("metal" if near else "iron",start,end,1.17)
        if not near:continue
        for side in (-1,1):
            for k in range(3):
                box("metal" if k!=1 else "brass",0,side*(23+k*.94),height-.42,length-.27,.46,.52)
            box("black",0,side*31.7,height-.74,length,2.8,.95)
            box("edge",0,side*37.6,vault.top-.2,length,1.,1.15)
            for part in range(9):
                box("panel",(part-4)*length/9,side*28.3,height-.18,length/9-.14,4.59,.36)
        box("hull",0,0,height-.63,length-.42,5.3,.74)
        for side in (-1,1):
            box("metal",0,side*2.26,height-.88,length-.5,.42,.41)
            box("brass",0,side*1.62,height-.81,length-.5,.17,.26)
        for k in range(-3,4):
            u=k*length/7
            box("panel",u,0,height-1.,1.4,5.84,.46)
            box("service" if k%2 else "amber",u,.57,height-1.055,.28,1.76,.11)
        for u in (-55,0,55):
            side=-1 if not u else 1
            box("iron",u,side*20.4,height-2.61,5.7,1.12,2.81)
            box("black",u,side*19.8,height-2.65,5.88,.72,.12)
            box("service",u,side*19.82,height-2.19,4.36,.24,.17)
        for along in bays:
            for side in (-1,1):
                box("black",along,side*28.83,DECK-.05,3.27,.43,1.16,cut=.1)
                box("metal",along,side*28.65,.34,2.74,.22,.49)
                box("service",along,side*28.51,.47,1.83,.097,.19)
                for shift in (-1.11,1.11):
                    box("brass",along+shift,side*28.55,.53,.12,.17,.12)
        for x,y,z in vents()[edge]:
            u=x-vault.x if horizontal else y-vault.y
            v=y-vault.y if horizontal else x-vault.x
            side=1 if v>0 else -1
            box("iron",u,v+side*.76,DECK-.3,3.52,3.18,.4)
            box("black",u,v,DECK+.08,3.24,1.38,.048)
            box("brass",u,v+side*.73,DECK+.08,3.32,.094,.093)
            for k in range(17):
                box("metal",u+(k-8)*.187,v,z-.054,.082,1.35,.062)
            box("amber",u-1.54,v,DECK+.11,.065,1.07,.044)
        for u,(_,_,z,side) in zip(bays,ceiling_lights(edge)):
            box("black",u,side*12.7,z+.22,9.45,1.54,1.24)
            box("edge",u,side*12.7,z+.12,8.77,1.43,.26)
            for offset in (-.31,.31):
                box("service" if side<0 else "amber",u,side*12.7+offset,z,8.07,.29,.18)
    return b


def static_batches():
    from .high_city import build as upper_city
    from .roofscape import build as roofscape
    from .surface_city import build as surface_city
    from .transfer import build as promenade
    batches=defaultdict(Batch)
    for lot in districts():
        x,y,_=lot["position"]
        build_block(batches["District.%d.%d"%(x//960,y//960)],lot)
    street=batches["Street"]
    def grade(x,y):
        t=max(0.,(max(abs(x),abs(y))-2016.)/96.)
        return x,y,DECK-(3+DECK)*t*t*(3-2*t)
    for i in range(-88,88):
        for j in range(-88,88):
            x,y=i*24,j*24
            street.quad("street",grade(x,y),grade(x+24,y),grade(x+24,y+24),grade(x,y+24))
    batches.update({"Access":avenues(),"Platforms":platforms(),"Arcade":corner(),"Freight loop":old_quarter()})
    batches["Exchange"].mesh(*exchange())
    batches["High city"]=upper_city()
    batches["Roof streets"]=roofscape()
    batches["Upper city"]=surface_city()
    batches["Promenade"]=promenade()
    batches["Vaults"]=tunnels()
    return batches
