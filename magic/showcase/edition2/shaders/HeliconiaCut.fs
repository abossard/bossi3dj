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
    {"NAME":"width","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5}
  ]
}*/

// Material studies: Sensory Seas (Iris van Herpen, 2020), glassblower.txt in
// synesthesia-visuals (field normals / environment) and moltenmetal.txt (bent
// reflection bands). Geometry, lighting and both compositions are original.
const float PI = 3.14159265;

vec3 dye(float h, float s, float v) {
    vec3 ramp = clamp(abs(fract(h + vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return v * mix(vec3(1.0),ramp,s);
}
float grain(vec2 p) {
    vec2 a = fract(p * vec2(0.1031,0.1137));
    a += dot(a, a.yx + 19.19);
    return fract((a.x + a.y) * a.x);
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
vec3 studio(vec3 r, float t) {
    float sweep = 0.20 * sin(t * 0.17);
    float strip = exp(-9.0 * abs(r.x + 0.38*r.y + 0.40 - sweep));
    float softbox = smoothstep(0.12,0.84,r.y + 0.37*r.x - 0.24*r.z);
    float rim = exp(-10.0 * abs(r.y - 0.27*r.x + 0.52));
    return vec3(0.08,0.1,0.14) + dye(accentHue+0.093,0.41,1.0) * strip * 1.25
           + dye(bodyHue+0.43,0.42,0.8) * softbox + vec3(0.89,0.75,0.91) * rim * 0.65;
}

// A curved, tapering solid has a height on either side of its midrib. Its depth,
// gloss, self-shadow and cut edges all follow the very same surface coordinates.
void blade(inout vec3 col, vec2 p, vec2 root, vec2 tip, float w, float bend,
           float seed, float flower, float plane) {
    vec2 axis = tip-root;
    float len = length(axis);
    vec2 u = axis/len, v = vec2(-u.y,u.x);
    float along = dot(p-root,u)/len;
    float a = clamp(along,0.0,1.0);
    float span = pow(max(0.0, sin(PI * a)),mix(0.83,0.67,flower))
                 * (1.14 - mix(0.22,0.67,flower)*a);
    float sweep = bend + (0.055+0.06*shape)*sin(motionClock*0.33+seed) + 0.13*bass;
    float mid = w*sweep*sin(PI*a) + w*0.12*a*a;
    float across = (dot(p-root,v)-mid)/w;
    float rib = (a - 0.15*abs(across) - 0.03*across*across)*(54.0+14.0*seed);
    float splitTip = pow(0.5+0.5*band(rib),4.0);
    float edgeWidth = span * (1.0 - (1.0-flower)*splitTip*(0.07+0.12*detail));
    float d = max((abs(across)-edgeWidth)*w, max(-along,along-1.0)*len);
    float s = clamp(across/max(0.045,span),-1.0,1.0);
    float dome = sqrt(max(0.002,1.0-s*s));
    float pleat = (0.5+0.5*band(rib)) * (0.42+0.58*abs(s));
    float z = plane + w * span * (0.93*dome + 0.35*s + 0.20*abs(s)
                                    + (0.025+detail*0.035)*pleat);
    z += w*(0.24+0.56*flower)*sin(PI*a)*sin(seed+2.0*a);
    vec3 n = reliefNormal(z);
    vec3 refl = reflect(vec3(0.0,0.0,-1.0),n);
    vec3 key = normalize(vec3(-0.50+0.17*sin(motionClock*0.11),0.80,0.68));
    float diffuse = max(dot(n,key),0.0);
    float fold = smoothstep(-0.12,0.10,s);
    float pigment = 0.5+0.5*band(9.0*a + 3.0*s + 0.8*band(rib));
    vec3 green = mix(dye(bodyHue+0.46,0.87,0.35),dye(bodyHue+0.36,0.89,0.56),0.32*fold+0.35*pigment);
    vec3 red = mix(dye(accentHue+0.972,0.91,0.56),dye(accentHue+0.067,0.94,1.0),
                   clamp(0.08+0.70*a+0.22*fold+0.13*pleat,0.0,1.0));
    red = mix(red, dye(accentHue+0.125,0.77,0.98),smoothstep(0.64,0.96,a) * (0.75+0.20*hats));
    vec3 tissue = mix(green,red,flower);
    float crest = exp(-abs(across)*35.0)*span;
    float transmitted = pow(1.0-dome,1.35) * (0.18+0.74*a);
    vec3 material = tissue * (0.18+0.78*diffuse+0.13*fold+0.13*pleat);
    material += mix(dye(bodyHue+0.28,0.78,0.62),dye(accentHue+0.085,0.80,1.0),flower) * transmitted * 0.55;
    material += studio(refl,motionClock)*(0.06+0.16*pow(1.0-n.z,2.0)+0.09*flower)
                * (0.58+0.30*detail+0.22*snare);
    material += dye(accentHue+0.12,0.52,0.88)*crest*(0.14+0.17*hats);
    // Small beads stick to this blade's own coordinates. Each refracts a darker
    // underside and carries a white crescent on the light-facing side.
    vec2 beadGrid = vec2(a*len,across*w)*19.0 + seed*4.73;
    vec2 cell = floor(beadGrid);
    float beadSize = 0.09 + 0.14*grain(cell+seed);
    vec2 bx = fract(beadGrid)-vec2(0.32+0.35*grain(cell+2.0),0.53);
    float bead = inside((length(bx*vec2(1.0,0.80))-beadSize)/19.0)
                 * smoothstep(0.69,0.81,grain(cell+0.6)) * (0.30+0.70*detail);
    float lens = smoothstep(-0.05,0.92,dot(normalize(bx+vec2(0.0001)),vec2(-0.63,0.77)));
    material = mix(material, material*0.30 + vec3(0.6,0.76,0.81)*pow(lens,5.0),bead);
    // Occlusion at the contact line and a blurred cast shadow across deeper leaves.
    col *= 1.0 - 0.26*exp(-max(0.0,d)*25.0)*(1.0-inside(d))*(0.5+0.5*a);
    col = mix(col,material,inside(d));
}

vec3 heliconia(vec2 p) {
    float t = motionClock;
    float sway = 0.045*sin(0.19*t);
    float airy = 0.55+0.45*sin(1.7*p.x-0.8*p.y+0.20*sin(t*0.12));
    float atmosphere = 0.11 + 0.47*exp(-1.8*length((p-vec2(0.53,0.59))*vec2(0.73,1.0)));
    vec3 col = mix(dye(bodyHue+0.565,0.81,0.080),dye(bodyHue+0.41,0.80,0.49),atmosphere+0.17*airy);
    // Out-of-focus canopy spots are world-locked, so no new grains appear with time.
    vec2 b = p*2.0+vec2(0.52*sway,0.0);
    vec2 bc = floor(b);
    float soft = length(fract(b)-vec2(0.26+0.46*grain(bc),0.20+0.53*grain(bc+9.0)));
    col += dye(accentHue+0.10,0.50,0.20)*(1.0-smoothstep(0.0,0.26,soft))*grain(bc+3.0);
    // The long foliage fans establish several planes behind the hanging bracts.
    blade(col,p,vec2(-2.05,-1.42),vec2(-0.26+sway,1.05),0.31,0.84,1.40,0.0,-0.9);
    blade(col,p,vec2(1.81,-1.60),vec2(0.76,1.30),0.48,-0.62,0.72,0.0,-0.7);
    blade(col,p,vec2(-2.0,0.19),vec2(-0.37,0.77),0.25,0.68,0.39,0.0,-0.55);
    blade(col,p,vec2(2.01,-0.92),vec2(0.39,-0.06+sway),0.39,-0.52,1.12,0.0,-0.4);
    // The rachis tapers with gravity; each bract has a different opening angle.
    float spread = 0.78 + 0.18*shape + 0.09*width + 0.05*bass;
    for (int i=0; i<7; i++) {
        float k=float(i), side=mod(k,2.0)*2.0-1.0;
        float rootY=1.13-0.34*k;
        float rootX=0.03+0.11*rootY + 0.07*sin(k*0.65+t*0.21);
        vec2 root=vec2(rootX,rootY);
        float len=(0.91-0.045*k)*spread;
        vec2 tip=root+vec2(side*len,0.31+0.10*sin(k*1.7)+0.055*kick);
        // A shorter second lip opens behind its mate, revealing the dark throat.
        blade(col,p,root+vec2(0.0,0.018),tip+vec2(-side*0.10,0.13),0.098,-side*1.88,k*0.33+0.3,1.0,0.0);
        blade(col,p,root,tip,0.16+0.03*shape,-side*1.62,k*0.38+1.1,1.0,0.1);
        float stemX=rootX+(p.y-rootY)*0.16;
        float stem=inside(max(abs(p.x-stemX)-0.019,max(rootY-0.01-p.y,p.y-rootY-0.33)));
        col=mix(col,dye(bodyHue+0.35,0.79,0.21)*(0.8+0.4*smoothstep(-0.019,0.014,p.x-stemX)),stem);
    }
    return col *(0.94+0.085*energy);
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
        color=color*(1.0-0.68*reflection)+warm*0.16*exp(-22.0*length(pos.xz-tip.xz));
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
