"""Night Exchange fixtures and vehicle lights in metres and watts."""
from functools import lru_cache
from math import cos,sin,tau

import bpy
import numpy as np
from mathutils import Vector

from .fabric import node, project
from .transfer import LIFTS,MARKET,reach,walk_point
from .section import vaults,ceiling_lights,portals

ICE=(.24,.61,1.)
JADE=(.14,1.,.77)
SODIUM=(1.,.36,.076)
PEARL=(1.,.76,.54)
WHITE=(.73,.88,1.)
RED=(1.,.038,.012)
CLOSE=4
POOLS=18


def install(collection):
    def light(label,kind,rgb,power,reach,shadow):
        lamp=bpy.data.lights.new("Borg."+label,kind)
        lamp.color=rgb
        lamp.energy=power
        lamp.use_shadow=shadow
        lamp.use_custom_distance=True
        lamp.cutoff_distance=reach
        obj=bpy.data.objects.new("Borg."+label,lamp)
        collection.objects.link(obj)
        obj["watts"]=power
        return obj

    def strip(label,p,aim,rgb,power,w,h,reach,shadow=False):
        obj=light(label,"AREA",rgb,power,reach,shadow)
        obj.data.shape="RECTANGLE"
        obj.data.size=w
        obj.data.size_y=h
        obj.location=project(*p)
        obj.rotation_mode="QUATERNION"
        obj.rotation_quaternion=(Vector(project(*aim))-obj.location).to_track_quat("-Z","Y")
        obj["junction"]=node(*p[:2])

    strip("Door light",(126.7,-31.99,77.38),(127,-39,75.1),SODIUM,215,1.71,1.98,13,True)
    for x in (96,114,126,144):
        strip("Canopy %d"%x,(x,-48.3,82.8),(x-3,-37,76),PEARL,1150,4.6,.43,22,x in (126,144))
    strip("Apron",(138,-32.45,83.6),(132,-39,75.4),ICE,570,9,.48,17,True)
    strip("Lift",(125,-55.4,80.2),(125,-41,76),SODIUM,690,2.8,3.7,22,True)
    strip("Cabin light",(126.7,-30.99,78.28),(126.7,-31.34,76.09),PEARL,28,1.4,.54,6)
    strip("Terminal",(150,-87,148),(118,-45,95),ICE,54000,37,6,169)
    for x in (-350,-120,117,360):
        for side in (-1,1):
            y=side*35
            strip("Arcade %d %d"%(x,side),(x-30,y,7.02),(x-27,side*19,0),
                  SODIUM if side>0 else ICE,1490,5.9,.67,32,x==-120 and side<0)
            strip("Market %d %d"%(x,side),(x+15,side*39.8,3.45),(x+12,side*25,.5),
                  JADE if side>0 else PEARL,640,4.3,1.14,27)
    for x in range(-610,610,84):
        side=1 if x%8==2 else -1
        strip("Viaduct %d"%x,(x,side*18,52),(x+12,side*3,0),ICE if side==1 else SODIUM,
              12900,15,1.2,99)
        strip("Gantry %d"%x,(x+29,side*42,128),(x+12,0,78),ICE if side<0 else PEARL,
              41000,32,5,113)
        strip("Roofline %d"%x,(x+31,-32,107),(x+7,-14,91),ICE,11700,21.,2.9,63)
        strip("Amber trim %d"%x,(x-6,31,89),(x+10,-14,87),SODIUM,8900,15,.72,68)
    for edge,vault in vaults().items():
        if abs(vault.y)>10 or abs(vault.x)>520:continue
        for u in (-55,0,55):
            side=-1 if not u else 1
            x=vault.x+u
            strip(f"Inspection {x}",(x,side*19.53,vault.bottom-2.13),
                  (x+3,0,vault.bottom-.3),ICE if side==1 else PEARL,2160,4.42,.34,36)
        for offset in portals(edge):
            x=vault.x+offset
            strip(f"Kerb {x}",(x,-28.28,.62),(x+7,-20,0),ICE,375,1.77,.21,20)
        for j,(x,y,z,side) in enumerate(ceiling_lights(edge)):
            strip(f"Tunnel {x} {j}",(x,y,z-.2),(x+7,y*.84,0),ICE if side<0 else PEARL,
                  2570,7.6,.64,35,x<0 and x>-240 and side<0)
    for y in (-390,-216,-112,-71,-34,52,95,127):
        strip(f"Cutting {y}",(16,y,14),(4,y+5,0),WHITE,1470,9.4,.6,34)
    from .wards import BLOCK,HEIGHTS,forums
    for i,j,k in forums():
        if i*i+j*j>25:continue
        x,y,z=i*BLOCK,j*BLOCK,HEIGHTS[k]
        for lamp_id in range(12):
            t=(lamp_id+.5)*tau/12
            u,v=cos(t),sin(t)
            strip(f"Forum {i} {j} {lamp_id}",(x+169*u,y+169*v,z+50),
                  (x+98*u,y+98*v,z+89),ICE if lamp_id%2 else PEARL,18500 if v<-.9 else 67300,15,4.5,183)
        for side in (-1,1):
            strip(f"Arrival arch {i} {j} {side}",(x+side*21.8,y-181.7,z+62.8),(x,y-150,z+47),PEARL,7250,5,2,68,True)
        strip(f"Forum lobby {i} {j}",(x,y-111,z+55.1),(x,y-131,z+47),SODIUM,8210,16,2.42,78)
    strip("Foyer canopy",(114,60.45,MARKET+7.39),(114,81,MARKET),PEARL,4230,14.,.54,40,True)
    strip("Foyer door",(114,87.3,MARKET+5.99),(114,78,MARKET),SODIUM,1340,3.41,.49,18,True)
    strip("Foyer interior",(114,92.1,MARKET+5.03),(114,93,MARKET+.3),PEARL,510,1.65,3.81,10,True)
    for i,(x,y) in enumerate(LIFTS):
        for t in (5,13,21,29):
            px,py=walk_point(i,t/32)
            strip(f"Market rail {i} {t}",(px+(2*i-1)*reach(t/32),py,MARKET+3.12),
                  (px,py+2.6,MARKET+.76),PEARL if i else ICE,1450,1.3,.32,23,t==13)
        lamp=light(f"Car lamp.{i}","AREA",PEARL,105.,6.,True)
        lamp.rotation_mode="QUATERNION"
        lamp.data.size=1.43
        lamp["junction"]=node(x,y)
        for z in (75.75,MARKET):
            strip(f"Lift door {i} {z}",(x,-55.24,z+3.42),(x,-51,z+.7),PEARL,396,2.2,.3,11,True)
    for i in range(POOLS):
        lamp=light(f"Terrace {i}","AREA",PEARL,0.,54.,True)
        lamp.rotation_mode="QUATERNION"
        lamp.data.shape="RECTANGLE"
        lamp.data.size=2.73
        lamp.data.size_y=1.24
    for i in range(CLOSE):
        for k,side in enumerate(("Left","Right")):
            obj=light("%s %d"%(side,i),"SPOT",WHITE,1900,68,i==0 and k==0)
            obj.data.spot_size=1.15
            obj.data.spot_blend=.86
            obj.data.shadow_soft_size=.19
            obj.rotation_mode="QUATERNION"
            light("Brake "+side+f" {i}","POINT",RED,29,9,False).data.shadow_soft_size=.32
        light("Drive %d"%i,"POINT",JADE,82,12,False).data.shadow_soft_size=.64


@lru_cache(maxsize=1)
def anchors():
    from .roofscape import lamps
    positions=[]
    devices=[]
    for (x,y,h),(dx,dy),use,rise,watts in lamps():
        point=project(x+2.1*dx,y+2.1*dy,h+rise-.29)
        aim=project(x+14*dx,y+14*dy,h+2)
        positions.append(point)
        rotation=(Vector(aim)-Vector(point)).to_track_quat("-Z","Y")
        devices.append((rotation,(SODIUM,ICE,PEARL)[use],watts,node(x,y)))
    return np.array(positions),devices


def active_lamps(display):
    keys=tuple(o.get("parcel") if not o.hide_render else None for o in display.neighbourhood.slots)
    if keys==getattr(display,"lamp_keys",None):return display.lamp_data
    display.lamp_keys=keys
    local,lamps=anchors()
    if not hasattr(display,"ports"):
        display.ports=[np.asarray(obj.data["sockets"]).reshape(-1,7) for obj in display.neighbourhood.outer
                       if "sockets" in obj.data]
    sources=display.ports+[np.asarray(slot.data["sockets"]).reshape(-1,7) for slot in display.neighbourhood.slots
                           if not slot.hide_render and "sockets" in slot.data]
    if sources:
        actual=np.concatenate(sources)
        lamps=lamps.copy()
        for x,y,z,dx,dy,dz,kind in actual:
            hue=(PEARL,ICE,SODIUM)[(int(kind)-1)%3]
            junction=(int(x/814)%17-8,int((y+z)/1047)%17-8)
            lamps.append((Vector((dx,dy,dz)).to_track_quat("-Z","Y"),hue,1970 if kind>6 else 320 if kind>3 else 8300,junction))
        local=np.vstack((local,actual[:,:3]))
    display.lamp_data=local,lamps
    for lamp in display.pools:lamp["anchor"]=-1
    return display.lamp_data


def illuminate(display,position,opening):
    f,c=display.fabric,display.c
    scale=(.19+1.69*c["city_glow"])*(.4+1.21*c["intensity"])
    points,devices=active_lamps(display)
    delta=points-np.asarray(position)
    d2=np.einsum("ij,ij->i",delta,delta)
    selected=np.argpartition(d2,POOLS)[:POOLS+1]
    reach=min(825.**2,d2[selected[-1]])
    for obj,index in zip(display.pools,selected):
        field=max(0.,1.-(d2[index]/max(1.,reach))**2)**2
        if field<=0:
            if obj.data.energy:obj.data.energy=0
            continue
        rotation,rgb,watts,(x,y)=devices[index]
        if obj.get("anchor")!=index:
            obj["anchor"]=int(index)
            obj.location=points[index]
            obj.rotation_quaternion=rotation
            obj.data.color=rgb
        obj.data.energy=field*watts*scale*(1.+2.1*f.current[y+8,x+8,2])
    for obj in display.fixtures:
        x,y=obj["junction"]
        circuit=0 if obj.name.startswith(("Borg.Canopy","Borg.Door","Borg.Lift")) else 2
        signal=f.current[y+8,x+8,circuit]
        strength=.94+2.13*signal+.13*c["level"]
        if obj.name in ("Borg.Door light","Borg.Cabin light"):strength*=opening
        watts=obj["watts"]*scale*strength
        if abs(obj.data.energy-watts)>.003*watts:
            obj.data.energy=watts
    distances=sorted(((position-obj.location).length,i) for i,obj in enumerate(display.fleet))
    for slot,(distance,index) in enumerate(distances[:CLOSE]):
        factor=scale*max(0,1-(distance/131)**4)**2
        group=display.beams[slot]
        if not factor:
            for light in group:
                if light.data.energy:light.data.energy=0
            continue
        factor*=1.+2.4*f.drive[index]
        v=f.traffic.vehicles[index]
        craft=display.fleet[index]
        world=craft.matrix_world
        for sign,side,beam,brake in zip((-1,1),("left","right"),group,group[2:]):
            beam.location=world@(Vector(craft.data["headlamp_"+side])+Vector((0,.078,0)))
            aim=world.to_3x3()@Vector((sign*.055,1,-.129))
            beam.rotation_quaternion=aim.to_track_quat("-Z","Y")
            beam.data.energy=beam["watts"]*factor
            brake.location=world@(Vector(craft.data["tail_"+side])-Vector((0,.093,0)))
            brake.data.energy=brake["watts"]*factor*(.47+max(0,-v.acceleration)*.6+1.6*f.heat[index])
        drive=group[-1]
        drive.location=world@Vector((0,-v.length*.21,-.51*v.height))
        drive.data.energy=drive["watts"]*factor*(.37+v.speed*.049+2.4*f.heat[index])
