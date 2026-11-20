/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A six-limbed survey droid sounds a cryovolcanic chasm. Opposite opens the fault and lifts three brine plumes into twilight. Instrument isolates vent and searchlight returns.",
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
float centreline(float z) {return .11*z+.91*sin(.57*z+.93)+.18*sin(1.61*z+.4);}
float lipWidth(float z,float mode) {return .75+.35*mode+.16*sin(z*1.43)+.11*cos(3.74*z);}
float height(vec2 p,float mode) {
    float shore=abs(p.x-centreline(p.y))-lipWidth(p.y,mode);
    float layers=grainAt(p*vec2(2.3,.82));
    float pack=.13*layers+.10*sin(p.x*2.4+.87*p.y)+.17*grainAt(p*.47);
    float shelf=smoothstep(-.37,.17,shore+.09*layers);
    float h=-1.83-.52*mode+1.48*shelf+.66*smoothstep(-.01,.38,shore+.12*layers);
    float dist=smoothstep(9.,23.,p.y);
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
    float grain=fb(p.xz*vec2(2.2,6.4)+p.y*1.6);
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
void legPose(float g,float t,float mode,out vec3 root,out vec3 elbow,out vec3 wrist,out vec3 tip,out vec3 across) {
        float a=g*1.0472+.26;
        vec3 axis=vec3(cos(a),0.,sin(a));across=vec3(-axis.z,0.,axis.x);
        float phase=t*(.77+.053*g)+g*2.63;
        float sway=.17*sin(phase)+.15*snare*cos(1.6*g);
        root=vec3(0.,-.13,0.)+.29*axis;
        elbow=root+axis*(.24+.14*mode+.14*sin(phase))+
                   vec3(0.,-.26-.09*cos(g),0.)+.09*across;
        wrist=elbow+axis*(.03+.10*cos(phase*.73))+
                   vec3(0.,-.35-.11*cos(phase)-.07*bass,0.)+sway*across;
        tip=wrist+axis*(.11+.09*sin(phase))+.08*across+
                 vec3(0.,-.21+.06*sin(phase+1.7*g),0.);
        if(g<.5){
            // Forward sampling boom unfurls on a separate, slightly quicker
            // cycle. Its elbow leads the telescopic tip; a stabilizer counters it.
            float reach=.5+.5*sin(2.08*t+.85);
            float extension=smoothstep(.09,.91,.5+.5*sin(2.08*t+.38));
            elbow=root+vec3(.31+.22*reach,-.16-.15*reach,.10-.18*reach);
            wrist=elbow+vec3(.20+.20*extension,-.10-.54*extension,-.12);
            tip=wrist+vec3(.075+.22*extension,-.16-.33*extension,-.035);
        } else if(g>2.5 && g<4.5){
            float counter=.5+.5*sin(2.08*t+.65+.31*g);
            elbow+=axis*.11*counter;
            wrist+=axis*.24*counter+vec3(0.,.12*counter,0.);
            tip+=axis*.27*counter+vec3(0.,.19*counter,0.);
        }
}
// Clevis cheeks, through-pin, bronze seal and visible return hose are separate solids.
void bearing(vec3 ro,vec3 rd,vec3 at,vec3 axle,float r,inout Hit h) {
    pipe(ro,rd,at-.94*r*axle,at+.94*r*axle,r,1.,h);
    for(int j=0;j<2;++j){
        float side=2.*float(j)-1.;
        pipe(ro,rd,at+axle*(side*.72*r),at+axle*(side*.96*r),1.12*r,2.,h);
        pipe(ro,rd,at+axle*(side*.95*r),at+axle*(side*1.04*r),.73*r,5.,h);
        pipe(ro,rd,at+axle*(side*1.03*r),at+axle*(side*1.14*r),.40*r,1.,h);
    }
}
vec3 surfaceTools(vec3 col,vec3 p,vec3 origin,float yaw,float scale,float t,float m) {
    if(length(p.xz-origin.xz)>2.2)return col;
    for(int j=0;j<6;++j) {
        vec3 root,elbow,wrist,tip,across;
        float g=float(j);legPose(g,t,m,root,elbow,wrist,tip,across);
        tip.xz=turn(-yaw)*tip.xz;
        vec3 tool=origin+scale*tip;
        float gap=tool.y-p.y;
        vec2 offset=p.xz-tool.xz;
        float d=length(offset);
        float scatter=(.105+.13*max(.0,gap))*(.90+.18*kick);
        float near=exp(-max(0.,gap)*.70)*smoothstep(-.03,.12,gap);
        float cone=exp(-sq(d/scatter))*near;
        vec2 drift=offset-vec2(.13,-.035)*max(0.,gap);
        float dust=grainAt(p.xz*13.+vec2(-1.2*t,1.3*g));
        float blown=exp(-sq(length(drift*vec2(.62,1.4))/(scatter*1.9)));
        float ripples=.5+.5*sin(d*(37.+9.*dust)-t*(2.+.23*g)+dust*3.);
        vec3 snow=dye(vec3(.52,.76,.85),accentHue);
        float signal=.34+.43*pow(.5+.5*cos(2.57*t+g*1.61),3.)+.23*kick;
        col*=1.-.18*exp(-sq(length(offset-vec2(.025,-.010))/(scatter*.57)))*near;
        col+=snow*(cone*(.18+.43*signal)+blown*near*dust*ripples*.095);
    }
    return col;
}
void droid(vec3 ro,vec3 rd,float t,float mode,inout Hit h) {
    if(sphereTimes(ro,rd,vec3(.04,-.12,0.),2.19).y<0.)return;
    // Crown, gapped turntable, armour skirt and corrugated drive barrel.
    ellipsoid(ro,rd,vec3(0.,.53,0.),vec3(.64,.29,.61),1.,h);
    pipe(ro,rd,vec3(0.,.40,0.),vec3(0.,.49,0.),.62,2.,h);
    pipe(ro,rd,vec3(0.,.33,0.),vec3(0.,.40,0.),.50,1.,h);
    pipe(ro,rd,vec3(0.,.17,0.),vec3(0.,.35,0.),.21,2.,h);
    ellipsoid(ro,rd,vec3(0.,-.025,0.),vec3(.39,.31,.38),1.,h);
    for(int j=0;j<4;++j){float g=float(j);
        pipe(ro,rd,vec3(0.,-.18+.085*g,0.),vec3(0.,-.15+.085*g,0.),.34+.045*sin(.83*g),2.,h);}
    for(int j=0;j<5;++j){
        float g=float(j),a=-1.85+.68*g;
        vec3 aim=vec3(sin(a),.08+.12*sin(g*2.),-cos(a));
        float r=.081+.074*exp(-sq((g-2.)*.97));
        vec3 base=vec3(0.,.555,0.)+vec3(.54*aim.x,0.,.52*aim.z);
        pipe(ro,rd,base,base+aim*.115,r*1.19,2.,h);
        pipe(ro,rd,base+aim*.112,base+aim*.128,r,.04+3.+step(1.8,g)*step(g,2.2),h);
    }
    for(int j=0;j<3;++j){
        float g=float(j);vec3 a=vec3(-.35+.27*g,.69,.12*cos(g*2.));
        vec3 b=a+vec3(-.048+.043*g,.28+.13*g,.033);
        pipe(ro,rd,a,b,.013+.002*g,2.,h);ellipsoid(ro,rd,b,vec3(.019,.029,.019),2.,h);
    }
    for(int j=0;j<6;++j) {
        float g=float(j);
        vec3 root,elbow,wrist,tip,across;
        legPose(g,t,mode,root,elbow,wrist,tip,across);
        vec3 upper=normalize(elbow-root),lower=normalize(wrist-elbow),digit=normalize(tip-wrist);
        pipe(ro,rd,root,elbow,.066,1.,h);
        pipe(ro,rd,root+.06*upper,mix(root,elbow,.57),.080,2.,h);
        pipe(ro,rd,mix(root,elbow,.50),mix(root,elbow,.66),.083,5.,h);
        pipe(ro,rd,elbow,wrist,.043,2.,h);
        pipe(ro,rd,mix(elbow,wrist,.43),mix(elbow,wrist,.86),.029,6.,h);
        vec3 hoseBow=mix(elbow,wrist,.46)+across*(.09+.022*sin(t*.62+g));
        pipe(ro,rd,elbow+.045*across,hoseBow,.014,1.,h);
        pipe(ro,rd,hoseBow,wrist+.029*across,.012,1.,h);
        bearing(ro,rd,elbow,across,.074,h);
        bearing(ro,rd,wrist,across,.046,h);
        if(g<.5){
            pipe(ro,rd,wrist,mix(wrist,tip,.64),.063,2.,h);
            pipe(ro,rd,mix(wrist,tip,.58),tip,.039,6.,h);
            pipe(ro,rd,tip-.074*digit,tip+.026*digit,.048,5.,h);
            ellipsoid(ro,rd,tip+.040*digit,vec3(.035,.039,.035),7.,h);
        }else{
            pipe(ro,rd,wrist,tip,.028,1.,h);
        }
        pipe(ro,rd,tip-.090*digit,tip-.041*digit,.038,5.,h);
        pipe(ro,rd,tip-.040*digit,tip,.025,7.,h);
        pipe(ro,rd,tip,tip+vec3(0.,-.075,0.)+.050*across,.014,2.,h);
        pipe(ro,rd,tip,tip+vec3(0.,-.066,0.)-.041*across,.012,2.,h);
    }
}
float vapor(vec3 p,vec3 origin,float t,float m,float index) {
    vec3 v=p-origin;if(v.y<0. || v.y>4.7)return 0.;
    float h=v.y, r=.072+h*(.107+.05*m);
    v.x-=.13*h*h+.12*h*sin(t*.56+h*1.21+index);
    v.z+=.105*h*cos(1.3*h+t*.22+index);
    float dist=length(v.xz)/r;if(dist>2.5)return 0.;
    float curl=fb(vec2(v.x*4.+v.z*2.8+.76*sin(h*4.-t),h*2.9-.68*t+index*2.4));
    return exp(-dist*dist*.91)*(.17+.87*curl)*exp(-h/(.85+1.5*m+.31*bass))*(.34+.66*smoothstep(.13,.56,curl));
}
void main(){
    float t=motionClock*.54,m=smoothstep(.0,1.,opposite);
    vec2 uv=(2.*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    vec3 ro=vec3(.24+.31*(width-.5)+.12*sin(t*.13),1.11+.09*m,-5.2);
    vec3 look=vec3(.0,.61,2.4),ff=normalize(look-ro),right=normalize(cross(vec3(0.,1.,0.),ff));
    vec3 rd=normalize(ff+(right*uv.x+cross(ff,right)*uv.y)*(.482-.035*shape));
    vec3 key=normalize(vec3(-.8,.55,-.37));
    // An elliptical patrol gives the figure a readable baseline even when the
    // integrated tempo is slow and all audio bands are quiet.
    float patrol=1.58*t+.35, drift=sin(patrol);
    vec3 origin=vec3(-1.08+.51*m+.83*drift,
                     1.30+.20*m+.19*cos(patrol)+.085*sin(2.43*t)+.15*bass+.10*kick,
                     -.22+.34*cos(patrol));
    float scale=.94+.29*structure,yaw=.27+.50*cos(patrol)+.14*sin(.71*t)+.21*m;
    vec3 local=(ro-origin)/scale,dir=rd;local.xz=turn(yaw)*local.xz;dir.xz=turn(yaw)*dir.xz;
    Hit robot;robot.t=1.e3;robot.n=vec3(0.,1.,0.);robot.mat=0.;
    droid(local,dir,t,m,robot);
    float ice=terrainHit(ro,rd,m),visible=min(ice,robot.t*scale);
    // The active searchlight is bolted to the moving sampler. Its projector and
    // footprint use the same wrist and tip positions that the geometry renderer uses.
    vec3 rootL,elbowL,wristL,tipL,axisL;
    legPose(0.,t,m,rootL,elbowL,wristL,tipL,axisL);
    vec3 nozzle=normalize(tipL-wristL);
    vec3 lampL=tipL+.064*nozzle;
    nozzle.xz=turn(-yaw)*nozzle.xz;lampL.xz=turn(-yaw)*lampL.xz;
    vec3 lamp=origin+lampL*scale;
    vec3 spot=lamp+nozzle*(.83+.37*bass);
    spot.y=min(lamp.y-.12,height(spot.xz,m)+.025);
    vec3 beamDir=normalize(spot-lamp);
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
        col=surfaceTools(col,p,origin,yaw,scale,t,m);
        col=mix(col,horizonLight*(.31-.22*m),smoothstep(5.,53.,ice)*.83);
    }
    if(robot.t*scale<ice){
        vec3 q=local+dir*robot.t,n=robot.n;n.xz=turn(-yaw)*n.xz;
        float diffuse=max(.0,dot(n,key)),spec=pow(max(.0,dot(normalize(key-rd),n)),34.);
        float skyRef=sat(.5+.5*reflect(rd,n).y);
        float wear=grainAt(vec2(q.x+q.z,q.y)*74.);
        vec3 iron=dye(vec3(.205,.238,.258),bodyHue);
        col=iron*((.36+.76*diffuse)*(.69+.31*wear)+.15*skyRef)*(1.-.32*m);
        if(robot.mat>1.5)col=iron*(.30+.86*diffuse+.30*skyRef)*(1.-.27*m);
        col+=vec3(.77,.90,.97)*spec*(.53+.30*hats)+iron*pow(1.-max(0.,dot(-rd,n)),3.)*.42;
        if(robot.mat<2.5 && q.y>.38 && q.y<.82){
            float a=atan(q.x,q.z+.000001)/6.2831853+.5;
            vec2 panel=vec2(a*15.,(q.y-.40)*8.);vec2 f=fract(panel);
            float seam=min(min(f.x,1.-f.x),min(f.y,1.-f.y));
            float gapWidth=.036+.015*grainAt(q.xz*28.);
            col*=mix(.50,.91+.14*hash21(floor(panel)),smoothstep(.008,gapWidth,seam));
            float rivet=length((f-vec2(.18,.28))*vec2(1.,.78));
            col+=vec3(.12,.14,.14)*(1.-smoothstep(.024,.066,rivet))*(.31+.69*diffuse);
        }
        if(robot.mat>4.5 && robot.mat<5.5)
            col=dye(vec3(.49,.32,.17),bodyHue)*(.39+.77*diffuse)+vec3(.62,.48,.27)*spec;
        if(robot.mat>5.5 && robot.mat<6.5)
            col=iron*1.72*(.26+.88*skyRef)+vec3(.87,.94,.96)*spec;
        if(robot.mat>6.5)
            col=dye(vec3(.26,.67,.73),accentHue)*(.56+.42*kick);
        if(robot.mat>2.5 && robot.mat<4.5){
            col=dye(vec3(.019,.035,.041),bodyHue)+vec3(.19,.56,.67)*spec;
            if(robot.mat>3.5)col+=dye(vec3(.58,.055,.015),accentHue)*(.77+.48*kick);
        }
    }
    // Integrate participating ice grains over short regions around separate vents.
    vec3 snowScatter=dye(mix(vec3(.55,.77,.92),vec3(.89,.38,.16),m*.77),accentHue);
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
                float density=vapor(point,vent,t,m,j)*stepSize*(.39+.72*m+.38*kick);
                vec3 ray=point-lamp;float line=dot(ray,beamDir);
                float lit=step(.0,line)*exp(-sq(length(ray-beamDir*line)/(.03+.11*max(.0,line))));
                vec3 glow=mix(snowScatter,dye(vec3(.92,.65,.16),accentHue),instrumentMix);
                scatter+=trans*density*(glow*(.41+.71*lit)+horizonLight*.21);
                trans*=exp(-density);
            }
        }
    }
    col=col*trans+scatter;
    float beamCore=exp(-sq(off/(.018+.071*max(0.,adj))))*beamSeen*exp(-max(0.,adj)*.64);
    col+=dye(vec3(.64,.89,1.),accentHue)*beamCore*(.25+.36*m+.27*kick);
    float grain=hash21(orchardLensPixel().xy);
    col*=.985+.021*grain+.035*energy;
    gl_FragColor=vec4(pow(max(col,vec3(0.)),vec3(.83)),1.);
}
