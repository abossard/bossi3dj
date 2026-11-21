/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Independent voxel worlds with directional shadows, local meteorology and staged particulate impacts.",
  "CREDIT": "Original raster art and road engine for bossi3dj, 2026",
  "CATEGORIES": [
    "Generator"
  ],
  "INPUTS": [
    {
      "NAME": "motionClock",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1000000.0,
      "DEFAULT": 12.0
    },
    {
      "NAME": "opposite",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.0
    },
    {
      "NAME": "cameraZoom",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.5
    },
    {
      "NAME": "cameraX",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.5
    },
    {
      "NAME": "cameraY",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.5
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
      "DEFAULT": 0.58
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
      "NAME": "fireAge",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 4.0,
      "DEFAULT": 4.0
    },
    {
      "NAME": "burst",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.0
    },
    {
      "NAME": "flare",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.35
    },
    {
      "NAME": "fracture",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.5
    },
    {
      "NAME": "texels",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.5
    },
    {
      "NAME": "worldSeed",
      "TYPE": "float",
      "MIN": 0.0,
      "MAX": 1.0,
      "DEFAULT": 0.33
    },
    {
      "NAME": "sceneIndex",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 32,
      "DEFAULT": 0
    },
    {
      "NAME": "projection",
      "TYPE": "float",
      "MIN": 1,
      "MAX": 3,
      "DEFAULT": 2
    },
    {
      "NAME": "miniature",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0.3
    },
    {
      "NAME": "eclipsePhase",
      "TYPE": "float",
      "MIN": -1,
      "MAX": 1,
      "DEFAULT": -1
    },
    {
      "NAME": "journeyClock",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1000000,
      "DEFAULT": 0
    },
    {
      "NAME": "shotJourney",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1000000,
      "DEFAULT": 0
    },
    {
      "NAME": "smokeAge",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 9,
      "DEFAULT": 9
    },
    {
      "NAME": "smoke",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0.65
    },
    {
      "NAME": "storm",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0.28
    },
    {
      "NAME": "weather",
      "TYPE": "float",
      "MIN": 0,
      "MAX": 1,
      "DEFAULT": 0.52
    }
  ],
  "PASSES": [
    {"TARGET":"lanternRadiance","WIDTH":"$WIDTH/2.0","HEIGHT":"$HEIGHT/2.0"},
    {}
  ],
  "IMPORTED": {
    "worldAtlas": {
      "PATH": "LanternVolumes.png"
    }
  }
}*/

const vec2 RASTER = vec2(320.,180.);
const vec3 LIMIT = vec3(48.,48.,32.);
const float DISTRICT_SIZE = 28.;
float biome;
// One piece of geometry, read by three projection models.
struct Ray { vec3 eye; vec3 direction; };
struct Hit { float t; float material; vec3 normal; vec3 point; };

float hash01(vec3 p) {
    p=fract(p*vec3(.1031,.11369,.13787));
    p+=dot(p,p.zyx+19.19);
    return fract((p.x+p.y)*p.z);
}
float ordinary(float v){ return clamp(v,0.,1.); }
vec3 hueShift(vec3 color,float h) {
    vec3 axis=vec3(.57735027);
    float a=h*6.2831853;
    return clamp(color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)),0.,1.);
}
vec2 atlasBase() {
    return vec2(mod(sceneIndex,6.)*384.,floor(sceneIndex/6.)*192.);
}
float seed(vec2 cell,float salt) {
    return hash01(vec3(cell,sceneIndex*11.37+75.*worldSeed+salt));
}
// Heading, subject altitude, and low-camera altitude at the opening landmark.
// These are blocking choices for each original subject, in WORLD_INDEX order.
vec3 routeFraming(){
    if(sceneIndex<.5)   return vec3(-.36,14.,19.); // Destroyer, broadside underbelly
    if(sceneIndex<1.5)  return vec3(1.02,10.,10.); // Echo, robot above broken ice
    if(sceneIndex<2.5)  return vec3(-.53,14.,15.); // Occultation, along optics bench
    if(sceneIndex<3.5)  return vec3(1.22,7.,8.);   // Twin Suns, flats and distance
    if(sceneIndex<4.5)  return vec3(.96,13.,22.);  // Ring, suspend the low lens above the debris band
    if(sceneIndex<5.5)  return vec3(-.81,15.,24.); // Sail, look down onto the folding foil
    if(sceneIndex<6.5)  return vec3(1.47,16.,13.); // Magnetar, between poles
    if(sceneIndex<7.5)  return vec3(1.09,17.,21.); // Loom, see the weights and the overhead cable runs
    if(sceneIndex<8.5)  return vec3(.26,8.,10.);   // Dune, down haul road
    if(sceneIndex<9.5)  return vec3(-.21,8.,7.);   // Hyperdrive, inside accelerator
    if(sceneIndex<10.5) return vec3(1.20,11.,8.);  // Spore, understory
    if(sceneIndex<11.5) return vec3(-.39,12.,14.); // Foundry, across feeder
    if(sceneIndex<12.5) return vec3(.69,12.,14.);  // Clockwork, above gear teeth
    if(sceneIndex<13.5) return vec3(.30,10.,14.);  // Lava, basalt foreground
    if(sceneIndex<14.5) return vec3(-.77,14.,12.); // Peak, diagonal through braid
    if(sceneIndex<15.5) return vec3(1.42,8.,10.);  // Mill, face of the waterwheel
    if(sceneIndex<16.5) return vec3(.11,7.,10.);   // Trench, nearly down the lane
    if(sceneIndex<17.5) return vec3(-.43,14.,20.); // Cloud City, open air at left
    if(sceneIndex<18.5) return vec3(.84,15.,14.);  // Singularity, disk silhouette
    if(sceneIndex<19.5) return vec3(-.37,9.,9.);   // Reef, through branching coral
    if(sceneIndex<20.5) return vec3(.38,8.,14.);   // Hive, over the lip of the cells
    if(sceneIndex<21.5) return vec3(1.51,13.,16.); // Choir, in front of the first rank
    if(sceneIndex<22.5) return vec3(.77,8.,10.);   // Buildup, looking into excavation
    if(sceneIndex<23.5) return vec3(-1.19,13.,10.);// Parade, from audience side
    if(sceneIndex<24.5) return vec3(.93,10.,7.);   // Mycelium, below the root web
    if(sceneIndex<25.5) return vec3(-.70,15.,15.); // Paper, across the folded flight
    if(sceneIndex<26.5) return vec3(1.46,13.,11.); // Radar, silhouette of a dish
    if(sceneIndex<27.5) return vec3(-.53,11.,11.); // Porcelain, inside the fracture
    if(sceneIndex<28.5) return vec3(.77,9.,10.);   // Disco, palms frame the floor
    if(sceneIndex<29.5) return vec3(.35,7.,8.);    // Release, across tidal pools
    if(sceneIndex<30.5) return vec3(1.28,13.,10.); // Fair, wheel beyond the tents
    if(sceneIndex<31.5) return vec3(.57,8.,12.);   // Briar, along the bend
    return vec3(-.57,13.,12.);                     // Bathyal, beneath the creature
}
float channelAt(float x) {
    float at=x-24.;
    if(abs(sceneIndex-31.)<.1)return 24.+7.*sin(at*.037)+2.8*sin(at*.091);
    if(abs(sceneIndex-8.)<.1)return 24.+8.5*sin(at*.042)+1.2*sin(at*.086);
    if(abs(sceneIndex-15.)<.1)return 24.+4.6*sin(at*.053);
    if(abs(sceneIndex-13.)<.1)return 24.+6.4*sin(at*.056);
    if(abs(sceneIndex-9.)<.1)return 24.+4.1*sin(at*.055);
    if(abs(sceneIndex-20.)<.1)return 24.+1.8*sin(x*.08);
    if(abs(sceneIndex-21.)<.1)return 24.+1.8*sin(x*.044+.3);
    return 24.;
}
vec2 destination(float clock) {
    float advance=max(0.,clock-6.)*1.56;
    float x=24.+advance;
    float guide=channelAt(x);
    bool canalOrTrack=abs(sceneIndex-8.)<.1||abs(sceneIndex-9.)<.1||
        abs(sceneIndex-13.)<.1||abs(sceneIndex-15.)<.1||
        abs(sceneIndex-20.)<.1||abs(sceneIndex-21.)<.1||abs(sceneIndex-31.)<.1;
    if(!canalOrTrack) {
        float slope=.022+.003*mod(sceneIndex,7.);
        guide+=sin(advance*slope)*(4.+mod(sceneIndex*3.,8.));
    }
    return vec2(x,mix(24.,guide,smoothstep(10.,48.,advance)));
}
float outerBank(float x) {
    if(abs(sceneIndex-31.)<.1)return 3.9+1.3*sin(x*.062);
    if(abs(sceneIndex-15.)<.1)return 3.;
    if(abs(sceneIndex-13.)<.1)return 6.+1.5*sin(x*.17);
    return 5.6;
}
vec2 districtCenter(vec2 district) {
    return (district+.5)*DISTRICT_SIZE+8.*vec2(seed(district,8.)-.5,seed(district,9.)-.5);
}

// BEGIN GENERATED WORLDS
// END GENERATED WORLDS

float voxel(vec3 cell) {
    if(cell.z<0. || cell.z>=LIMIT.z)return 0.;
    bool inAtlas=all(greaterThanEqual(cell.xy,vec2(0.)))&&all(lessThan(cell.xy,LIMIT.xy));
    if(inAtlas && !all(greaterThanEqual(cell,vec3(46.,47.,31.)))){
        vec2 slice=vec2(mod(cell.z,8.),floor(cell.z/8.))*48.;
        vec2 uv=(atlasBase()+slice+cell.xy+.5)/vec2(2304.,1152.);
        float solid=floor(IMG_NORM_PIXEL(worldAtlas,uv).r*12.75+.5);
        if(solid>0.)return solid;
    }
    return worldField(cell);
}

// Ground support can be lower than a standing structure. A cue in a later
// district searches the surface separately, including its overhead geometry.
float terrainRoof(vec2 point){
    for(int i=0;i<11;i++){
        float h=10.-float(i);
        float m=worldField(vec3(floor(point),h));
        if(m>.25)return h+1.;
    }
    return 0.;
}
vec3 inverseDirection(vec3 d) {
    return (step(0.,d)*2.-1.) / max(abs(d),vec3(.0001));
}
vec2 bounds(Ray ray,vec3 a,vec3 b) {
    vec3 inv=inverseDirection(ray.direction);
    vec3 ta=(a-ray.eye)*inv,tb=(b-ray.eye)*inv;
    vec3 lo=min(ta,tb),hi=max(ta,tb);
    return vec2(max(max(lo.x,lo.y),lo.z),min(min(hi.x,hi.y),hi.z));
}
vec3 impactPoint() {
    vec2 target=destination(shotJourney);
    if(target.x>53.) {
        vec2 stamp=floor((target+vec2(8.,6.))/DISTRICT_SIZE);
        target=districtCenter(stamp);
        target.y=mix(destination(shotJourney).y,target.y,.40);
        for(int i=0;i<32;i++){
            float h=31.-float(i);
            if(voxel(vec3(floor(target),h))>.25)return vec3(target,h+.5);
        }
        return vec3(target,4.5);
    }
    vec2 pin=(atlasBase()+vec2(383.5,191.5))/vec2(2304.,1152.);
    return floor(IMG_NORM_PIXEL(worldAtlas,pin).rgb*255.+.5)+.5;
}
vec3 burstOrigin() {
    return impactPoint()+vec3(0.,0.,1.);
}
float damage() {
    return smoothstep(.49,.70,fireAge)*(1.-smoothstep(2.65,3.82,fireAge))*
        (2.6+fracture*4.2+burst*2.0);
}
Hit traverse(Ray ray) {
    Hit hit;
    hit.t=10000.;
    hit.material=0.;
    hit.normal=vec3(0,0,1);
    hit.point=vec3(0.);
    vec2 entry=bounds(ray,vec3(-4000000.,-4000000.,0.),vec3(4000000.,4000000.,LIMIT.z));
    entry.y=min(entry.y,134.);
    float t=max(0.,entry.x)+.0008;
    if(entry.y<t)return hit;
    vec3 cell=floor(ray.eye+t*ray.direction);
    vec3 delta=abs(inverseDirection(ray.direction));
    vec3 signStep=step(0.,ray.direction)*2.-1.;
    vec3 next=(cell+step(0.,ray.direction)-ray.eye)*inverseDirection(ray.direction);
    vec3 normal=vec3(0.,0.,1.);
    float hole=damage();
    vec3 center=hole>0.?impactPoint():vec3(0.);
    for(int i=0;i<196;i++){
        if(t>entry.y)break;
        float block=voxel(cell);
        vec3 chip=cell+.5-center;
        // Opposite turns glass-heavy architecture into a view through its skin.
        bool openGlass=abs(block-11.)<.1 && hash01(cell+7.)<.64*opposite*opposite;
        if(block>0. && !openGlass && (hole<=0. ||
           dot(chip,chip*(vec3(1.,1.,.79)))>hole*hole*(.83+.31*hash01(cell)))){
            hit.t=t;hit.material=block;hit.normal=normal;
            hit.point=ray.eye+t*ray.direction;
            break;
        }
        vec3 axis=vec3(0.);
        if(next.x<=min(next.y,next.z)){axis.x=1.;t=next.x;}
        else if(next.y<=next.z){axis.y=1.;t=next.y;}
        else{axis.z=1.;t=next.z;}
        cell+=axis*signStep;
        next+=axis*delta;
        normal=-axis*signStep;
    }
    return hit;
}
Ray camera(vec2 pixel) {
    vec2 p=(pixel-vec2(160.,89.))/180.;
    vec2 roam=destination(journeyClock);
    vec3 frame=routeFraming();
    float advance=roam.x-24.;
    vec2 tangent=normalize(destination(journeyClock+2.)-roam+vec2(.01,0.));
    float heading=atan(tangent.y,tangent.x);
    float approach=smoothstep(14.,60.,advance);
    bool tracking=abs(sceneIndex-8.)<.1 || abs(sceneIndex-9.)<.1 ||
                  abs(sceneIndex-16.)<.1 || abs(sceneIndex-20.)<.1 ||
                  abs(sceneIndex-21.)<.1 || abs(sceneIndex-31.)<.1;
    float tail=mix(frame.x,heading,.79*float(tracking));
    float drift=(1.-exp(-.012*motionClock))*.28;
    float az=mix(frame.x+drift,tail,approach)+(cameraX-.5)*1.18+opposite*.31;
    vec2 trail=vec2(cos(az),sin(az));
    vec3 target=vec3(roam+vec2((cameraX-.5)*13.,(cameraY-.5)*16.),
                     frame.y+6.*(cameraY-.5)+shape-.5);
    float dolly=exp2((.5-cameraZoom)*1.74);
    vec3 forward,right,up;
    Ray result;
    if(projection>2.5) {
        float distanceTo=mix(39.,46.,float(tracking))+20.*(.5-cameraZoom);
        result.eye=target-vec3(trail*distanceTo,0.);
        result.eye.z=frame.z+10.*(cameraY-.5)+4.*miniature;
        if(tracking){
            float lift=frame.z+8.*(cameraY-.5)+2.*miniature;
            float eyeX=roam.x-(25.+12.*(.5-cameraZoom));
            vec3 trackEye=vec3(eyeX,channelAt(eyeX)+(cameraX-.5)*5.,lift);
            vec3 trackLook=vec3(roam.x+10.,channelAt(roam.x+10.)+(cameraX-.5)*9.,target.z-1.1);
            float glide=smoothstep(54.,90.,roam.x);
            result.eye=mix(result.eye,trackEye,glide);
            target=mix(target,trackLook,glide);
        }
        forward=normalize(target-result.eye);
        right=normalize(cross(forward,vec3(0.,0.,1.)));
        up=cross(right,forward);
        result.direction=normalize(forward+.92*pow(dolly,.54)*(right*p.x+up*p.y));
    }else{
        float angle=projection<1.5 ? 1.53 : .65+.19*miniature;
        forward=normalize(vec3(cos(angle)*trail,-sin(angle)));
        right=normalize(cross(forward,vec3(0.,0.,1.)));
        up=cross(right,forward);
        float aperture=(projection<1.5?60.:(frame.y>13.?54.:48.))*dolly;
        result.eye=target-forward*74.+aperture*(right*p.x+up*p.y);
        result.direction=forward;
    }
    return result;
}
vec3 bodyColor() {
    float group=floor(sceneIndex/8.);
    vec3 ink=vec3(.39,.47,.49);
    if(group<.5) ink=vec3(.38,.48,.61);
    else if(group<1.5) ink=vec3(.51,.31,.27);
    else if(group<2.5) ink=vec3(.30,.43,.43);
    else ink=vec3(.49,.31,.45);
    return hueShift(ink,bodyHue+.075*sin(sceneIndex*1.7)+opposite*.085);
}
vec3 lampColor() {
    return hueShift(mix(vec3(1.,.68,.31),vec3(.47,.92,.99),opposite),
                    accentHue+.15*sin(sceneIndex*2.13));
}
bool hasScout(){return sceneIndex<.5;}
vec3 scoutPoint(float angle) {
    return vec3(destination(journeyClock)+vec2(19.*cos(angle),15.*sin(angle)),
                18.+mod(sceneIndex,6.)+1.7*cos(angle));
}
vec3 paint(float material,vec3 ink,vec3 lamp) {
    if(material<1.5)return .67*ink;
    if(material<2.5)return hueShift(ink,.08)*.83;
    if(material<3.5)return mix(ink,vec3(.35,.47,.58),.47);
    if(material<4.5)return hueShift(ink,-.18)*.91;
    if(material<5.5)return hueShift(ink,.27)*1.37;
    if(material<6.5)return mix(.65*ink,vec3(.13,.41,.60),.65);
    if(material<7.5)return .87*lamp;
    if(material<8.5)return mix(ink,vec3(.88,.80,.65),.54);
    if(material<9.5)return lamp;
    if(material<10.5)return ink*.53;
    if(material<11.5)return mix(ink,lamp,.28)*1.20;
    return mix(ink,lamp,.59);
}
vec3 lanternKeyDirection();
bool submerged(){return abs(sceneIndex-19.)<.1 || sceneIndex>31.5;}
bool vacuum(){
    return biome<.5 || abs(sceneIndex-5.)<.1 || abs(sceneIndex-7.)<.1 ||
           abs(sceneIndex-11.)<.1 || abs(sceneIndex-14.)<.1;
}
float atmosphereNoise(vec2 p){
    vec2 cell=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(seed(cell,17.),seed(cell+vec2(1.,0.),17.),f.x),
               mix(seed(cell+vec2(0.,1.),17.),seed(cell+1.,17.),f.x),f.y);
}
vec3 horizonColor(vec3 ink,vec3 lamp){
    if(submerged())return mix(vec3(.071,.17,.22),ink*.47,.26);
    if(abs(sceneIndex-16.)<.1)return mix(ink*vec3(.74,.88,1.02),lamp*.39,.38);
    return mix(ink*vec3(.45,.52,.58),lamp*.28,.29);
}
vec3 cinematicSky(vec3 dir,vec3 eye,vec3 ink,vec3 lamp){
    float elevation=max(0.,dir.z);
    vec3 horizon=horizonColor(ink,lamp);
    vec3 night=mix(vec3(.029,.051,.090),ink*.23,.30);
    vec3 key=lanternKeyDirection();
    float lightFacing=max(0.,dot(dir,key));
    if(submerged()){
        vec2 drift=(eye.xy+dir.xy*32.)*.065+vec2(-motionClock*.08,motionClock*.03);
        float caustic=atmosphereNoise(drift)+.38*atmosphereNoise(drift*3.1);
        float shaft=pow(max(0.,dir.z),2.4)*smoothstep(.48,.96,caustic);
        return mix(night*.72,horizon,.45+.3*elevation)+vec3(.08,.24,.29)*shaft;
    }
    vec3 c=mix(horizon,night,smoothstep(.03,.59,elevation));
    if(vacuum()){
        vec2 spherical=vec2(atan(dir.y,dir.x),asin(clamp(dir.z,-1.,1.)))*vec2(173.,117.);
        vec2 site=floor(spherical);
        float star=seed(site,3.);
        vec2 spot=vec2(seed(site,8.),seed(site,9.));
        float radius=length(fract(spherical)-spot);
        c+=mix(vec3(.31,.52,.76),lamp,.24)*(1.-smoothstep(.04,.15,radius))*step(.972,star);
        float band=exp(-abs(dir.z-.31-.18*sin(spherical.x*.012))*8.);
        c+=ink*.2*band*atmosphereNoise(spherical*.021);
        c+=mix(vec3(.51,.66,.77),lamp,.53)*pow(lightFacing,25.)*.37;
        return c;
    }
    if(dir.z>.018){
        float cloudDistance=clamp((48.-eye.z)/dir.z,0.,290.);
        vec2 drift=(eye.xy+dir.xy*cloudDistance)*.084-motionClock*vec2(.033,.011);
        float layers=atmosphereNoise(drift)*.64+atmosphereNoise(drift*2.13+7.)*.25+
                     atmosphereNoise(drift*4.67-3.)*.11;
        float cloud=smoothstep(.42,.71,layers)*smoothstep(.019,.125,dir.z);
        float silver=smoothstep(.42,.53,layers)*(1.-smoothstep(.55,.67,layers));
        c=mix(c,mix(ink*.32,horizon+.19*lamp,.30+.56*lightFacing),cloud*(.32+.52*weather));
        c+=lamp*silver*pow(lightFacing,4.)*.28;
    }
    c+=lamp*(.27*pow(lightFacing,11.)+.56*pow(lightFacing,260.));
    return c;
}
vec3 lanternHaze(vec3 c,Ray ray,float depth,vec3 ink,vec3 lamp){
    if(depth>140.)return c;
    vec3 mid=ray.eye+ray.direction*(depth*.72);
    float air=depth*(submerged()?(.0079+.0039*weather):(vacuum()?.0011:.0034));
    float lowMist=exp(-max(mid.z,0.)*.089)*(.36+.64*weather);
    float mist=1.-exp(-air*(.7+2.3*lowMist));
    vec3 fog=horizonColor(ink,lamp)+lamp*.13*pow(max(0.,dot(ray.direction,lanternKeyDirection())),5.);
    return mix(c,fog,mist);
}
// The key points from the surface toward the sun, in voxel coordinates (Z up).
vec3 lanternKeyDirection() { return vec3(-.69124,-.39301,.60638); }

float lanternSolid(vec3 cell, float radius, vec3 epicenter) {
    float m=voxel(cell);
    if (m<.5) return 0.;
    if (abs(m-11.)<.1 && hash01(cell+7.)<.64*opposite*opposite) return 0.;
    if (radius>.001) {
        vec3 d=cell+.5-epicenter;
        if(dot(d,d*vec3(1.,1.,.79))<=radius*radius*(.83+.31*hash01(cell))) return 0.;
    }
    return m;
}
float lanternOpacity(float m) {
    if(m<.5) return 0.;
    if(abs(m-11.)<.1) return .37;
    if(abs(m-5.)<.1) return .62;
    if(abs(m-6.)<.1) return .20;
    return 1.;
}
float lanternEmitter(float m) {
    if(abs(m-9.)<.1)return .78+.37*kick;
    if(abs(m-7.)<.1)return .39+.40*bass;
    if(abs(m-11.)<.1)return .035+.065*snare;
    return 0.;
}
// Exact grid crossings. A grazing ray through a small corner intercepts less
// of the solar disc than a full-cell traversal. Deeper blockers compound it.
float lanternSunVisibility(vec3 start,vec3 light,float hole,vec3 epicenter) {
    vec3 cell=floor(start), sg=sign(light), delta=abs(1./light);
    vec3 next=(cell+step(vec3(0.),light)-start)/light;
    float transmission=1., at=0.;
    for(int i=0;i<19;i++) {
        float leave=min(min(next.x,next.y),next.z);
        if(i>0) {
            float opacity=lanternOpacity(lanternSolid(cell,hole,epicenter));
            float penumbra=.075+.026*at;
            float coverage=smoothstep(.008,penumbra,leave-at);
            transmission*=1.-opacity*coverage;
            if(transmission<.025) break;
        }
        if(next.x<=min(next.y,next.z)){at=next.x;cell.x+=sg.x;next.x+=delta.x;}
        else if(next.y<=next.z){at=next.y;cell.y+=sg.y;next.y+=delta.y;}
        else{at=next.z;cell.z+=sg.z;next.z+=delta.z;}
        if(cell.z>=LIMIT.z || at>15.) break;
    }
    return transmission;
}
float lanternEclipse(vec3 q) {
    if(sceneIndex>=.5)return 0.;
    float phase=eclipsePhase<0.?fract(motionClock*.037):eclipsePhase;
    vec2 p=q.xy-vec2(mix(-15.,63.,phase),24.);
    return 1.-smoothstep(9.,15.+opposite*5.,length(p));
}
#ifdef LANTERN_EXPOSED_SKY
// Electrical weather uses a fixed address for each storm cell.
// The cloud, the grounded leader and its fork junctions retain that address
// through camera changes. A cell gets one short return stroke and an afterglow.
struct LanternStrike {
    vec3 ground;
    vec3 cloud;
    float address;
    float sequence;
    float age;
    float strength;
};
LanternStrike lanternStrike;
bool lanternStrikeReady=false;
float stormRand(float address,float seq,float salt){
    vec3 key=vec3(mod(address,263.),floor(address/263.)+mod(seq,179.),floor(seq/179.));
    return hash01(key+vec3(3.17,7.61,1.29)*salt+
                  vec3(1.93,3.83,11.27)*(worldSeed*7.1+sceneIndex*.716));
}
float stormRoof(vec2 xy){
    vec2 col=floor(xy);
    for(int i=0;i<32;i++){
        float z=31.-float(i);
        if(voxel(vec3(col,z))>.25)return z+1.;
    }
    return .04;
}
float stormPulse(float age){
    float mainStroke=smoothstep(.16,.235,age)*exp(-max(0.,age-.235)*6.9);
    float hotChannel=.18*smoothstep(.24,.40,age)*exp(-max(0.,age-.40)*3.65);
    return mainStroke+hotChannel;
}
void stormLocate(){
    if(lanternStrikeReady)return;
    lanternStrikeReady=true;
    lanternStrike.strength=0.;
    if(storm<.012)return;
    vec2 district=destination(journeyClock);
    // Storm cells are selected in world space. An incoming cloud can be
    // seen before the lens reaches its district; there is no moving bolt.
    float here=floor(district.x/45.);
    float best=0.;
    for(int i=0;i<3;i++){
        float address=here+float(i)-1.;
        float period=8.35+2.80*stormRand(address,0.,9.);
        float absolute=motionClock+period*stormRand(address,0.,2.);
        float seq=floor(absolute/period);
        float age=mod(absolute,period)-(.62+2.08*stormRand(address,seq,4.));
        if(age<0. || age>1.42)continue;
        float chance=.21+.49*storm+.29*weather;
        if(stormRand(address,seq,6.)>chance)continue;
        float x=(address+.34+.30*stormRand(address,seq,3.))*45.;
        float proximity=1.-smoothstep(20.,54.,abs(x-district.x));
        float weight=proximity*(.62+.38*storm)*smoothstep(.012,.56,storm);
        if(weight>best){
            best=weight;
            lanternStrike.address=address;lanternStrike.sequence=seq;lanternStrike.age=age;
            lanternStrike.ground.x=x;
        }
    }
    if(best<=.004)return;
    float address=lanternStrike.address,seq=lanternStrike.sequence,x=lanternStrike.ground.x;
    float side=stormRand(address,seq,8.)>.5?1.:-1.;
    vec2 station=vec2(x,channelAt(x)+side*(6.5+6.5*stormRand(address,seq,7.)));
    if(x>=0. && x<48.)station.y=24.+side*(3.5+6.*stormRand(address,seq,7.));
    // Prefer the higher of two actual columns on the settled bank. The toe
    // meets the exposed roof or quay, including structures from the atlas.
    vec2 neighbour=station+vec2(3.0*side,-3.0);
    float z0=stormRoof(station),z1=stormRoof(neighbour);
    if(z1>z0+1.){station=neighbour;z0=z1;}
    lanternStrike.ground=vec3(floor(station)+.5,z0+.10);
    float az=6.2831853*stormRand(address,seq,13.);
    vec2 wind=vec2(cos(az),sin(az));
    float span=27.+10.*stormRand(address,seq,14.);
    float baseHeight=max(37.,z0+span);
    // The star-field worlds discharge from infrastructure; there is no
    // atmospheric cloud flash in their vacuum. Subsea views see scattered
    // overhead light with the actual lightning kept above the water.
    if(vacuum())baseHeight=z0+12.+6.*stormRand(address,seq,15.);
    lanternStrike.cloud=vec3(lanternStrike.ground.xy+wind*(6.+5.*stormRand(address,seq,16.)),baseHeight);
    lanternStrike.strength=best;
}

vec3 stormNode(float index){
    float f=clamp(index/11.,0.,1.);
    vec3 p=mix(lanternStrike.cloud,lanternStrike.ground,f);
    float addr=lanternStrike.address,seq=lanternStrike.sequence;
    vec2 broad=vec2(sin(f*5.6+2.7*stormRand(addr,seq,19.)),
                    sin(f*7.0+3.2*stormRand(addr,seq,20.)));
    vec2 stepOffset=vec2(stormRand(addr,seq,33.+index),stormRand(addr,seq,58.+index))-.5;
    float bow=sin(3.14159265*f);
    p.xy+=bow*(2.95*broad+3.65*stepOffset);
    p.z+=bow*(stormRand(addr,seq,74.+index)-.5)*1.3;
    return p;
}
vec3 stormTone(vec3 lamp){
    return mix(vec3(.64,.79,1.0),lamp,.13+.09*opposite);
}

// Add the returned radiance once to the shaded material.
vec3 stormLightAt(vec3 point,vec3 normal,vec3 lamp){
    stormLocate();
    if(lanternStrike.strength<=.004)return vec3(0.);
    float pulse=stormPulse(lanternStrike.age)*lanternStrike.strength;
    if(pulse<.004)return vec3(0.);
    bool deep=abs(sceneIndex-19.)<.1 || sceneIndex>31.5;
    vec3 foot=lanternStrike.ground;
    vec3 upper=stormNode(5.);
    if(deep){foot.z=max(foot.z,31.);upper.z=max(upper.z,39.);}
    vec3 wire=upper-foot,base=foot+normalize(wire)*1.4;
    float f=clamp(dot(point-base,wire)/max(dot(wire,wire),.01),0.,1.);
    vec3 lampPoint=mix(base,upper,f);
    vec3 gap=lampPoint-point;
    float d2=max(dot(gap,gap),.04);
    if(d2>1225.)return vec3(0.);
    vec3 facing=gap*inversesqrt(d2);
    float cosine=max(0.,dot(normal,facing));
    if(cosine<.012)return vec3(0.);
    float transmit=1.;
    vec3 origin=point+normal*.11;
    // Test the first few voxels towards the conductor; a roof interrupts a
    // surface flash without extinguishing illuminated faces of the same wall.
    for(int i=0;i<5;i++){
        float travel=.40+float(i)*.91;
        if(travel*travel>=d2)break;
        float m=voxel(floor(origin+facing*travel));
        if(m>.25&&abs(m-6.)>.25){
            transmit*=abs(m-11.)<.25?.79:.14;
            if(transmit<.24)break;
        }
    }
    float local=(1.-smoothstep(17.,35.,sqrt(d2)))/(1.+d2*.018);
    float scatter=deep?.37:1.;
    vec3 tint=deep?vec3(.29,.63,.72):stormTone(lamp);
    return tint*(.94*pulse*cosine*local*transmit*scatter);
}

// Find distance to the *visible part* of a finite 3D segment. Clipping both
// endpoints against solid depth prevents a screened fork from leaking through
// a foreground facade even when its other endpoint remains in open sky.
void stormWire(Ray ray,float depth,vec3 a,vec3 b,float radius,float power,inout vec2 sum){
    if(power<.003)return;
    float da=dot(a-ray.eye,ray.direction),db=dot(b-ray.eye,ray.direction);
    float farBound=depth-.026;
    if(max(da,db)<.05 || min(da,db)>farBound)return;
    float lo=0.,hi=1.,dz=db-da;
    if(abs(dz)>.0001){
        float sa=(.05-da)/dz,sb=(farBound-da)/dz;
        lo=max(0.,min(sa,sb));hi=min(1.,max(sa,sb));
        if(hi<lo)return;
    }
    vec3 ab=b-a,eyeToA=a-ray.eye;
    vec3 axis=ab-ray.direction*dot(ab,ray.direction);
    vec3 projected=eyeToA-ray.direction*da;
    float u=clamp(-dot(projected,axis)/max(.000001,dot(axis,axis)),lo,hi);
    vec3 delta=projected+u*axis;
    float d2=dot(delta,delta);
    float dist=da+u*dz;
    float aa=projection>2.5?max(.045,dist*.00135):.090;
    float sigma=radius+aa;
    float skirt=sigma*3.5;
    if(d2>skirt*skirt*4.)return;
    float core=exp(-1.65*d2/(sigma*sigma))*radius/sigma;
    float bloom=exp(-1.75*d2/(skirt*skirt))*.27;
    sum=max(sum,power*vec2(core,bloom));
}

void stormLightning(Ray ray,float depth,vec3 ink,vec3 lamp,inout vec3 color){
    stormLocate();
    if(lanternStrike.strength<=.004)return;
    float time=lanternStrike.age,pulse=stormPulse(time),level=lanternStrike.strength;
    bool deep=abs(sceneIndex-19.)<.1 || sceneIndex>31.5;
    vec3 tint=stormTone(lamp);
    vec3 cloud=lanternStrike.cloud;
    vec3 seedRay=cloud-ray.eye;
    float projected=dot(seedRay,ray.direction);
    if(projected>.05 && projected<depth && biome>.5){
        vec3 gap=seedRay-projected*ray.direction;
        if(deep)gap*=vec3(.84,.84,.65);
        float halo=exp(-dot(gap,gap)/(deep?65.:31.));
        color+=(deep?vec3(.19,.44,.56):mix(tint,ink,.15))*halo*pulse*level*(deep?.32:.39);
    }
    if(deep)return;
    float reach=smoothstep(.02,.205,time);
    float leader=.18*smoothstep(0.,.08,time)*(1.-smoothstep(.17,.33,time));
    vec2 light=vec2(0.);
    vec3 top=stormNode(0.);
    for(int j=0;j<11;j++){
        float k=float(j);
        vec3 next=stormNode(k+1.);
        float portion=clamp(reach*11.-k,0.,1.);
        if(portion>.01)stormWire(ray,depth,top,mix(top,next,portion),.116-.027*k/11.,leader+pulse,light);
        top=next;
    }
    // Each fork grows from a specific trunk joint. Vertices are fixed for the
    // entire event, including the bright return down the established path.
    for(int j=0;j<3;j++){
        float fork=float(j),at=2.+2.*fork;
        float tip=clamp((reach-at/11.)*2.35,0.,1.);
        if(tip<=.01)continue;
        vec3 start=stormNode(at),last=start;
        float addr=lanternStrike.address,seq=lanternStrike.sequence;
        float az=6.2831853*stormRand(addr,seq,111.+fork);
        vec2 outward=vec2(cos(az),sin(az)),lateral=vec2(-outward.y,outward.x);
        float span=(6.2+3.5*stormRand(addr,seq,119.+fork))*(1.-.13*fork);
        for(int i=1;i<=4;i++){
            float s=float(i)*.25;
            float jag=stormRand(addr,seq,131.+fork*6.+float(i))-.5;
            vec2 xy=start.xy+s*span*outward+lateral*jag*2.0;
            vec3 next=vec3(xy,start.z-(.58+.17*fork)*span*s);
            float portion=clamp((tip-s+.25)*4.,0.,1.);
            if(portion>.01)stormWire(ray,depth,last,mix(last,next,portion),.080-.037*s,
                                    (.60-.18*s)*pulse+.43*leader,light);
            last=next;
        }
    }
    color+=level*(mix(tint,vec3(1.,.97,1.),.77)*1.62*light.x+tint*1.06*light.y);
}

#endif
// The surface, luminous front, spark trails and scattering medium share the
// impact address. All motion is an analytic function of the two held cue ages.
float ashNoise(vec3 p){
    vec3 cell=floor(p),f=fract(p); f=f*f*(3.-2.*f);
    vec3 yz=vec3(0.,1.,0.),zz=vec3(0.,0.,1.),xx=vec3(1.,0.,0.);
    vec2 a=vec2(hash01(cell),hash01(cell+zz));
    vec2 b=vec2(hash01(cell+xx),hash01(cell+xx+zz));
    vec2 d=vec2(hash01(cell+yz),hash01(cell+yz+zz));
    vec2 e=vec2(hash01(cell+xx+yz),hash01(cell+xx+yz+zz));
    vec2 plane=mix(mix(a,b,f.x),mix(d,e,f.x),f.y);
    return mix(plane.x,plane.y,f.z);
}
float blastFloor(vec3 at){
    vec2 cell=floor(at.xy);
    return min(at.z-.16,terrainRoof(cell));
}
vec3 blastSparkAt(vec3 center,vec3 velocity,float t){
    float drag=(1.-exp(-1.16*t))*.862;
    return center+velocity*drag+vec3(.45*t*t,-.16*t*t,-6.8*t*t);
}
void blastSparks(Ray ray,vec3 center,float age,float maxDepth,vec3 lamp,
                 out float emberT,out vec3 ember){
    emberT=100000.;ember=vec3(0.);
    if(age<0.||age>2.25)return;
    for(int i=0;i<26;i++){
        float id=float(i),r=hash01(vec3(id,7.1+worldSeed,sceneIndex));
        float n=hash01(vec3(id,sceneIndex+4.1,worldSeed+3.));
        float a=id*2.3999632+1.3*r;
        float delay=.035+.21*r;
        float t=age-delay;
        float life=.61+1.33*n;
        if(t<=0.||t>=life)continue;
        vec3 velocity=vec3(vec2(cos(a),sin(a))*(7.9+16.*r)*(1.+.19*fracture),
                           6.0+16.*n);
        vec3 tip=blastSparkAt(center,velocity,t);
        vec3 tail=blastSparkAt(center,velocity,max(0.,t-(.055+.126*r)));
        vec3 arm=tail-ray.eye,span=tip-tail;
        vec3 perp=arm-ray.direction*dot(arm,ray.direction);
        vec3 across=span-ray.direction*dot(span,ray.direction);
        float u=clamp(-dot(perp,across)/max(.00001,dot(across,across)),0.,1.);
        float dist=dot(arm+u*span,ray.direction);
        if(dist<.001||dist>=maxDepth||dist>=emberT)continue;
        float radius=(.14+.115*r)*(.40+.60*u);
        float radial=length(perp+u*across)/radius;
        if(radial>2.2)continue;
        float core=1.-smoothstep(.34,1.,radial);
        float halo=.19*exp(-radial*radial*.81);
        float cool=t/life;
        vec3 white=vec3(1.68,1.34,.89),copper=vec3(1.27,.45,.12),red=vec3(.65,.13,.035);
        vec3 heat=mix(mix(white,copper,smoothstep(.06,.62,cool)),red,smoothstep(.59,.99,cool));
        heat=mix(heat,lamp*1.40,.10*(1.-cool));
        ember=heat*(core+halo)*(.27+.73*u)*(1.-smoothstep(.78,1.,cool));
        emberT=dist;
    }
}
void blastPressure(Ray ray,vec3 center,float age,float maxDepth,vec3 lamp,
                   out float frontT,out vec3 front){
    frontT=100000.;front=vec3(0.);
    if(age<0.||age>.68)return;
    float radius=.8+28.*age/(1.+.84*age);
    vec3 ratio=vec3(1.,1.,1.24),o=(ray.eye-center)*ratio,v=ray.direction*ratio;
    float vv=dot(v,v),b=dot(o,v),dis=b*b-vv*(dot(o,o)-radius*radius);
    if(dis<=0.)return;
    float t=(-b-sqrt(dis))/vv;
    if(t<=.001)t=(-b+sqrt(dis))/vv;
    if(t<=.001||t>=maxDepth)return;
    vec3 q=ray.eye-center+ray.direction*t;
    vec3 normal=normalize(q*ratio*ratio);
    float limb=pow(1.-abs(dot(normal,ray.direction)),2.6);
    float ribs=.27+.73*smoothstep(.22,.75,ashNoise(q*.41+vec3(0,0,2)));
    float peak=(1.-smoothstep(.10,.68,age))*(.57+.42*burst);
    frontT=t;
    front=mix(vec3(1.5,.76,.33),lamp*1.35,.27)*(.07+.85*limb)*ribs*peak;
}
vec3 blastLightAt(vec3 point,vec3 lamp){
    float age=fireAge-.53;
    if(age<0.||age>1.20)return vec3(0.);
    vec3 d=point-burstOrigin();
    float d2=dot(d,d);
    float afterglow=(1.-smoothstep(.025,1.2,age))*.40;
    float ignition=.90*exp(-age*7.5);
    return mix(vec3(1.30,.56,.19),lamp,.26)*(afterglow+ignition)*(.61+.44*burst)/(1.+d2*.036);
}
void impactAtmosphere(Ray ray,float depth,vec3 ink,vec3 lamp,inout vec3 color){
    float quick=fireAge-.53,age=smokeAge-.53;
    bool hasHeat=quick>=0.&&quick<2.25;
    bool hasCloud=age>=0.&&age<8.40&&smoke>.001;
    if(!hasHeat&&!hasCloud)return;
    vec3 origin=burstOrigin();
    float t=max(age,0.),baseZ=blastFloor(origin);
    vec3 localFloor=vec3(origin.xy,baseZ);
    float floorGap=max(0.,origin.z-baseZ);
    // A high impact reaches the soil later, as its three-dimensional pressure
    // front intersects the ground. It cannot raise dust instantly below a roof.
    float groundAge=t-floorGap*.044;
    vec2 wind=vec2(.86+.30*worldSeed,-.27+.30*worldSeed);
    float strength=.84+.27*fracture+.16*burst;
    float rise=2.35*t+.56*sqrt(t);
    float puffSize=(1.55+1.72*sqrt(t)+.23*t)*strength;
    vec2 drift=wind*(.62*t+.094*t*t);
    vec3 puff=origin+vec3(drift,rise);
    float groundClock=max(0.,groundAge);
    float skirtRadius=(1.15+12.1*(1.-exp(-groundClock*.91))+1.26*groundClock)*strength;
    float skirtThickness=1.10+.94*sqrt(groundClock);
    float skirtLife=smoothstep(0.,.18,groundAge)*(1.-smoothstep(1.65,4.25,groundAge));
    vec3 boxLo=puff-vec3(puffSize*1.8,puffSize*1.8,puffSize*1.35);
    vec3 boxHi=puff+vec3(puffSize*1.8,puffSize*1.8,puffSize*1.32);
    boxLo=min(boxLo,origin-vec3(puffSize*.89,puffSize*.89,1.8));
    if(skirtLife>.001){
        float ext=skirtRadius+2.35*skirtThickness;
        boxLo=min(boxLo,localFloor-vec3(ext,ext,.65));
        boxHi=max(boxHi,localFloor+vec3(ext,ext,2.5+1.0*groundClock));
    }
    if(hasHeat){
        vec3 reach=vec3(21.,21.,19.);
        boxLo=min(boxLo,origin-reach);boxHi=max(boxHi,origin+reach);
    }
    vec2 bound=bounds(ray,boxLo,boxHi);
    float a=max(.001,bound.x),b=min(depth,bound.y);
    if(b<=a)return;
    float emberT=100000.,frontT=100000.;vec3 ember=vec3(0.),front=vec3(0.);
    if(hasHeat){
        blastSparks(ray,origin,quick,depth,lamp,emberT,ember);
        blastPressure(ray,origin,quick,depth,lamp,frontT,front);
    }
    if(!hasCloud){color+=ember+front;return;}
    // March only the medium, independently of the larger spark safety box.
    vec3 low=puff-vec3(1.72,1.72,1.30)*puffSize;
    vec3 high=puff+vec3(1.72,1.72,1.30)*puffSize;
    low=min(low,origin-vec3(.78*puffSize,.78*puffSize,1.6));
    if(skirtLife>.001){
        float w=skirtRadius+2.1*skirtThickness;
        low=min(low,localFloor-vec3(w,w,.47));
        high=max(high,localFloor+vec3(w,w,2.7+.85*groundClock));
    }
    vec2 fogBounds=bounds(ray,low,high);a=max(.001,fogBounds.x);b=min(depth,fogBounds.y);
    if(b<=a){color+=ember+front;return;}
    vec3 illumination=normalize(vec3(-.63,-.43,.81));
    float scattering=pow(clamp(dot(ray.direction,-illumination),0.,1.),3.);
    float cloudLife=smoothstep(0.,.18,t)*(1.-smoothstep(4.3,8.40,t));
    vec3 warmSoil=mix(vec3(.53,.37,.22),ink*.96,.32);
    vec3 coolSky=mix(ink,vec3(.49,.58,.63),.52);
    float stepT=(b-a)/21.,trans=1.;
    vec3 radiance=vec3(0.);
    for(int i=0;i<21;i++){
        float sampleT=a+(float(i)+.5)*stepT;
        if(emberT<sampleT){radiance+=trans*ember;emberT=100000.;ember=vec3(0.);}
        if(frontT<sampleT){radiance+=trans*front;frontT=100000.;front=vec3(0.);}
        vec3 p=ray.eye+ray.direction*sampleT-origin;
        vec3 q=(p-vec3(drift,rise))/puffSize;
        float z=p.z+floorGap;
        float ring=(length(p.xy-wind*.25*groundClock)-skirtRadius)/skirtThickness;
        float ash=0.,dust=0.,lit=0.,heat=0.;
        float lateral=length(q.xy);
        // Broad contiguous billows, with an outer rolling lip and a thinner
        // sheared wake underneath. Curl is advected rather than reseeded.
        if(cloudLife>.0&&lateral<1.84&&q.z<1.36&&p.z> -2.){
            vec3 phase=vec3(0.,0.,t*.09+worldSeed*8.);
            vec3 n=q*1.57+phase;
            float eddy=ashNoise(n);
            vec3 rolled=n+vec3(.74*q.y,-.84*q.x,.43*eddy)*(.28+.49*exp(-abs(q.z-.26)));
            float detailN=ashNoise(rolled*2.35+vec3(1.3,3.7,eddy));
            float r=lateral+.32*(eddy-.5)+.15*(detailN-.5);
            float crown=1.-length(vec2(r*.91,(q.z-.11)*1.21));
            float roll=.56-length(vec2((r-.69)*1.10,(q.z-.03)*1.32));
            float u=clamp(p.z/max(1.,rise),0.,1.);
            vec2 tail=(p.xy-drift*u*u)/puffSize;
            float stem=(.48+.20*u)-length(tail);
            stem=min(stem,min((p.z+1.4)/puffSize,(rise*.93-p.z)/puffSize));
            float shapeCloud=max(max(crown*.99,roll*1.16),stem*.76);
            ash=smoothstep(-.16,.38,shapeCloud+(eddy-.5)*.52+(detailN-.5)*.37);
            ash*=cloudLife*(.78+.42*detailN)*(.31+.69*smoke);
            lit=clamp(.44+.52*(q.z*.62-dot(q.xy,vec2(.60,.45)))+.21*(eddy-.5)+.19*scattering,0.,1.);
            heat=exp(-t*2.0)*exp(-dot(p,p)/max(1.,puffSize*puffSize))*(.50+.55*burst);
        }
        if(skirtLife>.001&&abs(ring)<2.05&&z>-.45&&z<3.0+.85*groundClock){
            float rumple=ashNoise(vec3(p.xy*.27-wind*t*.17,z*.48-groundClock*.33));
            float rollZ=z/(1.00+.47*sqrt(groundClock))-.39-.84*rumple;
            float ringD=length(vec2(ring*.74+(rumple-.5)*.73,rollZ));
            dust=skirtLife*(1.-smoothstep(.44,1.35,ringD))*smoothstep(-.42,.23,z);
            dust*=.57+.54*rumple;
        }
        float density=smoke*(.49*ash+.39*dust);
        if(density>.0006){
            vec3 soot=mix(vec3(.067,.074,.081)+ink*.073,coolSky*.92,lit);
            soot+=heat*vec3(1.26,.41,.081);
            vec3 soil=warmSoil*(.64+.47*scattering+.20*smoothstep(0.,3.2,z));
            float tau=1.-exp(-density*stepT);
            vec3 source=(.49*ash*soot+.39*dust*soil)/max(.0001,.49*ash+.39*dust);
            radiance+=trans*tau*source;
            trans*=1.-tau;
        }
    }
    // Air beyond the last smoke sample still transmits the remaining sparks.
    radiance+=trans*(ember+front);
    color=radiance+color*trans;
}

vec3 blockShade(Hit hit,Ray ray,vec3 ink,vec3 lamp) {
    vec3 q=hit.point, n=hit.normal, key=lanternKeyDirection();
    vec3 u=abs(n.x)>.5 ? vec3(0.,1.,0.) : vec3(1.,0.,0.);
    vec3 v=abs(n.z)>.5 ? vec3(0.,1.,0.) : vec3(0.,0.,1.);
    vec2 st=vec2(dot(q,u),dot(q,v));
    vec2 uv=fract(st), nearSide=step(vec2(.5),uv)*2.-1.;
    vec3 cell=floor(q-.003*n), exterior=cell+n;
    vec3 edgeU=u*nearSide.x,edgeV=v*nearSide.y;
    vec2 edgeDist=.5-abs(uv-.5);
    vec2 contact=1.-smoothstep(vec2(.01),vec2(.92),edgeDist+.20);
    float hole=damage();
    vec3 epicenter=vec3(0.);
    if(hole>.001)epicenter=impactPoint();
    float mu=lanternSolid(exterior+edgeU,hole,epicenter);
    float mv=lanternSolid(exterior+edgeV,hole,epicenter);
    float mc=lanternSolid(exterior+edgeU+edgeV,hole,epicenter);
    float pocket=.41*(lanternOpacity(mu)*contact.x+lanternOpacity(mv)*contact.y)
                +.25*lanternOpacity(mc)*contact.x*contact.y;
    float ao=1.-.64*min(1.,pocket);
    float direct=max(0.,dot(n,key)),sunVis=0.;
    if(direct>.001)sunVis=lanternSunVisibility(q+n*.016,key,hole,epicenter);
    float eclipse=lanternEclipse(q);
    vec3 scout=hasScout()?scoutPoint(motionClock*.24):vec3(10000000.);
    vec2 foot=q.xy-scout.xy+(scout.z-q.z)*key.xy/key.z;
    sunVis*=1.-.49*exp(-dot(foot,foot)*.19)*step(q.z,scout.z);
    sunVis*=1.-.96*eclipse;

    float m=hit.material;
    bool metal=abs(m-3.)<.1 || abs(m-12.)<.1;
    bool glass=abs(m-11.)<.1 || abs(m-5.)<.1;
    bool masonry=m<2.5 || abs(m-8.)<.1;
    bool lampFace=abs(m-9.)<.1 || abs(m-7.)<.1;
    vec3 base=paint(m,ink,lamp);
    if(abs(sceneIndex-19.)<.1 && abs(m-5.)<.1)
        base=mix(base,hueShift(vec3(.62,.26,.45),bodyHue+.07*opposite),.79);
    float coolSky=.53+.42*n.z+.16*max(0.,dot(n,vec3(.77,.64,0.)));
    vec3 indirect=(vec3(.25,.32,.41)+ink*.22)*coolSky*(1.-.41*eclipse)*ao;
    vec3 keyColor=mix(vec3(1.21,1.08,.91),vec3(1.12,1.09,1.00),.29*opposite);
    vec3 irradiance=indirect+keyColor*direct*sunVis;

    // Sample at fixed material-space texel centers. Only the lowest
    // frequencies survive wide cameras, so fast travel does not glitter.
    float pitch=mix(.105,.24,texels);
    vec2 point=(floor(st/pitch)+.5)*pitch;
    float frequency=ordinary((detail+.27)*.89);
    float mineral=hash01(vec3(floor(point*1.35),m+sceneIndex));
    float grain=hash01(vec3(floor(point*4.),m*2.7+sceneIndex));
    float clarity=1.-.72*smoothstep(25.,108.,hit.t);
    float faceShade=1.;
    float rough=.75;
    float reflectance=.03;
    float catchEdge=0.;
    vec3 materialNormal=n;
    if(masonry) {
        // Staggered stone and brick courses, with occasional form ties on
        // concrete. Horizontal slab tops keep a lower-contrast joint.
        vec2 span=m<1.5 ? vec2(3.1,1.72) : (m<2.5 ? vec2(1.94,.81) : vec2(3.5,1.25));
        float row=floor(point.y/span.y);
        vec2 uvPanel=fract(vec2(point.x/span.x+.5*mod(row,2.),point.y/span.y));
        vec2 edge=min(uvPanel,1.-uvPanel)*span;
        float mortar=1.-smoothstep(.025,.103,min(edge.x,edge.y));
        float blockTone=hash01(vec3(floor(point.x/span.x+.5*mod(row,2.)),row,m));
        vec2 pin=(uvPanel-vec2(.22,.69))*span;
        float tie=m<1.5?(1.-smoothstep(.045,.108,length(pin))):0.;
        faceShade=.94+.16*(blockTone-.5)+clarity*frequency*(.16*(mineral-.5)+.085*(grain-.5))
                  -.15*mortar-.13*tie;
        catchEdge=.045*(1.-smoothstep(.045,.19,abs(edge.y-.10)))*(1.-mortar);
    } else if(metal || glass || lampFace) {
        // Plates span several voxels. Fasteners and seams follow the material;
        // the long reflected horizon moves with the observer.
        vec2 span=glass?vec2(2.6,2.18):vec2(3.75,1.62);
        float row=floor(point.y/span.y);
        vec2 uvPanel=fract(vec2(point.x/span.x+.32*mod(row,2.),point.y/span.y));
        vec2 edges=min(uvPanel,1.-uvPanel)*span;
        float seam=1.-smoothstep(.022,.10,min(edges.x,edges.y));
        float lip=1.-smoothstep(.04,.15,abs(edges.y-.12));
        float rivet=(1.-smoothstep(.036,.092,length(edges-vec2(.23,.19))))*float(metal);
        float roll=hash01(vec3(floor(point.y*4.),floor(point.x*.43),m+19.));
        float mill=.045*roll+.04*mineral;
        faceShade=.97+frequency*clarity*(mill-.04)-seam*(glass?.33:.22)-rivet*.12;
        materialNormal=normalize(n+u*(mill-.035)*.42*clarity+v*(lip-.30)*.052*clarity);
        catchEdge=(.07*lip+.13*rivet)*(1.-.6*seam);
        rough=glass?.15:(abs(m-12.)<.1?.28:.53);
        reflectance=glass?.19:(metal?.34:.10);
        if(glass)base=mix(base,ink*vec3(.43,.66,.88),.66);
        if(abs(m-12.)<.1)base=mix(base,vec3(.74,.48,.24),.34);
    } else if(abs(m-10.)<.1) {
        float strata=.5+.5*sin(point.y*8.6+.55*floor(point.x*.62));
        faceShade=.92+.21*(mineral-.5)+clarity*frequency*(.13*(grain-.5)+.10*strata*(1.-n.z));
    } else if(abs(m-4.)<.1) {
        faceShade=.92+.15*mineral+.07*grain;
        rough=.54;
    }

    // The shared water function can replace this neutral base before the pass
    // returns. The surrounding walls still receive real aqua/amber practicals.
    if(abs(m-6.)<.1) {
        return base*(.35+.60*direct*sunVis+.16*n.z)*(1.-.22*eclipse);
    }

#ifdef LANTERN_EXPOSED_SKY
    bool wettable=!vacuum()&&abs(sceneIndex-8.)>.1&&abs(sceneIndex-13.)>.1;
    float wet=wettable?smoothstep(.51,.94,.62*weather+.55*storm+
                    .12*atmosphereNoise(q.xy*.19))*(.47+.53*max(0.,n.z)):0.;
    base*=1.-.21*wet;
    rough=mix(rough,.16,wet*.62);
    reflectance+=.065*wet;
#endif
    vec3 outColor=base*faceShade*irradiance;
    float fresnel=pow(1.-max(0.,dot(materialNormal,-ray.direction)),4.);
    vec3 reflection=reflect(ray.direction,materialNormal);
    vec3 reflectedHorizon=mix(ink*vec3(.30,.39,.54),vec3(.62,.69,.76),
                               smoothstep(-.12,.74,reflection.z));
    float band=exp(-abs(reflection.z-.12)*mix(13.,4.,rough));
    reflectedHorizon+=lamp*.29*band;
    float lobe=pow(max(0.,dot(reflection,key)),mix(66.,10.,rough));
    float spec=reflectance+fresnel*(1.-reflectance)*.52;
    vec3 reflectionTint=metal?mix(vec3(1.),base,.34):vec3(1.);
    outColor=mix(outColor,reflectedHorizon*reflectionTint,ordinary(spec*(1.-.39*rough)*ao));
    outColor+=(keyColor*lobe*(.04+reflectance*.83)+lamp*catchEdge*.32)*sunVis;

    // Near-field spill comes only from actual adjacent emitters or the scout.
    // Direct neighbours on the same plate provide the pool beside a lit sign.
    float lampU=lanternEmitter(lanternSolid(cell+edgeU,hole,epicenter));
    float lampV=lanternEmitter(lanternSolid(cell+edgeV,hole,epicenter));
    float nearby=(lanternEmitter(mu)+lampU*.78)*contact.x+
                 (lanternEmitter(mv)+lampV*.78)*contact.y+
                 lanternEmitter(mc)*contact.x*contact.y*.45;
    vec3 fromScout=scout-q;
    float scoutLight=(.42+.75*kick)/(1.+.25*dot(fromScout,fromScout));
    outColor+=lamp*(nearby*.30+scoutLight)*(.30+.70*base);
    float emit=lanternEmitter(m);
    if(emit>.001) {
        float core=lampFace?(.35+.62*(1.-smoothstep(.16,.50,abs(fract(point.y*.77)-.5)))):.61;
        outColor+=lamp*emit*(.54+.44*core)+vec3(.15,.13,.10)*emit*core;
    }
    if(abs(sceneIndex-19.)<.1&&abs(m-5.)<.1)
        outColor+=hueShift(vec3(.13,.025,.071),accentHue)*(.65+.35*snare);
    if(fireAge>=.53 && fireAge<1.73){
        vec3 direction=normalize(burstOrigin()-q+vec3(.001));
        float facing=.19+.81*max(0.,dot(n,direction));
        float lit=lanternSunVisibility(q+n*.025,direction,hole,epicenter);
        outColor+=blastLightAt(q,lamp)*base*(.32+.68*lit)*facing;
    }
#ifdef LANTERN_EXPOSED_SKY
    outColor+=stormLightAt(q,n,lamp)*(.35+.65*base);
#endif
    float weather=smoothstep(projection>2.5?18.:48.,projection>2.5?123.:158.,hit.t);
    vec3 aerial=mix(ink*.51,vec3(.27,.34,.40),.32);
    return mix(outColor,aerial,weather*(.20+.12*miniature));
}

#ifdef LANTERN_WATER_SURFACE
// Water is a surface of the voxel volume. Coordinates below use horizontal XY
// and vertical Z, including in the plan and isometric cameras.
float cwLiquid(vec3 cell){return 1.-step(.25,abs(voxel(cell)-6.));}
float cwNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    float s=sceneIndex*.73+worldSeed*9.1;
    return mix(mix(hash01(vec3(i,s)),hash01(vec3(i+vec2(1.,0.),s)),f.x),
               mix(hash01(vec3(i+vec2(0.,1.),s)),hash01(vec3(i+1.,s)),f.x),f.y);
}
vec3 cwEnvironment(vec3 origin,vec3 direction,vec3 ink,vec3 lamp,vec3 keyLight){
    // Angular coordinates fix the light sources and stars in the sky. No
    // reflection term depends on the projected coordinates of this fragment.
    vec3 sky=cinematicSky(direction,origin,ink,lamp);
    // A short reflected grid ray resolves the opposite bank, overhanging
    // piers, windows and luminous voxels. It never invokes the primary shader.
    vec3 inc=(step(vec3(0.),direction)*2.-1.)/max(abs(direction),vec3(.0002));
    vec3 delta=abs(inc),signs=step(vec3(0.),direction)*2.-1.;
    vec3 cell=floor(origin),next=(cell+step(vec3(0.),direction)-origin)*inc;
    for(int i=0;i<14;i++){
        float t=min(next.x,min(next.y,next.z));
        if(t>13. || cell.z>21.)break;
        vec3 axis=next.x<=min(next.y,next.z)?vec3(1,0,0):(next.y<=next.z?vec3(0,1,0):vec3(0,0,1));
        cell+=axis*signs;next+=axis*delta;
        float m=voxel(cell);
        if(m>.5 && abs(m-6.)>.25){
            vec3 n=-axis*signs;
            float direct=max(dot(n,keyLight),0.);
            vec3 object=paint(m,ink,lamp)*(.32+.61*direct);
            if(abs(m-9.)<.25 || abs(m-7.)<.25)object+=lamp*(.70+.29*energy);
            if(abs(m-11.)<.25)object+=lamp*.17;
            return mix(object,sky,.12+.39*smoothstep(4.,14.,t));
        }
    }
    return sky;
}

vec3 cinematicWater(Hit hit,Ray ray,vec3 ink,vec3 lamp,vec3 litBase){
    if(abs(hit.material-6.)>.25)return litBase;
    vec3 p=hit.point;
    float clock=motionClock;
    vec3 cell=floor(p-.012*hit.normal);
    vec3 keyLight=lanternKeyDirection();
    if(hit.normal.z<.55){
        // On an exposed ledge the water follows gravity instead of a flat
        // ripple normal. Aerated ropes remain registered to their brink.
        float alongFace=dot(p.xy,vec2(-hit.normal.y,hit.normal.x));
        float rib=cwNoise(vec2(alongFace*2.9,p.z*.64+clock*1.09));
        float thread=smoothstep(.49,.85,rib)*(.56+.44*sin(p.z*4.3+clock*6.4+.85*rib));
        vec3 wetFace=mix(vec3(.028,.17,.20),litBase,.52);
        return wetFace+mix(vec3(.44,.64,.64),lamp,.16)*thread*(.40+.20*bass);
    }

    // Canals advect along bends. Feature pools take a cross-current, with
    // their true wet/dry boundary established by the neighbouring cells.
    float center,offset,shore,widthHere,streamX;
    vec2 tangent;
    bool channel=abs(sceneIndex-31.)<.1||abs(sceneIndex-15.)<.1;
    if(!channel){
        tangent=normalize(vec2(.74+.16*sin(sceneIndex),.37+.20*cos(.62*sceneIndex)));
        widthHere=8.;
        streamX=dot(p.xy,tangent);
        offset=dot(p.xy,vec2(-tangent.y,tangent.x));
        shore=5.;
    }else{
        center=channelAt(p.x);
        tangent=normalize(vec2(1.,(channelAt(p.x+.55)-channelAt(p.x-.55))/1.10));
        streamX=p.x;
        offset=(p.y-center)*tangent.x;
        widthHere=max(1.1,outerBank(p.x)*tangent.x);
        shore=max(0.,widthHere-abs(offset));
    }
    vec2 across=vec2(-tangent.y,tangent.x);
    vec2 f=fract(p.xy);
    // These are genuine wet/dry boundaries. An occupied pier also creates
    // a wake in the high current, even if it sits in the middle of the run.
    shore=min(shore,mix(f.x,8.,cwLiquid(cell-vec3(1,0,0))));
    shore=min(shore,mix(1.-f.x,8.,cwLiquid(cell+vec3(1,0,0))));
    shore=min(shore,mix(f.y,8.,cwLiquid(cell-vec3(0,1,0))));
    shore=min(shore,mix(1.-f.y,8.,cwLiquid(cell+vec3(0,1,0))));
    float below=cwLiquid(cell-vec3(0,0,1));
    float submerge=mix(.42,1.62,below)+min(2.6,shore)*.39;
    float edgeband=1.-smoothstep(.05,.86,shore);
    float constrict=1.-smoothstep(1.3,5.3,widthHere);
    float current=.93+.46*constrict;
    float s=streamX-clock*current;
    // Advected long crests, oblique chop and capillary waves of independent
    // wavelength. Analytic derivatives keep highlights on the crest slopes.
    float swell=1.03*s+.49*sin(.57*offset+.10*streamX);
    float chop=2.78*s+1.34*offset+.72*sin(.63*s-1.04*offset);
    float tiny=5.16*s-2.47*offset+.46*sin(.76*s+1.48*offset);
    float ds=(.091+.031*bass)*cos(swell)+(.081+.041*constrict)*cos(chop)+(.052+.035*hats)*cos(tiny);
    float dc=.025*cos(swell)*cos(.57*offset+.10*streamX)+.062*cos(chop)-.050*cos(tiny);
    float seam=cwNoise(vec2(s*.33+sceneIndex,offset*.70));
    float whirl=(.62+.38*seam)*edgeband;
    dc+=.094*whirl*cos(2.27*s-3.1*offset+5.*seam);
    vec3 normal=normalize(vec3(-tangent*ds-across*dc,1.));
    vec3 v=-ray.direction;
    float noV=clamp(dot(normal,v),0.,1.);
    float fresnel=.035+.90*pow(1.-noV,4.2);
    vec3 reflected=reflect(ray.direction,normal);
    reflected.z=max(.014,reflected.z);reflected=normalize(reflected);
    vec3 reflectedLight=cwEnvironment(p+vec3(0.,0.,.053),reflected,ink,lamp,keyLight);

    // Absorption increases towards the thalweg. Transmitted caustic bands
    // cross the ochre/green bed in the shallows, rather than brightening sky.
    float pathLength=submerge/(.54+.46*noV);
    vec3 transmit=exp(-pathLength*vec3(.85,.37,.25));
    vec3 bed=mix(vec3(.43,.55,.40),ink*.75+lamp*.22,.38);
    float converge=abs(sin(chop+.41*sin(tiny))+.66*sin(1.29*swell+1.54*offset));
    float caustic=(1.-smoothstep(.05,.26,converge))*(.21+.29*edgeband);
    vec3 body=mix(vec3(.017,.12,.17),litBase,.26);
    body=mix(body,bed*(.73+.36*seam)+caustic*vec3(.70,.92,.73),transmit);
    float exposure=clamp(dot(litBase,vec3(.21,.72,.07))/.32,.52,1.33);
    body*=.72+.28*exposure;
    vec3 outColor=mix(body,reflectedLight,fresnel);
    vec3 halfSun=normalize(v+keyLight);
    outColor+=mix(vec3(.99,.92,.70),lamp,.20)*(.37+.15*hats)*pow(max(0.,dot(halfSun,normal)),93.);
    // The survey lamp's glint uses the same craft position as its solid hull.
    vec3 toLamp=(hasScout()?scoutPoint(clock*.24):vec3(10000000.))-p;
    float distance2=max(1.,dot(toLamp,toLamp));
    float returnLight=pow(max(0.,dot(reflected,toLamp*inversesqrt(distance2))),42.);
    outColor+=lamp*(.49+.36*kick)*returnLight/(1.+distance2*.0015);

    // Broken laces in the shear zone at the bank. Fast constrictions carry
    // small streaks through the centre; clear, slow pools retain open water.
    float breaker=sin(chop+.84*sin(1.02*s+offset)+1.77*seam);
    float scour=edgeband*smoothstep(.25,.76,seam+.19*breaker)
               +.30*constrict*smoothstep(.69,.91,seam)*smoothstep(.54,.96,breaker);
    float lace=1.-smoothstep(.13,.47,abs(breaker+.57*sin(tiny)));
    float foam=clamp(scour*(.13+.68*lace)*(.79+.21*bass),0.,.81);
    vec3 froth=mix(vec3(.69,.82,.77),litBase+vec3(.30,.39,.34),.37);
    return mix(outColor,froth,foam);
}

#endif
void addBox(Ray ray,vec3 center,vec3 halfSize,vec3 color,inout float depth,inout vec3 c) {
    vec2 span=bounds(ray,center-halfSize,center+halfSize);
    if(span.x>.001&&span.x<span.y&&span.x<depth) {
        vec3 p=(ray.eye+ray.direction*span.x-center)/halfSize;
        float face=step(.985,p.z)*.31+step(.986,abs(p.x))*.16;
        c=color*(.62+face)+vec3(.035);
        depth=span.x;
    }
}
// A clump fits inside its five-unit address. The camera ray visits occupied
// addresses in depth order, including reeds seen against the distant bank.
const float GRASS_TILE=5.;
float grassRandom(vec2 address,float salt){
    // Fold long eastings before the small fractional hash.
    vec2 hi=floor(address/251.);
    return hash01(vec3(address-hi*251.,salt+37.*hash01(vec3(hi,worldSeed+salt))));
}
// The natural substrate was authored separately from buildings and trees. Test
// the actual top voxel and the air immediately above before planting here.
bool grassSupport(vec2 p,out float z,out float shore,out bool wet){
    vec2 cell=floor(p);
    shore=abs(cell.y-channelAt(cell.x))-outerBank(cell.x);
    z=terrainRoof(cell);
    if(z<=0.)return false;
    float soil=voxel(vec3(cell,z-1.));
    wet=abs(soil-6.)<.2;
    if(abs(soil-10.)>.2&&!wet&&abs(soil-4.)>.2)return false;
    if(wet&&(shore< -1.45||shore>1.4))return false;
    if(voxel(vec3(cell,z))>.5)return false;
    if(fireAge>.49&&fireAge<3.82){
        vec3 q=vec3(cell+.5,z-.5)-impactPoint();
        float hole=damage();
        if(dot(q,q*vec3(1.,1.,.79))<hole*hole*(.83+.31*hash01(vec3(cell,z-1.))))return false;
    }
    return true;
}
// Intersection of a tapered ribbon, with a folded midrib. Width and lean are
// genuine world dimensions. Every camera sees the same roots and blade tips.
void grassRibbon(Ray ray,vec3 a,vec3 b,vec2 widthAxis,vec2 radii,
                 vec3 darkLeaf,vec3 litLeaf,inout float depth,inout vec3 color){
    vec3 u=vec3(widthAxis,0.),v=b-a,n=cross(u,v);
    float den=dot(n,ray.direction);
    if(abs(den)<.00007)return;
    float t=dot(n,a-ray.eye)/den;
    if(t<=0.||t>=depth)return;
    vec3 q=(ray.eye-a)+ray.direction*t;
    float h=dot(cross(u,q),n)/dot(n,n);
    if(h<0.||h>1.)return;
    float w=dot(q-h*v,u),r=mix(radii.x,radii.y,h);
    if(abs(w)>r)return;
    float fold=.28+.35*step(0.,w)+.20*h+.12*abs(dot(normalize(n),vec3(-.57,-.36,.74)));
    color=mix(darkLeaf,litLeaf,fold);
    depth=t;
}
void livingTerrain(Ray ray,Hit ground,vec3 ink,vec3 lamp,inout float depth,inout vec3 c){
    bool planted=abs(sceneIndex-10.)<.1 || abs(sceneIndex-15.)<.1 ||
                 abs(sceneIndex-24.)<.1 || abs(sceneIndex-28.)<.1 ||
                 abs(sceneIndex-29.)<.1 || abs(sceneIndex-31.)<.1;
    if(!planted)return;
    // Restrict to the height of the natural substrate and to a finite physical
    // viewing radius. No iteration over atlas roofs or distant stars is needed.
    float zInv=inverseDirection(ray.direction).z;
    float za=(.5-ray.eye.z)*zInv,zb=(15.5-ray.eye.z)*zInv;
    float t=max(0.,min(za,zb))+.0003,exitT=min(depth,max(za,zb));
    if(exitT<=t)return;
    float pathLength=length(ray.direction.xy);
    exitT=min(exitT,t+82./max(.05,pathLength));
    vec2 tile=floor((ray.eye.xy+t*ray.direction.xy)/GRASS_TILE);
    vec2 d=ray.direction.xy;
    vec2 signs=step(vec2(0.),d)*2.-1.;
    vec2 inv=signs/max(abs(d),vec2(.00001));
    vec2 next=((tile+step(vec2(0.),d))*GRASS_TILE-ray.eye.xy)*inv;
    vec2 delta=GRASS_TILE*abs(inv);
    bool forest=abs(biome-2.)<.4;
    bool shoreWorld=abs(biome-3.)<.4;
    bool arid=abs(biome-1.)<.4;
    bool village=abs(biome-5.)<.4;
    float richness=forest?.86:(shoreWorld?.68:(village?.50:(arid?.30:.13)));
    vec3 greens=forest?vec3(.35,.58,.23):(shoreWorld?vec3(.21,.51,.40):
                 village?vec3(.50,.51,.27):(arid?vec3(.67,.51,.27):vec3(.42,.45,.35)));
    greens=hueShift(greens,bodyHue+.06*opposite);
    for(int walk=0;walk<24;walk++){
        if(t>exitT||t>depth)break;
        float r=grassRandom(tile,3.+sceneIndex*.71);
        vec2 offset=vec2(grassRandom(tile,19.),grassRandom(tile,26.))-.5;
        vec2 root=(tile+.5)*GRASS_TILE+offset*.95;
        float endT=min(exitT,min(next.x,next.y));
        float along=clamp(dot(root-ray.eye.xy,d)/max(.00001,dot(d,d)),t,max(t,endT));
        vec2 closest=(ray.eye.xy-root)+d*along;
        if(r<richness+.30&&dot(closest,closest)<3.76){
            float z,shore;bool wet;
            if(grassSupport(root,z,shore,wet)){
                bool rush=abs(shore)<2.8;
                float patch=.76+.24*sin(floor(root.x/9.)*.72+root.y*.17);
                float chance=richness*patch+(rush?.30:0.);
                if(r<chance){
                    float growth=(.62+.46*grassRandom(tile,43.))*(rush?1.25:1.);
                    float stalk=(forest?2.05:(shoreWorld?2.45:(village?1.75:1.42)))*growth;
                    if(rush)stalk+=.40;
                    vec3 base=vec3(root,z+(wet?-.22:.003));
                    // Coherent wind runs over groups. Individual blades flex
                    // by differing amounts while the heavy root stays fixed.
                    float gust=sin(motionClock*.83+mod(root.x,512.)*.18+root.y*.17);
                    float smallWave=sin(motionClock*1.77+root.y*.49+r*7.);
                    vec2 wind=vec2(.46,.22)*(.37+.70*gust)+vec2(-.10,.13)*smallWave;
                    vec3 darkLeaf=mix(ink*.38,greens*.48,.71);
                    vec3 litLeaf=mix(greens,mix(greens,lamp,.52),r*.66);
                    litLeaf*=.99+.17*detail+.15*max(0.,gust);
                    if(rush)litLeaf=mix(litLeaf,mix(greens,vec3(.79,.68,.43),.34),.53);
                    if(ground.material>0.&&ground.normal.z>.8&&abs(ground.point.z-z)<.12){
                        vec2 g=ground.point.xy-root;
                        float contact=1.-smoothstep(.12,.61,length(g*vec2(.94,1.35)));
                        vec2 tip=vec2(.69,.49)*stalk+.37*wind;
                        float u=clamp(dot(g,tip)/max(.02,dot(tip,tip)),0.,1.);
                        float lengthShadow=1.-smoothstep(.035,.22*(1.-.65*u),length(g-tip*u));
                        c*=1.-.29*contact-.21*lengthShadow;
                    }
                    vec3 extent=vec3(1.82,1.82,stalk+.39);
                    vec2 bound=bounds(ray,base-vec3(extent.xy,.06),base+extent);
                    if(bound.y>=max(0.,bound.x)&&bound.x<depth){
                        float turn=6.2831853*grassRandom(tile,57.);
                        int count=2+int(4.*grassRandom(tile,39.));
                        if(rush&&count<3)count=3;
                        for(int j=0;j<5;j++){
                            if(j>=count)break;
                            float n=float(j);
                            float angle=turn+n*2.39996+.21*sin(n*2.15+r*9.);
                            vec2 spread=vec2(cos(angle),sin(angle));
                            vec2 axis=vec2(-spread.y,spread.x);
                            float tall=stalk*(.48+.47*fract(.61+n*.382+r*.2));
                            if(j==0)tall=stalk;
                            float lean=(j==0&&rush?.23:.52+.22*sin(n*1.8+r));
                            vec3 foot=base+vec3(spread*(.12+.07*mod(n,2.)),0.);
                            vec3 elbow=foot+vec3(spread*lean*.33+wind*.15,tall*.56);
                            vec3 tip=foot+vec3(spread*lean+wind*(.59+.12*n),tall);
                            float broad=(forest?.23:(shoreWorld?.19:.155))*(.76+.32*growth);
                            if(j==0&&rush)broad=.115;
                            grassRibbon(ray,foot,elbow,axis,vec2(broad*.60,broad),darkLeaf,litLeaf,depth,c);
                            grassRibbon(ray,elbow,tip,axis,vec2(broad,.012),darkLeaf*.95,litLeaf*1.10,depth,c);
                            if(j==0&&rush){
                                vec3 seedColor=mix(greens*.59,mix(lamp,vec3(.67,.44,.23),.54),.48);
                                vec3 neck=mix(elbow,tip,.79);
                                grassRibbon(ray,neck,tip+vec3(0.,0.,.075),axis,vec2(.15,.10),seedColor*.63,seedColor*1.28,depth,c);
                            }
                        }
                    }
                }
            }
        }
        if(next.x<next.y){t=next.x;next.x+=delta.x;tile.x+=signs.x;}
        else{t=next.y;next.y+=delta.y;tile.y+=signs.y;}
    }
}

void vessels(Ray ray,vec3 ink,vec3 lamp,inout float depth,inout vec3 c) {
    // The scout turns with the tangent of its survey orbit. Its light and
    // shadow use the same position as the craft, even during a camera cut.
    float angle=motionClock*.24+sceneIndex*.28;
    vec3 craft=scoutPoint(angle);
    vec2 forward=normalize(vec2(-19.*sin(angle),15.*cos(angle)));
    vec2 right=vec2(forward.y,-forward.x);
    Ray local;
    vec3 offset=ray.eye-craft;
    local.eye=vec3(dot(offset.xy,right),dot(offset.xy,forward),offset.z);
    local.direction=vec3(dot(ray.direction.xy,right),dot(ray.direction.xy,forward),ray.direction.z);
    vec3 shell=mix(ink,vec3(.23,.31,.39),.46);
    vec3 hot=lamp*(1.05+.57*kick);
    addBox(local,vec3(0.,0.,-.23),vec3(1.28,1.80,.28),shell*.70,depth,c);
    addBox(local,vec3(0.,.02,.01),vec3(1.40,1.95,.28),shell,depth,c);
    addBox(local,vec3(0.,1.94,-.06),vec3(.94,.62,.18),shell*.87,depth,c);
    addBox(local,vec3(0.,2.51,-.07),vec3(.52,.34,.11),shell*.75,depth,c);
    addBox(local,vec3(0.,.62,.36),vec3(.74,.91,.26),mix(ink*.55,lamp,.26),depth,c);
    addBox(local,vec3(0.,.73,.57),vec3(.63,.80,.042),ink*.42+vec3(.09,.19,.25),depth,c);
    addBox(local,vec3(0.,-.50,.04),vec3(2.54,.62,.16),shell*.86,depth,c);
    for(int sideIndex=0;sideIndex<2;sideIndex++){
        float side=float(sideIndex)*2.-1.;
        addBox(local,vec3(side*1.77,-.81,.19),vec3(.38,1.04,.24),shell,depth,c);
        addBox(local,vec3(side*1.79,-1.80,.13),vec3(.25,.23,.115),hot,depth,c);
        addBox(local,vec3(side*2.45,-.34,.22),vec3(.10,.28,.07),hot*.75,depth,c);
    }
}
void reefDrift(Ray ray,inout vec3 c,float depth){
    if(!submerged())return;
    vec2 district=floor(destination(journeyClock)/DISTRICT_SIZE);
    for(int bubble=0;bubble<8;bubble++){
        float i=float(bubble), phase=fract(motionClock*.11+seed(district,i+27.));
        vec2 base=districtCenter(district+vec2(floor(i/3.)-1.,mod(i,3.)-1.));
        vec3 center=vec3(base+phase*vec2(2.1,-1.3),2.3+phase*22.);
        vec3 segment=center-ray.eye;
        float at=dot(segment,ray.direction);
        if(at<=0.||at>=depth)continue;
        float radius=length(segment-ray.direction*at);
        float size=.17+.20*seed(district,i+10.);
        float outline=smoothstep(size*.54,size*.89,radius)*(1.-smoothstep(size*.89,size,radius));
        float cycle=smoothstep(0.,.17,phase)*(1.-smoothstep(.80,1.,phase));
        c+=vec3(.19,.41,.47)*outline*cycle;
    }
}
void impacts(Ray ray,vec3 lamp,vec3 ink,inout float depth,inout vec3 color) {
    if(fireAge>=3.)return;
    vec3 at=burstOrigin();
    if(fireAge<.53) {
        float t=fireAge/.53;
        vec3 origin=at+vec3(-14.,-12.,3.+mod(sceneIndex,5.));
        vec3 shot=mix(origin,at,t);
        shot.z+=20.*t*(1.-t);
        addBox(ray,shot,vec3(.65,.65,.65),lamp*1.39,depth,color);
        addBox(ray,shot-1.22*normalize(at-origin),vec3(.32),lamp*.77,depth,color);
    } else if(fireAge<3.) {
        float age=fireAge-.53;
        float fade=1.-smoothstep(1.55,2.47,age);
        for(int i=0;i<24;i++){
            float j=float(i), seed=j+sceneIndex*3.47;
            float a=j*2.399963+fract(seed*.37);
            float kickOut=5.+17.*hash01(vec3(seed,3.,worldSeed));
            vec3 velocity=vec3(kickOut*vec2(cos(a),sin(a)),8.+15.*hash01(vec3(seed,4.,2.)));
            vec3 spot=at+age*velocity-vec3(0.,0.,10.4*age*age);
            if(spot.z<1.)continue;
            float grain=.64+.58*hash01(vec3(sceneIndex,1.,2.));
            float size=(.26+grain*hash01(vec3(seed,1.,3.)))*(1.+fracture*.46)*fade;
            float heat=exp(-age*2.6)*(.7+burst*.45);
            addBox(ray,spot,vec3(size),mix(ink*.61,lamp*1.15,ordinary(heat)),depth,color);
        }

    }
}
vec3 lensGhost(Ray ray,vec3 light,vec3 lamp,float level,float depth) {
    vec3 radial=light-ray.eye;
    float plane=dot(ray.direction,radial);
    if(plane<0.)return vec3(0.);
    vec3 right=normalize(vec3(ray.direction.y+.0001,-ray.direction.x,0.));
    vec3 up=cross(right,ray.direction);
    vec2 smear=vec2(dot(radial,right),dot(radial,up))/max(12.,plane);
    float r2=dot(smear,smear);
    float glow=.36*exp(-r2*3300.)+.12*exp(-r2*430.);
    float slit=exp(-abs(smear.y)*880.-abs(smear.x)*26.);
    float lightVisible=1.-.94*smoothstep(.1,1.3,plane-depth);
    return lamp*(glow+.18*slit)*lightVisible*level;
}
#ifdef LANTERN_EXPOSED_SKY
// Rows of precipitation follow a sheared world-space grid. Rain is a continuous
// train on each wind line. The same phase times the strike on the top surface.
vec3 weatherRow(vec2 cell,float salt){
    vec2 hi=floor(cell/127.);
    vec2 lo=cell-hi*127.;
    float lane=sceneIndex*1.47+salt+37.*hash01(vec3(hi,17.));
    return vec3(hash01(vec3(lo,lane)),hash01(vec3(lo,lane+7.)),hash01(vec3(lo,lane+11.)));
}
float emberSource(vec2 p,float z){
    if(abs(sceneIndex-11.)<.2){
        // Two rectangular chimneys in the original foundry, then industrial
        // districts emitting from the roofline. No glowing confetti off yard.
        if(all(greaterThanEqual(p,vec2(0.)))&&all(lessThan(p,vec2(48.)))){
            float chimney=min(length(p-vec2(12.5,25.5)),length(p-vec2(33.5,25.5)));
            return (1.-smoothstep(2.,8.,chimney))*smoothstep(25.2,28.2,z);
        }
        float furnace=voxel(vec3(floor(p),floor(z-2.)));
        return step(2.5,furnace)*(1.-smoothstep(22.,33.,z));
    }
    float heat;
    if(all(greaterThanEqual(p,vec2(0.)))&&all(lessThan(p,vec2(48.)))){
        vec2 along=clamp(p,vec2(23.,7.),vec2(24.,38.));
        float flow=min(length(p-along),distance(p,vec2(clamp(p.x,9.,33.),26.)));
        heat=1.-smoothstep(2.,7.,flow);
    }else{
        heat=1.-smoothstep(outerBank(p.x)-.5,outerBank(p.x)+2.,abs(p.y-channelAt(p.x)));
    }
    return heat*smoothstep(2.,5.,z)*(1.-smoothstep(9.,21.,z));
}
void voxelWeather(Ray ray,Hit ground,float depth,vec3 ink,vec3 lamp,inout vec3 color){
    // Submerged routes already suspend bubbles. Airless orbital districts
    // keep their vacuum. Snow, hot plumes and rain have different velocities.
    bool snow=abs(sceneIndex-1.)<.2;
    bool ember=abs(sceneIndex-11.)<.2 || abs(sceneIndex-13.)<.2;
    if(submerged() || (vacuum() && !ember))return;
    float strength=clamp(.64*weather+.63*storm,0.,1.);
    strength=smoothstep(.11,.97,strength);
    if(strength<.005)return;
    // Dry arid air only supports a sparse squall late in the storm.
    if(biome>.5 && biome<1.5 && !ember)strength*=smoothstep(.39,.92,storm);
    if(strength<.005)return;
    float grid=snow?2.8:(ember?2.55:2.85);
    float speed=snow?1.8:(ember?-2.65:13.8);
    vec2 lean=snow?vec2(-.31,.14):(ember?vec2(.23,-.09):vec2(-.246,.087));
    // A change in storm increases population and light. Existing drops retain
    // their trajectories, even during a hard fader throw.
    vec2 eye=ray.eye.xy-lean*ray.eye.z;
    vec2 aim=ray.direction.xy-lean*ray.direction.z;
    vec2 axisSign=step(vec2(0.),aim)*2.-1.;
    vec2 inverse=axisSign/max(abs(aim),vec2(.0001));
    vec2 clip=bounds(ray,vec3(-4000000.,-4000000.,.2),vec3(4000000.,4000000.,37.));
    float a=max(.25,clip.x);
    float end=min(clip.y,min(depth,125.));
    vec2 cell=floor((eye+aim*(a+.001))/grid);
    vec2 next=((cell+step(vec2(0.),aim))*grid-eye)*inverse;
    vec2 stride=grid*abs(inverse);
    float aim2=max(.00001,dot(aim,aim));
    vec3 wind=normalize(vec3(lean,1.));
    vec3 silver=mix(vec3(.54,.72,.84),lamp,.16);
    float skyLight=.68+.29*max(0.,dot(ray.direction,vec3(-.60,-.23,.74)));
    for(int row=0;row<17;row++){
        if(a>=end)break;
        float b=min(end,min(next.x,next.y));
        vec3 r=weatherRow(cell,1.);
        float visible=smoothstep(r.z-.13,r.z+.12,strength*(ember?.83:1.08));
        if(visible>.001){
            vec2 center=(cell+.21+.58*r.xy)*grid;
            float phase=6.2831853*r.y;
            if(snow||ember)
                center+=vec2(.29*sin(motionClock*.62+phase),.21*cos(motionClock*.48+phase*1.7));
            float closest=clamp(dot(center-eye,aim)/aim2,a,b);
            float rayZ=ray.eye.z+ray.direction.z*closest;
            float gap=(snow?7.8:(ember?6.7:11.8))+3.1*r.x;
            float headZ=gap*fract(r.y-motionClock*speed/gap);
            float z=headZ+gap*floor((rayZ-headZ)/gap+.5);
            vec3 head=vec3(center+lean*z,z);
            float halfLength=snow?.062:(ember?.10:(.23+.23*r.x));
            vec3 from=head-ray.eye;
            vec3 across=from-ray.direction*dot(from,ray.direction);
            vec3 axis=wind-ray.direction*dot(wind,ray.direction);
            float u=clamp(-dot(axis,across)/max(.0001,dot(axis,axis)),-halfLength,halfLength);
            vec3 nearest=from+u*wind;
            float t=dot(nearest,ray.direction);
            vec3 miss=nearest-t*ray.direction;
            float radius=(snow?.102:(ember?.083:.043))*(.77+.63*r.x);
            float aa=.034+.00072*max(0.,t);
            float distanceTo=length(miss);
            if(distanceTo<radius+aa && t>0. && t<depth-.012 && z>.3 && z<37.){
                float lit=1.-smoothstep(max(0.,radius-.55*aa),radius+aa,distanceTo);
                lit*=smoothstep(.3,2.8,t)*(1.-smoothstep(77.,125.,t));
                // Fade out long sight lines across individual DDA cell exits.
                lit*=1.-smoothstep(13.,17.,float(row));
                if(ember)lit*=emberSource(center,z);
                else if(voxel(floor(head))>.5||voxel(floor(head+vec3(0.,0.,2.4)))>.5)lit=0.;
                if(snow){
                    float glint=.59+.41*pow(.5+.5*cos(motionClock*1.7+phase),2.);
                    color=mix(color,vec3(.86,.90,.94),lit*visible*glint*.83);
                }else if(ember){
                    vec3 coals=mix(vec3(.92,.21,.055),vec3(1.25,.84,.32),r.x*r.x);
                    color+=coals*lit*visible*(.60+.32*cos(motionClock*1.3+phase));
                }else{
                    float headLight=.78-.22*u/halfLength;
                    color=mix(color,silver,lit*visible*headLight*skyLight*.68);
                }
            }
        }
        if(next.x<=next.y){a=next.x;next.x+=stride.x;cell.x+=axisSign.x;}
        else{a=next.y;next.y+=stride.y;cell.y+=axisSign.y;}
    }
    if(ember||snow||ground.material<.5||ground.normal.z<.8||ground.t>depth+.013)return;
    // Surface event comes from the very same wind line and falling head. On
    // water it propagates; bare dirt briefly darkens; hard roofs catch a crown.
    vec2 at=ground.point.xy-lean*ground.point.z;
    vec2 footCell=floor(at/grid);
    vec3 r=weatherRow(footCell,1.);
    float wet=smoothstep(r.z-.13,r.z+.12,strength*1.08);
    if(wet<.001)return;
    float gap=11.8+3.1*r.x;
    float elapsed=mod(ground.point.z-gap*r.y+motionClock*speed,gap)/speed;
    bool water=abs(ground.material-6.)<.2;
    float life=water?.44:.22;
    if(elapsed>=life)return;
    vec2 foot=(footCell+.21+.58*r.xy)*grid;
    vec2 d=at-foot;
    float dist=length(d), age=elapsed/life;
    float radius=water?.045+.39*age:.045+.16*age;
    float aa=.035+.00062*ground.t;
    if(dist>radius+aa+.055)return;
    if(voxel(floor(ground.point+vec3(0.,0.,2.4)))>.5||
       voxel(floor(ground.point+vec3(0.,0.,7.2)))>.5)return;
    float edge=1.-smoothstep(.012,.026+aa,abs(dist-radius));
    float core=1.-smoothstep(0.,radius+aa,dist);
    float fade=wet*(1.-age)*(1.-smoothstep(73.,123.,ground.t));
    if(water){
        float facing=dot(d/max(dist,.015),vec2(-.86,-.51));
        color+=silver*fade*edge*(.08+.37*max(0.,facing));
        color*=1.-fade*edge*.14*max(0.,-facing);
    }else{
        bool soil=ground.material<2.5 || abs(ground.material-10.)<.2;
        color*=1.-fade*core*(soil?.26:.10);
        color+=mix(ink,silver,.72)*fade*edge*(soil?.10:.32);
    }
}

#endif
void main() {
#ifndef LANTERN_FIRST_PASS
    if(PASSINDEX>0){gl_FragColor=IMG_NORM_PIXEL(lanternRadiance,isf_FragNormCoord);return;}
#endif
    vec2 theme=(atlasBase()+vec2(382.5,191.5))/vec2(2304.,1152.);
    biome=floor(IMG_NORM_PIXEL(worldAtlas,theme).r*255.+.5);
    vec2 p=isf_FragNormCoord;
    Ray ray=camera(p*RASTER);
    Hit hit=traverse(ray);
    vec3 ink=bodyColor(),lamp=lampColor();
    vec3 c;
    if(hit.material>0.){
        c=blockShade(hit,ray,ink,lamp);
#ifdef LANTERN_WATER_SURFACE
        if(abs(hit.material-6.)<.25)c=cinematicWater(hit,ray,ink,lamp,c);
#endif
    }else c=cinematicSky(ray.direction,ray.eye,ink,lamp);
    float depth=hit.t;
    livingTerrain(ray,hit,ink,lamp,depth,c);
    if(hasScout())vessels(ray,ink,lamp,depth,c);
    impacts(ray,lamp,ink,depth,c);
    reefDrift(ray,c,depth);
    c=lanternHaze(c,ray,depth,ink,lamp);
    impactAtmosphere(ray,depth,ink,lamp,c);
#ifdef LANTERN_EXPOSED_SKY
    voxelWeather(ray,hit,depth,ink,lamp,c);
    stormLightning(ray,depth,ink,lamp,c);
#endif
    if(hasScout()){
        vec3 light=scoutPoint(motionClock*.24)+vec3(0.,0.,1.+width);
        c+=lensGhost(ray,light,lamp,flare*(.52+.48*energy),depth);
    }else if(depth<140.){
        float luminous=lanternEmitter(hit.material);
        c+=lamp*luminous*flare*(.07+.15*kick);
    }
    c*=1.-.23*pow(length((p-.5)*vec2(1.,1.23)),1.52);
    float luma=dot(c,vec3(.2126,.7152,.0722));
    c=c/(1.+.62*max(luma-.56,0.));
    float shade=(hash01(vec3(mod(gl_FragCoord.xy,31.),3.))-.5)/255.;
    gl_FragColor=vec4(clamp(c+shade,0.,1.),1.);
}
