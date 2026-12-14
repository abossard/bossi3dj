import * as T from "three/webgpu";

export const home = new T.Vector3(0, -30, 0);
export const swarm = new T.Vector3(180, -28, -36);
export const outerRadius = 42;
export const muHome = 4900;
export const muSwarm = 8600;
export const tilt = .91;
export const duration = 24;
const {sqrt, min, max, floor} = Math;
const rate=120, boost=4;
const coast=duration-2*boost;
const normal=new T.Vector3(Math.sin(tilt), Math.cos(tilt), 0);
const up=new T.Vector3(0,1,0);
const gravityA=new T.Vector3(),gravityB=new T.Vector3();

export function gravity(p,out){
  gravityA.subVectors(home,p);
  gravityB.subVectors(swarm,p);
  const r=gravityA.lengthSq(),s=gravityB.lengthSq();
  return out.copy(gravityA).multiplyScalar(muHome/(r*sqrt(r))).addScaledVector(gravityB,muSwarm/(s*sqrt(s)));
}

function coastPath(from,start,samples){
  const position=from.clone(),velocity=start.clone(),a=new T.Vector3();
  const step=1/rate;
  gravity(position,a);
  for(let i=0;i<=coast*rate;i++){
    if(samples) samples.push(position.clone());
    if(i===coast*rate)break;
    velocity.addScaledVector(a,step/2);
    position.addScaledVector(velocity,step);
    gravity(position,a);
    velocity.addScaledVector(a,step/2);
  }
  return {position,velocity,a};
}

function burn(start,end,v,g,p,t,dt){
  const t2=t*t, t3=t*t2;
  const distance=t3*(10+t*(6*t-15));
  const speed=t3*(-4+t*(7-3*t));
  const force=.5*t3*(1-t)*(1-t);
  return p.lerpVectors(start,end,distance).addScaledVector(v,speed*dt).addScaledVector(g,force*dt*dt);
}

function flight(toSwarm){
  const a=home.clone().addScaledVector(up,30);
  const b=swarm.clone().addScaledVector(up,outerRadius);
  const from=toSwarm?a:b, to=toSwarm?b:a;
  const entry=from.clone().add(new T.Vector3(toSwarm?18:-16,20,toSwarm?3:12));
  const exit=to.clone().add(new T.Vector3(toSwarm?-16:18,19,toSwarm?-11:-10));
  const v=new T.Vector3().subVectors(exit,entry).multiplyScalar(1/coast);
  v.y+=4.5;
  const columns=[new T.Vector3(),new T.Vector3(),new T.Vector3()];
  const delta=new T.Vector3(),jacobian=new T.Matrix3();
  for(let iteration=0;iteration<9;iteration++){
    const endpoint=coastPath(entry,v).position;
    delta.subVectors(exit,endpoint);
    if(delta.length()<1e-9)break;
    for(let i=0;i<3;i++){
      const w=v.clone().setComponent(i,v.getComponent(i)+.0001);
      columns[i].subVectors(coastPath(entry,w).position,endpoint).multiplyScalar(1e4);
    }
    const [x,y,z]=columns;
    jacobian.set(x.x,y.x,z.x,x.y,y.y,z.y,x.z,y.z,z.z).invert();
    v.add(delta.applyMatrix3(jacobian));
  }
  const points=[];
  const g=gravity(entry,new T.Vector3());
  for(let i=0;i<boost*rate;i++){
    points.push(burn(from,entry,v,g,new T.Vector3(),i/(boost*rate),boost));
  }
  const arrival=coastPath(entry,v,points);
  if(arrival.position.distanceTo(exit)>.00001)throw Error("Orbital transfer missed its approach.");
  for(let i=1;i<=boost*rate;i++){
    points.push(burn(to,exit,arrival.velocity,arrival.a,new T.Vector3(),1-i/(boost*rate),-boost));
  }
  const planeDistance=p=>normal.dot(p)-normal.dot(swarm)+5.3*normal.y;
  let encounter=0;
  for(let i=1;i<points.length;i++){
    if(planeDistance(points[i-1])*planeDistance(points[i])<0)encounter=i/rate;
  }
  const a1=new T.Vector3(),a2=new T.Vector3();
  return {encounter,points,
    sample(time,p,speed,acceleration){
      const tick=min(duration*rate,max(0,time*rate));
      const lo=min(points.length-2,floor(tick)),hi=lo+1;
      p.lerpVectors(points[lo],points[hi],tick-lo);
      const left=points[max(0,lo-1)],right=points[min(points.length-1,hi+1)];
      if(speed){
        a1.subVectors(points[hi],left);
        a2.subVectors(right,points[lo]);
        speed.lerpVectors(a1,a2,tick-lo).multiplyScalar(.5*rate);
      }
      if(acceleration){
        a1.copy(left).add(points[hi]).addScaledVector(points[lo],-2);
        a2.copy(right).add(points[lo]).addScaledVector(points[hi],-2);
        acceleration.lerpVectors(a1,a2,tick-lo).multiplyScalar(rate*rate);
      }
    }};
}

export const outbound=flight(true),inbound=flight(false);
