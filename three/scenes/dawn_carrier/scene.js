import * as T from "three/webgpu";
import { carrier } from "./machine.js";
import { drive } from "./motion.js";
import { surfaces } from "./surface.js";
import { skyfield, world } from "./world.js";
import { rings, ringView } from "./rings.js";
import { crossing } from "./crossing.js";

export default {
  name:"dawn_carrier",

  async init(ctx){
    this.scene=new T.Scene();
    this.camera=new T.PerspectiveCamera(27.48,ctx.width/ctx.height,.09,370);
    const maps=surfaces(ctx.random);
    this.noise=maps.noise;
    ctx.post.bloom.strength=.254;
    ctx.post.bloom.radius=.473;
    ctx.post.bloom.threshold=1.16;
    const view=ctx.formation??new URLSearchParams(globalThis.location?.search).get("formation");
    if(view==="crossing"||(!view&&globalThis.__TAURI__?.core?.invoke)){
      this.camera.far=1200;
      this.animate=crossing(this.scene,this.camera,maps,ctx).update;
    }else if(view==="kepler"){
      this.camera.far=1200;
      this.animate=ringView(this.camera,maps,rings(this.scene,maps,ctx.random,true),skyfield(this.scene,maps,true,true),ctx);
    }else{
      this.animate=drive(carrier(this.scene,maps),world(this.scene,maps,ctx.random),maps.u,ctx.post);
    }
    return {scene:this.scene,camera:this.camera};
  },

  update(f){
    this.animate(f,this.camera);
  },

  dispose(){
    const owned=new Set([this.noise]);
    this.scene.traverse(o=>{
      if(o.geometry)owned.add(o.geometry);
      if(o.material)owned.add(o.material);
    });
    for(const r of owned)r.dispose();
    this.scene=this.noise=this.camera=this.animate=null;
  }
};
