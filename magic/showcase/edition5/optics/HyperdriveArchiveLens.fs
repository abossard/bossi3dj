/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Interstellar archive adaptation. Retains Quantock\u2019s depth-seeded stepped star volumes and chromatic exposure; the control surface steers drift, population and jump length.",
 "CREDIT": "Hazel Quantock \u00b7 Interstellar (CC0).",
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




// Interstellar
// Hazel Quantock
// This code is licensed under the CC0 license http://creativecommons.org/publicdomain/zero/1.0/

const float tau = 6.28318530717958647692;

// Gamma correction
#define GAMMA (2.2)

vec4 noiseGen(vec2 x){
    vec4 v = vec4(x.x, x.y, 0.0, 0.0);
    // ensure reasonable range
    v = fract(v) + fract(v*1e4) + fract(v*1e-4);
    // seed
    v += vec4(0.12345, 0.6789, 0.314159, 0.271828);
    // more iterations => more random
    v = fract(v*dot(v, v)*123.456);
    v = fract(v*dot(v, v)*123.456);
    return v;
}

vec3 ToLinear( in vec3 col )
{
    // simulate a monitor, converting colour values into light values
    return pow( col, vec3(GAMMA) );
}

vec3 ToGamma( in vec3 col )
{
    // convert back into colour values, so the correct light will come out of the monitor
    return pow( col, vec3(1.0/GAMMA) );
}

vec4 Noise( in ivec2 x ) {
    vec2 thePos = (vec2(x) + 0.5) / 256.0;
    return noiseGen(thePos);
}


vec4 Rand( in int x )
{
    vec2 uv;
    uv.x = (float(x)+0.5)/256.0;
    uv.y = (floor(uv.x)+0.5)/256.0;
    return noiseGen( uv );
}

vec4 noise(vec4 v) {
    // ensure reasonable range
    v = fract(v) + fract(v*1e4) + fract(v*1e-4);
    // seed
    v += vec4(0.12345, 0.6789, 0.314159, 0.271828);
    // more iterations => more random
    v = fract(v*dot(v, v)*123.456);
    v = fract(v*dot(v, v)*123.456);
    return v;
}



// Night Orchard port. Magic supplies a continuous, speed-integrated transport.
vec3 orchardTint(vec3 color, float hue) {
    vec3 axis=vec3(.57735027);float a=hue*6.2831853;
    return max(vec3(0.),color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)));
}
void main()	{
    float stellar=.17+ .51*opposite+.46*bass+.29*kick;
    float amount=.45+.5*detail;
    vec3 ray;
    ray.xy = 2.0 * (orchardLensPixel().xy - RENDERSIZE.xy*.5)/RENDERSIZE.x;
    ray.xy+=vec2(.26*(width-.5)+.10*sin(motionClock*.15),.17*(shape-.5));
    ray.xy*=.65+1.05*structure; ray.z = 1.0;

    float offset = stellar*.5;
    float speed2 = (stellar * 2.)*2.0;
    float speed = speed2+.1;
    offset += sin(offset)*.96;
    offset *= 2.0;


    vec3 col = vec3(0);

    vec3 stp = ray/max(.0001,max(abs(ray.x),abs(ray.y)));

    vec3 pos = 2.0*stp+.5;
    int times = int(amount * 20.);
    for ( int i=0; i < 20; i++ )
    {
       if(i>times) {
           continue;
       }
        float z = Noise(ivec2(pos.xy)).x;
        z = fract(z-motionClock*.076);
        float d = 50.0*z-pos.z;
        float w = pow(max(0.0,1.0-8.0*length(fract(pos.xy)-.5)),2.0);
        vec3 c = max(vec3(0),vec3(1.0-abs(d+speed2*.5)/speed,1.0-abs(d)/speed,1.0-abs(d-speed2*.5)/speed));
        col += 1.5*(1.0-z)*c*w;
        pos += stp;
    }

    gl_FragColor = vec4(orchardTint(ToGamma(col)*(.83+.19*energy+.10*hats+.06*snare),bodyHue+.44*accentHue),1.0);
}
