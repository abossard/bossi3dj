import * as T from "three/webgpu";
import { carrier } from "./machine.js";
import { drive } from "./motion.js";
import { surfaces } from "./surface.js";
import { world } from "./world.js";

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
    this.animate=drive(carrier(this.scene,maps),world(this.scene,maps,ctx.random),maps.u,ctx.post);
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
