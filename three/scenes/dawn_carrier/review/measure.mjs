import * as T from "three/webgpu";
import {execFileSync} from "node:child_process";
import {existsSync,readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {engine} from "../../native_set/engine.js";
import {carrier} from "../machine.js";
import {drive,radius} from "../motion.js";
import {surfaces} from "../surface.js";
import {cue} from "./score.mjs";

const scene=new T.Scene(),camera=new T.PerspectiveCamera(27.48,16/9,.09,370);
let seed=9;
const maps=surfaces(()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296));
const bird=carrier(scene,maps);
const native=process.argv.includes("--native");
const model=native?engine():null;
const defaults=Object.fromEntries(JSON.parse(readFileSync(new URL("../../../../osc/contract.json",import.meta.url))).controls.map(r=>[r.address.slice(4),r.default]));
const move=drive(bird,()=>{},maps.u,{bloom:{},engine:model});
const point=new T.Vector3(),origin=new T.Vector3(0,-radius,0),axis=new T.Vector3(0,0,1);
const last=[new T.Vector3(),new T.Vector3()];
const prev=[false,false];
let separation=0,slip=0,contact=0,flight=0,triangles=0,meshes=0;
let xExtent=0,yExtent=0,wideX=0,wideY=0;
const starts=[],crops=[];
const details=[], folder=native?null:process.argv[2];
function sample(file,node,x,y,z){
  point.set(x,y,z).applyMatrix4(node.matrixWorld).project(camera);
  if(Math.abs(point.x)>.99||Math.abs(point.y)>.99)return;
  const left=Math.max(0,Math.min(3360,Math.round(1920*(1+point.x))-240));
  const top=Math.max(0,Math.min(1890,Math.round(1080*(1-point.y))-135));
  details.push(`${file}[480x270+${left}+${top}]`);
}
scene.traverse(o=>{
  if(!o.isMesh)return;
  meshes++;triangles+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;
  o.geometry.computeBoundingBox();
});
for(let i=0;i<=3600;i++){
  const t=i/60,c=native?{...defaults,cam:1,collector:t<28?0:.89,stride:.51+.48*Math.sin(t*.36)}:cue(t);
  move({t,dt:1/60,c,hits:{drop:c.drop}},camera);
  scene.updateMatrixWorld();
  camera.updateMatrixWorld();
  if(folder){
    const file=`${folder}/frame-${String(i).padStart(4,"0")}.png`;
    if(existsSync(file)){
      sample(file,bird.skull,.79,.047,.79);
      sample(file,bird.hub,-.832,1.053,1);
      sample(file,bird.legs[1].sole,.63,.2,.51);
      if(t>46&&t<53)sample(file,bird.wings[1].leaves[3],-2.1,0,.12);
    }
  }
  for(const [j,{upper,lower,sole}] of bird.legs.entries()){
    point.set(0,-2.8,0).applyMatrix4(upper.matrixWorld);
    separation=Math.max(separation,point.distanceTo(lower.position));
    const ankle=new T.Vector3(0,.541,0).applyMatrix4(sole.matrixWorld);
    point.set(0,-3.06,0).applyMatrix4(lower.matrixWorld);
    separation=Math.max(separation,point.distanceTo(ankle));
    const height=sole.position.distanceTo(origin)-radius;
    flight=Math.max(flight,height);
    const landed=height<1e-8;
    if(native&&t>=25&&t<28)assert.ok(landed&&model.pressure<1e-6);
    if(landed){
      contact=Math.max(contact,Math.abs(height));
      point.copy(sole.position).sub(origin).applyAxisAngle(axis,-((model?.gait??t)-.2)/3.75*Math.PI/24);
      if(prev[j])slip=Math.max(slip,point.distanceTo(last[j]));
      else if(i)starts.push([j,t]);
      last[j].copy(point);
    }
    prev[j]=landed;
  }
  if(i%6)continue;
  xExtent=0;yExtent=0;
  scene.traverse(o=>{
    if(!o.isMesh||o===bird.halo)return;
    const {min,max}=o.geometry.boundingBox;
    for(let k=0;k<8;k++){
      point.set(k&1?max.x:min.x,k&2?max.y:min.y,k&4?max.z:min.z);
      point.applyMatrix4(o.matrixWorld).project(camera);
      xExtent=Math.max(xExtent,Math.abs(point.x));yExtent=Math.max(yExtent,Math.abs(point.y));
    }
  });
  if(t<=2||t>=14.5&&t<=24||t>=41){
    wideX=Math.max(wideX,xExtent);wideY=Math.max(wideY,yExtent);
    if(xExtent>1||yExtent>1)crops.push([t,+xExtent.toFixed(2),+yExtent.toFixed(2)]);
  }
}
let impactError=0;
for(let i=0;i<450;i++){
  const t=52.5+i/60;
  const speed=native?.13+.87*(i%16)/15:.5;
  move({t,dt:1/60,c:{...defaults,build:1,stride:speed},hits:{drop:1}},camera);
  move({t:t+.2,dt:.2,c:{...defaults,build:0,stride:speed},hits:{}},camera);
  point.copy(maps.u.impact.value).multiplyScalar(radius).add(origin);
  const planted=bird.legs.filter(l=>l.sole.position.distanceTo(origin)<radius+1e-7);
  impactError=Math.max(impactError,Math.min(...planted.map(l=>point.distanceTo(l.sole.position))));
}
console.log({meshes,triangles,starts,separation,contact,slip,flight,wideX,wideY,crops,impactError});
if((native?starts.length<5:starts.length!==16)||separation>1e-6||slip>1e-7||contact>1e-6||impactError>1e-6)process.exitCode=1;
if(details.length)execFileSync("magick",["montage",...details,"-tile","5x","-background","#171a1d","-geometry","480x270+2+2",folder+"/crops.png"]);
