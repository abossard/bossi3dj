/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Cinematic voxel worlds with directional shadows, flowing water, wind-driven vegetation and neon-lit materials.",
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
float channelAt(float x) {
    return 24.+8.*sin(x*.037+sceneIndex*.42)+3.4*sin(x*.091+sceneIndex);
}
vec2 destination(float clock) {
    float advance=max(0.,clock-6.)*1.72;
    float x=24.+advance;
    float follow=smoothstep(12.,64.,advance);
    return vec2(x,mix(24.,channelAt(x),follow));
}
float outerBank(float x) {
    return 2.9+1.6*sin(x*.054);
}
float terrainRoof(vec2 p) {
    float waves=sin(p.x*.067+sceneIndex*.16)+.55*sin(p.y*.105+p.x*.017)+.56*sin((p.y+p.x)*.039);
    float fine=floor(1.4+.55*sin(p.x*.19+p.y*.2));
    float seam=clamp(max(max(-p.x,p.x-LIMIT.x),max(-p.y,p.y-LIMIT.y))/12.,0.,1.);
    return floor(mix(3.,3.+floor(max(0.,(waves+.35))*3.2)+fine,seam));
}
vec2 districtCenter(vec2 district) {
    return (district+.5)*DISTRICT_SIZE+8.*vec2(seed(district,8.)-.5,seed(district,9.)-.5);
}
float roughDistrict(vec3 cell) {
    vec2 p=cell.xy;
    float roof=terrainRoof(p);
    float channelDistance=abs(p.y-channelAt(p.x));
    float bank=outerBank(p.x);
    bool inWater=channelDistance<bank;
    // Lower the footpath into the river bend and reserve an open strip for
    // travel. Buildings and their overhangs start outside this setback.
    roof=floor(mix(2.,roof,smoothstep(bank,bank+5.5,channelDistance)));
    if(cell.z<roof) {
        if(inWater)return abs(sceneIndex-13.)<.1?7.:6.;
        float quay=abs(channelDistance-bank-2.7);
        if(cell.z==roof-1. && quay<1.4)return mod(floor(p.x*.50),9.)==1.?9.:3.;
        return cell.z<roof-1.?1.:10.;
    }
    // Sparse elevated skywalks span the water above the low camera. Rail
    // emitters and floor steps remain fixed when a new district approaches.
    float crossing=floor(p.x/59.);
    float spanCenter=(crossing+.5)*59.+17.*(seed(vec2(crossing,1.),6.)-.5);
    float beamSpan=abs(p.x-spanCenter);
    float deckHeight=20.+floor(seed(vec2(crossing,6.),3.)*4.);
    if(beamSpan<2.2 && channelDistance<bank+8. && seed(vec2(crossing,2.),3.)>.46 && biome>3.5){
        if(abs(cell.z-deckHeight)<1.1)return abs(beamSpan-1.5)<.55?9.:3.;
        if(abs(channelDistance-bank-6.0)<1.1 && cell.z<deckHeight)return 3.;
        if(beamSpan>1.1 && cell.z==deckHeight+2. && mod(floor(p.y),4.)<1.)return 11.;
    }
    if(cell.z<0. || cell.z>29. || channelDistance<bank+3.8)return 0.;
    vec2 stamp=floor(p/DISTRICT_SIZE);
    vec2 here=districtCenter(stamp);
    vec2 d=abs(p-here);
    float custom=seed(stamp,17.);
    float type=floor(4.*custom);
    float floorZ=terrainRoof(here);
    float h=7.+floor(10.*seed(stamp,23.));
    float z=cell.z-floorZ;
    // Each district has a different footprint, height and material. Spare
    // districts are left as water or paths; nothing is copied from the atlas.
    if(seed(stamp,7.)<.17 || z<0.)return 0.;
    if(abs(sceneIndex-19.)<.1){
        // Tubeworm chimneys lean out of the shelf rock. Their open, flared
        // rims sit at different heights rather than reading as factory boxes.
        vec2 reef=p-here;
        if(d.x+d.y<5.7 && z<3.0)return 2.;
        float spin=6.2831853*seed(stamp,24.);
        for(int polyp=0;polyp<3;polyp++){
            float i=float(polyp), angle=spin+i*2.399963;
            vec2 bend=vec2(cos(angle),sin(angle));
            float tip=6.+h*(.24+.18*i);
            float branch=length(reef-bend*(1.2+z*.37));
            if(z<tip-1.6 && branch<1.65-i*.17)return 5.;
            if(abs(z-tip)<2. && branch<3.0+.28*i-abs(z-tip)*.56){
                if(z>tip-.25 && branch<1.35)return 0.;
                return z>tip-.30?9.:12.;
            }
        }
        return 0.;
    }
    // Orbital platforms, quarry benches, mushroom groves, reefs, foundries,
    // gabled settlements and instrument towers each get distinct solids.
    if(custom>.38) {
        if(biome<.5){
            float r=5.+2.*seed(stamp,2.);
            if(z<h && max(d.x,d.y)<1.3)return 3.;
            if(abs(z-h*.82)<1.4 && abs(length(d)-r)<1.45)return 11.;
            if(abs(z-h*.84)<.85&&d.x<r&&d.y<1.0)return 9.;
            return 0.;
        }
        if(biome<1.5){
            float bench=floor(max(d.x*.82,d.y)*.57);
            float mesa=h-bench*1.8;
            if(max(d.x,d.y)<10.&&z<mesa)return mod(z,4.)<1. ? 8. : 2.;
            return 0.;
        }
        if(biome<2.5){
            vec2 crooked=p-here-vec2(z*.20,-z*.08);
            if(z<h && length(crooked)<1.7)return 4.;
            float spore=length(crooked*vec2(.78,1.2));
            if(abs(z-h)<2.5 && spore<6.3-abs(z-h)*.7)return z>h?12.:5.;
            return 0.;
        }
        if(biome<3.5){
            float crust=max(d.x*.86,d.y);
            if(crust<6.2 && crust>4.5 && z<floor(h*.72))return 11.;
            if(crust<8.7&&crust>7.0&&z<1.+sin(d.x*.82+d.y*.63)*3.)return 5.;
            if(d.x+d.y<2. && z<h+3. && mod(z,4.)<2.)return 7.;
            return 0.;
        }
        if(biome<4.5){
            if(d.x<7. && d.y<5. && z<3.)return 2.;
            if(abs(d.x-4.)<2.3 && d.y<2.3 && z<h)return 3.;
            if(d.x<5.&&d.y<1.1&&z>h-4.&&z<h-2.)return 7.;
            return 0.;
        }
        if(biome<5.5){
            if(d.x<6.&&d.y<5. && z<h*.55)return d.x<1.&&d.y>3.5?9.:2.;
            if(d.x<6.9 && z>=h*.55 && abs(z-h+d.y*.86)<1.3)return 7.;
            if(d.x>3.4 && d.x<4.7 && d.y<1.4 && z<h+1.)return 1.;
            return 0.;
        }
        if(d.x<1.6 && d.y<1.6 && z<h)return 3.;
        float mast=abs(z-h+d.x*.68);
        if(d.y<1.5 && d.x<8.6 && mast<.95)return (d.x<1.7?9.:12.);
        return 0.;
    }
    if(type<.5) {
        vec2 s=vec2(3.+floor(4.*seed(stamp,4.)),2.+floor(4.*seed(stamp,5.)));
        if(all(lessThan(d,s))&&z<h-min(max(0.,(d.x-s.x+2.)*2.),4.)) {
            return mod(z+floor(p.x),7.)==2. && z>h*.50?9.:(mod(z,4.)==0.?2.:3.);
        }
    }else if(type<1.5) {
        float opening=3.+floor(2.*seed(stamp,3.));
        bool crossbeam=d.x<opening+2. && d.y<2. && z>=h-2. && z<h;
        bool pillar=abs(d.x-opening)<2. && d.y<2. && z<h;
        if(crossbeam || pillar)return z>h-3. ? 12. : 2.;
    }else if(type<2.5) {
        float cap=4.+floor(4.*seed(stamp,3.));
        if(d.x+d.y<3. && z<h)return 4.;
        if(length(d)<cap-min(3.,abs(z-h-1.))&&abs(z-h-.5)<3.)
            return mod(floor(d.x)+floor(d.y),4.)==0.?7.:5.;
    }else {
        float stepWidth=7.+floor(4.*seed(stamp,2.));
        float stepHeight=h-floor(max(d.x,d.y)*.63)*2.;
        if(d.x+d.y<stepWidth && z<stepHeight)
            return mod(z,4.)==0.?12.:8.;
    }
    return 0.;
}
float voxel(vec3 cell) {
    if(cell.z<0. || cell.z>=LIMIT.z)return 0.;
    if(any(lessThan(cell.xy,vec2(0.)))||any(greaterThanEqual(cell.xy,LIMIT.xy)))return roughDistrict(cell);
    if(all(greaterThanEqual(cell,vec3(46.,47.,31.))))return 0.;
    vec2 slice=vec2(mod(cell.z,8.),floor(cell.z/8.))*48.;
    vec2 uv=(atlasBase()+slice+cell.xy+.5)/vec2(2304.,1152.);
    return floor(IMG_NORM_PIXEL(worldAtlas,uv).r*12.75+.5);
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
        return vec3(target,terrainRoof(target)+.5);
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
    vec3 center=impactPoint();
    float hole=damage();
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
    float approach=smoothstep(14.,53.,roam.x-24.);
    float az=mix(.71+.008*motionClock,.26+.17*cos(roam.x*.037),approach)+
        (cameraX-.5)*1.2+opposite*.32;
    vec2 trail=vec2(cos(az),sin(az));
    vec3 target=vec3(roam+vec2((cameraX-.5)*13.,(cameraY-.5)*16.),7.5+5.*(cameraY-.5)+shape);
    float dolly=exp2((.5-cameraZoom)*1.74);
    vec3 forward,right,up;
    Ray result;
    if(projection>2.5) {
        // Survey down the service trench and around tall near-side scenery.
        if(abs(sceneIndex-16.)<.1 || abs(sceneIndex-8.)<.1)az+=.73*(1.-approach);
        if(abs(sceneIndex-17.)<.1)az-=.68*(1.-approach);
        trail=vec2(cos(az),sin(az));
        if(abs(sceneIndex-17.)<.1)target.z+=4.6;
        float distanceTo=44.+20.*(.5-cameraZoom);
        float eyeZ=7.+12.*ordinary(cameraY);
        eyeZ+=abs(sceneIndex-8.)<.1?5.2:(abs(sceneIndex-17.)<.1?7.:0.);
        if(abs(sceneIndex-5.)<.1)target.z+=4.;
        result.eye=target-vec3(trail*distanceTo,0.);
        result.eye.z=eyeZ+4.*miniature;
        // Along open water, steer between two points on the same valley floor.
        // Pulling both on-air viewpoints along the bend avoids near façades.
        float glide=smoothstep(58.,90.,roam.x);
        float eyeX=roam.x-(24.+12.*(.5-cameraZoom));
        vec3 channelEye=vec3(eyeX,channelAt(eyeX)+(cameraX-.5)*3.4,
                            9.+8.*cameraY+2.*miniature);
        vec3 channelLook=vec3(roam.x+9.,channelAt(roam.x+9.)+(cameraX-.5)*8.,
                             5.4+6.7*(cameraY-.5));
        result.eye=mix(result.eye,channelEye,glide);
        target=mix(target,channelLook,glide);
        forward=normalize(target-result.eye);
        right=normalize(cross(forward,vec3(0.,0.,1.)));
        up=cross(right,forward);
        result.direction=normalize(forward+.92*pow(dolly,.54)*(right*p.x+up*p.y));
    }else{
        float angle=projection<1.5 ? 1.53 : .68+.15*miniature;
        forward=normalize(vec3(cos(angle)*trail,-sin(angle)));
        right=normalize(cross(forward,vec3(0.,0.,1.)));
        up=cross(right,forward);
        float aperture=(projection<1.5?57.:(abs(sceneIndex-5.)<.1?52.:48.))*dolly;
        result.eye=target-forward*78.+aperture*(right*p.x+up*p.y);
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
    if(biome<.5){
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
    float air=depth*(submerged()?(.0079+.0039*weather):(biome<.5?.002:.0034));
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
    vec3 scout=scoutPoint(motionClock*.24+sceneIndex*.28);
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
    if(fireAge>.43 && fireAge<1.65) {
        float d=length(q-burstOrigin());
        float front=abs(d-(fireAge-.45)*24.);
        float envelope=smoothstep(.43,.54,fireAge)*(1.-smoothstep(.65,1.65,fireAge));
        outColor+=lamp*(.83*exp(-front*.51)+.45*exp(-d*.17))*envelope;
    }
    float weather=smoothstep(projection>2.5?18.:48.,projection>2.5?123.:158.,hit.t);
    vec3 aerial=mix(ink*.51,vec3(.27,.34,.40),.32);
    return mix(outColor,aerial,weather*(.20+.12*miniature));
}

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

    // Inside the atlas, the carved arrival stream is y-directed and bends
    // around x=7. Feature pools and reservoirs take a slower cross-current.
    // Beyond the atlas, the downstream basis follows the generated channel.
    bool inAtlas=all(greaterThanEqual(cell.xy,vec2(0.)))&&all(lessThan(cell.xy,vec2(48.)));
    float center,offset,shore,widthHere,streamX;
    vec2 tangent;
    if(inAtlas){
        center=7.+4.*sin(p.y*.15+sceneIndex);
        offset=p.x-center;
        bool inPool=abs(offset)>3.8 || p.z>2.;
        vec2 course=inPool?vec2(.74+.16*sin(sceneIndex),.37+.20*cos(.62*sceneIndex)):
                            vec2(.60*cos(.15*p.y+sceneIndex),1.);
        tangent=normalize(course);
        widthHere=inPool?8.:2.4;
        streamX=inPool?dot(p.xy,tangent):p.y;
        if(inPool)offset=dot(p.xy-vec2(24.),vec2(-tangent.y,tangent.x));
        else offset=-offset*tangent.y;
        // The reservoir outline comes from its occupied cells below.
        shore=inPool?5.:max(0.,widthHere-abs(offset));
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
    vec3 toLamp=scoutPoint(clock*.24+sceneIndex*.28)-p;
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
    bool inAtlas=all(greaterThanEqual(cell,vec2(0.)))&&all(lessThan(cell,LIMIT.xy));
    if(inAtlas){
        float ridge=sin((cell.x+3.*sceneIndex)*.21)+cos((cell.y-2.*sceneIndex)*.26);
        shore=abs(cell.x-7.-4.*sin(cell.y*.15+sceneIndex))-2.4;
        z=shore<0.?1.:3.+step(.25001,ridge)+step(1.05001,ridge);
        if(all(greaterThanEqual(cell,vec2(7.)))&&all(lessThan(cell,vec2(42.))))z=max(z,4.);
    }else{
        shore=abs(cell.y-channelAt(cell.x))-outerBank(cell.x);
        z=floor(mix(2.,terrainRoof(cell),smoothstep(0.,5.5,shore)));
    }
    float soil=voxel(vec3(cell,z-1.));
    wet=abs(soil-6.)<.2;
    if(abs(soil-10.)>.2&&!wet)return false;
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
        float heat=(1.-smoothstep(.02,.23,age))*(.75+.4*burst);
        vec2 hot=bounds(ray,at-vec3(1.8,1.8,1.4),at+vec3(1.8,1.8,2.8));
        if(hot.x<depth&&hot.x>0.&&hot.x<hot.y)color+=lamp*heat;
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
        if(abs(hit.material-6.)<.25)c=cinematicWater(hit,ray,ink,lamp,c);
    }else c=cinematicSky(ray.direction,ray.eye,ink,lamp);
    float depth=hit.t;
    livingTerrain(ray,hit,ink,lamp,depth,c);
    vessels(ray,ink,lamp,depth,c);
    impacts(ray,lamp,ink,depth,c);
    reefDrift(ray,c,depth);
    vec3 light=scoutPoint(motionClock*.24+sceneIndex*.28)+vec3(0.,0.,1.+width);
    c=lanternHaze(c,ray,depth,ink,lamp)+lensGhost(ray,light,lamp,flare*(.52+.48*energy),depth);
    c*=1.-.23*pow(length((p-.5)*vec2(1.,1.23)),1.52);
    float luma=dot(c,vec3(.2126,.7152,.0722));
    c=c/(1.+.62*max(luma-.56,0.));
    float shade=(hash01(vec3(mod(gl_FragCoord.xy,31.),3.))-.5)/255.;
    gl_FragColor=vec4(clamp(c+shade,0.,1.),1.);
}
