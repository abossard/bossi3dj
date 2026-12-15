"""Build local street detail from the same atlas as the distant geometry."""
from functools import lru_cache

import numpy as np

from . import globe,headland,precinct,streetside
from .atlas import atlas
from .fabric import WORLD,RADIUS,CENTRE

SLOTS=16


@lru_cache(maxsize=1)
def network(width):
    return atlas(WORLD,width)


def district(raw,address):
    batches=[piece for module in (precinct,streetside,headland)
             if (piece:=module.build(raw,address,WORLD)) is not None]
    if not batches:return None
    if len(batches)==1:return batches[0]
    faces=[]
    vertex=offset=0
    districts={}
    for batch in batches:
        faces.append(batch.f+vertex)
        districts.update((k,(a+offset,b+offset)) for k,(a,b) in batch.districts.items())
        vertex+=len(batch.v)
        offset+=len(batch.f)
    return globe.GlobeBatch(batches[0].name,np.vstack([piece.v for piece in batches]),np.vstack(faces),
                            sum((piece.m for piece in batches),()),np.vstack([piece.uv for piece in batches]),districts)


def fill(mesh,batch):
    import bpy

    mesh.clear_geometry()
    mesh.materials.clear()
    if "sockets" in mesh:del mesh["sockets"]
    if batch is None:return
    mesh.vertices.add(len(batch.v))
    mesh.vertices.foreach_set("co",np.ascontiguousarray(batch.v,np.float32).ravel())
    mesh.loops.add(batch.f.size)
    mesh.loops.foreach_set("vertex_index",np.ascontiguousarray(batch.f,np.int32).ravel())
    mesh.polygons.add(len(batch.f))
    mesh.polygons.foreach_set("loop_start",np.arange(0,batch.f.size,4,dtype=np.int32))
    if batch.m is None:
        mesh.materials.append(bpy.data.materials["Borg.mass"])
        mesh.update(calc_edges=True)
        return
    slots={key:i for i,key in enumerate(dict.fromkeys(batch.m))}
    for key in slots:mesh.materials.append(bpy.data.materials["Borg."+key])
    mesh.polygons.foreach_set("material_index",np.fromiter((slots[k] for k in batch.m),dtype=np.int32))
    mesh.uv_layers.new(name="Metres").data.foreach_set("uv",np.ascontiguousarray(batch.uv).ravel())
    if any(name in slots for name in ("cabin","service","amber","cyan","route")):
        lamp_uv=np.tile(np.array(((0.,0.),(1.,0.),(1.,1.),(0.,1.)),np.float32),(len(batch.f),1))
        mesh.uv_layers.new(name="Lens",do_init=False).data.foreach_set("uv",lamp_uv.ravel())
        mesh.uv_layers["Metres"].active_render=True
        if batch.name.startswith(("Precinct.","Streetside.","Headland.","Landings.")):
            kind={"cabin":1,"service":2,"amber":3,"cyan":2}
            types=np.fromiter((kind.get(key,0) for key in batch.m),dtype=np.int8)
            lamps=batch.v[batch.f[types>0]].astype(np.float64)
            if len(lamps):
                centres=lamps.mean(1)
                outward=globe._unit(np.cross(lamps[:,1]-lamps[:,0],lamps[:,2]-lamps[:,0]))
                up=globe._unit(centres-CENTRE)
                points=centres+outward*.73
                axes=outward*.84-up*1.11
                keyed=types[types>0]
                if batch.name.startswith("Landings."):
                    beds=np.flatnonzero(np.array(batch.m)=="express")
                    index=beds[np.searchsorted(beds,np.flatnonzero(types))-1]
                    road=batch.v[batch.f[index]].mean(axis=1)
                    points=centres+up*.24
                    axes=road-points
                    keyed=keyed+np.where(np.linalg.norm(axes,axis=1)>10.5,6,3)
                mesh["sockets"]=np.column_stack((points,axes,keyed)).ravel().tolist()
    mesh.update(calc_edges=True)


class Neighbourhood:
    def __init__(self,scene):
        self.slots=[scene.objects[f"Borg.Local.{i}"] for i in range(SLOTS)]
        self.patches=precinct.patches()
        self.centres=np.array([p.centre for p in self.patches])
        self.radius=np.array([p.radius for p in self.patches])
        self.outer=[obj for obj in scene.objects if "horizon" in obj]
        self.normals=np.array([o["normal"] for o in self.outer])
        self.horizon=np.array([o["horizon"] for o in self.outer])
        self.middle={o["precinct"]:o for o in scene.objects if "precinct" in o}
        count=len(self.patches)
        self.low=np.full((count,3),np.inf)
        self.high=np.full((count,3),-np.inf)
        self.plots={}
        self.direction=(self.centres-CENTRE)/RADIUS
        self.reach=np.zeros(count)
        for i,obj in self.middle.items():
            points=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
            obj.data.vertices.foreach_get("co",points)
            points=points.reshape(-1,8,3)
            low,high=points.min(1),points.max(1)
            self.plots[i]=(low,high)
            self.low[i],self.high[i]=low.min(0),high.max(0)
            radial=points.reshape(-1,3)-CENTRE
            radius=np.linalg.norm(radial,axis=1)
            angle=np.arccos(np.clip(((radial@self.direction[i])/radius).min(),-1,1))
            roof=np.arccos(min(1.,RADIUS/radius.max()))
            self.reach[i]=angle+max(.13,roof+.02)
        self.shown={i for i,o in self.middle.items() if not o.hide_render}
        self.last=None
        self.pending=[]
        self.visible=set()
        self.width=scene["atlas_width"]

    def visit(self,position,altitude,complete=False):
        point=np.asarray(position)
        if self.last is None or np.sum((self.last-point)**2)>(0 if complete else 80**2):
            self.last=point.copy()
            direction=(point-CENTRE)/max(1,RADIUS+altitude)
            angle=np.arccos(np.clip(RADIUS/max(1,RADIUS+altitude),0,1))
            if self.middle:
                gap=np.maximum(0,np.maximum(self.low-point,point-self.high))
                distance=np.linalg.norm(gap,axis=1)
                for i in np.flatnonzero(distance<2510):
                    low,high=self.plots[i]
                    gap=np.maximum(0,np.maximum(low-point,point-high))
                    distance[i]=np.sqrt(np.einsum("ij,ij->i",gap,gap).min())
            else:
                foot=direction*RADIUS+CENTRE
                lateral=np.maximum(0,np.linalg.norm(foot-self.centres,axis=1)-self.radius)
                distance=np.hypot(lateral,max(0,altitude-96))
            cached={o["parcel"] for o in self.slots if 0<=o.get("parcel",-1)<len(distance)}
            priority=distance.copy()
            for i in cached:
                if distance[i]<2510:priority[i]-=80
            ordered=np.argsort(priority,kind="stable")[:SLOTS]
            wanted={int(i) for i in ordered if distance[i]<2510}
            self.visible={i for i in wanted if distance[i]<(2370 if i in self.visible else 2210)}
            free=[o for o in self.slots if o.get("parcel") not in wanted]
            free.sort(key=lambda o:distance[o["parcel"]] if o.get("parcel") in cached else np.inf,reverse=True)
            missing=sorted(wanted-cached,key=lambda i:(distance[i],i))
            self.pending=list(zip(missing,free))
            for slot in self.slots:
                visible=slot.get("parcel") in self.visible and len(slot.data.vertices)>0
                if slot.hide_render==visible:slot.hide_render=slot.hide_viewport=not visible
            if self.outer:
                hidden=self.normals@direction<np.cos(angle+self.horizon)
                for obj,hide in zip(self.outer,hidden):
                    if obj.hide_render!=hide:obj.hide_render=obj.hide_viewport=bool(hide)
            visible=set(np.flatnonzero(self.direction@direction>=np.cos(angle+self.reach)))
            visible.update(self.visible)
            visible.intersection_update(self.middle)
            visible.difference_update(o.get("parcel") for o in self.slots if not o.hide_render)
            for i in self.shown.symmetric_difference(visible):
                obj=self.middle[i]
                obj.hide_render=obj.hide_viewport=i not in visible
            self.shown=visible
        for _ in range(len(self.pending) if complete else min(len(self.pending),1)):
            index,slot=self.pending[0]
            cell=self.patches[index]
            detail=district(network(self.width),cell.address)
            fill(slot.data,detail)
            self.pending.pop(0)
            slot["parcel"]=index
            slot.hide_render=slot.hide_viewport=detail is None or index not in self.visible
            if not slot.hide_render and index in self.shown:
                obj=self.middle[index]
                obj.hide_render=obj.hide_viewport=True
                self.shown.remove(index)
