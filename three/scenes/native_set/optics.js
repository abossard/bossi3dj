import * as T from "three/webgpu";
import {Fn,Loop,abs,clamp,dot,exp,float,floor,interleavedGradientNoise,ivec2,log2,luminance,max,min,
  mix,pow,screenCoordinate,smoothstep,step,texture,textureLoad,uniform,uniformArray,uv,vec2,vec3,vec4} from "three/tsl";

const inverse=x=>float(1).sub(x);
const stocks=[
  [[1,1,1],[1,1,1],1,1],
  [[.63,1.08,1.23],[1.18,1.036,.83],1.08,1.04],
  [[.31,.89,1.41],[.73,1.31,1.44],.91,1.08],
  [[.38,1.17,1.02],[1.51,.86,.49],.84,1.14],
  [[1.68,.084,.21],[1.73,.44,.16],.23,1.16],
  [[.93,.96,1.03],[1.08,1.04,.97],0,1.21],
  [[.58,.36,1.66],[1.53,.67,1.33],1.25,1.11],
  [[.36,1.23,.97],[1.24,1.34,.61],.87,1.06]
];

function pass(fragment){
  const material=new T.NodeMaterial();
  material.depthTest=false;
  material.depthWrite=false;
  material.fragmentNode=Fn(fragment)();
  return new T.QuadMesh(material);
}

export function optics(ctx,root,camera){
  const {renderer,width,height}=ctx;
  const source=new T.RenderTarget(width,height,{type:T.HalfFloatType,samples:4,
    depthTexture:new T.DepthTexture(width,height,T.UnsignedIntType)});
  const buffer=(scale)=>new T.RenderTarget(Math.floor(width/scale),Math.floor(height/scale),
    {type:T.HalfFloatType,depthBuffer:false});
  const half=buffer(2),blur=buffer(2),low=buffer(8),glass=buffer(2);
  const lamp=new T.RenderTarget(2,2,{type:T.HalfFloatType,depthBuffer:false});
  const hot=texture(lamp.texture);
  half.texture.generateMipmaps=true;
  half.texture.minFilter=T.LinearMipmapLinearFilter;
  const image=texture(source.texture),scatter=texture(low.texture);
  const disk=texture(half.texture),soft=texture(blur.texture),reflection=texture(glass.texture);
  const pixel=vec2(1/width,1/height);
  const taps=Array.from({length:32},()=>new T.Vector2());
  const offsets=uniformArray(taps);
  const planes=uniform(new T.Vector4(1,1,1,1)),near=uniform(.1),far=uniform(1200),stop=uniform(0),grid=uniform(1);
  const light=uniform(new T.Vector3(.5,.5,0)),clock=uniform(0);
  const footprint=uniform(1);
  const shadows=uniform(new T.Vector3(1,1,1)),highlights=uniform(new T.Vector3(1,1,1));
  const stockSat=uniform(1),stockContrast=uniform(1),balance=uniform(new T.Vector3(1,1,1));
  const u={};
  for(const r of ctx.rows)u[r.name]=uniform(r.default);
  const bounds=(point,margin)=>{
    const origin=floor(point.mul(grid)).div(grid);
    return p=>clamp(p,origin.add(pixel.mul(margin)),origin.add(float(1).div(grid)).sub(pixel.mul(margin)));
  };
  const relativeDepth=coord=>{
    const index=ivec2(clamp(coord.mul(vec2(width,height)),vec2(0),vec2(width-1,height-1)));
    const z=textureLoad(source.depthTexture,index,0).r;
    const right=step(.5,coord.x);
    const plane=mix(mix(planes.x,planes.y,right),mix(planes.z,planes.w,right),step(.5,coord.y));
    return plane.mul(mix(float(1).div(near),float(1).div(far),z));
  };
  const prepare=pass(()=>{
    const p=uv(),depth=relativeDepth(p);
    const coc=clamp(inverse(depth).mul(stop),-28,28);
    return vec4(min(image.sample(p).rgb,vec3(45)),coc);
  });
  const aperture=pass(()=>{
    const p=uv(),edge=bounds(p,1.02);
    const center=disk.sample(p).toVar(),radius=abs(center.a).toVar();
    const scale=pixel.mul(max(.25,radius));
    const lod=log2(max(1,radius.mul(.151))).toVar();
    const sum=vec4(center.rgb.mul(.12),.12).toVar();
    for(let j=0;j<taps.length;j++){
      const sample=disk.sample(edge(p.add(offsets.element(j).mul(scale)))).level(lod).toVar();
      const depthWeight=inverse(smoothstep(.6,3.9,center.a.sub(sample.a)));
      const weight=depthWeight.mul(min(3.8,luminance(sample.rgb).mul(.51).add(1)));
      sum.addAssign(vec4(sample.rgb,1).mul(weight));
    }
    return vec4(sum.rgb.div(sum.a),radius);
  });
  const reduce=pass(()=>{
    const p=uv(),edge=bounds(p,1.03);
    const total=vec3(0).toVar();
    for(const x of [-3,1])for(const y of [-3,1]){
      const sample=disk.sample(edge(p.add(vec2(x+1,y+1).mul(pixel)))).rgb;
      total.addAssign(min(sample,vec3(9)));
    }
    return vec4(total.mul(.25),1);
  });
  const meter=pass(()=>{
    const tile=floor(uv().mul(grid));
    const sum=vec4(0).toVar();
    Loop(240,({i})=>{
      const p=vec2(i.mod(20),floor(float(i).div(20))).add(.5).div(vec2(20,12));
      const e=luminance(scatter.sample(tile.add(p).div(grid)).level(0).rgb);
      const weight=pow(clamp(e.mul(.62)),3);
      sum.addAssign(vec4(p.mul(weight),e.mul(weight),weight));
    });
    return vec4(sum.xyz.div(max(sum.w,.00001)),1);
  });
  const lens=pass(()=>{
    const p=uv(),edge=bounds(p,4.01);
    const fog=vec3(0).toVar(),ray=vec3(0).toVar();
    for(let i=-5;i<=5;i++){
      const weight=Math.exp(-Math.abs(i)*.54);
      const q=p.add(vec2(.0043*i*Math.abs(i),0).div(grid));
      const sample=scatter.sample(edge(q)).rgb;
      ray.addAssign(sample.mul(smoothstep(.49,2.4,luminance(sample))).mul(weight));
    }
    for(let i=0;i<8;i++){
      const a=i*Math.PI*.25;
      const tap=edge(p.add(pixel.mul(vec2(Math.cos(a),Math.sin(a))).mul(9+(i%2)*6)));
      fog.addAssign(scatter.sample(tap).rgb.mul(.125));
    }
    const scene=disk.sample(p).rgb;
    const halo=max(vec3(0),fog.sub(scene)).mul(vec3(1.52,.198,.046)).mul(u.halation.mul(.53));
    const diffusion=fog.mul(u.diffusion).mul(.64).mul(smoothstep(.047,1.96,luminance(fog)));
    const tile=floor(p.mul(grid));
    const local=p.mul(grid).sub(tile);
    const measured=hot.sample(tile.add(.5).mul(.5)).xyz;
    const projected=mix(measured.xy,light.xy,light.z);
    const key=scatter.sample(clamp(light.xy,vec2(0),vec2(1))).rgb;
    const lit=mix(smoothstep(.18,1.31,measured.z).mul(.55),smoothstep(.39,1.43,luminance(key)),light.z)
      .mul(footprint).toVar();
    const flare=local.sub(projected).mul(vec2(width/height,1)).div(max(footprint,.25));
    const distance=flare.length();
    const cross=exp(abs(flare.y).mul(-368)).mul(exp(abs(flare.x).mul(-9.2))).mul(lit);
    const ghosts=vec3(0).toVar();
    for(const [k,r,tint] of [[.61,.027,[.083,.41,.61]],[-.42,.049,[.27,.13,.044]],[-1.19,.102,[.062,.22,.157]]]){
      const d=local.sub(.5).sub(projected.sub(.5).mul(k)).mul(vec2(width/height,1)).length().div(r);
      const disk=inverse(smoothstep(.31,1.34,d)).mul(.41).add(exp(abs(d.sub(.89)).mul(-9)).mul(.19));
      ghosts.addAssign(vec3(...tint).mul(disk));
    }
    const glow=exp(distance.mul(-13.3)).mul(vec3(1.49,.76,.23));
    const arcs=ghosts.add(glow).mul(lit).mul(pow(u.flare,1.55));
    const lines=ray.mul(.132).add(vec3(.21,.52,1.07).mul(cross)).mul(u.streak);
    return vec4(halo.add(diffusion).add(arcs).add(lines),1);
  });

  const finish=pass(()=>{
    const p=uv(),edge=bounds(p,1.05);
    const center=floor(p.mul(grid)).add(.5).div(grid);
    const d=p.sub(center);
    const radius=dot(d,d).mul(grid.mul(grid));
    const coord=edge(p.add(d.mul(radius).mul(u.distortion.sub(.5)).mul(.43))).toVar();
    const delta=d.mul(u.fringe).mul(radius).mul(.026);
    const raw=image.sample(coord).rgb.toVar();
    const split=vec3(image.sample(edge(coord.add(delta))).r,raw.g,image.sample(edge(coord.sub(delta))).b);
    const focus=relativeDepth(coord).toVar();
    const diskSize=abs(inverse(focus).mul(stop));
    const softLight=soft.sample(coord);
    const defocus=mix(split,softLight.rgb,smoothstep(.37,2.61,diskSize));
    const lightInAir=smoothstep(.0008,.085,luminance(softLight.rgb).add(luminance(scatter.sample(coord).rgb)));
    const atmosphere=inverse(exp(pow(u.mist,1.79).mul(-.72).div(max(.23,focus)))).mul(lightInAir);
    const fog=vec3(.043,.091,.168).add(softLight.rgb.mul(.14));
    const hdr=mix(defocus,fog,atmosphere).add(reflection.sample(edge(coord)).rgb).toVar();
    const balanced=max(vec3(0),hdr.mul(balance).add(u.lift.sub(.5).mul(.087)));
    const contrast=pow(balanced.div(.18),vec3(u.contrast.mul(.88).add(.56))).mul(.18);
    const sat=mix(vec3(luminance(contrast)),contrast,u.saturation.mul(2));
    const base=max(sat,vec3(0)).toVar();
    const tint=mix(shadows,highlights,smoothstep(.03,.77,luminance(base)));
    const stock=pow(base.div(.18),vec3(stockContrast)).mul(.18);
    const grade=mix(vec3(luminance(stock)),stock,stockSat).mul(tint);
    const print=max(vec3(0),mix(base,grade,u.grade_mix));
    const top=max(0,luminance(print).sub(1));
    const roll=print.div(top.mul(u.shoulder).mul(.17).add(1));
    const fade=inverse(smoothstep(.033,.49,radius).mul(u.vignette).mul(.99));
    const grain=interleavedGradientNoise(screenCoordinate.xy.add(vec2(13,41).mul(clock))).sub(.5);
    const textureGrain=grain.mul(u.grain).mul(.247).mul(smoothstep(0,.24,luminance(roll)));
    const final=max(vec3(0),roll.mul(fade).add(textureGrain));
    return vec4(mix(image.sample(p).rgb,final,u.post),1);
  });
  const scene=new T.Scene();
  scene.add(finish);
  let lastIris=-1,lastStretch=-1;
  const target=new T.Vector3(),spot=new T.Vector3();
  function render(f,post){
    const {c}=f;
    const enabled=c.post===1;
    const count=c.scene===4?2:1;
    grid.value=count;
    camera.zoom=enabled?2**(c.zoom-.5):1;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    footprint.value=1;
    const cutaway=c.scene===0&&c.cam>=5&&c.cam<=10;
    const bird=post.bird&&!cutaway?post.bird:null;
    if(count===2){
      target.set(0,0,0);
      light.value.set(.5,.5,0);
    }else if(bird||post.study){
      if(bird)target.set(.48,1.76,.38).applyMatrix4(bird.hull.matrixWorld);
      else target.copy(post.emitter);
      spot.copy(post.emitter).project(camera);
      const radius=bird?bird.ball.scale.x:post.study.sun.scale.x;
      const distance=Math.max(.01,camera.position.distanceTo(post.emitter));
      footprint.value=Math.min(1,radius*camera.zoom/(distance*Math.tan(camera.fov*Math.PI/360)*.1));
      light.value.set(.5+.5*spot.x,.5-.5*spot.y,
        spot.z>0&&spot.z<1&&Math.abs(spot.x)<1&&Math.abs(spot.y)<1?1:0);
    }else{
      light.value.set(.5,.5,0);
      target.copy(post.emitter);
    }
    const subject=Math.max(camera.near*2,-target.applyMatrix4(camera.matrixWorldInverse).z);
    near.value=camera.near;far.value=camera.far;
    if(count===2)planes.value.copy(post.planes);
    else planes.value.setScalar(subject);
    planes.value.multiplyScalar(c.autofocus?1:2**(4*(c.focus-.5)));
    stop.value=enabled?c.aperture**2*48*camera.zoom/count:0;
    clock.value=Math.floor(f.t*24)%16384;
    for(const name in u)u[name].value=c[name];
    const stock=stocks[c.grade];
    shadows.value.fromArray(stock[0]);highlights.value.fromArray(stock[1]);
    stockSat.value=stock[2];stockContrast.value=stock[3];
    const kelvin=c.temperature-.5,magenta=c.tint-.5;
    balance.value.set(2**(kelvin*1.34+magenta*.38),2**(-magenta*.83),2**(-kelvin*1.34+magenta*.38));
    if(c.iris!==lastIris||c.anamorphic!==lastStretch){
      const blades=[0,6,8,5,4][c.iris];
      for(let i=0;i<taps.length;i++){
        const a=i*2.3999632297;
        const sector=2*Math.PI/blades;
        const iris=blades?Math.cos(Math.PI/blades)/Math.cos(a%sector-Math.PI/blades):1;
        const r=iris*Math.sqrt((i+.5)/taps.length);
        taps[i].set(r*Math.cos(a)/(1+.59*c.anamorphic),r*Math.sin(a)*(1+.57*c.anamorphic));
      }
      lastIris=c.iris;lastStretch=c.anamorphic;
    }
    if(enabled){
      ctx.post.exposure*=2**(4*(c.exposure-.5));
      ctx.post.bloom.strength*=c.bloom*(1.296+2.6*c.bloom);
      ctx.post.bloom.radius=c.bloom_radius;
      ctx.post.bloom.threshold*=.204+1.85*c.threshold;
    }
    const last=renderer.getRenderTarget();
    renderer.setRenderTarget(source);
    renderer.render(root,camera);
    renderer.setRenderTarget(half);prepare.render(renderer);
    renderer.setRenderTarget(blur);aperture.render(renderer);
    renderer.setRenderTarget(low);reduce.render(renderer);
    renderer.setRenderTarget(lamp);meter.render(renderer);
    renderer.setRenderTarget(glass);lens.render(renderer);
    renderer.setRenderTarget(last);
    return planes.value.x;
  }
  function dispose(){
    for(const target of [source,half,blur,low,glass,lamp])target.dispose();
    for(const pass of [prepare,aperture,reduce,meter,lens,finish])pass.material.dispose();
  }
  return {render,scene,camera:finish.camera,dispose};
}
