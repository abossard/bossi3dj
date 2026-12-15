/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Preserves the crossed-ring distance field, rotor, shadow rays and volumetric integration. The curtain opens the cells while kick brightens their shadowed shafts.",
 "CREDIT": "Synesthesia Visuals / Swift-VJ, RingLattice_Godrays, based on RGBringlattice3D (author unnamed in source).",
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


// Adapted from synesthesia-visuals/swift-vj/Shaders/glsl/RingLattice_Godrays.txt

// Magic control adapter. The archive keeps its own framing units and material code.
vec2 archiveCoord() {
    vec2 uv=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float tilt=.48*(opposite-.20)+.024*width*sin(.16*motionClock);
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
#define time (.75*motionClock)
#define kickEnv kick
#define speed 0.55

// RingLattice_Godrays - Volumetric light beams through lattice structure
// Based on RGBringlattice3D





float pointToGrille(vec3 pp, float b, float r) {
    vec3 p = abs(pp);
    vec3 pa = mod(p, 2.0 * b) - b;

    float dy = length(vec2(b - length(pa.xz), pa.y));
    float dz = length(vec2(b - length(pa.xy), pa.z));
    float ddy = length(vec3(pa.x, pa.z, pa.y * step(0.0, pa.y)));
    float ddz = length(vec3(pa.x, pa.y, pa.z * step(0.0, pa.z)));

    return min(min(dy, ddy), min(dz, ddz)) - r;
}

vec3 rotor(vec3 p) {
    float co = time * 0.08;
    float c = cos(co);
    float s = sin(co);
    mat3 mz = mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0);
    mat3 mx = mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c);
    return p * mz * mx;
}

// Light source position
vec3 lightPos(float t) {
    return vec3(
        sin(t * 0.2) * 100.0,
        cos(t * 0.15) * 80.0 + 50.0,
        t * 40.0 + 200.0
    );
}

// Check if point is in shadow (simplified)
float shadowRay(vec3 pos, vec3 lightDir, float maxDist) {
    float shadow = 1.0;
    float t = 1.0;
    for(int i = 0; i < 30; i++) {
        vec3 p = pos + lightDir * t;
        float d = pointToGrille(rotor(p), 9.0+5.0*structure, 0.55+bass*.35+opposite*.77);
        if(d < 0.01) {
            shadow = 0.0;
            break;
        }
        t += max(d, 0.5);
        if(t > maxDist) break;
    }
    return shadow;
}

// Volumetric light accumulation
float volumetricLight(vec3 org, vec3 dir, vec3 lightP, float maxDist) {
    float volumetric = 0.0;
    int steps = 40;
    float stepSize = maxDist / float(steps);

    for(int i = 0; i < 40; i++) {
        float t = float(i) * stepSize;
        vec3 pos = org + dir * t;

        vec3 toLight = lightP - pos;
        float lightDist = length(toLight);
        vec3 lightDir = toLight / lightDist;

        // Check if this point can "see" the light
        float shadow = shadowRay(pos, lightDir, min(lightDist, 80.0));

        // Distance attenuation
        float atten = 1.0 / (1.0 + lightDist * 0.01);

        // Accumulate light
        volumetric += shadow * atten * stepSize * 0.02;
    }

    return volumetric;
}

float render(vec3 org, vec3 dir, out float dist) {
    float lambda = 0.0;
    float lamb = 100.0;
    float couleur = 0.0;

    for(int i = 0; i < 80; i++) {
        vec3 pos = org + lambda * dir;
        lamb = pointToGrille(rotor(pos), 9.0+5.0*structure, 0.55+bass*.35+opposite*.77);
        lambda += lamb * 0.85;
        couleur += 0.012;
        if(abs(lamb) < 0.001 || lambda > 400.0) break;
    }

    dist = lambda;
    return clamp(couleur * 1.2, 0.0, 1.0);
}

void archiveDraw() {
    vec2 uv = archiveCoord() / resolution.xy - 0.5;
    uv.x *= resolution.x / resolution.y;

    float t = time * (0.4 + speed * 0.3);

    // Camera
    vec3 eye = vec3(
        sin(t * 0.25) * 150.0,
        cos(t * 0.2) * 100.0,
        t * 50.0
    );

    vec3 dir = normalize(rotor(vec3(uv.x+.16*opposite, uv.y+.04*snare, 1.65-.56*opposite+.14*detail)));

    // Light position (moves ahead of camera)
    vec3 lightP = lightPos(t);
    lightP.z = eye.z + 150.0 + sin(t * 0.5) * 50.0;

    float hitDist;
    float coul = render(eye, dir, hitDist);

    // Volumetric light
    float volLight = volumetricLight(eye, dir, lightP, min(hitDist, 200.0));
    volLight *= 1.0 + kickEnv * 2.0;  // Pulse on beat

    // Base color - dark with structure
    vec3 structureColor = vec3(0.15, 0.1, 0.2) * (1.0 - coul);
    structureColor += vec3(0.3, 0.2, 0.4) * coul;

    // Light color - warm golden rays
    vec3 lightColor = vec3(1.0, 0.85, 0.5);
    lightColor = mix(lightColor, vec3(1.0, 0.5, 0.2), bass);  // Warmer on bass

    // Combine
    vec3 color = structureColor + lightColor * volLight * 2.0;

    // Light source glow
    vec3 toLight = normalize(lightP - eye);
    float sunDot = max(dot(dir, toLight), 0.0);
    float sunGlow = pow(sunDot, 64.0) + pow(sunDot, 8.0) * 0.2;
    color += lightColor * sunGlow * 0.5;

    // Atmospheric haze
    float haze = 1.0 - exp(-hitDist * 0.004);
    vec3 hazeColor = mix(vec3(0.1, 0.08, 0.15), lightColor * 0.3, volLight);
    color = mix(color, hazeColor, haze * 0.7);

    // Tone mapping
    color = color / (1.0 + color);

    // Subtle vignette
    float vignette = 1.0 - pow(length(uv) * 0.9, 2.5);
    color *= max(.18,vignette);

    archiveResult = vec4(color, 1.0);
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
