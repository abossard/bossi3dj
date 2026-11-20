/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Heliconia and Cutting Room. Waxy bracts give way to a lacquer disc turning under a cutting head.",
  "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
  "CATEGORIES": ["Generator"],
  "INPUTS": [
    {"NAME":"motionClock","TYPE":"float","MIN":0.0,"MAX":1000000.0,"DEFAULT":0.0},
    {"NAME":"opposite","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"bodyHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"accentHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"detail","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"shape","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"bass","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"kick","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"snare","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"hats","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"energy","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"width","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"stemBend","TYPE":"float","MIN":-1.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"tipBend","TYPE":"float","MIN":-1.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"stemVelocity","TYPE":"float","MIN":-1.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"tipVelocity","TYPE":"float","MIN":-1.0,"MAX":1.0,"DEFAULT":0.0}
  ]
}*/

// Material studies: Biolapse's Terracotta Drosera, Sensory Seas (Iris van Herpen), glassblower.txt in
// synesthesia-visuals (field normals / environment) and moltenmetal.txt (bent
// reflection bands). Geometry, lighting and both compositions are original.
const float PI = 3.14159265;

vec3 dye(float h, float s, float v) {
    vec3 ramp = clamp(abs(fract(h + vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return v * mix(vec3(1.0),ramp,s);
}
float band(float phase) {
    return cos(phase) * (1.0 - smoothstep(0.55, 2.6, fwidth(phase)));
}
float inside(float d) {
    float aa = max(1.1 / RENDERSIZE.y, fwidth(d) * 0.65);
    return 1.0 - smoothstep(-aa,aa,d);
}
vec3 reliefNormal(float z) {
    float pixels = 0.5 * RENDERSIZE.y;
    return normalize(vec3(-dFdx(z)*pixels,-dFdy(z)*pixels,1.0));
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
    float aa=max(fwidth(sd),focus);
    float mask=1.0-smoothstep(-aa,aa,sd);
    float crossLeaf=clamp(y/max(span,0.04),-1.0,1.0);
    float ridge=exp(-abs(y)*24.0);
    float fold=0.4+0.6*smoothstep(-0.7,0.44,crossLeaf);
    float sheath=0.2+0.8*exp(-1.4*abs(0.31+p.y-0.31*p.x+0.21*seed));
    vec3 skin=dye(bodyHue+0.455+0.021*crossLeaf,0.80,0.28)*(0.22+fold*(0.24+0.45*ribs))*sheath;
    skin+=dye(bodyHue+0.506,0.57,0.54)*sheath*(0.21*ridge+0.15*pow(ribs,5.0)*fold);
    skin*=0.72+0.28*band(2.0*stripe+1.6*a);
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
    float shade=0.75+0.10*streak+0.085*stripe+(0.032+0.031*detail)*vein;
    vec3 tissue=mix(dye(accentHue+0.957,0.94,0.83),dye(accentHue+0.034,0.965,1.0),
                    clamp(0.24+0.34*a+0.23*y+0.17*streak,0.0,1.0));
    tissue=mix(tissue,dye(accentHue+0.103,0.90,1.0),amber);
    return mix(tissue,dye(bodyHue+0.205,0.78,0.79),citron)*shade;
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
    float aa=max(1.25/RENDERSIZE.y,fwidth(sd)*0.65);
    // The higher bract shades lower foliage beneath it, with softening at its tip.
    float shadow=max(max((bottom-(y+0.18))*h,((y+0.18)-top)*h),max(-raw,raw-1.0)*stretch);
    col*=1.0-0.38*(1.0-smoothstep(-0.015,0.093,shadow));
    float localBack=exp(-max(0.0,sd)*95.0)*opening*smoothstep(rim,top+0.08,y);
    col+=dye(accentHue+0.078,0.89,0.70)*localBack*(0.11+0.08*hats);
    if(sd>0.027) return;
    float height=max(0.035,rim-bottom), frontU=clamp((y-bottom)/height,0.0,1.0);
    float t=frontU*2.0-1.0;
    float arch=sqrt(max(0.008,1.0-t*t));
    float detailRib=band(39.0*a-7.0*y+1.6*sin(6.0*a)+seed);
    float bulk=h*span;
    float crown=bulk*(0.20+0.79*arch+0.14*t)+0.012*span*detailRib;
    float backU=clamp((y-rim)/max(0.045,top-rim),0.0,1.0);
    float recess=bulk*(0.08-0.72*sin(PI*backU)-0.21*backU)+0.002*detailRib;
    vec3 outerN=reliefNormal(crown), innerN=reliefNormal(recess);
    float openFace=smoothstep(-aa,aa,(y-rim)*h);
    vec3 key=normalize(vec3(-0.62,0.76,0.48));
    float direct=max(dot(outerN,key),0.0);
    float bounce=0.5+0.5*max(0.0,outerN.y);
    vec3 pig=bractPigment(vec2(a,y),seed);
    vec3 outer=pig*(0.14+0.81*direct+0.17*arch+0.08*bounce);
    vec3 refl=nightReflection(outerN);
    outer+=refl*(0.10+0.25*pow(1.0-outerN.z,1.7))*(0.66+0.27*detail+0.14*snare);
    float wax=pow(max(0.0,dot(outerN,normalize(key+vec3(0.0,0.0,1.0)))),26.0);
    outer+=vec3(1.0,0.76,0.51)*wax*(0.31+0.10*kick);
    // The unlit cavity is deepest just behind the front rolled lip. The far
    // wall and the rolled edges receive light independently from the cupped face.
    float daylight=smoothstep(0.12,0.99,backU);
    vec3 inner=pig*(0.047+0.50*daylight*max(0.0,dot(innerN,key))+0.14*daylight);
    inner+=dye(accentHue+0.049,0.96,0.62)*daylight*daylight;
    float lip=exp(-abs(y-rim)*h*115.0)*opening;
    float farEdge=exp(-abs(y-top)*h*107.0)*smoothstep(0.12,0.91,a);
    vec3 tissue=mix(outer,inner,openFace);
    tissue+=dye(accentHue+0.079,0.77,1.0)*(lip*(0.31+0.39*smoothstep(0.25,0.85,a))+0.75*farEdge);
    float litSide=smoothstep(-0.66,0.58,outerN.x+0.17*outerN.y);
    tissue+=dye(accentHue+0.064,0.89,0.83)*pow(1.0-arch,2.0)*litSide*(1.0-openFace)*(0.24+0.14*energy);
    // A few large drops sit on the near, wax-coated faces. Coordinates, shadow
    // and refracted rib detail move with their own bract.
    vec2 lensScale=vec2(stretch,h);
    vec2 q=vec2(a,y);
    if(seed>2.0 && seed<3.0) {
        dew(tissue,q,vec2(0.385,-0.40),lensScale,0.070,seed,outerN,side,yaw,vel,1.0);
    } else if(seed>3.0 && seed<4.0) {
        dew(tissue,q,vec2(0.51,-0.43),lensScale,0.039,seed,outerN,side,yaw,vel,0.0);
    } else if(seed>1.2 && seed<2.0) {
        dew(tissue,q,vec2(0.60,-0.20),lensScale,0.025,seed,outerN,side,yaw,vel,0.0);
    }
    col=mix(col,tissue,1.0-smoothstep(-aa,aa,sd));
}

vec3 heliconia(vec2 p) {
    float wind=0.042*sin(0.17*motionClock);
    vec2 back=p+vec2(wind,0.015*stemBend);
    float opening=exp(-length((back-vec2(-0.88,0.56))*vec2(1.5,1.65)));
    vec3 col=dye(bodyHue+0.57,0.68,0.044)+dye(bodyHue+0.465,0.67,0.22)*opening;
    float trunks=abs(sin(4.0*back.x-0.47*back.y+0.35*sin(3.4*back.y)));
    col*=0.57+0.43*smoothstep(0.11,0.69,trunks);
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
    bract(col,p,0.390, 1.0,1.48,0.37,0.48,0.31,0.96,2.67);
    bract(col,p,0.585,-1.0,1.08,0.34,0.15,0.21,0.66,3.72);
    bract(col,p,0.745, 1.0,0.84,0.25,0.28,0.18,0.47,4.39);
    bract(col,p,0.858,-1.0,0.56,0.18,0.14,0.10,0.25,5.07);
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

vec3 cuttingRoom(vec2 screen) {
    // Low enough to show the platter lip, high enough for spindle, stylus and
    // their shadows to register as three distinct points in depth.
    float time=motionClock;
    float tilt=-0.12 + 0.018*sin(time*0.14);
    vec2 p=mat2(cos(tilt),-sin(tilt),sin(tilt),cos(tilt))*screen;
    vec3 eye=vec3(0.64+0.12*sin(time*0.13),1.53,2.62);
    vec3 front=normalize(vec3(-0.08,0.01,0.03)-eye);
    vec3 right=normalize(cross(front,vec3(0.0,1.0,0.0)));
    vec3 up=cross(right,front);
    vec3 ray=normalize(front*(2.0+0.16*shape) + p.x*right + p.y*up);
    vec2 center=vec2(-0.44,-0.02);
    Hit hit;
    hit.t=18.0; hit.mat=0.0; hit.n=vec3(0.0,1.0,0.0);
    if(ray.y < -0.00001) hit.t=min(hit.t,(-0.174-eye.y)/ray.y);
    cylinder(eye,ray,vec3(center.x,-0.155,center.y),vec3(center.x,-0.026,center.y),1.48,1.0,hit);
    cylinder(eye,ray,vec3(center.x,-0.027,center.y),vec3(center.x,0.001,center.y),1.445,2.0,hit);
    cylinder(eye,ray,vec3(center.x,0.001,center.y),vec3(center.x,0.065,center.y),0.067,3.0,hit);
    cylinder(eye,ray,vec3(center.x,0.065,center.y),vec3(center.x,0.18,center.y),0.027,3.0,hit);
    // Lathe slides across the blank as the groove is cut. A heavy rear beam
    // supports a stepped carriage, two steel pivots and a diamond-tipped quill.
    vec3 tip=vec3(0.48+0.07*sin(time*0.14),0.004,0.20+0.025*(bass-0.5));
    vec3 collet=tip+vec3(0.073,0.142,-0.042);
    vec3 boss=tip+vec3(0.13,0.34,-0.13);
    vec3 post=vec3(1.46,-0.171,-0.62);
    cylinder(eye,ray,post,post+vec3(0.0,0.09,0.0),0.30,3.0,hit);
    cylinder(eye,ray,post+vec3(0.0,0.09,0.0),post+vec3(0.0,0.69,0.0),0.135,4.0,hit);
    cylinder(eye,ray,post+vec3(0.0,0.55,0.0),post+vec3(0.0,0.64,0.0),0.177,3.0,hit);
    casing(eye,ray,vec3(1.88,0.52,-0.70),vec3(1.0,0.10,0.138),-0.15,4.0,hit);
    cylinder(eye,ray,boss+vec3(0.12,0.16,-0.05),vec3(1.83,0.54,-0.66),0.071,3.0,hit);
    casing(eye,ray,boss,vec3(0.15,0.109,0.142),-0.30,4.0,hit);
    casing(eye,ray,boss+vec3(0.018,0.105,-0.01),vec3(0.165,0.026,0.151),-0.30,3.0,hit);
    cylinder(eye,ray,tip,collet,0.015,3.0,hit);
    cylinder(eye,ray,collet,boss,0.055,5.0,hit);
    cylinder(eye,ray,boss+vec3(-0.052,0.022,0.09),boss+vec3(-0.052,0.022,0.155),0.041,3.0,hit);
    // The cutting swarf is one continuous curled thread of lacquer, tethered at the tip.
    if(p.x>0.03 && p.y>-0.62 && p.y<0.66){
        vec3 previous=tip;
        for(int j=1;j<=12;j++){
            float a=float(j)/12.0;
            float coil=8.5*a+0.25*sin(time*0.42);
            vec3 next=tip+vec3(-0.265*a+0.085*a*sin(coil),0.22*a+0.067*a*cos(coil),0.082*a*sin(coil+0.75));
            cylinder(eye,ray,previous,next,0.0045+0.002*a,6.0,hit);
            previous=next;
        }
    }
    vec3 pos=eye+ray*hit.t;
    vec2 lp=pos.xz-center;
    float r=length(lp);
    vec3 n=hit.n;
    vec3 light=normalize(vec3(-0.45,0.79,-0.39));
    vec3 warm=dye(accentHue+0.095,0.53,0.98);
    vec3 blue=dye(bodyHue+0.59,0.56,0.78);
    vec3 enamel=dye(bodyHue+0.91,0.71,0.31);
    float spin=time*(0.63+0.10*shape);
    float groovePhase=r*(380.0+130.0*detail);
    float cut=band(groovePhase);
    vec3 color;
    if(hit.mat<0.5){
        float deck=0.40+0.60*exp(-1.7*length(pos.xz-vec2(0.85,0.35)));
        float reflection=exp(-5.2*abs(0.52*pos.x+0.77*pos.z-1.06));
        color=enamel*deck*(0.73+0.04*band(pos.x*95.0+3.0*pos.z))+warm*0.18*reflection;
        color*=0.55+0.45*smoothstep(1.36,1.80,length(pos.xz-center-vec2(0.09,0.10)));
        color*=0.50+0.50*smoothstep(0.18,0.63,length((pos.xz-post.xz-vec2(0.11,0.13))*vec2(1.0,0.80)));
        if(hit.t>12.0) color=mix(color,blue*0.11,smoothstep(12.0,18.0,hit.t));
    } else if(hit.mat>1.5 && hit.mat<2.5 && n.y>0.9){
        vec2 radial=lp/max(r,0.001);
        vec2 tangent=vec2(-radial.y,radial.x);
        // The cutter's V-grooves scatter a single practical strip light into a fan.
        // Width is integrated over the footprint as the bands crowd the far edge.
        vec3 halfVector=normalize(light-ray);
        float lobe=exp(-mix(9.0,21.0,shape)*pow(dot(tangent,halfVector.xz)*1.5,2.0));
        vec2 movingLamp=normalize(vec2(0.73+0.10*sin(spin),-0.61));
        float secondLobe=pow(abs(dot(radial,movingLamp)),14.0);
        float track=0.70+0.30*smoothstep(-0.96,-0.70,band(64.0*r+0.1*band(4.0*r)));
        float film=0.062+0.023*cut;
        color=dye(bodyHue+0.64,0.37,film)+warm*lobe*track*(0.28+0.16*cut+0.07*snare)
              +blue*secondLobe*(0.33+0.15*cut+0.06*hats);
        float angle=atan(lp.y,lp.x)-spin;
        float coating=0.5+0.5*cos(2.0*angle+5.0*r);
        color+=enamel*(0.10+0.31*lobe)*coating;
        color+=warm*(0.20+0.14*coating)*exp(-92.0*abs(r-1.427));
        float reflection=exp(-length((pos.xz-tip.xz-vec2(0.08,0.095))*vec2(5.0,8.0)));
        float contact=length((pos.xz-tip.xz)*vec2(1.0,1.35));
        color=color*(1.0-0.68*reflection)+warm*(0.31*exp(-24.0*contact)+0.78*exp(-154.0*contact));
        float wax=inside(r-(0.31+0.007*kick));
        float rings=band(160.0*r);
        vec3 stamp=enamel*(0.57+0.21*coating+0.045*rings)+warm*0.075*lobe;
        float maker=inside(max(abs(r-0.229)-0.0034,0.11-abs(sin(3.0*angle))));
        stamp=mix(stamp,warm*0.58,0.51*maker);
        color=mix(color,stamp,wax);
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
        else color=mix(blue,warm,card)*(0.36+0.49*strip+0.16*hats);
    }
    return color*(0.95+0.11*energy)*(0.96+0.04*width);
}

void main() {
    vec2 p=(isf_FragNormCoord*2.0-1.0)*vec2(RENDERSIZE.x/RENDERSIZE.y,1.0);
    vec3 color;
    if(opposite<=0.001) color=heliconia(p);
    else if(opposite>=0.999) color=cuttingRoom(p);
    else {
        // A broad close leaf sweeps in front of the lens. The next set becomes
        // visible along its trailing edge, like a practical foreground wipe.
        float seam=smoothstep(0.0,1.0,isf_FragNormCoord.x+0.080*p.y+0.024*sin(2.8*p.y));
        float fader=opposite+0.065*sin(PI*opposite);
        float pass=fader*1.12-0.06-seam;
        vec3 set=pass>0.0 ? cuttingRoom(p) : heliconia(p);
        float occluder=1.0-smoothstep(0.002,0.039,abs(pass));
        vec3 close=dye(bodyHue+0.54,0.71,0.096)
                   +dye(accentHue+0.08,0.50,0.58)*exp(-148.0*abs(pass-0.022));
        color=mix(set,close,occluder);
    }
    gl_FragColor=vec4(clamp(color,0.0,1.0),1.0);
}
