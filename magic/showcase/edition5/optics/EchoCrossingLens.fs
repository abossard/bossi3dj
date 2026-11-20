/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Echo Crossing. A six-footed armored survey bridge walks across grounded ice stakes and a cryovolcanic fissure. Its rotating spotlight illuminates the plume; two scanning fans and bass-driven fissures sample the fracture.",
 "CREDIT": "Original procedural artwork for bossi3dj by Codex.",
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
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "laserGain",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.65
  },
  {
   "NAME": "depthView",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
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
 ]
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

const float PI=3.14159265;
float sat(float x) {return clamp(x,0.0,1.0);}
float sq(float x) {return x*x;}
mat2 turn(float a) {float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float hash21(vec2 p) {
    vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float grainAt(vec2 p) {
    vec2 c=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash21(c),hash21(c+vec2(1.,0.)),f.x),
               mix(hash21(c+vec2(0.,1.)),hash21(c+1.),f.x),f.y);
}
float fb(vec2 p) {
    return .52*grainAt(p)+.27*grainAt(turn(.62)*p*2.04+3.4)
        +.14*grainAt(turn(-.48)*p*4.3-6.2)+.07*grainAt(p*9.0+11.1);
}
vec3 dye(vec3 c,float h) {
    float a=h*6.2831853;vec3 k=vec3(.57735027);
    return max(vec3(0.),c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)));
}
struct Hit {float t; vec3 n;float mat;};

// A journey is indexed by its signed sector number. Splitting the number into
// two small coordinates preserves different addresses far from the origin.
// Interpolate adjacent seed settings so an assigned MIDI knob remains playable.
float sectorKey(float sector,float lane) {
    vec2 cell=vec2(mod(sector,373.),floor(sector/373.))+vec2(lane*11.3,lane*.917);
    float seed=worldSeed*61.;
    vec2 address=cell+floor(seed)*vec2(.753,3.31);
    return mix(hash21(address),hash21(address+vec2(.753,3.31)),smoothstep(0.,1.,fract(seed)));
}
float routeField(float position,float lane){
    float a=floor(position);
    return mix(sectorKey(a,lane),sectorKey(a+1.,lane),smoothstep(0.,1.,fract(position)));
}

void hitAt(float t,vec3 n,float mat,inout Hit h) {
    if(t>.002 && t<h.t){h.t=t;h.n=n;h.mat=mat;}
}
vec2 sphereTimes(vec3 ro,vec3 rd,vec3 c,float r) {
    vec3 v=ro-c;float b=dot(v,rd),disc=b*b-dot(v,v)+r*r;
    if(disc<0.)return vec2(1e4,-1e4);
    float q=sqrt(disc);return vec2(-b-q,-b+q);
}
void ellipsoid(vec3 ro,vec3 rd,vec3 c,vec3 radius,float mat,inout Hit hit) {
    vec3 p=(ro-c)/radius,d=rd/radius;
    float a=dot(d,d),b=dot(p,d),h=b*b-a*(dot(p,p)-1.);
    if(h<0.)return;
    float t=(-b-sqrt(h))/a;
    if(t>.002 && t<hit.t)hitAt(t,normalize((p+t*d)/radius),mat,hit);
}
void pipe(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float mat,inout Hit hit) {
    vec3 ba=b-a,oa=ro-a;float len=length(ba);
    vec3 axis=ba/len;float c=dot(rd,axis),u=dot(oa,axis);
    vec3 v=rd-c*axis,p=oa-u*axis;
    float aa=max(.000001,dot(v,v)),bb=dot(p,v),dd=bb*bb-aa*(dot(p,p)-radius*radius);
    if(dd>=0.){
        float t=(-bb-sqrt(dd))/aa,y=u+t*c;
        if(y>0. && y<len && t>.002 && t<hit.t)hitAt(t,normalize(p+t*v),mat,hit);
    }
    if(abs(c)>.00001){
        float y=c<0.?len:0.,t=(y-u)/c;
        if(t>.002 && t<hit.t && length(p+t*v)<radius)hitAt(t,c<0.?axis:-axis,mat,hit);
    }
}
float lineBeam(vec3 ro,vec3 rd,vec3 src,vec3 beam,float visibleDistance,out float along,out float separation) {
    vec3 v=src-ro;float c=dot(rd,beam),v1=dot(v,rd),v2=dot(v,beam);
    float rayDistance=(v1-c*v2)/max(.0001,1.-c*c);
    along=rayDistance*c-v2;separation=length(ro+rd*rayDistance-src-beam*along);
    return smoothstep(.05,.35,along)*(1.-smoothstep(visibleDistance-.07,visibleDistance+.05,rayDistance))*step(0.,rayDistance);
}
// Orthographic geological coordinates stay fixed to the ice. The stereo camera,
// articulated probe and slit-scattered plume are solved in the same world.
// Ice, cracks and marker footings all use the same forward-travel coordinate.
float glacierOffset(){return .102*motionClock+(worldSeed-.37)*34.;}
float centreline(float z) {
    float g=z+glacierOffset();
    return .11*z+.82*sin(.52*g+.93)+.15*sin(1.61*g+.4)
               +.63*(grainAt(vec2(.13*g,2.8+worldSeed*9.))-.5);
}
float lipWidth(float z,float mode) {float g=z+glacierOffset();return .76+.35*mode+.16*sin(g*1.43)+.11*cos(3.74*g);}
float height(vec2 p,float mode) {
    float shore=abs(p.x-centreline(p.y))-lipWidth(p.y,mode);
    float localZ=p.y; p.y+=glacierOffset();
    float layers=grainAt(p*vec2(2.3,.82));
    float pack=.13*layers+.10*sin(p.x*2.4+.87*p.y)+.17*grainAt(p*.47);
    float shelf=smoothstep(-.37,.17,shore+.09*layers);
    float h=-1.83-.52*mode+1.48*shelf+.66*smoothstep(-.01,.38,shore+.12*layers);
    float dist=smoothstep(9.,23.,localZ);
    float crest=abs(sin(.29*p.x+.07*p.y)+.42*sin(.79*p.x+.2*p.y));
    return h+pack+dist*(1.18*crest+.77*grainAt(p*.61));
}
float terrainHit(vec3 ro,vec3 rd,float mode) {
    float previous=.16,dist=.23;
    for(int i=0;i<85;++i) {
        vec3 p=ro+rd*dist;
        if(p.y<height(p.xz,mode)){
            float a=previous,b=dist;
            for(int j=0;j<6;++j){float c=.5*(a+b);vec3 v=ro+rd*c;
                if(v.y<height(v.xz,mode))b=c;else a=c;}
            return .5*(a+b);
        }
        previous=dist;dist+=.042+.054*dist;
        if(dist>48. || (rd.y>0. && p.y>4.9))break;
    }
    return 90.;
}
vec3 terrainNormal(vec3 p,float m) {
    float e=.012;
    return normalize(vec3(height(p.xz-vec2(e,0.),m)-height(p.xz+vec2(e,0.),m),
                           2.*e,height(p.xz-vec2(0.,e),m)-height(p.xz+vec2(0.,e),m)));
}
vec3 frost(vec3 p,vec3 n,vec3 ray,float m,vec3 key,vec3 anchor,float beam,float t) {
    float seam=abs(p.x-centreline(p.z))-lipWidth(p.z,m);
    vec2 cut=vec2(p.z+.37*p.x,p.y+.13*p.x);
    float fold=fb(cut*vec2(1.5,2.7));
    float crossgrain=grainAt(cut*vec2(8.,24.));
    float bedding=.5+.5*sin(cut.y*23.+4.6*fold+2.9*sin(.83*p.z)+.68*crossgrain);
    float vein=exp(-sq((fold+.073*crossgrain-.53)/.027));
    float snow=smoothstep(.52,.88,n.y+.21*(fold-.5))*smoothstep(-.66,.04,seam);
    float grain=fb((p.xz+vec2(0.,glacierOffset()))*vec2(2.2,6.4)+p.y*1.6);
    float lam=max(0.,dot(n,key)),grazing=pow(1.-max(0.,dot(n,-ray)),3.);
    float rockShadow=1.;
    for(int j=1;j<5;++j){
        float k=float(j*j)*.27;vec3 q=p+key*k;
        rockShadow=min(rockShadow,mix(.18,1.,smoothstep(-.09,.20,q.y-height(q.xz,m))));
    }
    vec3 shadowPoint=anchor-p;
    float behind=max(0.,dot(shadowPoint,key));
    float droidShadow=1.-.58*exp(-sq(length(shadowPoint-behind*key)/.54))*smoothstep(.1,.7,behind);
    vec3 blue=dye(vec3(.10,.34,.53),bodyHue),white=dye(vec3(.79,.89,.92),bodyHue);
    vec3 clear=blue*(.37+.51*fold+.18*bedding+.12*detail*crossgrain);
    clear+=dye(vec3(.08,.38,.55),accentHue)*vein*(.26+.36*detail);
    vec3 surface=mix(clear,white*(.61+.39*grain),snow);
    float direct=lam*rockShadow*droidShadow;
    vec3 col=surface*((.24+.68*direct)*(1.-.77*m));
    col+=blue*(.06+.19*grazing)*(1.-snow);
    col+=white*pow(max(0.,dot(normalize(key-ray),n)),mix(25.,68.,snow))*(.14+.34*crossgrain)*(1.-.82*m);
    float under=exp(-max(0.,seam+.14)*3.8)*(.21+.79*(1.-smoothstep(-1.55,.28,p.y)));
    float brine=under*(.16+.60*bedding+.24*vein)*(.44+.55*fold);
    col+=dye(vec3(.91,.23,.045),accentHue)*brine*m*(.44+.27*bass+.28*kick);
    col+=dye(vec3(.50,.82,.84),accentHue)*beam*(.18+.57*max(.1,n.y));
    float signal=under*(.41+.35*fold+.24*bedding)+beam*.39;
    vec3 thermal=mix(vec3(.016,.027,.077),vec3(.29,.17,.58),sat(signal*1.7));
    thermal=mix(thermal,vec3(1.,.66,.19),smoothstep(.36,.91,signal));
    thermal+=white*(.05+.17*direct)*snow;
    return mix(col,thermal,instrumentMix*.85);
}
vec3 searchHead(){return vec3(.43,.865,-.085);}
vec3 searchAim(float t,float m){
    float z=.93;
    // The illuminated slice sweeps transversely through the closest pressure vent.
    return vec3(centreline(z)+.26+.98*sin(1.37*t+.31),.33+.42*m+.38*cos(1.11*t),z);
}
void clipFace(vec3 p,vec3 d,vec3 plane,float extent,inout float lo,inout float hi,inout vec3 face) {
    float slope=dot(plane,d),dist=extent-dot(plane,p);
    if(abs(slope)<.00001){if(dist<0.)hi=-1.;}
    else if(slope<0.){float t=dist/slope;if(t>lo){lo=t;face=plane;}}
    else hi=min(hi,dist/slope);
}
// Convex-clipped steel plate castings have actual cut corners and sloped armour.
void casting(vec3 ro,vec3 rd,vec3 at,vec3 e,float bevel,float mat,inout Hit h) {
    vec3 p=ro-at,safe=sign(rd+vec3(1.e-9))*max(abs(rd),vec3(.00001));
    vec3 a=(-e-p)/safe,b=(e-p)/safe,front=min(a,b),back=max(a,b);
    float lo=max(front.x,max(front.y,front.z)),hi=min(back.x,min(back.y,back.z));
    if(hi<max(.0,lo) || lo>h.t)return;
    vec3 face=-sign(rd)*step(vec3(lo-.000001),front);
    for(int i=0;i<4;++i){
        float x=i<2?-1.:1.,z=mod(float(i),2.)<.5?-1.:1.;
        clipFace(p,rd,vec3(x,0.,z),e.x+e.z-bevel,lo,hi,face);
    }
    clipFace(p,rd,vec3(0.,1.,-1.),e.y+e.z-bevel*.72,lo,hi,face);
    clipFace(p,rd,vec3(1.,1.,0.),e.x+e.y-bevel*.61,lo,hi,face);
    if(lo<=hi)hitAt(lo,normalize(face),mat,h);
}
float patrolX(float t){return 2.97*asin(.982*sin(.49*t-.91))/1.38078;}
vec3 chassisOrigin(float t,float m){
    float shift=patrolX(t);
    return vec3(shift-.09,1.59+.048*cos(5.86*t)+.03*sin(.91*t)+.052*bass,
                .12+.25*cos(.49*t-.91)+.15*m);
}
float wheelScale(){return 1.27+.23*structure;}
float wheelYaw(float t){return .09+.13*cos(.49*t-.91);}
vec3 worldToBody(vec3 p,vec3 origin,float yaw,float scale){
    vec3 q=(p-origin)/scale;q.xz=turn(yaw)*q.xz;return q;
}
vec3 bodyToWorld(vec3 p,vec3 origin,float yaw,float scale){
    p.xz=turn(-yaw)*p.xz;return origin+p*scale;
}
vec3 landing(float t,vec2 rest,float m){
    vec3 c=chassisOrigin(t,m);vec2 local=turn(-wheelYaw(t))*rest*wheelScale();
    vec2 foot=c.xz+local;
    foot.y+=.102*(t-motionClock); // stance remains planted in the moving glacier frame
    float channel=centreline(foot.y),shoulder=lipWidth(foot.y,m)+.17;
    float side=foot.x>=channel?1.:-1.;
    foot.x=channel+side*max(abs(foot.x-channel),shoulder);
    return vec3(foot.x,height(foot,m)+.065,foot.y);
}
void leg(float g,float t,float m,vec3 origin,float yaw,float scale,
         out vec3 hip,out vec3 knee,out vec3 shin,out vec3 foot,out float lift) {
    float flank=g<3.?-1.:1.,row=mod(g,3.)-1.;
    hip=vec3(.77*row,-.10,.40*flank);
    vec2 rest=vec2(1.06*row+.13*flank,flank*(.77+.16*(1.-abs(row))));
    float stride=1.72,offset=mod(g+floor(g/3.),2.)*.46+.077*row;
    float clock=t/stride+offset,st=(floor(clock)-offset)*stride;
    float phase=fract(clock);
    float swing=smoothstep(.55,1.,phase);
    vec3 last=landing(st,rest,m),next=landing(st+stride,rest,m);
    lift=sin(3.14159265*swing);
    vec3 mark=mix(last,next,swing);
    float skid=.09*sin(3.14159*clamp(phase/.32,0.,1.))*(next.x-last.x);
    mark.x+=skid;mark.y+=.48*lift;
    foot=worldToBody(mark,origin,yaw,scale);
    knee=mix(hip,foot,.32)+vec3(-.13+.22*row,.16+.085*lift,.31*flank);
    shin=mix(knee,foot,.66)+vec3(.16-.17*row,.025,.05*flank);
}
void hinge(vec3 ro,vec3 rd,vec3 c,float r,float side,inout Hit h){
    vec3 a=vec3(0.,0.,side*r);
    pipe(ro,rd,c-a*.9,c+a,r,2.,h);
    pipe(ro,rd,c+a*.73,c+a*1.18,r*1.13,5.,h);
    pipe(ro,rd,c+a*1.12,c+a*1.27,r*.64,6.,h);
    pipe(ro,rd,c+a*1.23,c+a*1.36,r*.34,1.,h);
}
vec3 opticalMount(float t){
    return vec3(.87,.49,-.58)+vec3(.05*cos(.74*t),.014*sin(2.*t),0.);
}
void walker(vec3 ro,vec3 rd,float t,float m,vec3 origin,float yaw,float scale,inout Hit h){
    if(sphereTimes(ro,rd,vec3(0.,-.23,0.),2.31).y<0.)return;
    // Long load-bearing bridge, armored sill, replaceable service panels.
    casting(ro,rd,vec3(-.08,.04,0.),vec3(1.03,.21,.47),.16,1.,h);
    casting(ro,rd,vec3(-.09,-.14,-.01),vec3(.99,.084,.52),.076,2.,h);
    casting(ro,rd,vec3(-.18,.275,.025),vec3(.87,.125,.40),.19,2.,h);
    for(int j=0;j<3;++j){
        float x=-.74+.54*float(j);
        casting(ro,rd,vec3(x,.065,-.484),vec3(.246,.138,.049),.052,j==0?5.:1.,h);
        pipe(ro,rd,vec3(x-.16,-.098,-.518),vec3(x+.16,-.098,-.518),.024,6.,h);
    }
    // Ribbed aft heat exchanger, raised radar cabin and large glass objective.
    casting(ro,rd,vec3(-.67,.48,.056),vec3(.33,.17,.32),.088,1.,h);
    for(int j=0;j<7;++j){
        float x=-.91+.087*float(j);
        casting(ro,rd,vec3(x,.64,.03),vec3(.022,.054,.245),.019,6.,h);
    }
    pipe(ro,rd,vec3(.46,.32,-.04),vec3(.46,.48,-.04),.32,2.,h);
    casting(ro,rd,vec3(.54,.57,-.072),vec3(.47,.20,.34),.13,1.,h);
    casting(ro,rd,vec3(.53,.736,-.064),vec3(.38,.056,.29),.092,2.,h);
    vec3 optic=opticalMount(t);
    pipe(ro,rd,optic+vec3(-.18,.039,.29),optic,.177,2.,h);
    pipe(ro,rd,optic,optic+vec3(.012,-.003,-.024),.148,6.,h);
    pipe(ro,rd,optic+vec3(.01,0.,-.022),optic+vec3(.022,0.,-.030),.125,3.,h);
    for(int j=0;j<3;++j){
        float k=float(j);
        vec3 a=vec3(.18+.122*k,.58+k*.012,-.38);
        pipe(ro,rd,a,a+vec3(0.,0.,-.077),.058-.007*k,2.,h);
        pipe(ro,rd,a+vec3(0.,0.,-.074),a+vec3(0.,0.,-.084),.040-.004*k,4.,h);
    }
    // Asymmetric mast, transceiver horns, slung reservoirs and handling rails.
    pipe(ro,rd,vec3(-.72,.59,.16),vec3(-.78,1.02,.17),.032,2.,h);
    pipe(ro,rd,vec3(-.77,.99,.17),vec3(-.80,1.20,.17),.011,6.,h);
    casting(ro,rd,vec3(-.78,.972,.17),vec3(.14,.042,.084),.024,1.,h);
    pipe(ro,rd,vec3(-.81,-.16,.43),vec3(-.15,-.16,.43),.14,6.,h);
    pipe(ro,rd,vec3(-.88,.27,-.44),vec3(.07,.27,-.44),.022,5.,h);
    vec3 head=searchHead(),sector=normalize(searchAim(t,m)-bodyToWorld(head,origin,yaw,scale));
    sector.xz=turn(yaw)*sector.xz;
    casting(ro,rd,head-vec3(0.,.082,0.),vec3(.089,.10,.087),.023,2.,h);
    pipe(ro,rd,head-.073*sector,head+.14*sector,.126,1.,h);
    pipe(ro,rd,head+.139*sector,head+.165*sector,.117,6.,h);
    pipe(ro,rd,head+.166*sector,head+.175*sector,.090,7.,h);
    for(int i=0;i<6;++i){
        float g=float(i),flank=i<3?-1.:1.,lift;
        vec3 hip,knee,shin,foot;leg(g,t,m,origin,yaw,scale,hip,knee,shin,foot,lift);
        vec3 ax=vec3(0.,0.,flank),top=normalize(knee-hip);
        pipe(ro,rd,hip,knee,.112,1.,h);
        pipe(ro,rd,hip+.045*top,mix(hip,knee,.64),.148,2.,h);
        pipe(ro,rd,mix(hip,knee,.55),mix(hip,knee,.69),.154,5.,h);
        pipe(ro,rd,knee,shin,.094,1.,h);
        pipe(ro,rd,knee+.067*ax,mix(knee,shin,.71)+.067*ax,.039,2.,h);
        pipe(ro,rd,mix(knee,shin,.68)+.067*ax,shin+.060*ax,.025,6.,h);
        hinge(ro,rd,knee,.127,flank,h);
        hinge(ro,rd,shin,.089,flank,h);
        pipe(ro,rd,shin,foot,.069,2.,h);
        casting(ro,rd,foot+vec3(.03,.016,0.),vec3(.204,.057,.128),.049,2.,h);
        casting(ro,rd,foot+vec3(.13,.042,-.067),vec3(.064,.022,.026),.014,5.,h);
    }
}
vec3 contactShadow(vec3 col,vec3 p,vec3 origin,float yaw,float scale,float t,float m) {
    if(abs(p.x-origin.x)>2.7 || abs(p.z-origin.z)>2.0)return col;
    for(int j=0;j<6;++j){
        vec3 hip,knee,shin,foot;float lift;
        leg(float(j),t,m,origin,yaw,scale,hip,knee,shin,foot,lift);
        vec3 center=bodyToWorld(foot,origin,yaw,scale);
        vec2 delta=p.xz-center.xz;
        float base=exp(-dot(delta*vec2(2.7,4.9),delta*vec2(2.7,4.9)));
        float gap=max(0.,center.y-p.y);
        // A dense contact core under the stamped sole and a much longer
        // soft shadow from the suspended shin, both in ice coordinates.
        vec2 sole=abs(turn(yaw)*delta)-scale*vec2(.178,.106);
        float clearance=length(max(sole,0.));
        float core=exp(-clearance*clearance/.007)*exp(-5.2*gap);
        vec2 shade=delta-vec2(.42,.23)*min(.95,gap+.32);
        float penumbra=exp(-dot(shade*vec2(2.10,3.45),shade*vec2(2.10,3.45)));
        col*=max(.14,(1.-.77*core)*(1.-.31*base*exp(-2.1*gap))*(1.-.20*penumbra));
        float scuff=exp(-sq(length((delta-vec2(-.11,.02))*vec2(2.1,6.3))))
                    *grainAt(17.*p.xz+vec2(-t,0.))*(1.-lift);
        col+=dye(vec3(.18,.23,.26),bodyHue)*scuff*.32;
    }
    return col;
}
void landmarks(vec3 ro,vec3 rd,float m,inout Hit hit){
    // Survey stakes are grounded in absolute sectors. The far endpoint fades
    // into horizon haze before its sector exits the finite intersection budget.
    float offset=glacierOffset(),baseSector=floor((offset-10.5)/4.8);
    for(int i=0;i<9;++i){
        float g=baseSector+float(i),z=(g*4.8-offset)+1.0+2.35*sectorKey(g,2.);
        float side=mod(g,2.)*2.-1.;
        vec2 base=vec2(centreline(z)+side*(1.15+1.62*sectorKey(g,3.)),z);
        vec3 a=vec3(base.x,height(base,m),base.y);
        float ht=(.36+.49*sectorKey(g,4.))*(1.-smoothstep(20.,25.,z));
        if(ht<.025 || z<ro.z-.2)continue;
        vec3 top=a+vec3(.07*(sectorKey(g,1.)-.5),ht,0.);
        pipe(ro,rd,a,top,.032,2.,hit);
        casting(ro,rd,top,vec3(.066,.060,.057),.022,8.,hit);
        pipe(ro,rd,mix(a,top,.52),mix(a,top,.69),.039,5.,hit);
    }
}
float iceFracture(vec2 p){
    p.y+=glacierOffset();
    vec2 f=vec2(p.x+.37*p.y,.58*p.y-.14*p.x);
    f+=.41*vec2(fb(p*.71+9.),fb(p*.66));
    f*=1.65;
    vec2 id=floor(f),uv=fract(f);
    float nearest=10.,next=10.;
    for(int i=0;i<9;++i){
        vec2 cell=vec2(mod(float(i),3.)-1.,floor(float(i)/3.)-1.);
        vec2 seed=cell+.17+.63*vec2(hash21(id+cell),hash21(id+cell+vec2(4.7,-6.5)));
        float d=dot(seed-uv,seed-uv);
        if(d<nearest){next=nearest;nearest=d;}else if(d<next)next=d;
    }
    return sqrt(next)-sqrt(nearest);
}
vec3 faultLight(vec3 col,vec3 p,float t,float m) {
    float edge=iceFracture(p.xz+vec2(.08*p.y,.11*p.y));
    float pressure=bass*(.54+.47*kick);
    float distance=abs(p.x-centreline(p.z))-lipWidth(p.z,m);
    float belt=exp(-max(0.,abs(distance)-.57)*.77);
    float wave=.60+.40*cos(2.93*t-.99*p.z+.74*p.x);
    float opening=.009+.043*pressure;
    float thin=exp(-sq(edge/opening)),bleed=exp(-edge/(.042+.078*pressure));
    vec3 cryo=dye(mix(vec3(.11,.75,.94),vec3(1.,.27,.065),m),accentHue);
    col*=1.-.23*thin*belt;
    return col+cryo*belt*(thin*(.095+.94*bass+.42*kick)+bleed*pressure*(.17+.33*wave));
}
vec3 traceFan(vec3 col,vec3 ro,vec3 rd,float limit,vec3 terrainPoint,bool iceFront,
              vec3 origin,float yaw,float scale,float t,float m){
    if(laserGain<=.001)return col;
    vec3 amber=dye(vec3(.99,.22,.074),accentHue);
    vec3 cyan=dye(vec3(.084,.85,.97),bodyHue);
    for(int j=0;j<8;++j){
        float k=mod(float(j),4.),side=j<4?-1.:1.;
        vec3 emitter=bodyToWorld(vec3(.65+.105*k,.23,-.49+.028*side),origin,yaw,scale);
        vec2 target=vec2(1.63*side+.60*(k-1.5)+.39*sin(1.05*t+.43*k+side),
                         -.9+.95*k+.61*side+.38*sin(.67*t+.53*k));
        vec3 mark=vec3(target.x,height(target,m)+.030,target.y);
        vec3 span=mark-emitter;float len=length(span);vec3 dir=span/len;
        float along,offset;float visible=lineBeam(ro,rd,emitter,dir,limit,along,offset);
        visible*=1.-smoothstep(len-.030,len+.009,along);
        float sigma=max(.0036,(.28+.13*max(0.,along))*.009);
        float core=exp(-sq(offset/sigma)),halo=exp(-offset/(.018+.012*len));
        vec3 color=mix(cyan,amber,step(0.,side));
        float sweep=.63+.27*cos(.87*t+.49*k)+.21*hats;
        col+=color*visible*(.79*core+.065*halo)*laserGain*sweep;
        if(iceFront){
            float sep=length((terrainPoint-mark)*vec3(1.,.47,1.));
            float burn=exp(-sq(sep/.043))+.26*exp(-sq(sep/.114));
            col+=color*burn*laserGain*(.71+.30*snare);
        }
    }
    return col;
}
float vapor(vec3 p,vec3 origin,float t,float m,float index) {
    vec3 v=p-origin;if(v.y<0. || v.y>4.7)return 0.;
    float h=v.y, r=.115+h*(.16+.075*m);
    v.x-=.13*h*h+.12*h*sin(t*.56+h*1.21+index);
    v.z+=.105*h*cos(1.3*h+t*.22+index);
    float dist=length(v.xz)/r;if(dist>2.5)return 0.;
    float curl=fb(vec2(v.x*4.+v.z*2.8+.76*sin(h*4.-t),h*2.9-.68*t+index*2.4));
    return exp(-dist*dist*.91)*(.17+.87*curl)*exp(-h/(.85+1.5*m+.31*bass))*(.34+.66*smoothstep(.13,.56,curl));
}
void main(){
    float t=motionClock,m=smoothstep(0.,1.,opposite);
    vec2 uv=(2.*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    vec3 ro=vec3(.12+.28*(width-.5),1.71,-6.11);
    vec3 look=vec3(.0,.90,1.62),ff=normalize(look-ro),right=normalize(cross(vec3(0.,1.,0.),ff));
    vec3 rd=normalize(ff+(right*uv.x+cross(ff,right)*uv.y)*(.430-.025*shape));
    vec3 key=normalize(vec3(-.68,.64,-.37));
    vec3 origin=chassisOrigin(t,m);float scale=wheelScale(),yaw=wheelYaw(t);
    vec3 local=worldToBody(ro,origin,yaw,scale),dir=rd;dir.xz=turn(yaw)*dir.xz;
    Hit robot;robot.t=1.e3;robot.n=vec3(0.,1.,0.);robot.mat=0.;
    walker(local,dir,t,m,origin,yaw,scale,robot);
    Hit stake;stake.t=1000.;stake.n=vec3(0.,1.,0.);stake.mat=0.;
    landmarks(ro,rd,m,stake);
    float ice=terrainHit(ro,rd,m),robotRange=robot.t*scale;
    float visible=min(ice,min(stake.t,robotRange));
    if(depthView>.5){
        // Opaque inverse view-axis range. A ray through the chassis center
        // returns 0.5, sky is 0, close surfaces approach 1. Atmospheric grains
        // and light paths are transparent and have no solid ranging return.
        float axisRange=visible*dot(rd,ff),focusRange=dot(origin-ro,ff);
        float depth=visible>=80.0?0.0:clamp(.5*focusRange/max(.0001,axisRange),0.,1.);
        gl_FragColor=vec4(vec3(depth),1.0);return;
    }
    bool iceFront=ice<80. && ice<stake.t && ice<robotRange;
    vec3 terrainPoint=ro+rd*ice;
    vec3 mount=bodyToWorld(searchHead(),origin,yaw,scale);
    vec3 beamDir=normalize(searchAim(t,m)-mount);
    vec3 lamp=mount+beamDir*.178*scale;
    float adj,off;float beamSeen=lineBeam(ro,rd,lamp,beamDir,visible,adj,off);
    vec3 atmosphere=dye(vec3(.072,.156,.256),bodyHue);
    float sky=exp(-max(.0,rd.y)*5.);
    vec3 col=atmosphere*(.16+.74*sky)*(1.-.76*m);
    vec3 horizonLight=dye(vec3(.38,.53,.66),bodyHue);
    col+=horizonLight*exp(-sq((rd.y-.031)/.061))*.26*(1.-m);
    if(ice<80.) {
        vec3 p=ro+rd*ice,n=terrainNormal(p,m);
        vec3 lampRay=p-lamp;float along=dot(lampRay,beamDir);
        float spotLight=step(0.,along)*exp(-sq(length(lampRay-beamDir*along)/(.04+.11*max(.0,along))));
        col=frost(p,n,rd,m,key,origin,spotLight,t);
        col=contactShadow(col,p,origin,yaw,scale,t,m);
        col=faultLight(col,p,t,m);
        col=mix(col,horizonLight*(.31-.22*m),smoothstep(5.,53.,ice)*.83);
    }
    if(stake.t<ice && stake.t<robotRange){
        float keyHit=.24+.72*max(0.,dot(stake.n,key));
        col=(stake.mat>7.5?dye(vec3(.93,.29,.077),accentHue):
            (stake.mat>4.5?vec3(.71,.53,.21):vec3(.18,.26,.32)))*keyHit;
    }
    if(robotRange<ice && robotRange<stake.t){
        vec3 q=local+dir*robot.t,n=robot.n;n.xz=turn(-yaw)*n.xz;
        float diffuse=max(.0,dot(n,key)),spec=pow(max(.0,dot(normalize(key-rd),n)),34.);
        float skyRef=sat(.5+.5*reflect(rd,n).y);
        float wear=grainAt(vec2(q.x+q.z,q.y)*74.);
        vec3 iron=dye(vec3(.205,.238,.258),bodyHue);
        col=iron*((.36+.76*diffuse)*(.69+.31*wear)+.15*skyRef)*(1.-.32*m);
        if(robot.mat>1.5)col=iron*(.30+.86*diffuse+.30*skyRef)*(1.-.27*m);
        col+=vec3(.77,.90,.97)*spec*(.53+.30*hats)+iron*pow(1.-max(0.,dot(-rd,n)),3.)*.42;
        // Coarse ceramic panels, fine abraded edges, paint loss and red oxide
        // respect each casting's coordinates and continue moving with the hull.
        if(robot.mat<2.5 && q.y>-.21) {
            vec2 sw=abs(robot.n.z)>.55?q.xy:(abs(robot.n.y)>.55?q.xz:q.zy);
            vec2 grid=sw*vec2(4.3,6.7)+vec2(.37,.18);
            vec2 f=fract(grid);float edge=min(min(f.x,1.-f.x),min(f.y,1.-f.y));
            float trim=.5+.5*grainAt(sw*vec2(81.,27.));
            float seam=smoothstep(.017,.061,edge);
            float cover=.51+.25*hash21(floor(grid))+.27*fb(sw*vec2(3.1,9.8));
            vec3 armor=dye(mix(vec3(.26,.28,.285),vec3(.61,.65,.62),cover),bodyHue);
            float skylight=.39+.78*diffuse+.13*skyRef;
            col=armor*skylight*(.69+.31*seam)*(.87+.13*wear)*(1.-.24*m);
            float chipped=exp(-sq((edge-.038)/.019))*step(.47,trim);
            col+=vec3(.40,.41,.36)*(chipped*.35+spec*.82);
            float stencil=step(.13,fract((sw.x+.37*sw.y)*9.))*step(fract((sw.x+.37*sw.y)*9.),.44);
            if(q.x<-.37 && q.y<.21 && q.z<-.42)
                col=mix(col,dye(vec3(.83,.41,.105),accentHue)*skylight,.69*stencil);
            float rivet=length((f-vec2(.14,.22))*vec2(1.0,.67));
            col+=vec3(.14,.16,.16)*(1.-smoothstep(.030,.070,rivet))*(.31+.69*diffuse);
        }
        if(robot.mat>4.5 && robot.mat<5.5) {
            float grease=fb(vec2(q.x+q.z*1.7,q.y)*23.);
            float exposed=smoothstep(.48,.81,grease)*(.46+.54*skyRef);
            vec3 alloy=mix(vec3(.14,.16,.16),vec3(.40,.30,.19),exposed);
            col=dye(alloy,bodyHue)*(.45+.78*diffuse)+mix(vec3(.36,.41,.43),vec3(.67,.51,.32),exposed)*spec;
        }
        if(robot.mat>5.5 && robot.mat<6.5)
            col=iron*1.72*(.26+.88*skyRef)+vec3(.87,.94,.96)*spec;
        if(robot.mat>6.5)
            col=dye(vec3(.72,.91,.96),accentHue)*(.88+.27*kick);
        if(robot.mat>2.5 && robot.mat<4.5){
            col=dye(vec3(.019,.035,.041),bodyHue)+vec3(.19,.56,.67)*spec;
            if(robot.mat>3.5)col+=dye(vec3(.58,.055,.015),accentHue)*(.77+.48*kick);
        }
    }
    // Integrate participating ice grains over short regions around separate vents.
    float jetRegime=routeField(.016*motionClock,7.);
    vec3 snowScatter=(.78+.54*jetRegime)*dye(mix(vec3(.55,.77,.92),vec3(.89,.38,.16),m*.77),accentHue);
    float trans=1.;vec3 scatter=vec3(0.);
    for(int jet=0;jet<3;++jet){
        float j=float(jet),z=.89+j*1.94;
        vec3 vent=vec3(centreline(z)+.37*sin(j*2.4),-.9-.37*m,z);
        vec2 interval=sphereTimes(ro,rd,vent+vec3(.48,1.45,0.),2.37);
        float a=max(0.,interval.x),b=min(visible,interval.y);
        if(b>a){
            float stepSize=(b-a)/14.;
            for(int it=0;it<14;++it){
                float u=a+(float(it)+.5)*stepSize;vec3 point=ro+rd*u;
                float density=vapor(point,vent,t,m,j)*stepSize*(.82+.90*m+.57*kick);
                vec3 ray=point-lamp;float line=dot(ray,beamDir);
                float lit=step(.0,line)*exp(-sq(length(ray-beamDir*line)/(.061+.18*max(.0,line))));
                vec3 glow=mix(snowScatter,dye(vec3(.92,.65,.16),accentHue),instrumentMix);
                scatter+=trans*density*(glow*.58+dye(vec3(.77,.91,1.),accentHue)*lit*2.35+horizonLight*.21);
                trans*=exp(-density);
            }
        }
    }
    col=col*trans+scatter;
    float spread=.035+.115*max(0.,adj);
    float beamCore=exp(-sq(off/spread))*beamSeen*exp(-max(0.,adj)*.37);
    col+=dye(vec3(.64,.89,1.),accentHue)*beamCore*(.20+.41*m+.24*kick);
    col=traceFan(col,ro,rd,visible,terrainPoint,iceFront,origin,yaw,scale,t,m);
    float grain=hash21(orchardLensPixel().xy);
    col*=.985+.021*grain+.035*energy;
    // Compress only the upper shoulder; bright ice grains stay distinct inside the cone.
    vec3 high=max(vec3(0.),col-.70);
    col=min(col,vec3(.70))+.30*(1.-exp(-high/.30));
    gl_FragColor=vec4(pow(max(col,vec3(0.)),vec3(.83)),1.);
}
