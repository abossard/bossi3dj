"""Check the same city section used by traffic, the camera and upper structures."""
import json
from math import isfinite
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
from synth_borg.architecture import districts
from synth_borg.section import STREETS, BLOCK, clear, overhead, spans, street_point, towers, vaults, vents
from synth_borg.traffic import LANES, make_stops


def check():
    cores=towers()
    levels=[c.top for c in cores.values()]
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
    print(json.dumps(dict(vents=sum(map(len,vents().values())),cores=len(cores),over_km=sum(h>=1000 for h in levels),
                          height=max(levels),spans=len(spans()),roads=len(STREETS),samples=len(cover),
                          cover=round(sum(cover)/len(cover),4),stops=len(stops),
                          highest_stop_m=max(s.h for s in stops.values()),base_lots=len(lots),
                          raised_lots=sum(lot["position"][2]>freight for lot in lots),
                          covered_above_freight=sum(high),above_freight_ratio=round(sum(high)/len(high),4))))


if __name__=="__main__":
    check()
