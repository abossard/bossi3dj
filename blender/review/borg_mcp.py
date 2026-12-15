"""Inspect or build the city in the current Blender without replacing its file."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"studio/local/synth-borg"
INFO="""import bpy
s=bpy.context.scene
result=dict(version=bpy.app.version_string, name=s.name, engine=s.render.engine,
    dirty=bpy.data.is_dirty, saved=bpy.data.is_saved, objects=len(s.objects),
    camera=s.camera.name if s.camera else None, frames=getattr(bpy.app.driver_namespace.get('syphon_out'),'frames',None))
"""


async def inspect(action):
    code=INFO
    authoring=action[:3]==["build","save","reopen"]
    if authoring:
        sys.path.insert(0,str(ROOT))
        from studio.projects import PROJECTS, digest, save, sha, snapshot
        rows,missing=snapshot(PROJECTS["borg"])
        if missing:raise FileNotFoundError(missing)
    done=OUT/"mcp-result.json"
    if action:
        lock=subprocess.check_output([sys.executable,ROOT/"tools/blender_lock.py","hook"],
                input=json.dumps({"session_id":"bossi3dj-synth-borg"}).encode())
        if lock:raise RuntimeError(json.loads(lock)["hookSpecificOutput"]["permissionDecisionReason"])
        OUT.mkdir(exist_ok=True,parents=True)
        done.unlink(missing_ok=True)
        script=ROOT/"blender/review/borg_scene.py"
        code=f"""import bpy
def execute():
    import json,traceback
    from pathlib import Path
    target=Path({str(done)!r})
    source=Path({str(script)!r})
    try:
        env={{"__file__":str(source),"__name__":"borg_scene"}}
        exec(compile(source.read_text(),str(source),"exec"),env)
        result=env["run"]({action!r})
    except Exception:
        result={{"error":traceback.format_exc()}}
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,default=str))
    tmp.replace(target)
    return None
bpy.app.timers.register(execute,first_interval=.08)
result={{"scheduled":True}}
"""
    server=StdioServerParameters(command=sys.executable,args=["-I","-m","blmcp"])
    async with stdio_client(server) as (read,write):
        async with ClientSession(read,write) as session:
            info=await session.initialize()
            tools=await session.list_tools()
            print(info.serverInfo.name,len(tools.tools),"tools")
            result=await session.call_tool("execute_blender_code",{"code":code})
            if result.isError:raise RuntimeError(result.content[0].text)
            reply=result.structuredContent or json.loads(result.content[0].text)
            print(json.dumps(reply),flush=True)
            if reply.get("status")!="ok":raise RuntimeError(reply)
    if action:
        end=time.monotonic()+300
        while not done.exists():
            if time.monotonic()>end:raise TimeoutError("Blender did not finish the requested operation.")
            await asyncio.sleep(.25)
        data=json.loads(done.read_text())
        if "error" in data:raise RuntimeError(data["error"])
        if authoring:
            out=ROOT/"studio/local/borg/authoring/synth_borg.blend"
            if (data.get("out")!=str(out) or not data.get("registered") or data["loaded"]!=data["objects"]
                or data["external"] or any(not packed and kind!="GENERATED" for _,kind,packed,_ in data["images"])):
                raise RuntimeError("The reopened city has missing or external data.")
            if snapshot(PROJECTS["borg"])!=(rows,[]):raise RuntimeError("The source changed during the build.")
            save(out.parent/"scene.json",dict(inputs=digest(rows),sha256=sha(out),external=[]))
        print(json.dumps(data))


if __name__=="__main__":
    asyncio.run(inspect(sys.argv[1:]))
