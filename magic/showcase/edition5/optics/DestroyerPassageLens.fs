/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A real-time fly-around of an Imperial Star Destroyer above an atmosphere. Thermal observation resolves armor, machinery, bridge windows and thruster bells.",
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
  "armorMap": {
   "PATH": "DestroyerPassage-DestroyerArmor.png"
  },
  "worldMap": {
   "PATH": "DestroyerPassage-DestroyerWorld.png"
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


// Ship coordinates: the bow points along -X, the bridge is +Z. All occlusion,
// shadow tests, perspective and navigation lights are in this world space.
struct Hit {float t;vec3 n;float id;};
struct Clip {float a;float b;vec3 n;};
float randomCell(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float fleck(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(randomCell(i),randomCell(i+vec2(1,0)),f.x),mix(randomCell(i+vec2(0,1)),randomCell(i+1.),f.x),f.y);}
vec3 tint(vec3 p,float h){vec3 a=vec3(.57735);float b=h*6.283185;return max(vec3(0),p*cos(b)+cross(a,p)*sin(b)+a*dot(a,p)*(1.-cos(b)));}
vec2 mirrored(vec2 v){return 1.-abs(2.*fract(v*.5)-1.);}

// A journey is indexed by its signed sector number. Splitting the number into
// two small coordinates preserves different addresses far from the origin.
// Interpolate adjacent seed settings so an assigned MIDI knob remains playable.
float sectorKey(float sector,float lane) {
    vec2 cell=vec2(mod(sector,373.),floor(sector/373.))+vec2(lane*11.3,lane*.917);
    float seed=worldSeed*61.;
    vec2 address=cell+floor(seed)*vec2(.753,3.31);
    return mix(randomCell(address),randomCell(address+vec2(.753,3.31)),smoothstep(0.,1.,fract(seed)));
}
float routeField(float position,float lane){
    float a=floor(position);
    return mix(sectorKey(a,lane),sectorKey(a+1.,lane),smoothstep(0.,1.,fract(position)));
}

float ball(vec3 origin,vec3 ray,vec3 ctr,float r){vec3 q=origin-ctr;float b=dot(q,ray),h=b*b-dot(q,q)+r*r;if(h<0.)return 900.;float d=-b-sqrt(h);return d>.006?d:900.;}
void sphereHit(vec3 ro,vec3 rd,vec3 ctr,float r,float id,inout Hit h){float d=ball(ro,rd,ctr,r);if(d<h.t){h.t=d;h.n=normalize(ro+d*rd-ctr);h.id=id;}}
void plane(vec3 ro,vec3 rd,vec3 normal,float cap,inout Clip s){
    float c=cap-dot(normal,ro),k=dot(rd,normal);
    if(abs(k)<.00001){if(c<0.)s.b=-1.;return;}float t=c/k;
    if(k<0.){if(t>s.a){s.a=t;s.n=normal;}}else s.b=min(s.b,t);
}
// A tapered casting with both peaked and bevelled top and bottom faces.
void wedge(vec3 ro,vec3 rd,float nose,float stern,float frontW,float aftW,float zLo,float zHi,float pitch,float camber,float id,inout Hit h){
    Clip s;s.a=.001;s.b=h.t;s.n=vec3(0);float slope=(aftW-frontW)/(stern-nose),base=frontW-slope*nose;
    plane(ro,rd,vec3(-1,0,0),-nose,s);plane(ro,rd,vec3(1,0,0),stern,s);
    plane(ro,rd,vec3(-slope,-1,0),base,s);plane(ro,rd,vec3(-slope,1,0),base,s);
    plane(ro,rd,vec3(-pitch,camber,1),zHi,s);plane(ro,rd,vec3(-pitch,-camber,1),zHi,s);
    plane(ro,rd,vec3(0,0,-1),-zLo,s);
    if(s.a<s.b&&s.a>.002){h.t=s.a;h.n=normalize(s.n);h.id=id;}
}
void box(vec3 ro,vec3 rd,vec3 ctr,vec3 r,float id,inout Hit h){
    vec3 inv=(2.*step(vec3(0),rd)-1.)/max(abs(rd),vec3(.00001));vec3 mid=(ctr-ro)*inv,rad=r*abs(inv);
    vec3 a=mid-rad,b=mid+rad;float t=max(a.x,max(a.y,a.z));
    if(t>.003 && t<h.t && t<min(b.x,min(b.y,b.z))){h.t=t;h.id=id;
        h.n=a.x>=max(a.y,a.z)?vec3(-sign(rd.x),0,0):(a.y>a.z?vec3(0,-sign(rd.y),0):vec3(0,0,-sign(rd.z)));}
}
void cruiser(vec3 ro,vec3 rd,inout Hit h){
    // Upper and lower wedges flank a genuinely recessed gun trench.
    wedge(ro,rd,-2.70,1.44,.011,1.18,.032,.197,.056,.121,1.,h);
    wedge(ro*vec3(1,1,-1),rd*vec3(1,1,-1),-2.67,1.42,.010,1.172,.026,.151,.041,.102,2.,h);
    if(h.id==2.)h.n.z=-h.n.z;
    wedge(ro,rd,-2.57,1.42,.010,1.142,-.039,.043,0.,0.,3.,h);
    // Three nested wedge citadels, topped by the command neck and wide bridge.
    wedge(ro,rd,-.84,1.29,.030,.65,.105,.333,.063,.081,4.,h);
    wedge(ro,rd,-.31,1.23,.041,.53,.257,.453,.046,.052,5.,h);
    wedge(ro,rd,.12,1.18,.060,.39,.389,.535,.036,.045,6.,h);
    wedge(ro,rd,.62,1.13,.089,.206,.499,.699,.014,.065,7.,h);
    wedge(ro,rd,.74,1.11,.077,.104,.657,.80,.006,.01,7.,h);
    wedge(ro,rd,.72,1.14,.286,.347,.746,.847,.012,.06,8.,h);
    box(ro,rd,vec3(.959,0,.866),vec3(.112,.218,.027),8.,h);
    sphereHit(ro,rd,vec3(.985,-.232,.919),.068,9.,h);
    sphereHit(ro,rd,vec3(.985,.232,.919),.068,9.,h);
    box(ro,rd,vec3(1.028,0,.943),vec3(.013,.018,.083),10.,h);
    box(ro,rd,vec3(1.028,0,1.006),vec3(.035,.089,.009),10.,h);
    for(int i=0;i<3;i++){
        float k=float(i);float x=.23+.29*k;
        for(int j=0;j<2;j++){
            float s=2.*float(j)-1.;vec3 ctr=vec3(x,s*(.40+.078*k),.223+.009*k);
            box(ro,rd,ctr,vec3(.071,.059,.051),11.,h);
            box(ro,rd,ctr+vec3(-.074,.021,.027),vec3(.064,.008,.008),10.,h);
            box(ro,rd,ctr+vec3(-.074,-.021,.027),vec3(.064,.008,.008),10.,h);
        }
    }
}
void solarWing(vec3 ro,vec3 rd,vec3 ctr,float sc,inout Hit h){
    vec3 v=(ro-ctr)/sc,ray=rd/sc;Clip edge;edge.a=.001;edge.b=h.t;edge.n=vec3(0);
    plane(v,ray,vec3(0,1,0),.057,edge);plane(v,ray,vec3(0,-1,0),.057,edge);
    plane(v,ray,vec3(0,0,1),.94,edge);plane(v,ray,vec3(0,0,-1),.94,edge);
    plane(v,ray,vec3(1,0,.58),.91,edge);plane(v,ray,vec3(1,0,-.58),.91,edge);
    plane(v,ray,vec3(-1,0,.58),.91,edge);plane(v,ray,vec3(-1,0,-.58),.91,edge);
    if(edge.a<edge.b&&edge.a>.002){h.t=edge.a;h.n=normalize(edge.n);h.id=22.;}
}
// Small flight silhouettes have real bearings and can pass behind either hull.
vec3 passageAt(float t){
    float f=.48*(t-2.2);
    vec3 lane=vec3(routeField(t*.052,3.),routeField(t*.044,7.),routeField(t*.061,13.))-.5;
    return vec3(-2.16*sin(f),.26*(cos(f)-1.),.23*sin(f))+lane*vec3(.76,.54,.51);
}
vec3 intoHull(vec3 v,float t){
    float bank=.132*sin(.43*t-.75),yaw=.10*sin(.39*t-.66);
    v.xy=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw))*v.xy;
    v.yz=mat2(cos(bank),-sin(bank),sin(bank),cos(bank))*v.yz;
    return v;
}
float shipScale(float k){return k<.5?.102:(k>1.5?.112:.048);}
vec3 squadron(float k,float t){
    // The inspection tender keeps station. Two other ships cross through an
    // inertial orbital frame. Their bearings change against the capital ship.
    if(k>.5&&k<1.5)return vec3(-.68+.43*sin(.24*t+2.)+.11*snare,-1.34+.30*cos(.31*t+1.)-.078*bass,.51+.121*sin(.34*t+1.)+.048*kick);
    vec3 flight=k<.5?vec3(-.78+2.47*sin(.76*t-2.20),-1.02+.48*sin(.43*t+.3),.62+.30*sin(.69*t-.4))
                        :vec3(.51+2.54*cos(.60*t-.62),-1.44+.40*sin(.55*t+.45),.96+.34*sin(.63*t+.1));
    vec3 waypoint=vec3(routeField(t*.089,k+1.),routeField(t*.094,k+9.),routeField(t*.063,k+21.))-.5;
    flight+=waypoint*vec3(1.55,.78,.82);
    return intoHull(flight-passageAt(t),t);
}
// Inbound customs cutter and a twin-pod patrol ship bank into their world
// velocities. The third silhouette is the capital ship's panel-wing tender.
void patrol(vec3 ro,vec3 rd,vec3 center,float k,float t,float sc,inout Hit h){
    vec3 v=k<.5?vec3(1.877*cos(.76*t-2.20),.206*cos(.43*t+.3),.21*cos(.69*t-.4))
                 :vec3(-1.524*sin(.60*t-.62),.22*cos(.55*t+.45),.214*cos(.63*t+.1));
    vec3 x=-normalize(intoHull(v,t));
    vec3 y=normalize(cross(vec3(0,0,1),x));vec3 z=cross(x,y);
    float bank=.35+.46*sin(.73*t+1.7*k);
    vec3 side=y*cos(bank)+z*sin(bank),up=z*cos(bank)-y*sin(bank);
    vec3 rel=ro-center;
    vec3 eye=vec3(dot(rel,x),dot(rel,side),dot(rel,up));
    vec3 ray=vec3(dot(rd,x),dot(rd,side),dot(rd,up));
    float before=h.t;
    wedge(eye,ray,-1.50*sc,.99*sc,.036*sc,1.14*sc,-.10*sc,.125*sc,.041,.082,23.,h);
    wedge(eye,ray,-1.91*sc,1.19*sc,.069*sc,.284*sc,-.16*sc,.30*sc,.083,.20,23.,h);
    sphereHit(eye,ray,vec3(-.39*sc,0,.184*sc),.244*sc,24.,h);
    for(int j=0;j<2;j++){
        float sideSign=2.*float(j)-1.,posY=sideSign*(k<.5?.38:.73)*sc;
        box(eye,ray,vec3(.47*sc,posY,.04*sc),vec3(.62,.115,.104)*sc,23.,h);
        sphereHit(eye,ray,vec3(1.11*sc,posY,.05*sc),.099*sc,25.,h);
    }
    if(h.t<before)h.n=h.n.x*x+h.n.y*side+h.n.z*up;
}
void escorts(vec3 ro,vec3 rd,float phase,inout Hit h){
    for(int i=0;i<3;i++){
        float k=float(i);vec3 ctr=squadron(k,phase);
        float sc=shipScale(k);
        if(k<.5||k>1.5){patrol(ro,rd,ctr,k,phase,sc,h);continue;}
        sphereHit(ro,rd,ctr,sc*.62,21.,h);
        for(int j=0;j<2;j++){float side=2.*float(j)-1.;
            solarWing(ro,rd,ctr+vec3(0,side*sc*.78,0),sc,h);}
        box(ro,rd,ctr,vec3(.008,sc*.90,.006),21.,h);
    }
}
Hit trace(vec3 ro,vec3 rd,float farT,float t,bool flights){
    Hit h;h.t=farT;h.id=0.;h.n=vec3(0,0,1);
    if(ball(ro,rd,vec3(-.20,0,.12),2.83)<farT || length(ro-vec3(-.20,0,.12))<2.85)cruiser(ro,rd,h);
    if(flights)escorts(ro,rd,t,h);
    return h;
}
vec3 atmosphere(vec3 ro,vec3 rd,vec3 light,float t){
    vec2 v=rd.xy*333.+rd.z*53.;float dotS=randomCell(floor(v));
    vec3 sky=vec3(.003,.005,.011)+vec3(.44,.51,.61)*smoothstep(.986,.998,dotS)*(1.-smoothstep(.06,.23,length(fract(v)-.5)));
    vec3 planet=vec3(4.,39.,-60.);float radius=62.;
    vec3 w=ro-planet;float along=dot(-w,rd);float miss=length(w+rd*along)-radius;
    if(along<0.)return sky;
    float d=ball(ro,rd,planet,radius);float thin=exp(-max(0.,miss)*2.23);
    vec3 haze=tint(vec3(.17,.53,.87),accentHue*.45);
    vec3 limbNormal=normalize(w+rd*along);
    vec2 air=vec2(dot(limbNormal,vec3(.96,.22,.07)),dot(limbNormal,vec3(-.19,.83,.45)));
    float cirrus=fleck(air*vec2(21.,51.)+vec2(.035*t,0.));
    cirrus=.64*cirrus+.36*fleck(air*vec2(57.,117.)-vec2(.046*t,.008*t));
    float shell=exp(-abs(miss-(.41+.71*cirrus))*(.44+.30*cirrus));
    float front=routeField(t*.031,33.);
    vec3 veil=mix(vec3(.07,.24,.42),vec3(.13,.38,.32),cirrus)*shell*smoothstep(.36-.20*front,.79,cirrus)*(.65+front);
    if(d>800.)return sky+haze*.60*thin+veil;
    vec3 n=normalize(ro+rd*d-planet);
    vec2 uv=vec2(atan(n.y,n.x)*.78+.99+.00044*t,.46+asin(clamp(n.z,-1.,1.))*.69);
    // Follow different weather belts of the photographed planet without
    // dissolving the terrain or switching plates.
    uv+=vec2(.108,.135)*(vec2(routeField(t*.018,8.),routeField(t*.014,17.))-.5);
    vec3 ground=IMG_NORM_PIXEL(worldMap,mirrored(uv)).rgb;
    ground=.50*ground+.125*(IMG_NORM_PIXEL(worldMap,mirrored(uv+vec2(.003,0))).rgb
       +IMG_NORM_PIXEL(worldMap,mirrored(uv-vec2(.003,0))).rgb
       +IMG_NORM_PIXEL(worldMap,mirrored(uv+vec2(0,.003))).rgb
       +IMG_NORM_PIXEL(worldMap,mirrored(uv-vec2(0,.003))).rgb);
    ground=mix(ground,vec3(.18,.33,.37),.18);
    float daylight=max(0.,dot(n,light));float fres=pow(1.-clamp(dot(-rd,n),0.,1.),5.);
    return tint(ground,bodyHue*.33)*(.22+.56*daylight)*(1.-.48*fres)+haze*(.055+.39*fres)+veil*.46+vec3(.32,.59,.75)*exp(-abs(miss)*2.8);
}
float bands(float v,float repeat,float width){float d=abs(fract(v*repeat)-.5);return 1.-smoothstep(width,width+max(.008,fwidth(v*repeat)),d);}
vec3 radiometry(float heat){vec3 cool=vec3(.025,.033,.087),mid=vec3(.43,.13,.32),hot=vec3(1.0,.66,.29);return mix(mix(cool,mid,smoothstep(.04,.60,heat)),mix(hot,vec3(1.,.96,.75),smoothstep(.72,1.,heat)),smoothstep(.50,.86,heat));}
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
// Light crosses two wisps in the debris wake. Integrate only between the
// camera and its first solid intersection, so a bow can part the layers.
vec3 driftCloud(vec3 eye,vec3 ray,float zStop,vec3 center,vec3 axes,float t,vec3 color){
    vec3 w=(eye-center)/axes,v=ray/axes;
    float aa=dot(v,v),b=dot(v,w),disc=b*b-aa*(dot(w,w)-1.);
    if(disc<0.)return vec3(0);
    float enter=max(0.,(-b-sqrt(disc))/aa),last=min(zStop,(-b+sqrt(disc))/aa);
    if(last<=enter)return vec3(0);float mass=0.;
    for(int i=0;i<4;i++){
        vec3 q=eye+ray*mix(enter,last,(float(i)+.5)*.25);
        vec3 local=(q-center)/axes;
        vec2 st=vec2(q.x+q.y*.40,q.z+.28*q.y);
        float billow=fleck(st*vec2(2.25,4.2)+vec2(-.14*t,.045*t));
        float filaments=fleck(st*vec2(6.8,13.)+1.6*billow+vec2(.055*t,-.12*t));
        float fog=smoothstep(.28,.76,.56*billow+.44*filaments);
        mass+=fog*(1.-smoothstep(.13,1.,dot(local,local)));
    }
    return color*(1.-exp(-.27*mass*(last-enter)));
}
vec3 deckScanPoint(float x,float side){
    float halfWidth=.011+(x+2.70)*.2824;
    float y=-halfWidth*mix(.48,.91,side);
    return vec3(x,y,.197+.056*x-.121*abs(y)+.003);
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,o=smoothstep(.015,.985,opposite);
    float path=.115*t;float zoom=.16*(shape-.5);
    // Photograph a passing body from the planet frame. At the stern the
    // observer keeps pace, retaining the intimate reverse angle.
    vec3 passage=passageAt(t);
    vec3 tracking=passage*(.94*o);
    vec3 ro=mix(vec3(-2.82,-4.52,2.12),vec3(2.56,-2.56,-.48),o);
    ro+=tracking+(.10+.90*o)*vec3(.44*sin(path),-.17*cos(path*.91),.14*sin(path*.83));
    vec3 aim=mix(vec3(-.36,.02,.20),vec3(.51,-.045,-.03),o)+vec3(.18*(structure-.5),.04*sin(path),.046*(width-.5));
    aim+=tracking;
    vec3 forward=normalize(aim-ro),right=normalize(cross(forward,vec3(0,0,1))),up=cross(right,forward);
    float roll=(.12+.88*o)*.068*sin(.082*t)-.116+.18*o;
    p=mat2(cos(roll),sin(roll),-sin(roll),cos(roll))*p;
    vec3 rd=normalize(forward*(2.15-.35*o+zoom)+right*p.x+up*p.y);
    vec3 worldSun=normalize(vec3(-.64,-.48,.69));vec3 sun=worldSun;
    vec3 worldEye=ro,worldRay=rd;
    ro=intoHull(ro-passage,t);rd=intoHull(rd,t);sun=intoHull(sun,t);
    Hit h=trace(ro,rd,80.,t,true);
    if(depthView>.5){
        float heroRange=length(worldEye-(passage+vec3(-.17,0,.16)));
        float range=h.id>.5?h.t:ball(worldEye,worldRay,vec3(4.,39.,-60.),62.);
        float z=range<85.?clamp(.5*heroRange/max(.01,range),0.,1.):0.;
        gl_FragColor=vec4(vec3(z),1.);return;
    }
    vec3 col=atmosphere(worldEye,worldRay,worldSun,t);
    if(h.id>.5){
        vec3 q=ro+rd*h.t,n=h.n;vec2 uv;
        if(abs(n.z)>.42)uv=vec2(q.x*.85,q.y*.74);
        else if(abs(n.y)>.32)uv=vec2(q.x*.94,q.z*1.97);
        else uv=vec2(q.y*1.17,q.z*1.63);
        float magnify=.65+.58*detail;uv*=magnify;
        vec2 uvA=mirrored(uv+vec2(.24,.55));vec3 plate=IMG_NORM_PIXEL(armorMap,uvA).rgb;
        float l=dot(plate,vec3(.21,.72,.07));float g=dot(IMG_NORM_PIXEL(armorMap,mirrored(uv+vec2(.2422,.551))).rgb,vec3(.21,.72,.07))-l;
        float nw=max(0.,dot(n,sun));Hit shade=trace(q+n*.007,sun,5.,t,false);float visible=shade.id>.5?.11:1.;
        float albedo=.45+.56*l;float rough=.69+.31*plate.g;
        if(h.id==3.)albedo*=.47;
        if(h.id>6.5&&h.id<9.5)albedo*=1.07;
        if(h.id>20.)albedo*=h.id>21.5?.32:.72;
        vec3 key=vec3(1.,.91,.78),bounce=vec3(.17,.246,.282);
        float bevel=dot(n,-rd);float spec=pow(max(.0,dot(reflect(-sun,n),-rd)),17.);
        vec3 base=mix(vec3(l),plate,.57)*.52+vec3(.27,.30,.31);
        col=tint(base,bodyHue)*(albedo*(bounce*(.94+.20*n.z)+key*(nw+.28*g)*visible)) +key*(spec/(1.+.8*spec))*rough*.18*visible;
        if(h.id>20.&&h.id<23.){
            for(int i=0;i<3;i++){
                float k=float(i),scale=shipScale(k);
                vec3 local=(q-squadron(k,t))/scale;
                if(length(local)<2.0){
                    if(h.id>21.5){
                        float radial=max(abs(local.z)/.94,(abs(local.x)+.58*abs(local.z))/.91);
                        float spoke=min(abs(local.z),min(abs(local.x-.57*local.z),abs(local.x+.57*local.z)));
                        float support=max(smoothstep(.78,.94,radial),1.-smoothstep(.032,.105,spoke));
                        vec3 ceramic=mix(vec3(.027,.043,.065),vec3(.37,.405,.396),support);
                        col=ceramic*(.67+.52*nw);
                    }else{
                        float lens=pow(max(0.,-n.x),5.);
                        col=mix(vec3(.42,.43,.405)*(.45+.63*nw),vec3(.027,.092,.12),lens);
                    }
                }
            }
        }
        if(h.id==23.)col=mix(vec3(.40,.45,.48),vec3(.68,.53,.33),smoothstep(.42,.62,l))*(.31+.86*nw);
        if(h.id==24.)col=vec3(.032,.13,.16)+vec3(.36,.58,.71)*pow(1.-max(0.,dot(-rd,n)),3.);
        if(h.id==25.)col=tint(vec3(1.,.40,.095),accentHue)*(.75+.64*energy+.38*kick);
        float deck=h.id<8.5?bands(q.x*1.19+.03,q.y<0.?61.:47.,.14):bands(q.y,83.,.18);
        float row=0.;
        if(h.id==3.)row=exp(-abs(q.z+.002)*118.);
        if(h.id==8. && abs(n.z)<.5)row=max(row,exp(-abs(q.z-.794)*125.));
        if(h.id==4.||h.id==5.||h.id==6.)row=max(row,.63*float(abs(n.z)<.5)*bands(q.z+.002,29.,.12));
        float windows=deck*row*smoothstep(.24,.76,randomCell(floor(uv*vec2(61.,47.))));
        // The survey escort carries a real, moving inspection lamp. Its aim
        // travels over one bulkhead; grazing roofs and recesses answer differently.
        if(h.id<18.){
            vec3 tender=squadron(1.,t);
            vec3 target=vec3(-.56+.42*sin(.29*t)+.46*bass,-.30+.15*sin(.36*t),.21);
            vec3 axis=normalize(target-tender);
            vec3 rel=q-tender;float depth=dot(rel,axis);
            float spread=.108+.182*max(0.,depth);
            vec3 spill=rel-depth*axis;
            float focus=exp(-dot(spill,spill)/(spread*spread));
            float grazing=.15+.85*max(0.,dot(n,normalize(-rel)));
            float irradiance=focus*grazing*(.18+1.20*kick+.40*energy);
            vec3 reflection=(.24+.74*l)*tint(vec3(.57,.68,.73),accentHue);
            if(depth>0.)col+=(1.-clamp(col,0.,1.))*reflection*(1.-exp(-1.35*irradiance));
        }
        vec3 practical=tint(vec3(.86,.68,.38),accentHue);
        col+=practical*windows*(.39+.65*energy+.24*hats);
        // Recessed, nested engine bells on the stern plane. Three separate hot
        // apertures leave substantial dark metal between the exhausts.
        float engine=0.;
        if(n.x>.94&&q.x>1.39){
            for(int i=0;i<3;i++){
                float dy=q.y-(float(i)-1.)*.378;float r=length(vec2(dy,(q.z+.011)*1.12));
                float cone=.078+.014*structure;
                float aperture=1.-smoothstep(cone*.87,cone,r);
                float rib=.60+.40*cos(r/cone*30.);
                col=mix(col,vec3(.057,.073,.093)+vec3(.14,.20,.24)*rib,1.-smoothstep(cone*1.18,cone*1.32,r));
                float core=aperture*(.57+.43*exp(-r*r/(cone*cone*.2)));
                engine=max(engine,core); col+=tint(vec3(.36,.67,.97),accentHue)*core*(1.+.26*bass+.30*kick);
            }
        }
        // Blue exhaust throws a confined, oblique bounce onto the stern metal.
        if(q.x>1.25&&h.id<7.){
            float internal=min(abs(q.y),abs(abs(q.y)-.378));
            float spill=exp(-8.8*internal-8.1*abs(q.z+.01)-10.*abs(1.43-q.x));
            col+=tint(vec3(.037,.157,.254),accentHue)*spill*(.62+.41*bass);
        }
        float edgeBeacon=h.id==9.? .46*pow(max(.0,cos(.64*t)),17.):0.;
        col+=vec3(.52,.15,.057)*edgeBeacon*(.43+.57*snare);
        float hot=.12+.25*l+.15*nw+.10*(1.-visible)+.47*engine+.62*windows+.17*edgeBeacon;
        if(h.id==11.)hot+=.14+.12*kick;
        if(h.id>20.)hot=.36+.24*max(.0,-n.x);
        vec3 thermal=radiometry(clamp(hot,0.,1.))*(.79+.28*l);
        col=mix(col,thermal,smoothstep(.01,.98,instrumentMix));
    }
    // Each exhaust has a short volume in actual world coordinates. Its first
    // samples pass the depth test against the nearest plate or escort.
    float sternView=smoothstep(-.13,.57,normalize(ro-vec3(1.44,0,0)).x);
    if(sternView>.001){
        for(int i=0;i<3;i++){
            vec3 bell=vec3(1.455,(float(i)-1.)*.378,-.011);
            for(int j=0;j<4;j++){
                float k=float(j);
                vec3 center=bell+vec3(.038+.070*k,0,0);
                float d=dot(center-ro,rd),r=.056+.018*k;
                float dist2=dot(ro+rd*d-center,ro+rd*d-center);
                float mist=exp(-dist2/(r*r))*(.22-.04*k)*sternView;
                if(d>0.&&d<h.t+.035){
                    vec3 scatter=mix(tint(vec3(.30,.63,1.),accentHue),vec3(.94,.422,.14),instrumentMix);
                    col+=scatter*mist*(.78+.5*bass+.42*kick);
                }
            }
        }
    }
    col+=driftCloud(worldEye,worldRay,h.t,vec3(-.80+.24*sin(t*.22),-.67,.18),
                    vec3(3.2,.58,.31),t,vec3(.19,.34,.42));
    col+=driftCloud(worldEye,worldRay,h.t,vec3(.83,-1.73+.15*cos(.24*t),.59),
                    vec3(2.44,.45,.31),t+13.,vec3(.33,.20,.16));
    float pixelAngle=length(fwidth(rd));
    if(laserGain>.0001){
        float drive=.56+.67*kick+.63*snare+.43*energy;
        vec3 mint=tint(vec3(.036,.97,.56),accentHue);
        vec3 tender=squadron(1.,t)+vec3(.015,.054,.014);
        float scanX=-.67+.75*sin(.51*t+.27)+.12*snare;
        float contactPhase=.48+.39*sin(1.31*t+.17)+.07*snare;
        vec3 foot=deckScanPoint(scanX,contactPhase);
        vec3 beam=beamProfile(ro,rd,h.t,tender,foot,.0065,pixelAngle);
        vec3 airPoint=mix(tender,foot,beam.z);
        float dust=fleck(vec2(airPoint.x*7.+airPoint.z*5.,airPoint.y*12.-.24*t));
        float scatter=.035+.65*smoothstep(.29,.78,dust);
        col+=mint*(.73*beam.x+.43*beam.y)*scatter*exp(-.66*beam.z)*drive*laserGain;
        if(h.id==1.){
            vec3 q=ro+rd*h.t;
            vec3 off=q-foot;
            float grain=IMG_NORM_PIXEL(armorMap,mirrored(q.xy*.82+vec2(.24,.55))).g;
            float center=exp(-dot(off,off)/.00019);
            float halo=exp(-dot(off.xy*vec2(1.7,.72),off.xy*vec2(1.7,.72))/.0021);
            col+=laserGain*drive*(mix(mint,vec3(1.,.99,.85),.71)*center+
                 mint*halo*(.07+.29*grain));
        }
        // A staggered volley passes between the two crossing patrol ships.
        // Find the first physical hull intercepted before drawing the flight.
        vec3 orange=tint(vec3(1.,.17,.042),accentHue);
        for(int i=0;i<2;i++){
            float side=float(i);
            vec3 first=squadron(2.*side,t),last=squadron(2.-2.*side,t);
            vec3 direction=normalize(last-first);
            first+=direction*(i==0?.094:.116);last-=direction*(i==0?.116:.094);
            float range=length(last-first);
            Hit obstruction=trace(first,direction,range,t,false);
            float visible=min(range,obstruction.t);
            float progress=fract(t*(.76+.17*side)+.39*side+.04);
            float head=min(visible,range*progress);
            float tail=max(0.,range*(progress-(.102+.052*kick)));
            if(head>tail){
                vec3 light=beamProfile(ro,rd,h.t,first+direction*tail,first+direction*head,.0145,pixelAngle);
                vec3 tintVolley=i==0?orange:mint;
                float taper=.24+.76*smoothstep(.02,.78,light.z);
                col+=tintVolley*(1.42*light.x+.49*light.y)*taper*laserGain*(.71+.73*drive);
            }
            if(range*progress<visible+.05){
                vec3 endpoint=first+direction*min(visible,range*progress);
                vec3 tip=beamProfile(ro,rd,h.t,endpoint,endpoint+direction*.022,.024,pixelAngle);
                col+=mix(i==0?orange:mint,vec3(1.),.44)*tip.x*drive*laserGain;
            }
            vec3 contact=first+direction*visible;
            float arrival=exp(-abs(progress-visible/max(.001,range))*31.);
            float launch=exp(-progress*31.);
            vec3 flash=launch>arrival?first:contact;
            vec3 glint=beamProfile(ro,rd,h.t,flash,flash+direction*.016,.040,pixelAngle);
            col+=mix(i==0?orange:mint,vec3(1.),.29)*(glint.x+glint.y*.27)*max(launch,arrival)*drive*laserGain;
        }
    }
    gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
