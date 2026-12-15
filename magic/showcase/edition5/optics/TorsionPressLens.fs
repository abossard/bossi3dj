/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Torsion and Strike Press. Capillary bundles twist around a hollow core. Wound wires take individual highlights and cross in depth before the dies draw them into a billet. Opposing dies press an incandescent billet.",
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


const float TAU = 6.28318531;

vec3 pigment(float h) {
    vec3 wheel = clamp(abs(fract(h+vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return 0.036+0.964*wheel*wheel*(3.0-2.0*wheel);
}

float band(float d, float radius, float feather) {
    return 1.0-smoothstep(radius-feather,radius+feather,abs(d));
}

// Each fibre is a swept round wire. A vertical viewing ray intersects its
// local tangent cylinder in closed form. Only the closest surface is lit.
struct SampleHit {
    float z;
    float alpha;
    vec3 normal;
    vec3 tangent;
    vec3 dye;
    float ao;
};

void wire(vec2 p, vec2 center, vec2 slope, float radius, vec3 dye, float ao,
          float pixel, inout SampleHit hit) {
    float proj = 1.0 + slope.x*slope.x;
    float off = (p.y-center.x)*inversesqrt(proj);
    float cover = 1.0-smoothstep(radius-pixel*0.62,radius+pixel*0.62,abs(off));
    if (cover < 0.002) return;
    float q = clamp(off/radius,-1.0,1.0);
    float cap = sqrt(max(0.0,1.0-q*q));
    vec3 tangent=normalize(vec3(1.0,slope));
    vec3 side=vec3(-slope.x,1.0,0.0)*inversesqrt(proj);
    vec3 face=cross(tangent,side);
    float z=center.y+(p.y-center.x)*slope.x*slope.y/proj+radius*cap/max(face.z,0.001);
    if (z < hit.z) return;
    hit.z=z;
    hit.alpha=cover;
    hit.tangent=tangent;
    hit.normal=side*q+face*cap;
    hit.dye=dye;
    hit.ao=ao;
}

// Three cable spines. Each flares into an open fan at a different point,
// with bundles of wound filaments at its margins and a chain of larger cores.
void cable(vec2 p, float id, float pixel, inout SampleHit hit) {
    float x=p.x, t=motionClock*0.38, key=id*TAU/3.0;
    float dip=x+0.22;
    float hub=exp(-1.85*dip*dip);
    float bent=1.41*x-0.28*t;
    float backbone=0.26*sin(bent)+0.19*x;
    float db=0.367*cos(bent)+0.19;
    float bend=2.23*x-0.24*t;
    float angle=(2.78+0.40*shape-0.47*width)*x+t+key+0.42*sin(bend)+0.23*kick*hub;
    float da=2.78+0.40*shape-0.47*width+0.937*cos(bend)-0.851*kick*dip*hub;
    float span=0.47+0.18*shape+0.12*bass-0.22*hub;
    float ds=0.814*dip*hub;
    vec2 axis=vec2(sin(angle),cos(angle));
    vec2 deriv=vec2(axis.y,-axis.x);
    vec2 mid=span*axis+vec2(backbone,0.0);
    vec2 dm=ds*axis+span*da*deriv+vec2(db,0.0);
    // Bend the near cables around the mouth of a hollow. The rear cable
    // runs through the side of the mouth and disappears beneath the near lip.
    float aperture=exp(-2.9*(x+0.38)*(x+0.38))*(id<1.5?0.92:0.83);
    float targetY=id<0.5?0.74:(id<1.5?-0.65:0.67);
    float delta=targetY-mid.x;
    dm.x=(1.0-aperture)*dm.x-5.8*(x+0.38)*aperture*delta;
    mid.x+=aperture*delta;
    if (abs(p.y-mid.x)>0.72) return;
    float turn=0.66*angle+0.59*sin(2.1*x-0.27*t+id)+key*0.31;
    float dt=0.66*da+1.239*cos(2.1*x-0.27*t+id);
    vec2 u=vec2(cos(turn),sin(turn)), v=vec2(-u.y,u.x);
    float fan=0.234+0.059*detail+0.102*cos(1.84*x-0.29*t+key);
    float dfan=-0.188*sin(1.84*x-0.29*t+key);
    vec3 ice=mix(vec3(0.94,0.91,0.83),pigment(0.52+bodyHue),0.19);
    vec3 teal=mix(pigment(0.505+bodyHue),ice,0.30);
    vec3 brass=mix(pigment(0.068+accentHue),vec3(0.98,0.85,0.71),0.43);
    vec3 material=id<0.5?ice:(id<1.5?teal:brass);
    // Five fascicles form each fan. Adjacent cores part and rejoin as they
    // pass through the pinch; free edges cast a legible broken silhouette.
    for (int j=0;j<5;j++) {
        float row=float(j)-2.0;
        float pos=0.5*row;
        float spread=pos*fan;
        float fold=2.8*x-0.28*t+1.31*row+key;
        float arch=(1.0-pos*pos)*(0.065+0.043*sin(fold));
        vec2 core=mid+u*spread+v*arch;
        vec2 dc=dm+u*(pos*dfan-dt*arch)+v*(dt*spread+(1.0-pos*pos)*0.1204*cos(fold));
        if (abs(core.x-p.y)>0.24) continue;
        float rel=(1.0+0.26*cos(2.38*row+key));
        float r=(0.018+0.006*shape)*rel;
        float wind=7.2*x-0.38*t+1.68*row+key+0.65*sin(fold);
        float dw=7.2+1.82*cos(fold);
        for(int k=0;k<3;k++) {
            float a=wind+float(k)*TAU/3.0;
            vec2 ring=vec2(cos(a),sin(a));
            vec2 perp=vec2(-ring.y,ring.x);
            float separation=r*(1.44+0.41*detail);
            vec3 tone=mix(material,ice,(k==1?0.38:0.09)+0.08*pos);
            wire(p,core+separation*ring,dc+separation*dw*perp,
                 r*(k==0?1.16:0.77),tone,0.72+0.16*ring.y,pixel,hit);
        }
    }
    // Loose binding loops stitch across the bundle, going behind the near
    // wires for half a turn. Their changing pitch betrays the local strain.
    for(int j=0;j<3;j++) {
        float a=8.8*x+0.86*sin(3.2*x+key)-t*0.44+float(j)*TAU/3.0+key;
        float dw=8.8+2.752*cos(3.2*x+key);
        float h=(fan+0.037)*cos(a), b=0.108*sin(a);
        vec2 c=mid+u*h+v*b;
        vec2 dc=dm+u*(dfan*cos(a)-(fan+0.037)*dw*sin(a)-dt*b)
                  +v*(dt*h+0.108*dw*cos(a));
        wire(p,c,dc,0.0082+0.0025*detail,mix(ice,material,0.55),0.87,pixel,hit);
    }
}

// For each depth plane a closed, corrugated space curve winds around the same
// hollow. Angular folds deliberately run backwards for part of each turn. A
// bounded search of neighbouring arc segments therefore finds overlapping
// lobes that a single height or polar distance field would lose.
vec3 foldPoint(float a,float layer,float r,vec2 center,float t) {
    float phase=layer*2.399963;
    float knot=5.0*a+phase+0.31*sin(3.0*a-phase)+0.13*t;
    float large=2.0*a+phase*0.73-0.09*t;
    float curl=0.74*sin(large)+knot;
    float az=a+0.167*sin(curl)+0.068*sin(10.0*a+phase+0.22*t);
    float rad=r*(1.0+0.155*cos(large)+0.136*cos(curl)+0.053*sin(11.0*a-phase));
    vec2 xy=center+rad*vec2(1.34*cos(az),sin(az));
    float z=-1.56+0.123*layer+0.13*sin(curl)+0.05*cos(large);
    return vec3(xy,z);
}
void cavity(vec2 p,float pixel,inout SampleHit hit) {
    float t=motionClock*0.13;
    vec3 silver=mix(vec3(0.91,0.92,0.86),pigment(0.51+bodyHue),0.12);
    vec3 bronze=mix(vec3(0.74,0.57,0.41),pigment(0.065+accentHue),0.15);
    for(int i=0;i<10;i++) {
        float l=float(i), depth=l/9.0;
        float r=0.105*exp(0.276*l);
        vec2 center=vec2(-0.38+0.046*sin(l*1.98+0.14*t),0.085+0.037*cos(l*1.79-0.17*t));
        vec2 rel=(p-center)/vec2(1.34,1.0);
        float distance=length(rel);
        if(distance<0.61*r-0.008 || distance>1.42*r+0.008) continue;
        float stepA=TAU/144.0;
        float a=floor(atan(rel.y,rel.x)/stepA)*stepA-6.0*stepA;
        vec3 from=foldPoint(a,l,r,center,t);
        for(int j=0;j<13;j++) {
            a+=stepA;
            vec3 to=foldPoint(a,l,r,center,t);
            vec3 d=to-from;
            float len2=max(0.0000002,dot(d.xy,d.xy));
            float along=clamp(dot(p-from.xy,d.xy)/len2,0.0,1.0);
            vec3 c=from+along*d;
            vec2 v=p-c.xy;
            vec2 tangent=d.xy*inversesqrt(len2);
            vec2 transverse=vec2(-tangent.y,tangent.x);
            float inner=1.0-smoothstep(3.0,8.0,l);
            float recession=inner*smoothstep(-0.55,0.63,sin(a*2.0+0.82*l+0.15*t));
            float strandR=(0.0028+0.024*r)*(1.0+0.19*cos(3.0*a+l))*(1.0-0.69*recession);
            if(dot(v,v)<7.9*strandR*strandR) {
                // A pale rolled primary wall accompanied by a finer split fold.
                float separation=strandR*(1.28+0.75*sin(7.0*a-l*0.81+t*0.22));
                for(int k=0;k<2;k++) {
                    float f=float(k), radius=strandR*(1.0-0.56*f);
                    vec2 radial=v-f*separation*transverse;
                    float dr=length(radial);
                    float cover=1.0-smoothstep(radius-0.75*pixel,radius+0.75*pixel,dr);
                    if(cover<=0.002) continue;
                    vec3 axis=normalize(d);
                    float h=clamp(dot(radial,transverse)/radius,-1.0,1.0);
                    float cap=sqrt(max(0.0,1.0-h*h));
                    vec3 face=vec3(-tangent*axis.z,length(axis.xy));
                    float surface=c.z+radius*cap+0.5*strandR*f;
                    if(surface<=hit.z) continue;
                    hit.z=surface;
                    hit.alpha=cover;
                    hit.normal=vec3(transverse,0.0)*h+face*cap;
                    hit.tangent=axis;
                    hit.dye=mix(silver,bronze,0.12+0.23*depth+0.22*f);
                    hit.ao=(0.64+0.23*depth+0.09*cos(a*3.0+l)*cos(a))*(1.0-0.72*recession);
                }
            }
            from=to;
        }
    }
}

vec3 torsionStage(vec2 p) {
    vec3 ink=mix(vec3(0.032,0.045,0.053),pigment(0.515+bodyHue)*0.11,0.52);
    vec2 sky=(p-vec2(-0.55,0.68))*vec2(0.65,1.0);
    return ink*(0.43+1.6*exp(-1.1*dot(sky,sky)));
}

vec3 torsion(vec3 back,vec2 p,float pixel) {
    SampleHit hit;
    hit.z=-5.0;
    hit.alpha=0.0;
    vec3 pale=mix(vec3(0.80,0.86,0.83),pigment(0.52+bodyHue),0.15);
    cavity(p,pixel,hit);
    cable(p,0.0,pixel,hit);
    cable(p,1.0,pixel,hit);
    cable(p,2.0,pixel,hit);
    if(hit.alpha<=0.0) return back;
    vec3 n=hit.normal;
    vec3 light=normalize(vec3(-0.49,0.72,0.69));
    float key=max(0.0,dot(n,light));
    vec3 halfKey=normalize(light+vec3(0.0,0.0,1.0));
    float spec=pow(max(0.0,dot(n,halfKey)),15.0);
    vec3 bounce=normalize(vec3(0.61,-0.47,0.51));
    float edge=pow(1.0-clamp(n.z,0.0,1.0),2.2);
    float anis=1.0-abs(dot(halfKey,hit.tangent));
    vec3 tone=hit.dye*(0.115+0.72*key+0.10*max(0.0,dot(n,bounce)))*hit.ao;
    tone+=mix(hit.dye,vec3(1.0,0.99,0.96),0.71)*spec*(0.22+0.44*anis+0.07*hats);
    tone+=pale*edge*(0.085+0.06*snare);
    float depth=smoothstep(-1.49,0.44,hit.z);
    tone=mix(back*0.63,tone,0.21+0.79*depth);
    return mix(back,tone,hit.alpha);
}
// A single setting ram shares its position with the deformation of the hot metal.
float settingStroke() {
    float phase=0.60*motionClock+0.88+0.58*width;
    float opening=smoothstep(0.0,1.0,0.5+0.5*cos(phase));
    return max(kick,smoothstep(0.54,0.97,1.0-opening));
}
float settingHeight(float radius) {
    float stroke=settingStroke(), lift=1.0-stroke;
    return radius*(1.04-0.56*stroke)+0.14*lift*lift;
}

// The rear die bank has a separate pitch and stroke. The main bank reveals it
// through its throats and between the pistons at the back of the platen.
vec3 dieBank(vec3 under,vec2 p,float rear,float pixel,float billetRadius,float travel) {
    float t = motionClock*0.60;
    float side = p.y < 0.0 ? -1.0 : 1.0;
    float pitch = mix(0.55+0.17*shape+width*0.12,0.40,rear);
    // The setting dies on the right of centre line up across the billet.
    float setting = exp(-24.0*(p.x/pitch-0.5)*(p.x/pitch-0.5));
    float x = p.x/pitch + 0.27*side*(1.0-setting) + 0.36*rear;
    float index = floor(x);
    float u = fract(x)-0.5;
    float distance = abs(u);
    float cycle = 0.5+0.5*cos(t*(1.0-0.16*rear) + index*1.79 + side*(0.88+0.58*width));
    float hammer = smoothstep(0.0,1.0,cycle);
    float gap = 0.105+0.48*hammer+0.09*(1.0-shape)-kick*(0.063+0.09*hammer);
    gap = max(0.048,gap-0.055*rear);
    if (index == 0.0 && rear < 0.5) {
        gap=side>0.0 ? settingHeight(billetRadius) : billetRadius*0.84;
    }
    gap += travel;
    float chamfer = max(0.0,distance-0.23)*0.52 + max(0.0,-u-0.35)*0.18;
    float d = abs(p.y)-gap-chamfer;
    float shaft = 0.26+0.17*(1.0-smoothstep(0.17,0.29,d));
    float collar = smoothstep(0.30,0.315,d)*(1.0-smoothstep(0.365,0.38,d));
    shaft += 0.095*collar;
    float mask = smoothstep(-1.5*pixel,1.5*pixel,d)
               * (1.0-smoothstep(shaft-pixel/pitch,shaft+pixel/pitch,distance));
    if (mask <= 0.0) return under;
    vec3 gunmetal = pigment(0.61+bodyHue);
    vec3 hot = pigment(0.057+accentHue);
    vec3 steel = mix(gunmetal,vec3(0.78,0.83,0.88),0.63);
    float normalX = clamp(u/shaft,-1.0,1.0);
    float curve = sqrt(max(0.0,1.0-normalX*normalX));
    float key = band(normalX+0.43,0.16,0.08);
    float black = band(normalX-0.31,0.15,0.05);
    vec3 metal = steel*(0.12+0.42*curve+0.35*key-0.27*black);
    float contactHeat = exp(-20.0*abs(index))*(1.0-rear);
    float hotNose = (1.0-smoothstep(0.045,0.17,d))*(0.16+0.84*contactHeat);
    metal = mix(metal,hot*(0.25+0.57*curve)+steel*(0.10+0.44*key),
                hotNose*(0.82-0.36*rear));
    float polished = band(d-0.021,0.013,1.25*pixel);
    float coldRim = band(distance-shaft+0.018,0.009,1.25*pixel/pitch);
    metal += mix(steel*0.38,hot,contactHeat)*polished*(0.42+0.31*snare)+steel*coldRim*(0.14+0.28*hats);
    metal *= 1.0-detail*(0.04*(0.5+0.5*cos(135.0*d+2.0*u))
                          +0.35*band(d-0.12,0.007,2.0*pixel));
    metal += steel*collar*(0.17+0.21*key);
    float inset = clamp((d-0.44)*4.0,0.0,1.0)*band(normalX+0.06,0.18,0.035);
    metal *= 1.0-0.43*inset*detail;
    metal = mix(metal,gunmetal*0.13+metal*0.18,rear);
    return mix(under,metal,mask);
}

void main() {
    float pixel = 2.0/RENDERSIZE.y;
    vec2 camera = (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    if (opposite <= 0.0) {
        gl_FragColor = vec4(clamp(torsion(torsionStage(camera), camera, pixel),0.0,1.0),1.0);
        return;
    }
    float t = motionClock*0.30;
    float ridge = -0.22*camera.x + 0.028*sin(2.4*camera.x+t) + 0.014*sin(5.0*camera.x-0.71*t);
    vec2 p = vec2(camera.x,camera.y-ridge);
    float y = abs(p.y);
    vec3 hot = pigment(0.057+accentHue);
    vec3 gold = mix(pigment(0.113+accentHue),vec3(1.0),0.30);
    vec3 steel = pigment(0.61+bodyHue);
    float heat = exp(-5.5*y)*(0.23+0.09*energy);
    vec3 col = vec3(0.018,0.016,0.026)+steel*0.04+hot*heat;
    float wave = 0.5+0.5*sin(p.x*3.43-t+0.31*sin(6.0*p.x+t*0.6));
    float pitch = 0.55+0.17*shape+0.12*width;
    float toolX=abs(p.x/pitch-0.5);
    float contact=1.0-smoothstep(0.18,0.38,toolX);
    float stock=0.030+0.037*wave+0.043*bass;
    float strain=clamp(1.0-settingHeight(stock)/stock,0.0,0.57);
    // The punch indents the top surface across the width of its nose. Metal
    // displaced by the stroke forms two round shoulders just outside the tool.
    float shoulder=exp(-115.0*(toolX-0.36)*(toolX-0.36));
    float girth=p.y>=0.0 ? stock*(1.0-strain*contact+0.72*strain*shoulder)
                         : stock*(1.0-0.16*contact+0.20*strain*shoulder);
    float close = smoothstep(0.0,0.95,opposite);
    float travel = 1.22*(1.0-smoothstep(0.0,0.9,sqrt(opposite)));
    col = mix(torsionStage(camera), col, smoothstep(0.03,0.65,opposite));
    col = dieBank(col,p,1.0,pixel,stock,travel);
    // The dies gather the three strips onto a common work plane. They still
    // pass behind each other as their thickness collapses into the hot stock.
    if (opposite < 0.98) {
        float thickness = mix(1.0,0.043,close);
        vec2 folded = vec2(camera.x, (camera.y-ridge*close)/thickness);
        col = torsion(col,folded,pixel/thickness);
    }
    float billet = 1.0-smoothstep(girth-2.0*pixel,girth+2.0*pixel,y);
    float relativeY = clamp(p.y/girth,-1.0,1.0);
    float core = 1.0-abs(relativeY);
    float scale = 0.5+0.5*sin(9.3*p.x+relativeY*2.1-t*0.74+sin(16.0*p.x+relativeY));
    vec3 steelHeat = mix(hot*(0.44+0.30*scale),gold,0.13+0.66*core);
    steelHeat += gold*band(relativeY+0.42,0.095,0.07)*(0.18+0.11*hats);
    steelHeat += gold*contact*(0.15+0.24*kick)*abs(relativeY);
    float contactShade = exp(-6.0*abs(p.x/pitch-0.5))*smoothstep(0.22,0.88,abs(relativeY));
    steelHeat *= 1.0-0.70*contactShade;
    float heatUp = smoothstep(0.56,0.97,opposite);
    col = mix(col,steelHeat,billet*heatUp);
    col += hot*exp(-max(0.0,y-girth)*25.0)*(1.0-billet)*(0.15+0.16*snare)*heatUp;
    col = dieBank(col,p,0.0,pixel,stock,travel);
    gl_FragColor = vec4(clamp(col,0.0,1.0),1.0);
}
