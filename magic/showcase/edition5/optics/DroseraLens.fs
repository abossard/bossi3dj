/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Cape sundew. A curling glandular leaf, translucent mucilage and a photographic focus pull.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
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

// Original study of a Cape sundew. Distances are in the focal plane, where
// camera Z points toward the observer. A drop uses two dielectric interfaces.
const float TAU = 6.2831853;
mat2 rotate(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
float hash(float x) { return fract(sin(x*71.357+13.184)*4375.523); }
vec3 dye(float h,float s,float v) {
    vec3 p=clamp(abs(fract(h+vec3(0.0,0.6666667,0.3333333))*6.0-3.0)-1.0,0.0,1.0);
    return v*mix(vec3(1.0),p,s);
}
float cover(float d,float w) { return 1.0-smoothstep(-w,w,d); }
float sq(float x) { return x*x; }
float blurAt(float z,float focus) {
    return min(0.26,0.0012+0.139*abs(z-focus)*(0.18+1.67*abs(z-focus)));
}

// Soft distant foliage and glimpses of warm earth pass through the dark spaces
// between leaves. Broad blurred ribbons remain legible inside refracted drops.
float rockNoise(vec2 p) {
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.0-2.0*f);
    float a=hash(dot(i,vec2(5.73,11.91)));
    float b=hash(dot(i+vec2(1.0,0.0),vec2(5.73,11.91)));
    float c=hash(dot(i+vec2(0.0,1.0),vec2(5.73,11.91)));
    float d=hash(dot(i+vec2(1.0,1.0),vec2(5.73,11.91)));
    return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}
vec3 garden(vec2 p,float t) {
    vec3 earth=mix(dye(0.052+accentHue,0.46,0.30),vec3(0.190,0.177,0.162),0.55);
    vec3 leaf=dye(0.224+bodyHue,0.68,0.51);
    vec2 stone=rotate(-0.37)*p*vec2(2.1,3.3);
    float mottling=0.54*rockNoise(stone+vec2(3.0,9.0))+0.31*rockNoise(2.47*stone-4.3)+0.15*rockNoise(5.1*stone);
    vec3 col=mix(vec3(0.044,0.051,0.047),earth*1.08,smoothstep(0.14,0.82,mottling));
    float b=p.y+0.19+0.67*p.x+0.23*sin(1.9*p.x+0.07*t);
    col=mix(col,earth*(0.65+0.38*mottling),exp(-1.75*b*b)*0.64);
    float a=p.x-0.90-0.46*p.y-0.28*sin(1.8*p.y+0.08*t);
    col+=leaf*exp(-7.6*a*a)*(0.14+0.23*smoothstep(-0.79,0.90,p.y));
    float c=p.y-0.70-0.28*p.x+0.39*sin(1.6*p.x);
    col=mix(col,leaf*0.28,0.40*exp(-8.5*c*c));
    return col;
}

// A shallow, imperfectly cylindrical blade. Across the lamina the midrib bows
// toward the viewer, exposing a different surface to the key as the blade curls.
vec3 stemPoint(float s,float t) {
    float s2=s*s, s4=s2*s2, s7=s4*s2*s;
    vec3 p=vec3(-1.84+3.61*s-(1.40+0.27*shape)*s4-0.16*s7,
                -1.02+0.86*s+2.07*s2-1.16*s4-0.14*s7,
                -0.45+0.76*sin(2.50*s-0.29)+0.11*sin(4.9*s-0.83));
    p.xy+=vec2(0.13,-0.061)*s2*stemBend+vec2(-0.17,0.12)*s4*tipBend;
    p.xy+=s2*vec2(0.037*sin(0.29*t+2.6*s),0.032*cos(0.36*t+2.4*s));
    p.z+=0.044*s2*tipVelocity+0.064*s*opposite;
    return p;
}
float bladeWidth(float s) {
    return (0.041+0.128*pow(max(0.0,sin(3.14159*pow(s,1.31))),0.77))*(0.9+0.16*shape);
}
vec3 crossAxis(float s,vec3 tangent) {
    vec2 n=normalize(vec2(-tangent.y,tangent.x));
    float roll=-0.69+0.68*sin(3.85*s-0.12)+0.25*opposite+0.047*stemBend;
    return vec3(n*cos(roll),sin(roll));
}

// The softness of a background stalk and the radius of its defocused drop share
// one optical distance. Their light spreads over the circle of confusion.
vec3 blurredStems(vec3 col,vec2 p,float t) {
    for(int layer=0;layer<2;++layer) {
        float l=float(layer);
        vec2 u=rotate(0.61-1.38*l+0.035*sin(t*0.19+l))*(p-vec2(-0.81+1.78*l,0.13-0.53*l));
        float ay=0.39*sin(1.75*u.x+2.2*l)+0.11*u.x;
        float d=u.y-ay;
        float blur=0.075+0.046*l+0.032*(0.5+0.5*sin(1.5*u.x+l));
        float thick=0.054+0.038*(0.5+0.5*sin(1.73*u.x+1.0));
        col=mix(col,dye(0.156+0.026*l+bodyHue,0.70,0.39),0.72*cover(abs(d)-thick,blur));
        float cell=floor((u.x+1.8)*8.4);
        for (int j=-1;j<=1;++j) {
            float id=cell+float(j);
            float seed=hash(id+65.0*l);
            float x=(id+0.16+0.62*seed)/8.4-1.8;
            float side=seed>0.41?1.0:-1.0;
            vec2 a=vec2(x,0.39*sin(1.75*x+2.2*l)+0.11*x);
            vec2 b=a+vec2(0.22*(hash(id*3.1+l)-0.47),side*(0.13+0.35*hash(id*1.5+l)));
            vec2 ab=b-a;
            vec2 nearest=a+ab*clamp(dot(u-a,ab)/dot(ab,ab),0.0,1.0);
            float wire=exp(-sq(length(u-nearest)/(0.62*blur)));
            col=mix(col,dye(0.984+accentHue,0.73,0.48),wire*(0.11+0.06*seed));
            float rad=0.014+0.036*seed;
            float dist=length(u-b);
            float disk=cover(dist-(blur+rad)*0.73,0.40*blur);
            vec3 tint=mix(dye(0.032+accentHue,0.60,0.59),dye(0.139+bodyHue,0.37,0.92),hash(id*3.7+l));
            col+=tint*disk*(0.05+0.20*seed*seed)*rad/(blur+rad)*2.4;
        }
    }
    return col;
}

// Find the nearest point on the projected ribbon first. Shade exactly once
// from its continuous curve parameter to avoid polygon seams between struts.
void blade(inout vec3 col,inout float surface,vec2 p,float focus,float pixel,float t) {
    float best=5.0,bestS=0.0;
    vec3 a=stemPoint(0.0,t);
    for(int i=0;i<39;++i) {
        float nextS=float(i+1)/39.0;
        vec3 b=stemPoint(nextS,t);
        vec2 ab=b.xy-a.xy;
        float h=clamp(dot(p-a.xy,ab)/max(0.0000001,dot(ab,ab)),0.0,1.0);
        float s=(float(i)+h)/39.0;
        vec3 across=crossAxis(s,normalize(b-a));
        float d=length(p-mix(a.xy,b.xy,h))-bladeWidth(s)*length(across.xy);
        if (d<best) { best=d; bestS=s; }
        a=b;
    }
    if (best>0.29) return;
    float s=bestS;
    vec3 c=stemPoint(s,t);
    vec3 tangent=normalize(stemPoint(min(s+0.002,1.0),t)-stemPoint(max(s-0.002,0.0),t));
    vec3 across=crossAxis(s,tangent);
    float w=bladeWidth(s);
    float v=dot(p-c.xy,normalize(across.xy))/max(w*length(across.xy),0.005);
    float z=c.z+across.z*w*clamp(v,-1.0,1.0)+0.045*(1.0-min(1.0,v*v));
    float blur=blurAt(z,focus)+pixel*0.66;
    float mask=cover(best,blur);
    if (mask<0.0001) return;
    float vein=exp(-27.0*v*v);
    float ribs=0.5+0.5*cos(36.0*v+1.7*sin(34.0*s+4.2*v));
    float cells=0.5+0.5*cos(151.0*s+1.78*sin(v*29.0)+4.3*v);
    float mottling=rockNoise(vec2(22.0*s,3.8*v));
    vec3 midrib=dye(0.167+bodyHue,0.76,0.79);
    vec3 margin=mix(dye(0.985+accentHue,0.73,0.49),dye(0.058+accentHue,0.68,0.66),0.33+0.24*cells);
    float edge=smoothstep(0.51,1.01,abs(v));
    vec3 plant=mix(dye(0.191+bodyHue,0.80,0.70),margin,edge*(0.65+0.20*ribs));
    plant=mix(plant,midrib,0.66*vein);
    float light=0.67+0.23*clamp(-v+0.25,-1.0,1.0)+0.11*sin(s*5.4);
    plant*=(light+0.10*ribs+0.07*cells+0.15*mottling)*(0.81+0.19*edge);
    plant+=midrib*0.16*exp(-62.0*sq(v+0.27))*smoothstep(0.24,0.70,s);
    col=mix(col,plant,mask);
    if(mask>0.82) surface=z;
}

vec3 lampEnv(vec3 dir,float t) {
    vec3 env=mix(vec3(0.041,0.055,0.024),dye(0.177+bodyHue,0.68,0.26),0.5+0.5*sin(dir.x*7.0+dir.y*3.4));
    vec3 keyDir=normalize(vec3(-0.53,0.70,0.50));
    float d=dot(dir,keyDir);
    float window=smoothstep(0.920,0.973,d)*(0.57+0.43*smoothstep(-0.35,0.16,dir.y+dir.x*0.2));
    float rim=smoothstep(0.962,0.997,dot(dir,normalize(vec3(0.72,0.24,-0.44))));
    return env+vec3(1.0,0.96,0.81)*window*(0.74+0.12*hats)+vec3(0.62,0.74,0.54)*rim*0.59;
}

// Trace an on-axis camera ray through both interfaces of a spherical droplet.
// The posterior layer of foliage is hit by the exit ray. The red secretory
// gland is inside the mucilage and is intersected by the refracted interior ray.
vec3 dropMaterial(vec2 uv,vec3 center,float radius,vec3 stalk,vec3 base,float keyFacing,float t) {
    float r2=min(0.9998,dot(uv,uv));
    vec3 n=vec3(uv,sqrt(1.0-r2));
    vec3 inner=refract(vec3(0.0,0.0,-1.0),n,0.7463);
    float journey=-2.0*dot(n,inner);
    vec3 exitAt=n+journey*inner;
    vec3 ray=refract(inner,-normalize(exitAt),1.34);
    vec2 landing=center.xy+exitAt.xy*radius+ray.xy/max(0.27,-ray.z)*(0.43+0.26*width);
    vec3 through=garden(landing,t);
    // This blade and its stalk form the immediate, enlarged/inverted optical surroundings.
    vec2 stem=stalk.xy;
    vec2 toLeaf=landing-base.xy;
    vec2 leafN=normalize(stem+vec2(0.0005,0.0004));
    float band=dot(toLeaf,leafN)+0.075*sin(4.7*landing.x+t*0.10);
    float leaf=exp(-8.1*abs(band));
    through=mix(through,dye(0.168+bodyHue,0.67,0.71),leaf*0.84);
    float streak=dot(toLeaf,vec2(-leafN.y,leafN.x));
    through=mix(through,dye(0.005+accentHue,0.74,0.48),
                exp(-20.0*abs(streak+0.14*sin(landing.y*6.0)))*0.64);
    vec3 gland=-0.53*stalk+vec3(0.0,0.0,0.05);
    vec3 toGland=gland-n;
    float along=clamp(dot(inner,toGland),0.0,journey);
    float hit=length(toGland-along*inner);
    vec3 crimson=mix(dye(0.984+accentHue,0.83,0.27),dye(0.029+accentHue,0.70,0.69),
                     0.45+0.37*(1.0-smoothstep(0.06,0.42,hit)));
    through=mix(through,crimson,(1.0-smoothstep(0.30,0.49,hit))*0.84);
    vec3 spec=lampEnv(reflect(vec3(0.0,0.0,-1.0),n),t);
    float fresnel=0.022+0.978*pow(1.0-n.z,5.0);
    through*=exp(-journey*vec3(0.019,0.024,0.033));
    vec3 col=mix(through,spec,0.038+0.77*fresnel);
    // The studio window is imaged on the interface and is strongest on the
    // key-facing drops. Reflected far light forms a second much smaller fleck.
    col+=max(vec3(0.0),spec-vec3(0.30))*vec3(0.98,0.98,0.96)*keyFacing*(0.74+0.20*energy);
    return col;
}

void gland(inout vec3 col,inout float occluder,vec2 p,vec3 root,vec3 bend,vec3 end,
           float lengthHair,float radius,float identity,float focus,float pixel,float t,float girth) {
    // At the undeveloped base the stalk and its control points coincide.
    if (lengthHair<0.002 || dot(end-bend,end-bend)<0.00000008) return;
    float bulbBlur=blurAt(end.z,focus)+0.66*pixel;
    vec2 lo=min(root.xy,min(bend.xy,end.xy))-vec2(radius+bulbBlur+0.02);
    vec2 hi=max(root.xy,max(bend.xy,end.xy))+vec2(radius+bulbBlur+0.02);
    if (p.x<lo.x || p.x>hi.x || p.y<lo.y || p.y>hi.y) return;
    float best=9.0,along=0.0;
    vec3 closest=root;
    vec2 axis=vec2(0.01,0.0);
    vec3 start=root;
    for(int seg=1;seg<=6;++seg) {
        float k=float(seg)/6.0;
        vec3 next=mix(mix(root,bend,k),mix(bend,end,k),k);
        vec2 v=next.xy-start.xy;
        float u=clamp(dot(p-start.xy,v)/max(0.000005,dot(v,v)),0.0,1.0);
        vec3 near=mix(start,next,u);
        float dist=length(p-near.xy);
        if(dist<best) { best=dist; closest=near; along=(float(seg)-1.0+u)/6.0; axis=v; }
        start=next;
    }
    float blur=blurAt(closest.z,focus)+pixel*0.65;
    float rootWidth=girth*(0.0044+0.0041*identity)*(0.75+0.60*lengthHair);
    float wireWidth=rootWidth*(1.0-0.66*along)+girth*0.0035*smoothstep(0.91,1.0,along);
    float w=wireWidth+0.68*blur;
    float hair=cover(best-w,blur)*min(1.0,wireWidth/(0.23*blur+0.0018));
    if(hair>0.0001 && closest.z>occluder-0.011) {
        vec2 normal=normalize(vec2(-axis.y,axis.x)+vec2(0.00001));
        float face=clamp(dot(p-closest.xy,normal)/max(w,0.001),-1.0,1.0);
        float key=0.49+0.51*clamp(sqrt(max(0.0,1.0-face*face))*0.39-face*normal.y*0.70,0.0,1.0);
        vec3 wire=mix(dye(0.989+accentHue,0.81,0.56),dye(0.022+accentHue,0.61,0.79),
                      smoothstep(0.13,0.96,along)*(0.6+0.25*identity));
        wire=wire*key+vec3(0.18,0.081,0.076)*along*key;
        wire=mix(wire,dye(0.994+accentHue,0.82,0.76),0.47*smoothstep(0.79,0.99,along));
        col=mix(col,wire,hair);
        if (hair>0.78) occluder=closest.z;
    }
    if (radius <= 0.004 || end.z+radius < occluder-0.008) return;
    vec2 offset=p-end.xy;
    float d=length(offset);
    if (d>radius+bulbBlur) return;
    float mask=cover(d-radius,bulbBlur);
    vec2 uv=offset/radius;
    uv/=max(1.0,length(uv)/0.999);
    vec3 axis3=normalize(end-bend);
    vec3 liquid=dropMaterial(uv,end,radius,axis3,root,0.32+0.68*smoothstep(0.23,0.83,identity),t);
    float haze=smoothstep(0.17,1.55,bulbBlur/radius);
    vec3 defocus=mix(dye(0.007+accentHue,0.52,0.49),dye(0.19+bodyHue,0.43,0.58),identity);
    liquid=mix(liquid,defocus,0.80*haze);
    float area=radius*radius/(radius*radius+0.59*bulbBlur*bulbBlur);
    col=mix(col,liquid,mask*area);
    // The projected image of the softbox is filtered over the physical circle
    // of confusion and one pixel. This preserves pinpoints on micron-size beads.
    vec2 hvec=normalize(normalize(vec3(-0.51,0.71,0.50))+vec3(0.0,0.0,1.0)).xy;
    vec2 src=offset-hvec*radius;
    float lampRadius=radius*(0.198+0.108*identity);
    float variance=lampRadius*lampRadius+0.24*bulbBlur*bulbBlur+0.30*pixel*pixel;
    float shine=exp(-dot(src,src)/variance)*lampRadius*lampRadius/variance;
    float exposed=0.33+0.67*smoothstep(-0.32,0.69,axis3.y+0.47*axis3.x+0.39*identity);
    col+=vec3(1.0,0.973,0.915)*shine*exposed*(1.27+0.45*hats)*area;

    if (mask*area>0.78) occluder=end.z+radius*sqrt(max(0.0,1.0-dot(uv,uv)));
}

void main() {
    float t=motionClock*0.57;
    float scale=0.92+0.13*opposite;
    float pixel=2.0/(RENDERSIZE.y*scale);
    vec2 p=(2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y/scale;
    p=rotate(-0.08+0.075*opposite+0.016*sin(0.19*t))*p;
    p+=vec2(-0.05+0.12*opposite-0.058*width,0.012*sin(0.22*t));
    float focus=stemPoint(0.68+0.10*opposite,t).z+0.080+0.019*sin(t*0.19)+0.010*tipVelocity;
    vec3 col=blurredStems(garden(p,t),p,t);
    float zBlade=-5.0;
    blade(col,zBlade,p,focus,pixel,t);
    float zFront=zBlade;
    // Young sessile glands and intermediate marginal tentacles occur in loose
    // clusters over the lamina. Each short tentacle has a neck and a liquid tip.
    for (int k=0;k<81;++k) {
        float row=float(k);
        float s=(row+0.53)/81.0;
        if (s<0.057) continue;
        vec3 c=stemPoint(s,t);
        if (abs(p.x-c.x)>0.53 || abs(p.y-c.y)>0.53) continue;
        vec3 tangent=normalize(stemPoint(s+0.002,t)-stemPoint(s-0.002,t));
        vec3 across=crossAxis(s,tangent);
        vec3 up=normalize(cross(tangent,across));
        float span=bladeWidth(s);
        for (int j=0;j<8;++j) {
            float band=float(j);
            float key=row*8.17+band*19.41;
            float id=hash(key+0.31), h=hash(key+9.47), k2=hash(key+26.19);
            float side=(band-3.5)/3.73+0.18*(id-0.50);
            float edge=smoothstep(0.51,0.95,abs(side));
            float maturity=smoothstep(0.045,0.31,s);
            float cluster=0.75+0.25*cos(row*0.39+band*0.91+sin(row*0.18));
            if (k2>0.92*cluster+0.12) continue;
            vec3 root=c+tangent*(h-0.5)*0.043+across*side*span+up*0.039*(1.0-side*side);
            vec3 axis=normalize(up*(0.46+0.70*h)+across*(side*(0.80+0.64*k2)+0.43*(id-0.50))
                                +tangent*(0.27+0.62*(id-0.55)));
            float len=(0.033+0.086*id*id+0.106*edge*(0.38+0.62*h))*maturity;
            vec3 end=root+axis*len+tangent*len*(0.035*tipVelocity+0.05*tipBend);
            vec3 bend=mix(root,end,0.54)+len*0.17*tangent*(0.22+id);
            float radius=(0.0064+0.0125*h*h+0.0073*edge*id)*(0.74+0.34*detail+0.09*kick);
            gland(col,zFront,p,root,bend,end,len,radius*(0.58+0.51*k2*k2),id,focus,pixel,t,0.58);
        }
    }
    for(int i=0;i<33;++i) {
        float i0=float(i);
        float s=(i0+0.5)/33.0;
        vec3 c=stemPoint(s,t);
        if (abs(p.x-c.x)>0.95 || abs(p.y-c.y)>0.88) continue;
        vec3 tangent=normalize(stemPoint(s+0.005,t)-stemPoint(s-0.005,t));
        vec3 across=crossAxis(s,tangent);
        vec3 up=normalize(cross(tangent,across));
        float span=bladeWidth(s);
        // The marginal hairs are long, upright surface hairs shorter. Their
        // independent emergence angle and cross-section keep natural spacing.
        for(int j=0;j<5;++j) {
            float j0=float(j);
            float id=hash(i0*7.73+j0*2.11+0.16);
            float h=hash(i0*2.34+j0*13.19+0.86);
            float side=j==0?-1.0:(j==1?1.0:(j0-3.04)*0.51+0.16*(h-0.5));
            float orient=side+0.23*(h-0.5);
            float mature=smoothstep(0.035,0.41,s)*(1.0-0.24*smoothstep(0.85,1.0,s));
            vec3 root=c+across*side*span+up*(0.036*(1.0-side*side));
            root+=tangent*(id-0.5)*0.064;
            float edge=smoothstep(0.5,1.04,abs(side));
            float lengthHair=(0.064+0.44*edge+0.10*h)*mature*(0.58+0.86*id);
            lengthHair*=0.93+0.18*shape;
            vec3 normal=normalize(across*(orient*(0.71+0.58*id))+
                         up*(0.49+0.66*h)+tangent*(0.32*(h-0.46)+0.10*tipBend));
            vec3 lean=tangent*(0.10*sin(id*TAU+t*0.12)+0.053*stemBend)
                     +across*(0.055*tipBend+0.018*snare);
            vec3 end=root+lengthHair*(normal+lean);
            end.xy+=lengthHair*vec2(0.035*tipVelocity+0.029*sin(0.45*t+id*4.3),0.044*bass);
            vec3 bend=mix(root,end,0.58)+lengthHair*(tangent*(0.12+0.18*id)+across*0.073*orient);
            float radius=(0.012+0.027*id*id+0.024*edge*h)*(0.39+0.82*mature);
            radius*=0.78+0.37*detail+0.095*kick;
            if ((i==23 && j==0)||(i==18 && j==1)||(i==27 && j==0)) radius*=1.56;
            gland(col,zFront,p,root,bend,end,lengthHair,radius,id,focus,pixel,t,1.0);
        }
    }
    float vignette=1.0-0.15*min(1.0,dot(p*vec2(0.60,0.77),p*vec2(0.60,0.77)));
    // Photographic exposure holds a deep neutral point while separating green
    // tissue, rust-red glands and the little near-white images of the light.
    vec3 exposure=pow(max(vec3(0.0),col*vignette*1.56),vec3(0.76));
    gl_FragColor=vec4(clamp(exposure,0.0,1.0),1.0);
}
