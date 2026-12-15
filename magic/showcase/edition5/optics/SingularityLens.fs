/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "An asymmetric accretion disk gives way to the four stretched images of a distant spiral around a foreground lens.",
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

vec3 firmament(vec2 p){
    vec2 cells=p*132.;float n=hash(floor(cells));float star=ink((length(fract(cells)-.5)-(.052+.18*n))/132.)*smoothstep(.965,.992,n);
    float dust=field(p*vec2(4.,8.)+3.);vec3 sky=mix(vec3(.006,.009,.024),vec3(.070,.058,.094),dust*dust);
    return sky+star*mix(vec3(.44,.67,.88),vec3(.98,.82,.61),hash(floor(cells)+8.));
}
vec3 spiral(vec2 beta,float phase){
    vec2 q=spin(-.61)*beta;q.y*=1.53;
    float r=length(q),a=atan(q.y,q.x);
    float k=cos(2.*a-17.*sqrt(r+.0004)+phase);
    float arms=pow(max(0.,.5+.5*k),3.)*exp(-r*32.);
    float knots=grain(q*240.);
    float disk=exp(-r*40.);
    vec3 blue=dye(vec3(.29,.68,1.0),accentHue);
    return blue*(1.18*arms*(.43+.85*knots)+.31*disk)+vec3(1.,.91,.68)*exp(-r*137.)*.93;
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=motionClock,o=smoothstep(.035,.964,opposite);
    vec2 center=mix(vec2(.065,-.005),vec2(-.16,.069),o)+vec2(.019*sin(.10*t),.008*cos(.14*t));
    vec2 q=spin(.24+.24*o+.69*(shape-.5))*(p-center);float b=.18+.047*structure+.009*bass;
    float r=max(.0009,length(q)),a=atan(q.y,q.x);
    float shear=.045+.27*o+.012*(width-.5)+.10*(shape-.5);
    vec2 beta=q-b*b*q/(r*r+.00018)-shear*vec2(q.x,-q.y);
    vec2 source=vec2(.012+.010*sin(t*.18)+.006*kick,.005+.009*cos(.17*t));
    vec3 c=firmament(beta+center)*(.64+.34*smoothstep(b*.8,b*1.35,r));
    float host=exp(-length(q*vec2(.88,1.37))*12.);
    c+=dye(vec3(.94,.66,.43),bodyHue)*o*(host*.59+pow(host,4.)*.58);
    c+=spiral((beta-source)*1.15,.20*t)*o*(1.37+.44*energy);
    float hole=b*(.84-.25*o),horizon=ink(r-hole);
    float dark=horizon*(1.-o);c=mix(c,vec3(.004,.004,.009),dark);
    float radius=r/hole;float orbit=.023*sin(3.*a+.22*t)+.007*sin(11.*a-.17*t);
    float ann=radius-(1.066+orbit*.27);
    float upper=smoothstep(-.48,.63,q.y/r);
    float lobe=1.+.50*cos(a-.56);
    float nearSide=abs(q.y+.041+.13*q.x+.033*sin(q.x*4.8+.08*t));
    float gravWidth=.022+.038*exp(-abs(q.x)*3.)+.008*bass;
    float gas=exp(-nearSide/max(.006,gravWidth))*exp(-abs(q.x)*2.33);
    vec2 rot=vec2(a*.88-.097*t,r*23.);
    float clouds=field(rot*vec2(2.,.87));float fire=.54+.65*clouds;
    float eddy=field(vec2(q.x*14.-.21*t,nearSide*58.+field(vec2(q.x*3.,0.))*2.));
    gas*=.76+.53*eddy;
    gas+=.34*exp(-abs(nearSide-.042-.018*eddy)*56.)*exp(-abs(q.x+.13)*4.8)*eddy;

    float arcs=exp(-abs(ann)*7.1)*(.19+.88*upper)+.89*exp(-abs(ann+.018)*73.);
    float strips=.5+.5*cos(nearSide*580.+14.*field(vec2(q.x*12.-.22*t,q.y*25.))+.36*t);
    float aa=1.-smoothstep(.3,2.1,fwidth(nearSide*580.));
    float rho=gas*(.88+.51*fire+.29*strips*aa*(.32+.68*detail));
    float cutoff=1.-smoothstep(.33+.55*(1.-o),.59+.66*(1.-o),abs(q.x));
    float diskOpen=1.-smoothstep(.22+.57*clamp(abs(q.x)*1.5,0.,1.),1.,o);
    vec3 outer=dye(vec3(1.14,.39,.12),bodyHue),white=dye(vec3(1.18,.91,.65),accentHue);
    vec3 ember=mix(outer,white,smoothstep(.3,1.15,rho+arcs*.56));
    c+=ember*(arcs*(1.-o)*(.46+.64*clouds)*lobe+rho*cutoff*diskOpen*(1.09+.22*kick));
    float photon=exp(-abs(radius-.985)*140.)*(.30+.70*upper);
    c+=white*photon*(1.-o)*(.47+.29*hats);
    // Weak background lenses remain separate objects at wide scale.
    for(int i=0;i<6;i++){
        float j=float(i);vec2 xy=vec2(hash(vec2(j,12.))-.5,hash(vec2(j,17.))-.5)*vec2(1.76,.92);
        vec2 v=spin(j*1.84)*(p-xy);float g=exp(-length(v*vec2(1.,2.8))*(84.+j*6.));
        c+=vec3(.60,.48,.40)*g*(.27+.45*o);
    }
    c+=vec3(.120,.118,.178)*o*snare*exp(-length((q-source)*vec2(1.,1.4))*19.);
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
