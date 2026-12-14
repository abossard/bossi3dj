import * as T from "three/webgpu";
import {carrier} from "../machine.js";
import {drive,radius} from "../motion.js";
import {surfaces} from "../surface.js";
import {cue} from "./score.mjs";

const scene=new T.Scene(),camera=new T.PerspectiveCamera(27.48,16/9,.09,370);
let seed=9;
const maps=surfaces(()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296));
const bird=carrier(scene,maps);
const move=drive(bird,()=>{},maps.u,{bloom:{}});
const point=new T.Vector3(),origin=new T.Vector3(0,-radius,0),axis=new T.Vector3(0,0,1);
const last=[new T.Vector3(),new T.Vector3()];
const prev=[false,false];
let separation=0,slip=0,contact=0,flight=0,triangles=0,meshes=0;
let xExtent=0,yExtent=0,wideX=0,wideY=0;
const starts=[],crops=[];
scene.traverse(o=>{
  if(!o.isMesh)return;
  meshes++;triangles+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;
  o.geometry.computeBoundingBox();
});
for(let i=0;i<=3600;i++){
  const t=i/60,c=cue(t);
  move({t,dt:1/60,c,hits:{drop:c.drop}},camera);
  scene.updateMatrixWorld();
  camera.updateMatrixWorld();
  for(const [j,{upper,lower,sole}] of bird.legs.entries()){
    point.set(0,-2.8,0).applyMatrix4(upper.matrixWorld);
    separation=Math.max(separation,point.distanceTo(lower.position));
    const ankle=new T.Vector3(0,.541,0).applyMatrix4(sole.matrixWorld);
    point.set(0,-3.06,0).applyMatrix4(lower.matrixWorld);
    separation=Math.max(separation,point.distanceTo(ankle));
    const height=sole.position.distanceTo(origin)-radius;
    flight=Math.max(flight,height);
    const landed=height<1e-8;
    if(landed){
      contact=Math.max(contact,Math.abs(height));
      point.copy(sole.position).sub(origin).applyAxisAngle(axis,-(t-.2)/3.75*Math.PI/24);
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
console.log({meshes,triangles,starts,separation,contact,slip,flight,wideX,wideY,crops});
if(starts.length!==16||separation>1e-6||slip>1e-7||contact>1e-6)process.exitCode=1;
