import assert from "node:assert/strict";
import * as T from "three/webgpu";
import {outbound,inbound,swarm,home,outerRadius,muHome,muSwarm,gravity,duration} from "../transfer.js";
import {dynamics,step} from "../dynamics.js";

const p=new T.Vector3(),v=p.clone(),a=p.clone(),g=p.clone();
const anchors=Array.from({length:5},()=>p.clone());
let seed=9;
const random=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const field=dynamics(random);
const {positions:q,velocities:w}=field;
function energy(){
  let total=0;
  for(let i=0;i<field.count;i++){
    const j=4*i;
    total+=.5*v.fromArray(w,j).lengthSq()-muSwarm/p.fromArray(q,j).distanceTo(swarm);
  }
  return total;
}
const initial=energy();
for(let i=0;i<15*60;i++)field.update(1/60,anchors,0,0,0);
const drift=Math.abs(energy()-initial)/Math.abs(initial);
console.log("Ring energy drift at 15 seconds",drift);
assert.ok(drift<.001);
for(const [i,flight] of [outbound,inbound].entries()){
  let residual=0,clearance=Infinity,energyMin=Infinity,energyMax=-Infinity,apex=0;
  for(let n=0;n<=duration/step;n++){
    const t=n*step;
    flight.sample(t,p,v,a);
    if(n===0||n===duration/step)assert.ok(v.length()<.002);
    apex=Math.max(apex,p.y);
    const r=p.distanceTo(home),s=p.distanceTo(swarm);
    clearance=Math.min(clearance,r-30,s-outerRadius);
    if(t>4&&t<duration-4){
      residual=Math.max(residual,a.distanceTo(gravity(p,g)));
      const e=.5*v.lengthSq()-muHome/r-muSwarm/s;
      energyMin=Math.min(energyMin,e);energyMax=Math.max(energyMax,e);
    }
    for(let k=0;k<5;k++)anchors[k].copy(p).add(new T.Vector3(0,5.3,[0,12,9,-12,-9][k]));
    field.update(step,anchors,1,0,0);
  }
  flight.sample(flight.encounter,p);
  p.y+=5.3;
  const error=energyMax-energyMin;
  console.log(i?"Return":"Outbound",{apex,clearance,residual,error,encounter:flight.encounter,orbit:p.distanceTo(swarm),...field.stats});
  assert.ok(clearance>=-1e-6&&residual<1e-6&&error<.001);
  assert.ok(p.distanceTo(swarm)>55&&p.distanceTo(swarm)<127);
}
assert.ok(field.stats.contacts>0&&field.stats.scattered>0);
assert.ok(q.every(Number.isFinite)&&w.every(Number.isFinite));
