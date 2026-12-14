import {
  abs, asin, clamp, cos, cross, exp, float, floor, length, max, mix, normalize, pow, sin,
  smoothstep, sqrt, step, vec3
} from "three/tsl";

const TAU=Math.PI*2;
const rotateX=(p,a)=>vec3(p.x,p.y.mul(cos(a)).sub(p.z.mul(sin(a))),p.y.mul(sin(a)).add(p.z.mul(cos(a))));
const rotateZ=(p,a)=>vec3(p.x.mul(cos(a)).sub(p.y.mul(sin(a))),p.x.mul(sin(a)).add(p.y.mul(cos(a))),p.z);

export function armillary(u,a,b,c){
  const id=floor(a.y.mul(5)).toVar();
  const lane=id.sub(2);
  const track=a.y.mul(5).sub(id).sub(.5);
  const size=id.mul(.259).add(1.296);
  const spin=u.phase.mul(mix(2,1,step(2,id))).mul(mix(1,-1,step(2.5,id)));
  const turn=a.x.mul(TAU).add(spin).add(lane.mul(u.wind)).add(u.open.mul(lane).mul(.94));
  const release=u.flare.mul(sin(turn.mul(3).add(id)).mul(.5).add(.5));
  const stray=pow(c.z,9);
  const chunk=sin(turn.mul(4).sub(u.phase.mul(2)).add(lane)).mul(.5).add(.5);
  const jitter=b.x.mul(.023).add(track.mul(.094)).add(sin(track.mul(32)).mul(.013));
  const drift=c.y.mul(stray).mul(release.mul(.392).add(.126));
  const r=size.add(jitter).add(drift).add(u.build.mul(track).mul(.135))
    .add(u.open.mul(id.mul(.036).add(.024))).add(release.mul(stray).mul(.357)).add(u.bass.mul(.041));
  const z=b.y.mul(.012).add(b.z.mul(stray).mul(u.open.mul(.231).add(.032)));
  const p=vec3(cos(turn).mul(r),sin(turn).mul(r),z);
  const inclination=float(1.273).add(lane.mul(.091)).add(u.build.mul(.19)).sub(u.open.mul(.61))
    .add(lane.mul(u.open).mul(.171)).add(sin(u.phase.add(id)).mul(.091));
  const pitch=lane.mul(.248).mul(float(1).sub(u.build.mul(.943))).add(.218)
    .add(u.open.mul(lane).mul(.533)).add(u.precession.mul(.324));
  const position=rotateZ(rotateX(p,inclination),pitch);
  const near=smoothstep(-.264,1.482,position.z);
  const fragment=sin(turn.mul(3).add(lane).sub(u.phase)).mul(.5).add(.5);
  const density=near.mul(.923).add(fragment.mul(.592)).add(.161);
  const crest=smoothstep(1.298,1.813,position.z).mul(chunk);
  const gain=chunk.mul(.617).add(.32).add(release.mul(.675)).mul(density);
  return {position,gain,heat:track.add(.273).add(near.mul(.491)),emission:crest.mul(.428)};
}

export function magnetar(u,a,b,c){
  const side=mix(-1,1,step(.5,a.y));
  const arc=floor(c.x.mul(14));
  const pole=step(.748,a.z);
  const spread=u.open.mul(.759).add(.31).mul(float(1).sub(u.build.mul(.558)));
  const L=float(1.761).add(arc.mul(.08)).add(c.y.mul(.108)).add(b.x.mul(.032)).add(sin(arc.mul(4)).mul(.064))
    .add(u.open.mul(.746)).sub(u.build.mul(.411)).add(u.bass.mul(.068));
  const start=asin(sqrt(float(1.024).div(L)));
  const travel=a.x.mul(TAU).add(u.phase.mul(2)).add(u.wind).add(arc.mul(.16)).add(u.open.mul(2.082));
  const stage=sin(travel).mul(.499).add(.5);
  const angle=mix(start,float(Math.PI).sub(start),stage);
  const dipole=L.mul(pow(sin(angle),2));
  const az=arc.sub(6.5).mul(.138).add(.168).add(cos(arc.mul(7.47)).mul(.148)).mul(spread)
    .add(sin(u.phase.mul(2).add(arc.mul(.328))).mul(.218))
    .add(cos(angle).mul(.783)).add(u.precession.mul(.393)).add(b.z.mul(.015));
  const radial=dipole.mul(sin(angle)).mul(side);
  const noise=pow(c.z,7).mul(.102).add(.012);
  const lines=vec3(radial.mul(cos(az)),dipole.mul(cos(angle)),radial.mul(sin(az))).add(b.xyz.mul(noise));
  const jetPhase=travel.add(a.y.mul(2.861));
  const along=sin(jetPhase).mul(.5).add(.5);
  const tall=along.mul(u.open.mul(.71).add(.528).add(u.build.mul(.376))).mul(c.x.mul(.771).add(.47));
  const spiral=jetPhase.mul(4).add(arc).add(u.phase.mul(3));
  const radius=tall.mul(.193).add(.026).add(b.x.mul(.02)).mul(c.z.mul(1.42).add(.17));
  const jet=vec3(radius.mul(cos(spiral)),tall.add(.949).mul(side),radius.mul(sin(spiral)));
  const bank=sin(u.phase).mul(.137).add(.392).sub(u.build.mul(.337)).add(u.open.mul(.489));
  const position=rotateZ(rotateX(mix(lines,jet,pole),float(.141).add(u.precession.mul(.242))),bank);
  const knot=sin(u.phase.mul(2).add(arc.mul(.517)).add(u.open.mul(2.836))).mul(.483).add(.5);
  const flash=exp(abs(knot.sub(stage)).mul(-14.2));
  const crest=exp(abs(stage.sub(.492)).mul(-16.7)).mul(smoothstep(6,11,arc));
  const loop=pow(abs(cos(angle)),2).mul(.643).add(.399).add(flash.mul(1.512));
  const jetLight=float(1.312).sub(along.mul(1.223)).mul(float(1).sub(smoothstep(.796,1.03,along)));
  const gain=mix(loop,jetLight,pole);
  return {position,gain,heat:mix(stage.add(flash.mul(.248)).add(crest.mul(.244)),pow(along,.62),pole),
    emission:mix(flash.mul(.386).add(crest.mul(.438)),0,pole)};
}

export function roche(u,a,b,c){
  const axis=normalize(u.satellite);
  const down=normalize(cross(vec3(0,.831,-.518),axis));
  const normal=cross(axis,down);
  const dist=length(u.satellite);
  const left=dist.mul(.607),right=dist.mul(.393);
  const group=pow(a.y,4.3).mul(3.48);
  const phase=a.x.mul(TAU).add(u.phase).add(u.wind).add(u.open.mul(.873));
  const s=sin(phase);
  const main=smoothstep(-.26,.26,s);
  const ring=mix(right,left,main);
  const height=sin(phase.mul(2));
  const crossflow=smoothstep(.027,.363,abs(s));
  const stream=sin(phase.mul(3).add(group.mul(1.571)).sub(u.phase.mul(2)));
  const grain=pow(c.z,6).mul(.106).add(.014).add(crossflow.mul(.026));
  const bulge=stream.mul(u.open.mul(.174).add(.034)).add(b.y.mul(grain));
  const x=left.add(max(0,s.negate()).pow(2).mul(right).mul(2)).sub(max(0,s).pow(2).mul(left).mul(2))
    .sub(s.mul(.611).mul(float(1).sub(crossflow)));
  const radial=ring.add(bulge).mul(height);
  const depth=group.sub(.38).mul(.134).mul(crossflow).mul(u.open.mul(1.91).add(.741))
    .add(b.x.mul(grain)).add(stream.mul(.109).mul(crossflow)).add(cos(phase).mul(u.build.mul(.114).add(.042)));
  const path=axis.mul(x.add(b.z.mul(grain))).add(down.mul(radial)).add(normal.mul(depth));
  const shed=step(.809,a.z);
  const arc=phase.mul(2).add(group.mul(.21)).sub(u.open.mul(1.17));
  const coreRadius=float(1.293).add(a.y.mul(.851)).add(bulge).add(u.open.mul(.711));
  const tail=vec3(cos(arc).mul(coreRadius),sin(arc).mul(coreRadius),depth.mul(.763));
  const track=rotateZ(rotateX(tail,float(.923).add(u.open.mul(.422))),float(.462).sub(u.precession.mul(.146)));
  const position=mix(path,track,shed);
  const transfer=exp(abs(s).mul(-6.68));
  const spiral=pow(abs(height),3).mul(.771).mul(main);
  const glow=spiral.mul(u.open).mul(.613);
  const gain=mix(float(.379).add(transfer.mul(1.434)).add(spiral),.421,shed);
  return {position,gain,heat:clamp(main.mul(.714).add(c.x.mul(.386)).add(transfer.mul(.544))),
    emission:mix(transfer.mul(.37).add(glow),0,shed)};
}

export function superbloom(u,a,b,c){
  const arm=floor(a.y.mul(7));
  const root=arm.mul(TAU/7);
  const lag=sin(root.mul(2).add(.718)).mul(.19).add(.206);
  const open=smoothstep(lag,float(.72).add(lag.mul(.8)),u.open);
  const phase=a.x.mul(TAU).add(u.phase).add(u.wind).add(arm.mul(.791)).add(open.mul(1.827));
  const petal=sin(phase).mul(.5).add(.5);
  const depth=pow(petal,1.294);
  const width=pow(c.z,8).mul(.29).add(.012);
  const lead=c.x.mul(.349).add(.796);
  const unfurl=float(.941).add(open.mul(1.02)).sub(u.build.mul(.746)).mul(lead);
  const flight=depth.mul(unfurl);
  const sway=sin(root.mul(2).sub(u.phase)).mul(.161);
  const r=float(1.081).add(flight).add(sway.mul(petal)).add(b.x.mul(width)).add(u.bass.mul(.038));
  const curl=depth.mul(1.621).add(cos(phase).mul(.217)).mul(float(1).sub(open.mul(.863)));
  const angle=root.add(u.phase).add(u.precession.mul(.742)).sub(curl).add(b.y.mul(width).mul(.261))
    .add(open.mul(cos(phase).mul(.308).add(.893))).add(u.build.mul(c.y).mul(.781));
  const z=cos(phase).mul(.384).add(sin(root.mul(3).add(phase)).mul(.489)).add(b.z.mul(width))
    .add(sin(root.add(u.phase)).mul(.591));
  const p=vec3(cos(angle).mul(r),sin(angle).mul(r),z.add(sway));
  const star=rotateX(p,float(.69).sub(u.open.mul(.397)).add(u.precession.mul(.229)));
  const tail=step(.832,a.z);
  const swirl=phase.add(arm.mul(.781));
  const band=float(1.099).add(c.x.mul(.362)).add(u.open.mul(c.x).mul(1.483)).add(b.x.mul(.027));
  const spine=vec3(cos(swirl).mul(band),sin(swirl).mul(band),b.y.mul(.079));
  const position=rotateZ(mix(star,rotateX(spine,float(.494).add(u.build.mul(.409))),tail),float(-.238));
  const tip=smoothstep(.727,.988,petal).mul(float(1).sub(tail));
  const gain=float(.374).add(lead.mul(petal).mul(.693)).add(tail.mul(.402)).add(depth.mul(u.flare));
  return {position,gain,heat:clamp(float(.228).add(depth.mul(.772)).add(c.y.mul(.211)).sub(tail.mul(.294))),
    emission:tip.mul(.495).add(petal.mul(.09))};
}
