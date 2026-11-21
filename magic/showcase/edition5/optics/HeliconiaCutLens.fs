/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Heliconia and Cutting Room. A layered night inflorescence and a cutting lathe carving a spiral into black lacquer.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "IMPORTED": {
  "recordLabel": {
   "PATH": "HeliconiaCut-NightOrchardLabel.png"
  }
 },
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
   "NAME": "stemBend",
   "TYPE": "float",
   "MIN": -1.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "tipBend",
   "TYPE": "float",
   "MIN": -1.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "stemVelocity",
   "TYPE": "float",
   "MIN": -1.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "tipVelocity",
   "TYPE": "float",
   "MIN": -1.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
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


// Material studies: Biolapse's Terracotta Drosera, Sensory Seas (Iris van Herpen), glassblower.txt in
// synesthesia-visuals (field normals / environment) and moltenmetal.txt (bent
// reflection bands). Geometry, lighting and both compositions are original.
// Anatomy: Oxford Botanic Garden's Heliconia rostrata (waxy bracts and small
// enclosed flowers). The lacquer study follows the groove/land profile in
// Emily Chase's MTSU lacquer-cutting micrographs.
const float PI = 3.14159265;

vec3 dye(float h, float s, float v) {
    vec3 ramp = clamp(abs(fract(h + vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return v * mix(vec3(1.0),ramp,s);
}
float band(float phase) { return cos(phase); }
float inside(float d) {
    float aa=1.3/RENDERSIZE.y;
    return 1.0-smoothstep(-aa,aa,d);
}
// Reflected forest opening: a cool broad sky card and a warm, narrow field lamp.
// Both are sampled through surface normals, including the wet meniscus.
vec3 nightReflection(vec3 n) {
    vec3 r=reflect(vec3(0.0,0.0,-1.0),n);
    float sky=smoothstep(-0.19,0.41,r.y+0.32*r.x)*smoothstep(-0.54,0.40,-r.x);
    float lamp=exp(-13.0*abs(r.y-0.43*r.x-0.40))*smoothstep(-0.33,0.18,r.x+0.38);
    return dye(bodyHue+0.52,0.52,0.66)*sky + dye(accentHue+0.102,0.39,1.0)*lamp;
}

void canopy(inout vec3 col, vec2 p, vec2 base, vec2 end, float w, float bow, float focus, float seed) {
    vec2 axis=end-base;
    float len=length(axis);
    vec2 u=axis/len, v=vec2(-u.y,u.x);
    float x=dot(p-base,u)/len, a=clamp(x,0.0,1.0);
    float span=pow(max(0.0,sin(PI*a)),0.69)*(1.13-0.27*a);
    float y=dot(p-base,v)/w-bow*sin(PI*a);
    float stripe=(a-0.22*abs(y)+0.047*y*y)*len*35.0 + seed;
    float ribs=0.5+0.5*band(stripe);
    float torn=pow(ribs,5.0)*(0.048+0.11*detail);
    float sd=max((abs(y)-span*(1.0-torn))*w,max(-x,x-1.0)*len);
    float aa=max(1.6/RENDERSIZE.y,focus);
    float mask=1.0-smoothstep(-aa,aa,sd);
    float crossLeaf=clamp(y/max(span,0.04),-1.0,1.0);
    float ridge=exp(-abs(y)*24.0);
    float fold=0.4+0.6*smoothstep(-0.7,0.44,crossLeaf);
    float sheath=0.2+0.8*exp(-1.4*abs(0.31+p.y-0.31*p.x+0.21*seed));
    vec3 skin=dye(bodyHue+0.455+0.021*crossLeaf,0.80,0.28)*(0.22+fold*(0.24+0.45*ribs))*sheath;
    skin+=dye(bodyHue+0.506,0.57,0.54)*sheath*(0.21*ridge+0.15*pow(ribs,5.0)*fold);
    float highlight=pow(0.5+0.5*band(stripe+0.95),4.0);
    float splay=exp(-1.1*abs(0.14+0.72*p.x+p.y));
    float dimple=0.5+0.5*band(2.1*stripe+1.6*a+0.43*sin(y*11.0));
    skin*=0.81+0.19*dimple;
    skin+=dye(bodyHue+0.484,0.55,0.62)*highlight*splay*fold*(0.13+0.20*sheath);
    skin+=dye(bodyHue+0.31,0.79,0.45)*pow(abs(crossLeaf),3.0)*sheath*0.09;
    col=mix(col,skin,mask);
}

vec2 stalk(float a) {
    float slack=a*a*(3.0-1.75*a);
    return vec2(-0.44+0.87*a-0.21*a*a + 0.16*sin(PI*a)
                + (0.26*stemBend+0.027*sin(motionClock*0.21))*slack + 0.22*tipBend*a*a*a,
                1.36-2.76*a);
}

float bractCurve(float a,float rise,float sag,float bend) {
    return rise*a - sag*sin(PI*a) + bend*a*a*(1.4-0.4*a);
}

// Axial vascular bundles fan apart towards the throat. Cross veins anastomose
// between the bundles. The minor field disappears when its spacing is subpixel.
vec3 tissueVeins(vec2 q,float seed) {
    float a=q.x, y=q.y;
    float f=y*(1.0+0.42*a)+0.66*a-0.27*sin(5.3*a+0.44*seed);
    float path=f*14.0+0.55*sin(6.6*a+2.4*y+seed);
    float tube=pow(0.5+0.5*band(path),7.0);
    float braid=pow(0.5+0.5*band(path*3.0+1.4*a+0.28*sin(4.0*y-seed)),10.0);
    float links=pow(0.5+0.5*band(137.0*a-4.2*y+1.6*sin(path)),8.0)
                *(1.0-tube)*smoothstep(-0.31,0.68,band(1.54*path-18.0*a));
    return vec3(tube,braid,links);
}

// Pattern coordinates are anchored in living tissue. Water lenses below read
// this same pigment field again with an inverted, enlarged footprint.
vec3 bractPigment(vec2 q,float seed) {
    float a=q.x, y=q.y;
    float ribs=band(36.0*a-6.2*y+2.1*sin(a*7.0)+seed);
    float vein=band(123.0*a-16.0*y+3.5*ribs+seed);
    float streak=0.5+0.5*band(12.0*a+2.7*y+0.28*ribs+seed);
    float stripe=0.5+0.5*ribs;
    float amber=smoothstep(0.62,0.91,a+0.085*y+0.012*ribs);
    float citron=smoothstep(0.865,0.98,a+0.055*y);
    vec3 vessels=tissueVeins(q,seed);
    float mottling=band(14.0*a+3.6*y+1.4*band(5.0*a-5.1*y+seed));
    float shade=0.76+0.11*streak+0.055*stripe+(0.020+0.016*detail)*vein
                +0.065*mottling-0.15*vessels.x-0.075*detail*vessels.z;
    vec3 tissue=mix(dye(accentHue+0.957,0.94,0.83),dye(accentHue+0.034,0.965,1.0),
                    clamp(0.24+0.34*a+0.23*y+0.17*streak,0.0,1.0));
    tissue=mix(tissue,dye(accentHue+0.103,0.90,1.0),amber);
    float scarlet=smoothstep(-0.68,0.74,mottling+0.24*y-0.50+0.24*a);
    tissue=mix(tissue,dye(accentHue+0.926,0.85,0.61),0.31*scarlet*(1.0-amber));
    tissue=mix(tissue,dye(bodyHue+0.205,0.78,0.79),citron);
    return tissue*shade + dye(accentHue+0.066,0.84,0.68)*vessels.y*(0.046+0.064*detail);
}

// Actual turned front lip, shared with the inverted field inside the near drop.
float rolledLip(float a,float span,float top,float yaw,float side,float vel) {
    float open=smoothstep(0.015,0.30,a)*(1.0-smoothstep(0.64,0.96,a));
    return top-span*open*(0.61+0.31*yaw+0.11*shape+side*vel);
}

void dew(inout vec3 material,vec2 q,vec2 center,vec2 scale,float rad,float seed,
         vec3 n,float side,float yaw,float vel,float nearDrop) {
    vec2 g=(q-center)*scale/rad;
    // Water sags downhill and pulls into a tighter contact angle above.
    g.y*=0.95-0.048*nearDrop;
    g.x-=nearDrop*0.065*(1.0-clamp(g.y*g.y,0.0,1.0));
    g.x*=1.0+nearDrop*0.095*clamp(g.y,-1.0,1.0);
    float d=length(g), edge=(d-1.0)*rad;
    float mask=inside(edge);
    if(d<1.55) {
        float height=sqrt(max(0.001,1.0-min(1.0,d*d)));
        vec2 screenG=vec2(side*g.x,g.y);
        vec3 normal=normalize(vec3(screenG,0.38+0.90*height)+vec3(0.24*n.xy,0.0));
        vec2 bent=center-g*(1.14+0.81*height)*rad/scale;
        float a=clamp(bent.x,0.0,1.0);
        float span=pow(max(0.0,sin(PI*a)),0.70)*(1.42-0.87*a);
        float top=span*(0.77+0.09*sin(4.0*a+seed));
        float lip=rolledLip(a,span,top,yaw,side,vel);
        // An inverted ray crosses from the lit near wall to the rear dark cup.
        // The thin illuminated contour moves through the bead as the bract opens.
        float fromRim=(bent.y-lip)*scale.y;
        float behind=smoothstep(-0.006,0.006,fromRim);
        vec3 through=bractPigment(bent,seed)*mix(0.85,0.20,behind);
        float farWall=smoothstep(0.1,0.95,(bent.y-lip)/max(0.025,top-lip));
        through+=dye(accentHue+0.035,0.84,0.65)*farWall*behind;
        float lipImage=exp(-abs(fromRim)*103.0)*(0.69+0.31*smoothstep(0.20,0.67,a));
        through+=dye(accentHue+0.103,0.34,1.0)*lipImage*(0.46+0.52*nearDrop);
        float caustic=exp(-8.8*abs(d-0.80))*smoothstep(-0.06,0.84,dot(screenG,vec2(0.69,-0.73)));
        vec2 glint=screenG-vec2(-0.33,0.40)+0.12*n.xy;
        float core=exp(-dot(glint,glint)*77.0);
        float lampHalo=exp(-dot(glint,glint)*12.5);
        float fresnel=pow(1.0-height,2.1);
        vec3 lens=through*(0.65+0.34*height)+nightReflection(normal)*(0.055+0.57*fresnel)
                  +dye(accentHue+0.083,0.46,1.0)*caustic*(0.30+0.21*nearDrop);
        lens+=vec3(1.0,0.89,0.72)*(1.24*core+0.17*lampHalo);
        float ringShadow=exp(-length((screenG-vec2(0.14,-0.27))*vec2(0.92,1.20))*2.1);
        material*=1.0-0.39*ringShadow;
        material=mix(material,lens,mask);
    }
}

// The true flowers are partly hidden by the forward lip. A local tubular
// profile returns a lit straw-coloured sepal with a darker closed seam.
void sepal(inout vec3 wall,vec2 uv,vec2 base,vec2 end,float radius,float seed) {
    vec2 line=end-base;
    float u=clamp(dot(uv-base,line)/dot(line,line),0.0,1.0);
    vec2 local=uv-base-line*u;
    float flute=dot(local,normalize(vec2(-line.y,line.x)))/radius;
    float form=radius*(0.24+0.76*pow(max(0.0,sin(PI*u)),0.48));
    float edge=length(local)-form;
    float curved=sqrt(max(0.0,1.0-pow(min(1.0,abs(flute)),2.0)));
    float seam=exp(-13.0*abs(flute+0.23-0.20*u));
    float veins=0.5+0.5*band(49.0*u-1.7*flute+seed);
    vec3 skin=mix(dye(bodyHue+0.215,0.85,0.27),dye(accentHue+0.124,0.49,0.96),0.17+0.80*u);
    skin*=0.43+0.37*curved+0.22*max(0.0,flute)+0.08*veins;
    skin*=1.0-0.34*seam;
    wall*=1.0-0.42*(1.0-smoothstep(-0.012,0.038,edge));
    wall=mix(wall,skin,inside(edge));
}

// A short chain of condensed water follows the channel along one vein. Each
// bead has a contact shadow, a refracted vein and a subdued sky reflection.
void beadChain(inout vec3 tissue,vec2 q,vec2 scale,vec3 sunward,float side,float seed) {
    float span=smoothstep(0.19,0.24,q.x)*(1.0-smoothstep(0.61,0.69,q.x));
    float cell=floor(q.x*26.5+seed);
    float variation=0.5+0.5*sin(cell*4.23+seed);
    float exposure=0.5+0.5*sin(cell*1.61+2.43*seed);
    span*=smoothstep(0.12,0.53,exposure)*smoothstep(-0.80,-0.13,sin(35.0*q.x+seed));
    float centerX=(cell+0.23+0.46*variation-seed)/26.5;
    float centerY=-0.65+0.34*centerX+0.073*sin(8.9*centerX+seed)+0.039*sin(cell*2.71);
    float radius=0.004+(0.010+0.005*detail)*variation*variation;
    vec2 g=(q-vec2(centerX,centerY))*scale/radius;
    float d=length(g);
    if(d<2.0 && span>0.0) {
        vec2 norm=vec2(g.x*side+0.14*g.y*sin(cell),g.y*(0.85+0.14*variation));
        float height=sqrt(max(0.01,1.0-min(1.0,d*d)));
        vec3 h=normalize(vec3(norm,0.5+0.68*height)+vec3(sunward.xy*0.22,0.0));
        float hot=dot(normalize(vec3(-0.32,0.42,1.0)),h);
        float glint=(0.18+0.29*exposure)*pow(max(0.0,hot),22.0+22.0*variation);
        float caustic=exp(-8.0*abs(0.72-d))*smoothstep(-0.08,0.6,dot(norm,vec2(0.51,-0.86)));
        vec2 ray=vec2(centerX,centerY)-g*radius*(1.1+0.37*height)/scale;
        vec3 substrate=bractPigment(ray,seed);
        vec3 water=substrate*(0.28+0.19*height)+nightReflection(h)*0.13
                  +dye(accentHue+0.10,0.30,1.0)*(glint+0.22*caustic);
        tissue*=1.0-0.19*span*exp(-2.1*length(g-vec2(0.17,-0.29)));
        tissue=mix(tissue,water,inside((d-1.0)*radius)*span);
    }
}

// The wax shell is a continuous local relief. Sample its slopes explicitly
// so walls and drops stay stable when their silhouettes cross the matte.
vec2 bractRelief(vec2 uv,float h,float yaw,float side,float vel,float seed) {
    float a=uv.x, y=uv.y, s=sin(PI*a);
    float span=pow(max(0.0,s),.70)*(1.42-.87*a);
    float low=-span*(.99+.08*s);
    float top=span*(.77+.09*sin(4.0*a+seed));
    float rim=rolledLip(a,span,top,yaw,side,vel);
    float frontU=clamp((y-low)/max(.035,rim-low),0.0,1.0);
    float mid=2.0*frontU-1.0, arch=sqrt(max(.008,1.0-mid*mid));
    float ribs=band(39.0*a-7.0*y+1.6*sin(6.0*a)+seed);
    float taut=sin(12.0*a+2.0*y+seed)*s;
    vec3 veins=tissueVeins(uv,seed);
    float crown=h*span*(.22+(.78+.075*taut)*arch+.17*mid)
               +.006*span*ribs+.0052*span*veins.x+.0014*veins.y;
    float backU=clamp((y-rim)/max(.045,top-rim),0.0,1.0);
    float recess=h*span*(.09-.94*sin(PI*backU)*(.79+.21*s)-.19*backU)+.0013*ribs;
    return vec2(crown,recess);
}

void bract(inout vec3 col,vec2 p,float attach,float side,float len,float h,
           float rise,float sag,float yaw,float seed) {
    vec2 base=stalk(attach);
    float sway=0.26*stemBend*attach+0.44*tipBend*(0.35+0.65*attach);
    float vel=0.11*stemVelocity*attach+0.15*tipVelocity;
    float stretch=len*(0.93+0.10*shape+0.025*width)+0.067*side*tipBend;
    float bend=side*(sway+0.036*sin(motionClock*0.38+seed)) + 0.027*bass;
    float raw=side*(p.x-base.x)/stretch, a=clamp(raw,0.0,1.0);
    float curve=bractCurve(a,rise,sag,bend);
    float y=(p.y-base.y-curve)/h;
    float span=pow(max(0.0,sin(PI*a)),0.70)*(1.42-0.87*a);
    float bottom=-span*(0.99+0.08*sin(PI*a));
    float top=span*(0.77+0.09*sin(4.0*a+seed));
    float opening=smoothstep(0.015,0.30,a)*(1.0-smoothstep(0.64,0.96,a));
    float rim=rolledLip(a,span,top,yaw,side,vel);
    float sd=max(max((bottom-y)*h,(y-top)*h),max(-raw,raw-1.0)*stretch);
    float aa=1.6/RENDERSIZE.y;
    // The higher bract shades lower foliage beneath it, with softening at its tip.
    float shadow=max(max((bottom-(y+0.18))*h,((y+0.18)-top)*h),max(-raw,raw-1.0)*stretch);
    col*=1.0-0.38*(1.0-smoothstep(-0.015,0.093,shadow));
    float localBack=exp(-max(0.0,sd)*95.0)*opening*smoothstep(rim,top+0.08,y);
    col+=dye(accentHue+0.078,0.89,0.70)*localBack*(0.11+0.08*hats);
    float height=max(0.035,rim-bottom), frontU=clamp((y-bottom)/height,0.0,1.0);
    float t=frontU*2.0-1.0;
    float arch=sqrt(max(0.008,1.0-t*t));
    if(sd>0.028) return;
    float bulk=h*span;
    vec3 vessels=tissueVeins(vec2(a,y),seed);
    float backU=clamp((y-rim)/max(.045,top-rim),0.0,1.0);
    float throat=(y-rim)*h;
    float casting=exp(-max(throat,0.0)/(.018+.075*span))*(1.0-backU);
    float thickness=bulk*arch*(1.07-.45*a);
    float throughWall=exp(-7.3*max(0.0,thickness))*(.28+.72*smoothstep(.20,.88,a));
    float ds=2.0/RENDERSIZE.y;
    float ax=clamp(a+ds*side/stretch,0.0,1.0);
    float ys=y-(bractCurve(ax,rise,sag,bend)-curve)/h;
    vec2 z=bractRelief(vec2(a,y),h,yaw,side,vel,seed);
    vec2 dx=(bractRelief(vec2(ax,ys),h,yaw,side,vel,seed)-z)/ds;
    vec2 dy=(bractRelief(vec2(a,y+ds/h),h,yaw,side,vel,seed)-z)/ds;
    vec3 outerN=normalize(vec3(-dx.x,-dy.x,1.0)), innerN=normalize(vec3(-dx.y,-dy.y,1.0));
    float openFace=smoothstep(-aa,aa,(y-rim)*h);
    vec3 key=normalize(vec3(-0.62,0.76,0.48));
    float direct=max(dot(outerN,key),0.0);
    float bounce=0.5+0.5*max(0.0,outerN.y);
    vec3 pig=bractPigment(vec2(a,y),seed);
    vec3 outer=pig*(0.14+0.81*direct+0.17*arch+0.08*bounce);
    vec3 refl=nightReflection(outerN);
    outer+=refl*(0.10+0.25*pow(1.0-outerN.z,1.7))*(0.66+0.27*detail+0.14*snare);
    float wax=pow(max(0.0,dot(outerN,normalize(key+vec3(0.0,0.0,1.0)))),26.0);
    outer+=vec3(1.0,0.76,0.51)*wax*(0.39+0.10*kick);
    float redScatter=throughWall*(1.0-0.46*vessels.x-0.18*vessels.y);
    outer+=dye(accentHue+0.068,0.90,0.95)*redScatter*(0.23+0.16*direct);
    outer+=dye(bodyHue+0.52,0.35,0.61)*pow(max(0.0,1.0-outerN.z),2.0)
           *(0.08+0.18*smoothstep(0.13,0.86,outerN.y));
    // The unlit cavity is deepest just behind the front rolled lip. The far
    // wall and the rolled edges receive light independently from the cupped face.
    float daylight=smoothstep(0.12,0.99,backU);
    vec3 inner=pig*(0.047+0.50*daylight*max(0.0,dot(innerN,key))+0.14*daylight);
    inner+=dye(accentHue+0.049,0.96,0.62)*daylight*daylight;
    inner*=1.0-0.65*casting;
    inner+=dye(accentHue+0.073,0.95,0.78)*throughWall*daylight*(0.22-0.12*vessels.x);
    // Pale flowers nest against the back wall of two of the nearest cups.
    if(seed>1.3 && seed<3.0 && raw>0.14 && raw<0.54 && openFace>0.0) {
        vec2 uv=vec2(a*stretch,y*h);
        float f=seed>2.0 ? 1.0 : 0.76;
        sepal(inner,uv,vec2(0.17*stretch,-0.41*h),vec2(0.325*stretch,0.38*h*f),0.027*f,seed);
        sepal(inner,uv,vec2(0.22*stretch,-0.33*h),vec2(0.425*stretch,0.34*h*f),0.032*f,seed+2.1);
    }
    float lip=exp(-abs(y-rim)*h*115.0)*opening;
    float farEdge=exp(-abs(y-top)*h*107.0)*smoothstep(0.12,0.91,a);
    vec3 tissue=mix(outer,inner,openFace);
    tissue+=dye(accentHue+0.079,0.77,1.0)*(lip*(0.31+0.39*smoothstep(0.25,0.85,a))+0.75*farEdge);
    // Cross-section through a turned-over lip: front shadow, fleshy curl,
    // and a narrow, cool wax specular share one geometric contour.
    float rollR=(0.010+0.014*span)*opening;
    float rollT=clamp((throat+0.65*rollR)/max(rollR,0.001),-1.0,1.0);
    float rollBody=(1.0-smoothstep(0.75,1.0,abs(rollT)))*opening;
    vec3 rollHue=mix(pig,dye(accentHue+0.074,0.86,0.91),0.28+0.31*a);
    float rollNormal=sqrt(max(0.0,1.0-rollT*rollT));
    vec3 rolled=rollHue*(0.33+0.71*rollNormal+0.24*rollT)
                +dye(accentHue+0.12,0.42,0.99)*exp(-13.0*abs(rollT-0.39))*(0.20+0.26*a);
    tissue=mix(tissue,rolled,0.83*rollBody);
    float litSide=smoothstep(-0.66,0.58,outerN.x+0.17*outerN.y);
    tissue+=dye(accentHue+0.064,0.89,0.83)*pow(1.0-arch,2.0)*litSide*(1.0-openFace)*(0.24+0.14*energy);
    // A few large drops sit on the near, wax-coated faces. Coordinates, shadow
    // and refracted rib detail move with their own bract.
    vec2 lensScale=vec2(stretch,h);
    vec2 q=vec2(a,y);
    if(seed>2.0 && seed<3.0) {
        beadChain(tissue,q,lensScale,outerN,side,seed);
        dew(tissue,q,vec2(0.385,-0.40),lensScale,0.070,seed,outerN,side,yaw,vel,1.0);
    } else if(seed>3.0 && seed<4.0) {
        dew(tissue,q,vec2(0.51,-0.43),lensScale,0.039,seed,outerN,side,yaw,vel,0.0);
    } else if(seed>1.2 && seed<2.0) {
        dew(tissue,q,vec2(0.60,-0.20),lensScale,0.025,seed,outerN,side,yaw,vel,0.0);
    }
    col=mix(col,tissue,1.0-smoothstep(-aa,aa,sd));
}

// A partially turned bract behind the main cup. Its shadowed lip disappears
// behind the near wall, then emerges at a different angle below the front edge.
void rearBract(inout vec3 col,vec2 p) {
    vec2 base=stalk(0.49)+vec2(-0.04,0.01);
    float a=(p.x-base.x)/1.04;
    if(a<0.0 || a>1.0) return;
    float arch=pow(max(0.0,sin(PI*a)),0.70);
    float y=(p.y-base.y-0.11*a+0.20*sin(PI*a)-0.16*tipBend*a*a)/0.26;
    float t=y/max(0.017,arch);
    float sd=max((abs(y)-arch)*0.26,max(-a,a-1.0));
    float soft=0.008+0.005*a;
    float side=sqrt(max(0.015,1.0-min(1.0,t*t)));
    float ridge=exp(-14.0*abs(t-0.34));
    float crease=exp(-8.0*abs(t-0.51));
    vec3 back=bractPigment(vec2(a,y),5.85)*(0.10+0.37*side+0.14*smoothstep(-0.35,0.85,t));
    back*=1.0-0.62*crease;
    back+=dye(accentHue+0.075,0.76,0.89)*(0.36*ridge+0.39*exp(-12.0*abs(t-0.92)))*arch;
    col=mix(col,back,1.0-smoothstep(-soft,soft,sd));
}

vec3 heliconia(vec2 p) {
    float wind=0.042*sin(0.17*motionClock);
    vec2 back=p+vec2(wind,0.015*stemBend);
    float opening=exp(-length((back-vec2(-0.88,0.56))*vec2(1.5,1.65)));
    vec3 col=dye(bodyHue+0.57,0.68,0.044)+dye(bodyHue+0.465,0.67,0.22)*opening;
    float trunks=abs(sin(4.0*back.x-0.47*back.y+0.35*sin(3.4*back.y)));
    col*=0.57+0.43*smoothstep(0.11,0.69,trunks);
    // Defocused back leaves cross at a different depth from the spring-driven
    // raceme. Their broad blades only catch light where the canopy opens.
    vec2 distant=back+vec2(0.056*sin(motionClock*0.11),0.027*cos(motionClock*0.15));
    canopy(col,distant,vec2(-1.48,1.58),vec2(-0.62,-0.78),0.34,-0.68,0.069,2.86);
    canopy(col,distant,vec2(0.77,1.60),vec2(1.56,-0.01),0.26,0.82,0.055,0.92);
    canopy(col,back,vec2(-2.1,-1.41),vec2(-0.40,0.98),0.45,0.87,0.041,0.31);
    canopy(col,back,vec2(1.9,-1.18),vec2(0.87,1.34),0.43,-0.47,0.030,1.27);
    canopy(col,p,vec2(-2.24,0.29),vec2(-0.45,0.76),0.30,0.73,0.010,0.77);
    canopy(col,p,vec2(2.31,-0.76),vec2(0.54,-0.21+wind),0.50,-0.41,0.017,1.78);
    float z=clamp((1.36-p.y)/2.76,0.0,1.0);
    vec2 stem=stalk(z);
    float r=mix(0.066,0.020,z), sx=(p.x-stem.x)/r;
    float shaft=inside(abs(p.x-stem.x)-r);
    float rounded=sqrt(max(0.003,1.0-min(1.0,sx*sx)));
    float seam=0.5+0.5*band(38.0*p.y+3.8*sx);
    vec3 stalkColor=mix(dye(bodyHue+0.265,0.81,0.26),dye(accentHue+0.015,0.80,0.36),0.27+0.38*z);
    stalkColor*=0.24+0.65*max(0.0,0.66*rounded-0.66*sx)+0.11*seam;
    stalkColor+=dye(accentHue+0.098,0.60,0.64)*exp(-14.0*abs(sx+0.52));
    col=mix(col,stalkColor,shaft);
    // The off-axis raceme crosses the lens at different depths. The largest
    // cups turn towards camera; the back one is shorter and its throat narrows.
    bract(col,p,0.085, 1.0,0.91,0.22,0.22,0.18,0.31,0.52);
    bract(col,p,0.225,-1.0,1.23,0.29,0.36,0.26,0.72,1.43);
    rearBract(col,p);
    bract(col,p,0.390, 1.0,1.48,0.37,0.48,0.31,0.96,2.67);
    bract(col,p,0.585,-1.0,1.08,0.34,0.15,0.21,0.66,3.72);
    bract(col,p,0.745, 1.0,0.84,0.25,0.28,0.18,0.47,4.39);
    bract(col,p,0.858,-1.0,0.56,0.18,0.14,0.10,0.25,5.07);
    // Foreground leaf crosses only the frame edge, leaving the focal bracts clear.
    vec2 front=p+vec2(0.037*sin(motionClock*0.19)+0.022*stemBend,0.0);
    if(p.x < -0.94 && p.y < 0.26) {
        canopy(col,front,vec2(-2.55,-1.45),vec2(-1.09,0.03),0.30,0.57,0.035,2.25);
    }
    return col*(0.97+0.07*energy);
}

struct Hit { float t; float mat; vec3 n; };

void cylinder(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float material,inout Hit hit) {
    vec3 axis=b-a;
    float len=length(axis);
    axis/=len;
    vec3 oc=ro-a;
    float du=dot(rd,axis), ou=dot(oc,axis);
    vec3 d=rd-axis*du, o=oc-axis*ou;
    float aa=max(dot(d,d),0.00001), bb=dot(o,d), disc=bb*bb-aa*(dot(o,o)-radius*radius);
    if(disc>=0.0){
        float t=(-bb-sqrt(disc))/aa;
        float u=ou+t*du;
        if(t>0.001 && t<hit.t && u>=0.0 && u<=len){
            hit.t=t; hit.mat=material; hit.n=normalize(o+t*d);
        }
    }
    if(abs(du)>0.0001){
        float cap=du<0.0 ? len : 0.0;
        float t=(cap-ou)/du;
        vec3 v=o+t*d;
        if(t>0.001 && t<hit.t && dot(v,v)<radius*radius){
            hit.t=t; hit.mat=material; hit.n=du<0.0 ? axis : -axis;
        }
    }
}

void casing(vec3 ro,vec3 rd,vec3 center,vec3 span,float yaw,float material,inout Hit h) {
    mat2 m=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw));
    vec3 o=ro-center, d=rd;
    o.xz=m*o.xz; d.xz=m*d.xz;
    vec3 inv=vec3(d.x<0.0?-1.0:1.0,d.y<0.0?-1.0:1.0,d.z<0.0?-1.0:1.0)/max(abs(d),vec3(0.00001));
    vec3 entry=-o*inv-span*abs(inv), leave=-o*inv+span*abs(inv);
    float t=max(entry.x,max(entry.y,entry.z));
    if(t>0.001 && t<h.t && t<min(leave.x,min(leave.y,leave.z))){
        vec3 q=o+d*t;
        vec3 bevel=sign(q)*max(abs(q)-span+vec3(0.013),vec3(0.0));
        vec3 n=normalize(bevel);
        n.xz=vec2(dot(n.xz,m[0]),dot(n.xz,m[1]));
        h.t=t; h.mat=material; h.n=n;
    }
}

float segmentDistance(vec2 p,vec2 a,vec2 b) {
    vec2 axis=b-a;
    return length(p-a-axis*clamp(dot(p-a,axis)/max(0.00001,dot(axis,axis)),0.0,1.0));
}

vec2 castPlane(vec3 object,vec3 light) {
    return object.xz-object.y*light.xz/light.y;
}

float oval(vec2 p,vec2 center,vec2 scale,float softness) {
    return 1.0-smoothstep(1.0-softness,1.0+softness,length((p-center)/scale));
}

vec3 cuttingRoom(vec2 screen) {
    // Low enough to show the platter lip, high enough for spindle, stylus and
    // their shadows to register as three distinct points in depth.
    float time=mod(motionClock, 180.0);
    float tilt=-0.085 + 0.026*sin(time*0.1396);
    vec2 p=mat2(cos(tilt),-sin(tilt),sin(tilt),cos(tilt))*screen;
    vec3 eye=vec3(0.56+0.18*sin(time*0.1396),1.49,2.29);
    vec3 front=normalize(vec3(0.075,0.032,0.16)-eye);
    vec3 right=normalize(cross(front,vec3(0.0,1.0,0.0)));
    vec3 up=cross(right,front);
    vec3 ray=normalize(front*(2.38+0.19*shape) + p.x*right + p.y*up);
    vec2 center=vec2(-0.44,-0.02);
    Hit hit;
    hit.t=18.0; hit.mat=0.0; hit.n=vec3(0.0,1.0,0.0);
    if(ray.y < -0.00001) hit.t=min(hit.t,(-0.174-eye.y)/ray.y);
    cylinder(eye,ray,vec3(center.x,-0.155,center.y),vec3(center.x,-0.026,center.y),1.48,1.0,hit);
    cylinder(eye,ray,vec3(center.x,-0.027,center.y),vec3(center.x,0.001,center.y),1.445,2.0,hit);
    cylinder(eye,ray,vec3(center.x,0.001,center.y),vec3(center.x,0.065,center.y),0.067,3.0,hit);
    cylinder(eye,ray,vec3(center.x,0.065,center.y),vec3(center.x,0.18,center.y),0.027,3.0,hit);
    // The deck's gimbal fixes the arm length and the diamond runs in the
    // record plane. Eccentricity moves the pickup laterally by a few pixels.
    float angularSpeed=PI*40.0/36.0; // 33 1/3 RPM at the nominal show clock.
    float spin=time*angularSpeed;
    vec3 post=vec3(1.43,-0.171,-0.65);
    vec3 pivot=post+vec3(0.0,0.505,0.0);
    float sweep=0.009*sin(spin)+0.026*sin(time*0.10472);
    float sweepAngle=-0.69+sweep;
    vec2 forward=vec2(-cos(sweepAngle),-sin(sweepAngle));
    vec2 crossArm=vec2(forward.y,-forward.x);
    vec3 tip=vec3(pivot.x+1.32*forward.x,0.004,pivot.z+1.32*forward.y);
    vec3 head=tip+vec3(-0.042*forward.x,0.105,-0.042*forward.y);
    vec3 neck=tip+vec3(-0.195*forward.x,0.171,-0.195*forward.y);
    vec3 boss=head;
    vec3 collet=tip+vec3(0.036,0.069,-0.015);
    cylinder(eye,ray,post,post+vec3(0.0,0.082,0.0),0.234,4.0,hit);
    cylinder(eye,ray,post+vec3(0.0,0.081,0.0),pivot,0.113,3.0,hit);
    cylinder(eye,ray,pivot-vec3(0.0,0.065,0.0),pivot+vec3(0.0,0.096,0.0),0.145,4.0,hit);
    cylinder(eye,ray,pivot-vec3(0.0,0.012,0.0),pivot+vec3(0.0,0.017,0.0),0.161,5.0,hit);
    vec3 counter=pivot-vec3(forward.x,-0.01,forward.y)*0.29;
    cylinder(eye,ray,pivot,counter,0.039,3.0,hit);
    cylinder(eye,ray,counter-vec3(forward.x,-0.01,forward.y)*0.07,
             counter+vec3(forward.x,-0.01,forward.y)*0.098,0.107,5.0,hit);
    vec3 prior=pivot;
    for(int j=1;j<=9;j++){
        float u=float(j)/9.0;
        float sideways=0.148*sin(PI*u)*cos(PI*(u-.37));
        vec3 next=mix(pivot,neck,u)+vec3(crossArm.x,0.0,crossArm.y)*sideways;
        cylinder(eye,ray,prior,next,0.033+0.010*(1.0-u),3.0,hit);
        prior=next;
    }
    cylinder(eye,ray,neck,head,0.041,5.0,hit);
    float yaw=atan(-forward.y,forward.x);
    casing(eye,ray,head,vec3(0.126,0.037,0.074),yaw,4.0,hit);
    casing(eye,ray,head+vec3(0.0,0.040,0.0),vec3(0.137,0.012,0.077),yaw,3.0,hit);
    casing(eye,ray,head-vec3(0.0,0.041,0.0),vec3(0.062,0.029,0.055),yaw,5.0,hit);
    cylinder(eye,ray,tip,mix(tip,collet,.31),0.010,8.0,hit);
    cylinder(eye,ray,mix(tip,collet,.29),collet,.013,3.0,hit);
    for(int j=0;j<2;j++){
        float side=2.0*float(j)-1.0;
        vec3 bolt=head+vec3(crossArm.x*side*.057,.049,crossArm.y*side*.057);
        cylinder(eye,ray,bolt,bolt+vec3(0.0,.013,0.0),.012,5.0,hit);
        // Individual signal cables emerge behind the headshell.
        vec3 cable=head-vec3(forward.x,0.0,forward.y)*.10
                       +vec3(crossArm.x,0.0,crossArm.y)*side*.036;
        vec3 terminal=mix(head,neck,.78)+vec3(crossArm.x,0.0,crossArm.y)*side*.026;
        vec3 slack=mix(cable,terminal,.51)-vec3(0.0,.032,0.0);
        cylinder(eye,ray,cable,slack,.006,6.0,hit);
        cylinder(eye,ray,slack,terminal,.006,6.0,hit);
    }
    // A narrow meter bridge and recessed shoulder stay in the scene at a
    // wide lens. The platter and its supporting chassis have distinct height.
    casing(eye,ray,vec3(1.63,-.105,.93),vec3(.42,.097,.212),-.12,9.0,hit);
    casing(eye,ray,vec3(1.61,-.004,.94),vec3(.285,.009,.114),-.12,10.0,hit);
    casing(eye,ray,vec3(-.66,-.178,1.62),vec3(2.8,.106,.132),0.0,4.0,hit);
    cylinder(eye,ray,vec3(1.92,-.16,.35),vec3(1.92,-.081,.35),.128,9.0,hit);
    casing(eye,ray,vec3(-1.29,-.032,-1.79),vec3(.90,.191,.205),-.10,4.0,hit);
    casing(eye,ray,vec3(-1.36,.161,-1.75),vec3(.78,.013,.126),-.10,9.0,hit);
    casing(eye,ray,vec3(.47,-.046,-1.62),vec3(.74,.139,.077),.032,9.0,hit);
    vec3 pos=eye+ray*hit.t;
    vec2 lp=pos.xz-center;
    float r=length(lp);
    vec3 n=hit.n;
    vec3 light=normalize(vec3(-0.45,0.79,-0.39));
    vec3 warm=dye(accentHue+0.095,0.53,0.98);
    vec3 blue=dye(bodyHue+0.59,0.56,0.78);
    vec3 enamel=dye(bodyHue+0.61,0.32,0.23);
    float coolness=smoothstep(.24,.83,shape);
    warm=mix(warm,mix(vec3(.72,.83,.92),warm,.30),coolness);
    blue=mix(blue,vec3(.54,.69,.85),coolness*.70);

    vec3 color;
    if(hit.mat<0.5){
        float deck=0.40+0.60*exp(-1.7*length(pos.xz-vec2(0.85,0.35)));
        float reflection=exp(-5.2*abs(0.52*pos.x+0.77*pos.z-1.06));
        color=enamel*deck*(0.73+0.04*band(pos.x*95.0+3.0*pos.z))+warm*0.18*reflection;
        color*=0.55+0.45*smoothstep(1.36,1.80,length(pos.xz-center-vec2(0.09,0.10)));
        color*=0.50+0.50*smoothstep(0.18,0.63,length((pos.xz-post.xz-vec2(0.11,0.13))*vec2(1.0,0.80)));
        // A recessed panel seam, pressed lip and fastener belong to the
        // enamel bed underneath the platter. A practical light rakes the seam.
        float bedSeam=abs(pos.z-0.94+0.12*pos.x);
        color*=1.0-0.57*exp(-105.0*bedSeam);
        color+=warm*0.13*exp(-112.0*abs(bedSeam-0.016));
        vec2 screw=pos.xz-vec2(1.28,0.94);
        float screwHead=oval(screw,vec2(0.0),vec2(0.059),0.10);
        float screwSlot=exp(-135.0*abs(screw.y+0.43*screw.x));
        color=mix(color,blue*0.29+warm*0.19*(1.0-screwSlot),screwHead);
        if(hit.t>12.0) color=mix(color,blue*0.11,smoothstep(12.0,18.0,hit.t));
    } else if(hit.mat>1.5 && hit.mat<2.5 && n.y>0.9){
        vec2 radial=lp/max(r,0.001), tangent=vec2(-radial.y,radial.x);
        float angle=atan(lp.y,lp.x)-spin;
        float pitch=403.0+182.0*detail;
        // One continuous spiral, with a visibly modulated groove wall only
        // outside the cutter. Its footprint is radial and seam-independent.
        float waviness=0.0017*sin(11.0*angle+17.0*r)+0.0009*sin(19.0*angle-26.0*r);
        float spiral=(r+waviness)*pitch-angle;
        float worldPixel=2.0*hit.t/(RENDERSIZE.y*(2.38+.19*shape));
        float slope=abs(dot(radial,normalize(ray.xz)));
        float footprint=worldPixel*(pitch*mix(1.0,1.0/max(.23,-ray.y),slope)+1.0/max(.1,r));
        float groove=cos(spiral)*(1.0-smoothstep(0.78,2.85,footprint));
        float burr=cos(spiral*2.0+0.7)*(1.0-smoothstep(0.62,2.6,2.0*footprint));
        float cutRadius=length(tip.xz-center);
        float pressed=smoothstep(.372,.392,r);
        float mark=exp(-132.0*abs(r-cutRadius));
        // The tool's V-section spreads the reflected inspection strip along
        // the groove normal. The flat land reflects the same room as a mirror.
        vec3 halfVector=normalize(light-ray);
        float across=dot(tangent,halfVector.xz);
        float broad=exp(-21.0*across*across);
        float sharp=exp(-165.0*across*across);
        vec2 coolDirection=normalize(vec2(0.76,-0.55));
        float cool=pow(abs(dot(radial,coolDirection)),17.0);
        float masterBand=0.67+0.33*smoothstep(-0.86,-0.29,band(49.0*r+2.1*sin(12.0*r)));
        float materialAngle=2.0*angle+3.5*r;
        float coating=0.50+0.50*cos(materialAngle+0.31*sin(3.0*angle));
        vec2 microTilt=vec2(0.012*cos(angle)*sin(1.7*r),0.008*sin(angle-r));
        vec3 optical=reflect(ray,normalize(vec3(microTilt.x,1.0,microTilt.y)));
        float lightCard=exp(-11.0*abs(optical.x+0.41*optical.z-0.45))
                        *smoothstep(-0.73,0.25,optical.z+0.58);
        float window=exp(-6.0*abs(optical.z+0.35*optical.x+0.86));
        float fresnel=0.18+0.82*pow(1.0-abs(ray.y),3.0);
        vec3 lacquer=dye(bodyHue+0.62,0.49,0.056)+enamel*(0.08+0.27*coating);
        vec3 blank=lacquer+warm*lightCard*(0.17+0.79*fresnel)+blue*window*0.46;
        blank+=blue*(0.066+0.11*coating)*cool;
        // The uncut inner lacquer carries shallow polishing arcs. Grazing
        // cool light reveals only the sectors turning towards the room card.
        float polish=band(87.0*r+0.33*sin(2.0*angle+9.0*r));
        float stria=band(238.0*r+0.29*cos(3.0*angle+7.0*r));
        float arcGate=pow(max(0.0,0.67*coating+0.33*cool),2.0);
        blank+=blue*arcGate*(0.07+0.081*polish+0.027*stria);
        float keel=segmentDistance(pos.xz,tip.xz,tip.xz+vec2(-0.26,-0.11));
        float bendCard=abs(length((pos.xz-tip.xz-vec2(-0.17,0.45))*vec2(0.74,1.0))-0.465);
        float underlight=exp(-24.0*bendCard)*exp(-1.95*length(pos.xz-tip.xz));
        blank+=mix(blue,warm,0.27)*(0.24*underlight+0.10*exp(-38.0*keel));
        float cutFace=masterBand*(0.92+0.29*groove+0.073*burr);
        vec3 engraved=lacquer*(0.88+0.27*groove)
            +warm*cutFace*(0.10*broad+0.61*sharp+0.08*snare*sharp)
            +blue*cool*(0.20+0.18*groove+0.06*hats)
            +warm*lightCard*(0.12+0.27*fresnel)+blue*0.12*window;
        color=mix(blank,engraved,pressed);
        color+=warm*mark*(0.18+0.22*sharp)+warm*(0.24+0.14*coating)*exp(-94.0*abs(r-1.427));
        // Edge of the moving cutter carriage reflected at its real height.
        if(ray.y < -0.04) {
            vec3 mirrored=reflect(ray,vec3(0.0,1.0,0.0));
            vec2 atHead=pos.xz+mirrored.xz*boss.y/max(0.03,mirrored.y);
            float head=oval(atHead,boss.xz,vec2(0.179,0.165),0.41);
            vec2 atShaft=pos.xz+mirrored.xz*collet.y/max(0.03,mirrored.y);
            float shaft=oval(atShaft,collet.xz,vec2(0.062,0.053),0.44);
            color=mix(color,enamel*0.17+blue*0.075,head*(0.44-0.18*pressed));
            color+=warm*0.20*shaft;
        }
        vec2 headShadow=castPlane(boss,light), shaftShadow=castPlane(collet,light);
        float shade=oval(pos.xz,headShadow,vec2(0.183,0.143),0.47);
        float quill=segmentDistance(pos.xz,tip.xz,shaftShadow);
        float pickup=segmentDistance(pos.xz,castPlane(neck,light),castPlane(head,light));
        float spindle=segmentDistance(pos.xz,center,castPlane(vec3(center.x,0.18,center.y),light));
        color*=1.0-0.54*shade;
        color*=1.0-0.68*exp(-42.0*quill)-0.36*exp(-39.0*pickup);
        color*=1.0-0.50*exp(-53.0*spindle);
        float contact=length((pos.xz-tip.xz)*vec2(1.0,1.35));
        float stylusGlow=(0.09+0.29*kick+0.16*bass)*exp(-21.0*contact)
                         +(0.49+0.28*snare)*exp(-105.0*contact);
        float pulseAlongGroove=exp(-43.0*abs(r-cutRadius))
            *exp(-10.0*abs(dot(pos.xz-tip.xz,tangent)));
        color+=mix(warm,blue,coolness*.4)*(.22*kick+.24*snare)*pulseAlongGroove;
        color+=warm*stylusGlow;
        float lint=sin(angle*52.0+47.0*r)*sin(113.0*r-15.0*angle)
                  *sin(angle*135.0+r*172.0);
        float visibleLint=smoothstep(.72,.96,lint)*(.13+.21*detail)*(1.0-smoothstep(.7,2.9,footprint));
        color+=visibleLint*(blue*.28+warm*.46*broad);
        // An ivory grease pencil cue crosses the engraving near the lead-out.
        // Its angle is attached to the record, not to either reflection card.
        vec2 cue=vec2(cos(angle-.91),sin(angle-.91))*r;
        float chisel=abs(cue.y+.016*sin(29.0*cue.x))-.0065;
        float cueMark=inside(max(chisel,max(.36-cue.x,cue.x-.71)));
        float skip=1.0-.56*smoothstep(.26,.81,band(94.0*cue.x+11.0*cue.y));
        color=mix(color,vec3(.79,.78,.70)*(.68+.20*lightCard),cueMark*skip);
        float paperMask=inside(r-.365);
        vec2 printUV=.5+.5*vec2(cos(angle),sin(angle))*r/.365;
        vec3 printed=IMG_NORM_PIXEL(recordLabel,clamp(printUV,0.0,1.0)).rgb;
        float paper=(.82+.13*coating+.029*band(186.0*r))*(1.0-.48*shade);
        vec3 stamp=printed*paper*(.64+.25*lightCard)+warm*0.053*lightCard;
        stamp*=1.0-.50*exp(-53.0*spindle);
        color=mix(color,stamp,paperMask);
    } else {
        vec3 reflected=reflect(ray,n);
        float card=exp(-6.0*abs(reflected.z-0.44*reflected.y+0.27));
        float strip=exp(-14.0*abs(reflected.y+0.32*reflected.x-0.44));
        vec3 metal=blue*0.16+warm*(0.12+0.63*card)+vec3(0.71,0.82,0.87)*strip;
        float lambert=clamp(dot(n,light),0.0,1.0);
        if(hit.mat<1.5) color=metal*(0.77+0.24*lambert+0.17*band(pos.y*143.0))
                               +warm*0.30*exp(-95.0*abs(pos.y+0.055));
        else if(hit.mat<2.5) color=enamel*0.25+metal*0.23;
        else if(hit.mat<3.5) color=metal*(0.85+0.18*lambert);
        else if(hit.mat<4.5) color=mix(enamel*0.48,blue*0.28,lambert)+metal*(0.21+0.18*pow(1.0-abs(dot(n,ray)),2.0));
        else if(hit.mat<5.5) color=warm*(0.22+0.5*lambert)+metal*0.34;
        else if(hit.mat<6.5) color=mix(blue,warm,card)*(0.36+0.49*strip+0.16*hats);
        else if(hit.mat<7.5) color=mix(blue*0.065,warm*0.34,0.40*card);
        else if(hit.mat<8.5) color=mix(dye(accentHue+0.91,0.94,0.42),warm,0.65*strip+0.21*lambert);
        else if(hit.mat<9.5) {
            float knurl=0.5+0.5*band(238.0*pos.x+16.0*pos.z);
            color=metal*(.22+.14*knurl)+enamel*.18
                +blue*.15*exp(-9.0*abs(pos.x+.53*pos.z+.66))*max(n.y,0.);
        }
        else {
            vec2 pq=(pos.xz-vec2(1.61,.94))*vec2(1.0,1.1);
            float bin=floor((pq.x+.27)*37.5);
            float meter=smoothstep(bin*.056-.029,bin*.056+.022,.23+.70*energy+.22*snare);
            float graph=1.0-smoothstep(.28,.46,abs(fract((pq.x+.27)*37.5)-.5));
            float row=inside(abs(abs(pq.y)-.050)-.014);
            color=vec3(.014,.024,.025)+blue*.038*card
                +row*graph*(warm*(.047+.35*meter)+accentHue*vec3(.1,.09,.08));
        }
        if(hit.mat>0.5 && hit.mat<1.5) {
            float az=atan(lp.y,lp.x)-spin;
            float ruler=smoothstep(0.55,0.91,cos(64.0*az))*(1.0-smoothstep(0.3,1.8,128.0*hit.t/(RENDERSIZE.y*2.45*max(.22,r))));
            float skirt=exp(-132.0*abs(pos.y+0.099));
            color+=warm*0.20*ruler*skirt;
        }
    }
    return color*(0.95+0.11*energy)*(0.96+0.04*width);
}

void main() {
    vec2 p=(orchardLensUV()*2.0-1.0)*vec2(RENDERSIZE.x/RENDERSIZE.y,1.0);
    vec3 color;
    if(opposite<=0.09) color=heliconia(p);
    else if(opposite>=0.90) color=cuttingRoom(p);
    else {
        // A broad close leaf sweeps in front of the lens. The next set becomes
        // visible along its trailing edge, like a practical foreground wipe.
        float seam=smoothstep(0.0,1.0,orchardLensUV().x+0.080*p.y+0.024*sin(2.8*p.y));
        float fader=(opposite-.09)/.81;
        fader+=.065*sin(PI*fader);
        float pass=fader*1.12-.06-seam;
        vec3 set=pass>0.0 ? cuttingRoom(p) : heliconia(p);
        float occluder=1.0-smoothstep(0.002,0.039,abs(pass));
        vec3 close=dye(bodyHue+0.54,0.71,0.096)
                   +dye(accentHue+0.08,0.50,0.58)*exp(-148.0*abs(pass-0.022));
        color=mix(set,close,occluder);
    }
    gl_FragColor=vec4(clamp(color,0.0,1.0),1.0);
}
