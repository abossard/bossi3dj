/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Raking light crosses jacquard velvet curtains which split to expose a phosphor radar under curved glass.",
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


// Stage coordinates have a two-unit vertical aperture. Width follows the projector.
const float PI = 3.14159265;
const float TAU = 6.28318531;
float sat(float x) { return clamp(x,0.0,1.0); }
float sq(float x) { return x*x; }
mat2 turn(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
float hash(vec2 p) { vec3 h=fract(vec3(p.x,p.y,p.x)*vec3(.1031,.11369,.13787)); h+=dot(h,h.yzx+19.19); return fract((h.x+h.y)*h.z); }
float lattice(vec2 p) {
    vec2 i=floor(p),f=fract(p); f=f*f*(3.0-2.0*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);
}
float weather(vec2 p) {
    mat2 r=mat2(1.58,1.24,-1.24,1.58);
    float n=.56*lattice(p); p=r*p+8.37;
    n+=.27*lattice(p); p=r*p-4.28;
    return n+.13*lattice(p)+.04*lattice(r*p+7.91);
}
vec3 dye(vec3 rgb,float wheel) {
    vec3 axis=vec3(.57735027);
    float a=TAU*wheel;
    return max(vec3(0),rgb*cos(a)+cross(axis,rgb)*sin(a)+axis*dot(axis,rgb)*(1.0-cos(a)));
}
vec3 film(vec3 light) {
    light=max(light,vec3(0)); return pow(light/(vec3(.72)+light),vec3(.80));
}

// A pair of stage curtains slide on rails. The pile, embroidered vines, selvedge
// and scallops move together. Raking light changes sign at the crest of a fold.
float curtainHeight(vec2 q,float side,float t) {
    float v=q.x*(4.3+3.2*structure)+.64*q.y+.52*sin(q.y*2.08+t*.19+q.x*1.4)+side*.27*shape;
    return .57*cos(v)+.235*cos(1.90*v+.69*q.y)+.14*sin(3.03*v+q.y*.55)+.15*cos(q.y*2.7-q.x);
}
vec3 velvet(vec2 q,float side,float edge,float t,float f) {
    float H=curtainHeight(q,side,t);
    float nx=(curtainHeight(q+vec2(.005,0),side,t)-curtainHeight(q-vec2(.005,0),side,t))*15.;
    float ny=(curtainHeight(q+vec2(0,.005),side,t)-curtainHeight(q-vec2(0,.005),side,t))*15.;
    vec3 N=normalize(vec3(-nx,-ny,1.));
    vec3 oxblood=dye(vec3(.44,.021,.085),bodyHue),peacock=dye(vec3(.071,.31,.29),accentHue);
    float glancing=.5+.5*dot(N,normalize(vec3(-.79,.39,.18)));
    float scatter=pow(glancing,2.4);
    float shield=1.-.48*sat((curtainHeight(q+vec2(-.20,.05),side,t)-H)*1.50);
    vec2 uv=vec2(q.x+.11*H,q.y+.062*H);
    float pile=lattice(uv*vec2(153.,375.));
    float fiber=.5+.5*sin(uv.x*590.+4.*sin(uv.y*192.)+15.*pile);
    vec2 weave=turn(-.31)*uv*vec2(4.6,3.9);
    vec2 tile=fract(weave+.5)-.5;
    float trace=abs(abs(tile.x+.113*sin(7.1*tile.y))-.22*cos(3.0*tile.y));
    float vine=exp(-sq(trace/.039));
    vec2 petals=(tile-vec2(.10,.04))*vec2(1.25,.8);
    float stitched=exp(-sq((length(petals)-(.12+.04*cos(3.*atan(petals.y,petals.x+.0001))))/.024));
    float gold=vine*.52+stitched*.56;
    vec3 silk=mix(oxblood,peacock,.12+.34*smoothstep(.08,.77,H))*(.13+1.13*scatter)*shield;
    silk+=mix(oxblood,vec3(.84,.51,.49),.41)*pow(glancing,6.)*(.26+.68*fiber);
    silk+=dye(vec3(.50,.255,.106),accentHue)*gold*(.09+.40*scatter)*(.47+.56*detail);
    silk*=.80+.21*pile+.09*fiber;
    float seam=exp(-sq((edge-.057)/.016))+.53*exp(-sq((edge-.097)/.009));
    silk+=dye(vec3(.62,.36,.14),bodyHue)*seam*(.30+.74*scatter);
    silk+=peacock*exp(-edge/.34)*f*(.14+.21*energy);
    return silk;
}
vec3 scope(vec2 p,float f,float t) {
    // Elliptical glass & casing are mounted at a slight angle to the audience.
    vec2 x=turn(.11+.03*sin(t*.11))*(p-vec2(.12+.07*width,-.035));
    vec2 q=x/vec2(.94,.79); float r=length(q),a=atan(q.y,q.x+.00001);
    vec3 brass=dye(vec3(.49,.32,.18),bodyHue), phosphor=dye(vec3(.28,1.30,.64),accentHue);
    float brush=lattice(p*vec2(14.,129.));
    vec3 col=vec3(.017,.024,.029)+brass*(.039+.044*brush);
    float bevel=1.-smoothstep(.040,.045,abs(r-1.12));
    col+=brass*bevel*(.2+.67*sat(.5-.45*cos(a-.92)));
    if(r>1.17) return col;
    if(r>.982) {
        float polish=exp(-sq((r-1.015)/.016))+.47*exp(-sq((r-1.112)/.012));
        vec3 metal=brass*(.12+.58*brush+.54*polish)*(.37+.72*sat(.5-.49*cos(a-1.06)));
        float nn=floor(a*12./TAU+.5)*TAU/12.;
        vec2 bolt=turn(-nn)*q-vec2(1.067,0.);
        float stud=length(bolt);
        return mix(metal,vec3(.30,.30,.25)*(.47+.75*sat(.5-28.*bolt.y))*(1.-.77*exp(-sq((bolt.x+.64*bolt.y)/.004))),1.-smoothstep(.024,.029,stud));
    }
    float beam=t*.82+.08*kick;
    float lag=mod(beam-a,TAU), persistence=exp(-lag*(1.36-.45*structure));
    vec2 corrected=q*(1.+.08*r*r); float cr=length(corrected);
    float ticks=abs(fract(a*60./TAU+.5)-.5);
    float tick=exp(-85.*ticks)*smoothstep(.87,.91,r);
    float reticle=exp(-60.*abs(fract(cr*4.+.5)-.5))+.51*exp(-sq(min(abs(q.x),abs(q.y))/.0035));
    float cloud=weather(corrected*5.1+vec2(.049*t,-.03*t));
    float shelf=weather(corrected*10.+3.4*cloud);
    float land=smoothstep(.46,.67,cloud+.20*(shelf-.5));
    float lines=.86+.14*cos(orchardLensPixel().y*3.14159);
    vec3 screen=phosphor*(.015+.11*reticle+.17*tick+(.085+.68*land)*persistence)*lines;
    screen+=phosphor*exp(-lag*80.)*(.30+.58*energy)*sat(r*5.);
    for(int j=0;j<10;++j) {
        float id=float(j);
        float theta=id*2.39+.18*sin(t*.17+id);
        vec2 target=vec2(cos(theta),sin(theta))*(.18+.62*hash(vec2(id,22.)));
        float age=mod(beam-theta,TAU),d=length(q-target);
        screen+=phosphor*(.64+snare)*exp(-age*.92)*(exp(-sq(d/.012))+.42*exp(-sq((d-.027-.028*bass)/.007)));
    }
    float glass=exp(-sq((q.y-.55+.36*q.x+.31*q.x*q.x)/.08))*.13;
    screen+=vec3(.19,.31,.34)*glass+phosphor*.09*exp(-sq((r-.954)/.025));
    return screen*(1.-.21*r*r)+vec3(.007,.016,.013);
}
void main() {
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE)/RENDERSIZE.y;
    float f=smoothstep(0.,1.,opposite),t=motionClock;
    float gap=.018+(1.17+.31*structure)*f;
    float center=.09*sin(p.y*2.7+t*.24)+.04*sin(p.y*6.2-.28*t);
    float scallop=gap*(.12*cos(p.y*2.9+.25*t)+.095*sin(p.y*1.65-.7))+.034*bass;
    float side=sign(p.x-center),edge=abs(p.x-center)-gap-scallop;
    vec2 cloth=vec2(p.x-side*gap*.76,p.y);
    vec3 background=scope(p,f,t)*(.45+.55*smoothstep(-.045,.15,-edge));
    vec3 col=mix(background,velvet(cloth,side,max(0.,edge),t,f),smoothstep(-.005,.005,edge));
    col+=dye(vec3(.19,.27,.15),accentHue)*exp(-abs(edge)/.013)*(.09+.18*hats)*f;
    gl_FragColor=vec4(film(col),1.);
}
