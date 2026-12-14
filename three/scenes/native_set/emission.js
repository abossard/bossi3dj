import * as T from "three/webgpu";
import {Fn,abs,attribute,cameraViewMatrix,cameraWorldMatrix,dot,exp,float,
  min,mix,normalize,positionGeometry,pow,smoothstep,texture,uniform,uv,
  varyingProperty,vec2,vec3,vec4} from "three/tsl";
import {swarm} from "../dawn_carrier/transfer.js";

const {PI,sin,cos,sqrt}=Math;
const V=T.Vector3,capacity=4096,lines=22;
const additive={transparent:true,depthWrite:false,blending:T.AdditiveBlending};
const inverse=x=>float(1).sub(x);

function exhaust(noise,plasma){
  const geometry=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(2,2));
  const location=new T.InstancedBufferAttribute(new Float32Array(capacity*4),4).setUsage(T.DynamicDrawUsage);
  const velocity=new T.InstancedBufferAttribute(new Float32Array(capacity*4),4).setUsage(T.DynamicDrawUsage);
  const life=new T.InstancedBufferAttribute(new Float32Array(capacity*4),4).setUsage(T.DynamicDrawUsage);
  geometry.setAttribute("origin",location);
  geometry.setAttribute("velocity",velocity);
  geometry.setAttribute("life",life);
  const mat=new T.MeshBasicNodeMaterial(additive);
  const data=varyingProperty("vec4","vParticle");
  mat.positionNode=Fn(()=>{
    const p=attribute("origin","vec4"),v=attribute("velocity","vec4");
    const age=attribute("life","vec4");
    const track=cameraViewMatrix.mul(vec4(v.xyz,0)).xy;
    const dir=normalize(track.add(.00001));
    const width=p.w;
    const along=width.add(min(track.length().mul(.016),width.mul(9)).mul(v.w));
    const offset=dir.mul(positionGeometry.x.mul(along)).add(vec2(dir.y.negate(),dir.x).mul(width).mul(positionGeometry.y));
    data.assign(age);
    return p.xyz.add(cameraWorldMatrix.mul(vec4(offset,0,0)).xyz);
  })();
  mat.colorNode=Fn(()=>{
    const q=uv().sub(.5).mul(2),r=dot(q,q);
    const age=data.x,seed=data.y,kind=data.z;
    const flow=texture(noise,uv().mul(.27).add(vec2(seed.mul(7.3).sub(age.mul(.43)),seed.mul(2.9)))).gb;
    const kernel=inverse(smoothstep(.04,1,r));
    const wisps=smoothstep(.23,.78,flow.x.mul(.68).add(flow.y.mul(.57)).sub(r.mul(.24)));
    const vapor=plasma.mul(.47).add(vec3(.116,.186,.248)).mul(wisps).mul(.087);
    const core=mix(vec3(1.8,.064,.005),vec3(5.3,1.69,.14),inverse(age));
    const flame=mix(core,vec3(2.8,4.1,5.6),inverse(smoothstep(.01,.23,age)))
      .mul(wisps).mul(exp(r.mul(-1.91))).mul(.31);
    const mote=mix(vec3(5.41,1.137,.09),plasma.mul(3.6),smoothstep(.47,.65,seed));
    const spark=mote.mul(exp(r.mul(-4.8))).mul(1.92);
    const color=mix(spark,mix(flame,vapor,smoothstep(1.1,1.8,kind)),smoothstep(.1,.7,kind));
    return color.mul(kernel).mul(data.w).mul(pow(inverse(age),1.38));
  })();
  const cloud=new T.Mesh(geometry,mat);
  cloud.renderOrder=15;
  cloud.frustumCulled=false;
  return {cloud,location,velocity,life};
}

function projector(plasma){
  const geometry=new T.BufferGeometry();
  const positions=new T.BufferAttribute(new Float32Array(12*lines),3).setUsage(T.DynamicDrawUsage);
  const coord=[],indices=[];
  for(let i=0;i<lines;i++){
    const j=4*i;
    coord.push(0,-1,0,1,1,-1,1,1);
    indices.push(j,j+1,j+2,j+1,j+3,j+2);
  }
  geometry.setAttribute("position",positions);
  geometry.setAttribute("uv",new T.Float32BufferAttribute(coord,2));
  geometry.setIndex(indices);
  const mat=new T.MeshBasicNodeMaterial({...additive,side:T.DoubleSide});
  mat.forceSinglePass=true;
  const intensity=uniform(0);
  mat.colorNode=Fn(()=>{
    const distance=uv().x,r=abs(uv().y);
    const core=exp(r.mul(-27)),halo=exp(r.mul(-4.9));
    const dust=plasma.mul(halo).mul(.44);
    const line=plasma.mul(3.44).add(vec3(.82)).mul(core);
    return line.add(dust).mul(pow(inverse(distance),1.44)).mul(intensity);
  })();
  const beams=new T.Mesh(geometry,mat);
  beams.frustumCulled=false;
  beams.renderOrder=14;
  return {beams,intensity,positions};
}

export function emission(scene,post,index,noise,seed){
  const plasma=uniform(new T.Color());
  const {cloud,location,velocity,life}=exhaust(noise,plasma);
  const {beams,intensity,positions}=projector(plasma);
  scene.add(cloud,beams);
  cloud.geometry.instanceCount=1;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const center=new V(),mouth=new V(),front=new V(),side=new V(),up=new V(),right=new V();
  const source=[new V(),new V()],last=new V(),carry=new V(),delta=new V(),axis=new V();
  const end=new V(),perp=new V(),along=new V(),view=new V();
  const particles=[];
  let scale=1,age=12,amount=0,clock=0,oldMode=-1;
  const fraction=[0,0,0];

  function spawn(kind,amp){
    const speed=random(),roll=random()*PI*2,width=sqrt(random());
    const p=particles[active]??(particles[active]={p:new V(),v:new V()});
    const fromTip=kind===0&&random()<.68;
    const launch=fromTip?source[random()<.5?0:1]:mouth;
    p.p.copy(launch);
    const r=(fromTip?.24:.14)*scale*width;
    p.p.addScaledVector(up,r*cos(roll)).addScaledVector(side,r*sin(roll));
    const plume=kind===1?1:kind===2?.71:.92;
    p.v.copy(front).multiplyScalar((8+speed*9)*scale*plume);
    if(fromTip)p.v.multiplyScalar(-.42).addScaledVector(up,scale*(random()*10-3));
    const cone=scale*(kind===0?11:kind===1?3.6:4.7)*width;
    p.v.addScaledVector(up,cone*cos(roll)).addScaledVector(side,cone*sin(roll)).addScaledVector(carry,.79);
    p.size=scale*(kind===0?.015+.033*random():kind===1?.24+.32*random():.39+.61*random());
    p.life=(kind===0?.61+random()*1.46:kind===1?.21+random()*.42:.82+random()*1.26);
    p.kind=kind;p.seed=random();p.age=0;p.amp=amp;p.unit=scale;
    active++;
  }

  let active=0;
  return (camera,f,warm)=>{
    const {c,hits,dt}=f;
    const field=index===3||index===0&&c.cam>=5&&c.cam<=10;
    const bird=post.bird&&!field?post.bird:null;
    const mode=field?3:index;
    camera.updateMatrixWorld(true);
    if(bird){
      bird.skull.updateWorldMatrix(true,false);
      mouth.set(2.39,-.391,0).applyMatrix4(bird.skull.matrixWorld);
      front.set(1,-.134,0).transformDirection(bird.skull.matrixWorld);
      up.set(.134,1,0).transformDirection(bird.skull.matrixWorld);
      side.crossVectors(front,up).normalize();
      center.copy(post.maps.u.sun.value);
      for(let i=0;i<2;i++){
        const feather=bird.wings[i].leaves[0];
        feather.updateWorldMatrix(true,false);
        source[i].set(-6.42,.05,0).applyMatrix4(feather.matrixWorld);
      }
      scale=1;
    }else{
      if(field)center.copy(swarm);
      else if(index===9)center.set(-1.4,9.2,0);
      else if(index===11)center.set(0,23,3);
      else center.set(0,0,0);
      const planet=field||index===2||index>=5&&index<=8;
      const radius=field?42:planet?1:0;
      scale=field?7.6:planet?.184:index===9?1:index===12?4.1:3.5;
      view.subVectors(camera.position,center).normalize();
      right.set(1,0,0).applyQuaternion(camera.quaternion);
      side.copy(view);
      up.set(0,1,0).applyQuaternion(camera.quaternion);
      front.copy(right).multiplyScalar(.826).addScaledVector(up,.56).normalize();
      mouth.copy(center).addScaledVector(up,radius*.63).addScaledVector(right,-.68*radius)
        .addScaledVector(view,planet?radius*.54:scale*1.2);
      for(let i=0;i<2;i++)source[i].copy(mouth).addScaledVector(right,scale*(i?1:-1)*1.38);
    }
    post.emitter=center;
    if(oldMode!==mode){
      active=amount=0;age=12;
      last.copy(mouth);carry.setScalar(0);
      oldMode=mode;
    }
    delta.subVectors(mouth,last).multiplyScalar(1/Math.max(dt,.0001)).clampLength(0,20*scale);
    carry.lerp(delta,1-Math.exp(-8*dt));last.copy(mouth);
    clock+=dt;
    if(hits.pulse){
      amount=post.engine?post.engine.burst:c.pulse_power;
      age=0;
      if(amount>0){
        for(let i=0;i<Math.floor(210*c.sparks*amount)&&active<capacity;i++)spawn(0,amount);
      }
    }else age+=dt;
    const linger=.47+1.1*c.afterglow;
    const fade=Math.exp(-age*4.15/linger);
    const after=amount*Math.exp(-age/(.23+1.52*c.afterglow));
    plasma.value.setHSL(c.pulse_hue,.91,.562);
    intensity.value=amount*c.lasers*(.46+1.86*fade)*Math.exp(-age*1.93/linger);
    beams.visible=warm||intensity.value>.006;
    if(beams.visible){
      for(let i=0;i<lines;i++){
        const j=i*4,k=(i%11)/10-.5,s=i<11?-1:1;
        const from=source[i<11?0:1];
        const angle=(.071+c.beam_spread*1.19)*k+.168*sin(age*3.1+s)+.23*s;
        along.copy(front).multiplyScalar(-cos(angle)).addScaledVector(up,sin(angle)+.11)
          .addScaledVector(side,s*(.31+.28*cos(age*2+k))).normalize();
        if(!bird)along.copy(up).multiplyScalar(s*cos(angle)).addScaledVector(right,sin(angle)).normalize();
        end.copy(from).addScaledVector(along,scale*(18+6*c.beam_spread));
        view.subVectors(camera.position,from);
        perp.crossVectors(view,along).normalize();
        for(let l=0;l<4;l++){
          axis.copy(l<2?from:end).addScaledVector(perp,(l%2?1:-1)*scale*(l<2?.039:.29));
          positions.setXYZ(j+l,axis.x,axis.y,axis.z);
        }
      }
      positions.needsUpdate=true;
    }
    if(age<3.7&&amount>0){
      const rates=[c.sparks*981*amount*fade,c.fire*914*amount*Math.exp(-age*3.3/linger),
        c.breath*372*after*(1-Math.exp(-age*11))];
      for(let kind=0;kind<3;kind++){
        fraction[kind]+=dt*rates[kind];
        const count=Math.floor(fraction[kind]);
        fraction[kind]-=count;
        for(let j=0;j<count&&active<capacity;j++)spawn(kind,kind===2?after:amount);
      }
    }
    for(let i=0;i<active;){
      const p=particles[i],kind=p.kind;
      p.age+=dt/(kind===1?1:linger);
      const u=p.age/p.life;
      if(u>=1){
        particles[i]=particles[--active];particles[active]=p;
        continue;
      }
      const wind=p.seed*83+p.age*9+clock;
      const lift=kind===0?-6.41:kind===1?7.1:3.87;
      p.v.multiplyScalar(Math.exp(-dt*(kind===0?.81:kind===1?1.19:1.82)));
      p.v.addScaledVector(side,dt*p.unit*sin(wind)*2.92).addScaledVector(up,dt*p.unit*(lift+cos(wind)*2));
      p.p.addScaledVector(p.v,dt);
      const width=p.size*(kind===0?1-.48*u:kind===1?.41+1.67*u:.44+2.19*u);
      location.setXYZW(i,p.p.x,p.p.y,p.p.z,width);
      velocity.setXYZW(i,p.v.x,p.v.y,p.v.z,kind===0?1:.55);
      const gain=kind===0?c.sparks:kind===1?c.fire:c.breath;
      life.setXYZW(i,u,p.seed,kind,p.amp*gain);
      i++;
    }
    cloud.visible=warm||active>0;
    cloud.geometry.instanceCount=warm?1:active;
    if(active)location.needsUpdate=velocity.needsUpdate=life.needsUpdate=true;
    post.fragments=active;
    post.afterglow=after;
  };
}
