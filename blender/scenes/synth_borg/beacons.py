"""Orbital radiance from the fixed buildings, lamp housings and windows in the show."""
import numpy as np

from .fabric import CENTRE,RADIUS
from .strata import surface

# Far-light weight of each window key: the radiance of its windows in the emission rule of the package.
WINDOW={"tower":.60,"industrial":.24,"mass":.41}


def _direction(points):
    offset=points-CENTRE
    radius=np.linalg.norm(offset,axis=1)
    return offset/radius[:,None],radius


def _add(grid,normal,values):
    """Add each value to the 4 pixels round its direction, bilinear: the sum of the values stays."""
    x,y,z=normal.T
    h,w=grid.shape[:2]
    u=(.5+np.arctan2(x,z)/(2*np.pi))*w-.5
    v=(.5+np.arcsin(np.clip(y,-1,1))/np.pi)*h-.5
    i,j=np.floor(u).astype(int),np.floor(v).astype(int)
    for a in (0,1):
        for b in (0,1):
            weight=(1-np.abs(i+a-u))*(1-np.abs(j+b-v))
            np.add.at(grid,(np.clip(j+b,0,h-1),(i+a)%w),values*weight[:,None])


def _splat(grid,points,energy):
    normal,radius=_direction(points)
    x,y,z=normal.T
    grade,cut,age=surface(normal)
    street=radius-RADIUS-grade
    visibility=np.where(street> -15,1.,np.where(cut<0,.38,.053))
    temper=.5+.25*np.sin(17*x-23*y+9*z+.6*np.cos(49*z+31*y))
    temper+=.27*np.sin(23*y+31*z+19*x)+.19*np.sin(146*x+55*z-73*y)
    warm=np.clip(2.9*temper-.92,0.,1.)
    colour=np.array((.081,.49,1.))+(np.array((1.,.39,.092))-(.081,.49,1.))*warm[:,None]
    colour[temper<.09]=(.028,1.,.62)
    colour[temper>1.01]=(1.,.095,.39)
    watts=energy[:,:3]+energy[:,3,None]*colour
    density=.16+1.43*age**2
    watts*=(density*visibility/np.maximum(.17,np.hypot(x,z)))[:,None]
    _add(grid,normal,watts)


def blur(a,steps):
    for i in range(steps):
        distance=1<<i
        a=(a*2+np.roll(a,distance,1)+np.roll(a,-distance,1))*.25
        b=np.pad(a,((distance,distance),(0,0)),mode="edge")
        a=(a*2+b[:-2*distance]+b[2*distance:])*.25
    return a


def expose(rgb,limit):
    average=blur(rgb.mean(axis=2),3)
    return rgb*(limit/(limit+average))[:,:,None]


def _reads(obj):
    """The far lights read this object: a Borg mesh that stays in place."""
    return obj.type=="MESH" and obj.name.startswith("Borg.") and not obj.name.startswith((
        "Borg.Local.","Borg.Traveller.","Borg.Craft.","Borg.Lift cage","Borg.Shutter.","Borg.Visitor","Borg.Boarding",
        "Borg.car.","Borg.transit.","Borg.ground.","Borg.freight.","Borg.swarm","Borg.spark","Borg.cyan"))


def network(raw,shape):
    """Exposure of the supply network at each pixel of a far image of this shape: how strongly the trunks and hubs of
    the network feed the place, .015 to 1.01. A look weight of collect; it is not light and holds no flux."""
    h,w=shape
    if raw.shape[1]<w:raw=raw.repeat(w//raw.shape[1],0).repeat(w//raw.shape[1],1)
    sample=raw.reshape(h,raw.shape[0]//h,w,raw.shape[1]//w,4).mean((1,3))
    supply=sample[...,0]+sample[...,1]
    trunk=blur(supply,2)
    hubs=blur(supply,4)
    exposure=.015+.38*np.clip(hubs*1.6,0,1)+.50*np.clip(trunk*1.7,0,1)
    exposure+=.114*np.sqrt(np.minimum(1.,supply))
    return exposure


def radiance(scene,lamps,width):
    """Far image of the emission rule of lights/emission.bin: each emitting polygon that collect reads gives its area x
    the radiance of its key (a lamp: its linear colour in lamps; windows: the WINDOW weight in R, G and B). The sums go
    bilinear to the pixels round the direction of the polygon centre and are divided by the area of each pixel on the
    sphere of RADIUS. Unit: mean radiance of the ground (m2 x radiance / m2), linear RGB; the flux of a pixel is its
    value x its area. No look step: exposure and tone mapping belong to the renderer."""
    grid=np.zeros((width//2,width,3))
    for obj in scene.objects:
        if not _reads(obj):continue
        mesh=obj.data
        if not len(mesh.polygons):continue
        lookup=np.array([lamps[k] if k in lamps else (WINDOW.get(k,0.),)*3
                         for k in (mat.name.removeprefix("Borg.") for mat in mesh.materials)],np.float64).reshape(-1,3)
        if not lookup.any():continue
        ids=np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get("material_index",ids)
        selected=lookup.max(axis=1)[ids]>0
        points=np.empty((len(ids),3),np.float32)
        area=np.empty(len(ids),np.float32)
        mesh.polygons.foreach_get("center",points.ravel())
        mesh.polygons.foreach_get("area",area)
        _add(grid,_direction(points[selected].astype(np.float64))[0],lookup[ids[selected]]*area[selected,None])
    return (grid/pixel_area(grid.shape)[:,None,None]).astype(np.float32)


def pixel_area(shape):
    """Area in m2 of a pixel of each row of a far image of this shape, on the sphere of RADIUS."""
    h,w=shape[:2]
    return RADIUS**2*2*np.pi/w*np.diff(np.sin((np.arange(h+1)/h-.5)*np.pi))


def collect(scene,lamps,width,raw,limit=.018):
    grid=np.zeros((width//2,width,3),np.float32)
    for obj in scene.objects:
        if not _reads(obj):continue
        mesh=obj.data
        if not len(mesh.polygons):continue
        lookup=np.zeros((len(mesh.materials),4),np.float32)
        for i,mat in enumerate(mesh.materials):
            key=mat.name.removeprefix("Borg.")
            if key in lamps:
                hue=np.array(lamps[key])
                lookup[i,:3]=hue/max(hue.max(),1.e-5)
            elif key in WINDOW:
                lookup[i,3]=WINDOW[key]
        if not lookup.any():continue
        ids=np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get("material_index",ids)
        selected=(lookup.max(axis=1)[ids]>0)
        points=np.empty((len(ids),3),np.float32)
        area=np.empty(len(ids),np.float32)
        mesh.polygons.foreach_get("center",points.ravel())
        mesh.polygons.foreach_get("area",area)
        energy=lookup[ids[selected]]
        scale=np.where(energy[:,3]>0,137.,8.)
        gain=np.minimum(1.14,area[selected]/scale**2)
        _splat(grid,points[selected],energy*gain[:,None])
    # Limit a large cluster to the energy available on its part of the distribution network.
    peak=grid.max(2)
    light=np.minimum(1.,grid/(peak[...,None]+.055))
    exposure=network(raw,grid.shape[:2])
    scatter=blur(peak,3)
    light*=np.clip(1.28/(.72+scatter[...,None]),.26,1.25)
    lights=np.minimum(1.,light*exposure[...,None])
    output=np.ones((*grid.shape[:2],4),np.float32)
    output[:,:,:3]=expose(lights,limit) if limit is not None else lights
    return output
