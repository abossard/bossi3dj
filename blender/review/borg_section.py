"""Check the same city section used by traffic, the camera and upper structures."""
import json
from math import isfinite
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
from synth_borg import globe, strata
from synth_borg.relief import sites
from synth_borg.architecture import districts
from synth_borg.section import STREETS, BLOCK, clear, overhead, spans, street_point, towers, vaults, vents
from synth_borg.traffic import LANES, make_stops


def check():
    faces=[]
    boundaries={}
    streets=[]
    for face in range(6):
        v=globe._face_corners(face)
        for edge in (v[0],v[-1],v[:,0],v[:,-1]):
            levels,use,age=strata.history(edge)
            for point,state in zip(edge,zip(levels,use,age,*strata.surface(edge))):
                assert boundaries.setdefault(tuple(point),state)==state
        mid=globe._unit((v[:-1,:-1]+v[1:,1:])*.5)
        levels,use,age=strata.history(mid)
        grade,margin,prominence=strata.surface(mid)
        assert grade.min()>max(strata.HEIGHTS) and margin.min()<0<margin.max()
        assert 0<=prominence.min()<prominence.max()<=1
        streets.append((round(float(grade.min()),1),round(float(grade.max()),1),float((margin<0).mean())))
        faces.append(np.bincount(levels.ravel()).tolist())
        assert set(np.unique(levels))==set(range(len(strata.HEIGHTS)+1))
        assert set(np.unique(use))=={0,1,2} and age.min()>=0 and age.max()<=1
    assert len(boundaries)==12*(globe.CELLS-1)+8
    cores=towers()
    levels=[c.top for c in cores.values()]
    widths=[]
    heights=[]
    for (i,j),body in cores.items():
        grade=sites()[i,j].pad.top
        assert body.bottom<grade<body.top
        exposed=body.top-grade
        if exposed>5:
            heights.append(exposed)
            widths.append(exposed/min(body.width,body.depth))
    assert max(heights)<1000 and np.median(widths)<3 and max(widths)<8
    print(json.dumps(dict(visible=len(heights),exposed_km=sum(h>=1000 for h in heights),
                     rise_m=np.percentile(heights,[50,90,95,100]).round(2).tolist(),
                     aspect=np.percentile(widths,[50,90,95,100]).round(2).tolist())))
    assert max(levels)>3000 and min(levels)>0
    assert len(vaults())==len(STREETS)
    for bridge in spans():
        h=(bridge.top+bridge.bottom)*.5
        for side in (-1,1):
            x=bridge.x+side*(bridge.width*.5 if bridge.width>bridge.depth else 0)
            y=bridge.y+side*(bridge.depth*.5 if bridge.depth>bridge.width else 0)
            assert any(c.covers(x,y) and c.top>h for c in cores.values()),bridge.id
    cover=[]
    high=[]
    freight=LANES["freight"].altitude+LANES["freight"].height*.5
    for edge in STREETS:
        x,y=street_point(edge)
        lid=vaults()[edge]
        assert not clear((x,y,1),(x,y,lid.top+1))
        for start in (-1,1):
            for name,lane in LANES.items():
                a=street_point(edge,-BLOCK/2,start*lane.offset)
                b=street_point(edge,BLOCK/2,start*lane.offset)
                for dz in (-lane.height/2,lane.height/2):
                    assert clear((*a,lane.altitude+dz),(*b,lane.altitude+dz)),(edge,name,dz)
        for sample in range(-118,120,4):
            x,y=street_point(edge,sample)
            cover.append(isfinite(overhead(x,y,1.7)))
            high.append(isfinite(overhead(x,y,freight)))
    for edge,pair in vents().items():
        for x,y,z in pair:
            assert overhead(x,y,z)==vaults()[edge].bottom
    stops=make_stops()
    lots=list(districts())
    for s in stops.values():
        assert clear((s.x,s.y,s.h-1),(s.x,s.y,s.h+1)),s.id
    assert .7<sum(cover)/len(cover)<1
    print(json.dumps(dict(layers=faces,surface=streets,shared_edges=len(boundaries),vents=sum(map(len,vents().values())),cores=len(cores),over_km=sum(h>=1000 for h in levels),
                          height=max(levels),spans=len(spans()),roads=len(STREETS),samples=len(cover),
                          cover=round(sum(cover)/len(cover),4),stops=len(stops),
                          highest_stop_m=max(s.h for s in stops.values()),base_lots=len(lots),
                          raised_lots=sum(lot["position"][2]>freight for lot in lots),
                          covered_above_freight=sum(high),above_freight_ratio=round(sum(high)/len(high),4))))


if __name__=="__main__":
    check()
