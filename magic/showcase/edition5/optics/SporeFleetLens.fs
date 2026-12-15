/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "High Wind and Dehiscence. A windborne flight of winged fruits crosses a glacial valley. On the forest floor one wet samara separates from the lip of its capsule.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "IMPORTED": {
  "valley": {
   "PATH": "SporeFleet-SporeValley.png"
  },
  "capsule": {
   "PATH": "SporeFleet-SporeCapsule.png"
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
#define ORCHARD_BOUNDED_PLATE_LENS 1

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


const float PI=3.14159265;
const float TAU=6.2831853;
const float ASPECT=1.7777778;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float rng(vec2 p) {
    vec3 h=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    h+=dot(h,h.yzx+33.33);
    return fract((h.x+h.y)*h.z);
}
float grainNoise(vec2 p) {
    vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(rng(i),rng(i+vec2(1,0)),f.x),mix(rng(i+vec2(0,1)),rng(i+1.),f.x),f.y);
}
mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
vec3 dye(vec3 c,float a) {
    vec3 axis=normalize(vec3(1.));
    return max(vec3(0.),c*cos(a)+cross(axis,c)*sin(a)+axis*dot(c,axis)*(1.-cos(a)));
}
vec2 plate(vec2 uv) {
    // Scale the entire optical footprint uniformly. The neutral crop sees 72%
    // of the plate, while the widest lens opens to an uncropped 90% view.
    // Every source texel keeps its aspect and the dormant margin is real scenery.
    vec2 dx=abs(dFdx(uv)*RENDERSIZE.x);
    vec2 dy=abs(dFdy(uv)*RENDERSIZE.y);
    float footprint=max(dx.x+dy.x,dx.y+dy.y);
    float field=min(.948,.72*footprint/(1.+.60*max(0.,footprint-1.)));
    float scale=field/max(footprint,.0001);
    vec2 requested=vec2(0.);
#ifdef ORCHARD_BOUNDED_PLATE_LENS
    requested=(vec2(lensX,lensY)-.5)*.84;
#endif
    vec2 halfField=(dx+dy)*(.5*scale);
    vec2 room=max(vec2(0.),.482-halfField);
    vec2 travelCenter=clamp(requested*scale,-room,room);
    return .5+travelCenter+(uv-.5-requested)*scale;
}
float edge(float d,float px){return 1.-smoothstep(-px,px,d);}
float seg(vec2 p,vec2 a,vec2 b) {
    vec2 v=b-a; return length(p-a-v*sat(dot(p-a,v)/max(dot(v,v),.0000001)));
}
// The root is the nutlet; the membrane sweeps outward along an asymmetric rib.
// A rotating lamina foreshortens about the rib but never detaches from the nutlet.
void samara(inout vec3 c,vec2 p,vec2 root,float len,float bearing,float pitch,
            float seed,float px,float distance,float unfold,float wet) {
    vec2 z=turn(-bearing)*((p-root)*vec2(ASPECT,1.))/len;
    if(z.x<-.22||z.x>1.15||abs(z.y)>.70)return;
    float e=px/len;
    float u=sat(z.x),bow=.092*sin(PI*u)+.035*sin(TAU*u+seed)*u;
    float twist=.12*sin(PI*u+seed*9.);
    float face=cos(pitch+twist),side=face>=0.?1.:-1.;
    float projection=max(.12,abs(face));
    float membrane=projection*(.29+.15*unfold);
    float base=pow(max(0.,sin(PI*pow(max(.001,u),1.45))),.72);
    float w=membrane*base*(.89+.065*sin(u*9.+seed*6.)+.035*sin(41.*u+seed)*detail);
    float spine=bow+.042*u*(1.-unfold), y=(z.y-spine)*side;
    float border=max(max(-z.x,z.x-1.),max(y-w,-y-w*.16));
    float yNorm=y/max(.014,w);
    float veinPhase=(u-.40*y-.12*yNorm*yNorm+.021*sin(11.*u+5.*yNorm)+.012*sin(18.*u))*8.1+seed*2.;
    float vein=exp(-sq(sin(veinPhase*PI)/(.075+e*5.)));
    float fine=exp(-sq(sin((u*38.-y*22.+.32*sin(u*13.+yNorm*4.))*PI)/(.09+e*4.)));
    float transmission=sat(.18+.65*yNorm+.18*sin(seed+u*4.));
    float marbling=grainNoise(vec2(u*52.,yNorm*8.)+seed);
    vec3 amber=mix(vec3(.28,.112,.030),vec3(.95,.62,.23),transmission);
    vec3 cream=mix(vec3(.39,.22,.098),vec3(.97,.81,.53),transmission);
    vec3 membraneColor=mix(amber,cream,.38+.46*seed);
    membraneColor*=.69+.24*marbling+.22*projection;
    membraneColor*=1.-.30*vein*(1.-.42*u)-.075*fine*detail;
    membraneColor=mix(membraneColor,vec3(.90,.74,.43),.55*exp(-sq(border/max(.008,e*1.3))));
    membraneColor=dye(membraneColor,accentHue*TAU);
    membraneColor=mix(membraneColor,vec3(.56,.59,.51),distance*.48);
    float paper=.86-.57*smoothstep(.26,.97,yNorm)*(.58+.42*u);
    vec3 transmitted=mix(c,membraneColor,paper+.11*(1.-transmission)+distance*.11);
    c=mix(c,transmitted,edge(border,e));
    float midrib=max(max(-.025-z.x,z.x-1.),abs(z.y-spine)-(.018-.013*u));
    c=mix(c,dye(vec3(.61,.38,.14),accentHue*TAU),edge(midrib,e)*.83);
    vec2 n=turn(-.23)*(z-vec2(.005,-.015));
    vec2 s=n/vec2(.135,.079);
    float nd=(length(s)-1.)*.082;
    float normal=sqrt(max(0.,1.-dot(s,s)));
    float lit=sat(.54*normal-.44*s.x+.48*s.y);
    float ridges=.10*sin(n.x*103.+4.*sin(n.y*24.))*normal;
    vec3 kernel=mix(vec3(.124,.062,.018),vec3(.68,.44,.18),lit+ridges);
    kernel+=vec3(.23,.20,.12)*pow(sat(dot(normalize(vec3(s,normal+.01)),normalize(vec3(-.43,.55,.71)))),18.)*(.30+.69*wet);
    c=mix(c,dye(kernel,bodyHue*TAU),edge(nd,e));
}
void smallDrifter(inout vec3 color,vec2 p,vec2 center,float len,float angle,float seed,float px) {
    vec2 q=turn(-angle)*(p-center)*vec2(ASPECT,1.)/len;
    if(max(abs(q.x),abs(q.y))>1.12)return;
    float e=px/len, stalk=seg(q,vec2(0.),vec2(.0,.55));
    float tuft=1.;
    for(int k=0;k<7;k++) {
        float a=(float(k)-3.)*.285+.16*seed;
        vec2 tip=vec2(sin(a)*.65,.55+.41*cos(a)-.16*abs(sin(a)));
        tuft=min(tuft,seg(q,vec2(.0,.42),tip));
    }
    vec3 cream=vec3(.88,.80,.58);
    color=mix(color,cream,edge(tuft-.035,e)*.73);
    color=mix(color,vec3(.34,.21,.105),edge(min(stalk-.037,length(q*vec2(2.,1.2))-.155),e)*.86);
}
vec3 migration(vec2 p,float t,float px) {
    float gust=sin(t*.23+p.x*2.4)+.44*sin(t*.41-p.x*6.);
    float near=1.-smoothstep(.04,.46,p.y);
    vec2 breeze=vec2(.0012*gust, .0013*sin(t*.55+p.x*45.))*near;
    vec3 c=dye(IMG_NORM_PIXEL(valley,p+breeze).rgb,bodyHue*TAU);
    // The air stream follows the valley floor; high flyers peel off from it.
    // Time labels trips. On wrapping, a new assortment enters off camera.
    for(int i=0;i<94;i++) {
        float id=float(i),rank=(id+.5)/94.,k=rng(vec2(id,11.));
        float speed=.011+.031*rank+.009*k;
        float odometer=t*speed+rng(vec2(id,17.));
        float trip=floor(odometer),pass=fract(odometer);
        float code=rng(vec2(id,trip+31.));
        float x=-.50+2.*pass;
        float height=rng(vec2(id,trip+73.));
        float bank=.51+.12*sin(x*3.3-.24)+.055*cos(x*7.1+.3);
        float y=bank+(height-.50)*(.19+.06*structure+.45*rank)+.032*sin(TAU*pass*2.+id);
        y+=.018*sin(t*.35+id)*rank;
        float len=(.003+.040*pow(rank,2.4))*(.65+.91*code);
        if(i>89)len=.10+.14*code;
        if(i==92)len=.25;
        vec2 origin=vec2(x,y);
        if(i==92) {
            float heroTrip=t*.017+.26;
            float route=fract(heroTrip);
            origin=vec2(-.48+route*2.0,.688+.035*sin(route*TAU+rng(vec2(floor(heroTrip),91.))));
        }
        float attitude=.39*sin(t*(.37+.14*k)+id)+.13*cos(t*.67+code)+.27;
        float spin=t*(.57+.41*code)+id*3.117+snare*.20;
        if(mod(id,7.)<.5 && i<=89)
            smallDrifter(c,p,origin,len*1.5,attitude-.4,code,px);
        else samara(c,p,origin,len*(.90+.18*shape),attitude,spin,code,px,1.-rank,.88,.08);
    }
    return c;
}
void waterDrop(inout vec3 c,vec2 p,vec2 center,float r,float px) {
    vec2 q=(p-center)*vec2(ASPECT,1.)/r;
    if(abs(q.x)>1.3||abs(q.y)>2.0)return;
    float tip=smoothstep(.14,1.55,q.y);
    vec2 s=vec2(q.x*(1.+1.9*tip),q.y/(1.+.4*tip));
    float dist=length(s)-1., normal=sqrt(max(.0,1.-dot(s,s)));
    vec2 bent=p-.009*s*normal;
    vec3 refr=IMG_NORM_PIXEL(capsule,bent).rgb;
    float shine=exp(-dot((s-vec2(-.36,.41))*vec2(5.,7.),(s-vec2(-.36,.41))*vec2(5.,7.)));
    float edgeLight=pow(1.-normal,3.);
    vec3 drop=refr*vec3(.73,.82,.72)+vec3(.26,.31,.18)*edgeLight+vec3(.88,.87,.64)*shine;
    drop+=.45*vec3(.62,.64,.36)*exp(-sq((s.y+.63)/.15)-sq((s.x-.10)/.41));
    c=mix(c,drop,edge(dist,px/r));
}
vec3 dehiscence(vec2 p,float t,float px) {
    vec2 socket=vec2(.408,.475);
    float phase=fract(t*.043+.04);
    float release=smoothstep(.34,.71,phase),exit=smoothstep(.69,.92,phase);
    float pre=smoothstep(.02,.33,phase);
    float ease=pre*(1.-release);
    // Pod and attached wing lean together while the seam takes the load.
    float lean=(.006*sin(t*.39)+.006*bass)*(.60+ease*.40);
    float radius=length((p-socket)*vec2(1.4,1.));
    vec2 local=p-vec2(lean,.37*lean)*exp(-10.*radius*radius);
    vec3 c=dye(IMG_NORM_PIXEL(capsule,local).rgb,bodyHue*TAU);
    vec2 root=socket+vec2(.185*release+.67*exit,.18*release+.29*exit);
    root+=vec2(.016*sin(phase*17.)*release,-.027*sin(phase*12.)*release);
    float angle=.89-.43*pre+.21*sin(t*.36)*release+.74*exit;
    float pitch=.20+.80*(1.-pre)+.90*sin(phase*13.)*release;
    // The next fruit emerges only from inside the socket. The previous fruit has
    // left even the wide frame before its replacement grows into the aperture.
    float conceal=smoothstep(.0,.105,phase)*(1.-smoothstep(.91,1.,phase));
    float len=.30*(.22+.78*conceal)*(.93+.14*shape);
    if(conceal>.002) {
        vec3 layer=c;
        samara(layer,local,root,len,angle,pitch,.74,px,0.,.23+.77*pre,1.);
        float dropSag=.008*sin(t*.73)+.006*bass;
        vec2 pin=root+turn(angle)*vec2(len*.61, .07*len)/vec2(ASPECT,1.);
        vec2 bead=pin+vec2(.0,-.008-dropSag*.17);
        waterDrop(layer,local,bead,.009+.004*ease,px);
        c=mix(c,layer,conceal);
    }
    return c;
}
void main() {
    float t=motionClock, gate=smoothstep(.17,.82,opposite);
    vec2 uv=orchardLensPixel().xy/RENDERSIZE;
    vec2 p=plate(uv+vec2(.017*sin(t*.065),.009*sin(t*.083))*(.60+.40*width));
    float px=.78/RENDERSIZE.y;
    vec3 air=vec3(0.),under=vec3(0.);
    if(gate<1.)air=migration(p,t,px);
    if(gate>0.)under=dehiscence(p,t,px);
    vec3 c=mix(air,under,gate);
    float dust=0.;
    for(int i=0;i<2;i++) {
        float k=float(i);
        vec2 q=p*vec2(ASPECT,1.)*(45.+k*48.)+vec2(-t*.17,t*.06)*(1.+k);
        vec2 cell=floor(q),z=fract(q)-vec2(rng(cell+k),rng(cell+7.));
        dust+=exp(-dot(z,z)*260.)*smoothstep(.72,.98,rng(cell+9.));
    }
    c+=vec3(.15,.13,.071)*dust*(.50+hats)*(.55+.65*detail);
    c*=.95+.045*energy+.045*bass+.025*kick;
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
