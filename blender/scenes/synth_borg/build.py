"""Build a standalone SYNTH-BORG edition in Blender 5.3."""
import argparse
from itertools import chain
from pathlib import Path
import math
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from synth_borg.architecture import Batch,static_batches
from synth_borg.neighbourhood import SLOTS,fill,network
from synth_borg import beacons,globe,lower_links,midrise,motorway,precinct,seam,substrate,terraces
from synth_borg.exchange import QUEUE,commuter,lift_cabin
from synth_borg.fabric import RADIUS,WORLD
from synth_borg.layout import plane
from synth_borg.lighting import install
from synth_borg.supports import brace
from synth_borg.materials import LAMP,SHELL,data_textures,material,sky
from synth_borg.vehicles import vehicle,lamp_mounts


def data(name,batch,mats,curve=True):
    mesh=bpy.data.meshes.new("Borg."+name)
    if curve:
        v=np.array(batch.v,dtype=np.float64)
        v[:,0],v[:,1]=plane(v[:,0],v[:,1])
        p=(RADIUS+v[:,2].copy())
        v[:,2]=RADIUS
        v*=np.expand_dims(p/np.linalg.norm(v,axis=1),1)
        v[:,2]-=RADIUS
    else:v=batch.v
    mesh.from_pydata(v,[],batch.f)
    slots={key:i for i,key in enumerate(dict.fromkeys(batch.m))}
    for key in slots:mesh.materials.append(mats[key])
    mesh.polygons.foreach_set("material_index",np.fromiter((slots[k] for k in batch.m),dtype=np.int32))
    mesh.update()
    if any(key in SHELL for key in slots) and name!="swarm":
        points=np.asarray(batch.v,dtype=np.float32)
        start=np.empty(len(mesh.polygons),np.int32)
        indices=np.empty(len(mesh.loops),np.int32)
        mesh.polygons.foreach_get("loop_start",start)
        mesh.loops.foreach_get("vertex_index",indices)
        coords=points[indices]
        a,b,c=coords[start],coords[start+1],coords[start+2]
        axis=np.argmax(np.abs(np.cross(b-a,c-a)),axis=1)
        axis=np.repeat(axis,np.diff(start,append=len(coords)))
        uv=np.column_stack((np.where(axis==0,coords[:,1],coords[:,0]),
                            np.where(axis==2,coords[:,1],coords[:,2])))
        mesh.uv_layers.new(name="Metres").data.foreach_set("uv",uv.ravel())
        if any(key in LAMP for key in slots):
            repeats=np.diff(start,append=len(coords))
            low=np.minimum.reduceat(uv,start,axis=0)
            span=np.maximum.reduceat(uv,start,axis=0)-low
            inset=(uv-np.repeat(low,repeats,axis=0))/np.maximum(.0001,np.repeat(span,repeats,axis=0))
            lit=np.fromiter((k in LAMP for k in batch.m),dtype=bool)
            inset[~np.repeat(lit,repeats)]=0
            mesh.uv_layers.new(name="Lens",do_init=False).data.foreach_set("uv",inset.ravel())
            mesh.uv_layers["Metres"].active_render=True
    vehicle=name.split(".",1)[0] in ("ground","car","transit","freight")
    if vehicle:
        for key,point in lamp_mounts(batch.v,batch.f,batch.m).items():
            mesh[key]=point
    if vehicle or name.startswith("Traveller.") or name in ("Exchange","Arcade","Vaults","High city","Roof streets","Upper city","Rim","Promenade","Platforms","Freight loop") or name.startswith("District."):
        smooth=np.fromiter((key in SHELL and len(face)==4 for key,face in zip(batch.m,batch.f)),dtype=bool)
        mesh.polygons.foreach_set("use_smooth",smooth)
        mesh.set_sharp_from_angle(angle=math.radians(48 if vehicle else 38))
        mesh.update()
    return mesh


def add(collection,name,mesh):
    obj=bpy.data.objects.new("Borg."+name,mesh)
    collection.objects.link(obj)
    return obj


def sphere(collection,name,radius,mat,res=384):
    h=res//2
    x,y=np.meshgrid(np.linspace(-math.pi,math.pi,res+1),np.linspace(-math.pi/2,math.pi/2,h+1))
    v=np.stack((np.sin(x)*np.cos(y),np.sin(y),np.cos(x)*np.cos(y)),axis=-1).reshape(-1,3)
    v*=radius
    indices=np.arange((res+1)*(h+1)).reshape(h+1,res+1)[:-1,:-1].reshape(-1)
    f=np.stack((indices,indices+1,indices+res+2,indices+res+1),axis=-1)
    mesh=bpy.data.meshes.new("Borg."+name)
    mesh.from_pydata(v,[],f.tolist())
    uv=mesh.uv_layers.new()
    coords=np.stack((.5+x/(math.pi*2),.5+y/math.pi),axis=-1).reshape(-1,2)
    uv.data.foreach_set("uv",coords[f].astype(np.float32).ravel())
    mesh.materials.append(mat)
    mesh.update()
    obj=add(collection,name,mesh)
    obj.location=(0,0,-RADIUS)
    return obj


def urban_shell(collection,mats,raw):
    points,faces,uv=substrate.skin()
    ground=bpy.data.meshes.new("Borg.Night")
    ground.from_pydata(points,[],faces.tolist())
    ground.uv_layers.new(name="Metres").data.foreach_set("uv",uv.ravel())
    ground.materials.append(mats["planet"])
    ground.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
    ground.update()
    add(collection,"Night",ground)
    band=seam.build(WORLD)
    rim=add(collection,"Rim",data("Rim",band,mats,False))
    rim["cells"]=len(band.districts)
    for batch in chain(globe.build(raw,WORLD),motorway.build(raw,WORLD),terraces.build(raw,WORLD),
                      lower_links.build(raw,WORLD)):
        mesh=bpy.data.meshes.new("Borg."+batch.name)
        fill(mesh,batch)
        district=add(collection,batch.name,mesh)
        district["cells"]=len(batch.districts)
        points=batch.v-globe.CENTRE
        radii=np.linalg.norm(points,axis=1)
        unit=points/radii[:,None]
        normal=unit.mean(axis=0)
        normal/=np.linalg.norm(normal)
        district["normal"]=normal.tolist()
        half_angle=np.arccos(np.clip((unit@normal).min(),-1,1))
        district["horizon"]=float(half_angle+np.arccos(min(1.,RADIUS/radii.max()))+.06)
    for i,cell in enumerate(precinct.patches()):
        batch=midrise.build(raw,cell.address,WORLD)
        if batch is None:continue
        mesh=bpy.data.meshes.new("Borg."+batch.name)
        fill(mesh,batch)
        district=add(collection,batch.name,mesh)
        district["precinct"]=i
        district["cells"]=len(batch.districts)
        district.hide_render=district.hide_viewport=True


def ribbon(collection,key,n,m):
    b=Batch()
    for i in range(n):b.quad("transfer" if key=="cyan" else key,(0,0,0),(1,0,0),(1,1,0),(0,1,0))
    obj=add(collection,key,data(key,b,m,False))
    return obj


def gliders(collection,mats):
    b=Batch()
    for i in range(1536):
        n=len(b.v)
        b.v.extend([(0,0,0)]*14)
        light="gold" if i<384 and i%2 else "swarm"
        for mat,face in (("iron",(0,1,2)),("glass",(0,2,3)),("hull",(2,1,3)),("edge",(0,3,1)),
                         (light,(4,5,6,7)),(light,(8,9,10,11)),("tail",(12,13,0))):
            b.f.append(tuple(n+j for j in face))
            b.m.append(mat)
    return add(collection,"swarm",data("swarm",b,mats,False))


def compositor(scene):
    tree=bpy.data.node_groups.new("Borg.Diffusion","CompositorNodeTree")
    tree.interface.new_socket("Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    passes=tree.nodes.new("CompositorNodeRLayers")
    passes.scene=scene
    out=tree.nodes.new("NodeGroupOutput")
    glare=tree.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value="Bloom"
    glare.inputs["Quality"].default_value="Medium"
    glare.inputs["Highlights Threshold"].default_value=.84
    glare.inputs["Strength"].default_value=.59
    glare.inputs["Size"].default_value=.59
    tree.links.new(passes.outputs["Image"],glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"],out.inputs[0])
    scene.compositing_node_group=tree


def make(width=4096):
    scene=bpy.data.scenes.new("SYNTH-BORG")
    scene["world"]=WORLD
    scene["atlas_width"]=width
    scene["borg"]=1
    scene.render.engine="BLENDER_EEVEE"
    scene.render.resolution_x,scene.render.resolution_y=1920,1080
    scene.render.resolution_percentage=100
    scene.render.fps=60
    scene.render.use_border=True
    scene.frame_end=216000
    scene.sync_mode="FRAME_DROP"
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.eevee.taa_samples=4
    scene.eevee.taa_render_samples=8
    scene.eevee.use_shadows=True
    scene.eevee.shadow_pool_size="256"
    scene.eevee.shadow_resolution_scale=.65
    scene.eevee.use_raytracing=True
    scene.eevee.ray_tracing_method="SCREEN"
    scene.eevee.ray_tracing_options.resolution_scale="2"
    scene.eevee.ray_tracing_options.screen_trace_thickness=.23
    scene.eevee.ray_tracing_options.screen_trace_quality=.53
    scene.eevee.ray_tracing_options.trace_max_roughness=.43
    scene.eevee.fast_gi_method="AMBIENT_OCCLUSION_ONLY"
    scene.eevee.fast_gi_distance=3.2
    scene.eevee.use_taa_reprojection=False
    items={}
    for name in ("Planet","City","Stations","Traffic","Pulse","Library","Lighting"):
        group=bpy.data.collections.new("Borg."+name)
        scene.collection.children.link(group)
        items[name]=group
    items["Library"].hide_render=items["Library"].hide_viewport=True
    print("Creating orbital surface",flush=True)
    raw=network(width)
    tex=data_textures(raw)
    sky(scene,tex)
    install(items["Lighting"])
    moon=bpy.data.lights.new("Borg.Moonlight","SUN")
    moon.color=(.52,.72,1.)
    moon.energy=1.42
    moon.angle=.145
    add(items["Planet"],"Moonlight",moon).rotation_euler=(.52,.75,-.61)
    mats={k:material(k,tex) for k in (*LAMP,*SHELL,"mass","planet","limb","rain","dust","relay","ember")}
    urban_shell(items["Planet"],mats,raw)
    for i in range(SLOTS):
        slot=add(items["City"],f"Local.{i}",bpy.data.meshes.new(f"Borg.Local.{i}"))
        slot.hide_render=slot.hide_viewport=True
    sphere(items["Planet"],"Limb",RADIUS+4820,mats["limb"],384).visible_shadow=False
    sphere(items["Planet"],"Relay",5870,mats["relay"],180)
    sphere(items["Planet"],"Ember",2790,mats["ember"],128)
    print("Constructing district plates",flush=True)
    batches=static_batches()
    report=brace(batches)
    if report["failed"]:raise ValueError(f"Unattached structures: {report['failed'][:3]}")
    for label,b in batches.items():
        target=items["City"] if label.startswith("District.") else items["Stations"]
        name="Night Exchange" if label=="Exchange" else label
        obj=add(target,name,data(label,b,mats))
        if label=="Exchange":obj["entity"]="landmark:exchange"
    del batches
    orbital=tex["beacons"]
    orbital.pixels.foreach_set(beacons.collect(scene,LAMP,orbital.size[0],raw).ravel())
    del raw
    orbital.update()
    orbital.pack()
    b=Batch()
    b.mesh(*lift_cabin())
    cabin=data("Lift cage",b,mats,False)
    for i in range(2):
        lift=add(items["Stations"],f"Lift cage.{i}",cabin)
        lift["entity"]=f"lift:{i}"
    b=Batch()
    b.mesh(*commuter(4))
    guest=add(items["Stations"],"Visitor",data("Traveller.transfer",b,mats,False))
    guest["entity"]="passenger:exchange"
    for i in range(len(QUEUE)):
        b=Batch()
        b.mesh(*commuter(i))
        add(items["Stations"],"Traveller.%d"%i,data("Traveller.%d"%i,b,mats,False))
    b=Batch()
    b.box("iron",0,.024,-.10,3.8,2.73,.21)
    b.box("deck",0,.38,.01,2.47,1.86,.051)
    b.box("panel",0,1.203,.015,2.55,.15,2.88)
    b.box("glass",0,1.104,.93,1.95,.052,1.22)
    b.box("bay",-.49,1.063,1.31,.86,.032,.74)
    b.box("bay",.49,1.063,1.31,.86,.032,.74)
    b.box("black",0,.51,2.72,2.82,1.63,.19)
    b.box("cabin",0,.47,2.67,1.73,.79,.063)
    b.box("edge",0,-.47,.03,2.68,.28,.091)
    for k in range(7):b.box("black",0,-.555+.028*k,.12,2.42,.013,.013)
    for x in (-1,1):
        b.box("panel",x*1.27,.52,.01,.17,1.52,2.89)
        b.box("brass",x*1.19,-.16,.05,.13,.29,2.72)
        b.box("amber",x*1.14,-.326,.24,.048,.079,1.65)
        b.box("metal",x*.911,.77,.11,.079,.085,2.49)
        b.box("cabin",x*.919,.695,1.34,.068,.064,.14)
        b.box("amber",x*1.29,-.84,.015,.082,.93,.084)
    add(items["Stations"],"Boarding",data("Boarding",b,mats,False))
    b=Batch()
    b.box("hull",0,0,0,1.21,.08,2.87)
    b.box("glass",0,-.05,1.36,.93,.09,1.13)
    b.box("cyan",0,-.08,.8,.91,.09,.09)
    for i in (-1,1):add(items["Stations"],"Shutter.%d"%i,data("Door.%d"%i,b,mats,False))
    for kind in ("car","ground","transit","freight"):
        for level in range(3):
            b=Batch()
            b.mesh(*vehicle(kind,level))
            name=kind+"."+str(level)
            add(items["Library"],name,data(name,b,mats,False))
    for i in range(144):
        obj=add(items["Traffic"],"Craft.%03d"%i,items["Library"].objects["Borg.car.0"].data)
        obj["entity"]=f"vehicle:{i:04d}"
    gliders(items["Pulse"],mats)
    ribbon(items["Pulse"],"cyan",160*4,mats)
    for key,n in (("rain",1300),("spark",512)):
        ribbon(items["Pulse"],key,n,mats)
    cam=add(scene.collection,"On Air",bpy.data.cameras.new("Borg.Optics"))
    scene.camera=cam
    cam.data.clip_end=180000
    cam.data.passepartout_alpha=1
    compositor(scene)
    from synth_borg.runtime import Display
    display=Display(scene,seed=WORLD)
    display.frame(0)
    display.close()
    return scene


def loader():
    text=bpy.data.texts.new("Borg.start.py")
    text.from_string("""import os, sys, bpy
from pathlib import Path
folder = Path(bpy.path.abspath('//'))
sys.path[:0] = [str(folder), str(folder.parent)]
from synth_borg.runtime import start
scene=next(s for s in bpy.data.scenes if s.get('borg'))
if bpy.context.window:bpy.context.window.scene=scene
if os.environ.get("BOSSI3DJ_BORG_TEST")=="1":
    start(scene,19472,19473,"BORG_TEST")
else:
    start(scene)
""")
    text.use_module=True
    return text


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old=bpy.context.scene
    scene=make()
    bpy.context.window.scene=scene
    bpy.data.scenes.remove(old)
    loader()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    print("SYNTH-BORG",len(scene.objects),"objects",out,flush=True)


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--out",type=Path,required=True)
    build(args.parse_args(sys.argv[sys.argv.index("--")+1:]).out.resolve())
