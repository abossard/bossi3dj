"""Build local street detail from the same atlas as the distant geometry."""
from functools import lru_cache

import bpy
import numpy as np

from . import precinct
from .atlas import atlas
from .fabric import WORLD,RADIUS,CENTRE

SLOTS=16


@lru_cache(maxsize=1)
def network(width):
    return atlas(WORLD,width)


def fill(mesh,batch):
    mesh.clear_geometry()
    mesh.materials.clear()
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
        self.shown={i for i,o in self.middle.items() if not o.hide_render}
        self.last=None
        self.pending=[]
        self.width=scene["atlas_width"]

    def visit(self,position,altitude,complete=False):
        point=np.asarray(position)
        if complete or self.last is None or np.sum((self.last-point)**2)>80**2:
            self.last=point.copy()
            foot=(point-CENTRE)*(RADIUS/max(1,RADIUS+altitude))+CENTRE
            lateral=np.maximum(0,np.linalg.norm(foot-self.centres,axis=1)-self.radius)
            distance=np.hypot(lateral,max(0,altitude-96))
            ordered=np.argsort(distance)[:SLOTS]
            wanted={int(i) for i in ordered if distance[i]<2510}
            self.visible={i for i in wanted if distance[i]<2210}
            cached={o.get("parcel") for o in self.slots}
            free=[o for o in self.slots if o.get("parcel") not in wanted]
            free.sort(key=lambda o:distance[o["parcel"]] if "parcel" in o else np.inf,reverse=True)
            missing=sorted(wanted-cached,key=lambda i:distance[i])
            self.pending=list(zip(missing,free))
            for slot in self.slots:
                visible=slot.get("parcel") in self.visible and len(slot.data.vertices)>0
                if slot.hide_render==visible:slot.hide_render=slot.hide_viewport=not visible
            angle=np.arccos(RADIUS/max(RADIUS,RADIUS+altitude))
            if self.outer:
                dots=self.normals@((foot-CENTRE)/RADIUS)
                hidden=dots<np.cos(angle+self.horizon)
                for obj,hide in zip(self.outer,hidden):
                    if obj.hide_render!=hide:obj.hide_render=obj.hide_viewport=bool(hide)
            limit=2*RADIUS*np.sin(.5*(angle+.13))
            visible=set(np.flatnonzero(lateral<limit)).intersection(self.middle)
            detail={o.get("parcel") for o in self.slots if not o.hide_render}
            visible.difference_update(detail)
            for i in self.shown.symmetric_difference(visible):
                obj=self.middle[i]
                obj.hide_render=obj.hide_viewport=i not in visible
            self.shown=visible
        for _ in range(len(self.pending) if complete else min(len(self.pending),1)):
            index,slot=self.pending.pop(0)
            cell=self.patches[index]
            detail=precinct.build(network(self.width),cell.address,WORLD)
            fill(slot.data,detail)
            slot["parcel"]=index
            slot.hide_render=slot.hide_viewport=detail is None or index not in self.visible
            if not slot.hide_render and index in self.shown:
                obj=self.middle[index]
                obj.hide_render=obj.hide_viewport=True
                self.shown.remove(index)
