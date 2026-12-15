/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Amber Vault and Ice Nursery. An oblique wax comb turns to reveal blown-glass brood capsules.",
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


mat2 rot(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }

float sq(float x) { return x*x; }

float sat(float x) { return clamp(x,0.0,1.0); }

float hash(vec2 cell) {
    vec3 p=fract(vec3(cell.x,cell.y,cell.x)*vec3(0.1031,0.11369,0.13787));
    p+=dot(p,p.yzx+19.19);
    return fract((p.x+p.y)*p.z);
}

float noiseField(vec2 p) {
    vec2 id=floor(p),uv=fract(p);
    uv=uv*uv*(3.0-2.0*uv);
    return mix(mix(hash(id),hash(id+vec2(1.0,0.0)),uv.x),
               mix(hash(id+vec2(0.0,1.0)),hash(id+vec2(1.0,1.0)),uv.x),uv.y);
}

float cloud(vec2 p) {
    return 0.54*noiseField(p)+0.29*noiseField(rot(0.68)*p*2.27+3.7)
         +0.17*noiseField(rot(-0.43)*p*5.07-8.3);
}

vec3 paint(float h,float s,float v) {
    vec3 c=clamp(abs(fract(h+vec3(0.0,0.666667,0.333333))*6.0-3.0)-1.0,0.0,1.0);
    return v*mix(vec3(1.0),c,s);
}

float inside(float d,float px) { return 1.0-smoothstep(-px,px,d); }

vec2 frame() { return (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y; }

vec4 finish(vec3 col) {
    return vec4(clamp(pow(max(vec3(0.0),col),vec3(0.85)),0.0,1.0),1.0);
}

// The honey face and the nursery occupy opposite sides of one suspended slab.
// The cut face exposes the intervening glass channels as the console moves.
vec2 hexLocal(vec2 p,out vec2 id) {
    vec2 period=vec2(1.,1.73205);
    vec2 a=mod(p,period)-period*.5,b=mod(p-period*.5,period)-period*.5;
    vec2 local=dot(a,a)<dot(b,b)?a:b;id=p-local;return local;
}
float hexRad(vec2 q) {vec2 a=abs(q);return max(a.x,dot(a,vec2(.50,.8660254)));}
vec3 room(vec2 q,float t) {
    float c=cloud(q*1.8+vec2(.055*t,-.031*t));
    float panel=exp(-sq((q.x+.58*q.y-.84)/.31));
    return paint(.695+bodyHue,.66,.29)*(.18+.27*c)+paint(.144+accentHue,.52,.63)*panel*.21;
}
void comb(inout vec3 col,vec2 q,float turn,float t,float px) {
    float footprint=max(abs(q.x+.25)-1.43,abs(q.y-.02+.105*q.x)-.76);
    footprint+=.067*sin(q.x*3.9)+.039*sin(q.y*8.7);
    if(footprint>.06)return;
    vec2 grid=vec2(q.x*(2.16+.51*structure),q.y*2.58);
    grid+=.055*vec2(sin(2.4*q.y+.32*t),cos(2.2*q.x));
    vec2 id;vec2 h=hexLocal(grid,id);
    float seed=hash(id),r=hexRad(h);
    float edge=.442+.021*sin(seed*11.);
    float wall=smoothstep(edge-.041,edge+.041,r);
    float bevel=exp(-sq((r-edge+.008)/.029));
    vec3 wax=paint(.111+bodyHue,.69,.85),nectar=paint(.059+accentHue,.88,.90);
    vec3 deep=paint(.021+bodyHue,.78,.27);
    float cellLight=.5+.5*clamp(-h.x+h.y,-1.,1.);
    vec3 mat=mix(deep*.30,nectar*.72,sat(.22+.63*seed+.30*h.y));
    mat*=.65+.50*cellLight+.12*noiseField(q*25.);
    float fillY=-.32+.59*seed+.034*sin(4.7*h.x+t*.56+seed*9.)+.064*bass;
    float fill=inside(h.y-fillY,px*3.);
    mat=mix(mat,mix(deep*.43,nectar*.80,cellLight),fill);
    mat+=nectar*exp(-sq((h.y-fillY)/.021))*fill*(.28+.23*hats);
    // Entrained air distorts the opposite wall, with a small highlight from a softbox.
    vec2 u=(h-vec2(-.16+.28*seed,-.14+.13*sin(seed*16.+t*.28)))/(.075+.065*seed);
    float s=dot(u,u);
    if(s<1.){
        vec3 n=vec3(u,sqrt(1.-s));float incidence=max(0.,dot(n,normalize(vec3(-.44,.63,.71))));
        mat=mix(mat,nectar*.39+wax*.3*(1.-n.z),.40+.12*seed);
        mat+=vec3(1.,.91,.69)*pow(incidence,19.)*.73;
    }
    mat=mix(mat,wax*(.60+.23*cellLight),wall);
    mat+=wax*bevel*(.16+.23*cellLight+.09*energy);
    col=mix(col,mat,inside(footprint,px*2.2)*(1.-.20*turn));
}
void capsule(inout vec3 col,vec2 p,vec2 at,vec2 axes,float roll,float seed,float t,float px) {
    vec2 q=rot(roll)*(p-at)/axes;
    float r=dot(q,q);
    if(r>1.18)return;
    float z=sqrt(max(0.,1.-min(1.,r)));
    vec3 n=normalize(vec3(q.x/axes.x,q.y/axes.y,z/(.76*axes.x)));
    vec3 ray=refract(vec3(0.,0.,-1.),n,.675);
    vec2 back=p+ray.xy/max(.23,-ray.z)*.64;
    vec2 id;vec2 dark=hexLocal(back*vec2(2.12,2.46),id);
    float frameLine=exp(-sq((hexRad(dark)-.46)/.032));
    vec3 glass=room(back,t)*1.38+paint(.528+bodyHue,.68,.82)*frameLine*(.19+.32*z);
    // A tiny suspended embryo and staggered air pocket mark the optical depth.
    vec2 e=q+ray.xy*.31-vec2(.08*sin(t*.49+seed),-.18);
    e=rot(.34+seed)*e;
    float capsuleD=length(e*vec2(2.32,3.72));
    vec3 core=paint(.893+accentHue,.47,.92);
    glass=mix(glass,core*(.49+.36*z),inside(capsuleD-.62,px/axes.y)*.87);
    float folds=exp(-sq((capsuleD-.55)/.09));
    glass+=core*folds*(.12+.23*snare);
    float fres=pow(1.-z,2.2);
    vec3 ice=mix(paint(.542+bodyHue,.56,.98),vec3(.89,.95,1.),.43);
    float strip=exp(-sq((n.x+.49-.24*n.y)/.10))*smoothstep(-.18,.76,n.y);
    float lamp=pow(max(0.,dot(n,normalize(vec3(-.49,.57,.65)))),25.);
    glass+=ice*(.17*fres+.49*strip+.67*lamp*(.63+.37*hats));
    float edge=px/min(axes.x,axes.y);
    col=mix(col,glass,inside(sqrt(r)-1.,edge));
}
void main(){
    float t=motionClock*.36,m=smoothstep(0.,1.,opposite),px=2./RENDERSIZE.y;
    vec2 p=frame(),q=rot(-.25+.13*width+.03*sin(.22*t))*p;
    float crossSection=sin(3.14159265*m);
    float foreshortening=1.0-.24*crossSection;
    vec2 page=vec2(q.x/foreshortening,q.y+.06*crossSection*q.x);
    vec3 front=room(q,t), back=front;
    front*=1.-.28*exp(-sq((q.x-.14)/(foreshortening+.10)))*exp(-.8*q.y*q.y);
    float cut=q.x-mix(2.43,-2.43,m)+q.y*.39*crossSection;
    float edgeWidth=.28*crossSection+.001;
    if(cut<edgeWidth+.04)comb(front,page,m*.45,t,px/foreshortening);
    if(cut> -edgeWidth-.04) {
        vec2 w=vec2(q.x/foreshortening,q.y)-crossSection*vec2(.24,-.13);
        for(int i=0;i<9;++i) {
            float k=float(i),seed=hash(vec2(k,12.7));
            vec2 at=vec2(-1.40+.71*mod(k,5.)+.11*sin(k),.48-.76*floor(k/5.)+.20*sin(k*2.1));
            at.y+=.060*sin(t*(.32+.17*seed)+k)+.055*bass;
            float scale=(.31+.20*seed+.10*shape)*(1.0-.10*crossSection);
            capsule(back,w,at,vec2(scale*(.72+.24*structure),scale*1.36),-.30+.69*seed,k,t,px);
        }
    }
    vec3 col=mix(front,back,smoothstep(-edgeWidth,edgeWidth,cut));
    if(crossSection>.01 && abs(cut)<edgeWidth+.018) {
        // At the exposed fracture the observer looks along real bores. Their
        // inner end is displaced relative to the mouth; the nearer lip refracts
        // an inverted image of the honey face behind.
        vec2 part=vec2(cut/edgeWidth,q.y+.055*sin(2.8*t*.1+q.y*4.));
        float cells=2.68+.45*structure;
        vec2 id,h=hexLocal(vec2(part.x*.77,part.y*cells),id);
        float localSeed=hash(id), r=hexRad(h);
        vec2 depthOffset=vec2(.16,-.065)+.037*vec2(sin(id.y),cos(id.x));
        float rr=hexRad(h-depthOffset);
        float mouth=1.-smoothstep(.403,.442,r);
        float inner=1.-smoothstep(.245,.31,rr);
        float facet=sat(.43+dot(normalize(h+vec2(.0001)),vec2(-.59,.67))*.49);
        vec3 gold=paint(.092+accentHue,.77,.82),ice=paint(.523+bodyHue,.51,.81);
        vec3 wall=mix(gold,ice,smoothstep(-.68,.61,part.x))*(.22+.59*facet);
        vec3 reflection=room(q+depthOffset*1.3+2.3*h,t)*.89;
        reflection+=mix(gold,ice,.25+.54*localSeed)*(.23+.26*facet+.05*kick);
        vec3 glass=mix(wall,reflection,inner);
        float lip=exp(-sq((r-.424)/.030))*smoothstep(-.35,.42,h.y-h.x);
        float roof=.74+.075*sin(3.7*q.x)+.048*sin(5.5*q.x);
        float panel=inside(abs(page.y+.06*page.x)-roof,px*2.);
        vec3 cutGlass=mix(ice*.55+gold*.41,glass,mouth)
                 +vec3(.89,.95,1.)*lip*(.39+.21*hats);
        col=mix(col,cutGlass,panel*(1.-smoothstep(.72,1.0,abs(part.x)))*crossSection);
    }
    col*=.91+.09*detail;gl_FragColor=finish(col);
}
