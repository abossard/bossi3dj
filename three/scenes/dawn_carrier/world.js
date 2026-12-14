import * as T from "three/webgpu";
import {
  Fn, abs, acos, atan, cameraPosition, clamp, cos, dot, exp, float, floor, fract, fwidth,
  length, max, mix, modelWorldMatrix, normalize, normalGeometry, positionGeometry,
  positionWorld, pow, reflect, smoothstep, sqrt, texture, uv, vec2, vec3, vec4
} from "three/tsl";
import {radius} from "./motion.js";
import {fleet} from "./machine.js";

const {PI}=Math;
const TAU=PI*2;
const center=vec3(0,-radius,0);
const oneMinus=x=>float(1).sub(x);
const ray=()=>normalize(positionWorld.sub(cameraPosition));
const peak=(x,width)=>exp(abs(x).mul(-width));
const landUV=()=>uv().mul(vec2(3,1.5));

function sphere(root,material,r,width=384,height=192){
  const mesh=new T.Mesh(new T.SphereGeometry(r,width,height).rotateX(PI/2),material);
  root.add(mesh);
  return mesh;
}

export function skyfield(scene,{noise,u},flight=false,solo=false){
  const sky=new T.MeshBasicNodeMaterial({side:T.BackSide,depthWrite:false});
  sky.colorNode=Fn(()=>{
    const dir=ray().toVar();
    const theta=atan(dir.x,dir.z.negate());
    const q=vec2(flight?theta.div(TAU).mul(6):theta,dir.y);
    const amber=smoothstep(-.5,.216,flight?dir.x:theta).toVar();
    const p=cameraPosition.sub(center);
    const tangent=max(0,dot(p,dir).negate());
    const altitude=solo?float(80):max(.01,sqrt(max(0,dot(p,p).sub(tangent.mul(tangent)))).sub(radius)).toVar();
    const band=exp(altitude.mul(-.284));
    const top=vec3(.00038,.00081,.0042);
    const day=u.day.mul(.82).add(.24);
    const blue=mix(vec3(.005,.027,.104),vec3(.067,.021,.069),amber).mul(day);
    const horizon=mix(vec3(.01,.173,.481),vec3(.89,.151,.058),amber).mul(day);
    const mist=mix(vec3(.049,.68,1.45),vec3(2.61,.71,.221),amber);
    const sky=top.add(blue.mul(exp(altitude.mul(-.083)))).add(horizon.mul(band)).add(
      mist.mul(exp(altitude.mul(-1.552))).mul(u.day.mul(.65).add(.35)));
    const cloud=texture(noise,q.mul(vec2(flight?1:.911,1.24)).add(.21)).toVar();
    const filaments=texture(noise,q.mul(flight?2:1.931).add(cloud.gb.mul(.32))).b;
    const spine=peak(dir.y.sub(.059).add(dir.x.mul(.168)).sub(cloud.r.mul(.098)),10.76);
    const nebula=pow(filaments.mul(.625).add(cloud.b.mul(.45)),2.2).mul(spine);
    const gas=mix(vec3(.019,.071,.172),vec3(.126,.031,.061),amber);
    const dust=sky.add(gas.mul(nebula).mul(day.mul(.37).add(.56)));
    const stars=(scale,threshold,spread)=>{
      const xy=q.mul(scale),id=floor(xy);
      const sample=flight?vec2(id.x.mod(scale*6).add(scale*6).mod(scale*6),id.y):id;
      const star=texture(noise,sample.add(.5).div(1024)).level(0).toVar();
      const offset=fract(xy).sub(star.gb.mul(.61).add(.195));
      const d=dot(offset,offset);
      const size=max(.0025,fwidth(xy.y).mul(.035));
      const kernel=exp(d.mul(-spread).div(size)).add(exp(d.mul(-26)).mul(.041));
      return kernel.mul(smoothstep(threshold,1,star.a)).mul(star.r.mul(1.81).add(.428));
    };
    const glitter=stars(86,.923,1.02).add(stars(207,.881,2.13).mul(.518));
    const skyLight=dust.add(vec3(.739,.868,1.08).mul(glitter).mul(oneMinus(band)));
    const moon=normalize(vec3(-.531,cos(u.time.mul(2)).mul(.042),-.847));
    const spot=dir.sub(moon).div(.026);
    const r=length(spot);
    const disk=oneMinus(smoothstep(.978,1.018,r));
    const depth=sqrt(max(0,oneMinus(dot(spot,spot))));
    const lambert=max(0,dot(spot.sub(moon.mul(depth)),normalize(vec3(.56,.36,-.854))));
    const mare=texture(noise,spot.xy.mul(.446)).b.mul(.373).add(.582);
    const regolith=vec3(.014,.022,.052).add(vec3(.532,.484,.438).mul(mare).mul(lambert));
    return mix(skyLight,regolith,disk).add(vec3(.018,.052,.096).mul(peak(r.sub(1),8)));
  })();
  const dome=sphere(scene,sky,200,96,48);
  if(flight)dome.scale.setScalar(4);
  dome.renderOrder=-5;
  return dome;
}

function shock(n,u) {
  const distance=acos(clamp(dot(n,u.impact),-.999999,.999999)).mul(radius);
  return distance.sub(u.distance);
}

function weather(noise,uv,drift) {
  const cells=texture(noise,uv.add(drift));
  const ridges=texture(noise,uv.mul(3).add(cells.gb.mul(.242)).add(drift.mul(.574)));
  return cells.b.mul(.491).add(ridges.g.mul(.392)).add(ridges.r.mul(.183));
}

function shadow(n,u,foot,lift){
  const p=n.mul(radius).add(center).sub(foot);
  const contact=p.xz.sub(vec2(.32,0)).mul(vec2(.613,1.062));
  const shade=p.xz.add(u.key.xz.mul(lift.add(.388))).mul(vec2(.45,.731));
  const area=exp(dot(shade,shade).negate().div(lift.add(.866))).div(lift.mul(1.72).add(1));
  const core=exp(dot(contact,contact).mul(-1.644)).div(lift.mul(3.35).add(1));
  return clamp(area.mul(.84).add(core.mul(1.13)));
}

function print(n,foot,age){
  const dist=length(n.mul(radius).add(center).sub(foot));
  const front=dist.sub(age.mul(2.99).add(.83));
  return peak(front,11.342).mul(age.mul(-1.71).exp()).mul(smoothstep(.027,.192,age));
}

function edgeLight(n,v,u){
  const facing=max(0,dot(n,v));
  const east=smoothstep(-.15,.61,n.x);
  const hue=mix(vec3(.089,.666,1.271),vec3(1.941,.71,.303),east);
  return hue.mul(peak(facing,7.613)).mul(u.day.mul(.74).add(.43));
}

function orbitalChart(n,noise,drift){
  const weight=pow(abs(n),vec3(4)).toVar();
  const sum=weight.x.add(weight.y).add(weight.z);
  const sample=p=>texture(noise,p.yz).mul(weight.x).add(texture(noise,p.zx).mul(weight.y))
    .add(texture(noise,p.xy).mul(weight.z)).div(sum);
  const rock=sample(n.mul(.874)).toVar();
  const flow=n.add(rock.rgb.sub(.5).mul(.116));
  const continent=sample(flow.mul(2.023)).toVar();
  const wind=flow.add(continent.rgb.mul(.13)).add(vec3(drift.x,0,drift.y).mul(.022));
  const storm=sample(wind.mul(2.8)).toVar();
  const detail=sample(wind.mul(14.45).add(storm.rgb.mul(.171))).toVar();
  const mass=continent.g.mul(.72).add(rock.b.mul(.19)).add(detail.b.mul(.143));
  const sea=mix(vec3(.001,.009,.037),vec3(.031,.217,.417),smoothstep(.228,.601,mass));
  const ground=mix(vec3(.021,.047,.037),vec3(.385,.263,.164),continent.r);
  const land=mix(sea,ground,smoothstep(.561,.589,mass));
  const ice=vec3(.33,.59,.794).mul(smoothstep(.693,.904,mass));
  const weather=smoothstep(.501,.751,storm.b.mul(.547).add(storm.r.mul(.191)).add(detail.g.mul(.317)));
  return mix(land.add(ice),vec3(.672,.787,.921),weather.mul(.809));
}

function sea({noise,u},flight){
  const planet=new T.MeshBasicNodeMaterial();
  planet.colorNode=Fn(()=>{
    const n=normalize(positionWorld.sub(center)).toVar();
    const v=ray().negate().toVar();
    const q=landUV().toVar();
    const warp=texture(noise,q).toVar();
    const p=q.mul(2).add(warp.gb.mul(.287)).toVar();
    const coast=texture(noise,p).toVar();
    const shelf=texture(noise,q.mul(7).add(coast.gb.mul(.054))).toVar();
    const cracks=texture(noise,q.mul(23).add(shelf.rg.mul(.083))).toVar();
    const detail=texture(noise,q.mul(87)).toVar();
    const altitude=coast.b.mul(.638).add(shelf.g.mul(.217)).add(cracks.g.mul(.141)).add(detail.b.mul(.042)).toVar();
    const rock=smoothstep(.583,.596,altitude);
    const beach=peak(altitude.sub(.585),44.11);
    const deep=mix(vec3(.003,.018,.042),vec3(.011,.094,.168),smoothstep(.17,.581,altitude));
    const island=mix(vec3(.042,.061,.052),vec3(.273,.151,.079),coast.g);
    const terrain=mix(island,vec3(.658,.721,.69),smoothstep(.763,.861,altitude));
    const color=mix(deep,terrain,rock).add(vec3(.032,.186,.178).mul(beach));
    const sun=max(0,dot(n,u.key)).mul(u.day).toVar();
    const skyColor=mix(vec3(.151,.259,.52),vec3(1.269,.79,.592),sun);
    const r=reflect(v.negate(),n);
    const shine=pow(clamp(dot(u.key,r)),68).mul(oneMinus(rock)).mul(u.day);
    const caustics=pow(clamp(dot(r,normalize(vec3(.422,-.242,-.527)))),28);
    const glint=vec3(1.44,.775,.46).mul(shine).add(vec3(.241,.569,1.01).mul(caustics))
      .mul(detail.r.mul(.55).add(cracks.b)).mul(oneMinus(rock));
    const night=oneMinus(smoothstep(.14,.791,sun));
    const cities=pow(cracks.a.mul(.59).add(detail.g.mul(.428)),4.93)
      .mul(rock).mul(peak(altitude.sub(.604),13.4)).mul(smoothstep(.41,.682,shelf.b)).mul(night);
    const lamps=vec3(3.11,1.593,.517).mul(cities);
    const shade=weather(noise,q.mul(2).add(.004),u.drift.mul(.022));
    const lit=color.mul(skyColor).add(glint).add(lamps).mul(oneMinus(smoothstep(.482,.712,shade).mul(.648)));
    const d=shock(n,u).toVar();
    const wake=peak(d,1.639).add(peak(d.add(1.118),3.614).mul(.311)).mul(u.arc);
    const glass=vec3(.782,.384,.167).mul(wake);
    const glow=vec3(.45,.106,.031).mul(peak(length(positionWorld.sub(u.sun).xz),.43))
      .mul(oneMinus(u.eclipse)).mul(u.pulse.mul(3).add(1));
    const contact=max(shadow(n,u,u.footA,u.liftA),shadow(n,u,u.footB,u.liftB));
    const dark=max(0,oneMinus(contact.mul(.984)));
    const steps=print(n,u.footA,u.ageA).add(print(n,u.footB,u.ageB));
    let terrainLight=lit;
    if(flight){
      const far=max(smoothstep(54,109,length(cameraPosition.sub(center))),smoothstep(.641,.938,abs(n.z)));
      const day=clamp(dot(n,normalize(vec3(.683,.439,.754))).mul(.67).add(.27));
      const remote=orbitalChart(n,noise,u.drift).mul(mix(vec3(.041,.129,.324),vec3(.737,.744,.888),day));
      terrainLight=mix(lit,remote,far);
    }
    return terrainLight.add(glow.mul(.478)).mul(dark).add(glass.mul(1.66)).add(edgeLight(n,v,u).mul(.683))
      .add(vec3(2.6,.79,.112).mul(steps));
  })();
  return planet;
}

function clouds({u,noise},high,flight){
  const material=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false});
  material.positionNode=Fn(()=>{
    const n=normalize(modelWorldMatrix.mul(vec4(positionGeometry,1)).xyz.sub(center));
    const p=landUV().mul(high?1:2);
    const grain=texture(noise,p.add(u.drift.mul(high?.069:.022))).level(1.5);
    const profile=peak(shock(n,u),1.324).mul(u.arc);
    const displacement=smoothstep(.192,.909,grain.b).mul(high?.43:.248)
      .add(profile.mul(high?.567:.9).mul(grain.r.add(.336)));
    return positionGeometry.add(normalGeometry.mul(displacement));
  })();
  const rgba=Fn(()=>{
    const n=normalize(positionWorld.sub(center)).toVar(),v=ray().negate();
    const q=landUV().mul(high?1:2);
    const wind=u.drift.mul(high?.069:.022);
    const front=shock(n,u);
    const cells=texture(noise,q.mul(5).add(wind)).toVar();
    const curls=texture(noise,q.mul(16).add(cells.gb.mul(.094)).add(wind)).toVar();
    const fibers=texture(noise,q.mul(45).add(curls.rg.mul(.156))).toVar();
    const d=front.add(cells.b.sub(.5).mul(.611)).add(u.arc.mul(fibers.b.sub(.5)).mul(.43)).toVar();
    const wake=peak(d,1.86).add(peak(d.add(1.216),3.118).mul(.481)).mul(u.arc);
    const thick=weather(noise,q,wind).mul(.713).add(cells.b.mul(.128)).add(curls.g.mul(.106))
      .add(fibers.b.mul(.093)).add(wake.mul(.363)).toVar();
    const base=smoothstep(high?.611:.526,high?.737:.704,thick);
    const lit=weather(noise,q.add(vec2(.0042,.0021)),wind);
    const ridge=clamp(thick.sub(lit).mul(6.34).add(.537));
    const day=max(0,dot(n,u.key)).mul(u.day);
    const light=day.mul(.73).add(ridge.mul(.591));
    const shadows=mix(vec3(.003,.009,.028),vec3(.037,.118,.244),light);
    const sunlit=mix(vec3(.078,.173,.287),vec3(.798,.463,.392),day);
    const color=mix(shadows,sunlit,light.mul(ridge).mul(.722)).mul(fibers.b.mul(.591).add(.601));
    const spray=mix(vec3(1.343,.233,.027),vec3(5.821,2.187,.693),curls.b);
    const rim=spray.mul(peak(d,4.22).add(wake.mul(.353))).mul(u.arc);
    const edge=edgeLight(n,v,u).mul(.611);
    const foot=max(shadow(n,u,u.footA,u.liftA),shadow(n,u,u.footB,u.liftB));
    const opacity=base.mul(high?.39:.92).add(wake.mul(high?.38:.634)).mul(oneMinus(foot));
    const under=peak(d.sub(.697),1.681).mul(u.arc);
    const halo=vec3(1.19,.381,.147).mul(peak(length(positionWorld.xz.sub(u.sun.xz)),.246))
      .mul(oneMinus(u.eclipse)).mul(u.pulse.add(.06));
    const shade=oneMinus(under.mul(.907)).mul(oneMinus(foot.mul(.935)));
    const veil=flight?oneMinus(max(smoothstep(.683,.933,abs(n.z)),smoothstep(57,107,length(cameraPosition.sub(center))))):float(1);
    return vec4(color.add(edge).add(halo).mul(shade).add(rim),clamp(opacity).mul(veil));
  })();
  material.colorNode=rgba.rgb;
  material.opacityNode=rgba.w;
  return material;
}

function atmosphere({noise,u}){
  const material=new T.MeshBasicNodeMaterial({
    blending:T.AdditiveBlending,side:T.BackSide,transparent:true,depthWrite:false
  });
  material.colorNode=Fn(()=>{
    const dir=ray(),p=cameraPosition.sub(center);
    const tangent=max(0,dot(p,dir).negate());
    const n=normalize(p.add(dir.mul(tangent)));
    const altitude=max(0,sqrt(max(0,dot(p,p).sub(tangent.mul(tangent)))).sub(radius));
    const strength=exp(altitude.mul(-1.30)).mul(oneMinus(smoothstep(1.4,3.9,altitude)));
    const light=mix(vec3(.083,.754,1.496),vec3(2.483,.872,.264),smoothstep(-.212,.421,n.x));
    const storm=texture(noise,vec2(atan(dir.x,dir.z.negate()),dir.y).mul(vec2(3,9)).add(u.drift.mul(.101)));
    return light.mul(strength).mul(u.day.mul(.816).add(.532)).mul(storm.g.mul(.396).add(.84));
  })();
  return material;
}

function weatherBank(planet,{noise,u}){
  const material=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false});
  const rgba=Fn(()=>{
    const p=positionWorld.sub(center);
    const n=normalize(p).toVar();
    const height=length(p).sub(radius);
    const z=positionWorld.z;
    const wind=u.drift.mul(vec2(.046,.02));
    const q=uv().mul(vec2(9,2.1)).add(wind).add(height.mul(vec2(.038,.007)));
    const storm=texture(noise,q).toVar();
    const plume=texture(noise,q.mul(vec2(2,2.7)).add(storm.gb.mul(.174)).sub(wind)).toVar();
    const mist=texture(noise,q.mul(7).add(plume.gb.mul(.111)));
    const bank=storm.b.mul(.535).add(plume.r.mul(.328)).add(mist.g.mul(.168));
    const top=bank.sub(height.mul(.173));
    const cut=smoothstep(.384,.592,top);
    const shade=mix(vec3(.012,.046,.091),vec3(.131,.323,.631),plume.g);
    const sun=vec3(.882,.462,.238).mul(u.day).mul(clamp(n.x.add(.532)));
    const edge=peak(top.sub(.525),13.31).mul(height);
    const shadowA=shadow(n,u,u.footA,u.liftA),shadowB=shadow(n,u,u.footB,u.liftB);
    const contact=max(shadowA,shadowB);
    const wave=peak(shock(n,u),1.363).mul(u.arc);
    const near=oneMinus(smoothstep(3,6.58,abs(z)));
    const fog=cut.mul(near).mul(oneMinus(contact)).mul(oneMinus(wave.mul(.83)));
    const color=shade.mul(height.add(.302)).add(sun.mul(edge)).add(vec3(1.86,.583,.144).mul(wave));
    return vec4(color.add(edgeLight(n,ray().negate(),u).mul(.418)),fog.mul(.197));
  })();
  material.colorNode=rgba.rgb;
  material.opacityNode=rgba.w;
  const layers=new T.InstancedMesh(new T.SphereGeometry(radius,272,56,0,TAU,PI/2-.239,.478).rotateX(PI/2),material,7);
  for(let i=0;i<7;i++){
    const s=(radius+.119+i*.167)/radius;
    layers.setMatrixAt(i,new T.Matrix4().makeScale(s,s,s));
  }
  layers.renderOrder=3;
  planet.add(layers);
}

export function world(scene,maps,random,flight=false){
  const dome=skyfield(scene,maps,flight);
  const planet=new T.Group();
  scene.add(planet);
  planet.position.y=-radius;
  sphere(planet,sea(maps,flight),radius,576,288);
  sphere(planet,clouds(maps,false,flight),radius+.057,576,288).renderOrder=2;
  sphere(planet,clouds(maps,true,flight),radius+.617,384,192).renderOrder=3;
  weatherBank(planet,maps);
  sphere(planet,atmosphere(maps),radius+4.13,192,96).renderOrder=4;
  const trail=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending});
  trail.colorNode=vec3(.053,.891,1.72);
  trail.opacityNode=pow(uv().x,2.47).mul(peak(uv().y.sub(.5),6.61));
  const settlement=new T.Group();
  planet.add(settlement);
  const orbit=fleet(scene,settlement,maps.shell,trail,random);
  const home=new T.Vector3(0,-radius,0);
  return (camera,turn,cycle)=>{
    dome.position.copy(camera.position);
    planet.rotation.z=turn;
    settlement.visible=!flight||camera.position.distanceToSquared(home)<111*111;
    orbit(cycle);
  };
}
