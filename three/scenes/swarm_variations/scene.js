import * as T from "three/webgpu";
import { lighting, particles, sky, world } from "./light.js";

const {sin,cos,PI,exp,min,max,tan}=Math;
const TAU=2*PI;
function ramp(x){
  x=min(1,max(0,x));
  return x*x*(3-2*x);
}

const directions={
  armillary:[7.451,2.372,.077,.256,-.075,.035,1.013],
  magnetar:[7.461,2.428,.069,.129,.025,.012,1.045],
  roche:[6.509,1.917,.26,.226,.841,.081,.891],
  superbloom:[7.32,4.267,.183,.118,-.132,.036,1.046]
};

export default {
  name:"swarm_variations",

  async init(ctx){
    const which=ctx.formation??new URLSearchParams(globalThis.location?.search).get("formation");
    const names=Object.hasOwn(directions,which)?[which]:Object.keys(directions);
    const scene=this.scene=new T.Scene();
    const camera=new T.PerspectiveCamera(36,ctx.width/ctx.height,.07,140);
    const layers=this.layers=names.map(name=>{
      const group=new T.Group();
      group.name=name;
      scene.add(group);
      const look=lighting(name,ctx.random);
      const stars=sky(group,look);
      const primary=world(group,look);
      const moon=name==="roche"?world(group,look,true):null;
      particles(group,look,ctx.random);
      return {group,stars,primary,moon,name,u:look.u,noise:look.noise};
    });
    if(layers.length>1)await ctx.renderer.compileAsync(scene,camera);
    for(const layer of layers)layer.group.visible=layer===layers[0];
    const post=ctx.post;
    post.bloom.threshold=.874;
    post.bloom.strength=.367;
    post.bloom.radius=.421;
    let age=24,tension=0,kick=0,index=0;
    this.animate=({t,dt,c,hits,peak})=>{
      if(hits.drop){
        age=0;
        layers[index].group.visible=false;
        index=(index+hits.drop)%layers.length;
        layers[index].group.visible=true;
      }else age+=dt;
      const {name,u,primary,stars,moon}=layers[index];
      const [distance,pull,elevation,angle,tx,ty,power]=directions[name];
      kick=hits.hit ? 1 : hits.shock&&!hits.drop ? .57*(peak?.shock??1) : kick*exp(-8.59*dt);
      tension+=((c.build??0)-tension)*(1-exp(-7.3*dt));
      const cycle=TAU*(t%15)/15;
      const build=tension*(1-ramp(age/.46)+ramp((age-1.58)/1.92));
      const flare=ramp(age/.138)*exp(-1.609*age);
      const arc=ramp(age/1.24)*(1-ramp((age-2.42)/3.89));
      const shock=ramp(age/.46)*(1-ramp((age-.79)/1.823));
      const open=arc+.104*shock;
      const beat=c.beat??0,energy=c.energy??.3;
      u.phase.value=cycle;
      u.precession.value=sin(cycle+.61);
      u.bass.value=.426*(c.bass??0)+.147*beat+.288*kick;
      u.wind.value=.216*sin(cycle*2)+.216*energy*sin(cycle)+.412*build;
      u.open.value=open;
      u.build.value=build;
      u.flare.value=flare+.381*(c.drop_env??0)+kick*.316;
      u.heat.value=.106*sin((c.hue??0)*TAU)+.03*beat+.076*build;
      u.intensity.value=power*(.743+.421*(c.level??.5)+.16*build+.432*flare+.253*kick);
      u.pulse.value=1.05+min(5,age*1.71);
      primary.rotation.set(.13*sin(cycle),cycle,.13);
      if(moon){
        u.satellite.value.set(2.614+.169*cos(cycle),.336+.69*sin(cycle-.751),.776*cos(cycle+.51)-.515);
        moon.position.copy(u.satellite.value);
        moon.rotation.y=-2*cycle;
      }
      const cam=(c.cam??0)%4;
      const wide=name==="superbloom"?.37*open+.63*ramp(open/.867):open;
      const range=distance+pull*wide+.364*shock+(c.breakdown??0)*.323;
      const d=range*(cam===1?1.14:cam===2?.719:1)+.163*cos(cycle+.04)-.438*build;
      const az=angle*sin(cycle-.341)+(cam===3?.57:cam===2?-.27:0);
      const el=elevation+.102*cos(cycle+.41)+(cam===3?-.398:cam===2?.146:0);
      camera.position.set(tx+sin(az)*d*cos(el),ty+sin(el)*d,d*cos(az)*cos(el));
      camera.lookAt(tx,ty,0);
      camera.rotateZ(.064*sin(cycle-.81)-.038*shock);
      camera.fov=36+.81*kick;
      camera.updateProjectionMatrix();
      stars.position.copy(camera.position);
      u.worldPx.value=2*tan(camera.fov*PI/360)/(ctx.height*(post.scale??1));
      const sunset=.341+.548*sin(cycle+.04)+.284*open;
      u.sun.value.set(-.622*cos(sunset),.622*sin(sunset),-.789).applyQuaternion(camera.quaternion).normalize();
      post.exposure=.874+.536*(c.intensity??.5)+.164*flare+.07*(c.strobe??0);
      post.bloom.strength=.346+.126*flare+.073*build;
    };
    return {scene,camera};
  },

  update(f){
    this.animate(f);
  },

  dispose(){
    this.scene.traverse(o=>{
      if(o.geometry)o.geometry.dispose();
      if(o.material)o.material.dispose();
    });
    for(const layer of this.layers)layer.noise.dispose();
    this.scene=this.layers=this.animate=null;
  }
};
