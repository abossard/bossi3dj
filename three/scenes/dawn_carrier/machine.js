import * as T from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const { PI, sin, cos, max } = Math;
const TAU = PI * 2;
const sides = [-1, 1];
const onyx = [0x09121e,0.6,0.32], iron = [0x203245,0.72,0.6], steel = [0x586b7d,0.82,0.7];
const enamel = [0xffefd2,0.24,0.71];
const brass = [0xffa554,0.83,0.68], copper = [0x9f431e,0.77,0.37], foil = [0xffcf78,0.85,0.86];
const eye = [0x5affff,0.5,0.7,3.6], filament = [0xff9939,0.35,0.68,1.65];
const diode = [0xffda96,0.48,0.68,3.3];
const metal = new T.Color();

function group(parent,x=0,y=0,z=0) {
  const g = new T.Group();
  parent.add(g);
  g.position.set(x,y,z);
  return g;
}

function assembly(material) {
  const parts=[];
  function add(g,finish,x,y,z,angle=0) {
    if(g.index) g=g.toNonIndexed();
    g.rotateZ(angle).translate(x,y,z);
    const n=g.attributes.position.count, rgb=new Float32Array(n*3), props=new Float32Array(n*3);
    metal.set(finish[0]);
    for(let j=0;j<n*3;j+=3){
      metal.toArray(rgb,j);
      props[j]=finish[1]; props[j+1]=finish[2]; props[j+2]=finish[3]||0;
    }
    g.setAttribute("pigment",new T.BufferAttribute(rgb,3));
    g.setAttribute("finish",new T.BufferAttribute(props,3));
    parts.push(g);
  }
  function rail(m,x,y,z,w,h,d,angle=0) {
    add(new T.BoxGeometry(w,h,d),m,x,y,z,angle);
  }
  function plate(m,z,d,r,xy) {
    const outline=new T.Shape();
    outline.moveTo(xy[0],xy[1]);
    for(let i=2;i<xy.length;i+=2)outline.lineTo(xy[i],xy[i+1]);
    const g=new T.ExtrudeGeometry(outline,{depth:d,bevelEnabled:r>0,bevelSegments:3,
      bevelThickness:r,bevelSize:r,curveSegments:8});
    add(g,m,0,0,z-d/2);
  }
  function disc(m,x,y,z,r,d,n=48) {
    add(new T.CylinderGeometry(r,r,d,n).rotateX(PI/2),m,x,y,z);
  }
  function rim(m,x,y,z,r,d,start=0,sweep=TAU) {
    const detail=max(12,Math.ceil(sweep*(r>1?25:14)));
    add(new T.TorusGeometry(r,d,9,detail,sweep),m,x,y,z,start);
  }
  function tube(m,r,coords) {
    const curve=new T.CatmullRomCurve3(coords.map(p=>new T.Vector3(...p)));
    add(new T.TubeGeometry(curve,26,r,9),m,0,0,0);
  }
  function joint(x,y,z,r,s) {
    disc(onyx,x,y,z,r,.26);
    disc(steel,x,y,z+.13*s,.87*r,.11);
    disc(iron,x,y,z+.18*s,.77*r,.1);
    rim(brass,x,y,z+.24*s,.7*r,.062*r);
    disc(onyx,x,y,z+.229*s,.55*r,.09);
    rim(filament,x,y,z+.28*s,.41*r,.032*r,.22,4.87);
    disc(steel,x,y,z+.28*s,.31*r,.046,10);
    disc(onyx,x,y,z+.31*s,.145*r,.045,6);
    for(let i=0;i<12;i++){
      const a=i*TAU/12;
      disc(i===0?eye:foil,x+r*.85*cos(a),y+r*.85*sin(a),z+.198*s,r*.052,.045,6);
    }
  }
  function finish(parent,x=0,y=0,z=0) {
    const mesh=new T.Mesh(mergeGeometries(parts),material);
    parent.add(mesh); mesh.position.set(x,y,z);
    return mesh;
  }
  return {add,plate,rail,disc,rim,tube,joint,finish};
}

function body(parent,m){
  const b=assembly(m);
  b.plate(iron,0,1.8,.19,[-3.1,.98,-1.97,1.55,.94,1.32,1.74,.66,.64,-.46,-.89,-.51]);
  b.plate(steel,0,1.16,.15,[.55,.49,1.31,1.37,2.08,3.36,2.77,3.23,2.53,1.55,1.45,.32]);
  b.plate(onyx,0,1.24,.089,[-2.8,.72,-2.34,.92,-1.03,2.8,-.29,2.62,-.69,.55]);
  for(const s of sides){
    b.plate(enamel,s*1.03,.25,.075,[-3.19,1.38,-1.57,1.67,.62,1.49,1.33,.89,-.65,.67,-1.93,.43]);
    b.plate(copper,s*1.20,.08,.035,[-2.75,1.33,-2.32,1.41,-1.33,.691,-1.68,.54]);
    b.plate(brass,s*.68,.13,.055,[.82,.61,1.69,1.85,2.08,2.82,2.31,2.07,1.83,1.03]);
    b.plate(enamel,s*.77,.11,.03,[1.88,1.16,2.62,3.13,2.62,2,2.18,1.32]);
    b.tube(onyx,.118,[[-2,.4,.6*s],[-1.7,-.46,.64*s],[.38,-.71,.65*s],[2.13,.28,.64*s],[2.58,2.99,.6*s]]);
    for(let k=0;k<3;k++){
      b.tube(k===1?brass:copper,.038,[[.15,-.5,.83*s],[1.65,.06+k*.12,.7*s],
        [2.39+.103*k,1.02,.62*s],[2.58,2.95,.56*s]]);
    }
    for(let i=0;i<8;i++){
      b.rail(onyx,-1.4+i*.119,1.14,s*1.244,.067,.43,.04,.44);
      b.rail(steel,2.43+.065*i,1.46+i*.2,s*.18,.53,.138,.5,.29);
    }
    b.rail(iron,.16,1.04,s*1.242,1.24,.17,.036,.06);
    b.rail(eye,.16,1.04,s*1.268,1.14,.052,.026,.06);
    for(let i=0;i<9;i++) b.rail(brass,-.29+.109*i,1.3,s*1.243,.04,.074,.033,.44);
    b.joint(2.39,3.05,.6*s,.45,s);
    b.joint(0,.038,1.06*s,.69,s);
  }
  return b.finish(parent);
}

function crown(hull,m){
  const b=assembly(m);
  b.plate(onyx,0,1.25,.105,[-.71,.42,.82,.68,1.87,.19,2.22,-.23,1.11,-.39,.05,-.55]);
  b.plate(enamel,0,1.37,.083,[-1.07,.89,.57,1.08,1.18,.93,2.05,.34,2.61,-.1,1.51,.19,.18,.32]);
  b.plate(foil,0,1.03,.056,[.91,-.23,1.66,.21,2.63,-.12,2.58,-.37,2.36,-.72,2.31,-.39,1.24,-.34]);
  b.plate(enamel,0,.53,.042,[1.66,.27,2.28,.23,2.68,-.14,2.49,-.7,2.43,-.24,1.88,-.03]);
  b.plate(iron,0,1.05,.046,[-.4,-.31,.84,-.46,1.72,-.5,.79,-.87,-.42,-.71]);
  for(const s of sides){
    b.plate(copper,.73*s,.105,.045,[-1.47,1.48,.77,.98,.13,.66,-.55,.9]);
    b.plate(brass,.785*s,.06,.021,[-1.44,1.5,.24,1.13,-.12,1.01,-.94,1.25]);
    b.plate(enamel,.67*s,.18,.048,[-.83,.34,.1,.23,.63,-.45,.01,-.72]);
    b.joint(-.1,-.02,.795*s,.404,s);
    b.plate(steel,.709*s,.039,.018,[.411,.24,1.829,.074,1.44,-.198,.467,-.147]);
    b.plate(onyx,.749*s,.027,.012,[.445,.196,1.779,.044,1.396,-.166,.54,-.107]);
    b.plate(eye,.779*s,.019,.008,[.492,.139,1.69,.021,1.338,-.092,.619,-.066]);
    b.disc(onyx,.76,.022,.79*s,.168,.075);
    b.rim(brass,.76,.022,.832*s,.159,.016);
    b.rim(eye,.76,.022,.848*s,.118,.022);
    b.add(new T.SphereGeometry(.097,32,16).scale(1,1,.52),iron,.76,.022,.844*s);
    b.disc(eye,.76,.022,.893*s,.044,.014);
    b.disc(diode,.793,.061,.897*s,.017,.012,16);
    b.rail(onyx,.85,.56,.788*s,.89,.051,.04,-.16);
    for(let i=0;i<6;i++) b.rail(foil,.49+.12*i,-.29-.013*i,.752*s,.04,.13,.055,.56);
    for(let i=0;i<4;i++) b.disc(copper,.23+i*.135,.82,.776*s,.024,.04,8);
  }
  const skull=b.finish(hull,2.47,3.36,0);
  const jaw=assembly(m);
  jaw.plate(brass,0,.69,.045,[.62,-.56,1.78,-.43,2.36,-.43,1.95,-.68,1.29,-.77,.99,-.74]);
  return {skull,jaw:jaw.finish(skull)};
}

function observatory(hull,{shell:m,sun,flare}){
  const hub=group(hull,-1.51,4.15);
  const b=assembly(m);
  for(const s of sides){
    const z=.64*s;
    b.rim(onyx,0,0,z,2.893,.164,.303,TAU-.606);
    b.rim(foil,0,0,z,3.131,.049,.30,TAU-.60);
    b.rim(brass,0,0,z,2.682,.066,.32,TAU-.64);
    b.rim(filament,0,0,z+.107*s,2.637,.022);
    b.rim(steel,0,0,z,2.48,.079);
    for(let i=0;i<13;i++){
      const a=.514+(TAU-1.028)*i/12;
      const c=cos(a),d=sin(a);
      b.rim(i%3===0?brass:enamel,0,0,z+.114*s,2.926,.193,a-.187,.374);
      b.rim(i%3===0?copper:brass,0,0,z+.228*s,2.743,.036,a-.185,.37);
      b.rim(onyx,0,0,z+.294*s,2.99,.024,a-.126,.252);
      b.rail(iron,c*2.92,d*2.92,z+.309*s,.325,.112,.056,a);
      b.rail(i===0||i===12?eye:diode,c*2.92,d*2.92,z+.342*s,.266,.042,.023,a);
      for(let j=-1;j<=1;j+=2){
        b.disc(iron,2.9*cos(a+j*.146),2.9*sin(a+j*.146),z+.31*s,.045,.041,8);
        b.disc(foil,2.9*cos(a+j*.146),2.9*sin(a+j*.146),z+.335*s,.022,.018,6);
      }
    }
    for(const j of sides){
      b.joint(2.765,j*.89,z,.303,s);
      b.rail(copper,2.65,j*.55,z,.24,.67,.27,j*-.5);
      b.rail(eye,2.605,j*.413,z+.155*s,.08,.21,.086,j*-.5);
    }
  }
  for(let i=0;i<96;i++){
    const a=i*TAU/96;
    b.rail(i%4?brass:iron,2.41*cos(a),2.41*sin(a),0,i%4?.166:.4,.055,1.295,a);
    if(i>=5 && i<=91 && !(i%2)){
      b.rail(i%8?iron:steel,2.935*cos(a),2.935*sin(a),0,.193,.168,1.42,a);
      b.rail(i%8?copper:foil,3.046*cos(a),3.046*sin(a),0,.059,.076,1.21,a);
    }
  }
  b.finish(hub);
  const rotor=assembly(m);
  rotor.rim(copper,0,0,.23,2.26,.064);
  rotor.rim(foil,0,0,.31,2.212,.024);
  rotor.rim(filament,0,0,.295,1.65,.018);
  for(let i=0;i<120;i++){
    const a=i*TAU/120;
    rotor.rail(i%5?foil:diode,2.16*cos(a),2.16*sin(a),.28,i%5?.113:.214,.024,.077,a);
    if(!(i%10)){
      rotor.rail(iron,1.944*cos(a),1.944*sin(a),.218,.73,.077,.155,a);
      rotor.rail(brass,1.944*cos(a),1.944*sin(a),.318,.558,.046,.046,a);
    }
  }
  const gear=rotor.finish(hub);
  const shutter=group(hub);
  const blade=assembly(m);
  blade.plate(iron,0,.048,.016,[-2.47,-.022,-.66,-.63,.132,-.45,.18,.22,-.53,.59,-1.51,.28]);
  blade.plate(copper,.044,.017,.009,[-2.33,-.022,-.69,-.556,-.09,-.42,-.76,-.31]);
  blade.plate(steel,.046,.023,.013,[-2.19,.015,-.75,-.238,-.09,-.18,-.36,.33,-1.18,.208]);
  blade.rail(foil,-1.41,.261,.078,1.746,.045,.036,.309);
  blade.rail(filament,-1.33,.164,.089,1.71,.021,.024,.241);
  blade.disc(onyx,0,0,.057,.212,.18);
  blade.disc(brass,0,0,.157,.179,.06);
  blade.rim(foil,0,0,.204,.157,.018);
  blade.disc(iron,0,0,.205,.103,.051,8);
  blade.disc(diode,0,0,.238,.048,.02,8);
  const leaf=blade.finish(shutter);
  for(let i=0;i<12;i++){
    const a=i*TAU/12;
    const q=i?leaf.clone():leaf;
    if(i)shutter.add(q);
    q.position.set(2.38*cos(a),2.38*sin(a),1.116+(i%3)*.0031);
    q.rotation.order="ZXY";
    q.rotation.x=.123;
  }
  const cradle=group(hub,0,2.44);
  const fork=assembly(m);
  fork.rail(iron,0,-.644,0,.254,1.35,.23);
  fork.rail(filament,0,-.644,.119,.046,1.24,.044);
  fork.rim(brass,0,-2.44,0,1.234,.069);
  fork.rim(foil,0,-2.44,.059,1.164,.025);
  fork.finish(cradle);
  const ball=new T.Mesh(new T.SphereGeometry(1.034,96,64),sun);
  cradle.add(ball);
  ball.position.y=-2.44;
  const spindle=assembly(m);
  spindle.rim(foil,0,0,0,1.764,.036);
  spindle.rim(filament,0,0,0,1.831,.018);
  for(let i=0;i<6;i++){
    const a=i*TAU/6;
    spindle.disc(brass,1.76*cos(a),1.76*sin(a),0,.091,.095,9);
    spindle.disc(diode,1.76*cos(a),1.76*sin(a),.06,.05,.032,8);
  }
  const orbit=spindle.finish(cradle,0,-2.44);
  const halo=new T.Mesh(new T.PlaneGeometry(9.6,9.6),flare);
  halo.renderOrder=12;
  return {hub,gear,cradle,shutter,orbit,ball,halo};
}

function tail(hull,m,i){
  const b=assembly(m);
  const length=5.37-i*.74;
  b.plate(iron,0,.31,.041,[0,.107,-.68,.35,-length,0,-length+1.68,-.34,-.51,-.36]);
  for(const s of sides){
    b.plate(i===0?enamel:brass,.194*s,.097,.031,[-.44,.181,-1.17,.28,
      -length+.31,0,-length+2.178,-.149,-1.11,-.203]);
    b.rail(filament,-length*.51,-.26,.188*s,length*.463,.046,.044);
  }
  return b.finish(hull,-1.91+.21*i,.93-.27*i,.25-.25*i);
}

function spar(m,s,len,width){
  const b=assembly(m);
  const h=width;
  b.plate(onyx,0,h,.073,[.14,h,-len-.083,.51*h,-len-.12,-.36*h,-1.34,-h,.15,-.85*h]);
  b.plate(enamel,s*.54*h,.1,.034,[.08,.94*h,-len+.13,.65*h,-len+.271,.11*h,-.35,-.28*h]);
  b.rail(brass,-len*.488,-.53*h,.67*h*s,len*.8,.081,.093,-.068);
  b.rail(steel,-len*.49,.61*h,-h*.54*s,len*.84,.174,.149,.03);
  b.rail(eye,-len*.47,.61*h,-h*.64*s,len*.68,.045,.104,.03);
  b.tube(copper,.064,[[-.14,-.19,0],[-.53,-.51,0],[-1.65,-.54,0],[-len,-.11,0]]);
  for(let i=0;i<6;i++){
    const x=-.41-i*.277;
    b.plate(i%2?iron:steel,0,.25,.025,[x,.09,x-.34,.14,x-.54,-.86-i*.061,x-.21,-.72]);
    b.rail(brass,x-.33,-.57,.155*s,.052,.41,.072,-.26);
  }
  b.joint(0,0,s*h*.68,h+.11,s);
  b.joint(0,0,-s*h*.68,h+.11,-s);
  return b;
}

function primary(m,index){
  const b=assembly(m);
  const length=6.82-.103*index-2.18*(index/11)**3;
  const d=length;
  b.plate(onyx,0,.097,.028,[.22,.19,-d*.47,.385,-d,.042,-d*.695,-.361,-d*.215,-.262,0,-.19]);
  for(const s of sides){
    b.plate(index%4===0?brass:enamel,.077*s,.043,.021,[-.18,.15,-d*.45,.326,
      -d+.123,.052,-d*.563,.031,-d*.414,-.01,-d*.233,-.163,-.47,-.071]);
    b.plate(index%4===0?copper:steel,.088*s,.033,.014,[-d*.475,-.034,-d+.256,.036,
      -d*.674,-.29,-d*.432,-.213]);
    b.rail(filament,-d*.573,-.135,s*.122,d*.44,.041,.023,-.068);
    b.rail(foil,-d*.334,.116,s*.12,d*.27,.041,.024,.042);
    b.rail(iron,-.462,.004,s*.144,.233,.443,.044,.192);
    b.rail(brass,-.463,.004,s*.179,.123,.458,.046,.192);
    b.disc(steel,-.46,.012,s*.212,.056,.026,8);
    for(let i=0;i<5;i++) b.rail(i===0?diode:iron,-d*(.28+i*.021),.019,.126*s,.041,.106,.023,-.56);
    b.disc(brass,0,0,s*.103,.163,.086,16);
    b.disc(iron,0,0,s*.158,.096,.058,8);
  }
  b.rail(index%4===0?eye:diode,-d*.833,.025,0,d*.23,.05,.209);
  return b;
}

function wing(hull,m,s,primaries){
  const shoulder=group(hull,-1.73,.819,1.37*s);
  const upper=spar(m,s,2.643,.353).finish(shoulder);
  const lower=spar(m,s,2.32,.247).finish(upper,-2.643,0);
  const wrist=group(lower,-2.32,0);
  const hand=assembly(m);
  hand.disc(iron,0,0,0,.211,1.03);
  hand.joint(0,0,.142,.346,1);
  hand.joint(0,0,-.142,.346,-1);
  hand.finish(wrist);
  for(const node of [upper,lower,wrist])node.rotation.order="YZX";
  const leaves=[];
  for(let i=0;i<12;i++){
    const leaf=primaries[i]?primaries[i].clone():primary(m,i).finish(shoulder);
    if(primaries[i])shoulder.add(leaf);
    else primaries.push(leaf);
    leaf.rotation.order="YZX";
    leaves.push(leaf);
  }
  return {s,shoulder,upper,lower,wrist,leaves};
}

function leg(scene,m,s){
  const b=assembly(m);
  b.plate(iron,0,.6,.103,[-.61,-.019,.565,.086,.391,-1.362,.17,-2.76,-.266,-2.8,-.67,-1.52]);
  b.plate(enamel,.38*s,.21,.07,[-.682,-.177,.41,-.49,.24,-1.36,-.361,-2.17,-.72,-1.23]);
  b.plate(brass,.485*s,.069,.024,[-.646,-.65,-.47,-.68,-.32,-1.927,-.46,-1.764,-.639,-1.25]);
  b.rail(iron,-.179,-1.297,s*.552,.123,.86,.066,.131);
  b.rail(eye,-.174,-1.297,s*.595,.046,.73,.028,.131);
  b.rail(steel,.461,-1.53,.29*s,.141,1.991,.152,-.175);
  b.rail(copper,.535,-1.209,.29*s,.283,.876,.31,-.175);
  b.rail(foil,.451,-1.674,.29*s,.293,.102,.32,-.175);
  b.tube(onyx,.092,[[-.53,-.53,.13],[-.84,-1.47,.13],[-.67,-2.13,.13],[-.09,-2.8,.14]]);
  for(let i=0;i<6;i++)b.rail(iron,-.27+i*.086,-.726-.022*i,s*.556,.036,.15,.044,.32);
  for(let i=0;i<7;i++)b.rail(steel,-.26,-1.83-.104*i,-.264*s,.452,.062,.144,.22);
  b.joint(0,0,.573*s,.733,s);
  const l=assembly(m);
  l.plate(iron,0,.513,.081,[-.374,.037,.289,.076,.242,-1.52,.176,-3.064,-.22,-3.06,-.493,-.67]);
  l.plate(enamel,s*.255,.192,.057,[-.49,-.19,.08,-.27,.159,-1,-.254,-2.639,-.461,-1.214]);
  l.plate(brass,-s*.255,.192,.044,[-.41,-.14,.099,-.23,.174,-1.15,-.228,-2.441,-.418,-.96]);
  l.rail(brass,.365,-1.53,.198*s,.142,2.617,.18,-.106);
  l.rail(copper,.416,-1.018,.198*s,.246,.959,.269,-.106);
  l.rail(foil,.36,-1.477,.198*s,.267,.087,.298,-.106);
  l.rail(onyx,-.132,-1.322,.391*s,.128,1.198,.093,-.07);
  l.rail(filament,-.132,-1.322,.448*s,.052,1.064,.027,-.07);
  l.tube(copper,.049,[[-.27,-.21,-.13],[-.574,-.653,-.13],[-.42,-1.45,-.13],[-.18,-2.759,-.19]]);
  l.joint(0,0,.421*s,.489,s);
  l.joint(0,0,-.328*s,.443,-s);
  const f=assembly(m);
  f.plate(onyx,0,.789,.047,[-.827,.164,-.17,.677,.334,.439,1.239,.237,1.342,.071,-.76,.049]);
  for(const j of sides){
    f.plate(brass,.438*j,.171,.028,[.046,.291,.361,.463,1.135,.289,1.39,.068,.33,.106]);
    f.plate(steel,.434*j,.114,.033,[-.86,.096,-.242,.382,-.004,.222,-.197,.085]);
    f.rail(onyx,.713,.242,.568*j,.623,.083,.049,-.149);
    f.rail(diode,.717,.242,.601*j,.531,.032,.025,-.149);
    for(const k of sides)f.disc(steel,.713+.311*k,.242-.046*k,.584*j,.046,.051,8);
    f.joint(0,.541,.435*j,.322,j);
  }
  for(let i=0;i<3;i++){
    const z=(i-1)*.381;
    f.plate(i===1?enamel:copper,z,.24,.023,[1.068,.253,1.395,.214,1.619,.045,1.291,.029]);
    for(let k=0;k<6;k++)f.rail(steel,-.667+.336*k,.046,z,.261,.09,.275);
  }
  return {s,upper:b.finish(scene),lower:l.finish(scene),sole:f.finish(scene)};
}

export function carrier(scene,maps){
  const frame=group(scene);
  const hull=body(frame,maps.shell);
  const feathers=[0,1,2].map(i=>tail(hull,maps.shell,i));
  const legs=sides.map(s=>leg(scene,maps.shell,s));
  const primaries=[];
  const wings=sides.map(s=>wing(hull,maps.shell,s,primaries));
  const wheel=observatory(hull,maps);
  scene.add(wheel.halo);
  return {frame,hull,feathers,legs,wings,...crown(hull,maps.shell),...wheel};
}

function causeway(m,random){
  const b=assembly(m);
  const arcs=TAU/3;
  function bar(material,a,r,z,w,h,d,slope=0){
    b.rail(material,-sin(a)*r,cos(a)*r,z,w,h,d,a+slope);
  }
  for(let j=0;j<20;j++){
    const a=(j+.5)*arcs/20;
    if(j%5!==1&&j%5!==2){
      for(let i=0;i<4;i++){
        const angle=a+(i-1.5)*arcs/80;
        const span=i===0||i===3?.751:.789;
        bar(iron,angle,30.529,-4.76,span,.092,.204);
        bar(brass,angle,30.572,-4.743,span,.024,.243);
        bar(i%2?diode:filament,angle,30.552,-4.621,span*.88,.017,.019);
        bar(steel,angle,30.425,-4.76,span,.026,.085);
        for(let k=0;k<3;k++){
          bar(iron,angle+(k-1)*.0087,30.467,-4.743,.18,.031,.057,k%2?.71:-.71);
        }
      }
    }
    const w=a-arcs/40;
    bar(onyx,w,29.981,-4.76,.174,1.285,.249);
    bar(steel,w,30.297,-4.76,.31,.436,.37);
    bar(brass,w,30.5,-4.76,.417,.071,.431);
    bar(iron,w,30.636,-4.76,.132,.236,.198);
    bar(steel,w,30.876,-4.76,.023,.351,.04);
    bar(j%3?diode:eye,w,31.053,-4.76,.048,.048,.048);
    for(let k=0;k<5;k++){
      bar(diode,w,30.148+k*.064,-4.565,.197,.017,.017);
    }
    if(j%4===0)continue;
    const depth=-5.395-random()*1.85;
    for(let i=0;i<19;i++){
      const angle=w+(random()-.5)*.065;
      const z=depth+(random()-.5)*1.31;
      const ground=Math.sqrt(900-z*z);
      const h=.283+random()**3*(j%3===0?1.303:.817);
      const width=.062+random()*.112;
      bar(i%3?iron:steel,angle,ground+h*.41,z,width,h*1.18,width);
      bar(copper,angle,ground+h-.083,z,width+.012,.063,width+.014);
      if(i%2===0){
        bar(diode,angle,ground+h-.066,z+width*.57,width*.722,.027,.021);
        bar(filament,angle,ground+h*.609,z+width*.48,.023,h*.37,.024);
      }
      if(h>1.05){
        bar(steel,angle,ground+h+.143,z,.018,.32,.018);
        bar(eye,angle,ground+h+.31,z,.04,.044,.04);
      }
    }
  }
  return b;
}

function freighter(m){
  const b=assembly(m);
  b.plate(iron,0,.21,.018,[-.582,.082,.313,.096,.575,.031,.416,-.107,-.39,-.12]);
  b.plate(enamel,0,.166,.015,[.112,.124,.394,.115,.597,.029,.172,.024]);
  b.plate(brass,0,.081,.009,[-.432,.067,-.621,.347,-.502,.326,-.143,.063]);
  b.plate(iron,0,.066,.008,[-.403,-.051,-.507,-.238,-.386,-.21,-.103,-.044]);
  for(const s of sides){
    b.rail(steel,-.041,-.043,s*.16,.244,.034,.37);
    b.rail(copper,-.287,-.041,s*.274,.591,.135,.134);
    b.rail(enamel,-.271,.021,s*.274,.551,.048,.153);
    b.rail(eye,-.592,-.047,s*.273,.067,.076,.097);
    b.rail(eye,.353,.05,s*.113,.219,.041,.02,-.143);
    b.rail(filament,.259,-.05,s*.129,.279,.021,.017);
    for(let i=0;i<4;i++)b.rail(brass,-.419+.09*i,.069,s*.105,.053,.064,.044);
  }
  return b;
}

export function fleet(scene,planet,material,trail,random){
  const city=causeway(material,random).finish(planet);
  for(let i=1;i<3;i++){
    const region=city.clone();
    region.rotation.z=i*TAU/3;
    planet.add(region);
  }
  const lead=freighter(material).finish(scene);
  const wake=new T.Mesh(new T.PlaneGeometry(2.17,.084),trail);
  wake.position.set(-1.645,-.048,.27);
  lead.add(wake);
  const pair=wake.clone();
  pair.position.z=-.27;
  lead.add(pair);
  const craft=[lead,lead.clone(),lead.clone(),lead.clone(),lead.clone()];
  for(let i=1;i<craft.length;i++)scene.add(craft[i]);
  function fly(i,phase,r,z,size,direction){
    const ship=craft[i];
    ship.scale.setScalar(size);
    ship.position.set(Math.sin(phase)*r,Math.cos(phase)*r-30,z);
    ship.rotation.order="ZYX";
    ship.rotation.set(.268*Math.cos(phase*5),direction>0?0:PI,-phase);
  }
  return cycle=>{
    const first=cycle-TAU*6.757/60;
    const last=TAU*49.09/60-cycle;
    fly(0,first,31.802,-2.94,.894,1);
    fly(1,first-.048,31.404,-3.79,.448,1);
    fly(2,first-.066,32.021,-4.31,.397,1);
    fly(3,(TAU*25.8/60-cycle),35.804,11.67,1.437,-1);
    fly(4,last,32.619,-4.812,1.101,-1);
  };
}
