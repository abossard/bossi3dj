/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Inside a moving wheel station, the rings of a gas giant occult a granulating star. The coronagraph isolates moving plasma channels and traces the illuminated rings.",
 "CREDIT": "Original procedural artwork for bossi3dj by Codex.",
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
   "NAME": "instrumentMix",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "depthView",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "worldSeed",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.37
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

const float PI=3.14159265;
float sat(float x) {return clamp(x,0.0,1.0);}
float sq(float x) {return x*x;}
mat2 turn(float a) {float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float hash21(vec2 p) {
    vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float grainAt(vec2 p) {
    vec2 c=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash21(c),hash21(c+vec2(1.,0.)),f.x),
               mix(hash21(c+vec2(0.,1.)),hash21(c+1.),f.x),f.y);
}
float fb(vec2 p) {
    return .52*grainAt(p)+.27*grainAt(turn(.62)*p*2.04+3.4)
        +.14*grainAt(turn(-.48)*p*4.3-6.2)+.07*grainAt(p*9.0+11.1);
}
vec3 dye(vec3 c,float h) {
    float a=h*6.2831853;vec3 k=vec3(.57735027);
    return max(vec3(0.),c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)));
}
struct Hit {float t; vec3 n;float mat;};

// A journey is indexed by its signed sector number. Splitting the number into
// two small coordinates preserves different addresses far from the origin.
// Interpolate adjacent seed settings so an assigned MIDI knob remains playable.
float sectorKey(float sector,float lane) {
    vec2 cell=vec2(mod(sector,373.),floor(sector/373.))+vec2(lane*11.3,lane*.917);
    float seed=worldSeed*61.;
    vec2 address=cell+floor(seed)*vec2(.753,3.31);
    return mix(hash21(address),hash21(address+vec2(.753,3.31)),smoothstep(0.,1.,fract(seed)));
}
float routeField(float position,float lane){
    float a=floor(position);
    return mix(sectorKey(a,lane),sectorKey(a+1.,lane),smoothstep(0.,1.,fract(position)));
}

void hitAt(float t,vec3 n,float mat,inout Hit h) {
    if(t>.002 && t<h.t){h.t=t;h.n=n;h.mat=mat;}
}
vec2 sphereTimes(vec3 ro,vec3 rd,vec3 c,float r) {
    vec3 v=ro-c;float b=dot(v,rd),disc=b*b-dot(v,v)+r*r;
    if(disc<0.)return vec2(1e4,-1e4);
    float q=sqrt(disc);return vec2(-b-q,-b+q);
}
void ellipsoid(vec3 ro,vec3 rd,vec3 c,vec3 radius,float mat,inout Hit hit) {
    vec3 p=(ro-c)/radius,d=rd/radius;
    float a=dot(d,d),b=dot(p,d),h=b*b-a*(dot(p,p)-1.);
    if(h<0.)return;
    float t=(-b-sqrt(h))/a;
    if(t>.002 && t<hit.t)hitAt(t,normalize((p+t*d)/radius),mat,hit);
}
void pipe(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float mat,inout Hit hit) {
    vec3 ba=b-a,oa=ro-a;float len=length(ba);
    vec3 axis=ba/len;float c=dot(rd,axis),u=dot(oa,axis);
    vec3 v=rd-c*axis,p=oa-u*axis;
    float aa=max(.000001,dot(v,v)),bb=dot(p,v),dd=bb*bb-aa*(dot(p,p)-radius*radius);
    if(dd>=0.){
        float t=(-bb-sqrt(dd))/aa,y=u+t*c;
        if(y>0. && y<len && t>.002 && t<hit.t)hitAt(t,normalize(p+t*v),mat,hit);
    }
    if(abs(c)>.00001){
        float y=c<0.?len:0.,t=(y-u)/c;
        if(t>.002 && t<hit.t && length(p+t*v)<radius)hitAt(t,c<0.?axis:-axis,mat,hit);
    }
}
float lineBeam(vec3 ro,vec3 rd,vec3 src,vec3 beam,float visibleDistance,out float along,out float separation) {
    vec3 v=src-ro;float c=dot(rd,beam),v1=dot(v,rd),v2=dot(v,beam);
    float rayDistance=(v1-c*v2)/max(.0001,1.-c*c);
    along=rayDistance*c-v2;separation=length(ro+rd*rayDistance-src-beam*along);
    return smoothstep(.05,.35,along)*(1.-smoothstep(visibleDistance-.07,visibleDistance+.05,rayDistance))*step(0.,rayDistance);
}
// Ring architecture uses a co-rotating station frame, XY in its deck plane.
// The sun, forward-scattering particle rings and planet live on a separate,
// remote scale and are occluded by the observation wheel and its tender.
vec3 wheelFrame(vec3 v,float roll,float tick) {
    v.xy=turn(roll)*v.xy;v.xz=turn(.94)*v.xz;v.yz=turn(-.22)*v.yz;
    v.xy=turn(-tick)*v.xy;return v;
}
vec3 wheelWorld(vec3 v,float roll,float tick) {
    v.xy=turn(tick)*v.xy;v.yz=turn(.22)*v.yz;v.xz=turn(-.94)*v.xz;
    v.xy=turn(-roll)*v.xy;return v;
}
void ringHit(vec3 ro,vec3 rd,float inner,float outer,float z,float depth,float mat,inout Hit h) {
    vec3 p=ro-vec3(0.,0.,z);
    for(int i=0;i<2;++i){
        float side=float(i)*2.-1.;
        if(abs(rd.z)>.00001){
            float t=(side*depth-p.z)/rd.z;
            float r=length(p.xy+t*rd.xy);
            if(t>.002 && r>inner && r<outer)hitAt(t,vec3(0.,0.,side),mat,h);
        }
        float radius=i==0?outer:inner;
        float a=max(.000001,dot(rd.xy,rd.xy)), b=dot(p.xy,rd.xy);
        float disc=b*b-a*(dot(p.xy,p.xy)-radius*radius);
        if(disc>=0.){
            float zroot=sqrt(disc),near=(-b-zroot)/a,far=(-b+zroot)/a;
            for(int s=0;s<2;++s){float t=s==0?near:far;vec3 q=p+t*rd;
                if(t>.002 && t<h.t && abs(q.z)<depth)hitAt(t,vec3(normalize(q.xy)*(i==0?1.:-1.),0.),mat,h);}
        }
    }
}
void boxPart(vec3 ro,vec3 rd,vec3 at,vec3 ext,float mat,inout Hit h) {
    vec3 safe=sign(rd+vec3(1.e-9))*max(abs(rd),vec3(.00001));
    vec3 a=(at-ext-ro)/safe,b=(at+ext-ro)/safe;
    vec3 front=min(a,b),back=max(a,b);
    float t=max(front.x,max(front.y,front.z));
    if(t>.002 && t<h.t && t<=min(back.x,min(back.y,back.z))){
        vec3 face=step(vec3(t-.00001),front);hitAt(t,normalize(-sign(rd)*face),mat,h);
    }
}
void station(vec3 ro,vec3 rd,float t,float m,inout Hit hit) {
    if(sphereTimes(ro,rd,vec3(0.),3.36).y<0.)return;
    float deck=2.56+.15*structure;
    ringHit(ro,rd,deck-.49,deck+.18,.0,.24,1.,hit);
    ringHit(ro,rd,deck+.14,deck+.25,-.12,.071,2.,hit);
    ringHit(ro,rd,deck-.52,deck-.45,-.20,.063,2.,hit);
    ringHit(ro,rd,deck-.37,deck+.13,-.24,.037,3.,hit);
    ringHit(ro,rd,deck-.49,deck-.34,.31,.068,4.,hit);
    ringHit(ro,rd,.14,.46,-.09,.38,4.,hit);
    pipe(ro,rd,vec3(0.,0.,-.63),vec3(0.,0.,.63),.21,2.,hit);
    for(int j=0;j<5;++j){
        float g=float(j),a=6.2831853*g/5.+.16;
        vec3 radial=vec3(cos(a),sin(a),0.),side=vec3(-radial.y,radial.x,0.);
        vec3 a0=radial*.35+vec3(0.,0.,-.23),outer=radial*(deck-.44);
        // Paired structural chords and their zigzag truss make each bridge volumetric.
        pipe(ro,rd,a0-.052*side,outer-.085*side+vec3(0.,0.,-.09),.053,2.,hit);
        pipe(ro,rd,a0+.052*side,outer+.085*side+vec3(0.,0.,-.09),.053,4.,hit);
        pipe(ro,rd,radial*.39+vec3(0.,0.,.23),outer+vec3(0.,0.,.18),.035,2.,hit);
        for(int k=0;k<4;++k){
            float u=float(k)*.25;
            vec3 start=mix(a0,outer,u),end=mix(a0,outer,u+.25);
            pipe(ro,rd,start+(.055*side),end-(.055*side),.018,1.,hit);
        }
        // A cargo lift actually changes radius as the wheel turns.
        float travel=.55+.94*(.5+.5*sin(t*(.38+.032*g)+g*1.38))+.24*m;
        vec3 car=radial*travel+vec3(0.,0.,-.17);
        ellipsoid(ro,rd,car,vec3(.069,.080,.062),5.,hit);
    }
    // A three-level commissure is an actual radial extension off the outer rim.
    for(int j=0;j<12;++j){
        float g=float(j),a=6.2831853*g/12.+.02;
        vec3 o=ro,d=rd;o.xy=turn(-a)*o.xy;d.xy=turn(-a)*d.xy;
        Hit part;part.t=hit.t;part.n=vec3(1.,0.,0.);part.mat=0.;
        boxPart(o,d,vec3(deck+.016,0.,-.316),vec3(.111,.051,.086),4.,part);
        if(mod(g,3.)<.5){
            boxPart(o,d,vec3(deck+.23,0.,.09),vec3(.23,.099,.126),2.,part);
            pipe(o,d,vec3(deck+.35,0.,.02),vec3(deck+.53,0.,-.06),.023,4.,part);
        }
        if(part.t<hit.t){part.n.xy=turn(a)*part.n.xy;hit=part;}
    }
}
vec3 stellar(vec3 rd,vec3 sun,float angular,float t,float m,out float corona,out float disc) {
    vec3 sx=normalize(cross(vec3(0.,1.,0.),sun)),sy=cross(sun,sx);
    vec2 q=vec2(dot(rd,sx),dot(rd,sy))/(max(.07,dot(rd,sun))*angular);
    float r=length(q),a=atan(q.y,q.x+.000001),aa=max(.00025,1./(angular*RENDERSIZE.y));
    disc=1.-smoothstep(1.-aa,1.+aa,r);
    float z=sqrt(max(0.,1.-min(1.,r*r)));
    vec3 n=vec3(q,z);n.xz=turn(t*.060)*n.xz;
    float conv=fb(n.xy*14.7+n.z*4.1);
    float granular=grainAt(n.xy*74.0+vec2(conv*3.7,n.z*19.1));
    float plage=fb(n.xy*4.6+.33*sin(n.yx*5.+t*.18)+n.z);
    float spot=exp(-sq((plage-.70)/.038))*smoothstep(.48,.69,plage);
    float limb=.46+.54*pow(z,.52);
    vec3 light=dye(vec3(1.0,.62,.25),accentHue);
    vec3 discColor=light*limb*(.82+.28*conv+.13*granular-.24*spot);
    float outside=max(0.,r-1.);
    // Nonisotropic helmet streamers emerge from bands on the photosphere.
    vec2 dir=vec2(cos(a),sin(a));
    float bend=.17*sin(2.*a+.36*t)+.14*sin(4.*a-2.1*outside+.15*t);
    float plume=pow(abs(sin(a*2.+.59+.3*bend)),5.);
    float tuft=fb(vec2(cos(a+bend),sin(a+bend))*vec2(9.,12.)+vec2(outside*.85,-t*.18));
    float rayTex=.30+.70*pow(.5+.5*cos(a*79.+19.*tuft+outside*4.),1.6);
    float envelope=exp(-outside*(4.5-2.65*plume))*rayTex*(.33+.83*tuft);
    corona=envelope*(.34+.40*plume+.15*bass);
    float loop=exp(-sq((outside-.042-.041*sin(a*18.+2.9*tuft-t*.31))/.021))*plume;
    vec3 cor=dye(vec3(.96,.50,.19),accentHue)*corona*.66
            +dye(vec3(.90,.16,.075),bodyHue)*loop*(.25+.39*snare);
    float doppler=.5+.5*sin(a+.76*sin(outside*2.+a*3.)+.29*t);
    vec3 spectralBand=mix(vec3(.109,.45,.79),vec3(.94,.28,.12),doppler)*corona*1.54;
    cor=mix(cor,spectralBand,instrumentMix);
    // Partial continuation in a narrow spectral line retains the approaching
    // and receding limbs, so the exposed disc is still legible at first contact.
    float velocity=.5+.47*q.x+.13*(plage-.5);
    vec3 chromosphere=mix(vec3(.071,.29,.43),vec3(.49,.16,.084),smoothstep(.11,.88,velocity));
    chromosphere*=limb*(.61+.76*conv+.23*granular);
    chromosphere+=vec3(.12,.27,.29)*spot;
    discColor=mix(discColor,chromosphere,instrumentMix);
    return mix(cor,discColor,disc);
}
vec3 orbitCenter(float m,float t) {
    vec2 arc=vec2(routeField(t*.029,2.),routeField(t*.034,6.))-.5;
    return vec3(mix(16.9,10.48,m)+.32*sin(.12*t)+arc.x*(1.7-.9*m),
                mix(1.54,3.61,m)+arc.y*(1.6-.88*m),33.);
}
vec3 distant(vec3 rd,float m,float t,vec3 sun) {
    // The gas giant crosses the photosphere in three dimensions. A separate
    // tilted particle plane may occult its limb or be shadowed by the planet.
    float disk,corona;
    vec3 col=stellar(rd,sun,.119,t,m,corona,disk);
    col+=dye(vec3(.006,.011,.020),bodyHue);
    vec2 field=rd.xy/max(.19,rd.z)*540.;
    float s=hash21(floor(field));
    col+=vec3(.37,.50,.66)*smoothstep(.985,1.,s)*exp(-dot(fract(field)-.5,fract(field)-.5)*17.)
         *(1.-smoothstep(.008,.16,corona+disk));
    vec3 planet=orbitCenter(m,t);
    float radius=3.93+.15*shape;
    vec2 roots=sphereTimes(vec3(0.),rd,planet,radius);
    bool hitPlanet=roots.x>0. && roots.x<1.e3;
    if(hitPlanet){
        vec3 n=normalize(rd*roots.x-planet);
        float sunlight=max(0.,dot(n,sun)),limb=pow(1.-max(0.,dot(n,-rd)),2.9);
        vec2 geo=vec2(atan(n.z,n.x+.0001)/6.2831853+.018*t,asin(clamp(n.y,-1.,1.)));
        float storms=fb(geo*vec2(25.,7.)+vec2(9.*worldSeed,1.7*routeField(t*.05,4.)));
        float band=.50+.50*sin(geo.y*33.+storms*4.1+.54*sin(geo.x*29.));
        vec3 atmosphere=dye(mix(vec3(.096,.084,.090),vec3(.37,.28,.19),band),bodyHue);
        col=atmosphere*(.22+.71*sunlight)+dye(vec3(.72,.41,.20),accentHue)*limb*(.27+.67*sunlight);
        col=mix(col,col*.56+vec3(.015,.030,.045),instrumentMix*.70);
    }
    vec3 ringN=normalize(vec3(-.24,.85,.35));
    float denom=dot(rd,ringN);
    float plane=dot(planet,ringN)/max(.0001,denom);
    if(denom>0. && plane>0. && (!hitPlanet || plane<roots.x)){
        vec3 p=plane*rd-planet;float r=length(p)/radius;
        // An optically thin exterior dust sheet continues the geometric plane
        // beyond the icy main rings. Depth and the planet shadow apply equally to it.
        if(r>2.2 && r<8.5){
            float outer=smoothstep(2.2,2.72,r)*(1.-smoothstep(4.4,8.5,r));
            float grain=fb(vec2(r*1.8,atan(p.z,p.x+.00001)*2.8));
            float bands=.47+.26*sin(r*16.4+grain*2.)+.13*cos(r*32.+p.x*.13);
            float shadow=1.;
            vec2 crossing=sphereTimes(p,sun,vec3(0.),radius);
            if(crossing.x>.0 && crossing.x<1000.)shadow=.23;
            vec3 ice=dye(mix(vec3(.13,.14,.18),vec3(.42,.31,.21),grain),bodyHue);
            ice=mix(ice,vec3(.13,.36,.45),instrumentMix*.62);
            col+=ice*outer*shadow*(.056+.16*bands)*(.68+.32*grain);
        }
        if(r>1.23 && r<2.55){
            float major=(1.-smoothstep(.020,.065,abs(r-1.91)))*.83;
            float gaps=.44+.27*cos(r*41.)+.14*cos(r*101.)+.15*cos(r*196.);
            float taper=smoothstep(1.23,1.37,r)*(1.-smoothstep(2.34,2.55,r));
            vec2 block=sphereTimes(p,sun,vec3(0.),radius);
            float illuminated=block.x>0. && block.x<1000.?.18:1.;
            float alpha=sat((.36+.46*gaps)*(1.-major)*taper);
            vec3 dust=dye(mix(vec3(.17,.13,.105),vec3(.65,.57,.42),gaps),accentHue)*illuminated;
            dust+=vec3(.16,.19,.22)*corona*.36;
            dust=mix(dust,vec3(.098,.47,.58)*(.38+.62*gaps)*illuminated,instrumentMix*.77);
            col=mix(col,dust,alpha);
        }
    }
    return col;
}
void shuttle(vec3 ro,vec3 rd,vec3 center,float t,inout Hit h) {
    vec3 o=ro-center,d=rd;float bank=.16*sin(t*.47)-.18;
    o.xy=turn(bank)*o.xy;d.xy=turn(bank)*d.xy;
    if(sphereTimes(o,d,vec3(0.),.54).y<0.)return;
    Hit local;local.t=h.t;local.n=vec3(0.,1.,0.);local.mat=0.;
    ellipsoid(o,d,vec3(0.),vec3(.29,.080,.10),7.,local);
    ellipsoid(o,d,vec3(.093,.060,-.025),vec3(.112,.050,.069),8.,local);
    for(int j=0;j<2;++j){float signY=float(j)*2.-1.;
        pipe(o,d,vec3(-.14,0.,0.),vec3(-.24,signY*.122,.094),.022,7.,local);
        pipe(o,d,vec3(-.24,signY*.122,.094),vec3(-.10,signY*.122,.094),.034,7.,local);
        ellipsoid(o,d,vec3(-.235,signY*.122,.094),vec3(.057,.029,.026),5.,local);}
    if(local.t<h.t){local.n.xy=turn(-bank)*local.n.xy;h=local;}
}
void main() {
    float t=motionClock*.47,m=smoothstep(.01,.99,opposite);
    vec2 uv=(2.*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    vec3 ro=vec3(.14*sin(t*.21)+.28*(width-.5),.064*cos(t*.30),-.09);
    vec3 rd=normalize(vec3(uv*.49+vec2(.018*sin(t*.15),.023),1.));
    vec3 sun=normalize(vec3(.316,.113,1.));

    vec3 axis=vec3(-1.57+.26*m,-.39+.19*m,4.68);
    float roll=-.40+.10*sin(t*.19),tick=t*.17+.46*m+.08*bass;
    vec3 local=wheelFrame(ro-axis,roll,tick),dir=wheelFrame(rd,roll,tick);
    Hit h;h.t=1000.;h.n=vec3(0.,1.,0.);h.mat=0.;
    station(local,dir,t,m,h);
    // Each docking pass is a separate flight plan. Smooth adjoining sector
    // endpoints keep the tender on a continuous 3D path at every tempo.
    float docking=t*.13;
    vec3 plan=vec3(routeField(docking,11.),routeField(docking,17.),routeField(docking,23.));
    vec3 tender=vec3(4.8*(plan.x-.5)+.66*sin(.33*t),.32+1.21*plan.y+.15*sin(t*.53),
                     2.41+1.15*plan.z+.16*cos(t*.34));
    Hit ship;ship.t=h.t;ship.mat=0.;ship.n=vec3(0.,1.,0.);
    shuttle(ro,rd,tender,t,ship);
    if(depthView>.5){
        float farPlane=0.;
        vec3 planet=orbitCenter(m,t);
        vec2 planetHits=sphereTimes(vec3(0.),rd,planet,3.93+.15*shape);
        if(planetHits.x>0. && planetHits.x<100.)farPlane=2.38/(planetHits.x*max(.2,rd.z));
        float z=ship.t<900.?2.38/(ship.t*max(.2,rd.z)):farPlane;
        gl_FragColor=vec4(vec3(clamp(z,0.,1.)),1.);return;
    }
    vec3 col=distant(rd,m,t,sun);
    if(h.t<900.) {
        vec3 q=local+dir*h.t,n=wheelWorld(h.n,roll,tick),v=-rd;
        vec3 stLight=normalize(vec3(.47,.46,.75)),bounce=normalize(vec3(-.58,.16,-.49));
        float key=max(0.,dot(n,stLight)),fill=max(0.,dot(n,bounce)),rim=pow(1.-max(0.,dot(n,v)),3.);
        float a=atan(q.y,q.x+.00001)/6.2831853+.5,rad=length(q.xy);
        float horizontal=abs(h.n.z)>.6?rad:q.z;
        vec2 surface=vec2(a*128.,horizontal*15.);vec2 cell=floor(surface),f=fract(surface);
        float id=hash21(cell),seam=smoothstep(.017,.11,min(min(f.x,1.-f.x),min(f.y,1.-f.y)));
        float plate=.54+.22*id+.17*fb(vec2(a*63.,horizontal*27.));
        vec3 armour=dye(mix(vec3(.21,.19,.17),vec3(.54,.55,.52),plate),bodyHue);
        if(h.mat>1.5 && h.mat<2.5)armour=dye(vec3(.24,.25,.25),bodyHue);
        if(h.mat>3.5)armour=dye(vec3(.49,.31,.19),bodyHue);
        float spec=pow(max(0.,dot(n,normalize(stLight+v))),28.);
        col=armour*(.18+.52*key+.29*fill)*(.85+.15*seam)+vec3(.60,.51,.36)*spec*.71;
        col+=dye(vec3(.43,.54,.68),accentHue)*rim*.25;
        if(h.mat>2.5 && h.mat<3.5){
            vec2 l=fract(vec2(a*370.,rad*27.));
            float light=smoothstep(.19,.28,l.x)*(1.-smoothstep(.66,.77,l.x))
                       *smoothstep(.20,.32,l.y)*(1.-smoothstep(.58,.70,l.y));
            vec3 lamps=dye(mix(vec3(.93,.52,.18),vec3(.35,.72,.87),hash21(floor(surface*2.))),accentHue);
            col+=lamps*light*step(.28,id)*(.32+.48*energy+.16*hats);
        }
        if(h.mat>4.5)col+=dye(vec3(.89,.31,.09),accentHue)*(.57+.46*kick);
    }
    if(ship.mat>0.){
        float sunlit=max(0.,dot(ship.n,normalize(vec3(-.38,.84,.27))));
        col=dye(vec3(.41,.44,.45),bodyHue)*(.33+.71*sunlit);
        if(ship.mat>7.5)col=dye(vec3(.14,.44,.56),accentHue)*(.56+.36*sunlit);
        if(ship.mat<6.)col=dye(vec3(.99,.32,.078),accentHue)*(.86+.18*kick);
    }
    float along,off;float visibility=lineBeam(ro,rd,tender-vec3(.23,.0,-.09),normalize(vec3(-1.,.07,.08)),ship.t,along,off);
    col+=dye(vec3(.86,.32,.11),accentHue)*visibility*exp(-sq(off/(.023+.034*max(0.,along))))*exp(-max(0.,along)*5.)*(.28+.42*kick);
    col=mix(col,vec3(dot(col,vec3(.21,.72,.07))),.056*(1.-detail));
    gl_FragColor=vec4(pow(max(col,vec3(0.)),vec3(.83)),1.);
}
