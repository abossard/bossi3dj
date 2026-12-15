"""Authoring operations executed by Blender Lab MCP on the Blender main thread."""
import bpy
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"studio/local/synth-borg"
NS=bpy.app.driver_namespace
KINDS=("scenes","worlds","materials","meshes","objects","collections","images","texts","cameras","node_groups","lights","lightprobes")


def snapshot():
    return {o.as_pointer() for k in KINDS for o in getattr(bpy.data,k)}


def cleanup():
    current=bpy.context.window.scene
    if current.get("borg_review"):
        for window in bpy.context.window_manager.windows:
            if window.scene==current and window.screen.is_animation_playing:
                with bpy.context.temp_override(window=window):
                    bpy.ops.screen.animation_cancel(restore_frame=False)
        if "borg_original" not in NS:
            NS["borg_original"]=bpy.data.scenes.new("Studio")
            NS["borg_owned"]={o.as_pointer() for k in KINDS for o in getattr(bpy.data,k) if o.get("borg_review")}
    live=NS.get("synth_borg")
    if live:
        if live.server.page_port==9210:
            NS["borg_controls"]={k:v for k,v in live.c.items() if k not in ("hit","shock","signal","disrupt")}
        live.close()
        NS.pop("synth_borg",None)
        sender=NS.pop("syphon_out",None)
        if sender:
            sender.close()
            sys.modules.pop("syphon_out",None)
    original=NS.get("borg_original")
    if original is not None:
        for window in bpy.context.window_manager.windows:
            if window.scene.get("borg_review"):window.scene=original
    owned=NS.pop("borg_owned",set())
    items=[o for k in KINDS for o in getattr(bpy.data,k) if o.as_pointer() in owned and o.get("borg_review")]
    if items:bpy.data.batch_remove(ids=items)
    for k in list(sys.modules):
        if k=="synth_borg" or k.startswith("synth_borg."):sys.modules.pop(k)


def study(scene,name,relight=False):
    from synth_borg.runtime import Display
    from synth_borg.fabric import EXCHANGE
    if not name.replace("-","").isalnum():raise ValueError(name)
    folder=OUT/"surfaces"/name
    folder.mkdir(parents=True,exist_ok=True)
    live=NS.get("synth_borg")
    display=Display(scene,seed=19)
    c=display.c
    f=display.fabric
    saved=scene.render.filepath
    samples=scene.eevee.taa_render_samples
    shots=[]
    try:
        scene.eevee.taa_render_samples=8
        f.advance(7,c)
        for view,tag in ((5,"street"),(4,"ride"),(6,"platform"),(3,"city"),(7,"swarm")):
            if view==6:
                while EXCHANGE not in f.last_arrival and f.time<80:
                    f.advance(.1,c)
                assert EXCHANGE in f.last_arrival
                f.advance(2.6,c)
            c["city_view"]=view
            display.director.time=4.0
            for wet in ((0.,.36,1.) if view in (4,5,6) else (.36,)):
                c["rain"]=wet
                display.frame(0)
                display.streaks["rain"].hide_render=True
                path=folder/f"{len(shots):02d}-{tag}-{round(wet*100)}.png"
                scene.render.filepath=str(path)
                bpy.ops.render.render(write_still=True,scene=scene.name)
                shots.append((path.name,round(f.time,2),tuple(round(x,2) for x in scene.camera.location)))
                if relight and wet==.36 and view in (4,5,6):
                    lights=[o for o in scene.objects if o.type=="LIGHT" and o.data.type!="SUN"]
                    if view==6:
                        assert scene.objects["Borg.Door light"].data.energy>0
                    for mode in ("unlit","unshadowed","untraced"):
                        try:
                            if mode=="unlit":
                                for o in lights:o.hide_render=True
                            if mode=="unshadowed":scene.eevee.use_shadows=False
                            if mode=="untraced":scene.eevee.use_raytracing=False
                            scene.render.filepath=str(folder/f"{tag}-{mode}.png")
                            bpy.ops.render.render(write_still=True,scene=scene.name)
                        finally:
                            for o in lights:o.hide_render=False
                            scene.eevee.use_shadows=scene.eevee.use_raytracing=True
    finally:
        display.close()
        scene.render.filepath=saved
        scene.eevee.taa_render_samples=samples
        if live:live.frame(0)
    return shots


def facade(scene,name):
    from mathutils import Vector,geometry
    from synth_borg.runtime import Display,project
    if not name.isalnum():raise ValueError(name)
    folder=OUT/"surfaces"/name
    folder.mkdir(parents=True,exist_ok=True)
    display=Display(scene,seed=19)
    original=scene.render.filepath
    cam=scene.camera
    live=NS.get("synth_borg")
    saved=cam.data.dof.use_dof
    cam.data.dof.use_dof=False
    outputs=[]
    try:
        display.c.update(city_view=5,rain=.49,homes=.82)
        display.fabric.signal((-1,0),.75,circuit=0)
        display.frame(.27)
        display.streaks["rain"].hide_render=True
        mesh=scene.objects["Borg.Arcade"].data
        uv=mesh.uv_layers["Metres"].data
        point=Vector((-167.5,16.11,0))
        targets=[]
        for tri in mesh.loop_triangles:
            if mesh.materials[tri.material_index].name!="Borg.industrial":continue
            tex=[uv[i].uv.to_3d() for i in tri.loops]
            if not geometry.intersect_point_tri_2d(point,*tex):continue
            world=[mesh.vertices[i].co for i in tri.vertices]
            centre=geometry.barycentric_transform(point,*tex,*world)
            targets.append(((centre-Vector(project(-167.5,-41.55,16.11))).length,centre,tri.normal.copy()))
        _,centre,n=min(targets,key=lambda x:x[0])
        along=n.cross(Vector((0,0,1))).normalized()
        if n.y<0:n.negate()
        for group in ("wall","lamp"):
            key="industrial" if group=="wall" else "tail"
            tree=bpy.data.materials["Borg."+key].node_tree
            bsdf=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
            socket=bsdf.inputs["Emission Color"]
            edge=socket.links[0]
            output=edge.from_socket
            if group=="lamp":
                display.c["city_view"]=4
                display.frame(0)
                display.streaks["rain"].hide_render=True
            try:
                for state in ("on","off"):
                    if state=="off":
                        tree.links.remove(edge)
                        socket.default_value=(0,0,0,1)
                    for i,dx in enumerate((-1,0,1)):
                        if group=="wall":
                            look=centre
                            eye=centre+n*7.6+along*(dx*6.88)+Vector((0,0,.36))
                            cam.data.lens=42
                        else:
                            world=display.fleet[0].matrix_world
                            eye=world@Vector((2.465+dx*2.4,-15,1.14))
                            look=world@Vector((2.465,-11,.55))
                            cam.data.lens=48
                        cam.location=eye
                        cam.rotation_quaternion=(look-eye).to_track_quat("-Z","Y")
                        path=folder/f"{len(outputs):02d}-{group}-{state}-{i}.png"
                        scene.render.filepath=str(path)
                        bpy.ops.render.render(write_still=True,scene=scene.name)
                        outputs.append(path.name)
            finally:
                if not socket.is_linked:tree.links.new(output,socket)
    finally:
        scene.render.filepath=original
        cam.data.dof.use_dof=saved
        display.close()
        if live:live.frame(0)
    return outputs


def hemispheres():
    from mathutils import Vector
    from synth_borg.fabric import CENTRE,RADIUS
    poses=[]
    from synth_borg.globe import FACES
    origin=Vector(CENTRE)
    for name,normal,side,axis in FACES:
        up=Vector(normal)
        eye=origin+up*(RADIUS+34200)
        poses.append((f"orbit-{name}",tuple(eye),CENTRE,22))
        eye=origin+up*(RADIUS+13740)
        aim=origin+Vector(side)*10900+up*12200
        poses.append((f"edge-{name}",tuple(eye),tuple(aim),35))
    return poses


def flight(scene,label):
    import json
    import math
    from mathutils import Matrix,Vector
    from synth_borg.runtime import Display
    from synth_borg.fabric import project,CENTRE,RADIUS
    if not label.replace("-","").isalnum():raise ValueError(label)
    folder=OUT/"flight"/label
    folder.mkdir(parents=True,exist_ok=True)
    poses=[]
    orientations={}
    if label.startswith("fleet"):
        pass
    elif label.startswith("hemisphere"):
        poses.extend(hemispheres())
    elif label.startswith("seam"):
        from synth_borg.relief import direction
        from synth_borg.strata import surface
        for arc,angle in enumerate((.32,1.44,2.67,3.49,4.82,5.57)):
            c,s=math.cos(angle),math.sin(angle)
            for i,r in enumerate((3820,4390,4980)):
                xy=r*c,r*s
                h=surface(direction([xy]))[0][0]
                centre=4420*c-76*s,4420*s+76*c
                deck=surface(direction([centre]))[0][0]
                eye=project(*xy,h+(706 if i!=1 else 494))
                aim=project(*centre,deck)
                poses.append((f"district-{arc}-{i}",eye,aim,30))
    elif label.startswith("oldports"):
        shots=json.loads((OUT/"flight/ports1/poses.json").read_text())
        poses.extend((p["name"],p["eye"],p["aim"],p["lens"]) for p in shots)
    elif label.startswith("ports"):
        from synth_borg import lower_links
        from synth_borg.neighbourhood import network
        routes=list(lower_links.centrelines(network(scene["atlas_width"])))
        for level in range(3):
            active=sorted((p for p in routes if p[1]==level),key=lambda p:len(p[2]))
            for n,(port,tier,path) in enumerate(([active[0],active[-1]] if len(active)>1 else active)):
                for j,fraction in enumerate((.08,.47,.92)):
                    index=max(1,min(len(path)-2,round(fraction*len(path))))
                    point=Vector(path[index])
                    up=(point-Vector(CENTRE)).normalized()
                    along=(Vector(path[index+1])-Vector(path[index-1])).normalized()
                    side=along.cross(up).normalized()
                    eye=point+up*(9 if j!=1 else 24)-along*13+side*(3 if j!=1 else 26)
                    target=point+along*21
                    poses.append((f"port-{level}-{n}-{j}",tuple(eye),tuple(target),25))
                for j,end in enumerate((0,-1)):
                    point=Vector(path[end])
                    up=(point-Vector(CENTRE)).normalized()
                    along=(Vector(path[3 if not end else -4])-point).normalized()
                    side=along.cross(up).normalized()
                    eye=point+up*25+along*34+side*(18 if j else -18)
                    poses.append((f"threshold-{level}-{n}-{j}",tuple(eye),tuple(point-along*7),28))
    elif label.startswith(("forum","clayforum")):
        from synth_borg.wards import forums,BLOCK,HEIGHTS
        from synth_borg.fabric import unproject
        from runpy import run_path
        survey=run_path(str(ROOT/"blender/review/borg_sight.py"))["Survey"](scene)
        key=min(forums(),key=lambda c:math.hypot(*c[:2]))
        i,j,k=key
        centre=i*BLOCK,j*BLOCK,HEIGHTS[k]
        x,y,h=centre
        previous=None
        found=0
        minimum=float("inf")
        collisions=[]
        for tick in range(193):
            t=tick/192
            azimuth=3.94+.75*t
            radius=77+151*(1-(1-t)**3)
            low=max(0,min(1,(t-.55)/.45))
            aim_shift=low*low*(3-2*low)
            eye=Vector(project(x+radius*math.cos(azimuth),y+radius*math.sin(azimuth),h+66+1740*(1-t)**2.27))
            aim=Vector(project(x,y-146*aim_shift,h+68-12*aim_shift))
            axis=(aim-eye).normalized()
            closest=10000.
            hit=None
            for name,tree,low,high in survey.obstacles:
                if previous is not None:
                    delta=eye-previous
                    if tree.ray_cast(previous,delta.normalized(),delta.length)[0] is not None:
                        collisions.append((tick,name))
                point,_,face,d=tree.ray_cast(eye,axis,closest)
                if point is not None:
                    hit=point
                    closest=d
            minimum=min(minimum,closest)
            if hit is not None:
                a,b,z=unproject(hit)
                found+=int(math.hypot(a-x,b-y)<215 and h<=z<=h+178)
            if tick%16==0:poses.append((f"forum-{tick}",tuple(eye),tuple(aim),22))
            previous=eye
        stats=dict(samples=tick+1,seen=found,nearest=minimum,intersections=collisions)
        (folder/"approach.json").write_text(json.dumps(stats)+"\n")
        assert not collisions and minimum>5.,stats
    elif label.startswith("arrival"):
        from synth_borg.camera import shot
        for i,t in enumerate((0,18,37,45,52,58,72,114,143)):
            eye,aim,lens,_=shot(3,t,None,{})
            poses.append((f"exchange-{i}",eye,aim,lens))
        if label.startswith("arrivalcompare"):
            from runpy import run_path
            pose=run_path(str(ROOT/"blender/review/borg_sight.py"))["_exchange_pose"]
            for name in ("west-street","upper-west","corner"):
                for i,t in enumerate((0,18,56)):
                    eye,aim,lens,_=pose(name,t)
                    poses.append((f"{name}-{i}",eye,aim,lens))
    elif label.startswith(("skycity","claysky","roofprobe")):
        from synth_borg.relief import sites,crowns
        from synth_borg.camera import shot,descent
        peak=max(crowns().values(),key=lambda core:core.top)
        for i,angle in enumerate((.2,1.46,3.3)):
            x,y,h=peak.x,peak.y,peak.bottom
            radius=1210+520*i
            pos=project(x+radius*math.cos(angle),y+radius*math.sin(angle),h+660+i*183)
            poses.append((f"ridge-{i}",pos,project(x,y,h+168),27))
        for i,t in enumerate((.709,.626,.583,.528,.419,.32)):
            pos,aim,lens,_=descent(t)
            poses.append((f"down-{i}",pos,aim,lens))
        for i,(x,y) in enumerate(((-460,21),(97,-67),(-990,27))):
            pad=min(sites().values(),key=lambda s:math.hypot(s.pad.x-x,s.pad.y-y)).pad
            poses.append((f"trench-{i}",project(x,y,pad.top+62),project(x+263,y-286,pad.top-157),23))
        for use in (0,1,2):
            candidates=[o.pad for key,o in sites().items() if key not in crowns() and o.use==use]
            pad=min(candidates,key=lambda p:math.hypot(p.x,p.y))
            x,y,h=pad.x,pad.y,pad.top
            poses.append((f"neighbours-{use}",project(x-68,y-64,h+201),project(x,y,h+20),22))
        for view in (8,9):
            pos,aim,lens,_=shot(view,15,None,{})
            poses.append((f"preset-{view}",pos,aim,lens))
        if label.startswith("roofprobe"):
            poses=[poses[1],poses[9]]
        if label.startswith("skycity"):
            from synth_borg.relief import galleries
            for use in range(3):
                from synth_borg.section import clear
                entries=[a for (i,j),row in galleries().items() for a in row if a[-1]==use
                         and (i+a[2][0],j+a[2][1]) not in sites()]
                for landing,venue,(dx,dy),_ in sorted(entries,key=lambda a:math.hypot(a[0].x,a[0].y)):
                    mid=venue.x+dx*(venue.width if dx else venue.depth)*.5
                    side=venue.y+dy*(venue.width if dx else venue.depth)*.5
                    pos=(mid+dx*91-54*dy,side+dy*91+54*dx,venue.bottom+34.)
                    focus=(mid+dx*11,side+dy*11,venue.bottom+5)
                    if clear(pos,focus,2):
                        poses.append((f"arcade-{use}",project(*pos),project(*focus),23))
                        break
    elif label.startswith(("banks","clay")):
        from synth_borg.wards import EXCHANGE,crossings,wards
        from synth_borg.wards import BLOCK,HEIGHTS,forums
        lid=wards()[EXCHANGE].lid
        for i,(eye,aim,lens) in enumerate((((196,-235,167),(-46,25,24),34),
                                         ((-78,-120,61),(-4,10,21),29),
                                         ((-25,-71,2),(29,-12,19),24),
                                         ((62,-131,-84),(1,-36,-13),27),
                                         ((22,-79,33),(42,-92,-163),24),
                                         ((-93,-123,589),(33,54,-51),27),
                                         ((47,-46,1194),(-137,0,-112),36))):
            def place(local):
                return project(lid.x+local[0],lid.y+local[1],lid.top+local[2])
            poses.append((f"market-{i}",place(eye),place(aim),lens))
        for i,(a,d) in enumerate(((EXCHANGE,(1,0,0)),((-1,0,0),EXCHANGE))):
            link=crossings().get((a,d))
            if not link:continue
            target=project(link.x,link.y,link.top-6)
            poses.append((f"arch-{i}",project(link.x,link.y-160,link.top-46),target,34))
        for use in (0,1,2):
            from synth_borg.wards import plots,USES
            lot=min((p for group in plots().values() for p in group if p["use"]==USES[use]),
                    key=lambda p:math.hypot(*p["position"][:2]))
            x,y,h=lot["position"]
            u,v=lot["facing"]
            reach=(lot["size"][1 if v else 0]/2)+15
            poses.append((f"front-{use}",project(x+u*reach,y+v*reach,h+4.7),project(x,y,h+12),25))
        for i,(x,y,k) in enumerate(list(forums())[:2]):
            u,v,h=x*BLOCK,y*BLOCK,HEIGHTS[k]
            poses.append((f"auditorium-{i}",project(u-107,v-441,h+174),project(u,v,h+68),30))
            poses.append((f"balcony-{i}",project(u-32,v-163,h+8),project(u+56,v-110,h+33),22))
    elif label.startswith("covered"):
        from synth_borg.section import vents
        for i,x in enumerate((-217,-179,-142,-99,-56,-21,5,42)):
            poses.append((f"ground-{i}",project(x,-20.6,2.1),project(x+74,-10,8.3),25))
        for i,h in enumerate((34,74,210)):
            poses.append((f"roof-{i}",project(-128,-11,h),project(-119,-.4,2),25))
        for i,eye in enumerate(((-177,-20,2.1),(-157,-17,3.4))):
            outlet=vents()[((-1,0),(0,0))][0]
            poses.append((f"grate-{i}",project(*eye),project(*outlet),42))
        for i in range(3):
            poses.append((f"up-{i}",project(-120+i*59,2,1.7),project(-119+i*59,2,28),21))
    elif label.startswith("upper"):
        from synth_borg.camera import descent,shot
        from synth_borg.high_city import stacks
        from synth_borg.section import spans
        for i,value in enumerate((.78,.68,.59,.49,.34,.22,.13,.05)):
            eye,aim,lens,_=descent(value)
            poses.append((f"approach-{i}",eye,aim,lens))
        for i,view in enumerate((8,9,8,3,5)):
            eye,aim,lens,_=shot(view,i*32,None,{})
            poses.append((f"camera-{view}-{i}",eye,aim,lens))
        for i,span in enumerate(sorted(spans(),key=lambda v:v.top,reverse=True)[:3]):
            dx,dy=(0,98) if span.width>span.depth else (98,0)
            poses.append((f"crossing-{i}",project(span.x+dx,span.y+dy,span.top+51),
                          project(span.x,span.y,span.bottom+6),32))
        for i,(_,point,_,_) in enumerate(sorted(stacks(),key=lambda s:s[1][2],reverse=True)[:2]):
            x,y,h=point
            poses.append((f"stack-{i}",project(x+81,y+37,h+32),project(*point),36))
    elif label.startswith("worlds"):
        for key,radius in (("Relay",5870),("Ember",2790)):
            obj=scene.objects["Borg."+key]
            anchor=obj.location.copy()
            up=(anchor-Vector(CENTRE)).normalized()
            side=up.orthogonal().normalized()
            for angle in (0,1.1):
                radial=up*math.cos(angle)+side*math.sin(angle)
                for h in (125,1000,12500):
                    eye=Vector(CENTRE)+radial*(RADIUS+h)
                    lens=(anchor-eye).length*5.4/radius
                    poses.append((f"{key}-{angle}-{h}",tuple(eye),tuple(anchor),lens))
    elif label=="bearings":
        for i,j in ((-2,1),(1,1),(2,-2),(3,-2)):
            x,y=i*240,j*240+120
            h=66+((i+j)%3)*49
            if h>140:h=190
            for sign in (-1,1):
                poses.append((f"bearing-{i}-{j}-{sign}",project(x+sign*31,y-29,h-21),
                              project(x+sign*64,y-5,h-4),29))
        for i,(x,y) in enumerate(((-105,-138),(124,113))):
            poses.append((f"mount-{i}",project(x+17,y-24,199),project(x,y,215),32))
    elif label.startswith("piers"):
        for i,j in ((-2,1),(1,1),(2,-2),(3,-2)):
            x,y=i*240,j*240+120
            h=66+((i+j)%3)*49
            if h>140:h=190
            for direction in (-1,1):
                poses.append((f"deck-{i}-{j}-{direction}",project(x+5,y+direction*81,h-39),project(x,y,h-9),22))
        for index,(eye,target) in enumerate((((-33,-2,125),(120,-110,138)),((246,-3,116),(120,-91,103)),
                                              ((-129,19,175),(110,-40,194)),((28,18,33),(115,-57,67)))):
            poses.append((f"exchange-{index}",project(*eye),project(*target),28))
    else:
        routes=json.loads((OUT/"flight"/(label.split("-")[0]+".json")).read_text())
        if len(routes)>36:raise ValueError("Split the flight at 36 pictures")
        for row in routes:
            lon,lat,yaw,pitch=(math.radians(row[k]) for k in ("lon","lat","yaw","pitch"))
            name,h,lens=row["name"],row["height"],row["lens"]
            if not name.replace("-","").replace("_","").isalnum() or not (0<h<200000 and 10<=lens<=150):
                raise ValueError(row)
            east=Vector((math.cos(lon),0,-math.sin(lon)))
            up=Vector((math.sin(lon)*math.cos(lat),math.sin(lat),math.cos(lon)*math.cos(lat)))
            north=up.cross(east)
            pos=Vector(CENTRE)+up*(RADIUS+h)
            heading=north*math.cos(yaw)+east*math.sin(yaw)
            d=heading*math.cos(pitch)+up*math.sin(pitch)
            right=heading.cross(up).normalized()
            orientations[name]=Matrix((right,right.cross(d),-d)).transposed().to_quaternion()
            poses.append((name,tuple(pos),tuple(pos+100*d),lens))
    live=NS.get("synth_borg")
    saved=scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples
    display=Display(scene,seed=19)
    frames=[]
    model=None
    hidden={}
    try:
        if label.startswith("clay"):
            model=scene.copy()
            model.compositing_node_group=None
            model.render.engine="BLENDER_WORKBENCH"
            shading=model.display.shading
            shading.light="STUDIO"
            shading.color_type="SINGLE"
            shading.single_color=(.48,.48,.48)
            shading.show_cavity=True
            shading.cavity_type="BOTH"
            shading.show_shadows=True
        scene.render.resolution_percentage=100 if label=="bearings" else 75
        scene.eevee.taa_render_samples=5
        display.fabric.advance(4,display.c)
        if label.startswith("fleet"):
            display.frame(0.)
            for kind in ("car","transit","ground","freight"):
                i,v=min(((i,v) for i,v in enumerate(display.fabric.traffic.vehicles) if v.kind==kind),
                        key=lambda p: (abs(p[1].y)+abs(p[1].x+120)*.38) if kind!="transit" else p[0])
                world=display.fleet[i].matrix_world
                for j,(x,y,h) in enumerate(((.58,-1.25,.42),(-.56,-1.,.27),(.51,.93,.23),(1.32,-.37,.08))):
                    eye=world@Vector((x*v.length,y*v.length,h*v.length))
                    focus=world@Vector((0,.07*v.length,.08*v.height))
                    poses.append((f"{kind}-{i}-{j}",tuple(eye),tuple(focus),34 if j!=3 else 41))
        sights={}
        if label.startswith(("layers-","layerstest-","banks","skycity")):
            from runpy import run_path
            survey=run_path(str(ROOT/"blender/review/borg_sight.py"))["Survey"](scene)
        else:survey=None
        for i,(name,eye,aim,lens) in enumerate(poses):
            q=orientations.get(name) or (Vector(aim)-Vector(eye)).to_track_quat("-Z","Y")
            display.frame(0.,(eye,q,lens))
            if survey:
                sights[name]=survey.visible(eye,q,lens)
                if label.endswith("-sight"):continue
            render=model or scene
            if model:
                render.render.resolution_percentage=scene.render.resolution_percentage
                for ob in [scene.objects["Borg.Limb"],*display.streaks.values()]:
                    hidden.setdefault(ob,ob.hide_render)
                    ob.hide_render=True
            modes=("all","no-signs","no-specular","no-moon","no-areas","rough-deck") if label.startswith("roofprobe") else ("",)
            for mode in modes:
                sample=f"{name}-{mode}" if mode else name
                data=scene.objects["Borg.Moonlight"].data
                power=data.energy
                restore=[]
                try:
                    if mode=="no-moon":data.energy=0
                    if mode=="no-areas":
                        for obj in display.pools:obj.hide_render=True
                    if mode in ("no-signs","no-specular","rough-deck"):
                        tree=bpy.data.materials["Borg.deck"].node_tree
                        shader=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
                        keys=("Emission Strength",) if mode=="no-signs" else ("Specular IOR Level","Metallic","Coat Weight")
                        if mode=="rough-deck":keys=("Roughness","Coat Roughness")
                        for key in keys:
                            socket=shader.inputs[key]
                            link=socket.links[0] if socket.is_linked else None
                            restore.append((socket,socket.default_value,link.from_socket if link else None))
                            if link:tree.links.remove(link)
                            socket.default_value=.72 if mode=="rough-deck" else 0
                    render.render.filepath=str(folder/f"{len(frames):02d}-{sample}.png")
                    bpy.ops.render.render(write_still=True,scene=render.name)
                    frames.append(dict(name=sample,eye=eye,aim=aim,lens=lens))
                finally:
                    data.energy=power
                    if mode=="no-areas":
                        for obj in display.pools:obj.hide_render=False
                    for socket,value,source in restore:
                        socket.default_value=value
                        if source is not None:tree.links.new(source,socket)
        if sights:(folder/"visible.json").write_text(json.dumps(sights,indent=2)+"\n")
        if frames:(folder/"poses.json").write_text(json.dumps(frames,indent=2))
    finally:
        if model:
            for ob,hide in hidden.items():ob.hide_render=hide
            bpy.data.scenes.remove(model)
        display.close()
        scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples=saved
        if live:live.frame(0)
    return len(frames)


def passage(scene,label):
    import json
    from mathutils import Vector
    from runpy import run_path
    from synth_borg.runtime import Display
    from synth_borg.fabric import EXCHANGE,project,CENTRE
    from synth_borg.transfer import TIMES,RIDES,journey

    folder=OUT/"flight"/label
    folder.mkdir(exist_ok=True,parents=True)
    live=NS.get("synth_borg")
    display=Display(scene,seed=19)
    saved=scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples
    events=[]
    f=display.fabric
    f.subscribe("transfer",lambda e:events.append((e["payload"]["phase"],e["time"])))
    frames=[]
    try:
        display.c.update(traffic=.47,city_view=6,rain=.44)
        while not f.passenger and f.time<90:f.advance(.1,display.c)
        assert f.train and f.train.destination==EXCHANGE and f.train.state=="dwell"
        source=f.train.id
        display.frame(0.)
        scene.render.resolution_percentage=75
        scene.eevee.taa_render_samples=5
        survey=run_path(str(ROOT/"blender/review/borg_sight.py"))["Survey"](scene)
        obstacles=[(name,tree) for name,tree,low,high in survey.obstacles if
                   high[0]>80 and low[0]<156 and high[1]>-67 and low[1]<100 and high[2]>70 and low[2]<275]
        unsupported=[]
        blocked={}
        soles=[]
        steps=round(TIMES[-1]*10)
        for step in range(steps):
            phase,(x,y,z),*_=journey(step/10)
            foot=Vector(project(x,y,z))
            up=(foot-Vector(CENTRE)).normalized()
            inside=y<-59.735
            boarding=y>-32 and z<80
            footing=[]
            for name,tree in obstacles:
                _,_,index,d=tree.ray_cast(foot+up*.28,-up,.47)
                if index is not None:footing.append(d-.28)
                for delta in (-.19,0,.19):
                    _,_,index,d=tree.ray_cast(foot+up*.25+Vector((delta,0,0)),up,1.52)
                    if index is not None:
                        blocked.setdefault((phase,name,index),(round(step/10,2),round(d+.25,3)))
                        break
            if not (inside or boarding):
                if not footing:unsupported.append((step/10,x,y,z))
                else:soles.append((abs(min(footing,key=abs)),step/10,phase,round(x,3),round(y,3)))
        review=dict(from_vehicle=source,started=f.trip_at,samples=steps,phases=events,
                    missing=len(unsupported),gaps=unsupported[:6],max_ground_error=max(soles)[0],worst=max(soles),
                    contacts=len(blocked),obstructions=[(*key,*values) for key,values in list(blocked.items())[:18]])
        (folder/"passage.json").write_text(json.dumps(review,indent=2)+"\n")
        if label.startswith("foot"):
            assert not blocked and not unsupported and review["max_ground_error"]<.025,review
            return review
        poses=[
            (1.96,(121,-38,77.8),(126.23,-31.62,76.84),38),
            (8.,(110,-44.5,78.5),(117,-39,76.87),34),
            (28.,(108,-48.5,78.4),(103.8,-58,77.12),31),
            (32.,(104.54,-51.1,77.34),(103.8,-61.5,77.04),37),
            (39.,None,None,37),(49.,None,None,41),(57.,None,None,38),
            (66.,(104.92,-53.4,271.54),(103.8,-61,271.45),32),
            (73.,(107,-43.2,272.6),(103.8,-56,271.68),32),
            (84.,None,None,31),(98.,None,None,31),
            (109.,(44.,-42.,317.),(114,10,261),26),
            (119.,(95.,-17.,278.),(111,61,275.),24),
            (131.,None,None,29),(148.,(103,25,277),(113,71,276),27),
            (167.,(111,75,272.54),(114,83,271.6),29),
            (TIMES[3]-1,(114.8,85.4,272.1),(114.,94.,271.53),32),
            (TIMES[4]+4,(113.,78.,272.6),(114.,89.,271.57),32),
            (TIMES[4]+30,None,None,33),(TIMES[4]+49,None,None,29),
            (TIMES[4]+75,None,None,29),
            (TIMES[5]-2,(124.55,-51.5,271.84),(125.4,-60,271.55),36),
            (TIMES[5]+12,None,None,34),(TIMES[5]+25,None,None,36),
            (TIMES[6]+2.25,(127,-49,78.6),(125.4,-59,77.1),33),
            (TIMES[-1]-1.3,(130,-45,78.27),(135,-53,76.8),33)]
        max_offset=0.
        for i,(age,eye,aim,lens) in enumerate(poses):
            f.advance(age+f.trip_at-(f.time+f.rest),display.c)
            phase,point,yaw,*_=journey(age)
            x,y,z=point
            if eye is None:
                if phase in ("ascent","descent"):
                    eye,aim=(x+.82,y+5.45,z+1.72),(x,y,z+1.25)
                else:
                    sign=-1 if phase=="market" else 1
                    eye,aim=(x+sign*2.2,y+sign*7.8,z+2.68),(x,y,z+1.25)
            eye,aim=project(*eye),project(*aim)
            q=(Vector(aim)-Vector(eye)).to_track_quat("-Z","Y")
            display.frame(0.,(eye,q,lens))
            assert not display.visitor.hide_render and f.train.id==source
            error=(display.visitor.location-Vector(project(*point))).length
            if phase in ("ascent","descent"):
                car=display.lifts[0 if phase=="ascent" else 1]
                error=max(error,(display.visitor.location-car.location).length)
            max_offset=max(max_offset,error)
            name=f"{phase}-{int(age)}"
            scene.render.filepath=str(folder/f"{i:02d}-{name}.png")
            bpy.ops.render.render(write_still=True,scene=scene.name)
            frames.append(dict(name=name,eye=eye,aim=aim,lens=lens))
        f.advance(4.,display.c)
        assert [step for step,_ in events]==list(RIDES),events
        review["max_offset_m"]=max_offset
        (folder/"passage.json").write_text(json.dumps(review,indent=2)+"\n")
        (folder/"poses.json").write_text(json.dumps(frames,indent=2)+"\n")
        assert max_offset<.002,review
        return review
    finally:
        display.close()
        scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples=saved
        if live:live.frame(0)


def energy(scene,label):
    import json
    from mathutils import Vector
    import numpy as np
    from synth_borg.runtime import Display
    from synth_borg import beacons
    from synth_borg.fabric import RADIUS
    from synth_borg.materials import LAMP
    from synth_borg.neighbourhood import network
    live=NS.get("synth_borg")
    display=Display(scene,seed=19)
    im=bpy.data.images["Borg.Beacons"]
    w,h=im.size
    pixels=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(pixels)
    source=beacons.collect(scene,LAMP,w,network(scene["atlas_width"]),limit=None)[:,:,:3]
    work=pixels.reshape(h,w,4).copy()
    folder=OUT/"flight"/label
    folder.mkdir(parents=True,exist_ok=True)
    poses=[]
    saved=scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples
    reference=hemispheres()
    lat,lon=(np.arange(h)+.5-h/2)*np.pi/h,(np.arange(w)+.5-w/2)*np.pi*2/w
    dist=RADIUS*np.arccos(np.cos(lat[:,None])*np.cos(lon)[None,:])
    signals=[]
    try:
        scene.render.resolution_percentage=75
        scene.eevee.taa_render_samples=5
        display.fabric.advance(4,display.c)
        for limit in (None,0,.006,.018,.052):
            work[:,:,:3]=source if limit is None else beacons.expose(source,limit) if limit else 0.
            im.pixels.foreach_set(work.ravel())
            im.update()
            bands=np.arange(0,8500,500)
            averages=np.histogram(dist,bands,weights=work[:,:,:3].mean(axis=2))[0]/np.histogram(dist,bands)[0]
            signals.append([limit,averages.round(5).tolist()])
            for j in (0,1,6):
                name,eye,target,lens=reference[j]
                pose=dict(name=name,eye=eye,aim=target,lens=lens)
                eye,aim=Vector(pose["eye"]),Vector(pose["aim"])
                q=(aim-eye).to_track_quat("-Z","Y")
                display.frame(0.,(tuple(eye),q,pose["lens"]))
                pose["name"]+="-"+str(limit).replace(".","")
                scene.render.filepath=str(folder/f"{len(poses):02d}-{pose['name']}.png")
                bpy.ops.render.render(write_still=True,scene=scene.name)
                poses.append(pose)
        (folder/"poses.json").write_text(json.dumps(poses,indent=2)+"\n")
        (folder/"levels.json").write_text(json.dumps(signals)+"\n")
        return signals
    finally:
        im.pixels.foreach_set(pixels)
        im.update()
        display.close()
        scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples=saved
        if live:live.frame(0)


def run(actions):
    sys.path[:0]=[str(ROOT/"blender/scenes"),str(ROOT/"blender")]
    result={}
    for action in actions:
        if action=="reopen" or action.startswith("load="):
            path=(ROOT/"studio/local/borg/authoring/synth_borg.blend" if action=="reopen"
                  else Path(action[5:]).resolve())
            if not path.is_file() or path.name!="synth_borg.blend":raise ValueError(path)
            cleanup()
            old=snapshot()
            if "borg_original" not in NS:NS["borg_original"]=bpy.context.window.scene
            with bpy.data.libraries.load(str(path),link=False) as (data,loaded):
                assert "SYNTH-BORG" in data.scenes and "Borg.start.py" in data.texts
                loaded.scenes=["SYNTH-BORG"]
                loaded.texts=["Borg.start.py"]
            NS["borg_owned"]={o.as_pointer() for k in KINDS for o in getattr(bpy.data,k)
                              if o.as_pointer() not in old and o.get("borg_review")}
            if action.startswith("load="):
                sys.path[:0]=[str(path.parent),str(path.parent.parent)]
            fresh=[o for o in bpy.data.images if o.as_pointer() not in old and o.name.startswith("Borg.")]
            result["external"]=[im.filepath for im in fresh if not im.packed_file and im.source!="GENERATED"]
            result["images"]=[(im.name,im.source,bool(im.packed_file),tuple(im.size)) for im in fresh]
            result["registered"]=loaded.texts[0].use_module
            result["loaded"]=len(loaded.scenes[0].objects)
            assert result["registered"] and len(fresh)>=5 and not result["external"],result
            assert loaded.scenes[0].camera.name=="Borg.On Air"
            assert result["loaded"]>=200
        if action in ("clean","build","quick"):
            cleanup()
            if action=="clean":continue
            if "borg_original" not in NS:NS["borg_original"]=bpy.context.window.scene
            old=snapshot()
            try:
                from synth_borg.build import make,loader
                scene=make(2048 if action=="quick" else 4096)
                loader()
                result["objects"]=len(scene.objects)
                result["faces"]=sum(len(ob.data.polygons) for ob in scene.objects if ob.type=="MESH")
            finally:
                owned=NS["borg_owned"]=set()
                for k in KINDS:
                    for o in getattr(bpy.data,k):
                        if o.as_pointer() not in old and not (k=="images" and o.type in ("RENDER_RESULT","COMPOSITING")):
                            o["borg_review"]=1
                            owned.add(o.as_pointer())
        if action=="clean":continue
        scene=bpy.data.scenes.get("SYNTH-BORG")
        if scene is None:raise RuntimeError("No city found")
        if action.startswith("facade="):
            result["facade"]=facade(scene,action.split("=",1)[1])
        if action.startswith(("study=","relight=")):
            result["samples"]=study(scene,action.split("=",1)[1],action.startswith("relight="))
        if action=="cover":
            from mathutils import Vector
            from mathutils.bvhtree import BVHTree
            from synth_borg.section import STREETS,street_point
            from synth_borg.fabric import project,CENTRE
            obj=scene.objects["Borg.Vaults"]
            tree=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())
            top=bottom=0
            for edge in STREETS:
                for offset in range(-115,120,10):
                    x,y=street_point(edge,offset)
                    low=Vector(project(x,y,1.7))
                    axis=(low-Vector(CENTRE)).normalized()
                    high=Vector(project(x,y,35))
                    bottom+=tree.ray_cast(low,axis,32)[0] is not None
                    top+=tree.ray_cast(high,-axis,32)[0] is not None
            n=len(STREETS)*24
            result["roof_hits"]=[bottom,top,n]
            assert min(bottom,top)>.7*n and max(bottom,top)<n and abs(top-bottom)<.003*n
        if action=="observer":
            from mathutils import Vector
            live=NS["synth_borg"]
            view=next(a.spaces.active for a in live.window.screen.areas if a.type=="VIEW_3D"
                      and a.spaces.active.camera==scene.camera)
            rv=view.region_3d
            if rv.view_perspective=="CAMERA" and not view.lock_camera:
                previous=(rv.view_location.copy(),rv.view_rotation.copy(),rv.view_distance,rv.view_camera_zoom)
                try:
                    rv.view_perspective="PERSP"
                    samples=[]
                    for point in ((-103.,-18.,6.),(16040.,0.,-16000.),(-103.,-18.,6.)):
                        eye=Vector(point)
                        front=Vector((.24,.93,-.2)).normalized()
                        rv.view_distance=32
                        rv.view_location=eye+front*32
                        rv.view_rotation=front.to_track_quat("-Z","Y")
                        rv.update()
                        observation=live.observer()
                        assert observation is not None
                        delta=(Vector(observation[0])-eye).length
                        live.frame(0,observation)
                        slots=[o.get("parcel") for o in live.neighbourhood.slots if not o.hide_viewport]
                        samples.append((delta,len(slots),tuple(sorted(slots))))
                    assert max(row[0] for row in samples)<.04 and samples[1][1]>0,samples
                    assert samples[0][2]==samples[-1][2],samples
                    result["observer"]=samples
                finally:
                    rv.view_location,rv.view_rotation,rv.view_distance,rv.view_camera_zoom=previous
                    rv.view_perspective="CAMERA"
                    rv.update()
                    live.frame(0)
            else:
                observed=live.observer()
                assert observed is not None and (Vector(observed[0])-scene.camera.location).length<.04
                result["observer"]=observed[0]
        if action.startswith("passage="):
            name=action.split("=",1)[1]
            if not name.isalnum():raise ValueError(name)
            result["passage"]=passage(scene,name)
        if action.startswith("exchange="):
            from runpy import run_path
            import json
            name=action.split("=",1)[1]
            if not name.isalnum():raise ValueError(name)
            report=run_path(str(ROOT/"blender/review/borg_sight.py"))["exchange"](scene)
            (OUT/(name+".json")).write_text(json.dumps(report,indent=2)+"\n")
            result["exchange"]=report["best"],report["seconds"]
        if action.startswith("paving="):
            from runpy import run_path
            from synth_borg.runtime import Display
            label=action.split("=",1)[1]
            if not label.isalnum():raise ValueError(label)
            display=Display(scene,seed=19)
            live=NS.get("synth_borg")
            try:
                result["paving"]=run_path(str(ROOT/"blender/review/borg_sight.py"))["paving"](scene,OUT/"flight"/label,display)
            finally:
                display.close()
                if live:live.frame(0.)
        if action.startswith("energy="):
            name=action.split("=",1)[1]
            if not name.isalnum():raise ValueError(name)
            result["photometry"]=energy(scene,name)
        if action=="beacons":
            from synth_borg.beacons import collect
            from synth_borg.materials import LAMP
            import numpy as np
            from synth_borg.neighbourhood import network
            lights=collect(scene,LAMP,2048,network(scene["atlas_width"]))[:,:,:3]
            result["lights"]=dict(means=lights.mean((0,1)).tolist(),lit=float((lights.max(2)>.08).mean()),
                                  peaks=np.percentile(lights,[50,90,95,99,99.9],axis=(0,1)).tolist())
        if action.startswith("highlights="):
            from runpy import run_path
            label=action.split("=",1)[1]
            if not label.isalnum():raise ValueError(label)
            result["glints"]=run_path(str(ROOT/"blender/review/borg_sight.py"))["highlights"](scene,OUT/"flight"/label)
        if action.startswith("flight="):
            result["views"]=flight(scene,action.split("=",1)[1])
        if action.startswith("descent="):
            from synth_borg.runtime import Display
            from synth_borg.fabric import unproject
            name=action.split("=",1)[1]
            if not name.isalnum():raise ValueError(name)
            folder=OUT/"surfaces"/name
            folder.mkdir(parents=True,exist_ok=True)
            live=NS.get("synth_borg")
            saved=scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples
            display=Display(scene,seed=19)
            shots=[]
            try:
                display.c.update(city_view=2,rain=.36)
                scene.render.resolution_percentage=50
                scene.eevee.taa_render_samples=4
                for i in range(30):
                    q=1-i/29
                    display.c["height"]=display.director.height=q
                    display.frame(0)
                    h=round(unproject(scene.camera.location)[2])
                    shots.append(h)
                    scene.render.filepath=str(folder/f"{i:02d}-{h}m.png")
                    bpy.ops.render.render(write_still=True,scene=scene.name)
                assert all(a>b for a,b in zip(shots,shots[1:])),shots
                result["altitudes"]=shots
            finally:
                display.close()
                scene.render.filepath,scene.render.resolution_percentage,scene.eevee.taa_render_samples=saved
                if live:live.frame(0)
        if action=="lens":
            from synth_borg.runtime import Display
            live=NS.get("synth_borg")
            display=Display(scene,seed=19)
            lens=[]
            try:
                for view in range(1,10):
                    display.c.update(city_view=view,rider=0)
                    display.fabric.flash=0.
                    display.frame(0)
                    position=scene.camera.location.copy()
                    angle=scene.camera.rotation_quaternion.copy()
                    mm=scene.camera.data.lens
                    display.fabric.signal()
                    display.frame(0)
                    lens.append((view,round(mm,5),round(scene.camera.data.lens,5)))
                    assert (scene.camera.location-position).length<.0001
                    assert abs(angle.dot(scene.camera.rotation_quaternion))>.99999
                result.update(lenses=lens,max_zoom=max(abs(1-b/a) for _,a,b in lens))
                assert result["max_zoom"]==0,lens
            finally:
                display.close()
                if live:live.frame(0)
        if action=="board":
            import itertools
            import json
            from math import dist
            from synth_borg.runtime import Display
            from synth_borg.fabric import EXCHANGE
            live=NS.get("synth_borg")
            display=Display(scene,seed=19)
            f=display.fabric
            display.c.update(city_view=6,rain=.55)
            saved=scene.render.filepath
            folder=OUT/"surfaces/boarding"
            folder.mkdir(parents=True,exist_ok=True)
            try:
                while EXCHANGE not in f.last_arrival and f.time<120:f.advance(1/30,display.c)
                assert EXCHANGE in f.last_arrival
                past={}
                fastest=0.
                minimum=100.
                seats=[]
                for step in range(305):
                    f.advance(1/30,display.c)
                    display.boarding()
                    display.promenade()
                    positions={i:tuple(o.location) for i,o in enumerate(display.people) if not o.hide_render}
                    if not display.visitor.hide_render:
                        minimum=min([minimum]+[dist(p,display.visitor.location) for p in positions.values()])
                    for i,p in positions.items():
                        if i in past:fastest=max(fastest,dist(p,past[i])*30)
                    for a,b in itertools.combinations(positions.values(),2):minimum=min(minimum,dist(a,b))
                    past=positions
                    if step%19==0:
                        display.frame(0)
                        scene.render.filepath=str(folder/f"{step:03d}-boarding.png")
                        bpy.ops.render.render(write_still=True,scene=scene.name)
                        seats.append(len(positions))
                result.update(fastest_mps=fastest,min_spacing_m=minimum,queue=seats)
                (folder/"walk.json").write_text(json.dumps(result))
                assert seats[0]==7 and seats[-1]==0 and minimum>.48 and fastest<1.85, result
            finally:
                scene.render.filepath=saved
                display.close()
                if live:live.frame(0)
        if action=="charge":
            from synth_borg.runtime import Display
            live=NS.get("synth_borg")
            folder=OUT/"surfaces/charge"
            folder.mkdir(parents=True,exist_ok=True)
            saved=scene.render.filepath
            display=Display(scene,seed=19)
            try:
                f=display.fabric
                display.c.update(city_view=4,rider=0)
                f.advance(7,display.c)
                f.traffic.advance=lambda dt: None
                f.traction.fill(0)
                f.drive.fill(0)
                f.heat.fill(0)
                f.next_pulse=f.time+10
                display.frame(0)
                pulse=[]
                for i,step in enumerate((0,.2,1.45)):
                    if i==1:f.signal(circuit=3,rider=0)
                    f.advance(step,display.c)
                    display.frame(0)
                    display.streaks["rain"].hide_render=True
                    pulse.append([round(float(f.drive[0]),3),round(float(f.heat[0]),3),scene.camera.data.lens])
                    scene.render.filepath=str(folder/f"charge-{i}.png")
                    bpy.ops.render.render(write_still=True,scene=scene.name)
                assert pulse[0][2]==pulse[1][2]==pulse[2][2] and pulse[2][1]>pulse[2][0]
                lit=[i for i,obj in enumerate(display.fleet) if obj.color[1]<.999]
                assert lit==[0],(lit,pulse)
                result["charge"]=pulse
            finally:
                scene.render.filepath=saved
                display.close()
                if live:live.frame(0)
        if action=="fixtures":
            from synth_borg.runtime import Display
            live=NS.get("synth_borg")
            display=Display(scene,seed=19)
            try:
                display.c.update(city_view=4,rider=0)
                display.fabric.advance(7,display.c)
                display.frame(0)
                left,right=display.beams[0][:2]
                car=display.fleet[0]
                def offset():
                    return car.matrix_world.inverted()@left.location
                origin=left.location.copy()
                relative=offset()
                first=scene.objects["Borg.Canopy 126"].data.energy
                display.fabric.signal((1,0),circuit=0)
                for _ in range(6):display.frame(1/30)
                attached=(relative-offset()).length
                from mathutils import Vector
                for mesh in display.meshes.values():
                    assert any(p.use_smooth for p in mesh.polygons)
                    assert all(name+"_"+side in mesh for name in ("headlamp","tail") for side in ("left","right"))
                mount=(offset()-Vector(car.data["headlamp_left"])-Vector((0,.078,0))).length
                assert mount<.002,mount
                result.update(mount_error_m=mount,library=len(display.meshes))
                travel=(origin-left.location).length
                peak=scene.objects["Borg.Canopy 126"].data.energy
                result.update(travel_m=travel,offset_error_m=attached,spot_watts=left.data.energy,
                              signal_watts=[first,peak],shadows=scene.eevee.use_shadows,
                              rays=scene.eevee.use_raytracing,lamps=sum(o.type=="LIGHT" for o in scene.objects))
                assert travel>.1 and attached<.002 and left.data.energy>0 and right.data.energy>0
                assert peak>first and result["shadows"] and result["rays"]
            finally:
                display.close()
                if live:live.frame(0)
        if action in ("stats","trim","low","shade","high","time","output"):
            live=NS["synth_borg"]
            view=next(a for a in live.window.screen.areas if a.type=="VIEW_3D")
            screen=view.spaces.active
            if action=="trim":
                scene.render.use_border=True
                scene.render.border_min_x=scene.render.border_min_y=0
                scene.render.border_max_x=scene.render.border_max_y=1
            if action=="low":screen.region_3d.view_camera_zoom=-16
            if action=="high":screen.region_3d.view_camera_zoom=12
            if action=="shade":screen.shading.use_compositor="DISABLED"
            if action=="output":
                live.window.screen.show_statusbar=False
                screen.region_3d.view_camera_zoom=12
                screen.shading.use_compositor="CAMERA"
            if action=="time":
                import time
                start=time.perf_counter()
                for _ in range(20):live.frame(1/30)
                result["update_ms"]=(time.perf_counter()-start)*50
            result.update(area=(view.width,view.height),camera=NS["syphon_out"].rect,
                          frame=NS["syphon_out"].frames,border=scene.render.use_border,
                          shading=screen.shading.use_compositor)
        if action.startswith("still"):
            from synth_borg.runtime import Display
            display=Display(scene,seed=19)
            scene.render.resolution_percentage=50
            scene.eevee.taa_render_samples=3
            for view in action.split(":")[1:]:
                display.c["city_view"]=int(view)
                display.frame(.08)
                scene.render.filepath=str(OUT/f"view-{view}.png")
                bpy.ops.render.render(write_still=True,scene=scene.name)
                result[view]=scene.render.filepath
            scene.render.resolution_percentage=100
            scene.eevee.taa_render_samples=8
            display.close()
        if action in ("live","show"):
            from synth_borg.runtime import start
            bpy.context.window.scene=scene
            if action=="live":start(scene,19472,19473,"BORG_TEST")
            else:
                active=start(scene)
                active.server.c.update(NS.pop("borg_controls",{}))
        if action=="save":
            out=ROOT/"studio/local/borg/authoring/synth_borg.blend"
            out.parent.mkdir(parents=True,exist_ok=True)
            bpy.data.libraries.write(str(out),{scene,bpy.data.texts["Borg.start.py"]},fake_user=True,compress=True)
            result["out"]=str(out)
    return result
