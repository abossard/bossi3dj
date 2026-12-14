import * as T from "three/webgpu";
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {existsSync,readFileSync} from "node:fs";
import {engine} from "../../native_set/engine.js";
import {crossing} from "../crossing.js";
import {surfaces} from "../surface.js";
import {cue} from "./flight.mjs";
import {home,swarm} from "../transfer.js";

let seed=9;
const random=()=>{let n=seed+=0x6d2b79f5;n=Math.imul(n^n>>>15,n|1);n^=n+Math.imul(n^n>>>7,n|61);return ((n^n>>>14)>>>0)/4294967296;};
const scene=new T.Scene(),camera=new T.PerspectiveCamera(31,16/9,.09,1200);
const maps=surfaces(random);
const native=process.argv.includes("--native");
const defaults=Object.fromEntries(JSON.parse(readFileSync(new URL("../../../../osc/contract.json",import.meta.url))).controls.map(r=>[r.address.slice(4),r.default]));
const {update,field,frame,body,bird}=crossing(scene,camera,maps,{post:{bloom:{},scale:1,engine:native?engine():null},height:2160,random});
const p=new T.Vector3(),toe=p.clone(),knee=p.clone(),eye=p.clone(),forward=p.clone(),last=p.clone();
const projected=new T.Matrix4(),view=new T.Matrix4();
const parts=[];
body.traverse(o=>{
  if(!o.isMesh)return;
  parts.push(o);
  o.geometry.computeBoundingBox();
});
let joint=0,clearance=10,speed=0,rotation=0,lastTurn=0,clipX=0,clipY=0;
let nadir,apex=0,tipSpeed=0,seen=0;
const wing=frame.anchors[1].clone();
const hist=[];
const hidden=[];
const ray=new T.Raycaster();
const local=new T.Vector3(),target=new T.Vector3();
const folder=native?null:process.argv[2],crops=[];
function sample(file,v){
  v.project(camera);
  const x=Math.max(0,Math.min(3360,Math.round((1+v.x)*1920)-240));
  const y=Math.max(0,Math.min(1890,Math.round((1-v.y)*1080)-135));
  crops.push(`${file}[480x270+${x}+${y}]`);
}
let previous=0;
for(let i=0;i<=3600;i++){
  const t=i/60,c={...defaults,...cue(t,"crossing")};
  update({t,dt:1/60,c,hits:{drop:c.drop,pulse:native&&i%240===0},peak:{drop:c.drop}});
  camera.updateMatrixWorld(true);
  camera.getWorldDirection(forward);
  if(folder&&i){
    const file=folder+"/frame-"+String(i-1).padStart(4,"0")+".png";
    if(existsSync(file)){
      sample(file,p.set(.761,.042,.78).applyMatrix4(bird.skull.matrixWorld));
      if(t>15&&t<16||t>24&&t<25)sample(file,p.copy(home));
      else if(t>27&&t<31||t>56.9)sample(file,p.setFromMatrixPosition(bird.legs[0].sole.matrixWorld));
      else sample(file,p.copy(frame.anchors[t<30?3:1]));
    }
  }
  const turn=forward.angleTo(last)*180/Math.PI;
  if(i&&turn>rotation){rotation=turn;lastTurn=t;}
  last.copy(forward);
  apex=Math.max(apex,body.position.y);
  speed=Math.max(speed,frame.velocity.length());
  if(i)tipSpeed=Math.max(tipSpeed,frame.anchors[1].distanceTo(wing)*60);
  wing.copy(frame.anchors[1]);
  let planted=false;
  for(const {upper,lower,sole} of bird.legs){
    knee.set(0,-2.8,0).applyMatrix4(upper.matrixWorld);
    p.setFromMatrixPosition(lower.matrixWorld);
    joint=Math.max(joint,knee.distanceTo(p));
    toe.set(0,-3.06,0).applyMatrix4(lower.matrixWorld);
    p.set(0,.541,0).applyMatrix4(sole.matrixWorld);
    joint=Math.max(joint,toe.distanceTo(p));
    p.setFromMatrixPosition(sole.matrixWorld);
    const y=Math.min(p.distanceTo(home)-30,p.distanceTo(swarm)-42);
    if(y<1e-6)planted=true;
    if(y<clearance){clearance=y;nadir=t;}
  }
  if(planted!==previous)console.log(planted?"on ground":"off ground",t);
  previous=planted;
  if(i%3!==0)continue;
  local.copy(camera.position);
  bird.skull.worldToLocal(local);
  target.set(.76,.022,Math.sign(local.z)*.913).applyMatrix4(bird.skull.matrixWorld);
  ray.far=camera.position.distanceTo(target)-.012;
  ray.set(camera.position,p.subVectors(target,camera.position).normalize());
  const blocker=ray.intersectObjects(parts,false)[0]?.object;
  if(blocker&&blocker!==bird.skull){
    const leaf=bird.wings.flatMap(w=>w.leaves).indexOf(blocker);
    const name=leaf>=0?"leaf":blocker===bird.hull?"hull":parts.indexOf(blocker);
    const last=hidden.at(-1);
    if(last&&last.name===name&&t-last.end<.08)last.end=t;
    else hidden.push({name,start:t,end:t});
  }
  eye.set(.8,.02,.81).applyMatrix4(bird.skull.matrixWorld).project(camera);
  if(Math.abs(eye.x)>.974||Math.abs(eye.y)>.974)seen++;
  let x=0,y=0;
  view.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
  for(const part of parts){
    projected.multiplyMatrices(view,part.matrixWorld);
    const {min,max}=part.geometry.boundingBox;
    let a=0,b=0;
    for(let j=0;j<8;j++){
      p.set(j&1?max.x:min.x,j&2?max.y:min.y,j&4?max.z:min.z).applyMatrix4(projected);
      a=Math.max(a,Math.abs(p.x));b=Math.max(b,Math.abs(p.y));
    }
    if(a>.88||b>.88){
      const attr=part.geometry.attributes.position;
      a=b=0;
      for(let k=0;k<attr.count;k++){
        p.fromBufferAttribute(attr,k).applyMatrix4(projected);
        a=Math.max(a,Math.abs(p.x));b=Math.max(b,Math.abs(p.y));
      }
    }
    x=Math.max(x,a);y=Math.max(y,b);
  }
  if(x>.97||y>.97){
    const pos=Math.floor(t);
    const h=hist[pos]??={at:pos,x:0,y:0};
    h.x=+Math.max(x,h.x).toFixed(3);h.y=+Math.max(y,h.y).toFixed(3);
  }
  clipX=Math.max(clipX,x);clipY=Math.max(clipY,y);
}
console.log({joint,clearance,nadir,apex,speed,tipSpeed,rotation,lastTurn,clipX,clipY,seen,...field.model.stats});
console.log("At frame edge",hist.filter(Boolean));
console.log("Eye occlusions",hidden);
if(crops.length)execFileSync("magick",["montage",...crops,"-tile","4x","-geometry","480x270+2+2",
  "-background","#171a20","-quality","96",folder+"/native.jpg"]);
assert.ok(joint<1e-7&&clearance>-.015&&rotation<2.5&&clipX<1&&clipY<1&&!seen);
