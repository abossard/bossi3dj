"""Read the live Blender scene through the local Blender Lab MCP server."""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def inspect():
    server=StdioServerParameters(command=sys.executable,args=["-I","-m","blmcp"])
    async with stdio_client(server) as (read,write):
        async with ClientSession(read,write) as session:
            info=await session.initialize()
            tools=await session.list_tools()
            print(info.serverInfo.name,len(tools.tools),"tools")
            result=await session.call_tool("execute_blender_code",{"code":"""
import bpy
s=bpy.context.scene
result=dict(version=bpy.app.version_string, name=s.name, engine=s.render.engine,
    dirty=bpy.data.is_dirty, saved=bpy.data.is_saved, objects=len(s.objects),
    camera=s.camera.name if s.camera else None, frames=getattr(bpy.app.driver_namespace.get('syphon_out'),'frames',None))
"""})
            if result.isError:
                raise RuntimeError(result.content[0].text)
            print(json.dumps(result.structuredContent or result.content[0].text))


if __name__=="__main__":
    asyncio.run(inspect())
