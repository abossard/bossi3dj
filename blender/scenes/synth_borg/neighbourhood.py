"""Build local street detail from the same atlas as the distant geometry."""
from functools import lru_cache

import bpy
import numpy as np

from . import precinct
from .atlas import atlas
from .fabric import WORLD

SLOTS=16


@lru_cache(maxsize=1)
def network(width):
    return atlas(WORLD,width)


def fill(mesh,batch):
    mesh.clear_geometry()
    mesh.materials.clear()
    if batch is None:return
    mesh.from_pydata(batch.v,[],batch.f.tolist())
    slots={key:i for i,key in enumerate(dict.fromkeys(batch.m))}
    for key in slots:mesh.materials.append(bpy.data.materials["Borg."+key])
    mesh.polygons.foreach_set("material_index",np.fromiter((slots[k] for k in batch.m),dtype=np.int32))
    mesh.uv_layers.new(name="Metres").data.foreach_set("uv",np.ascontiguousarray(batch.uv).ravel())
    if "cabin" in slots:
        lamp_uv=np.tile(np.array(((0.,0.),(1.,0.),(1.,1.),(0.,1.)),np.float32),(len(batch.f),1))
        mesh.uv_layers.new(name="Lens",do_init=False).data.foreach_set("uv",lamp_uv.ravel())
        mesh.uv_layers["Metres"].active_render=True
    mesh.update()


class Neighbourhood:
    def __init__(self,scene):
        self.slots=[scene.objects[f"Borg.Local.{i}"] for i in range(SLOTS)]
        self.patches=precinct.patches()
        self.centres=np.array([p.centre for p in self.patches])
        self.radius=np.array([p.radius for p in self.patches])
        self.last=None
        self.pending=[]
        self.width=scene["atlas_width"]

    def visit(self,position,altitude,complete=False):
        point=np.asarray(position)
        if complete or self.last is None or np.sum((self.last-point)**2)>80**2:
            self.last=point.copy()
            near=set()
            if altitude<2600 and (point[2]<-90 or np.hypot(*point[:2])>1890):
                distance=np.linalg.norm(point-self.centres,axis=1)-self.radius
                near={int(i) for i in np.argsort(distance)[:SLOTS] if distance[i]<1960}
            allocated={o.get("parcel",-1):o for o in self.slots if o.get("parcel") in near}
            free=[o for o in self.slots if o.get("parcel") not in near]
            missing=sorted(near-allocated.keys(),key=lambda i:distance[i])
            self.pending=list(zip(missing,free))
            for slot in self.slots:
                visible=slot.get("parcel") in near and len(slot.data.vertices)>0
                if slot.hide_render==visible:slot.hide_render=slot.hide_viewport=not visible
        for _ in range(len(self.pending) if complete else min(len(self.pending),1)):
            index,slot=self.pending.pop(0)
            cell=self.patches[index]
            detail=precinct.build(network(self.width),cell.address,WORLD)
            fill(slot.data,detail)
            slot["parcel"]=index
            slot.hide_render=slot.hide_viewport=detail is None
