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


def flight(folder):
    poses=json.loads((folder/"poses.json").read_text())
    paths=sorted(folder.glob("[0-9][0-9]-*.png"))
    assert len(poses)==len(paths)<=36
    seen={}
    rows=[]
    for pose,path in zip(poses,paths,strict=True):
        with Image.open(path) as pic:rgb=np.asarray(pic.convert("RGB"),np.float32)
        key=(*pose["eye"],*pose["aim"],pose["lens"])
        repeat=None
        if key in seen:
            with Image.open(seen[key]) as pic:prior=np.asarray(pic.convert("RGB"),np.float32)
            repeat=round(float(np.abs(rgb-prior).mean()),5)
        seen[key]=path
        y=rgb@np.array((.2126,.7152,.0722),np.float32)
        gradients=np.hypot(np.diff(y,axis=0)[:,:-1],np.diff(y,axis=1)[:-1])
        h,w=y.shape
        neutral=rgb[:h//10*10,:w//10*10].reshape(h//10,10,w//10,10,3).mean(axis=(1,3)).min(axis=2)
        row=dict(view=pose["name"],bright=int((neutral>112).sum()),mean=round(float(y.mean()),2),
                 dark=round(float((y<12).mean()),3),edges=round(float((gradients>14).mean()),4),
                 repeat_mae=repeat)
        if pose["name"].startswith("orbit-"):
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
            from synth_borg.globe import RADIUS,CENTRE
            distance=np.linalg.norm(np.asarray(pose["eye"])-CENTRE)
            yy,xx=np.ogrid[:h,:w]
            radius=np.hypot(yy+.5-h*.5,xx+.5-w*.5)
            altitude=distance*radius/np.hypot(radius,w*pose["lens"]/36.)-RADIUS
            bins=np.arange(-1600.,4701.,100.)
            blue=rgb[:,:,2]-.5*(rgb[:,:,0]+rgb[:,:,1])
            profile=np.histogram(altitude,bins,weights=blue)[0]/np.maximum(1,np.histogram(altitude,bins)[0])
            row["blue_peak_m"]=int(bins[profile.argmax()]+50)
            row["blue_strength"]=round(float(profile.max()),2)
            if pose["name"].startswith("orbit-zenith"):
                sphere=RADIUS+2240
                arc=np.arange(0,8500,500)/RADIUS
                bounds=w*pose["lens"]/36.*(sphere*np.sin(arc))/(distance-sphere*np.cos(arc))
                levels=np.histogram(radius,bounds,weights=y)[0]/np.histogram(radius,bounds)[0]
                row["centre_luma"]=levels.round(1).tolist()
                row["join_delta"]=round(float(np.abs(np.diff(levels[5:13])).max()),2)
        rows.append(row)
        print(*row.values())
    (folder/"readings.json").write_text(json.dumps(rows,indent=2)+"\n")


def surfaces(folder):
    paths=sorted(folder.glob("[0-9][0-9]-*.png"))
    assert len(paths)==11
    review(paths,folder/"views.jpg")
    sheet=Image.new("RGB",(3*484,6*274),"#202127")
    metrics={}
    for group,top in enumerate((600,352,535)):
        frames=[]
        for j,path in enumerate(paths[group*3:group*3+3]):
            with Image.open(path) as pic:
                frame=np.array(pic.convert("RGB"),dtype=float)
            assert frame.shape==(1080,1920,3)
            frames.append(frame[top:top+540])
            for k,(x,y) in enumerate(((720,top),(1100,top+155))):
                tile=frame[y:y+270,x:x+480]
                sheet.paste(Image.fromarray(tile.astype(np.uint8)),(j*484+2,(group*2+k)*274+2))
        delta=np.abs(frames[0]-frames[2])
        metrics[paths[group*3].name.split("-")[1]]=dict(change=round(float(delta.mean()),2),
            changed=round(float((delta.max(axis=2)>10).mean()),4),p99=round(float(np.percentile(delta,99)),1))
    if (folder/"platform-unlit.png").exists():
        comparison=[]
        for path in paths[1:9:3]:
            name=path.name.split("-")[1]
            with Image.open(path) as pic:base=np.asarray(pic.convert("RGB"),np.float32)
            comparison.append(path)
            for mode in ("unlit","unshadowed","untraced"):
                other=folder/f"{name}-{mode}.png"
                with Image.open(other) as pic:diff=np.asarray(pic.convert("RGB"),np.float32)-base
                metrics[name][mode]=round(float(np.mean(np.abs(diff))),3)
                metrics[name][mode+"_pixels"]=int((np.max(np.abs(diff),axis=2)>8).sum())
                comparison.append(other)
        review(comparison,folder/"isolation.jpg",columns=4)
    sheet.save(folder/"details.jpg",quality=97)
    print(json.dumps(metrics))
    (folder/"response.json").write_text(json.dumps(metrics,indent=2)+"\n")


if __name__=="__main__":
    if sys.argv[1]=="--maps":
        from hashlib import sha256
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
        from synth_borg.surface import finishes,windows,lens
        wall=windows()
        luminous=wall[:,:,:2].max(axis=2)>0
        pane=wall[:,:,2]<.11
        assert not np.any(luminous&~pane) and np.any(pane&~luminous)
        cover=lens()
        assert not np.any((cover[:,:,0]>0)&(cover[:,:,1]==0))
        print("Facade",np.sum(luminous),"lit pixels inside",np.sum(pane),"glass pixels")
        hashes={}
        for key,pixels in finishes():
            assert pixels.shape==(1536,1536,4) and 0<=pixels.min()<pixels.max()<=1
            spread=pixels[:,:,:3].std((0,1))
            assert np.min(spread)>.025
            hashes[key]=sha256(pixels).hexdigest()
            print(key,pixels.shape,spread.round(3),hashes[key][:12])
        assert len(set(hashes.values()))==4
        assert hashes=={key:sha256(pixels).hexdigest() for key,pixels in finishes()}
    elif sys.argv[1]=="--flight":flight(Path(sys.argv[2]))
    elif sys.argv[1]=="--centres":
        folder=Path(sys.argv[2])
        paths=sorted(folder.glob("[0-9]*.png"))
        assert 0<len(paths)<=36
        sheet=Image.new("RGB",(484*3,274*((len(paths)+2)//3)),"#202127")
        for i,path in enumerate(paths):
            with Image.open(path) as pic:
                x,y=pic.width//2,pic.height//2
                sheet.paste(pic.crop((x-240,y-135,x+240,y+135)),(2+484*(i%3),2+274*(i//3)))
        sheet.save(folder/"centres.jpg",quality=97)
    elif sys.argv[1]=="--study":surfaces(Path(sys.argv[2]))
    else:review([Path(p) for p in sys.argv[2:]],sys.argv[1])
