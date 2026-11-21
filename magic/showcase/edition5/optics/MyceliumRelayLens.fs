/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Ghost Veins and Ember Shelves. Three depths of joined rhizomorphs carry finite excitation waves into attached, translucent gilled tissue.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "IMPORTED": {
  "hyphalBed": {
   "PATH": "MyceliumRelay-MyceliumHyphae.png"
  }
 },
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


mat2 rot(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }

float sq(float x) { return x*x; }

float sat(float x) { return clamp(x,0.0,1.0); }

float hash(vec2 cell) {
    vec3 p=fract(vec3(cell.x,cell.y,cell.x)*vec3(0.1031,0.11369,0.13787));
    p+=dot(p,p.yzx+19.19);
    return fract((p.x+p.y)*p.z);
}

float noiseField(vec2 p) {
    vec2 id=floor(p),uv=fract(p);
    uv=uv*uv*(3.0-2.0*uv);
    return mix(mix(hash(id),hash(id+vec2(1.0,0.0)),uv.x),
               mix(hash(id+vec2(0.0,1.0)),hash(id+vec2(1.0,1.0)),uv.x),uv.y);
}

float cloud(vec2 p) {
    return 0.54*noiseField(p)+0.29*noiseField(rot(0.68)*p*2.27+3.7)
         +0.17*noiseField(rot(-0.43)*p*5.07-8.3);
}

vec3 paint(float h,float s,float v) {
    vec3 c=clamp(abs(fract(h+vec3(0.0,0.666667,0.333333))*6.0-3.0)-1.0,0.0,1.0);
    return v*mix(vec3(1.0),c,s);
}

float inside(float d,float px) { return 1.0-smoothstep(-px,px,d); }

vec2 frame() { return (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y; }

vec4 finish(vec3 col) {
    return vec4(clamp(pow(max(vec3(0.0),col),vec3(0.85)),0.0,1.0),1.0);
}

// Registration shared with the archive optics: stage is a screen coordinate
// spanning -1 to +1 vertically, and the front root is at (.20,-.46).
vec2 myceliumPlane(vec2 stage,float layer,float t,float m){
    vec2 sway=vec2(.082*sin(.20*t)+.031*(width-.5),.035*cos(.24*t));
    float z=.18+.41*layer;
    return rot(-.092+.15*m+.015*z*sin(.14*t))*(stage+sway*z)*(1.08-.056*layer);
}
vec2 fanLocal(vec2 material,float m,float index,float t){
    float fold=.024*bass+.015*kick;
    vec2 q=material-vec2(.20,-.46);
    float yaw=index<.5?-.23:.82;
    q=rot(yaw+.055*sin(.31*t+index)+fold)*q;
    float reach=(index<.5?1.:.57)*(.43+.65*m)*(1.+.11*(shape-.5));
    return vec2((q.x-.31*q.y-.077*q.y*q.y)/(1.16*reach),q.y/(.83*reach));
}
vec4 fanSheet(vec2 q,float index,float t){
    float r=length(q),a=atan(q.x,q.y+.0001),ridge=sin(16.*a+2.4*r+.39*sin(5.*a+index));
    float rim=.98+.13*cos(3.1*a+index+1.1)+.048*cos(11.*a+index)+.034*ridge;
    float edge=max(r-rim,(abs(a+.095*sin(3.*r+index))-(1.19+.12*sin(r*4.4+index)))*r);
    float angular=.20+1.27*smoothstep(.11,.54,r);
    return vec4(r,a,edge,angular);
}
float excitation(float path,float t,float id){
    float travel=mod(.32*t+.59*id,4.85);
    float target=min(abs(travel-path),abs(travel+4.85-path));
    float front=exp(-sq(target/(.086+.046*snare)));
    float tail=mod(travel-path+4.85,4.85);
    return front+.26*exp(-tail/.30);
}
vec4 hypha(vec2 q,float layer,float blur){
    vec2 uv=q/vec2(4.9,2.96)+.5;
    vec2 pixel=vec2(1./1360.,1./820.);
    uv=clamp(uv,pixel*3.,1.-pixel*3.);
    vec2 st=vec2((layer+uv.x)/3.,uv.y);
    vec2 off=pixel*vec2(.333333,1.)*blur;
    vec4 raw=IMG_NORM_PIXEL(hyphalBed,st);
    if(blur>.04){
        vec4 u=IMG_NORM_PIXEL(hyphalBed,st+off),v=IMG_NORM_PIXEL(hyphalBed,st-off);
        // Path distance is carried by material, never averaged with empty wood.
        float path=(raw.b*raw.r*2.+u.b*u.r+v.b*v.r)/max(.0001,2.*raw.r+u.r+v.r);
        raw=(2.*raw+u+v)*.25; raw.b=path;
    }
    return raw;
}
vec3 fruit(vec3 behind,vec2 material,float m,float index,float t,vec3 ivory,vec3 amber,float px){
    vec2 q=fanLocal(material,m,index,t);
    vec4 f=fanSheet(q,index,t);
    float r=f.x,a=f.y,d=f.z;
    if(d>.18 || r<.022) return behind;
    vec4 shadow=fanSheet(q-vec2(.027,-.048),index,t);
    vec3 col=behind*(1.-.43*(1.-smoothstep(.008,.12,shadow.z)));
    float cover=inside(d,px*1.5);
    if(cover<.001) return col;
    float splay=a+.065*sin(2.7*r+4.2*a)+.033*cos(6.3*r-3.*a);
    float rootBranch=splay*(7.2+index*1.12);
    float nearest=floor(rootBranch+.5),delta=abs(fract(rootBranch+.5)-.5);
    float division=.255*smoothstep(.21+.065*sin(nearest),.84,r);
    float sub=.110*smoothstep(.56+.05*cos(nearest),1.,r);
    float dist=abs(abs(delta-division)-sub);
    float lane=exp(-sq(dist/(.035+.024*(1.-min(1.,r)))));
    float broad=cos(splay*23.+3.*r+index);
    vec3 N=normalize(vec3(-.51*splay-.22*sin(splay*23.+3.*r),
                          .21+.72*r-.42*broad,1.0));
    vec3 lamp=normalize(vec3(-.60,.74,.48));
    float key=max(0.,dot(N,lamp));
    float optical=.27+.58*lane+.40*pow(1.-sat(r),1.7);
    float trans=exp(-optical*(1.25+.77*m));
    float bright=.20+.88*key+.16*broad+.10*cloud(q*17.+8.*r);
    vec3 skin=mix(ivory,amber,.11+.59*m)*bright;
    skin+=ivory*(.13+.18*lane)*pow(key,8.);
    float arc=r*(1.47+.16*index)+.23*abs(a)*r;
    float pumping=excitation(arc,t,0.);
    skin+=mix(ivory,amber,.58)*(lane*.98+.20)*pumping*(.23+.75*energy);
    float edges=exp(-sq((d+.016)/.019));
    float undercut=exp(-sq((d+.063+.018*sin(4.*a))/.021));
    skin*=1.-.38*undercut;
    col=mix(col,skin*(1.-trans)+behind*trans+ivory*edges*(.30+.23*key+.09*hats),cover);
    return col;
}
void main(){
    vec2 p=frame();float t=motionClock*.77,m=smoothstep(.015,.98,opposite),px=2./RENDERSIZE.y;
    vec2 barkP=myceliumPlane(p,0.,t,m);
    float wood=cloud(barkP*vec2(1.65,5.7)+vec2(0.,1.74));
    float bark=noiseField(barkP*vec2(4.90,41.)+4.6*wood);
    vec3 jade=paint(.415+bodyHue,.48,.70), peat=paint(.084+bodyHue,.55,.34);
    vec3 ivory=mix(paint(.135+accentHue,.24,.95),vec3(.82,.88,.83),.22);
    vec3 amber=paint(.061+accentHue,.73,.99);
    vec3 signal=mix(paint(.446+accentHue,.73,1.1),amber,m);
    vec3 col=mix(peat*.075,jade*.135,wood)*(.59+.52*bark);
    for(int i=0;i<3;++i){
        float layer=float(i);vec2 q=myceliumPlane(p,layer,t,m);
        vec4 bed=hypha(q,layer,(2.-layer)*(.45+.23*(1.-detail)));
        float op=.40+.27*layer;
        float pulse=excitation(8.*bed.b,t,2.-layer);
        col*=1.-(.15+.13*layer)*bed.a*op;
        vec3 dye=mix(jade,ivory,.26+.24*layer);
        vec3 filament=dye*(.10+.72*bed.g)*(.74+.2*wood);
        filament+=signal*pulse*(.19+.66*energy+.25*kick)*(.27+.73*bed.g);
        col=mix(col,filament,op*bed.r);
        col+=signal*.091*pulse*bed.r*(.43+.41*hats);
    }
    vec2 mat=myceliumPlane(p,2.,t,m);
    col=fruit(col,mat,m,1.,t,ivory,amber,px);
    col=fruit(col,mat,m,0.,t,ivory,amber,px);
    gl_FragColor=finish(col);
}
