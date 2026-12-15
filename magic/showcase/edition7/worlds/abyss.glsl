// Scenes 16–23 have different solids, negative spaces and horizon profiles.
// p is sampled at the voxel centre. Surface codes follow LanternVolumes.
float abyssSegment(vec3 p,vec3 a,vec3 b){
    vec3 d=b-a;
    return length(p-a-d*clamp(dot(p-a,d)/max(.001,dot(d,d)),0.,1.));
}
vec2 abyssTurn(vec2 p,float angle){
    float s=sin(angle),c=cos(angle);
    return vec2(c*p.x-s*p.y,s*p.x+c*p.y);
}
float abyssKey(float parcel,float salt){
    return seed(vec2(mod(parcel,271.),floor(parcel/271.)),salt);
}
bool abyssArrival(vec2 p){return p.x>3.&&p.x<45.&&p.y>4.&&p.y<44.;}

// An armored rail trench sawed into a massive station. Tall wall cassettes
// step back to dusty service decks; fire-control dishes stand on offsets.
float trenchExterior(vec3 p){
    float bay=floor(p.x/27.),u=p.x-(bay+.5)*27.;
    float asym=abyssKey(bay,2.),model=abyssKey(bay,3.);
    float axis=24.+2.8*sin(.053*p.x)+1.1*sin(.113*p.x+worldSeed);
    float crossway=p.y-axis,edge=abs(crossway),side=sign(crossway);
    float span=6.6+.65*sin(.09*p.x)+1.3*opposite;
    float floorTop=1.05;
    if(edge<span){
        if(p.z<floorTop)return abs(edge-2.8)<.59?3.:(mod(p.x,7.)<.8?8.:1.);
        if(abs(edge-4.5)<.53 && p.z<2.3 && mod(p.x+side,11.)<7.)return 3.;
    }
    if(abyssArrival(p.xy)&&p.z<3.1&&p.y>5.&&p.y<45.){
        if((p.x>=5.&&p.x<17.)||(p.x>=32.&&p.x<44.))return 3.;
        if(abs(p.x-(22.+(p.y-4.)*.075))<1.95)return 3.;
    }
    if(abyssArrival(p.xy))return 0.;
    float deck=9.+floor(3.*asym)+step(0.,crossway)*2.;
    float ramp=min(3.,floor(max(0.,edge-span)*.52));
    if(edge>=span && p.z<deck+ramp){
        float h=deck+ramp-p.z;
        float vent=mod(p.x+side*2.,8.);
        if(edge<span+1.05 && h>2. && h<5. && vent<4.)return vent<1.?9.:10.;
        if(h<1.15)return mod(p.x+.3*edge,8.)<1.2?8.:3.;
        if(mod(p.z,4.)<1. && edge<span+4.)return 10.;
        return 3.;
    }
    float housing=span+8.0+3.*model;
    vec2 stand=vec2(u,(edge-housing));
    if(side!=(asym>.5?1.:-1.))stand.x+=8.;
    float d=length(stand),h=p.z-(deck+3.);
    if(d<2.55 && h>-.01&&h<3.)return 3.;
    if(abs(stand.x)<.8&&abs(stand.y)<.85&&h>=3.&&h<8.)return 8.;
    vec3 dish=vec3(stand,h-8.);
    float bowl=dish.z-.38*dish.x-.14*dot(stand,stand);
    if(d<4.3 && abs(bowl)<.70 && h>5.)return d>3.4?8.:3.;
    if(d<.70&&h>=8.&&h<11.5)return 9.;
    // Isolated cross-braces turn early and occupy only the top of the cut.
    if(model>.66 && abs(u)<.8 && edge<span+1. && abs(p.z-(deck+4.))<.65)return 3.;
    if(model>.66 && abs(u)<.8 && edge>span-3. && edge<span &&
       abs(p.z-(deck+1.+(span-edge)))<.76)return 8.;
    return 0.;
}

// Stalked platforms float in an empty cloud sea. Parceled decks have a broad
// horizontal crown, an inverted stepped refinery and a chain of hanging tanks.
float cloudExterior(vec3 p){
    if(abyssArrival(p.xy)){
        float keel=min(min(length(p.xy-vec2(11.,13.)),length(p.xy-vec2(34.,13.))),
                       min(length(p.xy-vec2(18.,30.)),length(p.xy-vec2(35.,37.))));
        if(p.z<4. && keel<1.2+.87*p.z)return p.z<1.?9.:3.;
        return 0.;
    }
    vec2 district=floor(vec2(p.x/32.,(p.y-4.)/27.));
    vec2 center=(district+vec2(.5,.5))*vec2(32.,27.)+vec2(0.,4.);
    float roll=seed(district,13.),type=seed(district,12.);
    center+=vec2(7.,5.)*(vec2(roll,type)-.5);
    vec2 q=p.xy-center;
    float radius=7.6+3.6*roll,h=11.+floor(6.*type),z=p.z-h;
    float oct=max(max(abs(q.x),abs(q.y))*.91,(abs(q.x)+abs(q.y))*.69);
    if(z>=-.01&&z<1.60 && oct<radius)return oct>radius-1.1?8.:3.;
    if(z>=1.6&&z<2.7 && oct<radius*.83)return mod(q.x+q.y,5.)<1.?9.:8.;
    if(z<0. && z>-(7.+4.*opposite)){
        float tier=max(1.1,radius+floor(z*.62)*2.0);
        if(oct<tier)return mod(floor(-z),3.)==1.?10.:3.;
    }
    if(abs(q.x)<.66&&abs(q.y)<.85&&p.z>1. && z<-.5)return p.z<2.3?9.:3.;
    vec2 dome=q-vec2(-1.6,1.2);
    if(z>=2.5&&dot(dome,dome)*.80+pow((z-2.4)*1.2,2.)<13.8)return z>4.6?11.:8.;
    if(z>=2.&&z<6.9&&abs(q.x-4.)<.75&&abs(q.y+1.)<.76)return z>5.8?9.:3.;
    if(z<-.6&&z>-6.3 && abs(abs(q.x)-radius*.7)<.76&&abs(q.y+1.6)<.78)return z< -5.0?12.:3.;
    // A narrow freight lip projects into free air on one side of each disc.
    if(type>.56 && q.x>radius-2.&&q.x<radius+4.&&abs(q.y+2.)<1.15&&abs(z-.95)<.66)return 3.;
    return 0.;
}

// Bodies hang in a vacuum. Accretion disks rotate out of the equatorial plane.
// The upper arcs are secondary gravitational images of the inner hot annulus.
float singularityExterior(vec3 p){
    if(abyssArrival(p.xy))return 0.;
    vec2 sector=floor(vec2(p.x/41.,(p.y-2.)/36.));
    vec2 center=(sector+.5)*vec2(41.,36.)+vec2(0.,2.);
    float spin=seed(sector,21.),mass=seed(sector,22.);
    center+=vec2(5.,7.)*(vec2(spin,mass)-.5);
    float rad=3.+2.*mass;
    vec2 xy=abyssTurn(p.xy-center,.28+spin*2.31);
    vec3 q=vec3(xy,p.z-(10.5+3.8*mass));
    float radial=length(q);
    if(radial<rad*.93)return 10.;
    float tilt=.26+.41*spin+.19*opposite;
    float diskHeight=q.z-tilt*q.y-.14*q.x;
    float diskR=length(vec2(q.x,q.y*sqrt(1.+tilt*tilt)));
    float angle=atan(q.y,q.x);
    float winding=sin(2.*angle+.84*diskR+spin*6.);
    float width=.51+.41*step(.35,winding);
    if(diskR>rad*1.12 && diskR<rad*(2.40+.45*spin) &&
       abs(diskHeight-.49*sin(angle*2.+diskR*.67))<width){
        if(diskR<rad*1.46)return 9.;
        return winding>-.11?12.:2.;
    }
    float bend=length(q.xz*vec2(.94,1.05));
    if(abs(bend-rad*1.25)<.78&&abs(q.y-.25*q.x)<.88&&q.z>-.3*rad)return q.z>rad*.64?9.:11.;
    // The occasional polar jet has a constricted throat and broadens aloft.
    if(mass>.52 && abs(q.z)>rad*1.4 && abs(q.z)<rad*3.8){
        vec2 jet=xy-vec2(.18*q.z+.34*sin(q.z*.6),-.16*q.z);
        if(length(jet)<.49+.052*abs(q.z) && mod(abs(q.z)+spin,6.)>1.)return 11.;
    }
    return 0.;
}

// A living reef rests on an irregular silt bed. Three levels of solid
// branches meet rather than crossing flat fishbone cards. Tubeworm lips and
// a small cluster of vents delineate each colony at the scale of the dive.
float reefExterior(vec3 p){
    float ripple=.33*sin(.42*p.x+.10*p.y)+.27*sin(.33*p.y+.061*p.x);
    float floorH=1.7+ripple+1.20*max(0.,sin(.12*p.y+.054*p.x));
    if(p.z<floorH)return floorH-p.z<1.1?8.:1.;
    if(abyssArrival(p.xy))return 0.;
    vec2 district=floor(vec2(p.x/19.,(p.y-1.)/14.));
    vec2 c=(district+.5)*vec2(19.,14.)+vec2(0.,1.);
    float genetics=seed(district,33.),energySite=seed(district,35.);
    c+=vec2(5.,3.)*(vec2(genetics,energySite)-.5);
    vec2 xy=abyssTurn(p.xy-c,(genetics-.5)*3.2);
    float bed=1.8+.92*max(0.,sin(.12*c.y+.054*c.x));
    vec3 q=vec3(xy,p.z-bed);
    float height=5.6+5.*genetics;
    if(q.z>=0. && length(q.xy*vec2(.77,1.))<3.43-.26*q.z && q.z<3.2)return 1.;
    float stem=abyssSegment(q,vec3(0),vec3(.52,0.,height*.70));
    if(stem<1.11)return 4.;
    for(int j=0;j<3;j++){
        float k=float(j),a=genetics*4.+2.10*k;
        vec2 outward=vec2(cos(a),sin(a)),side=vec2(-outward.y,outward.x);
        vec3 crotch=vec3(.31,0.,height*(.28+.12*k));
        vec3 elbow=crotch+vec3(outward*(2.15+.57*k),height*.30);
        vec3 tip=elbow+vec3(outward*1.8+side*1.11,height*(.29+.055*k));
        if(abyssSegment(q,crotch,elbow)<.94||abyssSegment(q,elbow,tip)<.68)return 4.;
        vec3 spur=elbow+vec3(side*(-2.2+genetics),2.5+.65*k);
        if(abyssSegment(q,elbow,spur)<.63)return 4.;
        if(length(q-tip)<1.10||length(q-spur)<.88)return energySite>.54?9.:5.;
    }
    vec2 vent=xy-vec2(-4.2,1.9);
    float tube=length(vent);
    float tubeH=2.8+1.6*energySite;
    if(q.z>0. && q.z<tubeH && tube<1.49 && (q.z<tubeH-1. || tube>.69))return q.z>tubeH-1.?12.:4.;
    return 0.;
}

// Hexagonal nursery chambers grow in a staggered sheet. The thin transparent
// comb is backed by brown wax columns and amber brood suspended in mid-cell.
float hiveExterior(vec3 p){
    float row=floor((p.y-1.)/8.6);
    vec2 shifted=vec2(p.x+mod(row,2.)*5.,p.y-1.);
    vec2 id=vec2(floor(shifted.x/10.),row);
    vec2 q=mod(shifted,vec2(10.,8.6))-vec2(5.,4.3);
    // Three candidates are enough for a nearest-centre lookup on the analytic
    // hex lattice (the two adjacent centres in the closer staggered row).
    float signY=q.y>=0.?1.:-1.;
    float signX=q.x>=0.?1.:-1.;
    vec2 neighbor=q-vec2(signX*5.,signY*8.6);
    if(dot(neighbor,neighbor)<dot(q,q)){
        row+=signY;
        id=vec2(floor((p.x+mod(row,2.)*5.)/10.),row);
        q=neighbor;
    }
    float age=seed(id,42.),caste=seed(id,41.);
    float hex=max(abs(q.x),.50*abs(q.x)+.8660254*abs(q.y));
    float service=abs(p.y-24.-1.8*sin(p.x*.08));
    float grove=seed(floor(id/vec2(3.,2.)),44.);
    if(p.z<1.40)return hex>4.25?3.:(grove>.62?11.:10.);
    if(abyssArrival(p.xy)){
        float roots=min(min(length(p.xy-vec2(15.,13.))-7.,length(p.xy-vec2(28.,24.))-9.),
                        min(length(p.xy-vec2(13.,32.))-6.,length(p.xy-vec2(35.,36.))-5.));
        if(p.z<4. && roots<.18*p.z)return roots<-.8?2.:12.;
        return 0.;
    }
    // A colony occupies a few contiguous hexagons on one shoulder of the
    // meadow. The centres of adjacent colonies alternate sides of the ride.
    // Select by whole hexes so the gap between groups is genuinely empty.
    vec2 hexCenter=p.xy-q;
    float reach=floor(hexCenter.x/46.);
    float sites=abyssKey(reach,45.),fatten=abyssKey(reach,46.);
    float side=mod(reach,2.)<1.?-1.:1.;
    vec2 heart=vec2((reach+.46)*46.+8.0*(sites-.5),
                    24.+side*(11.0+5.0*fatten));
    float radius=length((hexCenter-heart)*vec2(.80,1.06));
    float limit=10.0+4.5*sites;
    bool court=radius>limit || service<4.8;
    if(court){
        // Only scattered, broken fragments in the grass. The cam can see
        // clear underneath the high glass crowns across the entire meadow.
        if(radius<limit+4. && service>6. && age>.62 && hex>4.30 &&
           abs(q.x)>3.15 && p.z<2.+2.1*caste)return 12.;
        return 0.;
    }
    float maturity=1.-smoothstep(2.,limit,radius);
    float bayH=5.4+10.8*maturity+4.2*age;
    float z=p.z-1.2,shoulder=4.62-max(0.,z-bayH)*.59;
    float mouth=1.-smoothstep(.36,.95,abs(z-(3.8+.9*caste))/3.85);
    float jamb=min(abs(q.x)*.86,abs(q.y));
    if(z>0. && z<bayH+4.9 && abs(hex-shoulder)<.64){
        if(jamb<1.0+1.65*mouth+.80*opposite && mouth>.04)return 0.;
        if(z<1.34 || z>bayH+1.3 || abs(z-bayH*.64)<.62)return 12.;
        return (abs(q.y)<.67||abs(q.x)>.91*shoulder)?12.:11.;
    }
    if(caste>.22){
        vec3 embryo=vec3(q.x-.49*sin(z*.76+age*6.),q.y,(z-bayH*.58)*.51);
        if(dot(embryo,embryo)<2.48)return p.z>bayH*.69?9.:5.;
        if(z>bayH*.60&&z<bayH+2.4&&abs(q.x)<.58&&abs(q.y)<.55)return 11.;
    }
    return 0.;
}

// Two banks of pitched, hollow organ pipes flank the aisle. Open mouths
// have a lower lip; occasional large tuning forks meet at one visible yoke.
float ionExterior(vec3 p){
    float lane=24.+1.8*sin(.044*p.x+.3);
    float crossway=p.y-lane,side=sign(crossway),across=abs(crossway);
    if(p.z<1.30){
        if(across<4.4)return abs(across-3.4)<.54||mod(p.x,11.)<.8?12.:10.;
        return 8.;
    }
    if(abyssArrival(p.xy)){
        if(p.x>8.&&p.x<40.&&p.y>11.&&p.y<39.&&p.z<4.){
            float rank=min(min(abs(p.y-14.5),abs(p.y-27.5)),abs(p.y-36.5));
            if(rank<2.8||abs(p.x-24.)<4.)return p.z>2.7?12.:4.;
        }
        return 0.;
    }
    float bay=floor(p.x/36.),score=abyssKey(bay,53.),voice=abyssKey(bay,54.);
    float pulpit=36.*(bay+.42)+6.0*(score-.5);
    float u=p.x-pulpit;
    float performingSide=mod(bay,2.)<1.?-1.:1.;
    float v=crossway*performingSide;
    // The brass wind-chest is one broad, walkable platform with two lit
    // nosings. It gives the isolated solo pipes a shared base and a long
    // silent interval before the orchestra on the opposite shoulder.
    if(v>5.3 && v<22.1 && abs(u)<7.9 && p.z<2.45)return 12.;
    if(v>7.0 && v<20.0 && abs(u)<6.7 && p.z<3.65)return 4.;
    if(across<4.90)return 0.;
    if(v>5.){
        // Three big hollow mouths climb away from the listener across the
        // stage; their centre spacing and diameters expose clear silhouettes.
        float stop=clamp(floor((v-6.4)/5.0),0.,2.);
        float middle=8.6+5.0*stop;
        vec2 flute=vec2(u-(stop-1.)*(2.3+voice),v-middle);
        float radius=1.81+.36*stop+.31*voice;
        float crown=9.5+4.15*stop+3.9*score;
        float d=length(flute);
        if(p.z>2.9&&p.z<crown&&d<radius){
            if(d<radius-1.03 && p.z>crown-3.55)return 0.;
            if(p.z>crown-4.7 && p.z<crown-2.5 && flute.y<-.75 && abs(flute.x)<1.30)return 0.;
            return (p.z>crown-1.08||abs(p.z-4.1)<.56)?12.:3.;
        }
        // A flared horizontal trumpet points over the apron. Its glowing
        // throat recedes inside the bronze bell and opens towards the aisle.
        float depth=v-6.;
        if(depth>=0. && depth<5.8){
            float radiusBell=1.02+2.0*pow(1.-depth/5.8,1.6);
            float ring=length(vec2(u+4.3,p.z-(7.0+.10*depth)));
            if(abs(ring-radiusBell)<.61)return depth<.9?12.:8.;
            if(depth>4.6&&ring<.72)return 9.;
        }
    }else{
        float tine=abs(v+12.6);
        float forkZ=13.+5.*voice;
        if(abs(u-5.5)<1.22){
            if(tine<.95 && p.z<7.)return 3.;
            if(tine<3.55&&p.z>=6.&&p.z<8.1)return 12.;
            if(abs(tine-2.85)<.89&&p.z>=7.&&p.z<forkZ)return p.z>forkZ-1.1?9.:8.;
            if(opposite>.5&&tine<2.3&&abs(p.z-forkZ-.54*cos(v*2.+voice))<.51)return 11.;
        }
    }
    // A distant rank inhabits the rear wall only. Air and amber floor span
    // most of the middle ground between its narrow flutes and the soloists.
    if(across>22.7&&across<25.5&&abs(u+4.)<8.5){
        float u2=mod(u+3.3,3.35)-1.675;
        float z2=7.3+.32*(u+12.)+2.8*score;
        if(abs(u2)<.78&&abs(across-24.)<.79&&p.z<z2)return p.z>z2-1.?12.:3.;
    }
    return 0.;
}

// Alternating pits each have a low cut floor, stepped benches, a rough spoil
// rim and a gantry with a trolley and grab bucket wired to the lower seam.
float quarryExterior(vec3 p){
    float parcel=floor(p.x/38.),u=p.x-(parcel+.5)*38.;
    float cut=abyssKey(parcel,61.),vein=abyssKey(parcel,62.);
    float center=24.+2.3*sin(.049*p.x-.17)+2.*(cut-.5);
    float y=p.y-center;
    float pit=max(abs(u)*.41,abs(y))+.16*u;
    float bench=floor(max(0.,pit-5.3)/3.35);
    float floorH=1.8+min(10.,bench*(1.65+.31*cut));
    // The near approach follows the lowered spoil shelf. The far face keeps
    // the full bench stack; an oblique low lens looks into the excavation.
    floorH=min(floorH,mix(4.75+.80*cut,12.,smoothstep(-15.,5.,y)));
    if(abyssArrival(p.xy)){
        floorH=2.95;
        if(p.x>=17.&&p.x<30.&&p.y>=8.&&p.y<40.&&p.z<3.)return p.z>1.0?6.:1.;
    }
    float flume=abs(y+4.45+1.18*sin(p.x*.18));
    if(flume<1.37 && p.z<1.54)return 6.;
    if(p.z<floorH){
        if(flume<1.37&&p.z<2.7)return 0.;
        if(floorH-p.z<.89)return bench>.5?8.:10.;
        if(abs(sin(p.x*.14+p.z*1.48+vein*4.))<.26)return 2.;
        return 1.;
    }
    if(abyssArrival(p.xy))return 0.;
    float craneX=u-2.*(vein-.5),across=abs(y);
    float railZ=13.8+floor(cut*2.5);
    if(abs(craneX)<1.4){
        if(abs(across-10.4)<.85&&p.z<railZ && p.z>floorH-.2)return 3.;
        if(across<11.6 && abs(p.z-railZ)<.66)return 3.;
        float truss=railZ-2.65+1.8*abs(mod(y+2.,4.)-2.)/2.;
        if(across<11.4&&abs(p.z-truss)<.63)return 8.;
    }
    float trolley=mix(-3.7,3.9,vein);
    if(abs(craneX)<1.9&&abs(y-trolley)<1.4&&abs(p.z-railZ)<1.02)return 12.;
    if(abs(craneX)<.68&&abs(y-trolley)<.67&&p.z>4.8&&p.z<railZ)return 3.;
    vec3 grab=vec3(craneX,y-trolley,p.z-4.6);
    if(abs(grab.x)<1.15 && abs(grab.y)<1.75 && abs(grab.z+.36*abs(grab.y))<.77)return 2.;
    if(pit>8. && abs(u+10.)<1.1 && p.z<floorH+2.3)return p.z>floorH+1.25?9.:3.;
    return 0.;
}

// A succession of fly galleries contains tall jointed paper figures. Brass
// strings lead from the moving wrists to a pole above the carved stage.
// The gap between curtains gives the audience a view into the next tableau.
float paradeExterior(vec3 p){
    float parcel=floor(p.x/27.),u=p.x-(parcel+.5)*27.;
    float puppet=abyssKey(parcel,73.),director=abyssKey(parcel,72.);
    float y=p.y-24.,ay=abs(y),side=puppet>.5?1.:-1.;
    if(p.z<1.35 && ay<18.)return mod(p.x+.49*floor(p.y/2.3),8.)<.76?2.:8.;
    if(abyssArrival(p.xy)){
        if(p.z<4.&&p.x>8.&&p.x<40.&&p.y>16.&&p.y<34.){
            if(p.z>2.8||abs(p.y-17.)<1.1||abs(p.y-32.)<1.1||mod(p.x-9.,7.)<1.2)return 4.;
        }
        return 0.;
    }
    if(ay>13.&&ay<15.&&p.z<12. && abs(mod(u+2.,8.)-4.)<1.3)return 4.;
    float gantry=16.5+floor(3.8*director);
    if(abs(u+9.)<1.15 && ay<15.3){
        if(ay>10.5&&p.z<gantry)return p.z>gantry-1.?12.:2.;
        if(p.z>gantry-.7&&p.z<gantry+1.05)return 3.;
        float swag=gantry-2.5-.7*cos(ay*.68);
        if(p.z>swag && p.z<gantry)return 2.;
    }
    float curtain=abs(ay-(10.8+1.4*cos(u*.57)+.43*sin(p.z*.38)));
    if(curtain<.73 && abs(u+7.5)<4.8 && p.z<gantry-1. && p.z>2.+.8*cos(u))return mod(u+7.,3.)<1.1?2.:4.;
    vec3 q=vec3(u-1.2,y-side*(5.2+1.2*director),p.z-1.2);
    q.xy=abyssTurn(q.xy,side*.25);
    float scale=.83+.28*puppet;
    q/=scale;
    if(abs(q.x)>6.9 || abs(q.y)>1.90 || q.z>gantry/scale)return 0.;
    float tilt=.44*sin(puppet*6.42+motionClock*.37)+.50*opposite;
    vec3 body=vec3(0.,0.,6.1);
    if(abs(q.y)<.91 && abs(q.x)<1.20+.22*max(0.,6.0-q.z) && q.z>4.3 && q.z<7.8)return 10.;
    vec3 head=q-vec3(.42,0.,9.25);
    if(dot(head*vec3(.83,1.5,.83),head*vec3(.83,1.5,.83))<1.35)return head.z>.35?2.:8.;
    if(abs(head.z)<.49 && head.x>1.1 && head.x<2.1 && abs(head.y)<.65)return 8.;
    for(int j=0;j<2;j++){
        float hand=float(j)*2.-1.;
        vec3 shoulder=body+vec3(hand,0.,1.12);
        vec3 elbow=body+vec3(hand*2.61,0.,.25+hand*tilt);
        vec3 wrist=body+vec3(hand*4.15,0.,1.92+hand*tilt*1.60);
        if(abyssSegment(q,shoulder,elbow)<.66||abyssSegment(q,elbow,wrist)<.55)return 10.;
        if(length(q-elbow)<.83 || length(q-wrist)<.79)return 12.;
        vec3 hip=body+vec3(hand*.63,0.,-1.3);
        vec3 knee=vec3(hand*(1.46-.32*tilt),.1,2.68);
        if(abyssSegment(q,hip,knee)<.70||abyssSegment(q,knee,vec3(hand*(1.+.53*tilt),0.,.62))<.61)return 10.;
        if(abs(q.x-wrist.x)<.52&&abs(q.y)<.56&&q.z>wrist.z && q.z<gantry/scale)return 12.;
    }
    if(abs(q.x)<4.8&&abs(q.y)<.71&&abs(q.z-gantry/scale)<.75)return 3.;
    return 0.;
}

float abyssWorld(vec3 cell){
    vec3 p=cell+.5;
    if(sceneIndex<16.5)return trenchExterior(p);
    if(sceneIndex<17.5)return cloudExterior(p);
    if(sceneIndex<18.5)return singularityExterior(p);
    if(sceneIndex<19.5)return reefExterior(p);
    if(sceneIndex<20.5)return hiveExterior(p);
    if(sceneIndex<21.5)return ionExterior(p);
    if(sceneIndex<22.5)return quarryExterior(p);
    return paradeExterior(p);
}
