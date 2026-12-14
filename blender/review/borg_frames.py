"""Measure frames and make 480-pixel review sheets for SYNTH-BORG."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image,ImageOps


def review(paths,target,columns=3):
    sheet=Image.new("RGB",(columns*484,274*((len(paths)+columns-1)//columns)),"#202127")
    stats=[]
    for i,path in enumerate(paths):
        with Image.open(path) as pic:
            pic=pic.convert("RGB")
            sheet.paste(ImageOps.contain(pic,(480,270)),(484*(i%columns)+2,274*(i//columns)+2))
            image=np.asarray(pic,dtype=float)
            luma=image@np.array([.2126,.7152,.0722])
            hue,sat,value=pic.convert("HSV").split()
            mask=(np.asarray(sat)>80)&(np.asarray(value)>55)
            sectors=((np.asarray(hue,dtype=int)*12+128)//256)%12
            colours=np.bincount(sectors[mask],minlength=12)
            item=dict(name=path.name,size=pic.size,mean=round(luma.mean(),2),sd=round(luma.std(),2),
                      black=round((luma<12).mean(),3),white=round((luma>244).mean(),4),
                      rgb=np.round(image.mean(axis=(0,1)),1).tolist(),hues=colours.tolist())
            stats.append(item)
            print(path.name,*list(item.values())[2:])
    target=Path(target)
    target.with_suffix(".json").write_text(json.dumps(stats,indent=2)+"\n")
    sheet.save(target,quality=96)


if __name__=="__main__":
    review([Path(p) for p in sys.argv[2:]],sys.argv[1])
