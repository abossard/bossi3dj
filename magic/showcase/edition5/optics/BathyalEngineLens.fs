/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A bathyal mechanical cuttlefish crosses a hydrothermal survey, flexing its mantle and pulsing its photophores.",
 "CREDIT": "Night Orchard. Original generated maquette with shader articulation and procedural bathymetry.",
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
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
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
 ],
 "IMPORTED": {
  "mantlePlate": {
   "PATH": "BathyalEngine-BathyalMantle.png"
  }
 }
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

// The water column, moving lamps and vent field have separate depths.
// The body plane carries a traveling fin stroke, hinged jaw and a delayed tail.
const float TAU = 6.2831853;
float sat(float x) { return clamp(x,0.,1.); }
float hash21(vec2 p) {
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
    q+=dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
float waterNoise(vec2 p) {
    vec2 k=floor(p),f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(hash21(k),hash21(k+vec2(1,0)),f.x),mix(hash21(k+vec2(0,1)),hash21(k+1.),f.x),f.y);
}
float field(vec2 p) { return .54*waterNoise(p)+.28*waterNoise(2.07*p+4.)+.13*waterNoise(4.27*p-3.)+.05*waterNoise(8.6*p); }
mat2 spin(float a) {return mat2(cos(a),sin(a),-sin(a),cos(a));}
vec3 hueRotate(vec3 col,float dial) {
    vec3 axis=vec3(.57735);float a=dial*TAU;
    return max(vec3(0.),mix(axis*dot(axis,col),col,cos(a))+cross(axis,col)*sin(a));
}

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

float plankton(vec2 p,float t,float depth){
    vec2 cell=p*(16.+depth*12.)+vec2(.08*t,.13*t)*(1.+depth);
    vec2 index=floor(cell);float seed=hash21(index+depth*163.);
    vec2 drift=.16*sin(vec2(t*(.21+.03*depth)+seed*21., t*.13+seed*61.));
    vec2 d=fract(cell)-.5-.29*(vec2(seed,hash21(index+17.))-.5)-drift;
    float r=.018+.052*seed;
    return step(.80,seed)*exp(-dot(d,d)/(r*r))*(.3+.7*seed);
}
float ridge(float x,float layer) {
    float track=motionClock*(.015+.007*layer)+(worldSeed-.37)*11.;
    x+=track;
    return -.29-.105*layer+.09*sin(x*1.85+layer)+.17*field(vec2(x*(3.+layer),layer*5.))
               +.12*(waterNoise(vec2(x*.71,layer+worldSeed*11.))-.5);
}
vec3 water(vec2 p,float t,vec2 drift,vec3 teal){
    vec3 c=vec3(.003,.018,.034);
    vec2 q=p+drift*.15;
    float rays=field(vec2(5.*(q.x-.39*q.y)+.14*sin(.6*t+q.y),.11*t+.32*q.y));
    float source=exp(-1.5*length(q-vec2(-.58,1.04)));
    c+=teal*source*(.14+.68*pow(rays,2.3))*(.70+.3*width);
    for(int i=0;i<3;i++) {
        float k=float(i);
        float x=p.x+drift.x*(.25+k*.16);
        float horizon=ridge(x,k);
        float terrain=1.-smoothstep(horizon-.002,horizon+.002,p.y);
        float rock=field(vec2(x*11.,p.y*16.)+k*7.);
        c=mix(c,(.13+.1*rock)*teal/(1.+k)+vec3(.01,.009,.006)*rock,terrain*.91);
    }
    // Sample nearby absolute vent cells. Their width, mineral colour and
    // fumarole height are properties of a place on the moving seabed.
    vec2 w=p+drift*.47;
    float route=.022*motionClock+(worldSeed-.37)*11.;
    float cell=floor((w.x+route)/.88);
    for(int i=0;i<3;i++) {
        float id=cell+float(i)-1.;
        float k=sectorKey(id,3.),hue=sectorKey(id,5.);
        float baseX=(id+.24+.52*k)*.88-route;
        float base=ridge(baseX,1.), h=w.y-base;
        float ventX=baseX+.018*sin(h*(6.+2.*k)+t*.34+k*8.)+h*(.05+.19*hue);
        float sigma=.012+(.053+.11*k)*max(h,0.);
        float plume=exp(-pow((w.x-ventX)/sigma,2.)*.68-max(h,0.)*(2.9+2.2*hue));
        float curl=field(vec2((w.x-baseX)*24.+k*15.,w.y*19.-t*(.23+.18*k)));
        vec3 mineral=mix(vec3(.64,.18,.046),vec3(.15,.55,.53),smoothstep(.38,.92,hue));
        c+=mix(vec3(.18,.16,.135),mineral*.42,.42)*plume*smoothstep(-.013,.035,h)*(.14+.86*curl);
        c+=mineral*exp(-34.*length(vec2((w.x-baseX)*1.7,h)))*(.5+.45*curl);
    }
    return c;
}
vec3 survey(vec3 c,vec2 p,float t,float k,vec3 lamp){
    vec2 center=vec2(-1.34+1.19*k+.12*sin(t*.21+2.*k),-.17+.16*k+.036*cos(t*.35+3.*k));
    vec2 q=spin(-.21+.22*sin(.7*t+k))*(p-center);
    float r=length(q);
    float shell=1.-smoothstep(.010,.012,length(q*vec2(.7,1.8)));
    vec3 body=vec3(.035,.09,.11)+.40*lamp*sat(.5+q.y*54.);
    c=mix(c,body,shell);
    float beam=step(0.,q.x)*exp(-max(0.,q.x)*12.-pow(q.y/(.004+.12*max(0.,q.x)),2.));
    return c+lamp*(.16*beam+(1.2+.35*snare)*exp(-r*150.));
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock, phase=t*.74;
    vec2 drift=vec2(.11*sin(.23*t),.033*cos(.31*t));
    vec3 teal=hueRotate(vec3(.12,.55,.65),.24*bodyHue);
    vec3 lamp=hueRotate(mix(vec3(.14,.71,1.0),vec3(1.,.36,.095),opposite*.78),accentHue);
    float sail=.92+.065*sin(t*.23)+.12*(shape-.5)+.065*(routeField(t*.027,2.)-.5);
    vec2 actor=vec2(-.09+.26*sin(.18*t),.058*sin(t*.34)+.018*bass)
        +vec2(.28,.11)*(vec2(routeField(t*.049,4.),routeField(t*.064,9.))-.5);
    vec2 body=spin(.054*sin(.38*t)+.10*(opposite-.5))*(p-actor+drift*.40);
    vec2 uv=body/(vec2(1.55,1.033)*sail)+.5;
    float tail=smoothstep(.44,1.,uv.x);
    float fin=(1.-smoothstep(.30,.56,uv.y))*smoothstep(.18,.56,uv.x);
    float wave=sin(phase*1.5-11.*uv.x);
    uv.y-=tail*(.040*sin(phase*1.83-7.*uv.x)+.028*wave)
          +fin*(.040+.032*structure+.019*bass)*sin(phase*2.1-13.*uv.x);
    float crown=exp(-dot((uv-vec2(.39,.64))*vec2(3.7,4.),(uv-vec2(.39,.64))*vec2(3.7,4.)));
    uv.y-=crown*(.017*sin(phase)+.011*bass);
    float jaw=(1.-smoothstep(.14,.34,uv.x))*(1.-smoothstep(.38,.65,uv.y));
    uv.x+=.032*jaw*sin(phase*1.27+uv.y*6.);
    uv.x+=.019*fin*wave;
    float valid=step(0.,uv.x)*step(0.,uv.y)*step(uv.x,1.)*step(uv.y,1.);
    vec4 animal=IMG_NORM_PIXEL(mantlePlate,clamp(uv,0.,1.));
    if(depthView>.5){
        // Layered stage distances: the rigid mantle projects forward of the
        // membrane; the far ridge and survey water lie behind the whole animal.
        float background=.035;
        for(int i=0;i<3;i++){
            float layer=float(i);
            float x=p.x+drift.x*(.25+layer*.16);
            if(p.y<ridge(x,layer))background=.12+.045*layer;
        }
        float subject=.47+.095*crown-.035*fin;
        float z=mix(background,subject,animal.a*valid);
        gl_FragColor=vec4(vec3(z),1.);return;
    }
    vec3 c=water(p,t,drift,teal);
    for(int j=0;j<3;j++) c=survey(c,p+drift*.37,t,float(j),lamp);
    c+=teal*plankton(p+drift*.58,t,.5)*.31;
    vec3 flesh=hueRotate(animal.rgb,.32*bodyHue);
    float iridescence=.5+.5*cos(phase*.51-8.*uv.x+5.*uv.y);
    vec3 sourceLight=mix(vec3(.72,.88,1.05),vec3(1.15,.92,.76),iridescence);
    flesh*=sourceLight*(.86+.23*iridescence);
    float blue=sat((animal.b-animal.r)*4.)*smoothstep(.48,.90,animal.b);
    float relay=pow(.5+.5*cos(phase*2.8-15.*uv.x),6.);
    flesh+=lamp*blue*(.26+1.55*relay+.95*kick);
    vec2 axis=(uv-vec2(.30,.62))*vec2(1.5,1.);
    float iris=exp(-dot(axis,axis)*2000.);
    flesh+=vec3(1.,.54,.15)*iris*(.14+.22*snare);
    // Survey illumination follows a scanned slice of the actual body materials.
    float slice=abs(uv.x-(.48+.44*sin(.57*t)));
    float enamel=dot(abs(dFdx(flesh))+abs(dFdy(flesh)),vec3(.30,.47,.23))*RENDERSIZE.y*.065;
    vec2 gillUV=(uv-vec2(.49,.65))*vec2(4.5,10.);
    float gills=exp(-dot(gillUV,gillUV));
    float rib=.5+.5*cos((uv.x+.23*uv.y)*116.);
    float current=gills*(.08+.92*pow(rib,4.))*(.30+.70*relay);
    vec3 signal=hueRotate(vec3(1.,.47,.085),accentHue);
    vec3 surveyLight=signal*(current*(.63+.42*min(enamel,1.5))+
                         blue*(.30+.78*relay))+
                     lamp*exp(-75.*slice)*gills*(.21+.28*energy);
    flesh=flesh*(1.-.13*instrumentMix)+surveyLight*instrumentMix;
    flesh+=lamp*gills*blue*(.14+.30*hats);
    float alpha=animal.a*valid;
    c=mix(c,flesh,alpha);
    c+=lamp*plankton(p+drift*1.5,t,1.8)*(.11+.18*hats);
    float grain=hash21(floor(orchardLensPixel().xy));
    gl_FragColor=vec4(clamp(c+(grain-.5)*(.005+.003*detail),0.,1.),1.);
}
