import * as T from "three/webgpu";
import {
  Fn, abs, atan, attribute, cameraPosition, cameraViewMatrix, cameraWorldMatrix, clamp, cos, dot,
  exp, float, floor, fract, fwidth, length, max, min, mix, normalize, normalWorld, positionGeometry,
  positionWorld, pow, sin, smoothstep, texture, uniform, uv, varyingProperty, vec2, vec3, vec4
} from "three/tsl";
import * as paths from "./paths.js";

const families={
  armillary:[0xffcd77,0xff531c,0xfff1cc,0x924d24],
  magnetar:[0x39f9ff,0x5049ff,0xd9ffed,0x24549d],
  roche:[0xffca89,0xff396a,0xc7f6ff,0xa54283],
  superbloom:[0xff712e,0xbd2372,0xffe39b,0x993956]
};

export function lighting(name,random){
  const size=512;
  const data=Uint8Array.from({length:size*size*4},()=>random()*256);
  const noise=new T.DataTexture(data,size,size,T.RGBAFormat);
  noise.magFilter=T.LinearFilter;
  noise.wrapS=noise.wrapT=T.RepeatWrapping;
  noise.minFilter=T.LinearMipmapLinearFilter;
  noise.generateMipmaps=true;
  noise.needsUpdate=true;
  const [gold,smoke,ice,tint]=families[name].map(c=>vec3(...new T.Color(c).toArray()));
  return {gold,smoke,ice,tint,noise,path:paths[name],u:{
    sun:uniform(new T.Vector3()),satellite:uniform(new T.Vector3()),worldPx:uniform(0),
    phase:uniform(0),wind:uniform(0),precession:uniform(0),open:uniform(0),build:uniform(0),
    bass:uniform(0),flare:uniform(0),heat:uniform(0),intensity:uniform(1),pulse:uniform(0)
  }};
}

const inverse=x=>float(1).sub(x);
const gaussian=x=>exp(x.mul(x).negate());

function strata(noise,p){
  const broad=texture(noise,p.mul(.0121)).toVar();
  const rough=texture(noise,p.mul(.0483).add(broad.xy.mul(.004))).toVar();
  const grit=texture(noise,p.mul(.1932).add(rough.xy.mul(.019))).toVar();
  const dust=texture(noise,p.mul(.787)).toVar();
  return broad.x.mul(.425).add(rough.y.mul(.286)).add(grit.z.mul(.197)).add(dust.z.mul(.092));
}

export function world(scene,look,small=false){
  const {gold,smoke,ice,tint,u,noise}=look;
  const r=small?.418:1;
  const center=small?u.satellite:vec3(0);
  const rock=new T.MeshBasicNodeMaterial();
  rock.colorNode=Fn(()=>{
    const v=normalize(cameraPosition.sub(positionWorld));
    const n=normalize(normalWorld);
    const p=uv().mul(vec2(7,3.5));
    const ground=strata(noise,p);
    const ridge=strata(noise,p.add(ground.mul(.183)).mul(1.479));
    const terminator=dot(n,u.sun).add(ridge.sub(.5).mul(.057)).toVar();
    const light=smoothstep(-.032,.334,terminator);
    const face=max(.0,dot(n,v));
    const outer=exp(face.mul(-18.4));
    const lava=gaussian(ground.add(ridge.mul(.196)).sub(.643).mul(89.94));
    const rock=mix(tint,smoke,ground).mul(ground.mul(.328).add(.082));
    const dark=tint.mul(.00198).add(rock.mul(.0086));
    const ember=gold.mul(lava).mul(smoothstep(.382,.619,ridge)).mul(.983).mul(u.flare.add(.148));
    const hot=mix(smoke,gold,smoothstep(.022,.383,terminator));
    const crescent=hot.mul(ground.mul(.64).add(.093)).add(rock).add(ember).mul(light);
    const blaze=mix(gold,ice,clamp(terminator.mul(2.62))).mul(outer.mul(4.84).add(.421))
      .mul(smoothstep(-.039,.51,terminator));
    const arc=gold.mul(pow(clamp(terminator.add(.137)),4.5)).mul(11.53);
    const rim=tint.mul(outer).mul(.078);
    return dark.add(rim).add(crescent.add(blaze).add(arc).mul(u.intensity).mul(small?.472:1));
  })();
  const disc=new T.Group();
  const body=new T.Mesh(new T.SphereGeometry(r,192,128),rock);
  disc.add(body);
  const air=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,side:T.BackSide});
  air.colorNode=Fn(()=>{
    const view=normalize(positionWorld.sub(cameraPosition));
    const offset=cameraPosition.sub(center);
    const n=offset.sub(view.mul(dot(view,offset)));
    const h=max(0,length(n).div(r).sub(1)).toVar();
    const side=dot(normalize(n),u.sun);
    const dawn=smoothstep(-.072,.648,side);
    const edge=mix(smoke,ice,dawn.mul(.854)).mul(exp(h.mul(-137)).mul(1.42));
    const halo=gold.mul(exp(h.mul(-25.1))).mul(.326);
    const wide=tint.mul(exp(h.mul(-5.76))).mul(.212);
    const streak=ice.mul(pow(max(.0,side),6.19)).mul(gaussian(h.mul(64))).mul(22);
    return edge.add(halo).add(wide).add(streak).mul(dawn.add(.008)).mul(inverse(smoothstep(.24,.59,h)))
      .mul(u.intensity).mul(u.flare.mul(1.54).add(1)).mul(small?.426:1);
  })();
  const haze=new T.Mesh(new T.SphereGeometry(r*1.63,128,80),air);
  disc.add(haze);
  scene.add(disc);
  return disc;
}

export function sky(scene,look){
  const {noise,tint,ice}=look;
  const material=new T.MeshBasicNodeMaterial({side:T.BackSide,depthWrite:false});
  material.colorNode=Fn(()=>{
    const view=normalize(positionWorld.sub(cameraPosition));
    const dir=vec2(atan(view.x,view.z.negate()),view.y);
    const cloud=strata(noise,dir.mul(3.463));
    const veil=gaussian(dir.y.add(dir.x.mul(.421)).sub(cloud.mul(.211)).mul(6.091));
    const glow=tint.mul(pow(cloud,3.58)).mul(veil.mul(.024).add(.007));
    const p=dir.mul(203.61);
    const star=texture(noise,floor(p).add(.5).div(512)).level(0);
    const d=fract(p).sub(star.gb.mul(.771).add(.119));
    const kernel=exp(dot(d,d).negate().div(max(.003,fwidth(p.y).mul(.051))));
    const spark=ice.mul(kernel).mul(smoothstep(.946,1,star.a)).mul(star.r.mul(.851).add(.034));
    return glow.add(spark).add(vec3(.00012,.000137,.00021));
  })();
  const stars=new T.Mesh(new T.SphereGeometry(91,80,60),material);
  stars.renderOrder=-4;
  scene.add(stars);
  return stars;
}

export function particles(scene,look,random){
  const count=131072;
  const geometry=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(2,2));
  const dimensions=new Float32Array(count*4);
  const offsets=new Float32Array(count*4);
  const shape=new Float32Array(count*4);
  for(let i=0;i<count*4;i++){
    dimensions[i]=random();
    offsets[i]=(random()+random()+random()-1.5)*1.15;
    shape[i]=random();
  }
  geometry.setAttribute("orbitSeed",new T.InstancedBufferAttribute(dimensions,4));
  geometry.setAttribute("jitter",new T.InstancedBufferAttribute(offsets,4));
  geometry.setAttribute("shapeSeed",new T.InstancedBufferAttribute(shape,4));
  geometry.instanceCount=count;
  const {u,path,gold,ice,smoke}=look;
  const a=attribute("orbitSeed","vec4");
  const b=attribute("jitter","vec4");
  const c=attribute("shapeSeed","vec4");
  const material=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending});
  const lit=varyingProperty("vec3","vLight"),form=varyingProperty("vec3","vForm");
  material.positionNode=Fn(()=>{
    const {position,gain,heat,emission}=path(u,a,b,c);
    const p=position.toVar();
    const eye=cameraViewMatrix.mul(vec4(p,1)).xyz.toVar();
    const depth=max(.12,eye.z.negate());
    const pixel=depth.mul(u.worldPx);
    const radius=float(.00152).add(pow(a.w,3.64).mul(.0043)).add(pow(a.w,91).mul(.0131));
    const extent=min(max(radius,pixel.mul(1.456)),pixel.mul(17));
    const visibility=min(1,pow(radius.div(extent),1.84));
    const align=dot(p,u.sun);
    const separation=length(p.sub(u.sun.mul(align)));
    const shadow=mix(.072,1,max(smoothstep(.854,1.061,separation),smoothstep(-.07,.14,align)));
    const light=dot(normalize(p),u.sun).mul(.5).add(.5);
    const glow=pow(light,3.61).mul(1.671).add(.24);
    const focus=mix(.398,1,smoothstep(-3.135,.371,p.z));
    const grain=pow(c.w,4).mul(1.473).add(.273);
    const flare=gaussian(length(p).sub(u.pulse).mul(6.18)).mul(u.flare).mul(1.14);
    const power=gain.mul(glow).add(emission).mul(grain).mul(focus).add(flare).mul(u.intensity)
      .div(float(1).add(u.flare.mul(.249).mul(inverse(smoothstep(.77,.981,a.w)))))
      .mul(shadow).mul(visibility).mul(.861);
    const tone=clamp(heat.mul(.784).add(c.w.mul(.254)).add(u.heat));
    const color=mix(mix(smoke,gold,smoothstep(.09,.772,tone)),ice,smoothstep(.728,1.112,tone));
    lit.assign(color.mul(power));
    form.assign(vec3(a.w,c.w,abs(radius.div(pixel))));
    const spin=c.y.mul(6.283).add(u.phase.mul(float(1).add(floor(a.y.mul(3)))));
    const alignView=atan(eye.y,eye.x).add(1.571);
    const angle=mix(alignView,spin,smoothstep(.856,.985,a.w));
    const part=positionGeometry.xy.mul(extent).mul(vec2(float(1).add(u.flare.mul(.733)).add(c.x.mul(.624)),1));
    const ortho=vec2(part.x.mul(cos(angle)).sub(part.y.mul(sin(angle))),part.x.mul(sin(angle)).add(part.y.mul(cos(angle))));
    return p.add(cameraWorldMatrix.mul(vec4(ortho,0,0)).xyz);
  })();
  material.colorNode=Fn(()=>{
    const d=uv().sub(.5).mul(2);
    const d2=dot(d,d);
    const dist=max(abs(d.y).mul(.897).add(abs(d.x).mul(.381)),abs(d.x).mul(.834).sub(d.y.mul(.217)));
    const edge=smoothstep(.802,.994,form.x).mul(smoothstep(1.63,4.81,form.z));
    const bevel=gaussian(dist.sub(.666).mul(16)).mul(.61);
    const chipped=inverse(smoothstep(.563,.791,dist)).mul(mix(.241,1,smoothstep(-.13,.152,d.y.add(d.x.mul(.584))))).add(bevel);
    const opacity=mix(exp(d2.mul(-3.42)),chipped,edge).mul(inverse(smoothstep(.811,1,d2)));
    return lit.mul(opacity);
  })();
  const field=new T.Mesh(geometry,material);
  field.frustumCulled=false;
  field.renderOrder=3;
  scene.add(field);
}
