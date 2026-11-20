/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A hot folded basalt delta rises from the ground as ice-blue theatrical organza.",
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

// Sweep an orthographic ray through three folded sheets. Along a given X, each
// depth interval projects to a vertical segment. Retain its nearest crossing.
float pleat(float x,float z,float layer,float f,float t) {
    float radius=length(vec2(x*.80,z));
    float a=atan(z,x+.00001);
    float k=9.+2.*layer;
    float curl=sin(k*a+1.29*sin(3.*a+t*.18+layer)+2.13*radius-.23*t);
    float fan=smoothstep(.16,1.15,radius)*(.11+.14*structure+.080*shape);
    float fold=fan*(curl+.22*sin(k*2.*a+2.4*radius+.33*t));
    float lava=.15*sin(x*3.6+z*2.3-.16*t+layer)+.115*sin(z*6.2-x*1.18+.21*t)+.041*sin(x*8.4+z*3.1);
    float silk=.19*sin(x*2.6+.37*t+1.06*layer)*(.62+.3*z)+.12*z*x+.11*sin(z*2.7+t*.28);
    return mix(lava,silk,f)+fold*(.40+.60*f)+.055*bass*sin(a*3.-t*.63)
           +.13*kick*exp(-sq((radius-.72-.12*sin(.3*t))/.36));
}
float heightAt(float x,float z,float layer,float f,float t) {
    float lift=(-.98+.32*layer)*(1.-f)+(-.70+.48*layer)*f;
    return lift+z*(.27+.075*f)+pleat(x,z,layer,f,t);
}
vec3 skin(vec2 xz,float layer,float f,float t,float slopeX,float slopeZ) {
    vec3 N=normalize(vec3(-slopeX,1.,-slopeZ)),light=normalize(vec3(-.56,.64,-.52));
    float key=max(0.,dot(N,light));
    float a=atan(xz.y,xz.x+.000001),r=length(xz),u=weather(2.7*xz+vec2(layer*4.,-.18*t));
    float lavaFlow=weather(vec2(xz.x*2.3+xz.y*.7,xz.y*6.1)+3.4*vec2(u,u*.45)+vec2(-.12*t,2.1*layer));
    float faults=abs(lavaFlow-.52);
    float scar=exp(-faults*(17.+12.*detail)),vein=exp(-faults*110.);
    float clinker=lattice(97.*xz+24.*u);
    vec3 magma=dye(vec3(1.9,.165,.016),accentHue);
    vec3 basalt=dye(vec3(.100,.065,.073),bodyHue)*(.24+.83*key)*(1.+.57*clinker);
    basalt+=magma*(.53+.59*bass)*scar+vec3(2.75,1.23,.34)*vein*(.61+.45*energy);
    float twist=a*(14.+2.*layer)+r*1.96+.47*sin(5.*a+t*.21);
    float sheen=pow(sat(dot(N,normalize(vec3(-.34,.65,-.68)))*.56+.46),5.);
    float fibers=(.5+.5*sin(r*385.+1.8*sin(twist)))*(.25+.75*detail);
    float jacquard=.5+.5*cos(twist*1.97+1.5*sin(8.*r+a));
    vec3 dusk=dye(vec3(.068,.12,.26),bodyHue),silk=dye(vec3(.62,.82,1.04),accentHue);
    vec3 fabric=mix(dusk,silk,.05+.62*key+.19*jacquard)*(.81+.14*fibers);
    fabric+=silk*sheen*(.4+.50*hats)+vec3(.21,.18,.21)*u;
    return mix(basalt,fabric,smoothstep(.20,.83,f+.10*(u-.5)));
}
void main() {
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE)/RENDERSIZE.y;
    float f=smoothstep(0.,1.,opposite),t=motionClock;
    vec2 s=turn(mix(-.09,-.26,f)+.036*sin(.17*t))*p;
    float dust=weather(p*vec2(1.8,2.4)+vec2(.043*t,-.06*t));
    vec3 stage=dye(mix(vec3(.24,.063,.038),vec3(.081,.14,.29),f),bodyHue);
    float horizon=-.26+.16*weather(vec2(p.x*3.,2.))+ .15*cos(1.67*p.x);
    float air=exp(-sq((p.y-horizon)/.48));
    vec3 col=vec3(.017,.013,.023)+stage*(.18+1.16*air)*(.36+.69*dust);
    float mountain=smoothstep(horizon-.007,horizon+.001,p.y);
    col=mix(col*.38+stage*.10,col,mix(mountain,1.,f));
    float spot=exp(-sq((p.x+p.y*.57-.62)/.34))*exp(-sq((p.y-.46)/1.35));
    col+=stage*f*spot*(.34+.5*dust);
    float best=9.;
    for(int k=0;k<3;++k) {
        float lay=float(k);
        float shift=mix(-.23+.30*lay,-.44+.27*lay+.11*width,f)+.11*f*sin(.27*t+lay);
        float x=s.x-shift,z0=-1.5;
        float y0=heightAt(x,z0,lay,f,t);
        for(int j=1;j<=32;++j) {
            float z1=-1.5+3.5*float(j)/32.;
            float y1=heightAt(x,z1,lay,f,t);
            if(s.y>=min(y0,y1) && s.y<=max(y0,y1) && abs(y1-y0)>.00001) {
                float z=mix(z0,z1,(s.y-y0)/(y1-y0));
                float outer=1.20+.12*lay+.14*structure;
                float stretch=mix(1.29,1.12,f);
                float normRad=length(vec2(x/stretch,z));
                float phi=atan(z,x+.00001);
                float cut=outer+.13*cos(3.*phi+lay+.19*t)+.045*cos(9.*phi+lay);
                if(normRad<cut && z<best) {
                    float dx=.013;
                    float slopeX=(heightAt(x+dx,z,lay,f,t)-heightAt(x-dx,z,lay,f,t))/(2.*dx);
                    float slopeZ=(y1-y0)/(z1-z0);
                    vec3 ink=skin(vec2(x,z),lay,f,t,slopeX,slopeZ);
                    float edge=1.-smoothstep(.00,.028,cut-normRad);
                    ink+=dye(mix(vec3(1.61,.17,.025),vec3(.72,.81,1.12),f),accentHue)*edge*(.43+.46*hats);
                    // Transmitted skylight is strongest where a near fold thins.
                    ink+=f*vec3(.12,.17,.23)*exp(-sq((slopeZ-.10)/.23));
                    col=ink;best=z;
                }
            }
            y0=y1;z0=z1;
        }
    }
    vec2 particle=p*vec2(45.,27.)+vec2(-.12*t,-.66*t);
    vec2 id=floor(particle),within=fract(particle)-vec2(hash(id),hash(id+22.));
    float ash=exp(-dot(within,within)*(60.+100.*hash(id+12.)))*step(.953,hash(id+68.));
    col+=dye(mix(vec3(1.6,.26,.09),vec3(.43,.54,.72),f),accentHue)*ash*(.29+.55*snare);
    gl_FragColor=vec4(film(col),1.);
}
