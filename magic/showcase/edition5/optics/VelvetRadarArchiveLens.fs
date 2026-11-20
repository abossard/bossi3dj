/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Uses the original 90-step component-distance lattice accumulation, including its repeated beads. Opposite bends the tunnel off-axis and resolves the three accumulated directions into separate phosphor colours.",
 "CREDIT": "kabuto; fork and optimization by tigrou ind, 2013-01-22.",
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


// Adapted from synesthesia-visuals/archive/processing-vj/src/VJUniverse/data/shaders/masks/BWcarbonlattice.glsl

// Magic control adapter. The archive keeps its own framing units and material code.
vec2 archiveCoord() {
    vec2 uv=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float tilt=.70*(opposite-.20)+.024*width*sin(.16*motionClock);
    uv=mat2(cos(tilt),sin(tilt),-sin(tilt),cos(tilt))*uv;
    uv*=mix(1.16,.86,shape);
    return uv*RENDERSIZE.y+.5*RENDERSIZE;
}
vec3 archiveWheel(vec3 c,float hue) {
    vec3 axis=vec3(.577350269);float a=6.2831853*hue;
    return max(vec3(0.),c*cos(a)+cross(axis,c)*sin(a)+axis*dot(axis,c)*(1.-cos(a)));
}
vec4 archiveResult;
#define resolution RENDERSIZE
#define time (.70*motionClock)

// a raymarching experiment by kabuto
//fork by tigrou ind (2013.01.22)
//optimized

#define MAXITER 90
#define MAXITER_SQR MAXITER*MAXITER

vec3 field(vec3 p) {
    p = abs(fract(p)-.5);
    p *= p;
    return sqrt(p+p.yzx*p.zzy)-.015;
}

void archiveDraw() {
    vec3 dir = normalize(vec3((archiveCoord()-resolution*.5)/resolution.x,1.));
    float a = time * 0.1;
    vec3 pos = vec3(time*0.6 + sin(time)*0.2,sin(time)*(.25+.3*opposite),-3.0);

    dir.xy += vec2(.28*opposite,.13*snare-.08*kick); dir=normalize(dir);
    vec3 color=vec3(0);
    for (int i = 0; i < MAXITER; i++) {
        vec3 f2 = field(pos);
        vec3 rep=vec3(.82+.36*structure,max(.09,.70+.60*sin(time)+.10*bass),1.12+.35*detail);
        float f = min(min(min(f2.x,f2.y),f2.z), length(mod(pos-vec3(0.5),rep)-0.5*rep)-0.10);

        pos += dir*f;
        vec3 den=f2+.01; den=sign(den+vec3(.0000001))*max(abs(den),vec3(.0015));
        color += float(MAXITER-i)/den;
    }
    vec3 sum=max(color,vec3(0.))*(.09/float(MAXITER_SQR));
    vec3 color3 = sum/(1.+sum);
    color3 *= color3;
    archiveResult = vec4(mix(vec3(color3.r+color3.g+color3.b), vec3(color3.z*.85,color3.y*1.95,color3.x*1.47),opposite),1.);
}

void main() {
    archiveResult=vec4(0.);
    archiveDraw();
    vec3 c=max(vec3(0.),archiveResult.rgb);
    float value=max(c.r,max(c.g,c.b));
    c=archiveWheel(c,mix(bodyHue,accentHue,smoothstep(.14,.88,value)));
    c*=.88+.13*energy+.08*hats;
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
