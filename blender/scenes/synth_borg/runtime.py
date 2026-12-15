"""Live scene adapter. Blender owns the picture. Magic owns audio analysis."""
import json
import math
from pathlib import Path
import site
import sys
import time
import traceback

import bpy
from mathutils import Vector,Matrix,Euler
import numpy as np

from .fabric import Fabric,RADIUS,CENTRE,EXCHANGE,project
from .camera import Director,ease
from .layout import plane,heading as bearing
from .catalog import Catalog
from .exchange import QUEUE,commuter_pose
from .transfer import GROUND,LIFTS,MARKET,journey
from .lighting import CLOSE,POOLS,illuminate
from .neighbourhood import Neighbourhood,network

HERE=Path(__file__).resolve().parent
REGISTRY="synth_borg"
for path in (HERE.parent,HERE.parent.parent):
    if str(path) not in sys.path:sys.path.insert(0,str(path))
from star_system import rot,AXIS


def controls():
    rows=json.loads((HERE.parents[2]/"osc/contract.json").read_text())["controls"]
    return {r["address"][4:]:r["default"] for r in rows if "borg" in (r.get("blender") or {}).get("scenes",[])}


def lift(points):
    v=points.copy()
    v[:,0],v[:,1]=plane(v[:,0],v[:,1])
    h=v[:,2].copy()+RADIUS
    v[:,2]=RADIUS
    v*=(h/np.linalg.norm(v,axis=1))[:,None]
    v[:,2]-=RADIUS
    return v


def streaks(obj,points,direction,width):
    xy=points[:,None,:]
    offsets=np.stack((-width,-width+direction,width+direction,width),axis=1)
    obj.data.vertices.foreach_set("co",np.ascontiguousarray(xy+offsets,dtype=np.float32).ravel())
    obj.data.update()


class Display:
    def __init__(self,scene,seed=None):
        self.scene=scene
        self.fabric=Fabric(seed)
        self.catalog=Catalog(self.fabric)
        self.director=Director(self.fabric.seed)
        self.c=controls()
        self.camera=scene.camera
        self.neighbourhood=Neighbourhood(scene)
        self.companions=[scene.objects["Borg.Relay"],scene.objects["Borg.Ember"]]
        self.field=bpy.data.images["Borg.Field"]
        self.pixels=np.ones((18,18,4),np.float32)
        self.fleet=[scene.objects["Borg.Craft.%03d"%i] for i in range(len(self.fabric.traffic.vehicles))]
        self.detail=[0]*len(self.fleet)
        self.people=[scene.objects["Borg.Traveller.%d"%i] for i in range(len(QUEUE))]
        self.walking=[None]*len(QUEUE)
        self.lifts=[scene.objects[f"Borg.Lift cage.{i}"] for i in range(2)]
        self.visitor=scene.objects["Borg.Visitor"]
        self.waiting=False
        self.pools=[scene.objects[f"Borg.Terrace {i}"] for i in range(POOLS)]
        self.fixtures=[obj for obj in scene.objects if "junction" in obj]
        self.beams=[[scene.objects[f"Borg.{key} {i}"] for key in ("Left","Right","Brake Left","Brake Right","Drive")] for i in range(CLOSE)]
        self.dock=scene.objects["Borg.Boarding"]
        self.doors=[scene.objects["Borg.Shutter.%d"%i] for i in (-1,1)]
        self.meshes={(v.kind,d):scene.objects[f"Borg.{v.kind}.{d}"].data for v in self.fabric.traffic.vehicles for d in range(3)}
        self.streaks={k:scene.objects["Borg."+k] for k in ("rain","spark","swarm","cyan")}
        self.fibres=np.zeros((160,4,4,3),np.float32)
        rng=np.random.default_rng(self.fabric.seed)
        self.rain=rng.random((1300,4))
        self.spark=rng.normal(size=(512,3))
        self.spark[:,2]=np.abs(self.spark[:,2])
        self.server=None
        self.gliders=np.empty((1536,14,3),dtype=np.float32)
        self.finish=False
        self.t=time.monotonic()

    def boarding(self):
        f=self.fabric
        train=next((v for v in f.traffic.vehicles if v.destination==EXCHANGE and v.state=="dwell"),None)
        age=f.time-f.last_arrival.get(EXCHANGE,-100)
        remaining=(train.departure_at-f.traffic.time) if train else 0
        opening=ease((age-.13)/.8)*ease(remaining/.84)
        self.dock.location=project(126.7,-31.56,75.8)
        self.dock.hide_render=self.dock.hide_viewport=not train
        for i,door in enumerate(self.doors):
            door.location=project(126.7+(2*i-1)*(.605+1.18*opening),-31.67,75.8)
            door.hide_render=door.hide_viewport=not train
        for i,(person,(qx,qy)) in enumerate(zip(self.people,QUEUE)):
            if train:
                x0,y0=qx,qy
                x1,y1=126.7+(.33 if i%2 else -.33),-30.44
                t=age-(3.7 if train is f.train and f.time-f.trip_at<11 else .46)-i*.21
            else:
                x0,y0=125.4,-55.51
                x1,y1=qx,qy
                t=age-11.4-i*1.17
            distance=math.hypot(x1-x0,y1-y0)
            speed=1.47+.08*(i%3)
            ramp=.32
            elapsed=max(0,t)
            travelled=min(distance,speed*(elapsed-min(elapsed,ramp)*.5)*min(1,elapsed/ramp))
            step=travelled/distance
            hidden=step>=1 if train else t<0
            person.hide_render=person.hide_viewport=hidden
            if hidden:continue
            motion=ease(elapsed/ramp)*ease((distance-travelled)/.45)
            x=x0+(x1-x0)*step
            y=y0+(y1-y0)*step
            h=75.75+.08*ease((y+32)/.52)
            person.location=project(x,y,h)
            person.rotation_euler.z=math.atan2(y1-y0,x1-x0)-math.pi*.5
            if motion>0 or self.walking[i]!=motion:
                person.data.vertices.foreach_set("co",commuter_pose(i,travelled,motion).ravel())
                person.data.update()
                self.walking[i]=motion
        return opening

    def promenade(self):
        f=self.fabric
        self.visitor.hide_render=self.visitor.hide_viewport=f.passenger is None
        heights=(GROUND,MARKET)
        if f.passenger:
            phase,pos,yaw,covered,gait,heights=journey(f.time-f.trip_at+f.rest)
            self.visitor.location=project(*pos)
            self.visitor.rotation_euler.z=yaw-math.pi/2
            if phase!="complete" or not self.waiting:
                self.visitor.data.vertices.foreach_set("co",commuter_pose(4,covered,gait).ravel())
                self.visitor.data.update()
            self.waiting=phase=="complete"
        for i,(obj,(x,y),h) in enumerate(zip(self.lifts,LIFTS,heights)):
            foot=Vector(project(x,y,h))
            up=(foot-Vector(CENTRE)).normalized()
            east=(Vector(project(x+.1,y,h))-foot).normalized()
            frame=Matrix((east,up.cross(east),up)).transposed()
            obj.matrix_world=Matrix.Translation(foot)@frame.to_4x4()@Matrix.Diagonal((1+h/RADIUS,1+h/RADIUS,1,1))
            light=self.scene.objects[f"Borg.Car lamp.{i}"]
            light.location=foot+up*2.64
            light.rotation_quaternion=up.to_track_quat("Z","Y")

    def observer(self):
        for area in self.window.screen.areas:
            if area.type!="VIEW_3D":continue
            view=area.spaces.active
            if view.camera!=self.camera:continue
            region=view.region_3d
            if region.view_perspective=="PERSP":
                eye=region.view_matrix.inverted_safe()
                return tuple(eye.translation),eye.to_quaternion(),view.lens*.5
            if region.view_perspective=="CAMERA" and view.lock_camera:
                eye=self.camera.matrix_world
                return tuple(eye.translation),eye.to_quaternion(),self.camera.data.lens
            return None
        return None

    def frame(self,dt,observer=None):
        c=self.c
        f=self.fabric
        f.advance(dt,c)
        opening=self.boarding()
        self.promenade()
        for body,orbit,rate in zip(self.companions,((56300,12345,29400),(-41000,-6380,31500)),(.00041,-.00066)):
            p=rot(AXIS,f.time*rate,orbit)
            body.location=(p[0],p[1],p[2]-RADIUS)
            body.rotation_euler.z=f.time*rate*4
        if observer is None:
            pos,aim,lens,roll=self.director.frame(dt,f,c)
            q=(Vector(aim)-Vector(pos)).to_track_quat("-Z","Y")
            q=q@Euler((0.,0.,roll)).to_quaternion()
        else:
            pos,q,lens=observer
        cam=self.camera
        cam.location=pos
        cam.rotation_mode="QUATERNION"
        cam.rotation_quaternion=q
        cam.data.lens=lens
        altitude=(Vector(pos)-Vector(CENTRE)).length-RADIUS
        space=ease((altitude-1700)/5800)
        self.neighbourhood.visit(pos,altitude,complete=dt==0)
        cam.data.clip_start=max(.18,min(400,(altitude-3900)*.014))
        p=self.pixels
        p[:17,:17,:3]=f.current
        p[17,0,:3]=(c["level"],c["bass"],.45+c["intensity"]*1.13)
        p[17,1,:3]=(c["fog"]*.7+c["haze"]*.17,.07+.081*math.sin(f.time*.039)+.18*f.tear,space)
        p[17,2,:3]=(f.time,f.flash,c["beat"])
        p[17,3,:3]=(.38+c["homes"]*1.81,.17+c["city_glow"]*1.7,c["rain"])
        arrival=math.exp(-max(0.,f.time-f.last_arrival.get(EXCHANGE,-100))*.24)
        p[17,4,:3]=(c["hue"]*.68,f.charge,arrival)
        p[17,5,:3]=(c["stars"],f.tear,f.shock)
        p[17,6,0]=f.current[:,:,2].max()
        self.field.pixels.foreach_set(p.ravel())
        self.field.update()
        for i,(v,obj,drive,heat) in enumerate(zip(f.traffic.vehicles,self.fleet,f.drive,f.heat)):
            red,green=1.-min(1.,float(drive)),1.-min(1.,float(heat))
            if abs(obj.color[0]-red)>.001 or abs(obj.color[1]-green)>.001:obj.color=(red,green,1.,1.)
            pt=project(v.x,v.y,v.h)
            distance=math.dist(pt,pos)
            pixels=v.length*lens*(1920/36)/max(.5,distance)
            last=self.detail[i] if dt else 0
            level=2 if pixels>(107 if last==2 else 136) else 1 if pixels>(19 if last else 26) else 0
            self.detail[i]=level
            data=self.meshes[v.kind,level]
            if obj.data!=data:obj.data=data
            up=Vector((pt[0],pt[1],pt[2]+RADIUS)).normalized()
            yaw=bearing(v.x,v.y,v.heading)
            north=Vector((math.cos(yaw),math.sin(yaw),0))
            right=north.cross(up).normalized()
            basis=Matrix((right,up.cross(right),up)).transposed()
            obj.matrix_world=Matrix.Translation(pt)@(basis@Euler((v.pitch,v.bank,0)).to_matrix()).to_4x4()
        illuminate(self,cam.location,opening)
        right,up,direction=(np.array(q@Vector(v)) for v in ((1,0,0),(0,1,0),(0,0,-1)))
        pulse=self.streaks["cyan"]
        pulse.hide_render=pulse.hide_viewport=not f.transfers or altitude>9500
        if not pulse.hide_render:
            self.fibres.fill(0)
            for i,(source,dest,when,delay,energy) in enumerate(f.transfers):
                dx,dy=dest[0]-source[0],dest[1]-source[1]
                progress=(f.time-when)/delay
                for j in range(4):
                    a=max(0,min(1,progress-j*.074))
                    b=max(0,min(1,progress-(j+1)*.074))
                    if a<=b:continue
                    strength=(1-j*.21)*energy
                    lateral=22.2
                    for n,(t,s) in enumerate(((a,1),(a,-1),(b,-1),(b,1))):
                        side=lateral+s*strength*3.93
                        self.fibres[i,j,n]=((source[0]+dx*t)*240+dy*side,(source[1]+dy*t)*240-dx*side,.73+.36*strength)
            pulse.data.vertices.foreach_set("co",lift(self.fibres.reshape(-1,3)).ravel())
            pulse.data.update()
        obj=self.streaks["rain"]
        obj.hide_render=obj.hide_viewport=altitude>800 or c["rain"]<.01
        if not obj.hide_render:
            a=self.rain
            depth=3+47*a[:,0]
            xy=(a[:,1:3]+np.outer([f.time]*len(a),(.026,-.74)))%1-.5
            points=pos+depth[:,None]*(direction+xy[:,0:1]*right*1.86+xy[:,1:2]*up*1.12)
            width=(depth*(.00008+.00033*a[:,3]))[:,None]*right
            streaks(obj,points,depth[:,None]*(up*.018+right*.0023),width)
        obj=self.streaks["swarm"]
        obj.hide_render=obj.hide_viewport=altitude>8900 or c["swarm"]<.004
        if not obj.hide_render:
            points=lift(f.swarm.reshape(-1,3))
            index=(f.head-f.order)%100
            previous=f.wake[np.arange(12)[:,None],(index-4)%100]
            heading=lift(f.wake[np.arange(12)[:,None],index].reshape(-1,3))-lift(previous.reshape(-1,3))
            heading/=np.maximum(.01,np.linalg.norm(heading,axis=1,keepdims=True))
            weight=f.noise[:,:,3].reshape(-1)
            size=((.21+.71*weight**2)*np.clip((weight+c["swarm"]-1)*15,0,1))[:,None]
            size[:384]*=1.68
            span=np.cross(heading,np.array([0,0,1]))*size
            length=heading*size
            top=np.cross(span,heading)
            vtx=self.gliders
            vtx[:,0]=points+length*1.65
            vtx[:,1]=points-span-length*.57
            vtx[:,2]=points+.38*top
            vtx[:,3]=points+span-length*.57
            for i,s in ((4,-1),(8,1)):
                lamp=points+span*s*.78-length*.47
                trace=length*(.85+.47*f.flash)+up*size*.34
                vtx[:,i]=lamp-right*size*.174
                vtx[:,i+1]=lamp+right*size*.174
                vtx[:,i+2]=vtx[:,i+1]-trace
                vtx[:,i+3]=vtx[:,i]-trace
            vtx[:,12]=points+length*1.29-.12*span
            vtx[:,13]=points+length*1.29+.12*span+.1*top
            obj.data.vertices.foreach_set("co",vtx.ravel())
            obj.data.update()
        obj=self.streaks["spark"]
        obj.hide_render=obj.hide_viewport=not f.effects
        if f.effects:
            t,kind,origin,amp=f.effects[-1]
            age=f.time-t
            spread={"shot":6,"particles":13,"impact":24,"explosion":42}[kind]*amp
            points=np.asarray(origin)+self.spark*spread*(1-math.exp(-age*1.13))
            points[:,2]=np.maximum(.24,points[:,2]-4.9*age*age)
            size=(.079 if kind=="particles" else .229)*amp*math.exp(-age*1.34)
            streaks(obj,lift(points),self.spark*size*6,np.broadcast_to(right*size,points.shape))
        if self.server:self.server.camera="Free flight" if observer else self.director.name

    def tick(self):
        if self.finish or bpy.app.driver_namespace.get(REGISTRY) is not self:return None
        try:
            now=time.monotonic()
            dt=max(0,min(.12,now-self.t))
            self.t=now
            self.c=self.server.tick()
            self.frame(dt,self.observer())
            for area in self.window.screen.areas:
                if area.type=="VIEW_3D":area.tag_redraw()
            return .012
        except Exception:
            traceback.print_exc()
            self.finish=True
            return None

    def close(self):
        self.finish=True
        self.catalog.close()
        if self.server:self.server.close()


def start(scene,osc_port=9201,page_port=9210,name="CAM_OUT",seed=None):
    from .server import Server
    site.addsitedir(site.getusersitepackages())
    site.addsitedir(str(Path.home()/".local/lib/python3.13/site-packages"))
    import syphon_out
    old=bpy.app.driver_namespace.pop(REGISTRY,None)
    if old:old.close()
    network(scene["atlas_width"])
    live=Display(scene,seed)
    live.server=Server(live.fabric,live.catalog,osc_port,page_port)
    live.server.playing=True
    bpy.app.driver_namespace[REGISTRY]=live
    def show():
        for win in bpy.context.window_manager.windows:
            if win.scene!=scene:continue
            win.screen.show_statusbar=False
            for area in win.screen.areas:
                if area.type!="VIEW_3D":continue
                view=area.spaces.active
                view.camera=scene.camera
                view.clip_end=180000
                view.overlay.show_overlays=False
                view.show_gizmo=False
                view.region_3d.view_perspective="CAMERA"
                view.region_3d.view_camera_zoom=13
                view.shading.type="RENDERED"
                view.shading.use_scene_world_render=True
                view.shading.use_compositor="ALWAYS"
                live.window=win
                syphon_out.SERVER=name
                syphon_out.start()
                bpy.app.timers.register(live.tick)
                return None
        return .25
    bpy.app.timers.register(show,first_interval=.5)
    return live
