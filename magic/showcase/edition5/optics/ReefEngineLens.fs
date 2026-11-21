/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Sun Shelf and Withdrawal. A staffed dive light grazes a shallow coral shelf. At depth, a traveling stimulus closes an anchored colony in sequence.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "IMPORTED": {
  "reefShelf": {
   "PATH": "ReefEngine-ReefShelf.png"
  },
  "colonyTissue": {
   "PATH": "ReefEngine-ReefColony.png"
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


const float PI = 3.14159265;
const float TAU = 6.2831853;
const float ASPECT = 1.7777778;
float sat(float x) { return clamp(x,0.,1.); }
float sq(float x) { return x*x; }
float rng(vec2 p) {
    vec3 h=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    h+=dot(h,h.yzx+33.33);
    return fract((h.x+h.y)*h.z);
}
float n2(vec2 p) {
    vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(rng(i),rng(i+vec2(1,0)),f.x),mix(rng(i+vec2(0,1)),rng(i+1.),f.x),f.y);
}
mat2 turn(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
vec3 hueTurn(vec3 c,float phase) {
    vec3 axis=normalize(vec3(1.));
    return max(vec3(0.),c*cos(phase)+cross(axis,c)*sin(phase)+axis*dot(c,axis)*(1.-cos(phase)));
}
float seg(vec2 p,vec2 a,vec2 b,out float along) {
    vec2 v=b-a; along=sat(dot(p-a,v)/max(dot(v,v),.0000001));
    return length(p-a-along*v);
}
float rod(vec2 p,vec2 a,vec2 b,float radius) {
    float u; return seg(p,a,b,u)-radius;
}
float oval(vec2 p,vec2 r,float angle) {
    vec2 q=(turn(angle)*p)/r;
    return (length(q)-1.)*min(r.x,r.y);
}
// Reserve the perimeter of the photographed field for the operator's wide lens.
vec2 plateFrame(vec2 uv) {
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
float waterDust(vec2 p,float t,float k) {
    vec2 q=p*k+vec2(t*.043,-t*.024), id=floor(q), f=fract(q)-.5;
    f-=.72*(vec2(rng(id+2.),rng(id+7.))-.5);
    float d=length(f);
    return exp(-d*d*(800.+500.*rng(id+3.)))*(.25+.75*rng(id+4.));
}
// Bent reciprocal fin strokes, rebreather, tank, and articulated torch arm.
float diverSurface(vec2 p,float t,out float glint) {
    float d=oval(p-vec2(.00,.025),vec2(.21,.099),-.14);
    d=min(d,oval(p-vec2(-.068,.116),vec2(.185,.066),-.11));
    d=min(d,oval(p-vec2(.204,.080),vec2(.084,.087),.1));
    d=min(d,oval(p-vec2(.263,.09),vec2(.041,.044),.05));
    d=min(d,rod(p,vec2(.094,.019),vec2(.205,-.072),.037));
    d=min(d,rod(p,vec2(.205,-.072),vec2(.318,-.038),.026));
    d=min(d,rod(p,vec2(.297,-.038),vec2(.38,-.044),.034));
    for(int i=0;i<2;i++) {
        float f=float(i),s=sin(t*.49+f*2.7);
        vec2 hip=vec2(-.14,-.002-f*.027),knee=vec2(-.32,-.014+s*.067);
        vec2 ankle=knee+vec2(-.09,.126+.073*s);
        vec2 end=ankle+vec2(-.22,.047+.11*s);
        d=min(d,rod(p,hip,knee,.047));d=min(d,rod(p,knee,ankle,.033));
        float u;float fd=seg(p,ankle,end,u);
        d=min(d,fd-mix(.021,.055,u)*(1.-.55*smoothstep(.86,1.,u)));
    }
    glint=exp(-sq((length((p-vec2(-.08,.119))*vec2(1.,2.75))-.14)/.018))
          +.85*exp(-sq(oval(p-vec2(.264,.104),vec2(.035,.019),0.)/.007));
    return d;
}
void diverAndLight(inout vec3 c,vec2 p,float t,float rock,float px) {
    vec2 center=vec2(.325+.050*sin(.077*t),.737+.026*sin(t*.115));
    vec2 q=(p-center)*vec2(ASPECT,1.);
    float roll=.075*sin(t*.2);
    vec2 body=turn(-roll)*q/.154;
    vec2 anchor=turn(roll)*vec2(.38,-.044)*.154;
    vec2 direction=normalize(vec2(.9,-.42+.23*sin(t*.211)+.08*sin(t*.37)));
    vec2 beam=q-anchor;
    float axial=dot(beam,direction), spread=.002+max(axial,0.)*(.10+.055*width);
    float radial=abs(beam.x*direction.y-beam.y*direction.x);
    float edge=exp(-sq(radial/spread));
    float photon=step(.0,axial)*edge*exp(-max(axial,0.)*3.3);
    float dust=waterDust(p*vec2(ASPECT,1.),t,97.);
    c+=vec3(.58,.72,.63)*photon*(.19+.1*energy+.85*dust+rock*.40);
    float g; float d=diverSurface(body,t,g);
    c=mix(c,mix(vec3(.028,.115,.134),c,.21)+g*vec3(.052,.12,.11),1.-smoothstep(-px/.154,px/.154,d));
    for(int i=0;i<6;i++) {
        float f=float(i),rise=fract(t*.16+f*.176);
        vec2 centerBubble=center+vec2(.037+.012*sin(rise*7.+f),.018+rise*.16);
        vec2 z=(p-centerBubble)*vec2(ASPECT,1.);
        float r=.0010+.0025*rise, d1=length(z);
        c+=vec3(.20,.31,.27)*exp(-sq((d1-r)/max(.0008,px*.65)))*(.9-rise*.68);
    }
    c+=vec3(.9,.93,.73)*exp(-length(beam)*240.)*(.7+.25*energy);
}
// Each wrasse has a tapered caudal peduncle, beating tail and displaced body.
void shoal(inout vec3 c,vec2 p,float t,float px) {
    for(int i=0;i<25;i++) {
        float f=float(i),h=rng(vec2(f,7)),k=rng(vec2(f,16));
        float x=fract(f*.6180339+t*(.014+.007*h));
        vec2 a=vec2(-.12+1.24*x,.54+.08*k+.047*sin(TAU*x+f*.8));
        float r=.009+.012*h;
        vec2 z=turn(-.10*cos(TAU*x+f*.8))*((p-a)*vec2(ASPECT,1.))/r;
        if(abs(z.x)>2.4 || abs(z.y)>1.)continue;
        z.y-=.075*sin(5.*t+f+z.x*2.);
        float lump=oval(z,vec2(1.22,.36),.02);
        float tail=max(abs(z.x+1.42)-.48,abs(z.y)-(.09+.54*sat((-z.x-.94)/.95)));
        float d=min(lump,tail);
        float light=sat(.50+z.y*1.7);
        vec3 skin=mix(vec3(.075,.14,.13),vec3(.59,.85,.74),light)*(.68+.26*h);
        skin+=vec3(.47,.39,.12)*exp(-sq((z.y-.07)/.10));
        c=mix(c,skin,(1.-smoothstep(-px/r,px/r,d))*(.56+.32*h));
    }
}
// Withdrawal travels through the substrate. Each crown closes around its own
// mouth, while every point on the encrusting mat retains its attachment.
float withdrawal(float t,float delay) {
    float phase=fract(t*.060+.70-delay);
    return smoothstep(.30,.38,phase)*(1.-smoothstep(.41,.70,phase));
}
void livingColony(inout vec3 c,vec2 p,float t,float cold) {
    vec2 center=vec2(.701,.378);
    const float span=.242;
    const float rise=span*ASPECT*.666667;
    float contact=center.y+.24*(p.x-center.x);
    vec2 q=vec2((p.x-center.x)/span+.5,(p.y-contact)/rise+.074);
    vec2 oc=(p-vec2(center.x,contact))/vec2(.125,.012);
    c*=1.-(.27+.10*cold)*exp(-dot(oc,oc));
    if(q.x<-.04||q.x>1.04||q.y<0.||q.y>1.22)return;
    float mat=.215+.13*smoothstep(.03,.32,q.x)*(1.-smoothstep(.80,.98,q.x));
    float exposed=smoothstep(mat,.70,q.y);
    float lateral=.014*sin(t*.43+q.x*7.)+.009*sin(t*.75+q.x*13.);
    q.x-=lateral*exposed*(.55+.7*shape)+bass*.005*exposed;
    float phase=mix(.035,.105,smoothstep(.16,.27,q.x));
    phase=mix(phase,.183,smoothstep(.32,.39,q.x));
    phase=mix(phase,.228,smoothstep(.43,.55,q.x));
    phase=mix(phase,.318,smoothstep(.69,.80,q.x));
    phase=mix(phase,.382,smoothstep(.88,.92,q.x));
    float pull=withdrawal(t,phase)*(.58+.24*cold);
    // Instead of scaling the entire animal, bury only the exposed crown.
    // Compressing the inverse coordinate at the lip lets the mat occlude it.
    float lift=max(0.,q.y-mat);
    q.y+=lift*pull/(1.-pull);
    q.x+=.016*sin(q.y*12.+t*.37+q.x*19.)*exposed*(1.-pull);
    if(q.x<0.||q.x>1.||q.y>1.)return;
    vec4 tissue=IMG_NORM_PIXEL(colonyTissue,q);
    float surface=smoothstep(.14,.54,q.y);
    float bright=dot(tissue.rgb,vec3(.27,.58,.15));
    vec3 sun=hueTurn(tissue.rgb*vec3(1.04,1.04,.91),accentHue*TAU);
    vec3 cobalt=mix(tissue.rgb,vec3(bright),.45)*mix(vec3(.32,.49,.57),vec3(.76,.94,1.01),surface);
    cobalt*=.76+.23*(1.-q.x)+.10*smoothstep(.64,.94,q.y);
    cobalt=hueTurn(cobalt,accentHue*TAU);
    vec3 coat=mix(sun,cobalt,cold);
    coat=mix(c,coat,.63+.33*smoothstep(.015,.22,q.y));
    float fringe=tissue.a*smoothstep(.018,.13,tissue.a);
    c=mix(c,coat,fringe);
}
void main() {
    float t=motionClock, cold=smoothstep(.08,.92,opposite);
    vec2 uv=orchardLensPixel().xy/RENDERSIZE;
    vec2 p=plateFrame(uv+vec2(.013*sin(t*.071),.008*sin(t*.105))*(.65+.35*width));
    float px=1./RENDERSIZE.y*.82;
    float drift=sin(p.x*23.+t*.49)*sin(p.y*36.-t*.41);
    vec2 flow=.0005*(.42+detail)*vec2(drift,sin(35.*p.x+.57*t))*(1.+bass*.5);
    vec3 photo=IMG_NORM_PIXEL(reefShelf,p+flow).rgb;
    float l=dot(photo,vec3(.27,.58,.15));
    float rock=sat((photo.r-.34*photo.b)*4.0+.20);
    float rip=sin(p.x*67.+sin(p.y*21.+t*.58)*2.4+t*.70)+sin(p.y*55.+sin(p.x*34.-t*.48)*1.8);
    float caustic=pow(sat(1.-abs(rip)*.80),7.);
    vec3 warm=hueTurn(photo,bodyHue*TAU);
    warm*=.95+.15*caustic*rock*(.5+detail)+bass*.045;
    float causticBand=exp(-sq((p.x-.48-p.y*.20)/.29));
    warm+=vec3(.038,.051,.04)*caustic*rock*causticBand;
    float slit=.38+.60*exp(-sq((p.x-.67+(p.y-.38)*.46)/.19));
    vec3 night=(vec3(.011,.034,.063)+vec3(.20,.33,.40)*l*l)*slit;
    float shelfLight=exp(-sq((p.y-.38-.22*(p.x-.68))/.067))*exp(-sq((p.x-.69)/.29));
    night+=vec3(.15,.26,.34)*l*shelfLight*rock;
    night+=vec3(.009,.019,.025)*n2(p*68.)*rock;
    vec3 c=mix(warm,night,cold);
    if(cold<.999){
        vec3 sun=c; shoal(sun,p,t,px); diverAndLight(sun,p,t,rock,px);
        c=mix(c,sun,1.-cold);
    }
    livingColony(c,p,t,cold);
    vec2 center=vec2(.701,.378);
    float wave=fract(t*.060+.70);
    float stimulus=exp(-sq((p.x-(center.x-.1+(wave-.24)*1.09))/.018));
    float rootline=center.y+(p.x-center.x)*.41;
    c+=vec3(.055,.26,.32)*stimulus*exp(-abs(p.y-rootline)*74.)*cold*(1.-smoothstep(.08,.14,abs(p.x-center.x)));
    c+=waterDust(p*vec2(ASPECT,1.),t,77.)*mix(vec3(.11,.19,.19),vec3(.025,.063,.084),cold)*(.65+.65*hats);
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
