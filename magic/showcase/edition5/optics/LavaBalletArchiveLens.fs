/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Keeps the original paired simplex flames, plume wobble and black-body colour ramp. Opposite opens the fire curtain across the stage, bass lifts it and Structure bends its columns.",
 "CREDIT": "Thygate (thygate@gmail.com); simplex noise by Ian McEwan and Ashima Arts, MIT.",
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


// Adapted from synesthesia-visuals/swift-vj/Shaders/glsl/basicfire.txt

// Magic control adapter. The archive keeps its own framing units and material code.
vec2 archiveCoord() {
    vec2 uv=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float tilt=-.69*(opposite-.20)+.024*width*sin(.16*motionClock);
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
#define time (.49*motionClock)
#define mouse vec2(.06+.28*(1.-opposite)+.08*structure,.83+.16*opposite)

// trying to make the rendermonkey fire fully procedural, just starting out learning about glsl, thygate@gmail.com




float sideFade = 0.;
float sideFadeSharpness = 1.44;
float wobbleScale = 0.03;
float burnSpeed = 2.15;
float randomnessRate = 0.26;
float yFade = 2.06;
float xScale = 3.;
float yScale = 1.395;

// Start of Perlin Noise
//
// Description : Array and textureless GLSL 2D/3D/4D simplex
// noise functions.
// Author : Ian McEwan, Ashima Arts.
// Maintainer : ijm
// Lastmod : 20110822 (ijm)
// License : Copyright (C) 2011 Ashima Arts. All rights reserved.
// Distributed under the MIT License. See LICENSE file.
// https://github.com/ashima/webgl-noise
//

vec3 mod289(vec3 x) {
  return x - floor(x * (1.0 / 289.0)) * 289.0;
}

vec4 mod289(vec4 x) {
  return x - floor(x * (1.0 / 289.0)) * 289.0;
}

vec4 permute(vec4 x) {
     return mod289(((x*34.0)+1.0)*x);
}

vec4 taylorInvSqrt(vec4 r)
{
  return 1.79284291400159 - 0.85373472095314 * r;
}

float snoise(vec3 v)
  {
  const vec2 C = vec2(1.0/6.0, 1.0/3.0) ;
  const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);

// First corner
  vec3 i = floor(v + dot(v, C.yyy) );
  vec3 x0 = v - i + dot(i, C.xxx) ;

// Other corners
  vec3 g = step(x0.yzx, x0.xyz);
  vec3 l = 1.0 - g;
  vec3 i1 = min( g.xyz, l.zxy );
  vec3 i2 = max( g.xyz, l.zxy );

  // x0 = x0 - 0.0 + 0.0 * C.xxx;
  // x1 = x0 - i1 + 1.0 * C.xxx;
  // x2 = x0 - i2 + 2.0 * C.xxx;
  // x3 = x0 - 1.0 + 3.0 * C.xxx;
  vec3 x1 = x0 - i1 + C.xxx;
  vec3 x2 = x0 - i2 + C.yyy; // 2.0*C.x = 1/3 = C.y
  vec3 x3 = x0 - D.yyy; // -1.0+3.0*C.x = -0.5 = -D.y

// Permutations
  i = mod289(i);
  vec4 p = permute( permute( permute(
             i.z + vec4(0.0, i1.z, i2.z, 1.0 ))
           + i.y + vec4(0.0, i1.y, i2.y, 1.0 ))
           + i.x + vec4(0.0, i1.x, i2.x, 1.0 ));

// Gradients: 7x7 points over a square, mapped onto an octahedron.
// The ring size 17*17 = 289 is close to a multiple of 49 (49*6 = 294)
  float n_ = 0.142857142857; // 1.0/7.0
  vec3 ns = n_ * D.wyz - D.xzx;

  vec4 j = p - 49.0 * floor(p * ns.z * ns.z); // mod(p,7*7)

  vec4 x_ = floor(j * ns.z);
  vec4 y_ = floor(j - 7.0 * x_ ); // mod(j,N)

  vec4 x = x_ *ns.x + ns.yyyy;
  vec4 y = y_ *ns.x + ns.yyyy;
  vec4 h = 1.0 - abs(x) - abs(y);

  vec4 b0 = vec4( x.xy, y.xy );
  vec4 b1 = vec4( x.zw, y.zw );

  //vec4 s0 = vec4(lessThan(b0,0.0))*2.0 - 1.0;
  //vec4 s1 = vec4(lessThan(b1,0.0))*2.0 - 1.0;
  vec4 s0 = floor(b0)*2.0 + 1.0;
  vec4 s1 = floor(b1)*2.0 + 1.0;
  vec4 sh = -step(h, vec4(0.0));

  vec4 a0 = b0.xzyw + s0.xzyw*sh.xxyy ;
  vec4 a1 = b1.xzyw + s1.xzyw*sh.zzww ;

  vec3 p0 = vec3(a0.xy,h.x);
  vec3 p1 = vec3(a0.zw,h.y);
  vec3 p2 = vec3(a1.xy,h.z);
  vec3 p3 = vec3(a1.zw,h.w);

//Normalise gradients
  vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2, p2), dot(p3,p3)));
  p0 *= norm.x;
  p1 *= norm.y;
  p2 *= norm.z;
  p3 *= norm.w;

// Mix final noise value
  vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);
  m = m * m;
  return 42.0 * dot( m*m, vec4( dot(p0,x0), dot(p1,x1),
                                dot(p2,x2), dot(p3,x3) ) );
  }
// End of Perlin Noise

float saturate(float inValue)
{
   return clamp(inValue, 0.0, 1.0);
}

vec4 firecolor(float heat)
{
  return vec4(
     saturate( (heat - 0.04)  / 0.131 ),
     saturate( (heat - 0.196) / 0.19 ),
     saturate( (heat - 0.745) / 0.355 ),
     1);
}

void archiveDraw()
{
   vec2 position = -1.0 + 2.0 * archiveCoord() / resolution.xy;

   // Wobble for the noise to get a more realistic appearance
   float wobbX = 2.0 * cos(6.0 * position.x + time);
   float wobbY = 7.0 * (1.0 - position.y) * (1.0 - position.y);
   float wobble = sin(time + wobbX + wobbY);

   vec3 coord;

   // Wobble more in the flames than at the base
   coord.x = xScale * position.x*(.74+.48*detail) + (.03+.11*structure+.06*kick) * (position.y + 1.0) * wobble;

   // Create an upwards movement
   coord.y = yScale * (position.y-.07*bass-.08*snare) - burnSpeed * time;

   // Move in Z to get some randomness
   coord.z = randomnessRate * time;

   float noisy = snoise(coord * 2.4) + snoise(coord * 5.);

   sideFade += mouse.x*10.;

   // Define the shape of the fire
   float t = sideFadeSharpness * (1.0 - sideFade * position.x * position.x);

   yFade += (1.-mouse.y)*10.;

   // Get the color out of it all
   // Preserve Thygate's plume silhouette before the original hard heat clamp.
   // A longer optical path accumulates light, while folds of colder soot cut
   // through the hot column. The archived black-body gradient supplies the colour.
   float hotColumn = max(t + noisy - yFade * position.y, 0.);
   float density = 1.0 - exp(-.48 * hotColumn);
   float broad = snoise(coord * vec3(1.21, .79, .57) + vec3(.82, -.16, 0.));
   float eddy = clamp(.50 + .30 * noisy + .36 * broad, 0., 1.);
   float heat = density * (.10 + .84 * pow(eddy, 1.28)) +
                .18 * pow(eddy, 4.) * min(1., 1.6 * hotColumn);
   vec4 flame = firecolor(heat);
   flame.rgb *= .51 + .61 * eddy;

   archiveResult = vec4 (flame.xyz, 1.);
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

// The simplex noise in this shader is distributed under the MIT License.
// Copyright (C) 2011 Ashima Arts. All rights reserved.
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
// THE SOFTWARE.
