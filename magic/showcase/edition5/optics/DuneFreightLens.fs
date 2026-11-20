/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A tracked sandcrawler crosses a dune sea. Separate bogies and a sprung hull carry a working salvage manipulator through drifting dust.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "INPUTS": [
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1000000.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "bodyHue",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "accentHue",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "detail",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "shape",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "bass",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "kick",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "snare",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "hats",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "energy",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "width",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "structure",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "instrumentMix",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "laserGain",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.55
  },
  {
   "NAME": "depthView",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "worldSeed",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.37
  },
  {
   "NAME": "lensZoom",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensX",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensY",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensRoll",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  }
 ],
 "IMPORTED": {
  "oxideMap": {
   "PATH": "DuneFreight-DuneOxide.png"
  },
  "basinMap": {
   "PATH": "DuneFreight-DuneBasin.png"
  }
 }
}*/

// Performer lens, applied before scene geometry and material evaluation.
vec2 orchardLensUV() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 film = (gl_FragCoord.xy / RENDERSIZE - 0.5) * aspect;
    float a = (lensRoll - 0.5) * 6.283185307;
    film = mat2(cos(a), sin(a), -sin(a), cos(a)) * film;
    return 0.5 + film * exp2((0.5-lensZoom)*2.4) / aspect + (vec2(lensX,lensY)-0.5)*0.84;
}
vec4 orchardLensPixel() {
    return vec4(orchardLensUV() * RENDERSIZE, gl_FragCoord.zw);
}


// Open desert coordinates use Z up, with the vehicle travelling nose-first
// along -X. The chassis moves relative to the independently rotating bogies.
struct Surface {float t;vec3 n;float id;vec3 local;};
struct Slab {float lo;float hi;vec3 n;};
float hsh(vec2 w){vec3 a=fract(vec3(w.xyx)*.1031);a+=dot(a,a.yzx+31.32);return fract((a.x+a.y)*a.z);}
float sandNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hsh(i),hsh(i+vec2(1,0)),f.x),mix(hsh(i+vec2(0,1)),hsh(i+1.),f.x),f.y);}
float dunes(vec2 p){return .55*sandNoise(p)+.28*sandNoise(vec2(-p.y,p.x)*2.13+14.)+.12*sandNoise(p*4.53-3.)+.05*sandNoise(p*8.71);}
vec3 pigments(vec3 p,float h){vec3 v=vec3(.57735);float a=h*6.283185;return max(vec3(0),p*cos(a)+cross(v,p)*sin(a)+v*dot(v,p)*(1.-cos(a)));}
vec2 mirrorUV(vec2 p){return 1.-abs(2.*fract(.5*p)-1.);}
// In absolute road coordinates the crawler always heads nose-first down -X.
 // The camera is almost still while it passes a marker, then rolls on to
 // the next viewpoint. Rebase by the camera's X position for long sets.

// A journey is indexed by its signed sector number. Splitting the number into
// two small coordinates preserves different addresses far from the origin.
// Interpolate adjacent seed settings so an assigned MIDI knob remains playable.
float sectorKey(float sector,float lane) {
    vec2 cell=vec2(mod(sector,373.),floor(sector/373.))+vec2(lane*11.3,lane*.917);
    float seed=worldSeed*61.;
    vec2 address=cell+floor(seed)*vec2(.753,3.31);
    return mix(hsh(address),hsh(address+vec2(.753,3.31)),smoothstep(0.,1.,fract(seed)));
}
float routeField(float position,float lane){
    float a=floor(position);
    return mix(sectorKey(a,lane),sectorKey(a+1.,lane),smoothstep(0.,1.,fract(position)));
}

float freightX(float t){return -1.90*sin(.49*(t-2.2));}
float roadOrigin(float t){return -.95*t-freightX(t);}
float laneHeight(float x){return .014*sin(x*2.2);}
vec3 freight(float t){return vec3(freightX(t),0.,laneHeight(-.95*t)-.012);}
// As the camera tracks the convoy, new route cells bring their own geology.
float roadCell(float t){return floor((roadOrigin(t)+9.)/18.);}
float markerX(float t,float id){return id*18.-roadOrigin(t)-2.09+1.48*(sectorKey(id,1.)-.5);}
float ride(float t){return .021*sin(2.73*t)+.011*sin(4.61*t-1.2)+.031*bass+.040*kick;}
void plane(vec3 ro,vec3 rd,vec3 n,float b,inout Slab s){
 float c=b-dot(n,ro),a=dot(n,rd);if(abs(a)<.00001){if(c<0.)s.hi=-1.;return;}
 float d=c/a;if(a<0.){if(d>s.lo){s.lo=d;s.n=n;}}else s.hi=min(s.hi,d);
}
void stamp(float t,vec3 n,float id,vec3 local,inout Surface h){if(t>.003&&t<h.t){h.t=t;h.n=normalize(n);h.id=id;h.local=local;}}

// Jointed sandstone cap over a sloping alluvial fan. The notch and the
// bedding heights belong to the locality; they stay fixed as the rig passes.
float mesaHeight(vec2 q,float peak,float fissure){
    float erosion=.105*sandNoise(q*6.+fissure*37.)+.042*sandNoise(q*18.+3.);
    float rim=1.-max(abs(q.x)*.98+.23*abs(q.y),abs(q.y)*.92+.18*abs(q.x))+erosion;
    float cut=.22*exp(-abs(q.x-.80*fissure+.32)*8.)*smoothstep(-.1,.65,q.y);
    float slab=smoothstep(.26,.36,rim-cut)*(.39+.07*sandNoise(q*10.));
    float cap=smoothstep(.40,.47,rim-cut)*(.25+.02*sin(q.x*17.+q.y*4.));
    return peak*(.26*smoothstep(0.,.42,rim)+slab+cap)-.29;
}
void bluff(vec3 eye,vec3 rd,float t,float id,inout Surface h){
    float fault=sectorKey(id,32.);
    float province=worldSeed+.85*(sectorKey(id,36.)-.5);
    float peak=.44+(2.55+5.94*fault)*smoothstep(.31,.84,province);
    vec2 size=vec2(3.4+6.4*sectorKey(id,34.),3.5+3.1*fault);
    vec2 center=vec2(34.*id-roadOrigin(t)+12.+10.*(sectorKey(id,35.)-.5),
                     26.+7.4*sectorKey(id,31.));
    float begin=max(.01,(center.y-size.y*1.12-eye.y)/rd.y);
    float end=min(h.t,(center.y+size.y*1.12-eye.y)/rd.y);
    if(end<=begin)return;
    vec2 a=eye.xy+rd.xy*begin-center,b=eye.xy+rd.xy*end-center;
    if(min(a.x,b.x)>size.x*1.15||max(a.x,b.x)<-size.x*1.15||
       min(eye.z+begin*rd.z,eye.z+end*rd.z)>peak)return;
    float split=sectorKey(id,33.);
    float last=begin;
    for(int j=0;j<14;j++){
        float far=mix(begin,end,(float(j)+1.)/14.);
        vec3 q=eye+far*rd;
        if(q.z<mesaHeight((q.xy-center)/size,peak,split)){
            float near=last;
            for(int k=0;k<5;k++){
                float d=.5*(near+far);q=eye+d*rd;
                if(q.z<mesaHeight((q.xy-center)/size,peak,split))far=d;else near=d;
            }
            q=eye+far*rd;
            vec2 uv=(q.xy-center)/size;
            vec2 dx=vec2(.045/size.x,0),dy=vec2(0,.045/size.y);
            vec3 n=vec3(mesaHeight(uv-dx,peak,split)-mesaHeight(uv+dx,peak,split),
                        mesaHeight(uv-dy,peak,split)-mesaHeight(uv+dy,peak,split),.09);
            stamp(far,n,18.,vec3(q.xy-center,q.z),h);
            return;
        }
        last=far;
    }
}

void box(vec3 ro,vec3 rd,vec3 ctr,vec3 r,float id,inout Surface h){
 vec3 inv=(2.*step(vec3(0),rd)-1.)/max(abs(rd),vec3(.00001));vec3 mid=(ctr-ro)*inv,e=r*abs(inv);
 vec3 near=mid-e,far=mid+e;float t=max(near.x,max(near.y,near.z));
 if(t>.003&&t<min(far.x,min(far.y,far.z))&&t<h.t){vec3 n=near.x>=max(near.y,near.z)?vec3(-sign(rd.x),0,0):(near.y>near.z?vec3(0,-sign(rd.y),0):vec3(0,0,-sign(rd.z)));stamp(t,n,id,ro+rd*t-ctr,h);}
}
void ellipsoid(vec3 ro,vec3 rd,vec3 ctr,vec3 radius,float id,inout Surface h){
 vec3 oc=(ro-ctr)/radius,dr=rd/radius;float a=dot(dr,dr),b=dot(oc,dr),c=dot(oc,oc)-1.;float disc=b*b-a*c;
 if(disc<0.)return;float t=(-b-sqrt(disc))/a;vec3 p=ro+t*rd-ctr;stamp(t,p/(radius*radius),id,p,h);
}
void rod(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float id,inout Surface h){
 vec3 ba=b-a,oa=ro-a;float bl=dot(ba,ba),k=dot(ba,rd),m=dot(ba,oa);
 float aa=bl-k*k,bb=bl*dot(rd,oa)-m*k,cc=bl*dot(oa,oa)-m*m-radius*radius*bl;
 float disc=bb*bb-aa*cc;if(disc<0.||aa<.0000001)return;float t=(-bb-sqrt(disc))/aa;float y=m+t*k;
 if(y>0.&&y<bl){vec3 q=oa+rd*t-ba*y/bl;stamp(t,q,id,vec3(y/bl,length(q),0),h);}
}
void craneJoints(float t,out vec3 a,out vec3 b,out vec3 c){
 a=vec3(-.54,-.612,1.09);
 b=a+vec3(-.13,-.33,.27+.09*sin(.55*t)+.048*kick);
 c=b+vec3(.01+.15*sin(.28*t),-.31-.25*structure,-.27+.07*sin(.91*t+.2));
}
void hull(vec3 ro,vec3 rd,float t,inout Surface h){
 float lift=ride(t); vec3 o=ro-vec3(0,0,lift);
 // A slanted prow overhangs the suspension; the clipped roof sweeps back
 // into a separate bridge and the long forward viewing gallery.
 Slab s;s.lo=.001;s.hi=h.t;s.n=vec3(0);
 plane(o,rd,vec3(-1,0,-.47),1.03,s);plane(o,rd,vec3(1,0,.14),1.43,s);
 plane(o,rd,vec3(0,1,-.073),.574,s);plane(o,rd,vec3(0,-1,-.073),.574,s);
 plane(o,rd,vec3(0,0,-1),-.478,s);plane(o,rd,vec3(.101,0,1),1.42,s);
 plane(o,rd,vec3(-.59,0,1),2.25,s);
 if(s.lo<s.hi)stamp(s.lo,s.n,1.,o+s.lo*rd,h);
 box(o,rd,vec3(-.93,0,1.49),vec3(.355,.53,.095),2.,h);
 box(o,rd,vec3(-1.04,-.062,1.602),vec3(.24,.392,.061),2.,h);
 box(o,rd,vec3(.69,0,1.355),vec3(.31,.43,.072),3.,h);
 for(int i=0;i<3;i++){
      float k=float(i);vec3 v=vec3(.51+.16*k,.025,1.51);
      rod(o,rd,v-vec3(0,0,.10),v+vec3(0,0,.12+.035*k),.044,5.,h);
      box(o,rd,v+vec3(0,0,.085+.035*k),vec3(.063,.058,.022),5.,h);
 }
 box(o,rd,vec3(-1.21,-.517,1.56),vec3(.113,.038,.048),5.,h);
 ellipsoid(o,rd,vec3(-1.227,-.552,1.56),vec3(.086,.019,.027),7.,h);
 box(o,rd,vec3(-1.225,.47,1.56),vec3(.104,.034,.039),5.,h);
 ellipsoid(o,rd,vec3(-1.289,.469,1.56),vec3(.060,.034,.027),7.,h);
 box(o,rd,vec3(.46,-.623,.82),vec3(.28,.040,.210),4.,h);
 box(o,rd,vec3(-.005,-.63,.69),vec3(.158,.038,.14),3.,h);
 // Salvage crane: perched joint, separately travelling piston and grippers.
 vec3 a,b,c;craneJoints(t,a,b,c);
 vec3 e=c+vec3(.024,0,-.17);
 rod(o,rd,a,b,.055,5.,h);rod(o,rd,b,c,.040,6.,h);rod(o,rd,c,e,.016,5.,h);
 rod(o,rd,a+vec3(.064,0,-.072),b+vec3(.039,0,-.06),.015,6.,h);
 ellipsoid(o,rd,b,vec3(.065,.057,.061),6.,h);ellipsoid(o,rd,c,vec3(.041),5.,h);
 float open=.047+.029*sin(t*1.1)+.019*snare;
 rod(o,rd,e,e+vec3(-open,-.015,-.081),.013,6.,h);rod(o,rd,e,e+vec3(open,.019,-.077),.013,6.,h);
}
void track(vec3 ro,vec3 rd,vec3 ctr,float t,inout Surface h){
 float prior=h.t;vec3 o=ro-ctr;float l=.33,r=.205,w=.145;
 // The racetrack is the union of a central tread bed and its two complete
 // rounded ends, including exposed circular axle caps.
 box(o,rd,vec3(0),vec3(l,w,r),10.,h);
 for(int j=0;j<2;j++){
   float side=2.*float(j)-1.;vec3 end=vec3(side*l,0,0);
   rod(o,rd,end-vec3(0,w,0),end+vec3(0,w,0),r,10.,h);
   if(abs(rd.y)>.00001){float face=rd.y>0.?-w:w;float hit=(face-o.y)/rd.y;
     vec3 q=o+hit*rd-end;if(dot(q.xz,q.xz)<r*r)stamp(hit,vec3(0,sign(face),0),10.,o+hit*rd,h);}
 }
 // Replace the box-local UVs and side tangents with continuous track space.
 if(h.id==10.&&h.t<prior)h.local=ro+rd*h.t-ctr;
}
void surveySite(vec3 ro,vec3 rd,float t,float id,inout Surface h){
 float station=markerX(t,id);
 float shelter=1.-smoothstep(12.,16.,abs(station));
 if(shelter<.001)return;
 float erosion=.76+.70*sectorKey(id,3.);
 float lean=sectorKey(id,6.)-.5;
 vec3 pilot=vec3(station-.82+.065*sin(.28*t),-1.48+.19*lean+.04*cos(.43*t),
                 .073+.009*sin(3.2*t)-(.40*(1.-shelter)));
 // Eroded survey markers in the gravel are fixed to the road. The walking
 // surveyor stays among these while the much larger freight rig passes.
 ellipsoid(ro,rd,vec3(station+1.57+.60*lean,-1.49,.069),vec3(.226,.129,.109)*erosion*shelter,16.,h);
 ellipsoid(ro,rd,vec3(station+1.39+.59*lean,-1.56,.025),vec3(.106,.076,.057)*erosion*shelter,16.,h);
 ellipsoid(ro,rd,vec3(station-2.63,-.94,.092),vec3(.184,.126,.133)*(.71+.68*sectorKey(id,7.))*shelter,16.,h);
 ellipsoid(ro,rd,pilot+vec3(0,0,.113),vec3(.056,.046,.081),13.,h);
 ellipsoid(ro,rd,pilot+vec3(-.016,0,.217),vec3(.062,.052,.040),14.,h);
 box(ro,rd,pilot+vec3(-.046,-.037,.222),vec3(.022,.009,.010),7.,h);
 for(int i=0;i<2;i++){float k=2.*float(i)-1.;vec3 hip=pilot+vec3(0,.030*k,.079);
  vec3 knee=hip+vec3(.050*k*sin(2.4*t),.027*k,-.066);vec3 toe=knee+vec3(-.036,.014*k,-.065);
  rod(ro,rd,hip,knee,.013,13.,h);rod(ro,rd,knee,toe,.009,13.,h);box(ro,rd,toe,vec3(.033,.014,.010),13.,h);}
}
Surface machine(vec3 ro,vec3 rd,float t,float limit,bool robot){
 Surface h;h.t=limit;h.n=vec3(0,0,1);h.id=0.;h.local=vec3(0);
 vec3 worldRay=ro;ro-=freight(t);
 vec3 center=vec3(-.05,0,.85);vec3 rel=ro-center;float proj=dot(rel,rd);
 if(dot(rel,rel)-proj*proj<5.5){hull(ro,rd,t,h);
   for(int i=0;i<2;i++)for(int j=0;j<2;j++){
      float side=2.*float(j)-1.;float x=-.88+float(i)*1.62;
      vec3 ctr=vec3(x,side*.516,.218+laneHeight(-.95*t+x)-laneHeight(-.95*t)+.003*sin(2.61*t+float(i)*1.7+.31*side));
      track(ro,rd,ctr,t,h);
      // Fixed wheel carrier against sprung upper body. Both attachment
      // eyes and the diagonal lower control arms bear visible load.
      vec3 upper=vec3(x+.12,side*.56,.565+ride(t));
      rod(ro,rd,ctr+vec3(-.19,side*.039,.011),upper,.058,5.,h);
      rod(ro,rd,ctr+vec3(.21,side*.037,.016),upper,.052,6.,h);
      box(ro,rd,upper,vec3(.155,.055,.095),5.,h);
      box(ro,rd,vec3(x,side*.45,.405+ride(t)*.30),vec3(.29,.11,.083),5.,h);
   }}
 if(robot){
     float cell=roadCell(t);
     for(int i=0;i<3;i++)surveySite(worldRay,rd,t,cell+float(i)-1.,h);
 }
 return h;
}
float terrain(vec2 p,float t){
 p.x+=roadOrigin(t);float farF=smoothstep(1.8,9.,abs(p.y));
 vec2 a=p*.12+vec2((worldSeed-.37)*7.,4.7);
 float geology=sandNoise(vec2(.123*a.x,2.3+worldSeed*5.));
 float wind=sin(a.x*2.6+a.y*4.1+1.84*sin(a.y*.8)+.71*sandNoise(a*3.));
 return laneHeight(p.x)+farF*(.17+(.36+.61*geology)*wind+.66*(dunes(a*2.)-.43));
}
float floorHit(vec3 ro,vec3 rd,float t){
 if(rd.z>-.005)return 150.;float d=clamp(-ro.z/rd.z,.02,110.);
 for(int i=0;i<6;i++){vec3 q=ro+d*rd;d=clamp(d+(terrain(q.xy,t)-q.z)/min(rd.z,-.07),.025,110.);}
 return d;
}
vec3 dustColor(float h){return mix(vec3(.68,.389,.225),vec3(.28,.39,.52),smoothstep(-.023,.56,h));}
vec3 heat(float v){return mix(mix(vec3(.037,.044,.091),vec3(.38,.11,.29),smoothstep(.06,.49,v)),mix(vec3(1.,.55,.19),vec3(1.,.96,.69),smoothstep(.72,1.,v)),smoothstep(.36,.82,v));}
// Closest approach of the viewing ray to a finite, depth-tested light shaft.
// Solid foreground objects also mask the glow around the beam.
vec3 beamProfile(vec3 eye,vec3 ray,float depth,vec3 a,vec3 b,float radius,float pixelAngle){
    vec3 segment=b-a,rel=eye-a;
    float extent=max(.0001,length(segment));vec3 axis=segment/extent;
    float skew=dot(ray,axis);
    float u=clamp((dot(rel,axis)-skew*dot(rel,ray))/max(.0001,1.-skew*skew),0.,extent);
    vec3 sampleAt=a+u*axis;float view=dot(sampleAt-eye,ray);
    if(view<.001||view>depth+.008)return vec3(0);
    vec3 off=eye+ray*view-sampleAt;float rr=dot(off,off);
    float aa=max(radius,view*pixelAngle*.65);
    float core=exp(-rr/(aa*aa))*min(1.,radius/aa);
    float mantle=exp(-rr/(7.*aa*aa))*min(1.,radius/aa);
    return vec3(core,mantle,u/extent);
}
void main(){
 vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=motionClock,o=smoothstep(.015,.985,opposite);
 vec3 eye=mix(vec3(-3.86,-5.86,1.48),vec3(-1.91,-2.76,.62),o);
 vec3 vehicle=freight(t);vec3 tracking=vehicle*(.95*o);
 eye+=tracking+(.07+.93*o)*vec3(.39*sin(t*.13),.167*cos(t*.14),.083*sin(t*.17))+vec3(0,.17*(shape-.5),0);
 vec3 aim=mix(vec3(-.11,0,.81),vec3(-.39,-.43,.78),o)+vec3(.092*sin(t*.15),.057*(width-.5),.052*(structure-.5));
 aim+=tracking;
 vec3 f=normalize(aim-eye),r=normalize(cross(f,vec3(0,0,1))),u=cross(r,f);
 vec3 rd=normalize(f*(1.77-.35*o)+r*p.x+u*p.y);
 vec3 sun=normalize(vec3(-.75,-.34,.56)),col=dustColor(rd.z);float ground=floorHit(eye,rd,t);
 Surface h=machine(eye,rd,t,min(ground,100.),true);
 if(rd.y>.20&&h.t>18.){
    // Pick neighbours at the ray's intersection with the escarpment belt.
    float xRay=eye.x+rd.x*(29.-eye.y)/rd.y+roadOrigin(t);
    float bluffCell=floor((xRay-12.)/34.+.5);
    for(int i=0;i<3;i++)bluff(eye,rd,t,bluffCell+float(i)-1.,h);
 }
 if(depthView>.5){
    float heroRange=length(eye-(vehicle+vec3(-.10,0,.83)));
    float range=h.id>.5?h.t:ground;
    float z=range<89.?clamp(.5*heroRange/max(.01,range),0.,1.):0.;
    gl_FragColor=vec4(vec3(z),1.);return;
 }
 // Distant mesas lie on a fixed angular horizon. Their elevation stays
 // independent of the approaching bogies and of the analytic near dunes.
 float az=atan(rd.y,rd.x);
 float facies=.58*(worldSeed-.37)+.25*(routeField(-roadOrigin(t)*.008,24.)-sectorKey(0.,24.));
 float bearing=.75*(az-.98)+facies;
 // Retain the central lens scale; outer bearings approach the edge of the
 // surveyed panorama continuously as a wider lens reveals more terrain.
 float tail=max(abs(bearing)-.34,0.);
 float longitude=.5+sign(bearing)*(min(abs(bearing),.34)+tail/(1.+6.6*tail));
 vec2 basinUv=vec2(longitude,clamp(.403+1.53*rd.z,.012,.988));
 vec3 basin=IMG_NORM_PIXEL(basinMap,basinUv).rgb;
 float passage=routeField((-roadOrigin(t))*.022,7.);
 vec3 distanceDust=vec3(.70,.43,.29)*(.85+.22*passage);
 col=pigments(mix(basin,distanceDust,(.055+.17*passage)*exp(-abs(rd.z)*4.)),bodyHue*.40);
 vec3 groundPoint=eye+rd*min(ground,110.);
 // A ray footprint expands along the ground at grazing angles. Compute it
 // analytically so silhouettes retain stable grain with the transport held.
 float footprint=ground*42./(RENDERSIZE.y*(1.77-.35*o)*max(.08,abs(rd.z)));
 float filterAA=1.-smoothstep(.40,1.93,footprint);
 if(h.id<.5&&ground<89.){
    vec3 q=groundPoint;float stepD=.038;
    vec3 normal=normalize(vec3(terrain(q.xy-vec2(stepD,0),t)-terrain(q.xy+vec2(stepD,0),t),terrain(q.xy-vec2(0,stepD),t)-terrain(q.xy+vec2(0,stepD),t),2.*stepD));
    vec2 w=q.xy+vec2(roadOrigin(t),0.);
    float dune=.53+.41*dot(normal,sun),swale=dunes(w*vec2(.28,.87));
    float gr=sin(w.x*28.+w.y*33.+4.5*sandNoise(w*.87));
    vec3 sand=mix(vec3(.55,.30,.17),vec3(.94,.66,.38),.24+.63*dune+.19*swale);
    sand+=vec3(.065,.037,.018)*(gr*filterAA+2.*dunes(w*12.)-1.);
    float tread=exp(-pow(abs(abs(q.y)-.51)*6.8,2.))*smoothstep(.31,2.1,q.x-vehicle.x);
    tread*=.31+.69*abs(sin(w.x*26.));
    sand*=1.-.32*tread;
    Surface shade=machine(q+normal*.024,sun,t,7.,true);
    if(shade.id>.5)sand*=vec3(.50,.49,.56);
    vec3 lamp=vehicle+vec3(-1.219,-.56,1.56+ride(t));vec3 lq=q-lamp;
    float pool=exp(-1.45*length(q.xy-vehicle.xy-vec2(-2.29,-.88)))*smoothstep(-.45,.24,dot(normal,-normalize(lq)));
    sand+=vec3(.42,.25,.073)*pool*(.23+.91*kick);
    vec3 earth=heat(.26+.51*tread+.057*swale+.27*pool);
    float hotSand=clamp(.77*tread+.84*pool,0.,.86);
    sand=mix(pigments(sand,bodyHue),earth,instrumentMix*hotSand);
    col=mix(sand,basin,smoothstep(8.,56.,ground));
 }
 if(h.id==18.){
    vec3 rock=h.local;
    float grain=dunes(rock.xy*vec2(1.7,2.3)+rock.z*.32);
    float seams=.5+.5*cos(rock.z*22.+2.1*grain+.27*rock.x);
    float sunlight=.38+.62*max(0.,dot(h.n,sun));
    vec3 stone=mix(vec3(.51,.288,.196),vec3(.87,.62,.40),.21+.38*grain+.24*seams)*sunlight;
    float aerial=clamp(.32+.010*h.t,.46,.78);
    col=mix(pigments(stone,bodyHue*.32),basin*.52+distanceDust*.48,aerial);
 }
 if(h.id>.5&&h.id<18.){
    vec3 world=eye+rd*h.t,n=h.n;vec3 local=h.local;float id=h.id;
    vec3 pos=world-vehicle;
    vec2 uv=abs(n.z)>.67?pos.xy:abs(n.y)>.36?vec2(pos.x,pos.z-ride(t)):vec2(pos.y,pos.z-ride(t));
    uv=uv*(.63+.38*detail)+vec2(.55,.11);vec3 plate=IMG_NORM_PIXEL(oxideMap,mirrorUV(uv)).rgb;
    float lum=dot(plate,vec3(.28,.60,.12));float edge=dot(IMG_NORM_PIXEL(oxideMap,mirrorUV(uv+vec2(.0024,.0011))).rgb,vec3(.28,.60,.12))-lum;
    float nd=max(0.,dot(n,sun));Surface shadow=machine(world+n*.011,sun,t,5.,false);float vis=shadow.id>.5?.12:1.;
    vec3 rust=plate*vec3(1.08,.98,.91);
    vec3 paint=rust*(vec3(.37,.40,.46)+vec3(1.02,.92,.73)*(nd+edge*.36)*vis);
    float hot=.22+.22*lum+.11*nd;
    if(id==4.){
       float grille=.5+.5*cos(pos.z*189.);paint=mix(vec3(.035,.034,.035),vec3(.33,.198,.110),grille*.83+.12*lum);
       hot=.42+.33*grille+.13*bass;
    }
    if(id==5.||id==6.){float glint=pow(max(0.,dot(reflect(-sun,n),-rd)),16.);
       paint=(id==6.?vec3(.57,.44,.29):vec3(.22,.20,.185))*(.34+.83*nd)+vec3(.48,.42,.32)*glint;
       hot=.36+.23*nd+.12*kick;}
    if(id==10.){
       float xx=local.x,zz=local.z;float end=max(abs(xx)-.33,0.);
       float dist=length(vec2(end,zz))/.205;
       float treadPhase=(abs(xx)<.33?xx*sign(zz+.001):sign(xx)*(.33+.205*atan(zz,end+.0001)))+.95*t;
       float cleat=.5+.5*cos(treadPhase*89.);float rim=smoothstep(.77,.94,dist);
       vec3 tire=mix(vec3(.034,.032,.032),vec3(.28,.226,.17),cleat*.61+.16*lum);
       float cog=length(vec2(mod(xx+.158,.316)-.158,zz));float angle=atan(zz,mod(xx+.158,.316)-.158);
       float spokes=pow(.50+.5*cos(angle*8.-55.07*t),4.);spokes*=smoothstep(.018,.057,cog)*(1.-smoothstep(.089,.143,cog));
       vec3 hub=mix(vec3(.109,.087,.069),vec3(.42,.31,.207),spokes*exp(-cog*3.)+.17*lum);
       hub+=vec3(.21,.18,.14)*exp(-abs(cog-.115)*80.)+vec3(.14,.128,.11)*(1.-smoothstep(.022,.035,cog));
       paint=mix(hub,tire,rim)*(.63+.66*nd);hot=.36+.32*rim+.18*spokes*exp(-cog*7.)+.08*bass;
    }
    if(id==16.){float bedding=.5+.5*sin(local.z*56.+3.*local.x);
       paint=mix(vec3(.31,.198,.129),vec3(.68,.47,.31),.30+.23*bedding+.46*nd)*(.73+.32*vis);hot=.21;}
    if(id==13.||id==14.){paint=mix(vec3(.17,.18,.15),vec3(.76,.67,.47),.18+.76*nd);hot=.31+.21*nd;}
    if(id==7.){float lampPower=.70+.88*kick+.20*hats;
       float core=pow(max(0.,dot(n,-rd)),2.);
       paint=mix(vec3(.60,.153,.038),vec3(1.,.88,.51),.28+.72*core)*lampPower;hot=.86+.14*core;}
    if(id==2.&&abs(n.z)<.3){
      float view=exp(-abs(pos.z-ride(t)-1.583)*122.)*smoothstep(.11,.31,abs(n.y)+abs(n.x));
      paint=mix(paint,vec3(.045,.095,.11)+vec3(.49,.36,.18)*pow(max(0.,sin(32.*pos.x)),9.),.90*view);hot+=.21*view;
    }
    // Cooler oxide and its stamped texture remain visible. The false-colour
    // observation selectively reveals waste heat and mechanical friction.
    float response=.075;
    if(id==4.||id==7.)response=.94;
    if(id==5.||id==6.)response=.32;
    if(id==13.||id==14.)response=.25;
    if(id==10.){
        float onRim=length(vec2(max(abs(local.x)-.33,0.),local.z))/.205;
        float contact=1.-smoothstep(-.17,-.035,local.z);
        response=.17+.36*smoothstep(.70,1.00,onRim)+.31*contact;
        hot+=.18*contact;
    }
    col=mix(pigments(paint,id==7.?accentHue:bodyHue),heat(clamp(hot,0.,1.))*(.84+.25*lum),instrumentMix*response);
 }
 // Semi-transparent windblown dust is sampled in world space only up to the
 // first solid intersection, allowing foreground plumes to cross the wheels.
 float depth=h.id>.5?h.t:min(ground,21.);vec3 plume=vec3(.83,.57,.34);
 for(int i=0;i<7;i++){float k=float(i);float d=depth*(.08+.135*k);vec3 q=eye+rd*d-vehicle;
    float wake=exp(-.52*abs(q.x-1.72)-1.6*abs(q.y+.15)-2.4*max(0.,q.z));
    float density=smoothstep(.32,.72,dunes(vec2(q.x*1.51-.51*t,q.z*3.14+.82*q.y-.14*t)));
    float a=wake*density*.15*(.55+.62*bass+.45*kick)*smoothstep(-.08,.16,q.z);
    col=mix(col,mix(plume,vec3(.51,.27,.36),instrumentMix),clamp(a,0.,.32));}
 // The inspection lamp shines forward and to port. Its penumbra follows
 // the suspended body, bounded by the first actual surface along the ray.
 vec3 lampWorld=vehicle+vec3(-1.227,-.578,1.56+ride(t));
 vec3 port=normalize(vec3(-.61,-.72,-.37));
 float flare=0.;
 for(int k=0;k<4;k++){
    float j=float(k);vec3 center=lampWorld+port*(.020+.12*j);
    float along=dot(center-eye,rd);vec3 d=eye+rd*along-center;
    float radius=.044+.029*j;
    if(along>0.&&along<depth+.027)flare+=exp(-dot(d,d)/(radius*radius))*(.30-.053*j);
 }
 col+=mix(pigments(vec3(1.,.50,.115),accentHue),vec3(1.,.45,.17),instrumentMix)*flare*(.34+1.9*kick+.22*hats);
 float pixelAngle=length(fwidth(rd));
 if(laserGain>.0001){
    vec3 a,b,c;craneJoints(t,a,b,c);
    vec3 emitter=vehicle+c+vec3(.027,-.014,ride(t)-.173);
    // The crane ranges three roadside points through blowing sand.
    float scanX=vehicle.x-1.01+.64*sin(.83*t)+.12*snare;
    vec2 strip=vec2(-1.20,-2.17)+vehicle.y;
    float drive=.58+1.05*kick+.65*snare+.32*energy;
    vec3 turquoise=pigments(vec3(.038,.91,.58),accentHue);
    for(int i=0;i<3;i++){
        float side=float(i)*.5,gy=mix(strip.x,strip.y,side);
        float gx=scanX+.18*sin(side*4.25+.33*t)-.055*(side-.5);
        vec3 foot=vec3(gx,gy,terrain(vec2(gx,gy),t)+.007);
        vec3 lobe=beamProfile(eye,rd,depth,emitter,foot,.007,pixelAngle);
        vec3 sampleAt=mix(emitter,foot,lobe.z);
        vec2 drift=vec2(sampleAt.x+.6*sampleAt.y-.29*t,sampleAt.z+.14*sampleAt.y);
        float cloud=.62*sandNoise(drift*vec2(3.8,8.5))+.38*sandNoise(drift*vec2(7.2,14.)+.20*t);
        float extinction=exp(-.58*lobe.z*length(foot-emitter));
        float scatter=.035+.91*smoothstep(.30,.72,cloud)+.19*exp(-9.*abs(sampleAt.z-foot.z));
        float channel=i==1?.55:(i==0?1.:.71);
        col+=turquoise*(.72*lobe.x+.46*lobe.y)*drive*laserGain*scatter*extinction*channel;
        if(h.id<.5||h.id>=13.){
            vec3 q=eye+rd*(h.id>.5?h.t:ground);
            vec2 offset=q.xy-foot.xy;
            float core=exp(-dot(offset,offset)/.00030);
            float grit=sandNoise((q.xy+vec2(roadOrigin(t),0.))*97.);
            vec2 blown=(offset-vec2(.018,.003))*vec2(.70,1.4);
            float disturbed=exp(-dot(blown,blown)/.0027)*(.16+.84*grit);
            col+=laserGain*drive*(mix(turquoise,vec3(.97,.87,.58),.58)*core+
                   mix(turquoise,vec3(.81,.47,.19),.37)*disturbed*.40);
        }
        // Two tiny illuminated sand grains arc downwind from each landing.
        for(int j=0;j<2;j++){
            float grain=float(j),age=fract(t*(1.11+.20*side)+.51*grain+.71*side);
            vec3 landing=foot+vec3((.052+.094*grain)*age,.030*sin(7.*side+3.*grain)*age,
                        (.19+.13*kick+.08*side)*age*(1.-age));
            vec3 point=beamProfile(eye,rd,depth,landing,landing+vec3(.007,.001,-.002),.006,pixelAngle);
            col+=mix(turquoise,vec3(.96,.66,.29),.62)*point.x*drive*laserGain*(1.-age)*.71;
        }
    }
 }
 col*=.97+.045*energy;gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
