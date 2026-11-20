/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Painted porcelain splits along its gold repairs and hangs in a sheet-lightning storm.",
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

// Two irregular courses of ten shards fit the same continuous ellipsoid. Split
// coordinates live on the original pot, so painted vines survive the break.
vec2 fractureMap(vec3 u) {
    float a=atan(u.z,u.x);
    float spiral=.24*sin(5.7*u.y+1.12)+.12*sin(8.4*u.y+3.*a)+.041*sin(18.*u.y+5.*a);
    float seam=-.32+.085*sin(3.*a+.31)+.037*sin(7.*a-.52);
    return vec2(fract((a+spiral)/TAU+.5)*10.,u.y-seam);
}
vec3 glaze(vec3 u,vec3 N,vec3 V,float inner,float f,float t) {
    float a=atan(u.z,u.x),y=u.y;
    vec2 map=fractureMap(u);
    float meridian=min(fract(map.x),1.-fract(map.x));
    float line=min(meridian*.46,abs(map.y));
    float n=weather(vec2(a*4.,y*12.+.1));
    vec3 china=dye(vec3(.94,.88,.72),bodyHue);
    vec3 cobalt=dye(vec3(.022,.090,.34),accentHue);
    float phase=a*8.+.21*sin(9.*y+2.*a);
    float stem=abs(sin(phase+1.46*sin(4.*y+.72*cos(3.*a))))*.25;
    vec2 leaf=vec2(fract(phase/TAU+.50)-.50,fract((y+.6)*3.6+.28*cos(phase))-.50);
    leaf=turn(.55*sin(phase)+.46)*leaf;
    float blade=abs(leaf.x)*1.95+abs(leaf.y)*.64+sq(leaf.y)*2.8;
    float petal=1.-smoothstep(.093,.124,blade);
    float veins=sin(leaf.y*(64.+40.*detail)+abs(leaf.x)*114.);
    float paint=smoothstep(.004,.019,.029-stem)*.80+petal*(.82+.13*veins);
    float band=exp(-sq((y-.285)/.012))+.72*exp(-sq((y-.224)/.009))+.58*exp(-sq((y+.795)/.013));
    float scallop=exp(-sq((y-.12-.036*cos(24.*a))/.013));
    paint=max(paint*(1.-smoothstep(.40,.58,abs(y+.29))),band+.83*scallop);
    paint*=mix(1.0,.38,inner);
    vec3 enamel=mix(china,cobalt,sat(paint*(.78+.28*n)))*(.82+.20*n);
    float kintsugi=exp(-sq(line/.008))*(.86+.14*sin(y*91.+a*21.));
    vec3 gold=dye(vec3(.96,.47,.102),bodyHue);
    enamel=mix(enamel,gold,kintsugi);
    vec3 key=normalize(vec3(-.55,.69,-.47));
    float diffuse=.17+.85*max(0.,dot(N,key))+.13*sat(.5+.5*N.y);
    vec3 reflection=reflect(-V,N);
    float lightbox=exp(-sq((reflection.x+.47)/.31)-sq((reflection.y-.48)/.17))+
                   .64*exp(-sq((reflection.x-.69)/.11)-sq((reflection.y-.23)/.52));
    float fresnel=pow(1.-sat(dot(N,V)),3.);
    float rim=exp(-sq((y-.354)/.018));
    vec3 col=enamel*diffuse+vec3(1.27,1.32,1.26)*lightbox*(.64+.43*hats)+gold*rim*.51;
    col+=dye(vec3(.36,.49,.74),accentHue)*fresnel*(.21+.41*f);
    return col*(1.-inner*.17);
}
void main() {
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,f=smoothstep(0.,1.,opposite);
    vec3 eye=vec3(.11*sin(.12*t),1.36,-4.56);
    vec3 forward=normalize(vec3(-.015,-.282,1.)),up=normalize(vec3(0.,1.,.282));
    vec3 ray=normalize(forward+.39*p.x*vec3(1,0,0)+.39*p.y*up);
    float mist=weather(vec2(p.x*1.59+.07*t,p.y*2.03-.06*t));
    float wisps=weather(p*4.1+vec2(mist*3.4,2.15*mist));
    vec3 violet=dye(vec3(.17,.17,.33),bodyHue),blue=dye(vec3(.24,.47,.95),accentHue);
    vec3 col=mix(vec3(.026,.034,.039)+violet*(.25+.32*mist),
                 violet*(.15+.7*mist)+blue*(.087+.47*pow(wisps,3.)),f);
    float shelf=.59+.13*sin(2.9*p.x+.21*t)+.09*sin(7.2*p.x+.18*t)+.046*sin(19.8*p.x+.3*t)+.030*sin(43.*p.x+.33*t);
    float fork=abs(p.y-shelf);
    float branch=abs(p.y-(shelf-.26*(p.x+.39)-.047*sin(28.*p.x)));
    float bolt=exp(-fork/.011)+.22*exp(-fork/.085)+.61*exp(-branch/.007)*exp(-sq((p.x+.18)/.39));
    col+=blue*f*bolt*(.22+1.47*snare+.16*energy);
    if(ray.y<-.001) {
        float ground=(-1.07-eye.y)/ray.y; vec3 hit=eye+ray*ground;
        float shade=exp(-1.55*dot(hit.xz,hit.xz));
        vec3 table=vec3(.075,.080,.085)*(.59+.41*weather(hit.xz*3.));
        table*=1.-.84*shade; col=mix(col,table,exp(-ground*.049)*(1.-f*.83));
    }
    float nearest=90.;
    vec3 radii=vec3(1.49+.11*shape,.97,1.27);
    for(int j=0;j<20;++j) {
        float id=float(j),sector=mod(id,10.),upper=step(10.,id);
        float a=(sector+.5)*TAU/10.-PI;
        float signCourse=upper*2.-1.;
        float spread=f*(.46+.75*structure+.11*bass);
        vec3 offset=spread*vec3((1.04+.25*sin(3.1*id))*cos(a),
                                .24+.53*upper+.40*sin(2.13*id+t*.26)+.09*kick,
                                (.70+.22*cos(id))*sin(a));
        float tilt=spread*(.16+.48*sin(id*2.18+t*.21))*signCourse;
        float yaw=spread*.53*cos(id*1.22+.16*t);
        vec3 ro=eye-offset,rd=ray;
        ro.xz=turn(-yaw)*ro.xz;rd.xz=turn(-yaw)*rd.xz;
        ro.xy=turn(-tilt)*ro.xy;rd.xy=turn(-tilt)*rd.xy;
        ro/=radii;rd/=radii;
        float A=dot(rd,rd),B=dot(ro,rd),C=dot(ro,ro);
        for(int shell=0;shell<2;++shell) {
            float inner=float(shell);
            float radius=1.-inner*.041;
            float det=B*B-A*(C-radius*radius);
            if(det<=0.) continue;
            float root=sqrt(det);
            for(int side=0;side<2;++side) {
                float hit=(-B+(float(side)*2.-1.)*root)/A;
                if(hit<.03 || hit>=nearest) continue;
                vec3 u=(ro+hit*rd)/radius;
                if(u.y>.354 || u.y<-.962) continue;
                vec2 split=fractureMap(u);
                if(floor(split.x)!=sector || step(0.,split.y)!=upper) continue;
                vec3 N=normalize(u/radii); N.xy=turn(tilt)*N.xy;N.xz=turn(yaw)*N.xz;
                N=faceforward(N,ray,N);
                col=glaze(u,N,-ray,inner,f,t);
                col+=blue*f*snare*.57*max(0.,N.y);
                nearest=hit;
            }
        }
    }
    gl_FragColor=vec4(film(col*(.94+.10*width)),1.);
}
