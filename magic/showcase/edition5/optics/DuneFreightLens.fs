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
   "MAX": 4,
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
   "NAME": "worldSeedB",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.37
  },
  {
   "NAME": "worldMix",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "routeSeed",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.37
  },
  {
   "NAME": "routeLap",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 4194303,
   "DEFAULT": 0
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

float freightZoomSegment(float lo,float hi,float u,float span,float startSlope,float endSlope) {
    return mix(lo,hi,u*u*(3.0-2.0*u)) + span*u*(1.0-u)*((1.0-u)*startSlope-u*endSlope);
}
float freightLensZoom(float z) {
    if(z<=0.18) return z;
    if(z<0.50) return freightZoomSegment(0.18,0.29,(z-0.18)/0.32,0.32,1.0,0.34);
    return freightZoomSegment(0.29,1.0,(z-0.50)/0.50,0.50,0.34,1.0);
}
// The camera looks across the road on A. Give its approaching nose room at
// neutral while preserving both the surveyed wide lens and the close-up end.
float freightHorizontalCenter() {
    float neutral = smoothstep(0.18,0.49,lensZoom)*(1.0-smoothstep(0.51,0.94,lensZoom));
    float crossing = 1.0-smoothstep(0.02,0.92,opposite);
    return lensX-0.19*neutral*crossing;
}
// Only the shared lens below reads this handle; the actual horizontal knob
// is read directly above and retains its full continuous range.
#define lensX freightHorizontalCenter()

// Performer lens, applied before scene geometry and material evaluation.
vec2 orchardLensUV() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 film = (gl_FragCoord.xy / RENDERSIZE - 0.5) * aspect;
    float a = (lensRoll - 0.5) * 6.283185307;
    film = mat2(cos(a), sin(a), -sin(a), cos(a)) * film;
    return 0.5 + film * exp2((0.5-freightLensZoom(lensZoom))*2.4) / aspect + (vec2(lensX,lensY)-0.5)*0.84;
}
vec4 orchardLensPixel() {
    return vec4(orchardLensUV() * RENDERSIZE, gl_FragCoord.zw);
}


// Open desert coordinates use Z up, with the vehicle travelling nose-first
// along -X. The chassis moves relative to the independently rotating bogies.
struct Surface {float t;vec3 n;float id;vec3 local;float relief;};
struct Slab {float lo;float hi;vec3 n;};
float hsh(vec2 w){vec3 a=fract(vec3(w.xyx)*.1031);a+=dot(a,a.yzx+31.32);return fract((a.x+a.y)*a.z);}
float sandNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hsh(i),hsh(i+vec2(1,0)),f.x),mix(hsh(i+vec2(0,1)),hsh(i+1.),f.x),f.y);}
float dunes(vec2 p){return .55*sandNoise(p)+.28*sandNoise(vec2(-p.y,p.x)*2.13+14.)+.12*sandNoise(p*4.53-3.)+.05*sandNoise(p*8.71);}
vec3 pigments(vec3 p,float h){vec3 v=vec3(.57735);float a=h*6.283185;return max(vec3(0),p*cos(a)+cross(v,p)*sin(a)+v*dot(v,p)*(1.-cos(a)));}
vec2 mirrorUV(vec2 p){return 1.-abs(2.*fract(.5*p)-1.);}
// One shared camera, light rig, vehicle and clock. A WorldMix changes the
// parameters of one geological surface before intersection and lighting.
const float turn = 6.28318530718;
const float period = 4096.;
const float roadLength = 3672.; // exactly 204 survey intervals and 108 mesa sites
float cycle(float t,float rate){
    return turn*fract(floor(period*rate/turn+.5)*(t/period));
}
float blendedSeed(){if(worldMix<=0.)return worldSeed;if(worldMix>=1.)return worldSeedB;return mix(worldSeed,worldSeedB,worldMix);}
float keyAt(vec2 cell,float seed){
    float index=seed*61.,anchor=floor(index);
    vec2 scale=vec2(.753,3.31);
    return mix(hsh(cell+scale*anchor),hsh(cell+scale*(anchor+1.)),smoothstep(0.,1.,fract(index)));
}
// Give the same physical site the same address on either side of a clock
// rollover, including sites visible over the boundary before we reach them.
float siteKey(float id,float count,float lane){
    float lap=mod(floor(routeLap+.5)-floor(id/count+.5),4194304.);
    vec2 epoch=vec2(mod(lap,1024.),floor(lap/1024.));
    vec2 cell=vec2(mod(id,count)+lane*11.3,lane*.917)+epoch*vec2(.83,.57);
    return keyAt(cell,routeSeed);
}
float routeField(float distance,float count,float lane){
    float position=distance*count/roadLength,cell=floor(position);
    return mix(siteKey(cell,count,lane),siteKey(cell+1.,count,lane),
               smoothstep(0.,1.,fract(position)));
}
// This unrolled cylinder gives the road textures a continuous value and
// derivative on either side of the transport rollover, including wide rays.
vec2 roadChart(vec2 p){
    float a=turn*fract(p.x/roadLength+.5)-.5*turn;
    return vec2(sin(a),1.-cos(a))*(roadLength/turn)+vec2(0.,p.y);
}
float absoluteRoad(float t){return -roadLength*(t/period);}
float freightX(float t){
    // Even at maximum camera lag, roadside objects travel past in one
    // direction. The convoy catches up to the camera before it pulls ahead.
    return -1.35*sin(cycle(t,.36)-.83)-.62*sin(cycle(t,.15)+.24);
}
float roadOrigin(float t){return absoluteRoad(t)-freightX(t);}
float laneHeight(float x){return .013*sin(turn*fract(x*(1286./roadLength)));}
vec3 freight(float t){return vec3(freightX(t),0.,laneHeight(absoluteRoad(t))-.012);}
float roadCell(float t){return floor((roadOrigin(t)+9.)/18.);}
float markerKey(float id,float lane){return siteKey(id,204.,lane+42.);}
float markerX(float t,float id){return id*18.-roadOrigin(t)-2.09+1.48*(markerKey(id,1.)-.5);}
float ride(float t){return .016*sin(cycle(t,2.73))+.008*sin(cycle(t,4.61)-1.2)+.021*bass+.034*kick;}
// Eighteen broad rock basins around the circuit. Different seed locations
// turn the road toward a mesa shoulder, or lead it into open alluvial flats.
float valleyFor(float road,float seed){
    float arc=turn*fract((road+76.)*17./roadLength+(seed-.37)*.84);
    return smoothstep(.20,.89,cos(arc)+.13*cos(2.*arc-1.17));
}
float valleyAt(float road){return valleyFor(road,routeSeed);}

// The grade is surveyed in a fixed east/north coordinate system. Each bend
// has an offset and radius of its own. Both vanish before the next interval.
float bendCell(float x){return floor((x+126.)/216.+.5);}
vec3 previousBend,currentBend,nextBend;
float cellOfBend;
vec3 bendProfile(float site){
    float center=216.*site-126.+4.*(siteKey(site,17.,29.)-.5);
    return vec3(center,12.5+2.4*siteKey(site,17.,34.),17.2+3.2*siteKey(site,17.,31.));
}
vec3 profileAt(float x){
    float cell=bendCell(x);
    return cell<cellOfBend?previousBend:(cell>cellOfBend?nextBend:currentBend);
}
float roadBend(float x){
    vec3 b=profileAt(x);float u=x-b.x;
    float gentle=.48*sin(turn*fract(x*23./roadLength));
    return gentle+b.z*exp(-.5*u*u/(b.y*b.y))*(1.-smoothstep(48.,65.,abs(u)));
}
float roadSlope(float x){
    vec3 b=profileAt(x);float u=x-b.x,n=clamp((abs(u)-48.)/17.,0.,1.);
    float bank=b.z*exp(-.5*u*u/(b.y*b.y));
    float slope=bank*(-u/(b.y*b.y))*(1.-n*n*(3.-2.*n))-bank*sign(u)*6.*n*(1.-n)/17.;
    return slope+.48*(turn*23./roadLength)*cos(turn*fract(x*23./roadLength));
}
float roadYaw(float x){return atan(roadSlope(x));}
mat2 rotation(float a){float c=cos(a),sn=sin(a);return mat2(c,sn,-sn,c);}
mat2 bodyToMap,mapToBody;
vec2 surveyOrigin,roadAnchor;
float vehicleYaw,cameraYaw;
void setCoordinates(float t){
    float x=absoluteRoad(t);
    cellOfBend=bendCell(x);
    previousBend=bendProfile(cellOfBend-1.);currentBend=bendProfile(cellOfBend);nextBend=bendProfile(cellOfBend+1.);
    vehicleYaw=roadYaw(x);
    // The camera runs on a parallel line. Its pan is deliberately slower
    // than the hull's turn, so the changing bearing is visible in the cab.
    cameraYaw=.23*roadYaw(x+12.);
    bodyToMap=rotation(vehicleYaw);mapToBody=rotation(-vehicleYaw);
    surveyOrigin=vec2(roadOrigin(t),roadBend(x));roadAnchor=vec2(freightX(t),0.);
}
vec3 mapPosition(vec3 p){return vec3(roadAnchor+bodyToMap*(p.xy-roadAnchor),p.z);}
vec3 mapDirection(vec3 d){return vec3(bodyToMap*d.xy,d.z);}
vec3 bodyDirection(vec3 d){return vec3(mapToBody*d.xy,d.z);}
void plane(vec3 ro,vec3 rd,vec3 n,float b,inout Slab s){
 float c=b-dot(n,ro),a=dot(n,rd);if(abs(a)<.00001){if(c<0.)s.hi=-1.;return;}
 float d=c/a;if(a<0.){if(d>s.lo){s.lo=d;s.n=n;}}else s.hi=min(s.hi,d);
}
void stamp(float t,vec3 n,float id,vec3 local,inout Surface h){if(t>.003&&t<h.t){h.t=t;h.n=normalize(n);h.id=id;h.local=local;}}

// Jointed sandstone cap over a sloping alluvial fan. The notch and the
// bedding heights belong to the locality; they stay fixed as the rig passes.
float mesaHeight(vec2 q,float peak,float fissure){
    float deposit=fissure*13.7;
    vec2 survey=vec2(q.x+.20*q.y,q.y-.12*q.x);
    float flank=survey.x;
    float headwall=.68+.31*sandNoise(vec2(flank*4.1,deposit))
                        +.23*sandNoise(vec2(flank*10.4,deposit+9.));
    float back=.79+.24*sandNoise(vec2(flank*5.6,deposit+3.));
    float north=min(survey.y+headwall,back-survey.y);
    float east=1.-abs(survey.x+.13*sin(survey.y*2.9+deposit));
    // Rounded intersections between oblique bedding faces, with buttresses
    // divided by branched drainage scars. Each headwall has a different section.
    float rounding=max(.30-abs(north-east),0.);
    float rim=min(north,east)-rounding*rounding/.93;
    float fold=.23*survey.x-.13*survey.y+.09*sin(4.*survey.x+deposit);
    float channel=abs(fract((flank+.14*survey.y)*3.23+.18*sin(5.*flank+deposit))-.5);
    float nick=.12*exp(-channel*11.)*(.28+.72*sandNoise(4.7*survey+deposit));
    float edge=.13*(sandNoise(survey*5.4+deposit)-.5)+.083*(sandNoise(survey*13.-deposit)-.5);
    float pedestal=smoothstep(-.16,.42,rim+edge);
    float lower=smoothstep(.11,.24,rim+edge-.75*nick+.10*fold);
    float upper=smoothstep(.28,.40,rim+.67*edge-1.5*nick-.16*fold);
    float crown=smoothstep(.43,.52,rim+.82*edge-nick-.15*fold);
    float topRuin=.033*(sandNoise(survey*10.3+deposit)-.5)+.052*fold;
    return peak*(.29*pedestal+.31*lower+.24*upper+.11*crown+upper*topRuin)-.33;
}
void massif(vec3 eye,vec3 rd,vec2 center,vec2 size,float peak,float split,float material,inout Surface h){
    if(abs(rd.y)<.00001)return;
    float side0=(center.y-size.y*1.12-eye.y)/rd.y,side1=(center.y+size.y*1.12-eye.y)/rd.y;
    // Sample a fixed grid across this rock, even when a closer object is in
    // the ray. Occlusion can then hide its edge without changing its shape.
    float begin=max(.01,min(side0,side1)),end=max(side0,side1);
    if(end<=begin||begin>=h.t)return;
    vec2 a=eye.xy+rd.xy*begin-center,b=eye.xy+rd.xy*end-center;
    if(min(a.x,b.x)>size.x*1.15||max(a.x,b.x)<-size.x*1.15||
       min(eye.z+begin*rd.z,eye.z+end*rd.z)>peak)return;
    float last=begin;
    for(int j=0;j<23;j++){
        if(last>=h.t)break;
        float far=mix(begin,end,(float(j)+1.)/23.);
        vec3 q=eye+far*rd;
        float rockHeight=mesaHeight((q.xy-center)/size,peak,split);
        if(rockHeight>-.30&&q.z<rockHeight){
            float near=last;
            for(int k=0;k<5;k++){
                float d=.5*(near+far);q=eye+d*rd;
                float sampleHeight=mesaHeight((q.xy-center)/size,peak,split);
                if(sampleHeight>-.30&&q.z<sampleHeight)far=d;else near=d;
            }
            q=eye+far*rd;
            vec2 uv=(q.xy-center)/size;
            vec2 dx=vec2(.045/size.x,0),dy=vec2(0,.045/size.y);
            vec3 n=vec3(mesaHeight(uv-dx,peak,split)-mesaHeight(uv+dx,peak,split),
                        mesaHeight(uv-dy,peak,split)-mesaHeight(uv+dy,peak,split),.09);
            if(far<h.t){
                stamp(far,bodyDirection(n),material,vec3(q.xy-center,q.z),h);
                vec2 towards=vec2(-.946,-.323)/size;
                float shelter=0.;
                for(int m=1;m<=3;m++){
                    float r=.21*float(m*m);
                    float obstruction=mesaHeight(uv+towards*r,peak,split)-q.z-r*.49;
                    shelter=max(shelter,smoothstep(-.04,.28,obstruction));
                }
                h.relief=1.-.55*shelter;
            }
            return;
        }
        last=far;
    }
}

void bluff(vec3 eye,vec3 rd,float id,inout Surface h){
    float fault=siteKey(id,108.,32.),continent=valleyAt(id*34.+12.);
    float peak=mix(6.7+5.2*fault,.18+.61*fault,continent);
    vec2 size=vec2(8.8+8.7*siteKey(id,108.,34.),4.7+3.8*fault);
    float x=34.*id+7.+5.*(siteKey(id,108.,35.)-.5);
    // On the outside of a bend the background headwalls belong to the
    // far terrace. Keep this cut open for the shoulder and its witness mesa.
    float pass=1.-smoothstep(11.,51.,abs(x-(216.*bendCell(x)-116.)));
    float north=mix(12.8+2.4*siteKey(id,108.,31.),32.+5.*siteKey(id,108.,31.),continent);
    vec2 center=vec2(x,north+roadBend(x)+24.*pass)-surveyOrigin;
    peak*=1.-.44*pass;
    massif(eye,rd,center,size,peak,siteKey(id,108.,33.),18.,h);
}
void bendRocks(vec3 eye,vec3 rd,float cell,bool onlyLandmark,inout Surface h){
    // The near shoulder and distant witness mesa are separate fixed solids.
    // Their position, eroded shape and elevation never read WorldMix or time.
    float station=216.*cell;
    float variation=siteKey(cell,17.,18.);
    vec2 farCenter=vec2(station-97.+2.*(variation-.5),26.+1.6*variation)-surveyOrigin;
    massif(eye,rd,farCenter,vec2(7.4+variation,5.1),9.6+.9*variation,
           siteKey(cell,17.,19.),19.,h);
    if(!onlyLandmark){
        vec2 spur=vec2(station-104.2,13.2+.60*variation)-surveyOrigin;
        massif(eye,rd,spur,vec2(5.5,3.9),6.8+.7*variation,siteKey(cell,17.,20.),20.,h);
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
 b=a+vec3(-.13,-.33,.27+.09*sin(cycle(t,.55))+.048*kick);
 c=b+vec3(.01+.15*sin(cycle(t,.28)),-.31-.25*structure,-.27+.07*sin(cycle(t,.91)+.2));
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
 // Service ladder, maintenance balcony and its guardrail stand off the
 // hull. Their real silhouette and cast shadows hold at full lens spread.
 box(o,rd,vec3(.45,-.666,.75),vec3(.61,.095,.025),8.,h);
 for(int i=0;i<5;i++){
    float x=-.12+float(i)*.28;
    rod(o,rd,vec3(x,-.748,.77),vec3(x,-.748,.893),.0075,8.,h);
 }
 rod(o,rd,vec3(-.15,-.75,.894),vec3(1.04,-.75,.894),.009,8.,h);
 rod(o,rd,vec3(-.15,-.75,.835),vec3(1.04,-.75,.835),.006,8.,h);
 for(int i=0;i<2;i++){
    float x=.89+.113*float(i);
    rod(o,rd,vec3(x,-.68,.23),vec3(x,-.68,.788),.009,8.,h);
 }
 for(int i=0;i<6;i++){
    float z=.28+float(i)*.088;
    rod(o,rd,vec3(.89,-.69,z),vec3(1.003,-.69,z),.007,8.,h);
 }
 rod(o,rd,vec3(-.66,.36,1.555),vec3(-.71,.372,1.92),.008,8.,h);
 rod(o,rd,vec3(-.60,.39,1.55),vec3(-.61,.39,1.78),.005,8.,h);
 // Salvage crane: perched joint, separately travelling piston and grippers.
 vec3 a,b,c;craneJoints(t,a,b,c);
 vec3 e=c+vec3(.024,0,-.17);
 rod(o,rd,a,b,.055,5.,h);rod(o,rd,b,c,.040,6.,h);rod(o,rd,c,e,.016,5.,h);
 rod(o,rd,a+vec3(.064,0,-.072),b+vec3(.039,0,-.06),.015,6.,h);
 ellipsoid(o,rd,b,vec3(.065,.057,.061),6.,h);ellipsoid(o,rd,c,vec3(.041),5.,h);
 float open=.047+.029*sin(cycle(t,1.1))+.019*snare;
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
void boulder(vec3 eye,vec3 rd,vec3 center,vec3 size,float fracture,inout Surface h){
    vec3 ro=(eye-center)/size,ray=rd/size;
    Slab slab;slab.lo=.001;slab.hi=h.t;slab.n=vec3(0);
    plane(ro,ray,vec3(-.82,.19,.51),.86,slab);
    plane(ro,ray,vec3(.69,-.23,.59),.83,slab);
    plane(ro,ray,vec3(.39,.91,.28),.91,slab);
    plane(ro,ray,vec3(-.25,-.93,.32),.88,slab);
    plane(ro,ray,vec3(-.14,.13,1.),.68+.22*fracture,slab);
    plane(ro,ray,vec3(.04,-.02,-1.),.45,slab);
    if(slab.lo<slab.hi)stamp(slab.lo,slab.n/size,16.,ro+ray*slab.lo,h);
}
void surveySite(vec3 ro,vec3 rd,float t,float id,inout Surface h){
 float station=markerX(t,id);
 float shelter=1.-smoothstep(12.,16.,abs(station));
 if(shelter<.001)return;
 float erosion=.76+.70*markerKey(id,3.);
 float lean=markerKey(id,6.)-.5;
 vec3 pilot=vec3(station-.82+.065*sin(cycle(t,.28)),-1.48+.19*lean+.04*cos(cycle(t,.43)),
                 .073+.009*sin(cycle(t,3.2))-(.40*(1.-shelter)));
 // Eroded survey markers in the gravel are fixed to the road. The walking
 // surveyor stays among these while the much larger freight rig passes.
 boulder(ro,rd,vec3(station+1.57+.60*lean,-1.69,.066),vec3(.235,.145,.141)*erosion*shelter,lean+.5,h);
 ellipsoid(ro,rd,vec3(station+1.39+.59*lean,-1.56,.025),vec3(.106,.076,.057)*erosion*shelter,16.,h);
 boulder(ro,rd,vec3(station-2.66,-1.35,.064),vec3(.261,.112,.150)*(.71+.68*markerKey(id,7.))*shelter,erosion,h);
 ellipsoid(ro,rd,pilot+vec3(0,0,.085),vec3(.037,.032,.059),13.,h);
 ellipsoid(ro,rd,pilot+vec3(-.012,0,.156),vec3(.038,.035,.030),14.,h);
 box(ro,rd,pilot+vec3(-.036,-.025,.163),vec3(.013,.006,.007),17.,h);
 for(int i=0;i<2;i++){float k=2.*float(i)-1.;vec3 hip=pilot+vec3(0,.030*k,.079);
  vec3 knee=hip+vec3(.050*k*sin(cycle(t,2.4)),.027*k,-.066);vec3 toe=knee+vec3(-.036,.014*k,-.065);
  rod(ro,rd,hip,knee,.013,13.,h);rod(ro,rd,knee,toe,.009,13.,h);box(ro,rd,toe,vec3(.033,.014,.010),13.,h);}
}
Surface machine(vec3 ro,vec3 rd,float t,float limit,bool robot){
 Surface h;h.t=limit;h.n=vec3(0,0,1);h.id=0.;h.local=vec3(0);h.relief=1.;
 vec3 worldRay=ro;ro-=freight(t);
 vec3 center=vec3(-.05,0,.85);vec3 rel=ro-center;float proj=dot(rel,rd);
 if(dot(rel,rel)-proj*proj<5.5){hull(ro,rd,t,h);
   for(int i=0;i<2;i++)for(int j=0;j<2;j++){
      float side=2.*float(j)-1.;float x=-.88+float(i)*1.62;
      vec3 ctr=vec3(x,side*.516,.218+laneHeight(absoluteRoad(t)+x)-laneHeight(absoluteRoad(t))+.003*sin(cycle(t,2.61)+float(i)*1.7+.31*side));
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
     float cell=roadCell(t);vec3 dir=mapDirection(rd);
     for(int i=0;i<3;i++){
         float site=cell+float(i)-1.;
         vec3 survey=mapPosition(worldRay);
         survey.y-=roadBend(site*18.-2.1)-surveyOrigin.y;
         float before=h.t;
         surveySite(survey,dir,t,site,h);
         if(h.t<before)h.n=bodyDirection(h.n);
     }
 }
 return h;
}
float grade(float x){return -.80*valleyFor(x,.37)+laneHeight(x);}
float wash(vec2 w,float y){
    float fork=4.1*sin(.062*w.x+.72)+1.6*sin(.15*w.x);
    float north=(y-11.3-fork)*.48;
    float south=(y-7.1-.41*fork-1.8*cos(.090*w.x))*.84;
    return max(exp(-north*north),.73*exp(-south*south));
}
float terrain(vec2 p,float t){
    p=mapPosition(vec3(p,0.)).xy+surveyOrigin;float road=absoluteRoad(t);
    float slope=roadSlope(p.x);
    float y=(p.y-roadBend(p.x))*inversesqrt(1.+slope*slope);
    vec2 w=roadChart(p);
    // The raised verge and wheel beds stay on the common road throughout a
    // weather/geology transition. Distant drainage can change with location.
    float curb=.06+.12*sandNoise(w*.72);
    float verge=(abs(y)-1.36)*3.35;
    float rut=(abs(y)-.515)*9.8;
    float shoulder=curb*exp(-.52*verge*verge) + .075*exp(-.67*(y+2.18)*(y+2.18))
                  -.022*exp(-rut*rut);
    float nearFloor=grade(p.x)-grade(road)+laneHeight(road)+shoulder;
    float farF=smoothstep(6.5,16.,abs(y));
    if(farF<=0.)return nearFloor;
    vec2 a=w*.12+vec2((routeSeed-.37)*4.,4.7);
    float geology=sandNoise(vec2(.123*a.x,2.3+routeSeed*5.));
    float wind=sin(a.x*2.6+a.y*4.1+1.84*sin(a.y*.8)+.71*sandNoise(a*3.));
    return nearFloor+farF*(.17+(.36+.61*geology)*wind+.66*(dunes(a*2.)-.43)
                           -.67*wash(w,y)*valleyAt(p.x));
}
float floorHit(vec3 ro,vec3 rd,float t,float limit){
 // Intersect the grade in front of the nearest vehicle/marker hit only.
 // Fixed-point iteration at grazing angles can converge to the far dune
 // or skip back behind the lens and incorrectly occlude a wheel or cab.
 if(abs(ro.y)<=6.5&&abs(ro.y+limit*rd.y)<=6.5){
    if(rd.z>=0.&&min(ro.z,ro.z+rd.z*limit)>.32)return 150.;
    if(ro.z+rd.z*limit>.38&&ro.z>.38)return 150.;
    // All foreground surfaces in this strip are invariant under WorldMix.
 }
 float maximum=2.75;
 if(rd.z>=0.&&ro.z>maximum)return 150.;
 float start=rd.z<-.001?max(0.,(maximum-ro.z)/rd.z):0.;
 if(start>=limit)return 150.;
 float lo=start;
 for(int i=1;i<=23;i++){
    float u=float(i)/23.;
    float hi=mix(start,limit,u*(.36+.64*u));
    vec3 q=ro+rd*hi;
    if(rd.z>0.&&q.z>maximum&&ro.z+rd.z*lo>maximum)break;
    if(q.z<=terrain(q.xy,t)){
       for(int k=0;k<6;k++){
           float mid=(lo+hi)*.5;q=ro+mid*rd;
           if(q.z<=terrain(q.xy,t))hi=mid;else lo=mid;
       }
       return hi;
    }
    lo=hi;
 }
 return 150.;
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
 vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=mod(motionClock,period),o=smoothstep(.015,.985,opposite);
 setCoordinates(t);
 vec3 eye=mix(vec3(-3.19,-4.87,.85),vec3(-1.91,-2.76,.62),o);
 vec3 vehicle=freight(t);vec3 tracking=vehicle*(.95*o);
 eye+=tracking+(.07+.93*o)*vec3(.39*sin(cycle(t,.13)),.167*cos(cycle(t,.14)),.083*sin(cycle(t,.17)))+vec3(0,.17*(shape-.5),0);
 vec3 aim=mix(vec3(-.10,0,.80),vec3(-.39,-.43,.78),o)+vec3(.092*sin(cycle(t,.15)),.057*(width-.5),.052*(structure-.5));
 aim+=tracking;
 mat2 chase=rotation(cameraYaw-vehicleYaw);
 eye.xy=vehicle.xy+chase*(eye.xy-vehicle.xy);
 aim.xy=vehicle.xy+chase*(aim.xy-vehicle.xy);
 vec3 f=normalize(aim-eye),r=normalize(cross(f,vec3(0,0,1))),u=cross(r,f);
 vec3 rd=normalize(f*(1.85-.43*o)+r*p.x+u*p.y);
 vec3 sun=bodyDirection(normalize(vec3(-.85,-.29,.44))),col=dustColor(rd.z);
 if(depthView>3.5){gl_FragColor=vec4(.5+vehicleYaw/turn,.5+cameraYaw/turn,0.,1.);return;}
 vec3 surveyEye=mapPosition(eye),surveyRay=mapDirection(rd);
 Surface h=machine(eye,rd,t,100.,true);
 float ground=floorHit(eye,rd,t,h.t);
 if(ground<h.t){h.t=ground;h.id=0.;}
 if(h.t>5.){
    float slope=surveyRay.x/(sign(surveyRay.y+.00001)*max(.14,abs(surveyRay.y)));
    float xRay=surveyEye.x+slope*(17.-surveyOrigin.y-surveyEye.y)+surveyOrigin.x;
    float bluffCell=floor((xRay-7.)/34.+.5);
    for(int i=0;i<3;i++)bluff(surveyEye,surveyRay,bluffCell+float(i)-1.,h);
    bendRocks(surveyEye,surveyRay,cellOfBend,false,h);
 }
 if(depthView>2.5){
    Surface isolated;isolated.t=100.;isolated.id=0.;isolated.n=vec3(0);isolated.local=vec3(0);isolated.relief=1.;
    bendRocks(surveyEye,surveyRay,cellOfBend,true,isolated);
    gl_FragColor=vec4(h.id==19.?1.:0.,isolated.id==19.?1.:0.,h.id==20.?1.:0.,1.);return;
 }
 if(depthView>1.5){
    gl_FragColor=vec4(vec3(h.id>.5&&h.id<13.?1.:0.),1.);return;
 }
 if(depthView>.5){
    float heroRange=length(eye-(vehicle+vec3(-.10,0,.83)));
    float range=h.id>.5?h.t:ground;
    float z=range<89.?clamp(.5*heroRange/max(.01,range),0.,1.):0.;
    gl_FragColor=vec4(vec3(z),1.);return;
 }
 // Distant mesas lie on a fixed angular horizon. Their elevation stays
 // independent of the approaching bogies and of the analytic near dunes.
 float az=atan(surveyRay.y,surveyRay.x);
 float openBasin=valleyAt(roadOrigin(t));
 float facies=.50*(routeSeed-.37);
 float bearing=.75*(az-.98)+facies;
 // Retain the central lens scale; outer bearings approach the edge of the
 // surveyed panorama continuously as a wider lens reveals more terrain.
 float tail=max(abs(bearing)-.34,0.);
 float longitude=.5+sign(bearing)*(min(abs(bearing),.34)+tail/(1.+6.6*tail));
 vec2 basinUv=vec2(longitude,clamp(.403+1.63*surveyRay.z,.012,.988));
 vec3 basin=IMG_NORM_PIXEL(basinMap,basinUv).rgb;
 float passage=.58*routeField(roadOrigin(t),81.,7.)+.42*blendedSeed();
 vec3 distanceDust=vec3(.70,.43,.29)*(.85+.22*passage);
 col=pigments(mix(basin,distanceDust,(.055+.17*passage)*exp(-abs(rd.z)*4.)),bodyHue*.40);
 vec3 groundPoint=eye+rd*min(ground,110.);
 // A ray footprint expands along the ground at grazing angles. Compute it
 // analytically so silhouettes retain stable grain with the transport held.
 float footprint=ground*42./(RENDERSIZE.y*(1.85-.43*o)*max(.08,abs(rd.z)));
 float filterAA=1.-smoothstep(.40,1.93,footprint);
 if(h.id<.5&&ground<89.){
    vec3 q=groundPoint;float stepD=.038;
    vec3 normal=normalize(vec3(terrain(q.xy-vec2(stepD,0),t)-terrain(q.xy+vec2(stepD,0),t),terrain(q.xy-vec2(0,stepD),t)-terrain(q.xy+vec2(0,stepD),t),2.*stepD));
    vec2 fixedGround=mapPosition(q).xy+surveyOrigin;
    vec2 w=roadChart(fixedGround);
    float slope=roadSlope(fixedGround.x);
    float trackY=(fixedGround.y-roadBend(fixedGround.x))*inversesqrt(1.+slope*slope);
    float basinWash=wash(w,trackY)*smoothstep(2.8,8.,abs(trackY));
    float dune=.53+.41*dot(normal,sun),swale=dunes(w*vec2(.28,.87));
    float gr=sin(w.x*28.+w.y*33.+4.5*sandNoise(w*.87));
    vec3 sand=mix(vec3(.55,.30,.17),vec3(.94,.66,.38),.24+.63*dune+.19*swale);
    sand+=vec3(.065,.037,.018)*(gr*filterAA+2.*dunes(w*12.)-1.);
    vec3 hardpan=mix(vec3(.48,.33,.24),vec3(.78,.60,.43),.35+.6*swale);
    sand=mix(sand,hardpan,basinWash*openBasin*.82);
    // Repeated axles scour an asymmetric dirt corridor far beyond the truck.
    // Its twin steel runs, gravel crown and spoil follow the tangent to the
    // actual centreline, so the bend is readable right up to the bogies.
    float crossRoad=abs(trackY);
    float roughness=sandNoise(w*vec2(.74,2.6));
    float edge=crossRoad+.075*(roughness-.5);
    float compaction=1.-smoothstep(.94,1.27,edge);
    float oldRuts=exp(-pow(abs(crossRoad-.515)*4.75,2.));
    float wheelBar=sin(w.x*15.+.9*trackY+2.1*roughness);
    vec3 baked=vec3(.57,.358,.215)*(.82+.29*roughness+.12*swale);
    baked+=vec3(.079,.055,.030)*exp(-trackY*trackY*9.)*(.3+.7*roughness);
    baked*=1.-oldRuts*(.24+.090*wheelBar*filterAA);
    float gravel=exp(-pow(abs(edge-1.33)*4.5,2.));
    sand=mix(sand,baked,.85*compaction);
    sand+=vec3(.14,.099,.051)*gravel*(.60+.59*roughness);
    float lines=exp(-pow(abs(crossRoad-.51)*6.8,2.));
    float tread=lines*smoothstep(.31,1.76,q.x-vehicle.x);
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
    float occlusion=.17*exp(-.48*abs(q.x-vehicle.x)-2.4*abs(q.y))*(.6+.4*swale);
    sand*=1.-occlusion;
    col=mix(sand,basin,.88*smoothstep(20.,74.,ground));
 }
 if(h.id>=18.){
    vec3 rock=h.local;
    vec3 pos=eye+rd*h.t;
    vec2 outcrop=vec2(.82*rock.x+.37*rock.y,rock.z+.16*rock.y);
    float grain=dunes(outcrop*vec2(.63,.86)+vec2(7.8,5.1));
    vec2 plateCoords=outcrop*vec2(.14,.29)+vec2(.0,-.83);
    plateCoords+=.13*vec2(grain,sin(.34*rock.x));
    vec2 rockUV=vec2(.167,.522)+vec2(.124,.064)*plateCoords/(1.+abs(plateCoords));
    vec3 sampleRock=IMG_NORM_PIXEL(basinMap,rockUV).rgb;
    float photograph=dot(sampleRock,vec3(.31,.57,.12));
    vec2 mineralUV=mirrorUV(outcrop*.092+vec2(grain*.19,.41));
    float oxide=dot(IMG_NORM_PIXEL(oxideMap,mineralUV).rgb,vec3(.28,.59,.13));
    float bed=rock.z*.92+rock.x*.076+.31*sin(.31*rock.x+.17*rock.y)+.24*grain;
    float sediment=sandNoise(vec2(bed*3.9+.28*grain,13.2));
    float jointCoord=outcrop.x*.67+rock.z*.14+.31*sin(rock.z*.74+rock.x*.33);
    float inset=.18+.62*hsh(vec2(floor(jointCoord),3.1));
    float joint=exp(-28.*abs(fract(jointCoord)-inset))*
                smoothstep(.28,.65,sandNoise(vec2(rock.z*.44,rock.x*.38)+4.9));
    float sunward=max(0.,dot(h.n,sun));
    float body=.43+.81*sunward*h.relief;
    vec3 iron=mix(vec3(.52,.284,.195),vec3(.85,.58,.377),.25+.44*sediment+.16*grain);
    float detritus=(.82+.46*(oxide-.38))*(.62+.79*photograph);
    vec3 stone=iron*detritus*body*(1.-.35*joint);
    float baseZ=rock.z-terrain(pos.xy,t);
    float scree=(1.-smoothstep(.05,.82,baseZ))*(.53+.47*grain);
    stone=mix(stone,vec3(.72,.454,.279)*(.77+.34*grain),scree*.75);
    float aerial=clamp(.19+.010*h.t,.25,.69);
    col=mix(pigments(stone,bodyHue*.32),distanceDust,aerial);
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
    if(id==1.||id==2.||id==3.){
       vec2 panelUV=vec2(pos.x*2.95+pos.y*.37,(pos.z-ride(t))*5.65+.09*pos.x);
       float course=floor(panelUV.y);
       vec2 tile=fract(panelUV+vec2(.38*mod(course,2.),0.));
       vec2 margin=min(tile,1.-tile);
       float plateSeam=1.-smoothstep(.005,.034,min(margin.x,margin.y));
       float plateTone=hsh(floor(panelUV+vec2(.38*mod(course,2.),0.)));
       vec2 fastener=(tile-vec2(.085,.12))*vec2(1.,1.65);
       float bolt=exp(-dot(fastener,fastener)*640.);
       paint=paint*(.91+.16*plateTone)*(1.-.25*plateSeam)+vec3(.055,.048,.037)*bolt;
       float seep=exp(-11.*max(tile.y-.15,0.))*exp(-dot(vec2(tile.x-.085,0.),vec2(tile.x-.085,0.))*1100.);
       paint*=1.-.11*seep;
    }
    if(id==8.)paint=vec3(.48,.45,.36)*(.44+.61*nd);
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
       float treadPhase=(abs(xx)<.33?xx*sign(zz+.001):sign(xx)*(.33+.205*atan(zz,end+.0001)));
       float cleat=.5+.5*cos(treadPhase*89.+cycle(t,84.55));float rim=smoothstep(.77,.94,dist);
       vec3 tire=mix(vec3(.034,.032,.032),vec3(.28,.226,.17),cleat*.61+.16*lum);
       float cog=length(vec2(mod(xx+.158,.316)-.158,zz));float angle=atan(zz,mod(xx+.158,.316)-.158);
       float spokes=pow(.50+.5*cos(angle*8.-cycle(t,55.07)),4.);spokes*=smoothstep(.018,.057,cog)*(1.-smoothstep(.089,.143,cog));
       vec3 hub=mix(vec3(.109,.087,.069),vec3(.42,.31,.207),spokes*exp(-cog*3.)+.17*lum);
       hub+=vec3(.21,.18,.14)*exp(-abs(cog-.115)*80.)+vec3(.14,.128,.11)*(1.-smoothstep(.022,.035,cog));
       paint=mix(hub,tire,rim)*(.63+.66*nd);hot=.36+.32*rim+.18*spokes*exp(-cog*7.)+.08*bass;
    }
    if(id==16.){float bedding=.5+.5*sin(local.z*9.+2.*local.x);
       paint=mix(vec3(.31,.198,.129),vec3(.68,.47,.31),.30+.23*bedding+.46*nd)*(.73+.32*vis);hot=.21;}
    if(id==13.||id==14.){paint=mix(vec3(.17,.18,.15),vec3(.76,.67,.47),.18+.76*nd);hot=.31+.21*nd;}
    if(id==7.||id==17.){float lampPower=.70+.88*kick+.20*hats;
       float core=pow(max(0.,dot(n,-rd)),2.);
       paint=mix(vec3(.60,.153,.038),vec3(1.,.88,.51),.28+.72*core)*lampPower;hot=.86+.14*core;}
    if(id==2.&&abs(n.z)<.3){
      float az=abs(n.x)>.6?pos.y:pos.x;
      float bridge=exp(-abs(pos.z-ride(t)-1.583)*100.);
      float pillar=smoothstep(.05,.20,abs(fract(az*12.4)-.5));
      float view=bridge*pillar*smoothstep(.11,.31,abs(n.y)+abs(n.x));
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
 // Wind translates a bounded 2D noise chart along a closed, slowly curved
 // path; it retains motion and phase when the transport rolls through zero.
 vec2 driftChart=roadChart(vec2(absoluteRoad(t),0.));
 float depth=h.id>.5?h.t:min(ground,21.);vec3 plume=vec3(.83,.57,.34);
 for(int i=0;i<7;i++){float k=float(i);float d=depth*(.08+.135*k);vec3 q=eye+rd*d-vehicle;
    float wake=exp(-.52*abs(q.x-1.72)-1.6*abs(q.y+.15)-2.4*max(0.,q.z));
    float density=smoothstep(.32,.72,dunes(vec2(q.x*1.51+.51*driftChart.x,q.z*3.14+.82*q.y+.14*driftChart.y)));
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
    float scanX=vehicle.x-1.01+.64*sin(cycle(t,.83))+.12*snare;
    vec2 strip=vec2(-1.20,-2.17)+vehicle.y;
    float drive=.58+1.05*kick+.65*snare+.32*energy;
    vec3 turquoise=pigments(vec3(.038,.91,.58),accentHue);
    for(int i=0;i<3;i++){
        float side=float(i)*.5,gy=mix(strip.x,strip.y,side);
        float gx=scanX+.18*sin(side*4.25+cycle(t,.33))-.055*(side-.5);
        vec3 foot=vec3(gx,gy,terrain(vec2(gx,gy),t)+.007);
        vec3 lobe=beamProfile(eye,rd,depth,emitter,foot,.007,pixelAngle);
        vec3 sampleAt=mix(emitter,foot,lobe.z);
        vec2 drift=vec2(sampleAt.x+.6*sampleAt.y+.29*driftChart.x,sampleAt.z+.14*sampleAt.y+.21*driftChart.y);
        float cloud=.62*sandNoise(drift*vec2(3.8,8.5))+.38*sandNoise(drift*vec2(7.2,14.)+.20*driftChart);
        float extinction=exp(-.58*lobe.z*length(foot-emitter));
        float scatter=.035+.91*smoothstep(.30,.72,cloud)+.19*exp(-9.*abs(sampleAt.z-foot.z));
        float channel=i==1?.55:(i==0?1.:.71);
        col+=turquoise*(.72*lobe.x+.46*lobe.y)*drive*laserGain*scatter*extinction*channel;
        if(h.id<.5||h.id>=13.){
            vec3 q=eye+rd*(h.id>.5?h.t:ground);
            vec2 offset=q.xy-foot.xy;
            float core=exp(-dot(offset,offset)/.00030);
            float grit=sandNoise(roadChart(mapPosition(q).xy+surveyOrigin)*97.);
            vec2 blown=(offset-vec2(.018,.003))*vec2(.70,1.4);
            float disturbed=exp(-dot(blown,blown)/.0027)*(.16+.84*grit);
            col+=laserGain*drive*(mix(turquoise,vec3(.97,.87,.58),.58)*core+
                   mix(turquoise,vec3(.81,.47,.19),.37)*disturbed*.40);
        }
        // Two tiny illuminated sand grains arc downwind from each landing.
        for(int j=0;j<2;j++){
            float grain=float(j),age=fract(t/period*floor(period*(1.11+.20*side)+.5)+.51*grain+.71*side);
            vec3 landing=foot+vec3((.052+.094*grain)*age,.030*sin(7.*side+3.*grain)*age,
                        (.19+.13*kick+.08*side)*age*(1.-age));
            vec3 point=beamProfile(eye,rd,depth,landing,landing+vec3(.007,.001,-.002),.006,pixelAngle);
            col+=mix(turquoise,vec3(.96,.66,.29),.62)*point.x*drive*laserGain*(1.-age)*.71;
        }
    }
 }
 col*=.97+.045*energy;gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
