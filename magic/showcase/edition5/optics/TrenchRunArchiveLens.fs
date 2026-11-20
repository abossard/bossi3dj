/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Pixel Tunnel archive adaptation. Retains the mirrored cellular tunnel and its boxed voxel faces; MIDImix controls tunnel scale, wandering and the three painted channel colours.",
 "CREDIT": "Original by @dot2dot (bareimage). ISF 2.0 Conversion by @dot2dot (bareimage)",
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



// MIT License
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in all
// copies or substantial portions of the Software.
//
// ADDITIONAL ATTRIBUTION REQUIREMENT:
// When using, modifying, or distributing this software, proper acknowledgment
// and credit must be maintained for both the original authors and any
// substantial contributors to derivative works.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.

// --- Constants and Macros ---
#define PI 3.14159265359

// --- Helper Functions ---
float sdBox(vec2 p, vec2 b) {
    vec2 d = abs(p) - b;
    return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
}

float random(vec2 p) {
    return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

float getCellValue(vec2 gridIndex, float time, float gridSize) {
    float cycleIndex = floor(time / 4.0);
    vec2 symmetricalIndex = gridIndex;
    if (symmetricalIndex.x > (gridSize - 1.0) / 2.0) {
        symmetricalIndex.x = (gridSize - 1.0) - symmetricalIndex.x;
    }
    float randValue = random(symmetricalIndex + cycleIndex);
    if (gridIndex.x < 1.0 || gridIndex.x >= (gridSize - 1.0) || gridIndex.y < 1.0 || gridIndex.y >= (gridSize - 1.0)) {
        return 1.0;
    }
    return step(0.5, randValue);
}

// --- Main Rendering Logic ---
vec3 renderTunnel(vec2 fragCoord, vec2 renderSize, float time, float zoom, float faceScale, float twistAmount, float twistFrequency, vec3 c1, vec3 c2, vec3 c3, vec2 centerOffset) {
    vec2 uv = ((2.0 * fragCoord - renderSize) / renderSize.y) - centerOffset;
    float tunnelRadius = length(uv) + 0.001;
    float tunnelAngle = atan(uv.y, uv.x);
    float z = (1.0 / tunnelRadius) * zoom;
    z += time;
    float angle = tunnelAngle;
    angle += sin(z * twistFrequency) * twistAmount;
    vec2 tunnelUV = vec2(z, angle / PI);
    tunnelUV.y += 0.5;

    // --- Grid Logic with "Mirror Grow" ---
    // This new logic implements your suggestion to scale from the center of each face.
    vec2 tileCount = vec2(2.0, 3.0);
    vec2 tiled_uv = tunnelUV * tileCount;

    // 1. Get the integer and fractional parts of the tiled coordinates.
    vec2 uv_id = floor(tiled_uv);
    vec2 uv_fract = fract(tiled_uv);

    // 2. Center the fractional part (so it ranges from -0.5 to 0.5).
    vec2 uv_centered = uv_fract - 0.5;

    // 3. Scale this centered coordinate. This is the "mirror grow".
    vec2 uv_scaled = uv_centered * faceScale;

    // 4. Reconstruct the final grid coordinate from the scaled integer and fractional parts.
    vec2 gridUv = uv_id * faceScale + uv_scaled;

    vec2 gridId = floor(gridUv);
    vec2 wrappedGridIndex = mod(gridId, vec2(faceScale, faceScale));
    float layer = floor(tunnelUV.x);
    float cellValue = getCellValue(wrappedGridIndex, layer, faceScale);

    if (cellValue < 0.5) {
        return vec3(0.0);
    }

    // --- Voxel SDF Drawing ---
    vec2 cellUv = fract(gridUv) - 0.5;
    float aaWidth = (1.0 / renderSize.y) * tunnelRadius * 2.0;
    int patternIndex = int(mod(floor(layer / 4.0), 3.0));
    vec3 baseColor;
    if (patternIndex == 0)      baseColor = c1;
    else if (patternIndex == 1) baseColor = c2;
    else                        baseColor = c3;
    vec2 offset = vec2(0.07) * tunnelRadius;
    vec3 finalColor = vec3(0.0);
    float backDist = sdBox(cellUv - offset, vec2(0.45));
    float backAlpha = smoothstep(aaWidth, -aaWidth, backDist);
    finalColor = mix(finalColor, baseColor * 0.4, backAlpha);
    float frontDist = sdBox(cellUv, vec2(0.45));
    float frontAlpha = smoothstep(aaWidth, -aaWidth, frontDist);
    finalColor = mix(finalColor, baseColor, frontAlpha);

    // -- CORRECTED PART --
    // float fog = smoothstep(1.5, 0.1, tunnelRadius);
    // finalColor *= fog;

    return finalColor;
}


// Night Orchard port. Magic supplies a continuous, speed-integrated transport.
vec3 orchardTint(vec3 color, float hue) {
    vec3 axis=vec3(.57735027);float a=hue*6.2831853;
    return max(vec3(0.),color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)));
}
void main() {
    float travel=motionClock*.37, wander=motionClock*.19;
    vec2 offset=vec2(sin(wander),cos(wander*.71))*(.035+.28*opposite)+vec2(.19*(width-.5),-.04);
    vec3 a=orchardTint(vec3(.88,.46,.13),bodyHue),b=orchardTint(vec3(.14,.57,.78),accentHue);
    vec3 c=orchardTint(vec3(.45,.23,.58),bodyHue+.18*opposite);
    vec3 color=renderTunnel(orchardLensPixel().xy,RENDERSIZE,travel+.063*kick,.54+1.19*structure,
                            5.+floor(8.*detail),.16+.76*shape+.17*bass,.71+.82*opposite,a,b,c,offset);
    gl_FragColor=vec4(clamp(color*(.85+.16*energy+.09*hats+.06*snare),0.,1.),1.);
}
