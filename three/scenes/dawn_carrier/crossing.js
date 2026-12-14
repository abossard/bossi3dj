import * as T from "three/webgpu";
import {carrier} from "./machine.js";
import {ramp} from "./motion.js";
import {world} from "./world.js";
import {orbitalCamera,rings} from "./rings.js";
import {contrails} from "./wake.js";
import {outbound,inbound,duration,swarm,muSwarm,tilt} from "./transfer.js";

const {sin,cos,min,max,atan2,sqrt,exp,abs,PI}=Math;
const tau=2*PI;
const rest=6,windup=1.75;
const station=new T.Vector3();
const wrist=new T.Vector3(),pivot=new T.Vector3();
const blend=(a,b,w)=>a+w*(b-a);
const smooth=t=>(t=min(1,max(0,t)),t*t*t*(10+t*(6*t-15)));
const peak=(x,width)=>exp(-((x/width)**2));

function landingGear(part,height,radius,fold,brake,step){
  const {upper,lower,sole,s}=part;
  const x=s*1.5+.212,z=s*1.08;
  const y=sqrt(radius*radius-x*x-z*z)-radius-height;
  const angle=-Math.asin(x/radius);
  const dx=x-.541*sin(angle),dy=y+.541*cos(angle);
  const d2=dx*dx+dy*dy;
  const a=(2.8**2-3.06**2+d2)/(2*d2);
  const h=sqrt(max(0,2.8**2/d2-a*a));
  const kx=a*dx+h*dy,ky=a*dy-h*dx;
  const thigh=blend(atan2(kx,-ky),-1.334+.054*s+.067*step+.21*brake,fold);
  const shin=blend(atan2(dx-kx,ky-dy),-1.302+.08*s+.517*brake+.08*step,fold);
  const toe=blend(angle,-2.777-.1*s+.143*step+.85*brake,fold);
  upper.position.set(0,0,z);
  upper.rotation.z=thigh;
  lower.position.set(sin(thigh)*2.8,-cos(thigh)*2.8,z);
  lower.rotation.z=shin;
  sole.position.set(lower.position.x+3.06*sin(shin)+.541*sin(toe),
    lower.position.y-3.06*cos(shin)-.541*cos(toe),z);
  sole.rotation.z=toe;
}

function airfoil(wing,clock,phase,travel,air,brace,brake,turn,power,bank,spread){
  const {shoulder,upper,lower,wrist:hand,leaves,s}=wing;
  const delay=s===1?.192:0;
  const t=clock-delay,open=ramp((t+1.76)/1.716)*(1-ramp((t-duration-.18)/1.956));
  const kick=phase-.163*s;
  const amplitude=.093+.434*power;
  const drive=amplitude*cos(kick);
  const fold=travel*peak(clock-12,6.419);
  const haste=brake*.274;
  const roll=drive+.361*(1-air)+.186*turn+.095*s*bank;
  shoulder.rotation.x=-s*open*roll;
  upper.rotation.set(.104*s*(1-open)+.098*s*open*sin(kick),s*(.156+open*(1.345-.206*fold+spread*.57)),
    .061-.183*brace+open*(-.273-.126*cos(kick)+.218*air));
  lower.rotation.set(s*.092,s*(2.63-2.512*open+.261*open*sin(kick-.471)*power),
    -.082+.142*open+.188*power*open*sin(kick-.33));
  hand.getWorldPosition(wrist);
  shoulder.worldToLocal(wrist);
  for(let i=0;i<leaves.length;i++){
    const leaf=leaves[i],k=i/11;
    const lag=.221+.082*(11-i);
    const fan=ramp((t+1.684-.066*(11-i))/1.611)*(1-ramp((t-24-.125-.038*(11-i))/1.851));
    const flex=amplitude*cos(kick-lag)-drive;
    const sweep=2.004-1.83*k-.37*fold+.134*turn*s-.15*bank*s+spread*(.9-1.4*k);
    const rise=blend(-.621+1.245*k,-.132+.308*k,air)+flex*(.48+.51*(1-k))+haste*(k-.712);
    leaf.position.set(wrist.x,wrist.y+.261-.52*k,wrist.z+s*(.49-k)*.89);
    leaf.rotation.set(s*(.156+.214*k)+s*fan*(.22+power*.247*sin(kick-lag)-.291*brake),
      s*(.032-.101*k+fan*sweep),-brace*.162+blend(-.075+.277*k,rise,fan));
  }
}

function pose(bird,body,frame,maps,route,elapsed,returning,controls,accent){
  const {position:p,velocity:v,accel:a,anchors}=frame;
  const {u}=maps;
  const {hull,skull,jaw,hub,cradle,gear,shutter,ball,halo,orbit}=bird;
  const {t,beat,build,level,bass,hue,engine}=controls;
  route.sample(elapsed,p,v,a);
  const arriving=elapsed>12;
  const there=arriving!==returning;
  const clock=tau*(t%60)/60;
  const cycle=clock*8;
  const lift=smooth(elapsed/2.21)*(1-smooth((elapsed-21.45)/2.55));
  const airborne=ramp(elapsed/1.71)*(1-ramp((elapsed-22.63)/1.37));
  const wings=ramp((elapsed+1.75)/1.75)*(1-ramp((elapsed-24.48)/1.668));
  const fold=ramp((elapsed-.739)/1.365)*(1-ramp((elapsed-21.236)/1.89));
  const transfer=smooth((elapsed-19.81)/3.808);
  const brace=max(ramp((elapsed+1.75)/1.047)*(1-ramp((elapsed+.57)/.69)),build*(1-wings));
  const release=peak(elapsed-.344,.516);
  const touchdown=max(0,elapsed-duration);
  const recoil=ramp(touchdown/.41)*(1-ramp((touchdown-.517)/1.59));
  const brake=ramp((elapsed-18.32)/2.761)*(1-ramp((elapsed-23.48)/1.33));
  const load=1.456*brace+1.275*recoil;
  const beatPhase=engine?engine.phase:elapsed*tau/2.688+.312;
  const demand=.099+.962*peak(elapsed-1.42,3.318)+.831*brake+.273*bass+.343*accent;
  const power=wings*min(engine?1.37:1,demand*(engine?.stroke??1)+(engine?.flash??0)*.48);
  const height=5.164+.06*cos(cycle*2)-load+.348*release+.21*power*lift*cos(beatPhase-1.017);
  const bank=lift*(.427*sin((elapsed-4.12)*.542)+.118*sin(elapsed*1.27)-.292*brake+(engine?.bank??0));
  const yaw=(returning?PI:0)+PI*transfer+lift*(.237+.181*sin((elapsed-3.731)*.427));
  const pitch=lift*(.467*atan2(v.y,Math.hypot(v.x,v.z))+.128*brake-.112);
  body.position.copy(p);
  body.position.y+=height;
  body.rotation.set(bank,yaw,pitch,"YZX");
  hull.rotation.set(.036*sin(cycle),.069*cos(cycle),.084*brace-.219*lift+.042*sin(beatPhase)*wings-.223*recoil);
  skull.rotation.set(.072*sin(cycle),-.18+.138*sin(cycle*.5)-.26*brake,.074+.124*lift-.17*brace-.156*recoil+.047*sin(cycle*2));
  skull.rotation.z+=(engine?.head??0)+.043*(engine?.breath??0);
  jaw.rotation.z=-.048*beat-.073*accent-.36*(engine?.flash??0);
  hub.rotation.z=-.084*sin(cycle*2)+.019*a.x;
  cradle.rotation.z=.108*sin(cycle*2-1.22)-.063*a.x*(returning?-1:1)+.136*lift*sin(beatPhase-.916);
  const eclipse=max(engine?.shutter??0,min(1,.971*brace+.156*recoil+.163*brake));
  shutter.rotation.z=.578*eclipse+.044*sin(cycle);
  for(let i=0;i<12;i++)shutter.children[i].rotation.z=i*tau/12-(1-eclipse)*1.149;
  gear.rotation.z=(engine?.rotor??cycle*.75)+1.19*eclipse;
  orbit.rotation.set(.97+.247*cos(cycle),.376+.241*sin(clock*3),cycle*1.25+.828*eclipse);
  ball.scale.setScalar(1-.36*eclipse+.102*accent+.035*bass+.09*(engine?.beat??0));
  ball.rotation.set(.133*sin(cycle),clock*3,clock*2);
  for(let i=0;i<3;i++)bird.feathers[i].rotation.z=.026-.2*brace+.057*sin(cycle*2-i*.527)+
    i*(.19+.124*brace-.144*lift+.164*brake)+.103*power*sin(beatPhase-.57*i);
  for(let i=0;i<2;i++){
    landingGear(bird.legs[i],height,there?42:30,fold,brake,sin(beatPhase-.357*i));
    airfoil(bird.wings[i],elapsed,beatPhase,airborne,lift,brace,brake,Math.sin(PI*transfer),power,bank,engine?.spread??0);
  }
  body.updateMatrixWorld(true);
  ball.getWorldPosition(u.sun.value);
  halo.position.copy(u.sun.value);
  pivot.set(0,1.35,0).applyMatrix4(body.matrixWorld);
  anchors[0].copy(pivot);
  for(let i=0;i<2;i++){
    const leaves=bird.wings[i].leaves;
    anchors[1+i*2].set(-6.822,.046,0).applyMatrix4(leaves[0].matrixWorld);
    anchors[2+i*2].set(-5.86,.042,0).applyMatrix4(leaves[6].matrixWorld);
  }
  const rush=peak(elapsed-route.encounter,.793);
  const hot=1.124+.138*level+.192*bass+.115*beat+.486*accent+.91*release+.31*rush;
  const daylight=blend(returning?.211:1,returning?1:.211,smooth((elapsed-4.213)/15.63));
  u.time.value=clock;
  u.day.value=daylight;
  u.light.value=(.707+.371*daylight)*(1-.339*eclipse);
  u.heat.value=hot;
  u.key.value.set(.683,.467+.306*daylight,.714*(returning?-1:1)*cos(PI*transfer)).normalize();
  const angle=hue*tau;
  u.lamp.value.set(1.813+.13*sin(angle),.584+.171*sin(angle),.108+.346*(1-cos(angle))).multiplyScalar(hot*(1-.974*eclipse));
  u.eclipse.value=eclipse;
  u.pulse.value=.65*release+.192*beat+.421*accent+.61*rush;
  u.gust.value=wings;
  u.drift.value.set(cos(clock*3),sin(clock*3));
  u.footA.value.copy(bird.legs[0].sole.position).applyMatrix4(body.matrixWorld);
  u.footB.value.copy(bird.legs[1].sole.position).applyMatrix4(body.matrixWorld);
  u.liftA.value=u.liftB.value=airborne*37;
  u.ageA.value=u.ageB.value=40;
  const landing=elapsed>=duration?touchdown:elapsed;
  const waveTime=there?-5:landing;
  u.impact.value.set(0,1,0);
  u.distance.value=waveTime>=0?.36+waveTime*7.6:-10;
  u.arc.value=waveTime<0?0:ramp(waveTime/.36)*(1-ramp((waveTime-1)/1.19));
  frame.wings=wings;
  frame.clock=elapsed;
  frame.power=power;
  frame.landing=landing;
  frame.there=there;
  frame.height=height;
  frame.yaw=yaw;
  frame.roll=bank;
  frame.rush=rush;
  frame.touch=(peak(elapsed,.312)+peak(elapsed-duration,.456))*ramp((landing+.186)/.37);
  frame.space=airborne;
}

const shots=[
  [-3.75,32,.329,.126,.21,6.13,0],
  [-2,31,.41,.04,-.36,5.86,-.024],
  [0,42,.72,.166,-1.05,7.91,-.046],
  [2.11,46,1.128,.226,-1.38,6.67,-.057],
  [4.61,43,.516,.126,-.156,6.414,.036],
  [6.81,50,-.849,.061,3.414,6.283,.082],
  [8.13,81,-1.024,.053,4.711,3.943,.071],
  [10.786,259,.036,.217,10.236,-9.12,.041],
  [11.673,292,.129,.197,9.377,-11.943,.022],
  [12.672,245,.206,.195,7.373,-10.17,-.013],
  [14.3,88,.059,.239,4.8,3.23,-.079],
  [15.4,46,.185,.112,2.15,5.874,-.082],
  [16.913,42,.358,.041,1.13,5.621,-.04],
  [18.455,43,.633,-.024,.267,5.2,.109],
  [20.67,44,1.162,.193,-.867,6.261,.137],
  [22.4,45,2.736,.257,-1.11,5.907,-.033],
  [23.91,45,3.53,.133,-.691,8.247,-.039],
  [24.65,42,3.584,.101,-.463,8.128,-.019],
  [26.25,32,PI+.329,.126,.21,6.13,0]
];
const shot=new Float64Array(7);
function director(time){
  const t=max(-3.75,min(26.25,time));
  let i=0;
  while(shots[i+1][0]<t)i++;
  const a=shots[i],b=shots[i+1],l=shots[max(0,i-1)],r=shots[min(shots.length-1,i+2)];
  const span=b[0]-a[0],x=(t-a[0])/span;
  for(let j=1;j<=6;j++){
    const m=(i===0?0:(b[j]-l[j])/(b[0]-l[0]))*span;
    const n=(i+2===shots.length?0:(r[j]-a[j])/(r[0]-a[0]))*span;
    shot[j]=blend(a[j],b[j],ramp(x))+x*(1-x)*((1-x)*m-x*n);
  }
}

function cameraMove(camera,frame,time,returning,preset){
  camera.up.set(0,1,0);
  director(time);
  const phase=time/duration;
  const sign=returning?-1:1;
  const forward=returning?PI:0;
  let d=shot[1],az=shot[2]+forward,e=shot[3],lead=shot[4],y=shot[5],bank=shot[6],fov=31;
  if(returning){
    const fly=ramp(time/3)*(1-ramp((time-16)/4));
    const glance=peak(time-8.648,2.477)*fly;
    d=blend(d,40.71+7.84*cos(time*.697)+12.32*frame.wings,fly);
    az+=fly*(.108+.257*sin(phase*tau))+.924*glance;
    lead=blend(lead,1.671,fly);
    e=blend(e,.234-.314*glance,fly);
    y=blend(y,5.749,fly);
    bank+=glance*.142;
  }
  if(preset===1){
    d=35+16*frame.wings;az=frame.yaw+.599+.334*sin(time*.241);
    e=.191+.143*cos(time*.389);lead=.15;y=5.762+frame.wings*1.65;bank=-frame.roll*.22;
  }else if(preset===2){
    d=32.451;az=frame.yaw-1.273+.163*sin(time*.631);
    e=.166+.077*sin(time*.727);lead=1.822;y=5.993;bank=-frame.roll*.63;fov=53;
  }else if(preset===3){
    d=316;az=.094+.192*sin(time*.174);e=.294;lead=0;y=0;bank=.061;fov=36;
  }else if(preset===4){
    d=20.97;az=frame.yaw+.303+.271*cos(.811*time);e=.117;lead=.367;y=7.418;bank=-.052;fov=38;
  }
  const p=frame.position;
  if(preset===3)station.set(93,3,-18);
  else station.set(p.x+lead*cos(az),p.y+y,p.z-lead*sin(az));
  camera.position.set(station.x+d*sin(az)*cos(e),station.y+d*sin(e),station.z+d*cos(az)*cos(e));
  camera.position.y=max(camera.position.y,p.x>140?15.5:2.18);
  camera.lookAt(station);
  camera.rotateZ(bank*sign);
  camera.fov=fov;
  camera.updateProjectionMatrix();
}

export function crossing(scene,camera,maps,ctx){
  const live=Boolean(globalThis.__TAURI__?.core?.invoke)||new URLSearchParams(globalThis.location?.search).has("live");
  const body=new T.Group();
  scene.add(body);
  const bird=carrier(body,maps);
  scene.add(bird.halo);
  const atmosphere=world(scene,maps,ctx.random,true);
  const field=rings(scene,maps,ctx.random,false,live);
  const orbit=orbitalCamera(camera);
  const trail=contrails(scene,maps.noise,maps.u.sun.value);
  const u=field.u;
  const frame={position:new T.Vector3(),velocity:new T.Vector3(),accel:new T.Vector3(),
    anchors:Array.from({length:5},()=>new T.Vector3())};
  const settings={t:0,beat:0,bass:0,build:0,level:.5,hue:0,engine:ctx.post.engine};
  const origin=new T.Vector3();
  const state=ctx.post.flight={auto:true,phase:"Ready",destination:"Swarm",progress:0};
  let launch=3.75,returning=false,accent=0,tension=0,age=20;
  function update({t,dt,c,hits}){
    if(t-launch>=duration+2.25){
      returning=!returning;
      launch+=duration+rest;
    }
    if(live&&t-launch<-windup){
      if(hits.drop||hits.launch)launch=t+windup;
      else if(!state.auto)launch+=dt;
    }
    const elapsed=t-launch;
    const route=returning?inbound:outbound;
    state.phase=elapsed<-windup?"Ready":elapsed<0?"Launch":elapsed<4?"Climb":elapsed>24?"Landed":
      elapsed>20?"Braking":abs(elapsed-route.encounter)<2.4?"In the rings":"Coast";
    state.progress=ramp(elapsed/duration);
    state.destination=returning?"Dawn":"Swarm";
    if(hits.hit||hits.drop||hits.shock){
      age=0;
      accent=hits.drop?1:.491;
    }else{
      age+=dt;
      accent*=exp(-dt*4.27);
    }
    tension+=(c.build-tension)*(1-exp(-dt*6));
    settings.t=t;settings.beat=c.beat;settings.bass=c.bass;settings.hue=c.hue;
    settings.level=c.level;settings.build=tension;
    const braking=ramp((elapsed-18)/2)*(1-ramp((elapsed-23)/1.2));
    const daylight=smooth((elapsed-4.213)/15.63);
    settings.engine?.advance(dt,c,hits,.24+.46*(frame.space??0)+.34*braking+.47*tension,braking,
      blend(returning?.25:1,returning?1:.25,daylight));
    pose(bird,body,frame,maps,route,elapsed,returning,settings,accent);
    const fieldShot=c.cam>=5&&c.cam<=10;
    const cameraTime=live&&elapsed<0 ? max(-3.75,elapsed-2*smooth(-elapsed/windup)) : elapsed;
    if(fieldShot)orbit(t,c.cam-5,tension,accent,frame.rush);
    else cameraMove(camera,frame,cameraTime,returning,c.cam===11?2:c.cam);
    trail(camera,frame,dt,frame.rush);
    bird.halo.quaternion.copy(camera.quaternion);
    atmosphere(camera,0,tau*(t%60)/60);
    const encounter=elapsed-route.encounter;
    route.sample(route.encounter,origin);
    origin.y+=5.3;
    origin.sub(swarm);
    const r=origin.length();
    const orbital=atan2(origin.z,origin.x*cos(tilt)-origin.y*sin(tilt))+max(0,encounter)*sqrt(muSwarm/r**3);
    u.wake.value.set(r*cos(tilt)*cos(orbital),-r*sin(tilt)*cos(orbital),r*sin(orbital));
    u.surge.value=ramp((encounter+1.01)/1.182)*(1-ramp((encounter-3.2)/4.37));
    u.edge.value=max(0,encounter+.671)*13.746;
    u.seconds.value=t;
    u.bird.value.copy(frame.anchors[0]);
    u.light.value.set(.705,.319-.391*ramp((elapsed-17)/5.3)*Number(!returning)
      -.391*(1-ramp(elapsed/5.44))*Number(returning),-.681).normalize();
    u.travel.value.copy(frame.velocity);
    u.wind.value.copy(maps.u.drift.value);
    u.heat.value=.73+.626*c.level+.19*c.beat+.358*accent;
    u.flame.value=1.172+.83*accent;
    u.beat.value=exp(-age*.84);
    u.pulse.value=53+min(190,age*49.71);
    u.front.value=frame.landing*9;
    u.touch.value=frame.there?ramp(frame.landing/.241)*(1-ramp((frame.landing-1.042)/1.192)):0;
    u.pixel.value=2*Math.tan(camera.fov*PI/360)/(ctx.height*(ctx.post.scale??1));
    const plume=ramp(frame.velocity.length()/6)*(.048+.056*frame.power+.135*frame.rush+.025*c.bass);
    field.advance(dt,frame.anchors,plume,frame.touch,hits.drop?.352:hits.shock?.063:0,frame.position);
    ctx.post.exposure=.867+.51*c.intensity+.09*accent;
    ctx.post.bloom.strength=.238+.048*frame.rush+.061*accent;
  }
  return {update,frame,body,bird,field};
}
