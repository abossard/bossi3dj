import * as T from "three/webgpu";
import {ivec2,positionGeometry,textureLoad,uv as screenUV,vec2,vec4} from "three/tsl";
import {meters,preloadOSC} from "../../kit/controls.js";
import {engine} from "./engine.js";
import {membrane} from "./membrane.js";
import {optics} from "./optics.js";
import {emission} from "./emission.js";
import carrier from "../dawn_carrier/scene.js";
import swarm from "../swarm/scene.js";
import formations from "../swarm_variations/scene.js";
import study from "../worldwalker/scene.js";
import keeper from "../orbital_machine/scene.js";
import lock from "../tidal_engine/scene.js";
import lattice from "../gravity_lattice/scene.js";

const sources=[
  [carrier,"crossing"],[carrier,"dawn_carrier"],[swarm],[carrier,"kepler"],null,
  [formations,"armillary"],[formations,"magnetar"],[formations,"roche"],[formations,"superbloom"],
  [study],[keeper],[lock],[lattice]
];

function grid(ctx,tiles){
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(36,ctx.width/ctx.height,.07,140);
  const plane=new T.PlaneGeometry(2,2);
  const uv=plane.getAttribute("uv");
  for(let i=0;i<uv.count;i++)uv.setY(i,1-uv.getY(i));
  const targets=tiles.map((_,i)=>{
    const target=new T.RenderTarget(ctx.width/2,ctx.height/2,{type:T.HalfFloatType,
      depthTexture:new T.DepthTexture(ctx.width/2,ctx.height/2,T.UnsignedIntType)});
    const material=new T.MeshBasicNodeMaterial({map:target.texture});
    material.depthNode=textureLoad(target.depthTexture,ivec2(screenUV().mul(vec2(ctx.width/2,ctx.height/2))),0).r;
    material.vertexNode=vec4(positionGeometry.xy.mul(.5).add(
      new T.Vector2(i%2-.5,.5-Math.floor(i/2))),0,1);
    const screen=new T.Mesh(plane,material);
    screen.frustumCulled=false;
    scene.add(screen);
    return target;
  });
  const post={...tiles[0].post,planes:new T.Vector4()};
  return {scene,camera,post,update(f){
    const last=ctx.renderer.getRenderTarget();
    post.fragments=0;
    for(let i=0;i<tiles.length;i++){
      const tile=tiles[i];
      tile.update(f);
      post.fragments+=tile.post.fragments;
      post.planes.setComponent(i,tile.camera.position.distanceTo(tile.post.emitter));
      ctx.renderer.setRenderTarget(targets[i]);
      ctx.renderer.render(tile.scene,tile.camera);
    }
    post.exposure=tiles[0].post.exposure;
    post.afterglow=tiles[0].post.afterglow;
    ctx.renderer.setRenderTarget(last);
  },dispose(){
    for(const target of targets)target.dispose();
    for(const screen of scene.children)screen.material.dispose();
    plane.dispose();
  }};
}

export default {
  name:"native_set",
  async init(ctx){
    const take=await preloadOSC();
    const root=new T.Scene(),camera=new T.PerspectiveCamera();
    const views=[],drive=engine(),focus=new T.Vector3();
    let warming=true;
    for(const source of sources){
      if(!source){views.push(null);continue;}
      await take();
      const [prototype,formation]=source;
      const instance={...prototype};
      const post={exposure:1,bloom:{...ctx.post.bloom},grade:null,
        get scale(){return ctx.post.scale;},get gpu(){return ctx.post.gpu;}};
      if(formation==="crossing"||formation==="dawn_carrier")post.engine=drive;
      const {scene,camera}=await instance.init({...ctx,formation,post});
      const skin=post.bird?membrane(post):null;
      const emit=emission(scene,post,views.length,views[0]?.post.maps.noise??post.maps.noise,ctx.seed+views.length);
      camera.coordinateSystem=ctx.renderer.coordinateSystem;
      camera.updateProjectionMatrix();
      let t=0;
      views.push({scene,camera,post,update(f){
        t+=f.dt;
        camera.zoom=f.c.post?2**(f.c.zoom-.5):1;
        camera.updateProjectionMatrix();
        instance.update({...f,t});
        if(skin){
          skin(f.c);
          const macro=formation==="crossing"?f.c.cam===11:f.c.cam===4;
          if(formation==="dawn_carrier"&&f.c.cam===0){
            camera.fov+=3.1;
            camera.updateProjectionMatrix();
          }
          if(macro){
            const hull=post.bird.hull;
            hull.updateWorldMatrix(true,false);
            focus.set(1.03,1.54,1).applyMatrix4(hull.matrixWorld);
            camera.position.set(3.77+.54*Math.sin(.37*t),2.29,7.77).applyMatrix4(hull.matrixWorld);
            camera.lookAt(focus);
            camera.rotateZ(.115);
            camera.fov=34;
            camera.updateProjectionMatrix();
            post.bird.halo.quaternion.copy(camera.quaternion);
          }
        }
        emit(camera,f,warming);
      },dispose:()=>instance.dispose?.()});
    }
    views[4]=grid(ctx,views.slice(5,9));
    let active,lens,time=0;
    this.update=f=>{
      const {c,hits}=f;
      if(!warming){
        const dt=f.dt*c.time_scale*2;
        time+=dt;
        f={...f,t:time,dt};
      }
      const view=views[c.scene];
      const {post,scene}=view;
      if(active!==view){
        if(active)root.remove(active.scene);
        root.add(scene);
        root.fog=scene.fog;
        root.background=scene.background;
        root.environment=scene.environment;
        active=view;
      }
      if(post.flight)post.flight.auto=Boolean(c.flight_auto);
      if(post.gravity){
        post.gravity.x=c.gravity_x*2-1;
        post.gravity.y=1-c.gravity_y*2;
        post.gravity.held=Boolean(c.gravity);
      }
      view.update(hits.pulse&&c.pulse_power>0&&(!post.engine||drive.pressure>0)?{...f,hits:{...hits,hit:hits.hit+hits.pulse,shock:hits.shock+hits.pulse},
        peak:{...f.peak,hit:1,shock:1}}:f);
      this.name=post.flight?`${post.flight.phase} · ${post.flight.destination}`:"native_set";
      camera.copy(view.camera,false);
      for(const key of ["wheel","pressure","heat","stroke","burst"])meters[key]=drive[key];
      meters.fragments=post.fragments;
      meters.afterglow=post.afterglow;
      ctx.post.grade=post.grade;
      ctx.post.exposure=post.exposure;
      Object.assign(ctx.post.bloom,post.bloom);
      if(lens){
        meters.focus=lens.render(f,post);
        meters.focal=camera.getFocalLength()*camera.zoom;
      }
    };
    this.dispose=()=>{lens.dispose();views.forEach(view=>view.dispose());};
    const target=new T.RenderTarget(64,36,{type:T.HalfFloatType,samples:4});
    const previous=ctx.renderer.getRenderTarget();
    const c=Object.fromEntries(ctx.rows.map(row=>[row.name,row.default]));
    ctx.renderer.setRenderTarget(target);
    for(let i=views.length-1;i>=0;i--){
      await take();
      c.scene=i;
      this.update({t:0,dt:1/60,c,hits:{},peak:{},osc:[]});
      await ctx.renderer.compileAsync(root,camera);
      ctx.renderer.render(root,camera);
    }
    ctx.renderer.setRenderTarget(previous);
    target.dispose();
    await take();
    lens=optics(ctx,root,camera);
    lens.render({t:0,c},views[0].post);
    await take();
    warming=false;
    this.name="native_set";
    return {scene:lens.scene,camera:lens.camera};
  }
};
