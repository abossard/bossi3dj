import * as T from "three/webgpu";
import {
  Fn, abs, acos, attribute, cameraPosition, cameraViewMatrix, cameraWorldMatrix, clamp, cos,
  dot, exp, float, fwidth, length, max, min, mix, mx_worley_noise_vec2, normalize, normalGeometry, normalWorld,
  positionGeometry, positionWorld, pow, sin, smoothstep, sqrt, texture, uniform, uv, varyingProperty,
  vec2, vec3, vec4
} from "three/tsl";
import {swarm,muSwarm,outerRadius,tilt} from "./transfer.js";
import {dynamics,orbitSeed,orbitCount,exhaustCount} from "./dynamics.js";

const {PI}=Math;
const tau=2*PI;
const axis=Math.cos(tilt),slope=Math.sin(tilt);
const center=vec3(swarm.x,swarm.y,swarm.z);
const amber=vec3(1.52,.401,.053),amberWhite=vec3(3.67,1.66,.583);
const skyBlue=vec3(.059,.571,1.17),ice=vec3(.22,1.549,2.43);
const normal=vec3(slope,axis,0);
const inverse=x=>float(1).sub(x);
const shell=(p,width)=>exp(abs(p).mul(-width));
const stream=(r,lo,hi)=>smoothstep(lo-.9,lo+.5,r).mul(inverse(smoothstep(hi-.5,hi+.8,r)));
const worldCoords=(x,y,z)=>vec3(x.mul(axis).add(y.mul(slope)),y.mul(axis).sub(x.mul(slope)),z);
const planeCoords=d=>vec3(d.x.mul(axis).sub(d.y.mul(slope)),dot(d,normal),d.z);
const albedo=(p,u)=>{
  const north=dot(p,u.light);
  const edge=length(p.sub(u.light.mul(north)));
  return max(smoothstep(-.52,.68,north),smoothstep(36,45,edge));
};

function eclipse(scene,noise,u){
  const rock=new T.MeshBasicNodeMaterial();
  rock.colorNode=Fn(()=>{
    const p=positionWorld.sub(center);
    const n=normalize(normalWorld);
    const v=normalize(cameraPosition.sub(positionWorld));
    const facing=clamp(dot(n,v));
    const w=pow(abs(n),vec3(4)).toVar();
    const surface=q=>texture(noise,q.yz).mul(w.x).add(texture(noise,q.zx).mul(w.y))
      .add(texture(noise,q.xy).mul(w.z)).div(w.x.add(w.y).add(w.z));
    const smoke=surface(n.mul(1.23)).toVar();
    const grain=surface(n.mul(6.29).add(smoke.rgb.mul(.047))).toVar();
    const glints=surface(n.mul(28.31).add(grain.rgb.mul(.113))).toVar();
    const fracture=mx_worley_noise_vec2(n.mul(12.46).add(smoke.rgb.mul(.391))).toVar();
    const crack=abs(fracture.y.sub(fracture.x));
    const width=max(.007,fwidth(crack).mul(.924));
    const seam=exp(crack.negate().div(width)).mul(min(1,float(.021).div(width)));
    const datum=dot(n,u.light).add(smoke.g.sub(.5).mul(.157)).add(grain.b.sub(.5).mul(.039));
    const lit=smoothstep(-.038,.373,datum).toVar();
    const terrain=mix(vec3(.002,.003,.008),vec3(.034,.049,.084),smoke.r.mul(.39).add(grain.g.mul(.531)));
    const shade=terrain.mul(grain.b.mul(.764).add(.511)).mul(glints.b.mul(.691).add(.594));
    const lava=seam.mul(smoothstep(.29,.76,smoke.b)).mul(grain.b.mul(.626).add(.493));
    const depth=length(u.bird.sub(positionWorld));
    const halo=exp(depth.mul(-.137)).mul(u.flame);
    const edge=exp(facing.mul(-17.67));
    const fire=amber.mul(lava).mul(lit.mul(.82).add(.012)).add(amberWhite.mul(lava).mul(halo));
    const light=mix(vec3(.08,.043,.073),vec3(.813,.336,.093),grain.g).mul(lit).mul(smoke.r.mul(.78).add(.219));
    const grazing=lit.mul(amber.mul(edge.mul(2.97).add(.288))).mul(u.heat);
    const coast=pow(max(0,datum),3.7).mul(amberWhite).mul(1.101);
    const wave=acos(clamp(n.y,-.9999999,.9999999)).mul(outerRadius).sub(u.front);
    const ripples=shell(wave.add(grain.g.mul(.824)),1.951).add(shell(wave.add(1.99),3.894).mul(.321));
    const impact=ice.mul(ripples).mul(u.touch).mul(grain.b.mul(.778).add(.381));
    const foot=length(p.xz.mul(vec2(.532,.851)));
    const shadow=smoothstep(.471,2.71,foot).mul(.929).add(.071);
    const local=ice.mul(halo.mul(.237)).mul(smoke.g.mul(.798).add(.218));
    const cities=pow(glints.a.mul(.531).add(grain.g.mul(.523)),9.7).mul(smoothstep(.455,.689,smoke.b));
    return shade.mul(lit.add(.103)).add(fire).add(light).add(coast).add(grazing)
      .add(amberWhite.mul(cities).mul(lit.add(.086))).add(local).mul(shadow)
      .add(skyBlue.mul(edge).mul(.108)).add(impact);
  })();
  const planet=new T.Mesh(new T.SphereGeometry(outerRadius,384,192).rotateX(PI/2),rock);
  planet.position.copy(swarm);
  scene.add(planet);
  const atmosphere=new T.MeshBasicNodeMaterial({
    transparent:true,depthWrite:false,side:T.BackSide,blending:T.AdditiveBlending
  });
  atmosphere.colorNode=Fn(()=>{
    const v=normalize(positionWorld.sub(cameraPosition));
    const offset=cameraPosition.sub(center);
    const near=offset.add(v.mul(max(0,dot(v,offset).negate())));
    const h=max(0,length(near).sub(outerRadius)).toVar();
    const n=normalize(near);
    const spot=clamp(dot(n,u.light)).toVar();
    const chroma=mix(vec3(.021,.203,.588),amber,smoothstep(.07,.511,spot));
    const rim=exp(h.mul(-2.62)).mul(spot.mul(2.74).add(.31));
    const glow=exp(h.mul(-.68)).mul(spot.mul(.452).add(.046));
    const aurora=texture(noise,n.xz.mul(1.536).add(u.wind.mul(.033)));
    const spine=shell(dot(n,normal).sub(.514).add(aurora.g.mul(.057)),45);
    const flare=amberWhite.mul(pow(spot,5.87)).mul(exp(h.mul(-.94))).mul(2.13);
    const halo=ice.mul(spine).mul(exp(h.mul(-.26))).mul(aurora.b).mul(.331);
    return chroma.mul(rim.add(glow)).add(flare).mul(u.heat).add(halo).mul(inverse(smoothstep(12,17,h)));
  })();
  const air=new T.Mesh(new T.SphereGeometry(outerRadius+17.6,128,64),atmosphere);
  air.position.copy(swarm);
  air.renderOrder=2;
  scene.add(air);
}

function veil(scene,noise,u){
  const mat=new T.MeshBasicNodeMaterial({
    side:T.DoubleSide,depthWrite:false,transparent:true,blending:T.AdditiveBlending
  });
  mat.forceSinglePass=true;
  mat.colorNode=Fn(()=>{
    const p=positionWorld.sub(center);
    const v=normalize(cameraPosition.sub(positionWorld));
    const r=length(p);
    const sun=albedo(p,u);
    const slant=abs(dot(normal,v));
    const speed=u.seconds.mul(sqrt(float(muSwarm).div(r.mul(r).mul(r))));
    const q=planeCoords(p).xz;
    const x=q.x.mul(cos(speed)).add(q.y.mul(sin(speed)));
    const z=q.y.mul(cos(speed)).sub(q.x.mul(sin(speed)));
    const wind=texture(noise,vec2(x,z).mul(.0091)).toVar();
    const dust=texture(noise,vec2(r.mul(.0222),x.mul(.00273))).r;
    const band=stream(r,55,72.7).mul(.53).add(stream(r,74,76.4).mul(.81))
      .add(stream(r,80,93).mul(.853)).add(stream(r,94.8,96.77)).add(stream(r,99.8,111.8).mul(.683))
      .add(stream(r,114,116.3).mul(.547)).add(stream(r,120,127).mul(.243));
    const arc=shell(r.sub(76.3),7).add(shell(r.sub(84.761),8)).add(shell(r.sub(114.167),3.9))
      .mul(smoothstep(.37,.744,wind.b));
    const color=mix(skyBlue,amberWhite,smoothstep(.14,.88,wind.g.mul(.374).add(dust.mul(.723))));
    const spatial=mix(.2,1,smoothstep(10,57,length(positionWorld.sub(cameraPosition))));
    const hole=inverse(smoothstep(9,26,length(p.sub(u.wake)))).mul(u.surge);
    const gaps=smoothstep(3,14,length(positionWorld.sub(u.bird))).mul(inverse(hole));
    return color.mul(band.add(arc.mul(.621))).mul(wind.b.mul(.56).add(.187))
      .mul(sun.mul(.823).add(.054)).mul(dust.mul(.655).add(.19)).mul(u.heat)
      .mul(float(.019).div(slant.mul(.936).add(.219))).mul(spatial).mul(gaps);
  })();
  const ring=new T.Mesh(new T.RingGeometry(49,132,512).rotateX(PI/2).rotateZ(-tilt),mat);
  ring.position.copy(swarm);
  ring.renderOrder=4;
  scene.add(ring);
}

const grainCount=163840;

function laneSeeds(geometry,random){
  const paths=new Float32Array(grainCount*4),angles=new Float32Array(grainCount*4);
  for(let j=0;j<paths.length;j+=4){
    const a=orbitSeed(random);
    paths[j]=a;
    paths[j+1]=random()**2*.047;
    paths[j+2]=Math.sqrt(muSwarm/a**3);
    paths[j+3]=random()*tau;
    angles[j]=random()*tau;
    angles[j+1]=(random()-.5)*(random()<.954?.021:.093);
    angles[j+2]=random();
    angles[j+3]=random();
  }
  geometry.setAttribute("conic",new T.InstancedBufferAttribute(paths,4));
  geometry.setAttribute("axisSeed",new T.InstancedBufferAttribute(angles,4));
  geometry.instanceCount=grainCount;
}

function lane(u){
  const seed=attribute("axisSeed","vec4"),elements=attribute("conic","vec4");
  const mean=elements.w.add(elements.z.mul(u.seconds));
  const e=elements.y;
  const guess=mean.add(e.mul(sin(mean)));
  const E=guess.sub(guess.sub(e.mul(sin(guess))).sub(mean).div(inverse(e.mul(cos(guess))))).toVar();
  const x=elements.x.mul(cos(E).sub(e)),y=elements.x.mul(sin(E)).mul(sqrt(inverse(e.mul(e))));
  const q=x.mul(cos(seed.x)).sub(y.mul(sin(seed.x)));
  const z=y.mul(cos(seed.x)).add(x.mul(sin(seed.x)));
  const h=elements.x.mul(seed.y).mul(sin(E.add(seed.z.mul(tau))));
  const r=worldCoords(q,h,z);
  const d=r.sub(u.wake).toVar();
  const radial=length(d);
  const turbulence=sin(q.mul(.266).sub(z.mul(.173))).mul(1.773).add(sin(z.mul(.664)).mul(.921)).add(seed.y.mul(47));
  const ragged=radial.add(turbulence).add(seed.z.mul(1.81));
  const strands=sin(q.mul(.43).add(z.mul(.328))).mul(.392).add(.546);
  const disturbance=shell(ragged.sub(u.edge),.531).mul(u.surge).mul(strands);
  const passage=inverse(smoothstep(6,25,radial)).mul(u.surge);
  const rim=shell(ragged.sub(15.6),.591).mul(u.surge).mul(strands);
  const shock=shell(elements.x.sub(u.pulse),.314).mul(u.beat);
  const close=r.add(center).sub(u.bird);
  const spread=exp(dot(close,close).mul(-.00941));
  const bend=disturbance.mul(seed.z.add(.48)).mul(5.57).add(shock.mul(.97));
  const flow=normal.mul(bend.mul(seed.w.sub(.46)).mul(2.861));
  const pull=exp(radial.mul(radial).mul(-.00149)).mul(u.pull);
  const p=r.add(flow).add(close.mul(spread).mul(1.317)).sub(d.mul(pull).mul(.764))
    .add(d.mul(disturbance.mul(3.8).add(passage.mul(12.22)).div(radial.add(.127))));
  const size=seed.z.mul(.051).add(.024).add(pow(seed.w,8.312).mul(.068));
  const vel=worldCoords(z.negate(),float(0),q).mul(elements.z);
  return {p,size,vel,heat:disturbance.mul(.691).add(shock).add(spread.mul(.5)).add(rim.mul(1.12)).add(pull.mul(.85)),seed:seed.w};
}

function sparks(scene,u,geometry,mode){
  const engine=mode==="jet",orbit=mode==="belt";
  const color=varyingProperty("vec3","vPlasma");
  const profile=varyingProperty("float","vRound");
  const body=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending});
  body.positionNode=Fn(()=>{
    let point;
    if(orbit)point=lane(u);
    else{
      const pos=attribute("fragment","vec4"),speed=attribute("momentum","vec4");
      point={p:pos.xyz.sub(center),size:pos.w,vel:speed.xyz,heat:speed.w,seed:attribute("shadeSeed","float")};
    }
    const {size,vel,heat,seed}=point;
    const p=point.p.toVar(),location=p.add(center).toVar();
    const view=cameraViewMatrix.mul(vec4(location,1)).xyz.toVar();
    const depth=view.z.negate();
    const px=max(.0001,depth.mul(u.pixel));
    const fade=smoothstep(engine?.8:2,engine?2.43:17.61,depth);
    const toBird=cameraViewMatrix.mul(vec4(u.bird,1)).xyz;
    const line=length(view.xy.mul(toBird.z.negate().div(max(1,depth))).sub(toBird.xy));
    const guard=mix(.083,1,smoothstep(3.38,9.891,line));
    const shield=mix(1,guard,smoothstep(-1,4,toBird.z.negate().sub(depth)).mul(u.inFlight));
    const width=engine?size.mul(heat.mul(.66).add(.81)):size;
    const projected=max(width,px.mul(1.65));
    const scale=min(projected,px.mul(engine?10:6));
    const coverage=pow(clamp(width.div(projected)),1.772).mul(fade);
    const track=cameraViewMatrix.mul(vec4(vel.sub(u.travel),0)).xy;
    const direction=normalize(track.add(.000014));
    const turn=seed.mul(35.376).add(u.seconds.mul(.812)).mul(inverse(smoothstep(2.1,107,depth)));
    const along=engine?direction:vec2(direction.x.mul(cos(turn)).sub(direction.y.mul(sin(turn))),
      direction.x.mul(sin(turn)).add(direction.y.mul(cos(turn))));
    const stretch=min(length(track).mul(.0061),scale.mul(engine?3.8:.84));
    const offset=along.mul(positionGeometry.x.mul(scale.add(stretch))).add(vec2(along.y.negate(),along.x).mul(positionGeometry.y).mul(scale));
    if(engine){
      const fire=mix(amberWhite,ice,smoothstep(.174,.858,seed));
      color.assign(fire.mul(heat.mul(heat)).mul(coverage).mul(.734).mul(shield));
      profile.assign(.49);
    }else{
      const sun=albedo(p,u);
      const align=dot(normalize(p),u.light).mul(.5).add(.5);
      const power=align.mul(.451).add(.09).add(pow(align,6.73).mul(1.81));
      const core=mix(vec3(1.247,.417,.108),vec3(2.316,1.38,.661),seed);
      const tint=mix(skyBlue,core,smoothstep(.18,.56,seed));
      const path=planeCoords(p);
      const arm=sin(path.x.mul(.14).add(path.z.mul(.082)).add(length(p).mul(.713)).sub(u.seconds.mul(.194)));
      const strand=arm.mul(.324).add(.591);
      const lit=tint.mul(power).mul(sun.mul(.876).add(.018)).mul(u.heat).mul(strand);
      const ion=mix(ice,amberWhite,smoothstep(.517,.827,seed));
      const flicker=seed.mul(seed).mul(1.291).add(.19);
      color.assign(lit.mul(flicker).add(ion.mul(heat.mul(1.181))).mul(coverage).mul(shield));
      profile.assign(seed);
    }
    return location.add(cameraWorldMatrix.mul(vec4(offset,0,0)).xyz);
  })();
  body.colorNode=Fn(()=>{
    const d=uv().sub(.5).mul(2);
    const dist=dot(d,d);
    const kernel=exp(dist.mul(-3.86));
    const cut=max(abs(d.x).mul(.918).add(abs(d.y).mul(.319)),abs(d.y).mul(.704).sub(d.x.mul(.316)));
    const facet=inverse(smoothstep(.526,.837,cut)).mul(d.y.mul(.371).add(.623));
    return color.mul(mix(kernel,facet,smoothstep(.174,.829,profile))).mul(inverse(smoothstep(.812,1,dist)));
  })();
  const cloud=new T.Mesh(geometry,body);
  cloud.renderOrder=engine?8:6;
  cloud.frustumCulled=false;
  scene.add(cloud);
}

function stones(scene,u,position,velocity){
  const g=new T.InstancedBufferGeometry().copy(new T.IcosahedronGeometry(1,0));
  g.setAttribute("fragment",position);
  g.setAttribute("momentum",velocity);
  g.instanceCount=1024;
  const mat=new T.MeshBasicNodeMaterial();
  const light=varyingProperty("vec3","vBasalt");
  mat.positionNode=Fn(()=>{
    const p=attribute("fragment","vec4"),v=attribute("momentum","vec4");
    const phase=p.w.mul(318.87).add(u.seconds.mul(.61));
    const axis=normalize(vec3(cos(p.w.mul(196)),.533,sin(p.w.mul(298))));
    const local=positionGeometry.mul(vec3(1.461,.759,1.125));
    const rotate=x=>x.mul(cos(phase)).add(axis.cross(x).mul(sin(phase)))
      .add(axis.mul(dot(axis,x)).mul(inverse(cos(phase))));
    const q=rotate(local);
    const facet=rotate(normalize(normalGeometry.div(vec3(1.461,.759,1.125))));
    const lit=albedo(p.xyz.sub(center),u);
    const steel=mix(vec3(.017,.032,.061),vec3(.512,.298,.173),lit);
    const cool=max(0,dot(facet,normalize(vec3(-.973,.342,.11))));
    light.assign(steel.mul(clamp(dot(facet,u.light).mul(1.16).add(.173))).add(skyBlue.mul(cool.mul(.073))).add(amber.mul(v.w)));
    const fade=smoothstep(1.664,7.13,length(cameraPosition.sub(p.xyz)));
    return p.xyz.add(q.mul(p.w.mul(fade)));
  })();
  mat.colorNode=light;
  mat.flatShading=true;
  const rocks=new T.Mesh(g,mat);
  rocks.frustumCulled=false;
  scene.add(rocks);
}

export function rings(scene,maps,random,solo,continuous=solo){
  const u={
    seconds:uniform(0),flame:uniform(0),heat:uniform(1),bird:uniform(new T.Vector3()),
    light:uniform(new T.Vector3(.701,.322,-.671).normalize()),
    wake:uniform(new T.Vector3()),edge:uniform(0),surge:uniform(0),travel:uniform(new T.Vector3()),
    wind:uniform(new T.Vector2()),front:uniform(0),touch:uniform(0),pixel:uniform(.0004),
    beat:uniform(0),pulse:uniform(0),pull:uniform(0),inFlight:uniform(solo?0:1)
  };
  eclipse(scene,maps.noise,u);
  veil(scene,maps.noise,u);
  const belt=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(2,2));
  laneSeeds(belt,random);
  sparks(scene,u,belt,"belt");
  const model=dynamics(random,solo,orbitCount,continuous);
  let offset=0;
  for(const count of [model.count,solo?0:exhaustCount]){
    if(count===0)continue;
    const g=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(2,2));
    g.instanceCount=count;
    const at=new T.InstancedBufferAttribute(model.positions.subarray(4*offset,4*(offset+count)),4);
    const speed=new T.InstancedBufferAttribute(model.velocities.subarray(4*offset,4*(offset+count)),4);
    at.setUsage(T.DynamicDrawUsage);
    speed.setUsage(T.DynamicDrawUsage);
    g.setAttribute("fragment",at);
    g.setAttribute("momentum",speed);
    g.setAttribute("shadeSeed",new T.InstancedBufferAttribute(Float32Array.from({length:count},random),1));
    if(!offset)stones(scene,u,at,speed);
    sparks(scene,u,g,offset?"jet":"stones");
    offset+=count;
  }
  const buffers=[];
  for(const o of scene.children){
    if(o.geometry?.attributes?.fragment)buffers.push(o.geometry.attributes.fragment,o.geometry.attributes.momentum);
  }
  function advance(dt,anchors,power,landing,beat,pad){
    model.update(dt,anchors,power,landing,beat,pad);
    for(let i=0;i<buffers.length;i++)buffers[i].needsUpdate=true;
  }
  return {u,model,advance};
}

export function orbitalCamera(camera){
  const pole=new T.Vector3(slope,axis,0);
  const side=new T.Vector3(axis,-slope,0);
  const forward=new T.Vector3(0,0,1);
  const shift=new T.Vector3();
  const {sin,cos}=Math;
  return (t,cam,tension,burst,wave)=>{
    const load=1-.08*tension;
    const phase=t*.141;
    let angle=-.343+.507*sin(phase),elevation=.326+.164*cos(phase*.63)-.163*tension;
    let r=(293+46*wave-13.4*cos(phase))*load;
    let bank=-.281+.109*sin(phase);
    if(cam===1){angle=-1.186+.37*sin(phase);elevation=.477+.162*sin(phase);bank=.291;r=302;}
    if(cam===2){angle=phase*.667;elevation=.028+.033*sin(t*.391);bank=-.07;r=115+.942*cos(phase);}
    if(cam===3){angle=phase*.737;elevation=1.36;bank=.2;r=415;}
    if(cam===4){angle=.43+sin(phase)*.249;elevation=.1-.079*cos(phase);bank=-.58;r=181;}
    if(cam===5){angle=-phase;elevation=.435*sin(phase*2);bank=.163*cos(phase*1.29);r=131+25*sin(phase);}
    camera.position.copy(swarm).addScaledVector(pole,sin(elevation)*r)
      .addScaledVector(side,r*cos(elevation)*sin(angle)).addScaledVector(forward,r*cos(elevation)*cos(angle));
    shift.copy(swarm);
    if(cam===2)shift.addScaledVector(side,41*cos(angle)).addScaledVector(forward,-41*sin(angle));
    camera.up.copy(pole);
    camera.lookAt(shift);camera.rotateZ(bank);
    camera.fov=cam===2?63:cam===5?49:33.5+2.31*burst;
    camera.updateProjectionMatrix();
  };
}

export function ringView(camera,maps,field,sky,ctx){
  const {u}=field;
  const orbit=orbitalCamera(camera);
  const last=new T.Vector3(),speed=new T.Vector3();
  const pole=new T.Vector3(slope,axis,0),ray=new T.Vector3(),target=new T.Vector3();
  const well=ctx.post.gravity=field.model.well;
  const {sin,cos,max,min,exp}=Math;
  let age=20,shock=12,tension=0,power=0,shot=-1;
  let dragging=false,azimuth=0,radius=94;
  u.bird.value.set(-200,0,0);
  return ({t,dt,c,hits})=>{
    const cam=c.cam%6;
    if(hits.drop){age=0;radius=94;azimuth=0;}else age+=dt;
    if(hits.shock||hits.hit||hits.drop)shock=0;else shock+=dt;
    tension+=((c.build-tension)*(1-exp(-dt*5.22)));
    const burst=min(1,age*3.6)*exp(-age*.671);
    const wave=min(1,age*1.33)*max(0,1-age/6.839);
    const phase=t*.141;
    orbit(t,cam,tension,burst,wave);
    speed.subVectors(camera.position,last).divideScalar(max(.001,dt)).clampLength(0,36);
    u.travel.value.copy(speed).multiplyScalar(shot===cam?.721:0);
    shot=cam;
    last.copy(camera.position);
    sky.position.copy(camera.position);
    u.light.value.set(-.603,.341+.108*sin(phase*1.371),-.779).applyQuaternion(camera.quaternion).normalize();
    power+=((c.level+.337*c.bass-power)*(1-exp(-dt*8)));
    u.wind.value.set(sin(phase),cos(phase));
    u.seconds.value=t;
    u.heat.value=.554+.652*power+.27*c.beat+.721*burst;
    u.beat.value=exp(-shock*.89)*.638+wave;
    u.pulse.value=53+min(123,shock*59.43);
    if(well.held){
      camera.updateMatrixWorld();
      ray.set(well.x,well.y,.5).unproject(camera).sub(camera.position).normalize();
      const den=ray.dot(pole);
      const dist=Math.abs(den)<.0001?-1:target.subVectors(swarm,camera.position).dot(pole)/den;
      target.subVectors(camera.position,swarm);
      target.addScaledVector(ray,dist>0?dist:-target.dot(ray));
      const x=target.x*axis-target.y*slope;
      azimuth=Math.atan2(target.z,x);
      radius=max(57,min(123,Math.hypot(x,target.z)));
      well.position.set(axis*radius*cos(azimuth),-slope*radius*cos(azimuth),radius*sin(azimuth)).add(swarm);
      u.wake.value.subVectors(well.position,swarm);
    }else{
      if(dragging){age=0;well.releases++;well.impulse=well.strength;}
      const a=azimuth+age*Math.sqrt(muSwarm/radius**3);
      u.wake.value.set(axis*radius*cos(a),-slope*radius*cos(a),radius*sin(a));
    }
    dragging=well.held;
    well.strength+=((dragging?1:0)-well.strength)*(1-exp(-dt*(dragging?6:10)));
    u.pull.value=well.strength;
    u.surge.value=dragging?0:wave;
    u.edge.value=age*31;
    u.pixel.value=2*Math.tan(camera.fov*PI/360)/(ctx.height*(ctx.post.scale??1));
    maps.u.day.value=.311;
    maps.u.time.value=phase;
    ctx.post.exposure=.829+.48*c.intensity;
    ctx.post.bloom.strength=.27+.118*burst;
    field.advance(dt,null,0,0,hits.drop?.5:hits.shock?.047:0);
  };
}
