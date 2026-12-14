import * as T from "three/webgpu";
import {home,swarm,muHome,muSwarm,outerRadius,tilt} from "./transfer.js";

export const orbitCount=24576, exhaustCount=8192;
export const step=1/120;
const TAU=Math.PI*2;
const {cos,sin,sqrt,min,max,abs,floor}=Math;
const c=cos(tilt),s=sin(tilt);
const inner=55,outer=127;

export function orbitSeed(random){
  const lane=random();
  if(lane<.21)return inner+random()*17.7;
  if(lane<.26)return 74+random()*2.4;
  if(lane<.6)return 80+random()*13;
  if(lane<.69)return 94.8+random()*1.97;
  if(lane<.93)return 99.8+random()*12;
  if(lane<.96)return 114+random()*2.3;
  return 120+random()*(outer-120);
}

export function dynamics(random,solo=false,count=orbitCount,dust=solo){
  const motes=solo?0:exhaustCount;
  const n=count+motes;
  const positions=new Float32Array(n*4);
  const velocities=new Float32Array(n*4);
  const lasts=new Float32Array(motes);
  const fade=new Float32Array(motes);
  const previous=Array.from({length:5},()=>new T.Vector3());
  const current=previous.map(p=>p.clone());
  const delta=previous.map(p=>p.clone());
  const emitters=previous.map(p=>p.clone());
  const stats={scattered:0,contacts:0,impacts:0,emitted:0};
  const well={position:new T.Vector3(),strength:0,impulse:0,affected:0,x:0,y:0,held:false,releases:0};
  let accumulator=0,cursor=0,carry=0,started=false;
  let t=0;

  function seed(i){
    const a=TAU*random(),r=orbitSeed(random);
    const h=(random()-.5)*(random()<.92?2.46:13);
    const v=sqrt(muSwarm/r)*(1+(random()-.5)*.053);
    const p=i*4;
    positions[p]=swarm.x+c*r*cos(a)+s*h;
    positions[p+1]=swarm.y-s*r*cos(a)+c*h;
    positions[p+2]=swarm.z+r*sin(a);
    positions[p+3]=i<1024?.116+.44*random()**4:.034+.122*random()**4;
    velocities[p]=-c*v*sin(a);
    velocities[p+1]=s*v*sin(a);
    velocities[p+2]=v*cos(a);
    velocities[p+3]=0;
  }
  for(let i=0;i<count;i++)seed(i);

  function emit(id,power,landing,pad){
    const i=cursor;
    cursor=(i+1)%motes;
    const p=4*(count+i),anchor=landing?pad:emitters[id];
    const a=TAU*random(),r=random()**.59;
    const vx=delta[id].x,vy=delta[id].y,vz=delta[id].z;
    const jitter=landing?1.19:.224;
    const speed=landing?5.6+6.71*power:1.54+power*4.671;
    positions[p]=anchor.x+jitter*r*cos(a);
    positions[p+1]=anchor.y+(landing?.14:.21*(random()-.5));
    positions[p+2]=anchor.z+jitter*r*sin(a);
    positions[p+3]=.013+.056*random()**3;
    velocities[p]=vx*(landing?0:.043)+speed*r*cos(a);
    velocities[p+1]=landing?.944+random()*2.177:vy*.068+speed*(random()-.56);
    velocities[p+2]=vz*(landing?0:.043)+speed*r*sin(a);
    velocities[p+3]=1;
    lasts[i]=fade[i]=landing?.28+random()*.945:.511+random()*1.286;
    stats.emitted++;
  }

  function integrate(dt,overlap,beat){
    const body=emitters[0];
    const bx=body.x,by=body.y,bz=body.z;
    const active=!solo&&overlap;
    const pull=well.strength>.003||well.impulse>0;
    well.affected=0;
    const cool=1/(1+dt*1.54);
    for(let i=0;i<count;i++){
      const j=i*4;
      let x=positions[j],y=positions[j+1],z=positions[j+2];
      let vx=velocities[j],vy=velocities[j+1],vz=velocities[j+2];
      let hot=velocities[j+3]*cool;
      const px=x-swarm.x,py=y-swarm.y,pz=z-swarm.z;
      const d2=px*px+py*py+pz*pz,d=sqrt(d2);
      if(d>190){seed(i);continue;}
      const g=-dt*muSwarm/(d*d2);
      vx+=g*px; vy+=g*py; vz+=g*pz;
      if(d<outerRadius+positions[j+3]){
        const impulse=1.46*min(0,(vx*px+vy*py+vz*pz)/d2);
        vx-=impulse*px; vy-=impulse*py; vz-=impulse*pz;
        const correction=(outerRadius+positions[j+3])/d-1;
        x+=px*correction;y+=py*correction;z+=pz*correction;
        if(hot<.71)stats.impacts++;
        hot=1;
      }
      if(active){
        const dx=x-bx,dy=y-by,dz=z-bz;
        const r2=dx*dx+dy*dy+dz*dz;
        if(r2<33*33){
          const softened=r2+21;
          const a=dt*233*(1-r2/1089)/(softened*sqrt(softened));
          vx-=a*dx;vy-=a*dy;vz-=a*dz;
          if(r2<215){
            if(hot<.01)stats.scattered++;
            hot=max(hot,.14+.52*(1-r2/215));
            for(let side=1;side<=3;side+=2){
              const tip=emitters[side],spanX=tip.x-bx,spanY=tip.y-by,spanZ=tip.z-bz;
              const k=min(1,max(0,(dx*spanX+dy*spanY+dz*spanZ)/max(1,spanX*spanX+spanY*spanY+spanZ*spanZ)));
              const nx=dx-k*spanX,ny=dy-k*spanY,nz=dz-k*spanZ;
              const h2=nx*nx+ny*ny+nz*nz;
              const size=2.881-1.656*k+positions[j+3];
              if(h2>=size*size||h2<1e-9)continue;
              const vA=delta[0],vB=delta[side];
              const rel=nx*(vx-vA.x-k*(vB.x-vA.x))+ny*(vy-vA.y-k*(vB.y-vA.y))+nz*(vz-vA.z-k*(vB.z-vA.z));
              if(rel<0){
                const push=min(3.0,-1.61*rel/h2);
                vx+=push*nx;vy+=push*ny;vz+=push*nz;
                stats.contacts++;
              }
              const correction=size/sqrt(h2)-1;
              x+=nx*correction;y+=ny*correction;z+=nz*correction;
              hot=1.64;
            }
          }
        }
      }
      if(pull){
        const dx=x-well.position.x,dy=y-well.position.y,dz=z-well.position.z;
        const r2=dx*dx+dy*dy+dz*dz;
        if(r2<1600){
          const soft=r2+38;
          const force=(well.impulse*.52-dt*well.strength*2813/(soft*sqrt(soft)))*(1-r2/1600)**2;
          vx+=dx*force;vy+=dy*force;vz+=dz*force;
          hot=max(hot,well.strength*18/(soft*.178+4));
          well.affected++;
        }
      }
      if(beat>0){
        const force=beat*(1-.601*abs(d-90)/90);
        const bend=force*1.8*sin(pz*.14+px*.081);
        vx+=px/d*force+3.41*s*bend;
        vy+=py/d*force+3.41*c*bend;
        vz+=pz/d*force;
        hot=max(hot,force*.48);
      }
      if(dust){
        const height=px*s+py*c;
        const vertical=vx*s+vy*c;
        const radial=(vx*px+vy*py+vz*pz-vertical*height)/max(1,d2-height*height);
        const drag=dt*(.072+.093/(1+.017*height*height));
        vx-=drag*(radial*(px-s*height)+vertical*s);
        vy-=drag*(radial*(py-c*height)+vertical*c);
        vz-=drag*radial*pz;
      }
      positions[j]=x+vx*dt;positions[j+1]=y+vy*dt;positions[j+2]=z+vz*dt;
      velocities[j]=vx;velocities[j+1]=vy;velocities[j+2]=vz;velocities[j+3]=hot;
    }
    well.impulse=0;
    for(let i=0;i<motes;i++){
      if(lasts[i]<=0)continue;
      const j=(count+i)*4;
      lasts[i]-=dt;
      if(lasts[i]<=0){positions[j+3]=0;continue;}
      const x=positions[j],y=positions[j+1],z=positions[j+2];
      const ax=x-home.x,ay=y-home.y,az=z-home.z;
      const bx=x-swarm.x,by=y-swarm.y,bz=z-swarm.z;
      const da=max(900,ax*ax+ay*ay+az*az),db=max(1764,bx*bx+by*by+bz*bz);
      const ga=muHome/(da*sqrt(da)),gb=muSwarm/(db*sqrt(db));
      const drag=1/(1+dt*(da<1330||db<2401?.794:.023));
      velocities[j]=(velocities[j]-dt*(ga*ax+gb*bx))*drag;
      velocities[j+1]=(velocities[j+1]-dt*(ga*ay+gb*by))*drag;
      velocities[j+2]=(velocities[j+2]-dt*(ga*az+gb*bz))*drag;
      for(let k=0;k<3;k++)positions[j+k]+=velocities[j+k]*dt;
      velocities[j+3]=lasts[i]/fade[i];
    }
    t+=dt;
  }

  let strike=0;
  function update(dt,anchors,power,landing,beat,pad){
    accumulator+=dt;
    strike=max(strike,beat);
    if(!solo){
      for(let i=0;i<5;i++){
        current[i].copy(anchors[i]);
        if(!started)previous[i].copy(anchors[i]);
      }
      started=true;
    }
    const frames=floor((accumulator+1e-9)/step);
    if(!frames)return;
    const elapsed=frames*step;
    accumulator-=elapsed;
    const near=!solo&&current[0].distanceToSquared(swarm)<154**2;
    if(!solo){
      for(let i=0;i<5;i++)delta[i].subVectors(current[i],previous[i]).multiplyScalar(1/elapsed).clampLength(0,46);
    }
    for(let k=1;k<=frames;k++){
      if(!solo){
        for(let i=0;i<5;i++)emitters[i].lerpVectors(previous[i],current[i],k/frames);
        carry+=step*(power*1792+landing*2156);
        while(carry>=1){
          const lift=random()*(power+1.2*landing)<power;
          const id=lift?1+floor(random()*4):0;
          emit(id,lift?power:landing,!lift,pad);
          carry--;
        }
      }
      integrate(step,near,strike);
      strike=0;
    }
    if(!solo)for(let i=0;i<5;i++)previous[i].copy(current[i]);
  }
  return {positions,velocities,stats,count,well,update,get t(){return t;}};
}
