import * as T from "three/webgpu";
import {Fn,abs,attribute,clamp,exp,float,mix,pow,sin,smoothstep,texture,uv,vec2,vec3} from "three/tsl";

export function contrails(scene,noise,sun){
  const n=163,lanes=4,rate=60;
  const previous=new T.Vector3(),next=new T.Vector3(),normal=new T.Vector3();
  const eye=new T.Vector3(),point=new T.Vector3(),edge=new T.Vector3();
  const view=new T.Vector3(),mid=new T.Vector3(),core=new T.Vector3(),bearing=new T.Vector3();
  const count=lanes*n*2;
  const geometry=new T.BufferGeometry();
  const position=new T.BufferAttribute(new Float32Array(count*3),3).setUsage(T.DynamicDrawUsage);
  const light=new T.BufferAttribute(new Float32Array(count*2),2).setUsage(T.DynamicDrawUsage);
  const coord=new T.BufferAttribute(new Float32Array(count*2),2);
  const index=[];
  const history=Array.from({length:n*lanes},()=>new T.Vector3());
  const strength=new Float32Array(n*lanes);
  for(let lane=0;lane<lanes;lane++){
    for(let i=0;i<n;i++){
      const j=2*(n*lane+i);
      coord.setXY(j,i/(n-1),0);coord.setXY(j+1,i/(n-1),1);
      if(i)index.push(j-2,j-1,j,j,j-1,j+1);
    }
  }
  geometry.setAttribute("position",position);
  geometry.setAttribute("uv",coord);
  geometry.setAttribute("ribbon",light);
  geometry.setIndex(index);
  const material=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false,
    blending:T.AdditiveBlending,side:T.DoubleSide});
  material.forceSinglePass=true;
  material.colorNode=Fn(()=>{
    const ribbon=attribute("ribbon","vec2");
    const p=uv();
    const h=abs(p.y.sub(.5));
    const turbulence=texture(noise,vec2(p.x.mul(1.68),p.y.mul(.241)));
    const warp=p.y.sub(.5).add(turbulence.b.sub(.5).mul(p.x).mul(.52));
    const core=exp(abs(warp).mul(-19)).mul(.584);
    const halo=exp(h.mul(-5.73)).mul(turbulence.g.mul(.392).add(.122));
    const spiral=abs(warp.add(sin(p.x.mul(34).add(ribbon.y)).mul(p.x).mul(.27)));
    const line=exp(spiral.mul(-45)).mul(.44);
    const tint=mix(vec3(3.714,1.047,.194),vec3(.114,2.548,4.21),clamp(ribbon.y));
    const opacity=pow(float(1).sub(p.x),3.94).mul(float(1).sub(smoothstep(.33,.5,h)));
    return tint.mul(halo.add(core).add(line)).mul(opacity).mul(ribbon.x);
  })();
  const mesh=new T.Mesh(geometry,material);
  mesh.frustumCulled=false;
  mesh.renderOrder=9;
  scene.add(mesh);
  let cursor=0,pending=0,started=false;
  return (camera,frame,dt,rush)=>{
    const speed=frame.velocity.length();
    const distance=camera.position.distanceTo(frame.anchors[0]);
    const far=Math.min(1,Math.max(0,(distance-47)/112));
    const emission=frame.space*Math.min(1,speed/6)*(.43+.18*rush+.21*frame.power+1.79*far);
    view.subVectors(frame.anchors[0],camera.position).normalize();
    mid.copy(frame.anchors[0]);
    core.copy(sun);
    const brake=Math.min(1,Math.max(0,(23.5-frame.clock)/2.46));
    pending+=dt*rate;
    const steps=Math.min(n,Math.floor(pending+1e-8));
    pending-=steps;
    if(!started){
      for(let i=0;i<n*lanes;i++)history[i].copy(frame.anchors[Math.floor(i/n)+1]);
      started=true;
    }
    for(let lane=0;lane<lanes;lane++){
      const k=n*lane;
      const tip=frame.anchors[lane+1];
      previous.copy(history[k+cursor]);
      for(let j=1;j<=steps;j++){
        const id=k+(cursor+j)%n;
        history[id].lerpVectors(previous,tip,j/steps);
        strength[id]=emission;
      }
      const head=(cursor+steps)%n;
      const blue=lane%2===0;
      const scale=blue?.984:.631;
      for(let i=0;i<n;i++){
        const u=i/(n-1),h=k+(head+n-i)%n;
        const widthIndex=Math.min(i,n-1-i,17);
        previous.copy(history[k+(head+n-i+widthIndex)%n]);
        next.copy(history[k+(head+2*n-i-widthIndex)%n]);
        point.copy(i?history[h]:tip);
        if(i===0)next.copy(history[k+(head+n-1)%n]);
        else if(widthIndex)point.multiplyScalar(.54).addScaledVector(previous,.23).addScaledVector(next,.23);
        point.y+=u*u*(blue?1.24:-1.974);
        point.z+=u*u*(lane<2?1:-1)*(blue?3.482:2.78);
        normal.subVectors(next,previous);
        eye.subVectors(camera.position,point);
        const width=scale*(.125+.033*rush+.00166*eye.length())*(1-.59*u);
        normal.cross(eye).normalize().multiplyScalar(width);
        const j=2*(k+i);
        edge.copy(point).sub(normal);position.setXYZ(j,edge.x,edge.y,edge.z);
        edge.copy(point).add(normal);position.setXYZ(j+1,edge.x,edge.y,edge.z);
        bearing.subVectors(point,mid);
        bearing.addScaledVector(view,-bearing.dot(view));
        const body=bearing.length();
        bearing.subVectors(point,core);
        bearing.addScaledVector(view,-bearing.dot(view));
        const cover=Math.min(1,Math.max(0,(Math.min(body,bearing.length())-3.46)/3.47));
        const power=(i?strength[h]:emission)*brake*(.018+.982*cover);
        light.setXY(j,power,blue?1:0);light.setXY(j+1,power,blue?1:0);
      }
    }
    cursor=(cursor+steps)%n;
    position.needsUpdate=true;
    light.needsUpdate=true;
  };
}
