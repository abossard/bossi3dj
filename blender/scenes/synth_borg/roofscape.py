"""Cross-sections of inhabited banks, elevated avenues and civic halls."""
from math import cos,sin,hypot,pi,tau
from random import Random

from .architecture import Batch
from .wards import BLOCK,HEIGHTS,crossings,forums,wards


def entrance(b,x,y,z,r,trim):
    back=y-r*.58
    front=y-r
    b.drum("tower",x,y,z-.69,r*.58-7.8,10.49,36,.98)
    for side in (-1,1):
        b.box("black",x+side*6.18,back+1.9,z-.36,8.64,9.6,9.7,cut=.08)
        b.box("brass",x+side*1.91,back-3.14,z-.41,.19,.65,6.71)
        b.box("bay",x+side*1.87,back-3.49,z+.11,.098,.095,5.66)
    b.box("metal",x,back-3.,z+6.28,5.2,.94,1.44,cut=.22)
    b.box("cabin",x,back-3.29,z+6.23,3.69,.61,.32)
    b.box("panel",x,back+6.61,z-.42,6.81,1.67,9.8)
    b.box("iron",x,back+2.,z+5.39,4.83,8.57,.55)
    b.box("cabin",x,back+1.,z+5.21,1.94,5.7,.32)
    for i in range(-6,7):
        rise=2.1+1.24*cos(i*.69)
        b.box("brass",x+.234*i,back+5.8,z+1.14,.188,.21,rise+.14)
        b.box("bay" if i%3 else "service",x+.234*i,back+5.68,z+1.21,.098,.091,rise)
    for i in (-2,-1,1,2):
        u=x+i*3.57
        b.box("glass",u,back-3,z+.07,3.43,.41,6.76)
        b.box("brass",u+1.68,back-3.23,z-.08,.26,.49,6.9)
        b.box("cabin",u,back-3.25,z+6.19,3.26,.29,.59)
    b.box("iron",x,front+4,z+7.71,28.,19.,1.24,cut=.61,roof="roof")
    b.box("bay",x,front-4.37,z+7.5,18.,.68,.37)
    for sign in (-1,1):
        b.box(trim,x+sign*11,front+2,z-.47,2.2,6.3,8.54,cut=.51,taper=.53)
        b.box("service",x+sign*10.64,front+.24,z+.12,.28,.54,6.71)
    for i in range(32):
        t=(i+.5)*tau/32
        if sin(t)<0 and abs(cos(t))*r<18:continue
        u,v=cos(t),sin(t)
        b.box("tower",x+u*r*.693,y+v*r*.693,z-.45,r*.343,r*.171,10.35,t,cut=.21, taper=.91)
        b.box("metal",x+u*r*.831,y+v*r*.831,z-.13,r*.099,r*.086,10.25,t,cut=.48)
        b.box("service",x+u*r*.88,y+v*r*.88,z+3.86,.39,r*.043,2.61,t)


def crown(b,x,y,z,r,height,seed,public=False):
    rings=72 if r>100 else 48 if hypot(x,y)<900 else 24
    trim=("brass","metal","edge")[seed%3]
    lamp=("bay","cyan","service")[seed%3]
    if public:entrance(b,x,y,z,r,trim)
    else:
        b.drum("iron",x,y,z-.63,r,3.45,rings,.96,"deck")
        b.drum("tower",x,y,z+2.5,r*.86,7.4,rings,.96)
    b.drum(trim,x,y,z+9.6,r*.93,1.12,rings,1.01,"roof")
    if r>25 and not public:
        b.drum(lamp,x,y,z+8.94,r*.86,.34,rings)
        for i in range(0,rings,2):
            t=tau*i/rings
            b.box(trim,x+r*.837*cos(t),y+r*.837*sin(t),z+2.51,r*.052,r*.076,7.2,t)
    profile=((0,.907),(.052,.896),(.158,.879),(.169,.843),(.201,.843),(.22,.872),
             (.4,.799),(.552,.703),(.697,.586),(.806,.489),(.881,.39),(.941,.27),(.987,.151),(1,.075))
    lift=height-10.53
    for i,((za,wa),(zb,wb)) in enumerate(zip(profile,profile[1:])):
        skin=trim if i in (0,2,4,10,12) else "tower" if i==3 else "hull" if i%3 else "metal"
        b.drum(skin,x,y,z+10.53+lift*za,r*wa,(zb-za)*lift+.012,rings,wb/wa,"roof")
        if r>100:
            for k in range(0,rings,3):
                t=tau*k/rings
                u,v=cos(t)*r,sin(t)*r
                a=x+u*wa,y+v*wa,z+10.53+lift*za
                end=x+u*wb,y+v*wb,z+10.53+lift*zb
                b.beam(trim,a,end,1.62 if k%2 else 2.43)
                if i in (3,9) and k%2==0:b.beam(lamp,a,end,2.59)
    b.drum("glass",x,y,z+height-.27,r*.13,.74,rings,.81,lamp)


def civic(b,ward):
    lid=ward.lid
    x,y,h=lid.x,lid.y,lid.top
    rng=Random(ward.seed)
    radius=62 if ward.key==(0,0,0) else rng.uniform(37,54)
    turn=rng.choice((-1,1))
    crown(b,x-6*turn,y+7,h,radius,radius*.68+1,ward.seed,True)
    crown(b,x+46*turn,y-43,h,19,19.3,ward.seed+2)
    for row in range(3):
        r=radius+2+2.24*row
        for k in range(19):
            t=(1.02+.044*k)*pi
            if abs(cos(t))*r<15:continue
            length=r*.142
            px,py=x+cos(t)*r-6*turn,y+7+sin(t)*r
            b.box("ivory" if row==2 else "metal",px,py,h-.4,2.4,length,.68+.25*row,t)
            if row==2 and k%2:
                b.box("bay",px,py,h+.61,1.8,length*.31,.23,t)
    for offset in (-1,1):
        u,v=x-56*turn,y+offset*22+32
        b.drum("panel",u,v,h-.5,13.4,9.5,20,.86,"deck")
        for k in range(4):
            t=k*pi/2
            lift=rng.uniform(22,50)
            px,py=u+6.2*cos(t),v+6.2*sin(t)
            b.drum("tower",px,py,h+8.1,4.32,lift,12,.54,"metal")
            b.drum("service",px,py,h+lift+8,2.11,.55,12)


def bank(b,ward):
    base,lid=ward.base,ward.lid
    x,y=lid.x,lid.y
    rng=Random(ward.seed)
    h=base.top-base.bottom
    near=hypot(x,y)<1300
    tone=("industrial","tower","tower")[ward.use]
    curve=.63 if ward.hall else rng.uniform(.09,.37)
    foot=base.bottom
    b.box(tone,x,y,foot,base.width,base.depth,h,cut=curve,taper=.965)
    lip=lid.top-lid.bottom
    b.box("iron",x,y,lid.bottom, lid.width,lid.depth,lip-1.7,cut=curve*.39,roof="deck")
    n=11 if ward.key==(0,0,0) else 5 if near else 3
    w,d=lid.width/n,lid.depth/n
    for a in range(n):
        for c in range(n):
            u,v=x+(a-(n-1)*.5)*w,y+(c-(n-1)*.5)*d
            b.box("deck",u,v,lid.top-4.4,w,d,4.4,roof="express")
    if near:
        for sign in (-1,1):
            for shift in (-1,0,1):
                b.box("hull",x+w*shift,y+sign*d*1.46,lid.bottom-.41,w*.86,d*1.84,lip-2.13)
                b.box("hull",x+sign*w*1.46,y+d*shift,lid.bottom-.41,w*1.84,d*.86,lip-2.13)
    trim=("brass","metal","edge")[ward.use]
    primary=("amber","service","cyan")[ward.use]
    for axis in range(2):
        side=1 if rng.random()<.5 else -1
        width,depth=(base.width,base.depth) if axis==0 else (base.depth,base.width)
        def face(material,along,out,z,w,d,h,**kwargs):
            u,v=(along,side*out) if not axis else (side*out,along)
            b.box(material,x+u,y+v,z,w if not axis else d,d if not axis else w,h,**kwargs)
        offset=rng.uniform(-.13,.13)*width
        face("hull",offset,.469*depth,foot+.42,width*.37,depth*.115,h-.46,cut=.31,taper=.93)
        face("panel",offset,.496*depth,base.top-29,width*.39,depth*.102,23,cut=.29)
        face(primary,offset,.547*depth,base.top-14,width*.23,.96,1.31)
        if not near:continue
        for p in (-1,0,1):
            u=offset+p*width*.126
            face(trim,u,.527*depth,foot+3.4,3.7,4.7,h-21.5,cut=.5)
            face("black",u,.511*depth,base.top-31,6.3,7.3,10)
        for sign in (-1,1):
            face("edge",sign*width*.29,.476*depth,base.top-8,22.,7.,7.4)
            face("bay",sign*width*.29,.503*depth,base.top-6.9,15.,1.18,.61)
    if ward.hall:civic(b,ward)


def walk(b,edge,body):
    a,d=edge
    axis=int(a[0]==d[0])
    length,width=(body.depth,body.width) if axis else (body.width,body.depth)
    level=body.top
    near=hypot(body.x,body.y)<1450
    n=8 if near else 4
    style=wards()[a].use
    shade=("industrial","hull","tower")[style]
    guide=("amber","service","bay")[style]
    def point(f,s):
        along=length*(f-.5)
        across=width*(.5-.093*sin(pi*f))*s
        return (body.x+across,body.y+along) if axis else (body.x+along,body.y+across)
    for j in range(n):
        start,end=j/n,(j+1)/n
        z=body.bottom+.46*(level-body.bottom)*sin(pi*(j+.5)/n)
        ring=[point(start,-1),point(end,-1),point(end,1),point(start,1)]
        if axis:ring.reverse()
        b.prism(shade,ring,z,level-z+.074,roof="express")
        if not near and j not in (1,2):continue
        for side in (-1,1):
            p,q=point(start,side),point(end,side)
            b.beam("metal",(*p,level-.51),(*q,level-.51),2.15)
            if j%3!=0:
                b.beam(guide,(*p,level+.57),(*q,level+.57),.36)
            if near:
                b.beam("edge",(*p,z+.8),(*q,z+.8),2.4)
    if near and width>28:
        for u in (-1,1):
            t=.49+.34*u
            px,py=point(t,0)
            b.box("metal",px,py,level-.14,2 if not axis else width*.78,
                  width*.78 if not axis else 2,.41,roof="panel")


def forum(b,key):
    i,j,layer=key
    x,y,z=i*BLOCK,j*BLOCK,HEIGHTS[layer]
    rng=Random(i*733+6871*j)
    short=(i+2*j)%3
    r=(147,163,154)[short]
    rise=(93,114,75)[short]
    mat=("brass","edge","metal")[short]
    tint=("bay","cyan","amber")[short]
    for dx in (-1,1):
        for dy in (-1,1):
            px,py=x+dx*109,y+dy*109
            b.drum("tower",px,py,z-2.9,46,32.,20,1.32,"hull")
            b.drum("industrial",px,py,z+19,55,13.4,24,1.13,"deck")
            b.drum(tint,px,py,z+23,61,1.4,24)
            for n in range(3):
                vx,vy=x+dx*(143-17*n),y+dy*(105+23*n)
                lift=rng.uniform(41,73)
                b.drum("tower",vx,vy,z+27,11.6,lift,14,.57,"roof")
                b.drum(mat,vx,vy,z+25+lift,6.11,6.95,14,.22,tint)
    for level,(radius,h) in enumerate(((196,27),(183,34),(169,39))):
        b.drum("industrial" if level==0 else "tower",x,y,z+h,radius,5.16,64,1.026,"deck")
        b.drum(mat,x,y,z+h+4.3,radius*1.048,3.4,64,.99,"roof")
    crown(b,x,y,z+46.36,r,rise,i+j*7,True)
    for n in range(8):
        v=y-204+n*10
        b.box("industrial",x,v,z+40,64-n*2.,10.04,7.04,roof="express")
        for side in (-1,1):
            u=x+side*(30.-n)
            b.box(mat,u,v,z+44.6,1.47,11.1,3.52)
            b.box("service" if side<0 else tint,u,v,z+48.,.63,7.62,.46)
    for side in (-1,1):
        b.beam("iron",(x+21*side,y-171,z+31.2),(x+21*side,y-208,z+43),6.32)
        b.box("hull",x+side*24,y-186,z+46,3.17,8.21,19.,cut=.51,taper=.44)
        b.box("bay",x+side*23.4,y-186,z+63,1.81,3.39,.63)
    for k in range(12):
        t=(k+.5)*tau/12
        u,v=x+171*cos(t),y+171*sin(t)
        b.box("metal",u,v,z+39.1,6.,17.,9.3,t,cut=.17)
        b.box("service" if k%2 else "bay",u,v,z+47,3.4,13.1,1.75,t)
    for k in range(64):
        t=tau*k/64
        px,py=x+192*cos(t),y+192*sin(t)
        b.box("hull",px,py,z+31,14.6,11.8,6.8,t,cut=.34)
        if k%5:b.box(tint,px,py,z+37.29,9.,.73,.96,t)
    if short!=2:
        for k in range(4):
            t=pi*.25+k*pi*.5
            u,v=x+114*cos(t),y+114*sin(t)
            for side in (-1,1):
                b.box("panel",u+11*sin(t)*side,v-11*cos(t)*side,z+1,17.1,5.7,29,t,cut=.41)


def lamps():
    from .wards import USES,plots
    from .relief import sites,galleries
    for cell,row in galleries().items():
        for floor,venue,(dx,dy),use in row:
            edge=(floor.width if dx else floor.depth)*.5-6.
            for side in (-1,1):
                yield (floor.x+dx*edge-dy*side*24,floor.y+dy*edge+dx*side*24,floor.top),(-dx,-dy),use,12.,7800
    for cell,site in sites().items():
        p=site.pad
        dx,dy=(1,0) if sum(cell)%2 else (0,1)
        for side in (-1,1):
            yield (p.x+dx*side*p.width*.486,p.y+dy*side*p.depth*.486,p.top),(-dx*side,-dy*side),site.use,12.,8400
    for lots in plots().values():
        for lot in lots:
            x,y,h=lot["position"]
            dx,dy=lot["facing"]
            span=lot["size"][0 if dx else 1]*.5
            use=USES.index(lot["use"])
            x+=dx*(span+4.1)
            y+=dy*(span+4.1)
            for side in (-1,1):
                yield (x+dy*side*12,y-dx*side*12,h),(-dx,-dy),use,9.2,3400
    for ward in wards().values():
        if not ward.hall:continue
        lid=ward.lid
        for side in (-1,1):
            yield (lid.x+side*20,lid.y-min(74,lid.depth*.448),lid.top),(-.38*side,1),2 if side<0 else 1,13.,13800
            yield (lid.x+side*min(74,lid.width*.448),lid.y+4,lid.top),(-side,0),1,15.,21700
    for (a,d),link in crossings().items():
        axis=a[0]==d[0]
        long=link.depth if axis else link.width
        width=link.width if axis else link.depth
        if width<31:continue
        for side in (-1,1):
            dx,dy=(-side,0) if axis else (0,-side)
            u=side*.306*long
            x,y=(link.x+side*.415*width,link.y+u) if axis else (link.x+u,link.y+side*.415*width)
            yield (x,y,link.top),(dx,dy),wards()[a].use,11.2,7400


def build():
    b=Batch()
    for ward in wards().values():bank(b,ward)
    for edge,body in crossings().items():walk(b,edge,body)
    for key in forums():forum(b,key)
    for (x,y,h),(dx,dy),use,rise,_ in lamps():
        b.box("iron",x,y,h-.72,.61,.61,rise+1.05,taper=.62)
        b.box("metal",x+1.35*dx,y+1.35*dy,h+rise,3.4 if dx else 1.16,3.4 if dy else 1.16,.52)
        b.box(("amber","service","bay")[use],x+2.1*dx,y+2.1*dy,h+rise-.17,1.47 if dx else .92,1.47 if dy else .92,.24)
    return b
