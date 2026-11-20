"""Bake the raytraced Fold studio shader as a layered colour/depth representation.

From the bossi3dj checkout:
    .venv/bin/python tools/orchard_fold_bake.py --source magic/showcase/edition3/shaders/Fold.fs --output /tmp/fold-stage

Each 1920 × 1080 colour tile contains the original four-shadow-ray lighting.
Transparent texels hold black. The separate RGB depth atlas stores three layers per tile.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image

for base in (Path.cwd(), *Path(__file__).resolve().parents):
    if (base / "tools/orchard_art_review.py").is_file():
        sys.path.insert(0, str(base / "tools"))
        break
from orchard_art_review import HEADER, OffscreenRenderer, controls


LAYERS = 16
SIZE = (1920, 1080)
OVERSCAN = 1.125
REFERENCE_TIME = 6.22
REFERENCE_Z = -2.64248238
NEAR, FAR = 1.48, 17.22


def slice_edge(index):
    inverse_depth = (1-index/LAYERS)/NEAR + (index/LAYERS)/FAR
    return REFERENCE_Z + 1/inverse_depth


def for_slices(source):
    header = HEADER.match(source)
    meta = json.loads(header[1])
    for name in ("layerNear", "layerFar"):
        meta["INPUTS"].append(dict(NAME=name, TYPE="float", DEFAULT=0))
    shader = source[header.end():]
    edits = [
        ("vec3 rd=normalize(forward*",f"s*={OVERSCAN};\n    vec3 rd=normalize(forward*"),
        ("Fibre hit=trace(eye,rd,21.0,-10.0);", """float start=max(0.0,(layerNear-eye.z)/rd.z);
    float end=(layerFar-eye.z)/rd.z;
    Fibre hit=trace(eye+rd*start,rd,max(0.0,end-start),-10.0);
    hit.t+=start;"""),
        ("if(hit.id<0.0){gl_FragColor=vec4(fog,1.0);return;}",
         "if(hit.id<0.0){gl_FragColor=vec4(0.0);return;}"),
        ("vec4(clamp(fog+light*fade,0.0,1.0),1.0)",
         "vec4(clamp(fog+light*fade,0.0,1.0),(1.0+254.0*clamp((p.z-layerNear)/(layerFar-layerNear),0.0,1.0))/255.0)"),
    ]
    for old,new in edits:
        if shader.count(old) != 1:
            raise ValueError(f"Studio shader changed at expected expression: {old}")
        shader=shader.replace(old,new)
    return "/*"+json.dumps(meta)+"*/\n"+shader,meta


def bake(source, output):
    output.mkdir(parents=True, exist_ok=True)
    w,h=SIZE
    source_text=source.read_text()
    hacked, metadata=for_slices(source_text)
    with tempfile.TemporaryDirectory(prefix="fold-stage-bake-") as tmp:
        folder=Path(tmp)
        variant=folder/"Slices.fs"
        variant.write_text(hacked)
        for image in metadata["IMPORTED"].values():
            name=image["PATH"]
            (folder/name).symlink_to((source.parent/name).resolve())
        keys=[dict(controls(REFERENCE_TIME,0),layerNear=slice_edge(i),layerFar=slice_edge(i+1)) for i in range(LAYERS)]
        raw=folder/"layers.rgba"
        with OffscreenRenderer(accelerated=True) as gpu, raw.open("wb") as stream:
            gpu.write_rgba(variant,keys,size=SIZE,output=stream)
            driver=gpu.renderer_name
        if raw.stat().st_size!=w*h*4*LAYERS:
            raise RuntimeError("Incomplete layer capture")
        rgba=np.memmap(raw,mode="r",dtype=np.uint8,shape=(LAYERS,h,w,4))
        colour=np.zeros((4*h,4*w,4),np.uint8)
        depth=np.zeros((2*h,3*w,3),np.uint8)
        occupied=[]
        for i,layer in enumerate(rgba):
            # OpenGL row zero is the bottom. PNG row zero is the top.
            tile=colour[(i//4)*h:(i//4+1)*h,(i%4)*w:(i%4+1)*w]
            tile[:]=layer
            tile[:,:,3]=np.where(layer[:,:,3]>0,255,0)
            d=i//3
            packed=depth[(d//3)*h:(d//3+1)*h,(d%3)*w:(d%3+1)*w]
            packed[:,:,i%3]=layer[:,:,3]
            occupied.append(round(float(np.mean(layer[:,:,3]>0)),6))
        for name,data in (("FoldLight.png",colour),("FoldDepth.png",depth)):
            Image.fromarray(data[::-1]).save(output/name,compress_level=6)
        digest=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        report=dict(source_sha256=digest(source),
                    geometry_sha256={k:digest(source.parent/v["PATH"]) for k,v in metadata["IMPORTED"].items()},
                    colour_sha256=digest(output/"FoldLight.png"),depth_sha256=digest(output/"FoldDepth.png"),
                    renderer=driver,size=SIZE,layers=LAYERS,overscan=OVERSCAN,
                    camera_time=REFERENCE_TIME,depth_edges=[round(slice_edge(i),7) for i in range(LAYERS+1)],
                    coverage_fractions=occupied)
        (output/"FoldStageLayout.json").write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,indent=2),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    bake(args.source,args.output)
