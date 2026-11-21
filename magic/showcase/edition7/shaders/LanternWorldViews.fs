/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Three cameras travel through the same original hand-carved voxel landmark. Deep blocks, projectile impacts and depth-aware miniature lighting.",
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
    }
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
        return cell.z<roof-1.?1.:10.;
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
vec3 background(vec2 px,vec3 ink,vec3 lamp) {
    vec2 q=px/RASTER;
    float skyline=sin(q.x*9.+sceneIndex*.31+motionClock*.02)*.028+
                  sin(q.x*25.+sceneIndex*.12)*.019;
    float grade=floor(11.*q.y)/11.;
    vec3 c=mix(ink*.43,ink*.10,grade);
    if(projection>2.5&&q.y<.57+skyline)c=mix(c,ink*.24,.71);
    float star=hash01(vec3(floor(px/6.),sceneIndex));
    if(star>.972&&all(lessThan(mod(px,6.),vec2(1.))))c+=.22*lamp*(.72+.24*hats);
    return c;
}
vec3 blockShade(Hit hit,Ray ray,vec3 ink,vec3 lamp) {
    vec3 q=hit.point;
    vec3 surface=fract(q-.002*hit.normal);
    vec3 cell=floor(q-.002*hit.normal);
    vec3 n=abs(hit.normal);
    vec2 tile= mix(surface.xy,mix(surface.xz,surface.yz,n.x),1.-n.z);
    vec3 texel=floor(q*mix(7.,2.,texels));
    float depthNoise=hash01(texel+vec3(sceneIndex*2.));
    float colorNoise=hash01(cell);
    float edge=1.-step(.073+fracture*.028,min(min(tile.x,tile.y),min(1.-tile.x,1.-tile.y)));
    vec3 c=paint(hit.material,ink,lamp);
    float rim=1.-step(.09,tile.y);
    vec3 sunlight=normalize(vec3(-.63,-.43,.81));
    float sun=.61+.37*max(-.4,dot(hit.normal,sunlight))+.15*n.z;
    float phase=eclipsePhase<0.?fract(motionClock*.037):eclipsePhase;
    if(sceneIndex<.5) {
        vec2 penumbra=q.xy-vec2(mix(-15.,63.,phase),24.);
        float shadow=1.-smoothstep(9.,15.+opposite*5.,length(penumbra));
        sun*=1.-.77*shadow;
    }
    // Small shadow under roofs and stepped overhangs, in the same voxel space.
    float canopy=voxel(cell+vec3(sign(sunlight.xy),2.));
    sun*=canopy>0.? .76:1.;
    vec3 scout=scoutPoint(motionClock*.24+sceneIndex*.28);
    vec2 shadeOffset=q.xy-scout.xy+(scout.z-q.z)*sunlight.xy/sunlight.z;
    sun*=1.-.31*exp(-dot(shadeOffset,shadeOffset)*.13)*step(q.z,scout.z);
    c*=sun*(.76+.13*colorNoise+depthNoise*(.23+.14*detail));
    c+=lamp*rim*.052;
    c*=1.-.24*edge;
    float lit=0.;
    if(abs(hit.material-9.)<.1)lit=.35+.37*kick;
    if(abs(hit.material-7.)<.1)lit=.13+.51*bass;
    if(abs(hit.material-11.)<.1)lit=.04+.22*snare+.15*hats;
    c+=lamp*lit*(.61+.53*colorNoise);
    float distTo=length(q-burstOrigin());
    float wave=abs(distTo-(fireAge-.45)*24.);
    float ageMask=smoothstep(.43,.54,fireAge)*(1.-smoothstep(.65,1.65,fireAge));
    c+=lamp*(.90*exp(-wave*.51)+.48*exp(-distTo*.17))*ageMask;
    float weather=ordinary((hit.t-19.)/(projection>2.5?100.:210.));
    c=mix(c,ink*.31,weather*(.42+miniature*.36));
    return c;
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
    addBox(local,vec3(0.),vec3(1.35,2.1,.48),.68*ink+.27*lamp,depth,c);
    addBox(local,vec3(0.,.42,.58),vec3(.70,.91,.30),.65*lamp,depth,c);
    addBox(local,vec3(0.,-.66,0.),vec3(2.55,.50,.20),ink*.50,depth,c);
    addBox(local,vec3(0.,-1.65,0.),vec3(.64,.98,.18),lamp*(.75+.30*kick),depth,c);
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
float lensGhost(vec2 p,Ray ray,vec3 light,float level,float depth) {
    vec3 radial=light-ray.eye;
    float plane=max(.1,dot(ray.direction,radial));
    float radius=length(radial-ray.direction*plane);
    float hidden=plane>depth? .07:1.;
    float glow=exp(-radius*.95)*.55+exp(-radius*.37)*.16;
    float slit=exp(-abs(p.y-.58)*97.)*
               exp(-abs(p.x+.17+.05*sin(motionClock*.9))*2.4);
    return (glow+slit*glow*.85)*hidden*level;
}
void main() {
    vec2 theme=(atlasBase()+vec2(382.5,191.5))/vec2(2304.,1152.);
    biome=floor(IMG_NORM_PIXEL(worldAtlas,theme).r*255.+.5);
    vec2 pixel=floor(isf_FragNormCoord*RASTER)+.5;
    vec2 p=pixel/RASTER;
    Ray ray=camera(pixel);
    Hit hit=traverse(ray);
    vec3 ink=bodyColor(),lamp=lampColor();
    vec3 c=background(pixel,ink,lamp);
    if(hit.material>0.)c=blockShade(hit,ray,ink,lamp);
    float depth=hit.t;
    vessels(ray,ink,lamp,depth,c);
    impacts(ray,lamp,ink,depth,c);
    vec3 light=scoutPoint(motionClock*.24+sceneIndex*.28)+vec3(0.,0.,1.+width);
    c+=lamp*lensGhost(p,ray,light,flare*(.52+.48*energy),depth);
    c*=1.-.29*pow(length((p-.5)*vec2(1.,1.23)),1.52);
    float shade=(hash01(vec3(mod(pixel,4.),3.))-.5)/45.;
    gl_FragColor=vec4(clamp(floor((c+shade)*46.+.5)/46.,0.,1.),1.);
}
