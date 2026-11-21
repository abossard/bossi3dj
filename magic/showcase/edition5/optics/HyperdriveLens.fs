/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A jump through a worn cockpit canopy crystallizes into an optical star archive.",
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

vec3 tracks(vec2 p,float t,float jump){
    vec3 c=vec3(.010,.018,.039);
    vec2 van=vec2(-.15+.07*sin(t*.12),.055+.026*(width-.5));vec2 xy=p-van;
    for(int j=0;j<5;j++){
        float n=float(j),z=fract(.184*n-.080*t),depth=.19+z;
        float scale=(8.+n*1.72)*depth;
        vec2 u=xy*scale+vec2(7.27*n,3.92*n);
        vec2 id=floor(u),tile=fract(u)-.5;
        vec2 star=(vec2(hash(id+n),hash(id.yx+n+3.))-.5)*.64;
        float mass=hash(id*.89+n);vec2 ray=normalize(xy+.0001);
        float len=(.095+.31*mass)*jump*(.35+.64*length(xy));
        float d=seg(tile,star-ray*len,star+.12*ray*len)/scale;
        float w=(.0007+.0017*mass)*(1.5-.60*z);
        float gate=smoothstep(0.,.11,z)*(1.-smoothstep(.82,1.,z));
        vec3 color=mix(vec3(.37,.67,.95),vec3(1.,.85,.61),step(.73,mass));
        c+=color*gate*(.30+.73*mass)*ink(d-w);
        c+=color*.055*gate*exp(-d*135.);
    }
    return c;
}
void crystal(inout vec3 c,vec2 p,vec2 base,vec2 tip,float radius,float seed,float o){
    vec2 tangent=tip-base;float len=length(tangent);tangent/=len;
    vec2 local=p-base;float h=dot(local,tangent)/len,x=dot(local,vec2(-tangent.y,tangent.x))/radius;
    float breadth=max(.0,min(1.,min((h+.05)*4.2,(1.-h)*3.6)));
    float d=max(abs(x)-breadth,max(-h,h-1.))*radius;
    // Only the uniform growth value can skip derivative-based star and edge masking.
    if(o<.001)return;
    float ridge=.06+.23*h+.07*sin(seed);
    float face=step(ridge,x);vec2 bent=p+vec2((face-.5)*.094,.055*sin(x+h));
    float facets=field(vec2(bent.x*8.+seed,bent.y*3.2));
    vec3 inner=mix(vec3(.077,.18,.28),vec3(.53,.78,.87),.18+.42*facets+.24*face);
    float inclusion=sin(66.*h+9.*x+6.*facets);
    inner+=vec3(.045,.052,.055)*inclusion*(.24+.76*detail);
    inner+=tracks(bent,.055*motionClock+seed,.16)*(.32+.30*face);
    float facetEdge=abs(x-ridge)*radius;
    inner+=vec3(.43,.57,.62)*line(facetEdge,.0027+.001*hats)+vec3(.21,.26,.30)*line(d,.0035);
    inner+=vec3(.45,.29,.18)*line(h-.83-.11*x,.011)*step(.05,x);
    c=mix(c,dye(inner,accentHue),ink(d)*o*step(d,.004));
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=motionClock,o=opposite;
    vec2 v=p+vec2(.022*sin(.26*t),.015*sin(.31*t));p.x+=.23*(shape-.5)*(.57+abs(p.y));
    float jump=(.74+1.25*structure+.65*bass)*(1.-.7*o);
    vec3 c=dye(tracks(v,t,jump),bodyHue);
    float hull=abs(p.x+.045*p.y)-(.68+.29*p.y);
    float canopy=abs(p.y-.008*sin(p.x*5.))-.44;
    float wing=min(seg(p,vec2(-.70,-.42),vec2(-.38,.35)),seg(p,vec2(.68,-.44),vec2(.45,.31)));
    float a=atan(p.y+.23,p.x);float beam=min(wing-.017,abs(length((p-vec2(0,-.23))*vec2(.90,1.))- .613)-.015);
    float outer=min(min(-hull,-canopy),beam);
    vec3 metal=mix(vec3(.052,.058,.066),vec3(.28,.26,.24),field(p*vec2(42.,10.)));
    metal+=vec3(.34,.35,.34)*line(outer+.003,.0024);
    c=mix(c,metal,ink(outer));
    float console=-.345-.042*cos(p.x*5.)+.022*sin(p.x*11.)-p.y;
    vec3 deck=mix(vec3(.035,.039,.044),vec3(.11,.095,.079),field(p*36.));
    vec2 dash=vec2(p.x*6.8,p.y*15.);vec2 d=fract(dash)-.5;
    float face=ink(rect(d,vec2(.40,.32)));
    float lamp=ink(rect(d,vec2(.24,.06)))*step(.38,hash(floor(dash)));
    deck+=vec3(.11,.092,.079)*face+vec3(.91,.39,.115)*lamp*(.48+.36*snare);
    c=mix(c,deck,ink(-console));
    float front=.88-1.7*o+.10*field(v*6.)+.09*v.y;
    float frost=smoothstep(front-.07,front+.055,p.x);
    c=mix(c,dye(vec3(.038,.068,.126)+vec3(.11,.15,.23)*field(v*vec2(5,10)),bodyHue),.74*frost);
    for(int i=0;i<9;i++){
        float k=float(i),r=hash(vec2(k,3)),u=hash(vec2(k,9));float grow=smoothstep(.04+.035*r,.79+.18*r,o);
        vec2 base=vec2(-.89+.23*k,-.55-.03*u);
        vec2 top=base+vec2(-.43+.63*r,.35+.59*u)*(.82+.31*structure);
        top.x+=.018*sin(t*.22+k)+.022*kick;
        crystal(c,p,base,mix(base+vec2(0,.016),top,grow),.075+.095*r,k,grow);
    }
    float iceLine=line(p.x-front,.0015)*smoothstep(.05,.45,o)*(1.-smoothstep(.80,.99,o));
    c+=vec3(.42,.70,.82)*iceLine*(.5+.5*energy);
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
