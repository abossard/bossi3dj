import * as T from "three/webgpu";
import {Fn,abs,attribute,cameraPosition,clamp,cos,cross,dFdx,dFdy,dot,exp,float,
  max,mix,normalGeometry,normalWorld,normalize,positionGeometry,positionWorld,pow,
  reflect,sin,smoothstep,texture,uniform,uv,vec2,vec3} from "three/tsl";

const band=(d,k)=>exp(abs(d).mul(-k));
const tau=Math.PI*2;

export function membrane({bird,maps,engine:s}){
  const {shell,noise,u}=maps;
  const tissue=uniform(.65),wet=uniform(.78),size=uniform(.6),veins=uniform(.68),oil=uniform(.5);
  const flow=uniform(0),beat=uniform(0),charge=uniform(0),pressure=uniform(0),heat=uniform(0);
  const pump=uniform(0),pulse=uniform(0),light=uniform(0);
  const glaze=(base,mask,soft)=>Fn(()=>{
    const p=positionGeometry;
    const axis=soft?uv().mul(vec2(1.73,.44)):p.xy.add(p.zx.mul(vec2(.618,.283))).mul(.203);
    const cell=axis.mul(float(2.9).sub(size.mul(2.43))).toVar();
    const drift=flow.mul(.063);
    const field=texture(noise,cell.mul(.23).sub(vec2(drift,drift.mul(.51)))).toVar();
    const knot=cell.add(field.rb.sub(.5).mul(.11)).add(vec2(drift.mul(.38),drift.negate())).toVar();
    const under=texture(noise,knot.mul(.24)).toVar();
    const film=texture(noise,knot.mul(1.57).add(under.rg.mul(.05))).toVar();
    const pools=sin(knot.x.mul(15).add(sin(knot.y.mul(23)).mul(1.6)).add(flow.mul(.6)))
      .mul(cos(knot.y.mul(21).sub(flow.mul(.73))));
    const depth=pools.mul(.231).add(under.g.mul(.22)).add(field.b.mul(.16)).add(film.g.mul(.028)).add(.297).toVar();
    const vessel=abs(depth.sub(.49)).toVar();
    const wall=band(vessel.sub(.062),81).add(band(vessel,93).mul(.51)).toVar();
    const sacs=smoothstep(.014,.148,vessel);
    const distance=u.sun.sub(positionWorld).length().toVar();
    const wave=pow(clamp(sin(pump.mul(2).sub(distance.mul(1.91)).add(under.b.mul(1.4))).mul(.5).add(.5)),5);
    const beatLight=wave.mul(pressure.add(.12)).add(beat.mul(.34)).add(pulse.mul(.96)).toVar();
    const strength=tissue.mul(mask).toVar();
    const relief=sacs.mul(.021).add(wall.mul(.0016)).add(film.r.mul(.0014))
      .mul(strength).mul(beatLight.mul(.38).add(.84)).toVar();
    const n=normalize(normalWorld).toVar();
    const tx=dFdx(positionWorld),ty=dFdy(positionWorld);
    const rx=cross(ty,n),ry=cross(n,tx),det=dot(tx,rx);
    const slope=rx.mul(dFdx(relief)).add(ry.mul(dFdy(relief))).div(max(.000001,abs(det))).mul(det.sign());
    const normal=normalize(n.sub(slope.mul(.69))).toVar();
    const v=normalize(cameraPosition.sub(positionWorld)).toVar();
    const incidence=clamp(dot(v,normal));
    const fresnel=pow(float(1).sub(incidence),3).toVar();
    const r=reflect(v.negate(),normal).toVar();
    const lightDir=normalize(u.sun.sub(positionWorld));
    const iridescent=cos(vec3(.12,2.22,4.31).add(incidence.mul(11)).add(depth.mul(9.4)).add(flow.mul(.26)))
      .mul(.38).add(.62);
    const cyan=vec3(.003,.48,.61),hot=vec3(2.42,.193,.012);
    const fluid=mix(cyan,hot,clamp(heat.mul(1.72).add(under.b.mul(.85)).sub(.52)));
    const translucent=fluid.mul(sacs.mul(.35).add(.014)).mul(pressure.mul(.75).add(.28))
      .mul(clamp(dot(normal,lightDir)).add(.35));
    const ridge=wall.mul(veins).mul(beatLight.mul(4.1).add(light.mul(1.83)).add(.26));
    const channels=fluid.mul(ridge).add(iridescent.mul(oil).mul(fresnel.add(sacs.mul(.029))).mul(.54));
    const horizon=band(r.y.add(.17).add(film.g.mul(.08)),32).mul(2.51);
    const strip=band(dot(r,normalize(vec3(.16,.73,.61))).sub(.26),45);
    const star=pow(max(0,dot(r,lightDir)),91).mul(6).mul(charge.add(.38));
    const white=pow(max(0,dot(r,u.key)),144).mul(5.8);
    const gloss=vec3(.49,.87,1.32).mul(horizon.add(strip).add(white).add(fresnel.mul(.57)))
      .add(vec3(1.41,.67,.26).mul(star));
    const reflected=gloss.mul(wet).mul(mask).mul(fresnel.mul(.83).add(.24));
    return mix(base,base.mul(.52).add(translucent).add(channels),strength).add(reflected);
  })();

  const organic=new T.MeshBasicNodeMaterial();
  const shellColor=shell.colorNode;
  const enamel=attribute("pigment","vec3");
  const face=float(1).sub(smoothstep(.02,.18,enamel.r)).mul(smoothstep(.21,.61,positionGeometry.y));
  organic.colorNode=glaze(shellColor,face,false);
  bird.hull.material=organic;

  const glass=new T.MeshBasicNodeMaterial();
  glass.positionNode=Fn(()=>{
    const swell=sin(uv().x.mul(tau*2.1).sub(pump.mul(2))).mul(.016).add(beat.mul(.023));
    return positionGeometry.add(normalGeometry.mul(swell.mul(pressure).add(.034).add(pulse.mul(.02)).mul(tissue)));
  })();
  glass.colorNode=glaze(vec3(.012,.037,.058),float(1),true);
  const sacs=[];
  const layer=new T.Group();
  bird.hull.add(layer);
  const tissueBall=new T.SphereGeometry(1,48,32);
  for(const side of [-1,1]){
    for(let i=0;i<4;i++){
      const sac=new T.Mesh(tissueBall,glass);
      sac.position.set(.73+.503*i,.32+.19*i+.124*i*i,side*(1.15-.097*i));
      sac.rotation.z=.14+.33*i;
      layer.add(sac);
      sacs.push(sac);
    }
    for(let i=0;i<5;i++){
      const a=i-.5;
      const route=new T.CatmullRomCurve3([
        new T.Vector3(-1.86,.46+.166*a,side*(1.04+.06*a)),
        new T.Vector3(-.51,-.17+.145*a,side*(1.04+.103*a)),
        new T.Vector3(.43,-.13+.135*a,side*(1.2+.048*a)),
        new T.Vector3(1.36,.54+.108*a,side*(1.04+.037*a)),
        new T.Vector3(2.05-.067*a,1.65,side*(.771+.05*a)),
        new T.Vector3(2.54-.081*a,2.63,side*(.82+.036*a)),
        new T.Vector3(2.64-.062*a,3.12,side*.782)]);
      const duct=new T.Mesh(new T.TubeGeometry(route,72,i===0?.11:.047,10),glass);
      layer.add(duct);
    }
  }
  return c=>{
    tissue.value=c.tissue;
    wet.value=c.wetness;
    size.value=c.skin_scale;
    veins.value=c.veins;
    oil.value=c.iridescence;
    flow.value=s.flow; beat.value=s.beat; pump.value=s.breathing;
    pressure.value=s.pressure; charge.value=s.wheel; heat.value=s.heat;
    pulse.value=s.flash; light.value=s.tail;
    layer.visible=c.tissue>.002;
    for(let i=0;i<sacs.length;i++){
      const k=i%4,b=.79+.224*s.pressure+.092*Math.sin(s.breathing-.58*k)+.111*s.flash;
      const amount=b*(.4+.74*c.tissue);
      sacs[i].scale.set(.682*amount,(.53-.039*k)*amount,.34*amount);
    }
    u.heat.value*=.62+.52*s.wheel+.67*s.heat+.76*s.flash;
    u.lamp.value.multiplyScalar(.54+.58*s.wheel+.294*s.pressure+.61*s.tail);
  };
}
