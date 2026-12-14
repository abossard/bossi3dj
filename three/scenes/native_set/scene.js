import * as T from "three/webgpu";
import {positionGeometry,vec4} from "three/tsl";
import {preloadOSC} from "../../kit/controls.js";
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
  const scene=new T.Scene(),camera=new T.PerspectiveCamera();
  const plane=new T.PlaneGeometry(2,2);
  const uv=plane.getAttribute("uv");
  for(let i=0;i<uv.count;i++)uv.setY(i,1-uv.getY(i));
  const targets=tiles.map((_,i)=>{
    const target=new T.RenderTarget(ctx.width/2,ctx.height/2,{type:T.HalfFloatType});
    const material=new T.MeshBasicNodeMaterial({map:target.texture,depthTest:false,depthWrite:false});
    material.vertexNode=vec4(positionGeometry.xy.mul(.5).add(
      new T.Vector2(i%2-.5,.5-Math.floor(i/2))),0,1);
    const screen=new T.Mesh(plane,material);
    screen.frustumCulled=false;
    scene.add(screen);
    return target;
  });
  return {scene,camera,post:tiles[0].post,update(f){
    const last=ctx.renderer.getRenderTarget();
    for(let i=0;i<tiles.length;i++){
      const tile=tiles[i];
      tile.update(f);
      ctx.renderer.setRenderTarget(targets[i]);
      ctx.renderer.render(tile.scene,tile.camera);
    }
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
    const views=[];
    for(const source of sources){
      if(!source){views.push(null);continue;}
      await take();
      const [prototype,formation]=source;
      const instance={...prototype};
      const post={exposure:1,bloom:{...ctx.post.bloom},grade:null,
        get scale(){return ctx.post.scale;},get gpu(){return ctx.post.gpu;}};
      const {scene,camera}=await instance.init({...ctx,formation,post});
      camera.coordinateSystem=ctx.renderer.coordinateSystem;
      camera.updateProjectionMatrix();
      let t=0;
      views.push({scene,camera,post,update(f){
        t+=f.dt;
        instance.update({...f,t});
      },dispose:()=>instance.dispose?.()});
    }
    views[4]=grid(ctx,views.slice(5,9));
    let active;
    this.update=f=>{
      const {c,hits}=f;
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
      view.update(hits.pulse?{...f,hits:{...hits,hit:hits.hit+hits.pulse,shock:hits.shock+hits.pulse},
        peak:{...f.peak,hit:1,shock:1}}:f);
      this.name=post.flight?`${post.flight.phase} · ${post.flight.destination}`:"native_set";
      camera.copy(view.camera,false);
      ctx.post.grade=post.grade;
      ctx.post.exposure=post.exposure;
      Object.assign(ctx.post.bloom,post.bloom);
    };
    this.dispose=()=>views.forEach(view=>view.dispose());
    const target=new T.RenderTarget(64,36,{type:T.HalfFloatType,samples:4});
    const previous=ctx.renderer.getRenderTarget();
    const c=Object.fromEntries(ctx.rows.map(row=>[row.name,row.default]));
    ctx.renderer.setRenderTarget(target);
    for(let i=views.length-1;i>=0;i--){
      await take();
      c.scene=i;
      this.update({dt:1/60,c,hits:{},peak:{},osc:[]});
      await ctx.renderer.compileAsync(root,camera);
      ctx.renderer.render(root,camera);
    }
    ctx.renderer.setRenderTarget(previous);
    target.dispose();
    await take();
    this.name="native_set";
    return {scene:root,camera};
  }
};
