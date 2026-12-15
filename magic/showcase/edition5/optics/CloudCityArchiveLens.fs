/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Brown Smoke archive adaptation. Retains the source\u2019s three frequency bands of absolute classic noise. Three advected fronts share the original Brown Smoke field. Front-to-back density, open sky and depth-dependent scattering give the near and far banks different scales.",
 "CREDIT": "Source brownsmoke, with smoke adjustments signed _gtoledo3; classic three-dimensional noise by Stefan Gustavson, with contributions acknowledged to Ian McEwan and Ashima Arts.",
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



//
// GLSL textureless classic 3D noise "cnoise",
// with an RSL-style periodic variant "pnoise".
// Author:  Stefan Gustavson (stefan.gustavson@liu.se)
// Version: 2011-10-11
//
// Many thanks to Ian McEwan of Ashima Arts for the
// ideas for permutation and gradient selection.
//
// Copyright (c) 2011 Stefan Gustavson. All rights reserved.
// Distributed under the MIT license. See LICENSE file.
// https://github.com/ashima/webgl-noise
//

vec3 mod289(vec3 x)
{
  return x - floor(x * (1.0 / 289.0)) * 289.0;
}

vec4 mod289(vec4 x)
{
  return x - floor(x * (1.0 / 289.0)) * 289.0;
}

vec4 permute(vec4 x)
{
  return mod289(((x*34.0)+1.0)*x);
}

vec4 taylorInvSqrt(vec4 r)
{
  return 1.79284291400159 - 0.85373472095314 * r;
}

vec3 fade(vec3 t) {
  return t*t*t*(t*(t*6.0-15.0)+10.0);
}

// Classic Perlin noise
float cnoise(vec3 P)
{
  vec3 Pi0 = floor(P); // Integer part for indexing
  vec3 Pi1 = Pi0 + vec3(1.0); // Integer part + 1
  Pi0 = mod289(Pi0);
  Pi1 = mod289(Pi1);
  vec3 Pf0 = fract(P); // Fractional part for interpolation
  vec3 Pf1 = Pf0 - vec3(1.0); // Fractional part - 1.0
  vec4 ix = vec4(Pi0.x, Pi1.x, Pi0.x, Pi1.x);
  vec4 iy = vec4(Pi0.yy, Pi1.yy);
  vec4 iz0 = Pi0.zzzz;
  vec4 iz1 = Pi1.zzzz;

  vec4 ixy = permute(permute(ix) + iy);
  vec4 ixy0 = permute(ixy + iz0);
  vec4 ixy1 = permute(ixy + iz1);

  vec4 gx0 = ixy0 * (1.0 / 7.0);
  vec4 gy0 = fract(floor(gx0) * (1.0 / 7.0)) - 0.5;
  gx0 = fract(gx0);
  vec4 gz0 = vec4(0.5) - abs(gx0) - abs(gy0);
  vec4 sz0 = step(gz0, vec4(0.0));
  gx0 -= sz0 * (step(0.0, gx0) - 0.5);
  gy0 -= sz0 * (step(0.0, gy0) - 0.5);

  vec4 gx1 = ixy1 * (1.0 / 7.0);
  vec4 gy1 = fract(floor(gx1) * (1.0 / 7.0)) - 0.5;
  gx1 = fract(gx1);
  vec4 gz1 = vec4(0.5) - abs(gx1) - abs(gy1);
  vec4 sz1 = step(gz1, vec4(0.0));
  gx1 -= sz1 * (step(0.0, gx1) - 0.5);
  gy1 -= sz1 * (step(0.0, gy1) - 0.5);

  vec3 g000 = vec3(gx0.x,gy0.x,gz0.x);
  vec3 g100 = vec3(gx0.y,gy0.y,gz0.y);
  vec3 g010 = vec3(gx0.z,gy0.z,gz0.z);
  vec3 g110 = vec3(gx0.w,gy0.w,gz0.w);
  vec3 g001 = vec3(gx1.x,gy1.x,gz1.x);
  vec3 g101 = vec3(gx1.y,gy1.y,gz1.y);
  vec3 g011 = vec3(gx1.z,gy1.z,gz1.z);
  vec3 g111 = vec3(gx1.w,gy1.w,gz1.w);

  vec4 norm0 = taylorInvSqrt(vec4(dot(g000, g000), dot(g010, g010), dot(g100, g100), dot(g110, g110)));
  g000 *= norm0.x;
  g010 *= norm0.y;
  g100 *= norm0.z;
  g110 *= norm0.w;
  vec4 norm1 = taylorInvSqrt(vec4(dot(g001, g001), dot(g011, g011), dot(g101, g101), dot(g111, g111)));
  g001 *= norm1.x;
  g011 *= norm1.y;
  g101 *= norm1.z;
  g111 *= norm1.w;

  float n000 = dot(g000, Pf0);
  float n100 = dot(g100, vec3(Pf1.x, Pf0.yz));
  float n010 = dot(g010, vec3(Pf0.x, Pf1.y, Pf0.z));
  float n110 = dot(g110, vec3(Pf1.xy, Pf0.z));
  float n001 = dot(g001, vec3(Pf0.xy, Pf1.z));
  float n101 = dot(g101, vec3(Pf1.x, Pf0.y, Pf1.z));
  float n011 = dot(g011, vec3(Pf0.x, Pf1.yz));
  float n111 = dot(g111, Pf1);

  vec3 fade_xyz = fade(Pf0);
  vec4 n_z = mix(vec4(n000, n100, n010, n110), vec4(n001, n101, n011, n111), fade_xyz.z);
  vec2 n_yz = mix(n_z.xy, n_z.zw, fade_xyz.y);
  float n_xyz = mix(n_yz.x, n_yz.y, fade_xyz.x);
  return 2.2 * n_xyz;
}

float surface3 ( vec3 coord ) {

    float frequency = 7.0;
    float n = 0.0;

    n += 1.0	* abs( cnoise( coord * frequency ) );
    n += 0.5	* abs( cnoise( coord * frequency * 2.0 ) );
    n += 0.25	* abs( cnoise( coord * frequency * 4.0 ) );

    return n;
}


// Night Orchard port. Magic supplies a continuous, speed-integrated transport.
vec3 orchardTint(vec3 color, float hue) {
    vec3 axis=vec3(.57735027);float a=hue*6.2831853;
    return max(vec3(0.),color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)));
}
// Brown Smoke, interpreted as advected particulate layers. Distances below
// are scene units. Front-to-back optical depth occludes the far ribbon.
float squareField(float a){return a*a;}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock, night=smoothstep(.04,.96,opposite);
    vec3 ro=vec3(.33*(width-.5),.65+.12*shape,-3.35);
    vec3 rd=normalize(vec3(p.x+.053*(width-.5),p.y-.045+.028*shape,1.17));
    vec3 lamp=normalize(vec3(-.70,.26,.68));
    float up=rd.y, horizon=exp(-squareField((up-.018)/.155));
    vec3 zenith=orchardTint(mix(vec3(.080,.096,.14),vec3(.024,.044,.083),night),bodyHue);
    vec3 distant=orchardTint(mix(vec3(.51,.34,.245),vec3(.23,.34,.43),night),accentHue);
    vec3 sky=mix(zenith,distant,horizon*.80);
    // The far stratus turns through a thin bright opening. Its apparent scale
    // contracts toward the horizon independently of the nearer rolling banks.
    vec2 highUV=vec2(p.x*(1.57+.40*structure)-.0085*t,(p.y-.024)*3.8);
    float cirrus=surface3(vec3(highUV*.39+vec2(1.7,-2.8),.013*t));
    float veil=exp(-squareField((p.y-.113-.041*sin(2.7*p.x)-.055*(cirrus-.46))/.043));
    sky+=distant*veil*(.028+.19*cirrus);
    vec3 acc=vec3(0.);float trans=1.;
    float z=.16;
    for(int i=0;i<37;++i){
        float stepLength=.080+.067*z;
        z+=stepLength;
        vec3 q=ro+rd*(z-.5*stepLength);
        float swell=.19*sin(.82*q.x+.23*q.z-.077*t);
        // Three broken fronts leave open sightlines through the middle of the
        // image. The nearest and farthest fronts travel at distinct speeds.
        float nearBank=exp(-squareField((q.z-.33-.39*q.x-.35*sin(.87*q.x-.086*t))/1.26));
        float nearHead=exp(-squareField((q.x+1.50-.32*sin(.13*t))/.98));
        float middle=exp(-squareField((q.z-4.2+.24*q.x-.77*sin(.68*q.x+.085*t))/1.84));
        float middleHead=.18+.82*exp(-squareField((q.x-2.0-.46*sin(.075*t))/2.37));
        float farBank=exp(-squareField((q.z-9.8-.59*q.x)/3.5));
        float mass=nearBank*(.46+1.20*nearHead)+middle*(.32+.76*middleHead)+farBank*.58;
        float upper=-.61+.85*mass+swell*.43+.11*bass*nearBank;
        if(mass<.016 || q.y>upper+.44 || q.y< -2.8)continue;
        // Advection is in world space. Unequal spectral bands are Gustavson's
        // original three-frequency Brown Smoke field, including its dark folds.
        float depth=clamp((q.z+.9)/12.,0.,1.);
        vec3 adv=q;
        adv.x-=t*mix(.104,.028,depth);
        adv.z+=.15*sin(.51*q.x-.106*t)+.033*t;
        adv.y+=.10*sin(.57*q.x+.22*q.z-.16*t);
        vec3 noiseCoord=adv*vec3(.12+.018*structure,.135+.055*shape,.103);
        float grain=surface3(noiseCoord+vec3(.49,-.81,1.66));
        float shoulder=upper+.41*(grain-.49)-q.y;
        float cap=smoothstep(-.035,.26,shoulder);
        float density=cap*mass*(.21+.69*grain)*(.80+.30*energy);
        if(density<.004)continue;
        float absorb=1.-exp(-density*stepLength*1.74);
        float crest=exp(-max(.0,shoulder)*5.6);
        float windward=.52+.39*sin(.63*q.x+.59*q.z+.26)*nearBank;
        float derivative=cnoise((noiseCoord+vec3(.49,-.81,1.66))*7.+.42*lamp);
        float carve=clamp(.42+.58*grain+.27*derivative,0.,1.);
        float sun=clamp(.12+.62*crest+.23*carve+.13*windward,0.,1.);
        vec3 shadow=orchardTint(mix(vec3(.075,.091,.132),vec3(.037,.070,.116),night),bodyHue);
        vec3 warm=orchardTint(mix(vec3(1.04,.69,.43),vec3(.69,.78,.95),night),accentHue);
        vec3 mineral=mix(shadow,warm,pow(sun,1.55));
        mineral+=warm*(.043+.089*detail+.033*hats)*crest*carve;
        mineral=mix(mineral,distant,.37*depth);
        acc+=trans*absorb*mineral;trans*=1.-absorb;
        if(trans<.014)break;
    }
    vec3 color=acc+trans*sky;
    gl_FragColor=vec4(clamp(color*(.90+.13*energy+.032*snare+.025*kick),0.,1.),1.);
}
