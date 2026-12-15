// Continuous exterior volume for nine routes. Coordinates refer to voxel
// centers. The first landmark occupies its own 48 × 48 survey square.
bool adventureSurvey(vec2 center){
    return all(greaterThanEqual(center,vec2(-3.)))&&all(lessThanEqual(center,vec2(51.)));
}
float adventureLine2(vec2 point,vec2 a,vec2 b){
    vec2 d=b-a;
    return length(point-a-clamp(dot(point-a,d)/max(.01,dot(d,d)),0.,1.)*d);
}
float myceliumField(vec3 p){
    // Cracked bog peat bears an anastomosing network of luminous root cords.
    float band=floor((p.x+2.)/29.);
    float u=mod(p.x+2.,29.);
    float phase=band*.71+worldSeed*8.;
    float junction=24.+5.*sin(phase);
    float nextJoint=24.+5.*sin(phase+.71);
    float spine=mix(junction,nextJoint,u/29.);
    float forked=min(abs(p.y-spine),abs(abs(p.y-spine)-(12.5-abs(u-14.)*.77)));
    float bog=2.+floor(1.4+.65*sin(p.x*.16+p.y*.17)+.62*sin(p.y*.20));
    if(p.z<bog)return p.z>bog-1.2 && forked<1.26 ? 7.:10.;
    if(forked<.74 && p.z<bog+.75)return 12.;
    vec2 patch=floor((p.xy+vec2(8.,3.))/vec2(27.,25.));
    vec2 base=(patch+.5)*vec2(27.,25.)-vec2(8.,3.);
    base+=vec2(6.*(seed(patch,2.)-.5),5.*(seed(patch,3.)-.5));
    if(adventureSurvey(base))return 0.;
    vec2 q=p.xy-base;
    float h=13.+floor(10.*seed(patch,5.));
    float z=p.z-bog;
    vec2 lean=vec2(.135+.045*sin(phase),-.10);
    vec2 axis=q-z*lean;
    if(z<h && dot(axis,axis)<1.65+.10*(h-z))return 4.;
    // Offset ledges grow out of the stalk, rather than floating discs.
    float level=floor(z/4.2);
    if(level>0. && z<h-1.){
        float side=mod(level,2.)*2.-1.;
        vec2 shelf=(axis-vec2(side*1.65,.7))*vec2(.70,1.);
        if(dot(shelf,shelf)<5.8 && mod(z,4.2)<1.3)return 8.;
    }
    vec2 cap=q-h*lean;
    float r=length(cap*vec2(.85,1.15));
    float crown=h+2.6-.08*r*r;
    if(r<7.4 && z<crown && z>crown-2.9){
        if(z>crown-1.1)return r<3.?12.:5.;
        return mod(floor(cap.x)-floor(cap.y),4.)<1.?8.:4.;
    }
    return 0.;
}
float paperCometField(vec3 p){
    // Ranks of torn astronomical folios open into black space. Their pages
    // have a central fold and engraved margin; a folded comet passes above.
    vec2 address=floor((p.xy+vec2(10.,7.))/vec2(36.,27.));
    vec2 origin=(address+.5)*vec2(36.,27.)-vec2(10.,7.);
    vec2 q=p.xy-origin;
    float fold=q.x+.26*q.y;
    float sheetZ=3.+.19*abs(q.y)+.12*fold;
    float torn=14.7-1.7*step(8.,abs(q.y))-2.1*step(11.,abs(q.y));
    if(abs(q.x)<torn && abs(q.y)<11.5 && p.z<sheetZ && p.z>sheetZ-2.5){
        if(p.z<sheetZ-1.)return 2.;
        if(abs(q.y)<.85||abs(q.x+12.)<.7)return 12.;
        if(q.y>2. && mod(floor(q.y+q.x*.16),5.)<.9 && q.x>-8.&&q.x<8.)return 3.;
        return 8.;
    }
    if(adventureSurvey(origin))return 0.;
    float id=seed(address,15.);
    float ride=motionClock*.21+id*6.28;
    vec3 head=vec3(origin+vec2(4.+3.3*cos(ride),2.*sin(ride)),17.+4.*id+2.*sin(ride*.81));
    vec3 d=p-head;
    // Negative x is the spreading tail; screen profile is an asymmetric dart.
    if(d.x> -11. && d.x<5.5){
        float wing=(5.5-d.x)*.53;
        float ridge=.15*d.x+.39*abs(d.y);
        if(abs(d.y)<wing&&abs(d.z-ridge)<.95)
            return abs(d.y)<1.1?12.:(d.y>.0?8.:11.);
        if(d.x>0.&&abs(d.y)<1.35&&abs(d.z-.17*d.x)<1.2)return 9.;
    }
    if(d.x< -8.&& d.x> -17.){
        float ribbon=abs(abs(d.y)-(-d.x*.42+sin(d.x*.5+ride)));
        if(ribbon<.8 && abs(d.z-1.2+.12*d.x)<.88)return 7.;
    }
    return 0.;
}
float velvetRadarField(vec3 p){
    // Stepped radial listening dishes on an open range; plane normal is
    // oblique to the flight path, exposing the dish and its focus from low.
    float range=floor((p.x+6.)/36.);
    float side=mod(range,2.)*2.-1.;
    vec2 base=vec2((range+.5)*36.-6.,24.+side*(11.+5.*seed(vec2(range,1.),8.)));
    vec2 q=p.xy-base;
    float ground=2.+step(3.,abs(p.y-24.))+
                 floor(.85+.55*sin(.17*p.y+.04*p.x));
    if(p.z<ground){
        if(p.z>ground-1.2 && abs(abs(p.y-24.)-2.)<.65)return 3.;
        return 10.;
    }
    if(adventureSurvey(base))return 0.;
    float z=p.z-ground;
    float ring=length(q);
    if(z<1.7 && ring<10.6)return ring>9.?12.:2.;
    float tripod=min(length(q-vec2(1.,.86)*max(0.,6.-z*.63)),
                 min(length(q-vec2(-1.,.72)*max(0.,6.-z*.63)),
                     length(q-vec2(0.,-1.)*max(0.,6.-z*.63))));
    if(z<15.&&tripod<1.22)return 3.;
    float aim=.33*side+.17*sin(motionClock*.18+range)+opposite*.34;
    vec2 normal=vec2(cos(aim),sin(aim));
    float axial=dot(q,normal),u=dot(q,vec2(-normal.y,normal.x)),v=z-15.;
    float rr=u*u+v*v;
    float dish=.039*rr+.25*v;
    if(rr<91. && abs(axial-dish)<1.08)
        return rr>70.?12.:(mod(floor((u+v)*.45),4.)<1.?3.:11.);
    if(axial>2. && axial<8. && abs(abs(u)-(8.-axial)*.72)<.66&&abs(v+.18*axial)<.8)return 3.;
    if(abs(axial-8.)<1.5&&abs(u)<1.25&&abs(v+1.4)<1.3)return 9.;
    return 0.;
}
float porcelainStormField(vec3 p){
    // Island kilns and broken porcelain bowls. Each fracture displaces
    // its own section radially; molten gold follows the two broken lips.
    vec2 address=floor((p.xy+vec2(4.,8.))/vec2(32.,31.));
    vec2 base=(address+.5)*vec2(32.,31.)-vec2(4.,8.);
    vec2 q=p.xy-base;
    float terrace=2.+floor(2.*max(0.,1.-length(q*vec2(.77,1.))*.065));
    if(p.z<terrace)return p.z>terrace-1. && abs(q.x+.46*q.y)<.8?12.:2.;
    if(adventureSurvey(base))return 0.;
    float id=seed(address,5.);
    float signShard=q.x+.60*q.y>0.?1.:-1.;
    vec2 shift=vec2(signShard*(1.2+opposite*2.2),signShard*.67);
    vec2 bend=q-shift;
    float bottom=terrace+1.2+(.06+.10*id)*q.x+signShard*opposite*1.7;
    float z=p.z-bottom;
    float r=length(bend*vec2(.92,1.07));
    float lip=3.5+8.2*sqrt(max(z,0.)/(11.+3.*id));
    float seam=abs(bend.x+.60*bend.y+.56*sin(z*.77));
    if(z<1.3 && z>-.6 && r>2.4&&r<5.)return 12.;
    if(z>0.&&z<12.+id*3. && abs(r-lip)<1.03 && seam>.62){
        if(seam<1.85)return 12.;
        if(z>9. && mod(floor(z+1.4*sin(bend.x*.37)),5.)<1.)return 3.;
        return 8.;
    }
    float shardZ=z-15.-2.*sin(id*5.);
    if(bend.x>1. && bend.x<7. && abs(bend.y+10.-.5*bend.x)<1.1 &&
       abs(shardZ-(bend.x-2.)*.63)<2.5-.18*bend.x)return 8.;
    return 0.;
}
float discoJungleField(vec3 p){
    // A polished square dance apron cuts diagonally through the palms. Each
    // long arched palm blade has its own midrib and clipped serrated outline.
    float axis=24.+4.2*sin(p.x*.083);
    float lateral=p.y-axis;
    float grade=2.+floor(1.3+.64*sin(p.y*.21+p.x*.089));
    if(abs(lateral)<8.8 && p.z<4.){
        if(p.z<3.)return 3.;
        vec2 tile=floor(vec2(p.x,lateral+8.)/3.);
        return mod(tile.x+tile.y,2.)<1.?11.:3.;
    }
    if(p.z<grade)return 10.;
    vec2 grove=floor((p.xy+vec2(3.,3.))/vec2(21.,17.));
    vec2 base=(grove+.5)*vec2(21.,17.)-vec2(3.);
    base+=3.*vec2(seed(grove,3.)-.5,seed(grove,7.)-.5);
    float treeSide=sign(base.y-axis);
    if(adventureSurvey(base))return 0.;
    if(abs(base.y-axis)<9.){
        // Multifaceted mirror globe suspended from a pair of truss arms.
        float phase=grove.x*.71;
        float wing=mod(grove.x,2.)*2.-1.;
        vec3 d=p-vec3(base.x,axis+5.7*wing,22.4+1.25*sin(phase));
        if(abs(d.x)+abs(d.y)+abs(d.z)<5.8 && length(d)<3.65)
            return mod(floor(d.x)+floor(d.y)-floor(d.z),5.)<1.?9.:11.;
        if(abs(d.x)<.72&&abs(d.y)<.75&&d.z>2.&&d.z<8.)return 3.;
        if(abs(d.x)<1.&&abs(d.y)<9.5&&abs(d.z-8.)<.85)return 3.;
        if(abs(d.x)<.76 && abs(abs(d.y)-(9.+.08*(8.-d.z)))<.76 && p.z>3.&&d.z<8.)return 3.;
        return 0.;
    }
    vec2 q=p.xy-base;
    float h=13.+8.*seed(grove,9.);
    float z=p.z-grade;
    vec2 bend=vec2(2.3*treeSide,-2.7*treeSide);
    vec2 stem=q-bend*clamp(z/h,0.,1.);
    if(z<h && dot(stem,stem)<2.4-.8*z/h)return mod(floor(z*.55),4.)<1.?2.:4.;
    q-=bend;
    float angle=seed(grove,11.)*3.15;
    vec2 axisLeaf=vec2(cos(angle),sin(angle));
    vec2 local=vec2(dot(q,axisLeaf),dot(q,vec2(-axisLeaf.y,axisLeaf.x)));
    // Four lanceolate blades on two axes with independent lengths and taper.
    float l=abs(local.x)>.75*abs(local.y)?abs(local.x):abs(local.y);
    float across=abs(local.x)>.75*abs(local.y)?abs(local.y):abs(local.x);
    float span=8.4+2.*seed(grove,12.);
    float edge=(.42+2.4*sin(3.14159*clamp(l/span,0.,1.)))*(.78+.22*mod(floor(l),2.));
    float arch=h+1.5+.52*l-.10*l*l;
    if(l<span && across<edge&&abs(z-arch)<1.25)return across<.62?12.:5.;
    if(length(q)<2.2&&z>h-2.8&&z<h+.55)return 7.;
    return 0.;
}
float releaseField(vec3 p){
    // Broad, shallow tidal pools separate pale sandbars. Airy jelly bells
    // breathe above the water, with only three narrow trailing filaments.
    float swale=sin(p.y*.113+p.x*.051)+.54*cos(p.x*.15-p.y*.047);
    float sand=2.6+.96*swale;
    if(p.z<sand)return p.z>sand-1.?8.:1.;
    if(p.z<3.35 && swale<.68)return 6.;
    vec2 patch=floor((p.xy+vec2(12.,4.))/vec2(30.,28.));
    vec2 center=(patch+.5)*vec2(30.,28.)-vec2(12.,4.);
    float id=seed(patch,11.);
    center+=vec2(6.*(id-.5),5.*(seed(patch,1.)-.5));
    if(adventureSurvey(center))return 0.;
    float breath=sin(motionClock*.47+6.28*id);
    float rise=12.7+4.*id+1.4*breath;
    vec2 q=p.xy-center;
    float z=p.z-rise;
    float r=length(q*vec2(.85,1.));
    float dome=3.55-.115*r*r+.60*breath;
    if(r<6.2-.45*breath && abs(z-dome)<1.05)
        return (r>4.8 || r<1.75)?11.:8.;
    // Under the bell the tentacles form a visibly open silhouette.
    if(z<.65&&z> -8.8){
        vec2 drift=vec2(.54*sin(z*.57+id*5.+motionClock*.34),.12*z);
        vec2 strand=q-drift;
        if(min(length(strand-vec2(3.6,0.)),min(length(strand-vec2(-2.9,2.2)),length(strand-vec2(-1.,-3.))))<.72)
            return 11.;
    }
    return 0.;
}
float lanternFairField(vec3 p){
    // A fairground alternates Ferris wheels and pointed striped pavilions.
    // No canal here: stalls and light strings border a sawdust promenade.
    float lateral=p.y-24.;
    if(p.z<3.)return abs(lateral)<6.?8.:10.;
    float block=floor((p.x+7.)/39.);
    float side=mod(block,2.)*2.-1.;
    vec2 hub=vec2((block+.5)*39.-7.,24.+side*12.5);
    vec2 q=p.xy-hub;
    if(!adventureSurvey(hub)){
        float face=.72+.19*sin(block);
        vec2 axis=vec2(cos(face),side*sin(face));
        float d=dot(q,axis),u=dot(q,vec2(-axis.y,axis.x)),v=p.z-15.;
        float r=length(vec2(u,v));
        float spin=motionClock*.12;
        vec2 spoke=vec2(u*cos(spin)-v*sin(spin),u*sin(spin)+v*cos(spin));
        if(abs(d)<1.3 && abs(r-9.8)<.95)return 12.;
        if(abs(d)<.75 && r<10. && min(min(abs(spoke.x),abs(spoke.y)),abs(abs(spoke.x)-abs(spoke.y))*.71)<.52)return 3.;
        if(r<1.65&&abs(d)<3.)return 9.;
        // Grounded A-frame spreads in the wheel's axial direction.
        if(v<0.&&p.z>=3.&&abs(u)<1.1&&abs(abs(d)-(-v*.39+.7))<1.0)return 3.;
        if(r>7.8&&r<10.8&&abs(d-1.7)<1.1){
            float gondola=mod(atan(v,u)+spin+6.2832,.785398);
            if(gondola<.14)return 7.;
        }
    }
    vec2 stall=vec2((block+.5)*39.+3.,24.-side*13.);
    if(adventureSurvey(stall))return 0.;
    q=p.xy-stall;
    float width=max(abs(q.x)*.8,abs(q.y));
    if(width<7.&&p.z<5.)return 2.;
    if(width<7. && p.z>7. && abs(p.z-(16.-width*1.02))<1.15)
        return mod(floor((q.x+q.y*.57)*.35),2.)<1.?7.:8.;
    if(p.z<9.&&abs(abs(q.x)-7.3)<.63&&abs(abs(q.y)-5.2)<.75)return 3.;
    if(length(q)<.95&&p.z<18.)return 12.;
    return 0.;
}
float briarCausewayField(vec3 p){
    // Only this exterior follows the winding green water and stepped banks.
    float axis=channelAt(p.x),side=p.y-axis;
    float shore=4.4+1.7*sin(p.x*.054);
    float bankDistance=abs(side)-shore;
    if(bankDistance<0. && p.z<2.)return 6.;
    float bank=2.+floor(clamp(bankDistance*.60,0.,7.)+.7*max(0.,sin(p.x*.08+.16*p.y)));
    if(bankDistance>=0. && p.z<bank){
        if(bankDistance<2.8 && p.z>bank-1.1)return 3.;
        return p.z>bank-1.?10.:2.;
    }
    float span=floor((p.x+9.)/33.);
    float bx=(span+.5)*33.-9.+5.*(seed(vec2(span,4.),8.)-.5);
    float wall=p.x-bx;
    // Mossed half arches, with the lost central span leaving the canal clear.
    float arch=13.2-.065*side*side;
    if(abs(wall)<1.75 && abs(side)<13. && (abs(side)>4.9 || mod(span,3.)<.5)){
        if(p.z>arch && p.z<arch+2.5)return mod(floor(side+wall),5.)<1.?4.:2.;
        if(abs(side)>10. && p.z<arch+2.5)return 2.;
    }
    if(bankDistance<0.)return 0.;
    vec2 patch=floor((p.xy+vec2(6.,8.))/vec2(23.,19.));
    vec2 root=(patch+.5)*vec2(23.,19.)-vec2(6.,8.);
    if(abs(root.y-channelAt(root.x))<shore+3.9||adventureSurvey(root))return 0.;
    vec2 q=p.xy-root;
    float z=p.z-bank;
    float h=11.+7.*seed(patch,12.);
    float turn=.29*z+6.28*seed(patch,21.);
    vec2 trace=q-vec2(1.55*sin(turn),.15*z);
    if(z<h&&dot(trace,trace)<1.9)return 4.;
    float branch=abs(trace.x)-max(0.,z-5.)*.58;
    if(z>4.&&z<h+2.&&abs(branch)<1. && abs(trace.y)<1.1)return 4.;
    if(z>h-1.9 && z<h+1.5 && length(vec2(branch,trace.y))<1.95)return 5.;
    return 0.;
}
float bathyalEngineField(vec3 p){
    // A drowned shelf on the port side leaves the +Y camera approach open.
    // exposes inclined basalt strata, with caves beneath the broken lip.
    float fault=11.5+3.4*sin(p.x*.054+worldSeed*3.)+2.3*sin(.119*p.x+.7);
    float across=fault-p.y;
    float ledge=11.2+4.*sin(.077*p.x)+2.*sin(.186*p.x-1.1);
    float shelf=1.2+clamp((across+3.)*.91,0.,ledge);
    float floorStep=floor(shelf+.53*sin(p.x*.16+p.y*.113));
    if(p.z<floorStep){
        float bedding=p.z+floor(p.x*.10)+floor(p.y*.10);
        bool grotto=across>2.&&across<10. && p.z>2.2&&p.z<floorStep-2.&&
                    sin(p.x*.195+p.z*.21)>.52;
        if(!grotto)return abs(p.z-floorStep)<1.2?10.:(mod(bedding,6.)<1.?3.:1.);
    }

    // Unequal vent groups cling to the shelf, with separate hot mouths and a
    // maintenance sled. The open-water camera has no paired walls or intake aisle.
    float ventBay=floor((p.x+5.)/28.);
    float ventX=(ventBay+.5)*28.-5.+8.*(seed(vec2(ventBay,4.),7.)-.5);
    vec2 vent=vec2(ventX,11.5+3.4*sin(ventX*.054+worldSeed*3.)+2.3*sin(.119*ventX+.7)-3.);
    if(!adventureSurvey(vent)){
        vec2 q=p.xy-vent;
        float tower=11.+8.*seed(vec2(ventBay,6.),2.);
        float z=p.z-5.;
        vec2 conduit=q-vec2(.12*z,-.065*z);
        float r=length(conduit);
        if(z>=0.&&z<tower && r<2.3-.065*z)return z>tower-1.5?7.:2.;
        vec2 bud=q-vec2(-2.7-.10*z,1.3);
        if(z>0.&&z<tower*.58 && length(bud)<1.45)return z>tower*.58-1.?9.:2.;
        if(abs(q.x-4.)<3.7&&abs(q.y+4.)<1.9&&p.z>3.7&&p.z<6.)return 3.;
    }

    // A travelling ray crosses above the abyss. Its pectoral fins bend back
    // in two planes; the mouth, gills, whip tail and paired dorsal lobes are
    // attached to the central body. The first survey keeps its authored squid.
    float bay=floor((p.x+3.)/51.);
    vec2 key=vec2(bay,17.);
    float gene=seed(key,11.);
    vec2 body=vec2((bay+.5)*51.-3.+8.*(gene-.5),19.+10.*seed(key,19.));
    if(adventureSurvey(body))return 0.;
    float swim=motionClock*(.24+.13*gene)+6.283*gene;
    body+=vec2(2.1*sin(swim*.72),2.6*sin(swim));
    float angle=.82*(gene-.5)+.18*cos(swim*.82);
    vec2 nose=vec2(cos(angle),sin(angle));
    vec2 local=p.xy-body;
    float x=dot(local,nose), y=dot(local,vec2(-nose.y,nose.x));
    float span=8.2+4.6*gene;
    float shoulder=2.6+gene;
    float bodyZ=20.7+4.3*gene+1.1*sin(swim*.86);
    float z=p.z-bodyZ;
    float halfBody=2.1+.55*gene;
    if(x> -6.6 && x<6.7){
        vec2 bodySection=vec2((x+.1)/6.9,y/halfBody);
        float core=1.-dot(bodySection,bodySection);
        if(core>0.&&abs(z-.16*x)<2.1*sqrt(core)){
            if(x>3.3&&abs(y)>1.1&&z>.29)return 9.;
            if(z<-.15&&x<-1.&&mod(floor(x),3.)<1.)return 8.;
            return 5.;
        }
    }
    float w=(abs(y)-.95)/span;
    if(w>0.&&w<1.){
        float leading=shoulder+.8*sin(w*2.9)-6.15*w*w;
        float trailing=-5.8+1.8*w+1.0*sin(3.14159*w);
        float lift=w*w*(3.6*sin(swim+1.3*w)+.80*sign(y))+.19*x;
        if(x>trailing&&x<leading&&abs(z-lift)<1.15-.38*w){
            if(x>leading-.95 || w>.88)return 11.;
            return mod(floor(x*1.2+abs(y)*.38),6.)<1.&&z<lift?8.:5.;
        }
    }
    if(x< -4.3&&x> -19.){
        float tail=(-x-4.3)/14.7;
        float bend=tail*(2.8*sin(4.1*tail-swim)+1.5*tail);
        float height=-.9+tail*(2.3+1.9*sin(3.5*tail+swim));
        if(abs(y-bend)<1.1-.43*tail&&abs(z-height)<1.0-.32*tail)return tail>.88?9.:11.;
    }
    return 0.;
}
float adventureWorld(vec3 cell){
    vec3 p=cell+.5;
    if(sceneIndex<24.5)return myceliumField(p);
    if(sceneIndex<25.5)return paperCometField(p);
    if(sceneIndex<26.5)return velvetRadarField(p);
    if(sceneIndex<27.5)return porcelainStormField(p);
    if(sceneIndex<28.5)return discoJungleField(p);
    if(sceneIndex<29.5)return releaseField(p);
    if(sceneIndex<30.5)return lanternFairField(p);
    if(sceneIndex<31.5)return briarCausewayField(p);
    return bathyalEngineField(p);
}
