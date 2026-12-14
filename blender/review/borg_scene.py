"""Authoring operations executed by Blender Lab MCP on the Blender main thread."""
import bpy
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"studio/local/synth-borg"
NS=bpy.app.driver_namespace
KINDS=("scenes","worlds","materials","meshes","objects","collections","images","texts","cameras","node_groups")


def snapshot():
    return {o.as_pointer() for k in KINDS for o in getattr(bpy.data,k)}


def cleanup():
    live=NS.get("synth_borg")
    if live:
        live.close()
        NS.pop("synth_borg",None)
        sender=NS.pop("syphon_out",None)
        if sender:sender.close()
    original=NS.get("borg_original")
    if original is not None and bpy.context.window.scene.get("borg"):
        bpy.context.window.scene=original
    owned=NS.pop("borg_owned",set())
    items=[o for k in KINDS for o in getattr(bpy.data,k) if o.as_pointer() in owned and o.get("borg_review")]
    if items:bpy.data.batch_remove(ids=items)
    for k in list(sys.modules):
        if k=="synth_borg" or k.startswith("synth_borg."):sys.modules.pop(k)


def run(actions):
    sys.path[:0]=[str(ROOT/"blender/scenes"),str(ROOT/"blender")]
    result={}
    for action in actions:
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
        if action=="live":
            from synth_borg.runtime import start
            bpy.context.window.scene=scene
            start(scene,19472,19473,"BORG_TEST")
        if action=="save":
            out=ROOT/"studio/local/borg/authoring/synth_borg.blend"
            out.parent.mkdir(parents=True,exist_ok=True)
            bpy.data.libraries.write(str(out),{scene,bpy.data.texts["Borg.start.py"]},fake_user=True,compress=True)
            result["out"]=str(out)
    return result
