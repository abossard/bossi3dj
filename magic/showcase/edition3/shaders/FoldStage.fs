/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Stage version of Fold. Sixteen high-resolution colour and depth slices of the full raytraced sculpture, with live parallax and local pressure, shear and light.",
  "CREDIT": "Original for bossi3dj by Codex, November 2026.",
  "CATEGORIES": [
    "Generator"
  ],
  "INPUTS": [
    {
      "NAME": "motionClock",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1000000,
      "DEFAULT": 0
    },
    {
      "NAME": "opposite",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "bodyHue",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "accentHue",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "detail",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0.5
    },
    {
      "NAME": "shape",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0.5
    },
    {
      "NAME": "bass",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "kick",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "snare",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "hats",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "energy",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    },
    {
      "NAME": "width",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0
    }
  ],
  "IMPORTED": {
    "foldLight": {
      "PATH": "FoldLight.png"
    },
    "foldDepth": {
      "PATH": "FoldDepth.png"
    }
  }
}*/
// Sixteen world-Z sections rendered from Fold.fs. Each texel stores real
// studio radiance, coverage and its own local position within the depth section.
const vec3 refEye=vec3(0.51038801,0.15863510,-2.64248238);
const vec3 refForward=vec3(-0.03195926,-0.01196277,0.99941758);
const vec3 refRight=vec3(0.99948910,0.0,0.03196155);
const vec3 refUp=vec3(-0.00038235,0.99992844,0.01195666);
const float refRoll=-0.0870118736;
const float refTime=6.22;
const float refKick=0.088642527;
const float refBass=0.62628032;
const float refSnare=0.0001202831;
const float refHats=0.02071960;
const float refEnergy=0.58;
const vec2 tileSize=vec2(1920.0,1080.0);

float edgeZ(float i) {
    return refEye.z+1.0/mix(1.0/1.48,1.0/17.22,i/16.0);
}

vec3 contourShift(vec3 p,float t,float low,float impact,float snap) {
    float wave=0.70*p.z-0.43*t+1.5*p.x;
    vec2 b=vec2(sin(wave+0.83*p.y),cos(0.93*wave-0.63*p.x));
    b*=0.016+0.044*low+0.014*snap;
    b+=vec2(0.021*sin(0.47*p.z-0.16*t+0.23*p.y),0.014*sin(0.65*p.z+0.13*t));
    return vec3(b,0.035*impact*sin(1.14*p.z-0.34*t+0.67*p.x));
}

vec2 projectReference(vec3 p) {
    vec3 r=p-refEye;
    vec2 unrolled=2.085*vec2(dot(r,refRight),dot(r,refUp))/max(0.20,dot(r,refForward));
    vec2 local=mat2(cos(refRoll),sin(refRoll),-sin(refRoll),cos(refRoll))*unrolled;
    return 0.5+0.5*local/(1.125*vec2(1.77777778,1.0));
}

vec3 deformedPoint(vec3 eye,vec3 rd,float z) {
    vec3 p=eye+rd*((z-eye.z)/rd.z);
    vec3 d=contourShift(p,motionClock,bass,kick,snare)-contourShift(p,refTime,refBass,refKick,refSnare);
    // A localized squeeze crosses the throat; the opposing flank stays in place.
    float left=exp(-1.12*dot(p.xy-vec2(-1.48,0.28),p.xy-vec2(-1.48,0.28)));
    float flank=exp(-0.87*dot(p.xy-vec2(1.50,-0.62),p.xy-vec2(1.50,-0.62)));
    float travel=0.63+0.37*cos(1.14*p.z-0.39*motionClock);
    d.xy+=vec2(0.082,0.037)*left*travel*(kick-refKick);
    d.xy+=vec2(-0.047,0.074)*flank*travel*(snare-refSnare);
    return p-d;
}

vec4 lightAt(float i,vec2 uv) {
    vec2 tile=vec2(mod(i,4.0),floor(i/4.0));
    vec2 inset=clamp(uv,0.5/tileSize,1.0-0.5/tileSize);
    vec4 c=IMG_NORM_PIXEL(foldLight,(tile+inset)/4.0);
    vec2 mask=step(vec2(0.0),uv)*step(uv,vec2(1.0));
    return (mask.x*mask.y)*c;
}

float depthAt(float i,vec2 uv,float alpha) {
    float group=floor(i/3.0);
    vec2 tile=vec2(mod(group,3.0),floor(group/3.0));
    vec2 inset=clamp(uv,0.5/tileSize,1.0-0.5/tileSize);
    vec3 z=IMG_NORM_PIXEL(foldDepth,(tile+inset)/vec2(3.0,2.0)).rgb;
    float channel=mod(i,3.0);
    float encodedZ=channel<0.5 ? z.r : (channel<1.5 ? z.g : z.b);
    // Empty samples hold zero in both the colour alpha and the depth channel.
    return clamp((255.0*encodedZ/max(0.001,alpha)-1.0)/254.0,0.0,1.0);
}

vec3 lamp(float h) {
    vec3 c=clamp(abs(fract(h+vec3(0.0,0.666667,0.333333))*6.0-3.0)-1.0,0.0,1.0);
    return 0.16+0.84*c*c*(3.0-2.0*c);
}

vec3 liveColour(vec3 rgb,vec3 p) {
    float y=dot(rgb,vec3(0.2126,0.7152,0.0722));
    float left=exp(-0.74*dot(p.xy-vec2(-1.43,0.33),p.xy-vec2(-1.43,0.33)));
    float right=exp(-0.58*dot(p.xy-vec2(1.35,-0.50),p.xy-vec2(1.35,-0.50)));
    float sideLight=0.43+0.57*max(0.0,cos(0.81*p.z-0.43*motionClock));
    float key=(kick-refKick)*left*sideLight+(snare-refSnare)*right*(1.0-0.38*sideLight);
    float lip=smoothstep(0.19,0.84,y);
    vec3 bodyTint=mix(vec3(1.0),lamp(bodyHue+0.14),0.88*abs(sin(3.141593*bodyHue)));
    vec3 edgeTint=mix(vec3(1.0),lamp(accentHue+0.16),0.96*abs(sin(3.141593*accentHue)));
    vec3 c=rgb*mix(bodyTint,edgeTint,lip);
    float lift=(0.22+0.28*lip)*key+0.23*(energy-refEnergy)+0.15*(bass-refBass)*left;
    c*=1.0+lift+(detail-0.55)*0.34*(2.0*lip-0.6);
    c+=edgeTint*lip*(1.0-clamp(c,0.0,1.0))*(0.15*(hats-refHats)*right+0.10*key);
    return clamp(c,0.0,1.0);
}

void main() {
    float t=motionClock;
    vec2 s=(2.0*isf_FragNormCoord-1.0)*vec2(RENDERSIZE.x/RENDERSIZE.y,1.0);
    vec3 studioEye=vec3(0.15+0.39*sin(0.13*t+0.37),0.04+0.18*sin(0.18*t-0.4),
                        -2.87+0.58*sin(0.105*t-0.25)+0.44*opposite+0.19*(shape-0.5));
    // A smooth stop keeps the viewpoint inside the captured aperture at any beat speed.
    vec3 delta=studioEye-refEye;
    vec3 limit=vec3(0.31,0.19,0.43);
    vec3 x=delta/limit;
    vec3 fourth=x*x*x*x;
    vec3 eye=refEye+delta/pow(vec3(1.0)+fourth*x*x,vec3(0.166666667));
    vec3 aim=vec3(0.07+0.24*sin(0.085*t+0.50),-0.06+0.14*sin(0.16*t+0.21),4.7);
    vec3 forward=normalize(aim-eye), right=normalize(cross(vec3(0.0,1.0,0.0),forward)),up=cross(forward,right);
    float roll=-0.16+0.11*sin(0.096*t+0.2)+0.19*(width-0.5);
    s=mat2(cos(roll),-sin(roll),sin(roll),cos(roll))*s;
    vec3 rd=normalize(forward*(1.96+0.25*shape)+s.x*right+s.y*up);
    vec3 rgb=vec3(0.0); float visible=1.0;
    for(int layer=0;layer<16;layer++) {
        float i=float(layer), nearZ=edgeZ(i),farZ=edgeZ(i+1.0);
        vec3 p=deformedPoint(eye,rd,(nearZ+farZ)*0.5);
        vec2 uv=projectReference(p);
        vec4 sample0=lightAt(i,uv);
        if(sample0.a>0.002) {
            float z=mix(nearZ,farZ,depthAt(i,uv,sample0.a));
            vec3 surface=deformedPoint(eye,rd,z);
            vec2 corrected=projectReference(surface);
            // Keep silhouettes stable when a subpixel strand enters a new texel.
            vec2 fix=clamp(corrected-uv,-3.0/tileSize,3.0/tileSize);
            vec4 sample1=lightAt(i,uv+fix*smoothstep(0.04,0.70,sample0.a));
            vec3 colour=liveColour(sample1.rgb/max(0.001,sample1.a),surface);
            rgb+=visible*sample1.a*colour;
            visible*=1.0-sample1.a;
            if(visible<0.002) break;
        }
    }
    vec3 fog=mix(vec3(0.0028,0.0047,0.0092),vec3(0.014,0.018,0.023),
                 0.27+0.33*exp(-length(s-vec2(-0.65,0.78))*1.42));
    gl_FragColor=vec4(clamp(rgb+visible*fog,0.0,1.0),1.0);
}
