/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Four thin-film membranes sail in hard sunlight before folding into a docked asymmetric kite.",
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


// World coordinates use a frame one unit high. Derivatives keep carved lines
// and hard edges measurable at both preview and stage resolution.
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+31.32);return fract((q.x+q.y)*q.z);}
float grain(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float field(vec2 p){return .54*grain(p)+.27*grain(vec2(p.y,-p.x)*2.07+17.)+.13*grain(p*4.24-9.)+.06*grain(vec2(-p.y,p.x)*8.37);}
float ink(float d){float a=max(.72/RENDERSIZE.y,.62*fwidth(d));return 1.-smoothstep(-a,a,d);}
float line(float d,float r){return ink(abs(d)-r);}
float rect(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float seg(vec2 p,vec2 a,vec2 b){vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/max(.000001,dot(d,d)),0.,1.));}
mat2 spin(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec3 dye(vec3 c,float h){vec3 k=vec3(.57735);float a=6.283185*h;return max(vec3(0),c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)));}

struct SailHit{float t;vec3 n;vec2 uv;float part;};
void triangle(vec3 ro,vec3 rd,vec3 a,vec3 b,vec3 c,vec2 ua,vec2 ub,vec2 uc,float part,inout SailHit hit){
    vec3 e=b-a,f=c-a,v=cross(rd,f);float det=dot(e,v);
    if(abs(det)<.00001)return;
    vec3 delta=ro-a;float u=dot(delta,v)/det;
    if(u<0.||u>1.)return;
    vec3 w=cross(delta,e);float v2=dot(rd,w)/det;float d=dot(f,w)/det;
    if(v2<0.||u+v2>1.||d<.01||d>=hit.t)return;
    hit.t=d;hit.n=normalize(cross(e,f))*sign(det);hit.uv=ua*(1.-u-v2)+ub*u+uc*v2;hit.part=part;
}
void rod(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float kind,inout SailHit hit){
    vec3 axis=b-a,w=ro-a;float len2=dot(axis,axis),k=dot(rd,axis);
    float u=clamp((dot(w,axis)-dot(rd,w)*k)/max(.0001,len2-k*k),0.,1.);
    vec3 center=a+axis*u;float d=dot(center-ro,rd);
    vec3 diff=ro+rd*d-center;float h=radius*radius-dot(diff,diff);
    if(h<0.)return;d-=sqrt(h);if(d<.01||d>hit.t)return;
    hit.t=d;hit.n=normalize(ro+rd*d-center);hit.uv=vec2(u,0);hit.part=kind;
}
vec3 tip(int i,float o,float t){
    float k=float(i),a=1.570796*k+.16;
    vec2 v=vec2(cos(a),sin(a))*vec2(1.65,1.11);
    float bend=o*(.55+.33*sin(k*2.1+.2));float fold=.18+2.16*bend;
    v.x*=mix(1.,.49,o);v.y*=mix(1.,.89,o);
    vec3 q=vec3(v.x,v.y*cos(fold*.58),sin(fold)*(.21+.48*abs(v.y))+.08*sin(k*1.73));
    q.z+=.046*sin(t*.43+k)*(.6+.6*bass)+.023*snare*sin(k*1.95);
    // A stopped, rigid hinge defines each deployed spar and its cradled pose.
    // At the dock the two side tips sweep aft beside the load-bearing keel.
    vec3 stop=vec3(.99,-.39,.54);
    if(i==1)stop=vec3(-.13,1.03,.24);
    if(i==2)stop=vec3(-.91,-.46,.70);
    if(i==3)stop=vec3(.10,-.96,-.12);
    q=mix(q,stop+vec3(0,0,.019*sin(.29*t+k)*(.4+.6*bass)),smoothstep(.48,1.,o));
    q.xy=spin(-.20+.47*o+.043*sin(t*.14))*q.xy;
    return q;
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=motionClock,o=smoothstep(.04,.96,opposite);
    vec3 ro=vec3(.57+.90*o+.13*sin(t*.16),.34-.55*o,3.08-.26*o);
    vec3 aim=vec3(.13-.50*o,.07-.11*o,.08),f=normalize(aim-ro),right=normalize(cross(f,vec3(0,1,0))),up=cross(right,f);
    vec3 rd=normalize(f*1.33+right*p.x+up*p.y);
    vec3 sun=normalize(vec3(-.46,.36,.81));SailHit h;h.t=99.;h.part=-1.;h.uv=vec2(0);h.n=vec3(0);
    for(int i=0;i<4;i++){
        int j=i+1;if(j==4)j=0;float k=float(i);
        vec3 A=tip(i,o,t),B=tip(j,o,t);
        vec3 hub=.021*(A+B),left=A*.991+B*.004,rightP=B*.991+A*.004;
        vec3 mid=(A+B)*(.43+.051*structure);
        mid.z+=.105+.13*sin(k*1.74+.39*t)*(.34+.67*bass)+.07*kick*(.5+.5*sin(k));
        mid.z+=o*(.25+.38*sin(k*2.3));vec2 uv0=vec2(.019),uA=vec2(1.,.015),uB=vec2(.014,1.),uM=vec2(.446);
        triangle(ro,rd,hub,left,mid,uv0,uA,uM,k,h);
        triangle(ro,rd,hub,mid,rightP,uv0,uM,uB,k,h);
        vec3 rim=(A+B)*(.46+.035*shape)+vec3(0,0,.021);
        triangle(ro,rd,left,rim,mid,uA,vec2(.5),uM,k,h);
        triangle(ro,rd,mid,rim,rightP,uM,vec2(.5),uB,k,h);
        rod(ro,rd,vec3(0,0,.025),A,.012+.007*o,7.,h);
        rod(ro,rd, A-vec3(.012,0,0),A+vec3(.012,0,0),.020+.008*o,9.,h);
        rod(ro,rd, rim-vec3(.009,0,0),rim+vec3(.009,0,0),.013,8.,h);
        rod(ro,rd,A,rim,.0055,8.,h);rod(ro,rd,rim,B,.0055,8.,h);
    }
    rod(ro,rd,vec3(0,0,-.095),vec3(.018,.014,.17),.078,9.,h);
    if(o>.05){
        vec3 hub=vec3(0,0,.16),elbow=vec3(.35,-.54,.22),foot=vec3(1.67,-.78,.13);
        rod(ro,rd,hub-vec3(.06,0,0),hub+vec3(.06,0,0),.080*o,11.,h);
        rod(ro,rd,elbow-vec3(.05,0,0),elbow+vec3(.05,0,0),.065*o,11.,h);
        rod(ro,rd,hub,vec3(.15,-.18,.24),.044*o,11.,h);
        rod(ro,rd,hub,elbow,.030*o,10.,h);rod(ro,rd,elbow,foot,.040*o,10.,h);
        rod(ro,rd,elbow+vec3(.021,.07,-.17),foot+vec3(.02,.19,-.17),.020*o,8.,h);
        for(int i=0;i<6;i++){float k=float(i);vec3 a=mix(elbow,foot,k/6.),b=mix(elbow,foot,(k+1.)/6.);
            rod(ro,rd,a,b+vec3(.02,.19,-.17),.010*o,8.,h);}
    }
    vec3 c=mix(vec3(.010,.020,.044),vec3(.085,.066,.096),.35+.38*p.y);
    vec2 star=p*189.;float st=hash(floor(star));c+=vec3(.61,.67,.75)*step(.985,st)*ink((length(fract(star)-.5)-.1)/189.);
    vec2 disc=p-vec2(-.55,.18+.046*o);float d=length(disc);
    c+=vec3(1.,.82,.52)*(.83*ink(d-.074)+.12*exp(-max(0.,d-.074)*14.));
    float limb=.70-length((p-vec2(.34,-.87))*vec2(.79,1.));
    vec3 planet=mix(vec3(.064,.090,.15),vec3(.24,.32,.35),field(p*vec2(9,32)));
    c=mix(c,planet,ink(-limb)*(.32+.65*o));c+=vec3(.26,.38,.48)*exp(-abs(limb)*101.)*(.5+.5*o);
    // Dry-dock gantries sit behind the folding vehicle.
    vec2 dock=spin(-.21)*p;
    float beamDist=min(abs(dock.y+.26),abs(dock.y+.38));float post=abs(fract(dock.x*4.8)-.5)/4.8;
    float lattice=min(beamDist-.007,max(abs(dock.y+.32)-.059,post-.004));
    float zig=abs(dock.y+.32-(abs(fract(dock.x*5.)-.5)-.25)*.22);
    c=mix(c,vec3(.17,.19,.22),ink(min(lattice,zig-.003))*o);
    if(h.part>=0.){
        float nd=max(.0,dot(h.n,sun)),edge=pow(1.-max(.0,dot(h.n,-rd)),2.);
        if(h.part<4.5){
            vec2 uv=h.uv;float seed=h.part;
            float crease=abs(fract((uv.x-uv.y)*7.+.2*sin(uv.y*8.))-.5);
            vec2 panels=abs(fract(uv*vec2(9.,13.))-.5);
            float seams=smoothstep(.465,.50,max(panels.x,panels.y));
            float weave=field(uv*vec2(9.,25.)+seed*4.);
            vec3 n=normalize(h.n+vec3(.07*sin(uv.x*40.+weave*5.),.08*sin(uv.y*33.+seed),0.)*(.4+.57*detail));
            float spec=pow(max(0.,dot(reflect(-sun,n),-rd)),13.);
            float iridescence=.5+.5*sin(dot(n,-rd)*8.+seed*.67+weave*2.+.24*t);
            vec3 gold=mix(vec3(.37,.15,.065),vec3(.96,.71,.37),.27+.53*nd+.22*weave);
            vec3 back=mix(vec3(.18,.20,.34),vec3(.68,.64,.65),.25+.57*iridescence);
            c=dye(mix(gold,back,.11+.19*o+.39*o*step(1.5,seed)+.06*step(2.,seed)),bodyHue)*(.83+.19*weave-.27*seams);
            float wrinkle=.5+.5*sin(uv.x*22.-uv.y*13.+4.*weave+.35*sin(37.*uv.y));
            c*=.85+.24*wrinkle;
            c+=dye(vec3(.84,.82,.69),accentHue)*(.73*spec+.14*exp(-crease*17.)+.19*edge);
            c+=vec3(.095,.066,.035)*smoothstep(.78,.95,weave)*(.36+.64*hats);
        }else{c=dye(mix(vec3(.045,.055,.074),vec3(.61,.63,.66),nd),accentHue);
            if(h.part>8.5)c*=.61+.36*step(.52,fract(h.uv.x*8.));
            if(h.part>9.5)c=mix(c,dye(vec3(.82,.43,.13),accentHue),.40+.33*nd);
            if(h.part>10.5)c+=vec3(.53,.28,.076)*step(.73,fract(h.uv.x*6.));}
    }
    c*=.94+.05*energy+.02*width;gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
