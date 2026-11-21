/*{
 "ISFVSN":"2.0",
 "DESCRIPTION":"Eight original clockwork dioramas. A perspective dolly, occluding ray-traced solids, stepped landforms and a 320 by 180 pixel film plane.",
 "CREDIT":"Original artwork for Night Orchard by Codex, 2026",
 "CATEGORIES":["Generator"],
 "INPUTS":[
  {"NAME":"vignette","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":7},
  {"NAME":"motionClock","TYPE":"float","DEFAULT":12,"MIN":0,"MAX":1000000},
  {"NAME":"opposite","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"cameraZoom","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"cameraX","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"cameraY","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"bodyHue","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"accentHue","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"detail","TYPE":"float","DEFAULT":0.58,"MIN":0,"MAX":1},
  {"NAME":"shape","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"bass","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"kick","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"snare","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"hats","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"energy","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"width","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"fireAge","TYPE":"float","DEFAULT":4,"MIN":0,"MAX":4},
  {"NAME":"burst","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
  {"NAME":"flare","TYPE":"float","DEFAULT":0.35,"MIN":0,"MAX":1},
  {"NAME":"fracture","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"texels","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
  {"NAME":"worldSeed","TYPE":"float","DEFAULT":0.33,"MIN":0,"MAX":1},
  {"NAME":"eclipsePhase","TYPE":"float","DEFAULT":-1,"MIN":-1,"MAX":1}
 ]
}*/

const float TAU=6.2831853;
const float FAR=160.;
float T,O,V,shadowPass,solarCover,fire,seed;
vec2 groundOrigin,groundTile,groundRemainder,heroFoot;
vec3 lightAnchor,eye,ray,camR,camU,look,ro,rd,lightDir,body,metal,ivory,gold,ice,groundCol,skyA,skyB;
mat2 actorRot;
struct Hit {float t;float mat;vec3 n;vec3 local;};
Hit h;
float sat(float x){return clamp(x,0.,1.);}
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float cellNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
// Survey marks, not a repeated time slab. Adjacent sections share endpoints
// and horizontal tangents; the camera can cover new ground for a whole set.
float profile(float distanceAlong,float salt){
 float station=floor(distanceAlong),f=fract(distanceAlong);f=f*f*(3.-2.*f);
 return mix(hash(vec2(station,seed+salt)),hash(vec2(station+1.,seed+salt)),f)-.5;
}
float canyonCenter(float x){
 return 4.6*profile(x*.091,19.)+1.6*profile(x*.23,42.);
}
vec2 trackOrigin(float t){
 float s=(t-12.)*(V<.5?1.48:.86);
 float x=-s;
 float z=V<.5?5.6*profile(x*.073,36.)+2.8*profile(x*.14,9.):canyonCenter(x);
 return vec2(x,z);
}
// An orbit is followed in both horizontal axes. Its apsides precess and its
// eccentricity changes gradually through successive seed-keyed sections.
vec2 arc(float t,vec2 radius,float rate,float angle,float salt){
 float u=t-12.,a=angle+u*rate+.44*profile(u*.034,salt);
 float apsis=.55*profile(u*.025,salt+8.)+.18*sin(u*.041+salt);
 vec2 r=radius*(1.+vec2(.24,.33)*profile(u*.039,salt+13.));
 return rot(apsis)*(r*vec2(cos(a),sin(a)));
}
vec2 convoy(float t){return arc(t,vec2(2.75,1.22),.22,1.10,61.);}
vec2 survey(float t){return arc(t,vec2(1.46,.58),.20,1.62,37.);}
vec3 hueTurn(vec3 c,float x){vec3 k=vec3(.57735027);float a=TAU*x;return max(vec3(0),c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)));}
void place(vec3 origin,float yaw){actorRot=rot(yaw);ro=eye-origin;ro.xz=ro.xz*actorRot;rd=ray;rd.xz=rd.xz*actorRot;}
vec3 invDir(vec3 d){return (step(vec3(0),d)*2.-1.)/max(abs(d),vec3(.00001));}
vec2 slab(vec3 p,vec3 d,vec3 halfSize){
 vec3 i=invDir(d),a=(-halfSize-p)*i,b=(halfSize-p)*i;
 vec3 lo=min(a,b),hi=max(a,b);return vec2(max(lo.x,max(lo.y,lo.z)),min(hi.x,min(hi.y,hi.z)));
}
bool reaches(vec3 c,vec3 halfSize){vec2 w=slab(ro-c,rd,halfSize);return w.y>=max(.01,w.x)&&w.x<h.t;}
void keep(float t,vec3 n,float m,vec3 p){
 if(t<.01||t>=h.t)return;
 n.xz=actorRot*n.xz;h.t=t;h.n=n;h.mat=m;h.local=p;
}
vec3 boxNormal(vec3 q,vec3 d){
 vec3 a=abs(q);if(a.x>=a.y&&a.x>=a.z)return vec3(d.x>0.?-1.:1.,0,0);
 if(a.y>=a.z)return vec3(0,d.y>0.?-1.:1.,0);return vec3(0,0,d.z>0.?-1.:1.);
}
void block(vec3 c,vec3 b,float m){
 vec2 w=slab(ro-c,rd,b);if(w.y<max(.01,w.x)||w.x>=h.t||w.x<.01)return;
 vec3 p=ro+w.x*rd;keep(w.x,boxNormal((p-c)/b,rd),m,p);
}
void bar(vec3 a,vec3 b,vec2 size,float m){
 vec3 axis=b-a;float len=length(axis);if(len<.01)return;axis/=len;
 vec3 ref=abs(axis.y)>.89?vec3(0,0,1):vec3(0,1,0);
 vec3 u=normalize(cross(axis,ref)),v=cross(axis,u),c=(a+b)*.5,p=ro-c;
 vec3 q=vec3(dot(p,u),dot(p,v),dot(p,axis)),d=vec3(dot(rd,u),dot(rd,v),dot(rd,axis));
 vec3 ext=vec3(size,len*.5);vec2 w=slab(q,d,ext);
 if(w.x<.01||w.y<w.x||w.x>=h.t)return;
 vec3 n=boxNormal((q+w.x*d)/ext,d);keep(w.x,u*n.x+v*n.y+axis*n.z,m,ro+w.x*rd);
}
void skin(vec3 a,vec3 b,vec3 c,float m){
 vec3 e=b-a,f=c-a,n=cross(e,f);float den=dot(rd,n);if(abs(den)<.0001)return;
 vec3 s=ro-a,q=cross(s,rd);float u=-dot(q,f)/den,v=dot(q,e)/den,t=-dot(n,s)/den;
 if(u<0.||v<0.||u+v>1.)return;keep(t,normalize(n)*(den>0.?-1.:1.),m,ro+t*rd);
}
void ball(vec3 c,float r,float m){
 vec3 p=ro-c;float b=dot(p,rd),disc=b*b-dot(p,p)+r*r;if(disc<0.)return;
 float t=-b-sqrt(disc);if(t>=h.t||t<.01)return;
 vec3 at=p+rd*t;keep(t,normalize(at),m,at);
}
// Intersect vertical voxel columns from the first possible terrain elevation.
// The vertical and horizontal faces share the exact same grid crossings.
float heightAt(vec2 cell){
 vec2 p=(cell+groundTile)*.54;float n=cellNoise(p*.20+seed),fine=cellNoise(p*.71-7.);
 if(V<.5)return floor((-2.1+1.12*n+.32*fine)*6.)/6.;
 if(V<1.5){
  float fiss=abs(p.y-canyonCenter(p.x));float banks=.30*profile(p.x*.12,14.);
  return floor((-.15+.56*n-2.35*(1.-smoothstep(.58+banks,1.65+banks,fiss))+.22*fine)*5.)/5.;
 }
 if(V<3.5){
  float dune=.80*sin(.24*p.x+.21*p.y+.45*sin(.36*p.y))+ .36*sin(.51*p.y-.21*p.x)+.52*n;
  return floor((-1.4+dune)*5.)/5.;
 }
 return floor((-1.9+.33*n+.13*fine)*6.)/6.;
}
void terrain(){
 if(rd.y>-.035)return;
 float t=max(0.,(1.4-ro.y)/rd.y);
 vec2 dir=rd.xz,sg=step(vec2(0),dir)*2.-1.;
 vec2 pos=(ro.xz+groundRemainder+dir*(t+.0003))/.54,cell=floor(pos);
 vec2 gap=.54/max(abs(dir),vec2(.00001));
 vec2 edge=t+(mix(fract(pos),1.-fract(pos),step(vec2(0),dir)))*gap;
 vec3 n=vec3(0,1,0);
 for(int i=0;i<58;i++){
  if(t>=h.t||t>105.)break;
  float y=heightAt(cell),deck=(y-ro.y)/rd.y,end=min(edge.x,edge.y);
  if(deck<=end){vec3 here=ro+max(t,deck)*rd;here.xz+=groundOrigin;
   keep(max(t,deck),deck>t?vec3(0,1,0):n,1.,here);break;}
  if(edge.x<edge.y){t=edge.x;edge.x+=gap.x;cell.x+=sg.x;n=vec3(-sg.x,0,0);}
  else{t=edge.y;edge.y+=gap.y;cell.y+=sg.y;n=vec3(0,0,-sg.y);}
 }
}
float crater(vec3 n,vec3 dir,float rim){
 float d=length(n-normalize(dir))/rim;
 return .34*(1.-smoothstep(.54,.92,d))-.12*(1.-smoothstep(.06,.24,abs(d-1.)));
}
float moonCut(vec3 n){
 return crater(n,vec3(.48,.58,1),.34)+crater(n,vec3(-.35,.72,.66),.23)+crater(n,vec3(.84,.05,.72),.18)+crater(n,vec3(-.54,-.12,.84),.32);
}
// A true 3D DDA gives the moon a stepped backlit edge and cut-in crater floor.
void voxelWorld(vec3 c,float radius,float m){
 vec2 clip=slab(ro-c,rd,vec3(radius+.30));if(clip.y<max(.01,clip.x)||clip.x>=h.t)return;
 float stepSize=mix(.32,.18,texels);float t=max(.01,clip.x)+.0004;
 vec3 q=(ro+rd*t-c)/stepSize,g=floor(q),sg=step(vec3(0),rd)*2.-1.;
 vec3 delta=stepSize/max(abs(rd),vec3(.00001)),edge=t+mix(fract(q),1.-fract(q),step(vec3(0),rd))*delta;
 vec3 n=vec3(0,1,0);
 for(int i=0;i<86;i++){
  if(t>clip.y||t>=h.t)break;
  vec3 local=(g+.5)*stepSize;
  float len=length(local);vec3 radial=local/max(.02,len);
  float cut=V<5.?moonCut(radial):.14*cellNoise(radial.xy*10.+radial.z*3.);
  if(len<radius-cut){keep(t,normalize(n*.72+radial*.47),m,local);break;}
  if(edge.x<edge.y&&edge.x<edge.z){t=edge.x;edge.x+=delta.x;g.x+=sg.x;n=vec3(-sg.x,0,0);}
  else if(edge.y<edge.z){t=edge.y;edge.y+=delta.y;g.y+=sg.y;n=vec3(0,-sg.y,0);}
  else{t=edge.z;edge.z+=delta.z;g.z+=sg.z;n=vec3(0,0,-sg.z);}
 }
}
// Convert the currently placed actor's lamp back to a world location.
vec3 toWorld(vec3 p){p-=ro;p.xz=actorRot*p.xz;return eye+p;}
void lamp(vec3 p,float s,float m){block(p,vec3(s),m);}
void drone(vec3 p,float s,float light){
 block(p,vec3(.72,.23,.26)*s,4.);block(p+vec3(.05,.13,0)*s,vec3(.23,.23,.20)*s,3.);
 block(p+vec3(.13,0,0)*s,vec3(.23,.07,.71)*s,5.);lamp(p+vec3(.70,0,0)*s,s*.14,light);
}
vec3 escort(vec3 center,vec2 radius,float rate,float phase,float salt,float scale,float lampMat){
 vec2 p=arc(T,radius,rate,phase,salt),v=arc(T+.12,radius,rate,phase,salt)-p;
 vec3 loc=center+vec3(p.x,.13*p.y+.33*profile((T-12.)*.13,salt+7.),p.y);
 place(loc,atan(v.y,v.x));drone(vec3(0),scale,lampMat);place(vec3(0),0.);return loc;
}
void destroyer(){
 float natural=.5+.5*sin(T*.10-.35);
 float ph=eclipsePhase<0.?mix(natural,.5,O*.68):eclipsePhase;
 solarCover=1.-smoothstep(.03,.33,abs(ph-.5));
 shadowPass=(ph-.5)*22.;
 vec2 relative=convoy(T),velocity=trackOrigin(T+.2)-groundOrigin+convoy(T+.2)-relative;
 vec3 ship=vec3(relative.x,2.4+.34*profile((T-12.)*.087,16.)+.085*relative.y,relative.y);
 heroFoot=ship.xz;
 place(ship,atan(-velocity.y,-velocity.x));
 lightAnchor=toWorld(vec3(3.06,.75,1.02));
 if(reaches(vec3(0,.28,0),vec3(5.8,1.65,2.7))){
  for(int i=0;i<13;i++){
   float k=float(i),u=(k+.5)/13.,x=-5.15+10.5*u,w=.19+(1.78+.70*shape)*u;
   block(vec3(x,0,0),vec3(.43,.21+.13*u,w),4.);
   block(vec3(x,.29,0),vec3(.42,.17,w*.79),5.);
   block(vec3(x,-.30,0),vec3(.41,.12,w*.68),3.);
   block(vec3(x,.53,0),vec3(.37,.11,max(.085,w*.46)),4.);
   if(i>2){lamp(vec3(x,.045,w+.025),.075,mix(6.,7.,step(.72,O))); }
  }
  block(vec3(2.00,.73,0),vec3(1.78,.28,.72),4.);
  block(vec3(2.08,1.17,0),vec3(.28,.45,.35),3.);
  block(vec3(2.10,1.57,0),vec3(.39,.18,1.21),5.);
  block(vec3(2.10,1.57,1.22),vec3(.25,.035,.04),7.);
  for(int i=0;i<3;i++){float z=float(i)*.93-.93;block(vec3(5.36,-.02,z),vec3(.31,.29,.36),3.);block(vec3(5.66,-.02,z),vec3(.10,.16,.21),7.);}
 }
 place(vec3(0),0.);
 vec3 patrol=escort(vec3(.4,3.11,-2.35),vec2(5.40,2.68),.24,.36,87.,.65,6.);
 escort(vec3(-.45,1.65,2.12),vec2(4.75,1.73),-.34,2.3,71.,.43,7.);
 if(fire>0.){float f=fract(.92*fireAge);vec3 target=ship+vec3(3.2,0,1.);
  bar(mix(patrol,target,f),mix(patrol,target,min(.98,f+.13)),vec2(.075+.05*burst),7.);}
}
void walker(){
 vec2 relative=survey(T);vec2 heading=trackOrigin(T+.2)-groundOrigin+survey(T+.2)-relative;
 vec3 chassis=vec3(relative.x,1.91+.12*sin(T*2.6)+.17*kick,.32+relative.y);heroFoot=chassis.xz;
 place(chassis,atan(-heading.y,-heading.x));lightAnchor=toWorld(vec3(-2.22,.83,.55));if(reaches(vec3(0,-.4,0),vec3(4.15,2.45,3.1))){
  block(vec3(0,.18,0),vec3(2.24,.51,.95),3.);
  for(int i=0;i<5;i++){float x=float(i)*.83-1.7;block(vec3(x,.71,0),vec3(.38,.21,.88),4.);}
  block(vec3(-1.57,.76,0),vec3(.61,.44,.78),5.);block(vec3(-2.19,.83,0),vec3(.07,.18,.55),7.);
  block(vec3(1.69,1.,-.12),vec3(.37,.32,.48),3.);
  for(int i=0;i<6;i++){
   float j=floor(float(i)*.5),s=mod(float(i),2.)*2.-1.,cy=T*2.7+j*2.09+s*1.57;
   vec3 hip=vec3(-1.52+j*1.47,.18,s*.85),kn=hip+vec3(.38*cos(cy),-.48,s*.86);
   vec3 foot=vec3(hip.x+(.44+.38*shape)*sin(cy),-1.96+.44*max(0.,cos(cy)),s*(1.99+.17*sin(cy)));
   bar(hip,kn,vec2(.22,.24),4.);bar(kn,foot+vec3(0,.12,0),vec2(.12,.14),5.);
   lamp(kn,.23,3.);block(foot,vec3(.38,.12,.25),3.);
  }
  vec3 emitter=vec3(-2.22,.63,.45);vec3 sampleAt=vec3(-3.2+sin(T*.73),-2.12,1.9);
  if(O>.20||fire>0.)bar(emitter,sampleAt,vec2(.026+.045*(kick+fire)),O>.58?6.:7.);
 }
 place(vec3(0),0.);
 float first=floor(groundOrigin.x/3.5);
 for(int i=0;i<9;i++){float id=first+float(i)-4.,x=3.5*id+1.1*hash(vec2(id,seed+2.));
  vec2 mark=vec2(x,canyonCenter(x)-2.65-.8*hash(vec2(id,seed+6.)))-groundOrigin;
  float baseY=heightAt(floor((mark+groundRemainder)/.54));
  float length=.42+.49*hash(vec2(id,seed+8.));vec3 b=vec3(mark.x,baseY+length,mark.y);
  block(b,vec3(.19,length,.19),4.);lamp(b+vec3(0,length+.055,0),.12,7.);}
}
vec3 wheelPoint(float a,float r,float z){return vec3(r*cos(a),r*sin(a),z);}
void station(){
 vec3 center=vec3(-.35,2.25,.1);place(center,-.33+.33*O);
 lightAnchor=toWorld(wheelPoint(T*.075+.78,3.,.29));
 if(reaches(vec3(0,0,-.2),vec3(3.48,3.45,1.03))){
  float turn=T*.075;
  for(int i=0;i<16;i++){
   float a=float(i)*TAU/16.+turn,b=a+TAU/16.;
   float radius=3.+.47*(shape-.5);
   float r1=radius+.12*bass*cos(a*3.-T*.5),r2=radius+.12*bass*cos(b*3.-T*.5);
   vec3 p=wheelPoint(a,r1,0.),q=wheelPoint(b,r2,0.);
   bar(p,q,vec2(.24,.29),i<7?4.:5.);bar(p-vec3(0,0,.75),q-vec3(0,0,.75),vec2(.14),3.);
   bar(p,p-vec3(0,0,.75),vec2(.10),5.);
   if(mod(float(i),3.)<.5)bar(wheelPoint(a,1.32,-.47),p-vec3(0,0,.4),vec2(.115),3.);
   if(mod(float(i),2.)<.5)lamp(p+vec3(0,0,.24),.105,6.);
  }
 }
 place(vec3(0),0.);
 for(int i=0;i<3;i++){
  float x=-5.6+float(i)*1.33;block(vec3(x,-1.6,1.),vec3(.36,1.41,.48),3.);block(vec3(x,-.27,.6),vec3(.45,.19,1.35),4.);
 }
 block(vec3(-3.2,-1.32,1.17),vec3(3.16,.22,.52),4.);
 vec2 occult=arc(T,vec2(.43,.29),.085,.17,67.);
 vec3 orb=vec3(-1.9+mix(2.6,.05,O)+occult.x,1.88+.20*occult.y,-3.7+occult.y);
 ball(orb,1.72,10.);ball(orb+vec3(.44+.82*(1.-O),.12,.96),1.49,2.);
 escort(vec3(.62,.58+.5*O,1.2),vec2(3.1,1.65),.25,1.9,91.,.78,7.);
}
void dome(vec3 p,float s,float stripe){
 for(int j=0;j<4;j++){float k=float(j);
  block(p+vec3(0,(.21+k*.31)*s,0),vec3(1.-.16*k,.20,.85-.13*k)*s,j==1&&stripe>.5?8.:4.);}
 block(p+vec3(.13,.37,.84)*s,vec3(.22,.34,.07)*s,3.);lamp(p+vec3(.48,.58,.88)*s,.085*s,6.);
}
void village(){
 place(vec3(0),0.);
 for(int i=0;i<10;i++){
  float k=float(i),row=floor(k/5.),x=(mod(k,5.)-2.)*2.65+.7*row,z=(row-.58)*3.85;
  vec3 p=vec3(x,heightAt(floor(vec2(x,z)/.54))-.02,z);
  float sz=.69+.36*hash(vec2(k,4.)+seed);
  if(reaches(p+vec3(0,.5,0),vec3(1.35,1.25,1.12)))dome(p,sz,mod(k,3.));
 }
 vec3 base=vec3(-2.28,-.9,.48);
 block(base+vec3(0,1.8,0),vec3(.32,1.83,.31),5.);block(base+vec3(0,1.02,0),vec3(.58,.26,.49),3.);
 vec3 hub=base+vec3(0,3.48,.22);lightAnchor=hub+vec3(0,0,.14);
 for(int i=0;i<5;i++){float a=T*.74+.33*kick+float(i)*TAU/5.,b=a+.36;vec3 d=vec3(cos(a),sin(a),0),e=vec3(cos(b),sin(b),0);
  bar(hub,hub+d*(1.05+.40*shape),vec2(.08),3.);skin(hub+d*.31,hub+d*(1.17+.40*shape),hub+e*(1.08+.40*shape),5.);}
 lamp(hub,.22,6.);
 vec3 tent=vec3(.85,-.63,1.95);
 for(int i=0;i<4;i++){vec3 q=tent+vec3(mod(float(i),2.)*2.15,0,floor(float(i)*.5)*1.42);block(q+vec3(0,.73,0),vec3(.064,.76,.064),3.);}
 for(int i=0;i<5;i++){
  float x=float(i)*.43;vec3 a=tent+vec3(x,1.55+.20*O,.03),b=a+vec3(0,-.28+.09*sin(.8*T+x*3.),1.45);
  skin(a,b,b+vec3(.43,0,0),mod(float(i),2.)<.5?8.:5.);skin(a,b+vec3(.43,0,0),a+vec3(.43,0,0),mod(float(i),2.)<.5?8.:5.);}
 vec2 cartArc=arc(T,vec2(4.45,1.56),-.16,1.2,23.)+vec2(0.,.46);
 vec2 cartTangent=arc(T+.1,vec2(4.45,1.56),-.16,1.2,23.)+vec2(0.,.46)-cartArc;
 vec3 cart=vec3(cartArc.x,heightAt(floor(cartArc/.54))+.33,cartArc.y);
 place(cart,atan(cartTangent.y,cartTangent.x));block(vec3(0),vec3(.44,.25,.33),7.);
 block(vec3(.12,.30,0),vec3(.17,.17,.22),5.);place(vec3(0),0.);
 // The market's long-legged walking lantern comes forward at sundown.
 vec2 lane=vec2(-1.25,3.66)+arc(T,vec2(1.65,.49),.26,1.95,95.);
 vec3 feet=vec3(lane.x,heightAt(floor(lane/.54)),lane.y);
 float stride=sin(T*2.05),scale=.64+.59*O;
 if(reaches(feet+vec3(0,1.02*scale,0),vec3(1.05,1.25,.62)*scale)){
  for(int i=0;i<2;i++){
   float side=float(i)*2.-1.;
   vec3 boot=feet+vec3(.37*stride*side,.14+.14*max(0.,-side*cos(T*2.05)),.19*side)*scale;
   block(boot,vec3(.22,.11,.14)*scale,3.);
   vec3 knee=feet+vec3(-.18+.13*stride*side,.60,.2*side)*scale;
   bar(boot,knee,vec2(.075)*scale,5.);bar(knee,feet+vec3(0,.99,.16*side)*scale,vec2(.095)*scale,3.);
  }
  vec3 body=feet+vec3(0,1.13+.045*abs(stride),0)*scale;
  block(body,vec3(.32,.26,.25)*scale,5.);
  bar(body,body+vec3(-.19,.47,0)*scale,vec2(.10)*scale,3.);
  vec3 hood=body+vec3(-.29,.59,0)*scale;
  block(hood,vec3(.34,.15,.26)*scale,8.);
  block(hood+vec3(-.16,.15,0)*scale,vec3(.19,.10,.24)*scale,5.);
  lamp(hood+vec3(.15,-.035,.26)*scale,.096*scale,6.);
 }
}
void flatRing(vec3 c,vec3 n,float inner,float outer,float m){
 n=normalize(n);float d=dot(n,rd);if(abs(d)<.0001)return;float t=dot(c-ro,n)/d;
 vec3 p=ro+rd*t-c;float r=length(p);if(r<inner||r>outer)return;keep(t,d<0.?n:-n,m,p);
}
void satellite(vec3 p,float a,float s){
 block(p,vec3(.32,.32,.32)*s,5.);
 vec3 span=vec3(cos(a),.22,sin(a));bar(p-span*1.64*s,p+span*1.64*s,vec2(.06*s),3.);
 for(int i=0;i<2;i++){float side=2.*float(i)-1.;vec3 b=p+span*side*.55*s;
  bar(b,b+span*side*.97*s,vec2(.33*s,.09*s),8.);}
 lamp(p+vec3(0,.32,.14)*s,.10*s,6.);
}
void rings(){
 vec3 c=vec3(-.63,1.52,.12);place(vec3(0),0.);voxelWorld(c,2.64,11.);
 vec3 n=normalize(vec3(-.13+.034*kick,.84,mix(.43,-.34,O)+.06*bass));
 for(int i=0;i<8;i++){
  float a=3.21+(.20+.18*shape)*float(i)+.11*kick*cos(float(i)*.62-T*.72);flatRing(c,n,a,a+.13+.1*mod(float(i),3.),i==4?5.:12.);
 }
 float a=T*.24+1.4;vec3 path=normalize(cross(n,vec3(0,0,1))),across=cross(n,path);
 vec2 farOrbit=arc(T,vec2(6.07,5.42),.24,4.2,13.),nearOrbit=arc(T,vec2(3.57,3.19),-.36,.86,45.);
 vec3 p=c+path*farOrbit.x+across*farOrbit.y;
 lightAnchor=p+vec3(0,.32,.14);satellite(p,a,1.12);satellite(c+path*nearOrbit.x+across*nearOrbit.y,a+.8,.44);
 if(fire>0.){vec3 dst=c+normalize(p-c)*2.63;float f=fract(fireAge*.8);bar(mix(p,dst,f),mix(p,dst,min(.98,f+.18)),vec2(.045+.025*burst),7.);}
}
void solarSail(){
 float close=.12+.75*O+.065*bass+.05*(shape-.5),fan=1.-close;
 vec2 course=arc(T,vec2(2.25,1.53),.18,1.71,81.);
 vec2 tangent=arc(T+.12,vec2(2.25,1.53),.18,1.71,81.)-course;
 vec3 base=vec3(-.4+course.x,1.53+.25*course.y+.20*profile((T-12.)*.10,74.),.23+course.y);
 place(base,atan(-tangent.y,-tangent.x));lightAnchor=toWorld(vec3(.38,1.19,0));
 if(reaches(vec3(0,.73,0),vec3(4.9,4.4,3.1))){
  block(vec3(0,-.83,0),vec3(1.49,.25,.37),3.);block(vec3(-1.43,-.73,0),vec3(.47,.14,.28),5.);
  bar(vec3(-1.84,-.68,0),vec3(1.60,-.91,0),vec2(.075),6.);
  vec3 mast=vec3(.38,.31,0);bar(vec3(.30,-.82,0),mast+vec3(0,1.05,0),vec2(.13),5.);
  for(int i=0;i<4;i++){
   float sx=mod(float(i),2.)*2.-1.,sz=floor(float(i)*.5)*2.-1.;
   vec3 a=mast+vec3(sx*.12,.08,sz*.12);
   vec3 b=a+vec3(sx*(1.05+2.43*fan),.70+.34*sz+1.35*close,sz*(.42+1.52*fan));
   vec3 c=a+vec3(sx*(.85+1.96*fan),1.85+1.22*fan+.29*sx,sz*(.51+.75*fan));
   vec3 d=a+vec3(sx*.14,1.31+.54*fan,sz*.20);
   vec3 crease=(b+d)*.5+vec3(sx*.19,.11+.23*bass,sz*.33);
   skin(a,b,crease,8.);skin(a,crease,d,5.);skin(d,crease,c,8.);skin(crease,b,c,5.);
   bar(a,b,vec2(.062),3.);bar(b,c,vec2(.055),3.);bar(d,c,vec2(.047),5.);
   bar(a,crease,vec2(.039),6.);
  }
 }
 place(vec3(0),0.);
 block(vec3(.40,-.82,-1.47),vec3(5.04,.25,.68),3.);
 for(int i=0;i<6;i++){float x=float(i)*1.81-4.18;vec3 a=vec3(x,-1.06,-1.67);
  block(a-vec3(0,1.,0),vec3(.28,.95,.45),3.);bar(a,a+vec3(0,.84,1.52),vec2(.15),4.);
  lamp(a+vec3(0,.92,1.52),.105,6.);}
 vec2 tender=arc(T,vec2(2.18,.98),-.38,.71,53.);
 satellite(vec3(-2.92+tender.x,.11+.13*tender.y,.87+tender.y),T*.3,.38);
}
vec3 fieldPoint(vec3 center,float phi,float angle,float size){
 float r=(2.38+size*pow(max(0.,sin(phi)),1.6))*(1.+.035*sin(phi*4.+T*.34));
 float c=cos(angle),s=sin(angle),across=sin(phi)*r;
 float pole=cos(phi)*r*.88+(2.*O-1.)*.70*sin(phi)*(1.+.45*cos(phi));
 return center+vec3(c*across,pole,s*across);
}
void magnetar(){
 place(vec3(0),0.);vec3 center=vec3(-.52,1.24,0);
 float longitude=.41+.036*(T-12.)+.41*profile((T-12.)*.061,83.)+.63*O;
 lightAnchor=fieldPoint(center,1.28,longitude,1.38);voxelWorld(center,2.20,15.);
 for(int i=0;i<5;i++){
  float f=float(i),angle=f*TAU/5.+longitude;
  float size=1.18+.40*mod(f,2.)+.45*shape+.37*bass;
  for(int j=0;j<8;j++){
   float a=float(j)*3.14159/8.,b=a+.39270;
   vec3 p=fieldPoint(center,a,angle,size),q=fieldPoint(center,b,angle,size);
   bar(p,q,vec2(.087+.035*energy),3.);
   bar(p+vec3(0,.055,.065),q+vec3(0,.055,.065),vec2(.044+.025*kick),mod(f,2.)<.5?6.:7.);
  }
  float phase=fract(T*(.17+f*.007)+.19*f+fire*.17);
  float bead=mix(phase,1.-phase,O)*3.14159;
  lamp(fieldPoint(center,bead,angle,size),.125+.035*hats,10.);
 }
 for(int i=0;i<3;i++){float k=float(i);
  vec3 p=vec3(-5.3+2.0*k,-1.33,2.5+k*.39);block(p,vec3(.49,.21,.36),4.);
  bar(p,p+vec3(.3,.91,0),vec2(.11),3.);lamp(p+vec3(.32,.95,0),.11,7.);}
}
void loom(){
 place(vec3(0),0.);
 for(int i=0;i<4;i++){
  float sx=2.*mod(float(i),2.)-1.,sz=2.*floor(float(i)*.5)-1.;
  vec3 p=vec3(sx*3.80,-.63,sz*1.86);
  block(p,vec3(.58,.51,.59),4.);bar(p,p+vec3(-.20*sx,4.43,0),vec2(.23,.26),3.);
  block(p+vec3(-.16*sx,3.55,0),vec3(.43,.48,.43),4.);lamp(p+vec3(-.18*sx,3.99,.18),.15,6.);
 }
 for(int j=0;j<2;j++){
  float z=2.*float(j)*1.86-1.86;bar(vec3(-3.61,3.72,z),vec3(3.61,3.72,z),vec2(.21,.24),4.);
  float x=(float(j)*2.-1.)*3.54;
  bar(vec3(x,2.48,-1.89),vec3(x,2.48,1.89),vec2(.34,.32),5.);
  for(int i=0;i<6;i++){float n=float(i),a=n*TAU/6.+T*.8;
   vec3 end=vec3(x+.64*cos(a),2.48+.64*sin(a),2.03);
   bar(vec3(x,2.48,2.03),end,vec2(.079),3.);}
 }
 for(int i=0;i<10;i++){
  float k=float(i),z=(k-4.5)*.31,phase=k*.62+T*1.23;
  float dip=.37+O*(1.49+.82*shape)+.30*bass+.15*sin(phase)+.38*profile((T-12.)*.11+k*.40,29.);
  vec3 last=vec3(-3.48,2.52,z);
  for(int j=1;j<=5;j++){
   float u=float(j)/5.;vec3 next=vec3(mix(-3.48,3.48,u),2.52-dip*(4.*u*(1.-u))+.22*sin(phase+u*5.)*(1.-abs(2.*u-1.)),z);
   bar(last,next,vec2(.052+.035*detail),mod(k,3.)<.5?7.:8.);last=next;
  }
 }
 float x=2.86*sin(T*.84);vec3 bob=vec3(x,1.65-.54*O+.23*cos(T*.84),1.90);lightAnchor=bob+vec3(.36,0,.23);
 bar(vec3(x,3.65,1.87),bob,vec2(.068),3.);block(bob,vec3(.47,.25,.21),5.);lamp(bob+vec3(.36,0,.23),.13,6.);
 block(vec3(0,-.80,.30),vec3(4.7,.19,2.47),4.);
 for(int i=0;i<5;i++){float k=float(i);vec3 p=vec3(k*1.9-4.5,-.95,-3.95);
  block(p,vec3(.44,.92,.47),3.);block(p+vec3(0,.9,0),vec3(.49,.13,.55),5.);}
}
void palette(){
 if(V<.5){body=vec3(.42,.57,.65);metal=vec3(.17,.25,.32);ivory=vec3(.78,.83,.76);gold=vec3(1.,.53,.19);ice=vec3(.19,.81,1.);groundCol=vec3(.21,.49,.52);skyA=vec3(.028,.040,.093);skyB=vec3(.45,.60,.71);}
 else if(V<1.5){body=vec3(.59,.69,.68);metal=vec3(.17,.22,.29);ivory=vec3(.99,.77,.41);gold=vec3(1.,.35,.19);ice=vec3(.55,.99,1.);groundCol=vec3(.47,.73,.81);skyA=vec3(.070,.14,.24);skyB=vec3(.70,.80,.84);}
 else if(V<2.5){body=vec3(.53,.62,.58);metal=vec3(.18,.24,.29);ivory=vec3(.80,.83,.69);gold=vec3(1.,.64,.22);ice=vec3(.31,.82,.90);groundCol=metal;skyA=vec3(.012,.043,.069);skyB=vec3(.15,.31,.32);}
 else if(V<3.5){body=vec3(.82,.53,.31);metal=vec3(.31,.20,.22);ivory=vec3(.94,.79,.53);gold=vec3(1.,.64,.18);ice=vec3(.32,.85,.78);groundCol=vec3(.82,.49,.28);skyA=vec3(.20,.17,.30);skyB=vec3(.90,.55,.42);}
 else if(V<4.5){body=vec3(.47,.40,.56);metal=vec3(.17,.19,.31);ivory=vec3(.90,.82,.70);gold=vec3(1.,.63,.34);ice=vec3(.47,.81,.96);groundCol=vec3(.64,.59,.67);skyA=vec3(.028,.024,.084);skyB=vec3(.23,.18,.29);}
 else if(V<5.5){body=vec3(.38,.54,.55);metal=vec3(.15,.22,.24);ivory=vec3(.88,.91,.79);gold=vec3(.99,.69,.28);ice=vec3(.32,.83,.87);groundCol=metal;skyA=vec3(.021,.068,.084);skyB=vec3(.16,.31,.34);}
 else if(V<6.5){body=mix(vec3(.78,.29,.35),vec3(.22,.55,.79),O);metal=vec3(.21,.16,.25);ivory=vec3(.94,.74,.62);gold=mix(vec3(1.,.42,.17),vec3(.24,.84,1.),O);ice=mix(vec3(.90,.32,.63),vec3(.65,.50,1.),O);groundCol=metal;skyA=vec3(.067,.020,.105);skyB=vec3(.32,.13,.23);}
 else{body=vec3(.42,.58,.53);metal=vec3(.19,.26,.24);ivory=vec3(.85,.72,.56);gold=vec3(1.,.61,.21);ice=vec3(.37,.85,.81);groundCol=vec3(.45,.43,.38);skyA=vec3(.064,.104,.13);skyB=vec3(.39,.47,.45);}
 body=hueTurn(body,bodyHue);groundCol=hueTurn(groundCol,bodyHue);gold=hueTurn(gold,accentHue);ice=hueTurn(ice,accentHue);
}
float colorBand(vec3 p,vec3 n){
 vec3 w=abs(n);vec2 face=w.y>.60?p.xz:w.x>w.z?p.zy:p.xy;
 // Each solid owns its own stepped surface sample, fixed to local material.
 float chip=mix(.074,.31,texels);face=(floor(face/chip)+.5)*chip;
 float scale=mix(1.10,3.4,detail);vec2 f=face*vec2(1.12,.86)*scale;
 vec2 cell=floor(f);float rnd=hash(cell+.31*seed);
 vec2 uv=fract(f);float panel=step(.075,uv.x)*step(.090,uv.y);
 float mark=step(.87,rnd)*step(.27,uv.x)*step(uv.x,.52)*step(.69,uv.y)*step(uv.y,.83);
 float chipEdge=step(1.-.52*fracture,rnd)*step(uv.x,.06+.15*fracture)*step(.37,uv.y)*step(uv.y,.70);
 return .84+.17*rnd+.10*panel-.13*(1.-panel)*detail+.16*mark-.14*chipEdge;
}
float orbitalLight(vec3 p){float spread=mix(3.75,6.4,solarCover);float dist=length((p.xz-vec2(shadowPass-.9,.18))*vec2(.65,1.));
 return 1.-solarCover*(1.-smoothstep(.43*spread,1.3*spread,dist))*.82;}
vec3 shade(){
 float m=h.mat;vec3 wp=eye+ray*h.t,n=h.n,p=h.local;
 vec3 albedo=body;float emission=0.,relief=1.;
 if(m<1.5){
  if(V<.5){
   float basin=cellNoise(p.xz*.30+seed*.3)+.29*cellNoise(p.xz*.90);
   albedo=mix(groundCol*.53,groundCol+vec3(.19,.14,.08),smoothstep(.49,.70,basin));
   float wake=fract(.34*p.z+.18*p.x+.14*cellNoise(p.xz)+.044*T);
   if(basin<.65)albedo+=ice*.10*(1.-smoothstep(.015,.08,abs(wake-.5)))*detail;
  }else if(V<1.5){
   float gap=abs(p.z-canyonCenter(p.x));float ch=1.-smoothstep(.25,1.44,gap);
   albedo=mix(groundCol*(.84+.2*cellNoise(p.xz)),mix(ice,gold,O)*.55,ch);
   emission=ch*(.29+.35*kick+.15*O)*(.70+.30*cos(2.*p.x-.8*T));
  }else if(V<3.5){
   float dune=sin(2.58*p.z+.87*p.x+.33*sin(p.x*1.8));albedo=groundCol*(.84+.10*dune+.11*cellNoise(p.xz));
   albedo=mix(albedo,albedo*vec3(.68,.63,.76),.50*O);
  }else{albedo=groundCol*(.76+.14*cellNoise(p.xz));}
 }else if(m<2.5){albedo=skyA*.33+vec3(.015);}
 else if(m<3.5){albedo=metal;}
 else if(m<4.5){albedo=body;}
 else if(m<5.5){albedo=ivory;}
 else if(m<6.5){albedo=gold;emission=.73+.24*kick+.24*fire;}
 else if(m<7.5){albedo=ice;emission=.72+.26*hats+.20*fire;}
 else if(m<8.5){
  if(V>4.5&&V<5.5)albedo=mix(gold,ivory,.37+.30*step(.48,fract(2.13*p.y+.24*p.x)));
  else if(V>2.5&&V<3.5)albedo=mix(ice*.46,body,.15);
  else albedo=mix(gold,body,.48);
 }else if(m<10.5){albedo=gold;emission=1.36+.22*flare;}
 else if(m<11.5){vec3 r=normalize(p);float rim=moonCut(r);
  albedo=mix(ivory,body,smoothstep(-.06,.21,rim));albedo*=.71+.26*cellNoise(r.xy*8.+r.z*2.);
  float belt=1.-smoothstep(.015,.11,abs(dot(r,normalize(vec3(-.13,.84,mix(.43,-.34,O))))+.18));relief*=1.-.55*belt;}
 else if(m<12.5){float rr=length(p);albedo=mix(gold,ivory,.33+.30*sin(rr*27.));}
 else{vec3 q=normalize(p);float seam=abs(sin(10.*q.x+2.*q.z+3.*sin(4.*q.y+.16*T)));
  albedo=mix(body*.59,ivory,.45*cellNoise(q.yz*9.+q.x));float hot=1.-smoothstep(.035,.17+.06*fracture,seam);
  albedo=mix(albedo,gold,hot);emission=hot*(.48+.47*bass+.20*fire);}
 float facing=max(0.,dot(n,lightDir)),bounce=.08*max(0.,n.y);
 float lit=.31+bounce+.70*facing;float tile=colorBand(p,n);
 if(V<.5){lit*=orbitalLight(wp);if(m>2.5&&m<5.5)lit*=1.-.48*solarCover;}
 if(V>2.5&&V<3.5)lit*=1.-.36*O;
 if(m<1.5){
  vec2 footprint=V<1.5?heroFoot+vec2(-.53,.22):vec2(-.80,.18);
  vec2 span=V<1.5?vec2(3.95,1.55):vec2(2.6,1.4);
  lit*=1.-.38*exp(-1.50*dot((wp.xz-footprint)/span,(wp.xz-footprint)/span));
 }
 float practical=exp(-.78*length(lightAnchor-wp))*(.12+.38*kick+.46*fire);
 if(V<.5&&m>2.5&&m<5.5)practical+=.24*fire*exp(-abs(p.x-2.1)*.67)*max(0.,n.y);
 float glint=pow(max(0.,dot(reflect(-lightDir,n),-ray)),21.)*(.11+.19*flare);
 if(m<2.5||m>8.5)glint*=.40;
 // The short percussion strike energizes contact lamps and scattered seams.
 float section=hash(floor(p.xz*2.)+floor(p.y*3.));
 float score=step(.69,section)*step(.70,fract(1.41*p.y+.24*p.x));
 if(m>=5.5&&m<7.5)emission+=snare*(.22+.68*section)+.14*energy;
 else if(m>=3.5&&m<8.5)emission+=score*.32*snare*(.3+fracture);
 vec3 c=albedo*lit*tile*relief+albedo*emission+ivory*glint+gold*practical*(.27+.73*albedo);
 c+=skyB*.024*max(0.,1.-dot(n,-ray));
 return mix(c,skyB*.75,.52*smoothstep(24.,94.,h.t));
}
vec3 background(){
 vec3 d=ray;
 float haze=exp(-pow((d.y+.015)*3.6,2.));vec3 c=mix(skyA,skyB,haze*.86);
 if(V<.5||V>3.5||V>1.5&&V<2.5){
  vec2 s=d.xz/max(.20,1.+d.y)*185.;
  float gl=hash(floor(s)+seed);if(gl>.985&&length(fract(s)-.5)<.24)c+=ivory*(.38+.38*gl);
 }
 return c;
}
// Scattered light has a finite world radius and is cut off by the nearest
// visible surface. Small foreground parts can pass in front of its hot center.
vec3 scattered(vec3 src,float radius,vec3 tint,float power){
 vec3 q=src-eye;float z=dot(q,ray);if(z<=0.)return vec3(0);
 float rr=dot(q-ray*z,q-ray*z)/(radius*radius);
 if(rr>12.)return vec3(0);
 float visible=1.-smoothstep(-.08,radius*1.6,z-h.t);
 return tint*power*visible*(.21*exp(-rr*.91)+.36*exp(-rr*6.1));
}
float discField(vec2 uv,vec2 c,float r){return 1.-smoothstep(r-.002,r+.002,length(uv-c));}
void main(){
 vec2 logical=floor(gl_FragCoord.xy/RENDERSIZE*vec2(320,180))+.5;
 vec2 film=(logical-vec2(160,90))/180.;
 V=floor(clamp(vignette,0.,7.)+.5);T=max(0.,motionClock);O=smoothstep(0.,1.,opposite);
 seed=floor(worldSeed*73.);fire=(1.-smoothstep(.50,1.35,fireAge))*(.65+.35*burst);
 groundOrigin=V<1.5?trackOrigin(T):vec2(0);groundTile=floor(groundOrigin/.54);
 groundRemainder=groundOrigin-.54*groundTile;heroFoot=vec2(0);
 solarCover=0.;shadowPass=0.;lightAnchor=vec3(0);palette();
 float az=.44+.30*O,el=.39;vec3 target=vec3(0,.72,0);
 if(V<.5){az=.40-.42*O;el=.235+.12*O;target.y=1.40;}
 else if(V<1.5){az=.50-.51*O;el=.30+.20*O;target.y=.62;}
 else if(V<2.5){az=.52-.66*O;el=.24+.13*O;target.y=1.49;}
 else if(V<3.5){az=.52+.35*O;el=.20+.06*O;target.y=.12;}
 else if(V<4.5){az=.57-.46*O;el=.50-.25*O;target.y=1.50;}
 else if(V<5.5){az=.71-.68*O;el=.36+.17*O;target.y=1.13;}
 else if(V<6.5){az=.39+.89*O;el=.25+.18*O;target.y=1.22;}
 else{az=.50-.94*O;el=.38+.18*O;target.y=1.13;}
 az+=.045*(worldSeed-.5)+.045*(width-.5);
 float dist=mix(23.0,9.7,cameraZoom);
 target+=vec3((cameraX-.50)*5.3,(cameraY-.50)*3.4,0.);
 vec3 from=vec3(sin(az)*cos(el),sin(el),cos(az)*cos(el));eye=target+dist*from;
 look=normalize(target-eye);camR=normalize(cross(look,vec3(0,1,0)));camU=cross(camR,look);
 ray=normalize(look*1.42+camR*film.x+camU*film.y);
 lightDir=normalize(vec3(-.60+.38*O,.74,.46-.86*O));
 h.t=FAR;h.mat=0.;h.n=vec3(0,1,0);h.local=vec3(0);place(vec3(0),0.);
 if(V<.5)destroyer();else if(V<1.5)walker();else if(V<2.5)station();else if(V<3.5)village();
 else if(V<4.5)rings();else if(V<5.5)solarSail();else if(V<6.5)magnetar();else loom();
 place(vec3(0),0.);
 if(V<1.5||V>2.5&&V<3.5||V>6.5)terrain();
 vec3 c=background();
 // Directional celestial lights are seen between foreground solids. Their
 // image positions follow the camera basis as the world camera dollies/pans.
 vec2 skyFilm=film+vec2(.14*(az-.45),.22*(el-.35));
 if(V<.5){vec2 sc=vec2(-.48,.37);float r=.092;
  float core=discField(skyFilm,sc,r),moon=discField(skyFilm,sc+vec2(.21*(1.-solarCover),.003),r*.96);
  float halo=exp(-abs(length(skyFilm-sc)-r)*37.);
  c+=gold*(core+.27*halo*(.7+flare));c=mix(c,skyA*.17,moon*solarCover);
 }else if(V>2.5&&V<3.5){
  vec2 a=vec2(-.50,.38),b=vec2(-.27,.315);
  c+=vec3(1.0,.76,.41)*(discField(skyFilm,a,.078)+.095*exp(-12.*length(skyFilm-a)))*(1.-.58*O);
  c+=vec3(.96,.47,.19)*discField(skyFilm,b,.042)*(1.-.39*O);
 }
 if(h.t<FAR)c=shade();
 float pulse=.25+.40*kick+.24*snare+.85*fire+.20*burst;
 vec3 practicalColor=(V>.5&&V<1.5||V>3.5&&V<4.5)?ice:gold;
 c+=scattered(lightAnchor,.24+.71*flare+.49*fire,practicalColor,pulse);
 if(fire>.01){
  // The short discharge travels across the local rig. The anchor is on the
  // wheel, bell, survey mast or shuttle appropriate to this tableau.
  vec3 travel=V<.5?vec3(-3.6,.13,.45):V<1.5?vec3(-1.3,-1.9,.40):
              V<2.5?vec3(2.5,-.65,1.0):V<3.5?vec3(.83,-2.35,.16):
              V<4.5?-normalize(lightAnchor-vec3(-.63,1.52,.12))*2.2:
              V<5.5?vec3(2.04,.76,.35):V<6.5?vec3(-1.44,1.89,-.1):vec3(-2.43,-.33,-.5);
  vec3 src=lightAnchor+travel*smoothstep(0.,.95,fireAge);
  c+=scattered(src,.25+.31*burst,practicalColor,fire*(1.3+.55*flare));
 }
 // A finite exposure curve preserves the small hot core and its colored edge.
 c=max(vec3(0.),c);c=c/(.91+.20*c);
 float d=hash(mod(floor(logical),8.))-.5;
 c=floor(clamp(c+d/115.,0.,1.)*95.+.5)/95.;
 gl_FragColor=vec4(c,1.);
}
