import * as T from "three/webgpu";

const { PI, sin, cos, min, max, exp, sqrt, hypot, atan2, floor }=Math;
const TAU=2*PI;
export const radius=30;
const stepAngle=TAU/48;
const base=sqrt(radius*radius-1.08**2);
const grip=.2;
const scale=3.75;
const Y=new T.Vector3(0,1,0);

export function ramp(x) {
  x=min(1,max(0,x));
  return x*x*(3-2*x);
}

function smooth(x) {
  x=min(1,max(0,x));
  return x*x*x*(10+x*(6*x-15));
}

function stride(leg,steps,height,shift,load,foot,lift,support){
  const {s,sole,lower,upper}=leg;
  const p=(steps+(s<0?1:0)+2)%2;
  const swing=max(0,(p-1.1)/.9);
  const angle=(.55-p+2*smooth(swing))*stepAngle;
  const hold=load*ramp((swing-.23)/.56)*(1-ramp((swing-1+grip/(.9*scale))/(grip/(.9*scale))));
  const rise=(1.27*sin(PI*swing)**2+hold*2.24)*support;
  const x=base*sin(angle),y=base*cos(angle)-radius,z=s*1.08;
  const tilt=-angle+(-.356*sin(TAU*swing)+hold*.246)*support;
  foot.value.set(x,y,z);
  lift.value=rise;
  sole.position.set(x,y+rise,z);
  sole.rotation.z=tilt;
  const ax=x-.541*sin(tilt),ay=y+rise+.541*cos(tilt);
  const dx=ax-shift,dy=ay-height,d=hypot(dx,dy);
  const a=(2.8**2-3.06**2+d*d)/(2*d);
  const h=sqrt(max(0,2.8**2-a*a));
  const kx=shift+(a*dx+h*dy)/d,ky=height+(a*dy-h*dx)/d;
  upper.position.set(shift,height,z);
  lower.position.set(kx,ky,z);
  upper.rotation.z=atan2(kx-shift,height-ky);
  lower.rotation.z=atan2(ax-kx,ky-ay);
}

function spread(wing,phase,age,load,energy,engine){
  const {shoulder,upper,lower,wrist,leaves,s}=wing;
  const delay=s===1?.57:.19;
  const time=age-delay;
  const open=ramp(time/1.71)*(1-ramp((time-5.32)/3.7));
  const braced=load*(1-ramp(max(0,time)/1.18));
  const strength=s===1?.51+.49*energy:.709+.291*energy;
  const flutter=sin(phase*2-.46)+(engine?2.4*engine.stroke*sin(engine.phase):0);
  const push=open*strength+(engine?.spread??0)*.55+(engine?.flash??0)*.49;
  const rise=sin(max(0,time)*3.48)*open*exp(-max(0,time-1.25)*.79);
  upper.rotation.set(s*(.063-.13*push),s*(.166+1.147*push),.056-.463*push-.168*braced+.05*flutter-.089*rise);
  lower.rotation.set(s*.084,s*(2.59-2.131*push),-.096+.257*push+.121*braced);
  shoulder.updateMatrixWorld(true);
  wrist.getWorldPosition(Y);
  shoulder.worldToLocal(Y);
  for(let i=0;i<leaves.length;i++){
    const leaf=leaves[i],k=i/(leaves.length-1);
    const clock=time-.076*(11-i);
    const a=max(0,clock);
    const fan=strength*ramp(a/2.04)*(1-ramp((a-5.18)/3.59))+(engine?.spread??0)*.45+.26*(engine?.flash??0);
    const recoil=sin(3.12*a)*fan*exp(-max(0,a-1.946)*.69);
    leaf.position.set(Y.x,Y.y+.25-.5*k,Y.z+s*(.55-k)*.89);
    const sweep=s===1?1.622-1.591*k:2.219-1.646*k;
    leaf.rotation.set(s*(.105+.183*k+.29*fan),s*(.036-.106*k+fan*sweep+.049*recoil),
      -.07+.257*k+.029*sin(phase*2-.271*i)+fan*(-.561+1.297*k)-.28*braced-.124*recoil);
  }
}

export function drive(bird,world,u,post){
  const live=Boolean(globalThis.__TAURI__?.core?.invoke)||new URLSearchParams(globalThis.location?.search).has("live");
  let age=32,tension=0,kick=0,charge=0,previousLoad=0;
  let side=1,stance=0,contact=0;
  const {hull,skull,frame,jaw,feathers,wings,legs,hub,cradle,gear,shutter,ball,halo,orbit}=bird;
  return (f,camera)=>{
    const {dt,c,hits}=f;
    const engine=post.engine;
    engine?.advance(dt,c,hits,.41+.38*tension+.21*c.stride,0,.63+.37*cos(f.t*TAU/60-1.047));
    const t=(engine?.gait??f.t)%60;
    const steps=(t-grip)/scale;
    const phase=steps*PI,cycle=t*TAU/60;
    const turn=steps*stepAngle;
    const energy=c.energy??.3,beat=c.beat??0;
    if(hits.drop){
      age=0;
      charge=ramp((max(energy,live?(f.peak?.drop??0):0)-.45)/.46);
      previousLoad=tension;
      const landing=t/scale;
      side=floor(landing)%2===0?1:-1;
      stance=landing-floor(landing);
    }else{
      if(engine&&age<grip&&age+dt>=grip){
        contact=engine.gait;
        side=floor((contact-grip)/scale)%2===0?1:-1;
        stance=(contact-grip)/scale-floor((contact-grip)/scale);
      }
      age+=dt;
    }
    kick=hits.hit ? 1 : hits.shock&&!hits.drop ? .52*(f.peak?.shock??1) : kick*exp(-6*dt);
    tension+=((c.build??0)-tension)*(1-exp(-6.7*dt));
    const load=max(tension,previousLoad*(1-ramp((age-grip)/1.41)));
    const eclipse=max(engine?.shutter??0,ramp((tension-.18)/.749),previousLoad*(1-ramp((age-.101)/.51)));
    const release=max(0,age-grip);
    const glow=ramp(release/.115)*exp(-1.24*release);
    const bounce=ramp(release/.441)*(1-ramp((release-.514)/1.453));
    const pressure=sin((steps-floor(steps))*TAU)*exp(-(steps-floor(steps))*5.05);
    const roll=sin(phase-.395);
    const support=engine?ramp(engine.pressure/.12):1;
    const height=5.254-.155*cos(phase*2)-.472*load-.604*pressure-.872*bounce-.34*(1-support);
    const shift=-.185*sin(2*phase)-.29*load+1.02*bounce;
    const pitch=ramp((release-.085)/.43)*(1-ramp((release-.59)/1.081));
    const gust=ramp((age-.47)/2.61)*(1-ramp((age-5.71)/4.05))*(.37+.63*charge);
    stride(legs[0],steps,height,shift,load,u.footA,u.liftA,support);
    stride(legs[1],steps,height,shift,load,u.footB,u.liftB,support);
    u.ageA.value=(steps+3)%2*scale;
    u.ageB.value=(steps+2)%2*scale;
    frame.position.set(shift,height,0);
    hull.rotation.set(.054*roll-.059*load,.087*cos(phase),-.047*sin(2*phase+.303)+.119*load-.204*pitch);
    skull.rotation.set(.052*cos(phase),-.174+.147*sin(phase*.5+.69)+.081*gust,
      .074*sin(phase*2-.994)-.141*pressure-.278*eclipse-.123*pitch+.149*gust);
    skull.rotation.z+=(engine?.head??0)+.039*(engine?.breath??0);
    jaw.rotation.z=-.052*beat-.151*glow-.027*gust-.36*(engine?.flash??0);
    hub.rotation.z=-.058*sin(phase*2-.5)+.044*load;
    cradle.rotation.z=.103*sin(phase*2-1.22)*(1-eclipse)+.264*sin(4.68*release)*exp(-.876*release);
    shutter.rotation.z=.511*eclipse-.228*pitch+.041*cos(phase);
    for(let i=0;i<12;i++)shutter.children[i].rotation.z=i*TAU/12-(1-eclipse)*1.138;
    gear.rotation.z=(engine?.rotor??phase*.5)+.921*load;
    orbit.rotation.set(.88+.371*cos(phase),.324+.119*sin(cycle*3),phase+1.311*load);
    ball.scale.setScalar(1-.418*eclipse+.106*glow+.017*beat+.08*(engine?.beat??0));
    ball.rotation.set(.13*sin(phase),cycle*2,cycle*3);
    ball.getWorldPosition(u.sun.value);
    halo.position.copy(u.sun.value);
    for(let i=0;i<3;i++){
      feathers[i].rotation.z=.013+i*(.198+.106*load)-.223*load+.054*sin(phase*2-.641*i-.768)
        +.242*sin(max(0,5.81*release-.591*i))*exp(-1.036*release)+.091*gust;
    }
    for(let i=0;i<2;i++)spread(wings[i],phase,age,load,charge,engine);
    const impact=(.55-stance-(engine?engine.gait-contact:release)/scale)*stepAngle;
    u.impact.value.set(base*sin(impact),base*cos(impact),1.08*side).normalize();
    u.distance.value=age>grip+.034?(.771+release*(5.24+1.12*charge)):-10;
    u.arc.value=ramp((release-.07)/.61)*(1-ramp((release-3.63)/3.62));
    const dawn=.5+.5*cos(cycle-1.047);
    const sunlight=.047+.98*dawn;
    const pressureLight=.134*(c.bass??0)+.078*beat+.27*kick;
    const heat=.973+.294*(c.level??.5)+pressureLight+.263*(c.drop_env??0)+.77*glow;
    u.heat.value=heat;
    u.day.value=sunlight;
    u.light.value=(.397+.577*sunlight+.081*heat)*(1-.403*eclipse);
    u.key.value.set(.86,.242+.38*dawn+.176*sin(2*cycle),.646+.351*sin(cycle)).normalize();
    const hue=(c.hue??0)*TAU;
    u.lamp.value.set(1.87+.21*sin(hue),.622+.165*sin(hue),.121+.36*(1-cos(hue)))
      .multiplyScalar((1-.973*eclipse)*heat);
    u.time.value=cycle;
    u.gust.value=gust;
    u.pulse.value=glow+.36*kick;
    u.eclipse.value=eclipse;
    u.drift.value.set(cos(cycle*3),sin(cycle*3));
    post.exposure=(.754+(c.intensity??.5)*.588+(c.strobe??0)*1.744+.117*glow)
      *(.77+.23*dawn)*(1-.31*eclipse);
    post.bloom.strength=.242+.067*load+.112*glow;
    const follow=live?max(load,ramp(age/1.52)*(1-ramp((age-6.32)/3.91))):0;
    direct(camera,t,(c.cam??0)%4,phase,glow,kick,load,bounce,gust,height,follow);
    halo.quaternion.copy(camera.quaternion);
    world(camera,turn,cycle);
  };
}

const path=[
  [0,31.94,.274,.136,-.285,6.12,.006],
  [2.67,29.44,.421,.058,.031,5.972,-.02],
  [5.72,16.64,.43,.043,.322,3.05,-.046],
  [7.55,15.35,.291,.061,.681,2.173,-.028],
  [8.16,16.571,.252,.069,1.383,3.62,-.009],
  [9.47,18.123,.206,.093,1.846,7.903,.009],
  [10.685,17.615,.173,.067,1.074,8.492,.021],
  [12.06,21.38,.117,.088,.624,8.052,.026],
  [14.851,30.385,.206,.122,-.023,5.95,.018],
  [15.94,31.611,.333,.185,.104,5.74,-.013],
  [18.374,37.387,.583,.378,-1.093,5.681,-.052],
  [21.74,48.683,.793,.571,-.401,4.167,-.068],
  [24.53,44.896,.568,.438,-.062,4.481,-.03],
  [27.26,22.51,.013,.146,-.367,7.424,.024],
  [29.411,15.972,-.14,.018,-.343,9.102,.042],
  [30.672,15.954,-.046,-.017,-.012,9.098,.031],
  [33.028,10.333,.417,.072,2.74,8.746,-.037],
  [34.368,10.86,.592,.095,2.838,8.842,-.039],
  [37.47,29.667,.71,.136,.117,6.108,-.014],
  [40.23,32.807,.598,.153,-.06,6.061,.018],
  [43.764,31.119,.221,.071,-.431,5.892,.027],
  [45.127,31.331,.233,.121,-.41,5.921,.016],
  [46.48,34.048,.467,.257,-.713,5.65,-.018],
  [48.958,42.627,.868,.338,-1.621,5.97,-.039],
  [51.27,43.38,.973,.207,-1.309,5.633,-.012],
  [54.347,39.159,.68,.09,-.78,5.592,.014],
  [57.56,34.287,.359,.114,-.506,6.035,.023],
  [60,31.94,.274,.136,-.285,6.12,.006]
];
const shot=new Float64Array(7);
function track(t){
  let j=0;
  while(t>path[j+1][0])j++;
  const a=path[j],b=path[j+1],len=path.length;
  const l=path[j===0?len-2:j-1],r=path[j===len-2?1:j+2];
  const span=b[0]-a[0],u=(t-a[0])/span;
  for(let i=1;i<7;i++){
    const left=span*(b[i]-l[i])/(b[0]-l[0]+(j===0?60:0));
    const right=span*(r[i]-a[i])/(r[0]-a[0]+(j===len-2?60:0));
    shot[i]=a[i]+(b[i]-a[i])*u*u*(3-2*u)+u*(1-u)*((1-u)*left-u*right);
  }
}

function direct(cam,t,preset,phase,glow,kick,load,bounce,spread,height,follow){
  track(t%60);
  let d=shot[1],a=shot[2],e=shot[3],x=shot[4],y=shot[5],bank=shot[6];
  if(preset===1||preset===0&&follow>0){
    const w=preset===1?1:follow;
    d+=w*(32.2+9.5*spread-d);
    a+=w*(.236+.101*sin(phase*.25)+.631*spread-a);
    e+=w*(.143+.122*spread-e);
    x+=w*(-.32-.84*spread-x);
    y+=w*(6.1-.32*load-.47*bounce-y);
    bank*=1-w;
  }else if(preset===2){
    d=16.115+13.16*max(load,spread); a=.223+.186*sin(phase*.5); e=.027+.1*spread;
    x=.318; y=height+3.76-max(load,spread)*2.37; bank=.026*cos(phase*.5);
  }else if(preset===3){
    d=41.262; a=.813+.424*sin(phase*.25); e=.394+.192*cos(phase*.25);
    x=-1; y=4.81; bank=-.023;
  }
  const shake=sin(t*31.6)*glow;
  cam.position.set(x+d*sin(a)*cos(e),y+d*sin(e)+.072*shake,d*cos(a)*cos(e));
  cam.lookAt(x,y+.037*shake,0);
  cam.rotateZ(bank);
  cam.fov=27.48+.82*glow+.84*kick;
  cam.updateProjectionMatrix();
}
