// Occupancy only. All subjects share the renderer's material IDs and depth,
// but each below defines its own geology, structures and near approach.
float orbitSalt(float station,float salt){
    float high=floor(station/251.);
    return hash01(vec3(station-high*251.,salt+worldSeed*21.,19.*hash01(vec3(high,salt,3.))));
}
float orbitHome(vec2 p){
    return 1.-smoothstep(.76,1.23,length((p-vec2(24.))/vec2(23.,22.)));
}
// Destroyer Passage — vacuum, an escort convoy and a low orbital fueling
// berth. Single-sided chevrons, swept flight decks and clusters of engine bells.
float patrolServiceWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    vec2 dock=p.xy-vec2(24.,24.);
    if(p.x> -12.&&p.x<56.&&abs(dock.y)>15.&&abs(dock.y)<18.){
        if(p.z>3.&&p.z<5.5)return mod(floor(p.x),9.)<1.?9.:3.;
        if(mod(p.x+1.,15.)<2.&&p.z<8.7)return 2.;
    }
    float site=floor((p.x-48.)/38.);
    float r=orbitSalt(site,4.),s=orbitSalt(site,10.);
    float x=mod(p.x-48.,38.)-19.+2.*sin(motionClock*.15+6.*r);
    float side=r<.5?-1.:1.;
    float y=p.y-(24.+side*(7.+10.*s))-x*(r-.5)*.32;
    if(home>.16||abs(x)>15.||abs(y)>10.)return 0.;
    float h=9.+floor(7.*s)+.38*sin(motionClock*.28+site);
    float z=p.z-h;
    float nose=(x+15.)/30.;
    float wing=(.44+8.5*pow(nose,1.4))*(.76+.30*s);
    if(abs(y)<wing&&abs(z)<.91+.9*nose)return z>.2?(mod(floor(x+y*.45),9.)<1.?8.:3.):1.;
    if(x>4.&&x<11.&&abs(y)<2.7&&z>1.&&z<3.7)return z>2.7?3.:2.;
    if(x>9.&&x<11.&&abs(y)<1.2&&z>3.&&z<5.4)return 9.;
    if(x>12.&&x<15.5&&abs(z)<1.4&&abs(mod(y+1.7,3.4)-1.7)<.8&&abs(y)<wing)return 7.;
    if(x>0.&&x<13.&&abs(abs(y)-wing)<.7&&abs(z)<1.2)return 8.;
    return 0.;
}
// Echo Sounding — rafted ice shelves curving around an exposed melt channel.
// Broken floes, pressure teeth and an anchored, leaning survey beacon.
float soundingShelfWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    float center=27.+8.6*sin(p.x*.052+worldSeed*2.)+3.1*sin(p.x*.13+1.1);
    float across=p.y-center;
    float banks=2.3+1.35*sin(p.x*.087-.4);
    float fissure=abs(across)-banks;
    vec2 broken=p.xy+vec2(p.y*.48,-p.x*.13);
    float fault=abs(mod(broken.x+3.3*sin(broken.y*.19),17.)-8.5);
    float shell=(3.3+.74*sin(p.y*.27)+.80*sin(p.x*.12+p.y*.11));
    shell+=smoothstep(.2,3.1,fissure)*(1.-smoothstep(3.1,6.,fissure))*3.4;
    shell-=max(0.,1.3-fault)*1.5;
    shell=mix(shell,min(shell,3.5),home);
    if(fissure<0.){
        if(p.z<.9)return abs(fissure)<.6?9.:6.;
        float floe=abs(mod(broken.x,13.)-6.5)+.55*abs(across);
        if(p.z<2.4&&floe<3.5&&fault>2.2)return 11.;
    }else if(p.z<shell){
        if(p.z>shell-1.2)return fault<1.15?11.:8.;
        return p.z<1.5?1.:(abs(fissure)<2.1?11.:3.);
    }
    float site=floor(p.x/31.),x=mod(p.x,31.)-14.;
    float y=p.y-(center+9.+3.*orbitSalt(site,18.));
    float zv=p.z-shell;
    if(home<.5&&zv>.0&&zv<9.7){
        vec2 stalk=vec2(x-.11*zv,y);
        if(max(abs(stalk.x),abs(stalk.y))<.80)return zv>8.1?9.:3.;
        if(zv<3.2&&max(abs(x),abs(y))<3.2-zv*.64)return 2.;
    }
    return 0.;
}
// Occultation Station — a dark coronagraph bench with independent shutter
// blades, an optical axis, baffled hoops and offset instrument housings.
float coronagraphWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    float site=floor((p.x+5.)/32.),x=mod(p.x+5.,32.)-16.;
    float r=orbitSalt(site,3.),s=orbitSalt(site,44.);
    float axisY=23.+10.*(r-.5),axisZ=12.+floor(5.*s);
    vec2 yz=vec2(p.y-axisY,p.z-axisZ);
    if(abs(yz.y+7.5)<1.&&abs(abs(yz.x)-6.9)<1.&&home<.72)return mod(p.x,11.)<1.5?9.:3.;
    if(home>.15){
        vec2 j=p.xy-vec2(24.,24.);
        if(home<.66&&abs(abs(j.x)-17.)<1.3&&abs(j.y)<10.&&p.z>4.&&p.z<6.)return 1.;
        return 0.;
    }
    if(abs(x+.5)<1.2){
        float radius=length(yz);float rim=7.2+2.*s;
        if(abs(radius-rim)<1.05)return 3.;
        if(radius<rim&&radius>2.2+.75*opposite){
            float slot=atan(yz.y,yz.x)*4.+radius*.38+r*4.;
            if(cos(slot)>.20)return abs(cos(slot)-.30)<.22?8.:1.;
        }
        if(radius<1.35)return 1.;
    }
    if(abs(x+10.)<1.1&&length(yz)<4.6&&length(yz)>3.3)return 8.;
    if(abs(x-7.)<2.4&&yz.x>7.&&yz.x<11.5&&abs(yz.y+4.)<2.5)return yz.y> -3.2?9.:2.;
    if(abs(x-6.)<.8&&yz.x>0.&&yz.x<10.&&abs(yz.y+6.)<.75)return 3.;
    return 0.;
}
// Twin Suns — continuous salt playas and a pair of wind-eroded fins, with
// different heights, undercuts and an opening through the broader formation.
float doubleShadowWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    float trough=p.y-20.-7.1*sin(p.x*.048+1.)-3.*sin(p.x*.099);
    float windcut=sin(p.x*.19+p.y*.28)+.46*sin(p.x*.47-p.y*.18);
    float salt=clamp((abs(trough)-3.)/7.,0.,1.);
    float roof=(1.2+salt*(1.6+1.3*windcut)+smoothstep(11.,22.,abs(trough))*2.3);
    roof=mix(roof,min(3.35,roof),home);
    if(p.z<roof)return p.z>roof-1.0?(salt<.43?8.:2.):1.;
    if(home>.28)return 0.;
    float site=floor((p.x-2.)/39.),x=mod(p.x-2.,39.)-19.5;
    float r=orbitSalt(site,23.),y=p.y-(24.+(r<.5?-1.:1.)*(9.+4.*r));
    float h=10.+7.*orbitSalt(site,25.);
    float z=p.z-roof,taper=z/max(h,1.);
    float left=abs(x+4.+.13*z)+.50*abs(y+.26*x);
    float right=abs(x-4.-.09*z)+.76*abs(y-.19*x-1.);
    bool rock=(z<h&&left<4.4-1.85*taper)||(z<h*.76&&right<3.7-1.18*taper);
    bool span=z>h*.53&&z<h*.70&&abs(x)<5.4&&abs(y)<1.8;
    if(rock||span)return mod(floor(z+.12*y),5.)<1.?8.:2.;
    return 0.;
}
// Ring Shepherd — a sequence of inclined, eccentric particle belts, porous
// arcs and shepherd moons. The belts occupy planes in space, never a valley.
float shepherdBeltsWorld(vec3 cell){
    vec3 p=cell+.5;
    float site=floor((p.x-6.)/37.),x=mod(p.x-6.,37.)-18.5;
    float r=orbitSalt(site,14.),s=orbitSalt(site,28.);
    vec3 v=vec3(x,p.y-(24.+12.*(r-.5)),p.z-(12.+4.*s));
    float home=orbitHome(p.xy);
    if(home>.54)return 0.;
    float tilt=(r<.5?-1.:1.)*(.36+.37*s);
    float height=v.z-v.y*tilt-.19*v.x;
    float radius=length(vec2(v.x*.91,v.y*1.13));
    float arc=atan(v.y,v.x)+r*6.;
    float band=11.4+1.8*s+sin(arc*2.)*.84;
    if(abs(height)<.91&&abs(radius-band)<2.6){
        float stripes=abs(radius-band-.42);
        if(stripes<.63&&cos(arc*2.1+r)>.01)return 12.;
        if(abs(radius-band+1.65)<.78&&sin(arc*3.)>-.35)return 8.;
        if(stripes<2.3&&hash01(floor(p*.80)+vec3(3.,17.,11.))>.77)return 3.;
    }
    vec3 moon=v-vec3(-6.2,9.9,9.9*tilt-1.26);
    if(dot(moon,moon)<9.5&&!all(lessThan(abs(moon-vec3(2.,1.,.5)),vec3(1.2))))return moon.z>1.4?8.:1.;
    vec3 pebble=v-vec3(10.,-6.5,-6.5*tilt+1.9);
    if(dot(pebble,pebble)<3.7)return 2.;
    return 0.;
}
// Solar Sail — folded triangles pulled taut between asymmetrical booms. Fold
// valleys alternate mirrored foil and shaded cloth. The leading edge carries a tug.
float foldedSailsWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    float site=floor((p.x+2.)/32.),x=mod(p.x+2.,32.)-16.;
    float r=orbitSalt(site,17.),s=orbitSalt(site,52.);
    float side=r<.5?-1.:1.;
    float y=(p.y-(23.+12.*(s-.5)))*side;
    float h=10.+8.*r;
    if(home>.45)return 0.;
    float halfSpan=1.1+(.70+.21*s)*(x+13.);
    float plane=h+.22*x+.39*abs(y)+.29*sin(.31*x+motionClock*.21);
    float fold=sin(y*1.38+x*.21);
    if(x>=-13.&&x<11.&&abs(y)<halfSpan*.62){
        if(abs(y)<.85&&abs(p.z-(h+.22*x))<.86)return 3.;
        if(abs(abs(y)-halfSpan*.62)<.96&&abs(p.z-plane)<.92)return 12.;
        if(abs(p.z-plane-fold*.58)<.65&&mod(abs(y)+.24*x,6.2)>.88)return fold>.3?12.:11.;
    }
    if(x< -10.&&x> -15.&&abs(y)<1.9&&abs(p.z-h+2.5)<1.5)return x< -13.?7.:3.;
    return 0.;
}
// Magnetar — a scorched crust heaves into two uneven magnetic footpoints.
// Plasma traces a sheaf of arched lines, rooted in the hot fault at either end.
float magneticFaultWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    float fault=p.y-(23.+5.5*sin(p.x*.071+1.));
    float crust=1.6+1.0*sin(p.x*.13+p.y*.22)+.65*cos(p.x*.31-p.y*.18);
    crust+=2.8*exp(-abs(abs(fault)-5.)*.43);
    crust=mix(crust,min(3.1,crust),home);
    if(p.z<crust)return abs(fault)<1.25?7.:(p.z>crust-1.0?2.:1.);
    float site=floor((p.x-3.)/34.),x=mod(p.x-3.,34.)-17.;
    float r=orbitSalt(site,15.),s=orbitSalt(site,27.);
    float y=fault-(x*.22+3.*(s-.5)),z=p.z-2.2;
    if(home>.4)return 0.;
    float base=11.+1.4*r;
    float xnorm=x/base;
    if(abs(xnorm)<1.04&&z>0.){
        float arch=(1.-xnorm*xnorm)*(15.+6.*r);
        float strand=floor(y/2.3+.5);
        float thread=y-strand*2.3-1.3*sin(x*.18+strand*.42+motionClock*.17);
        float lines=arch*(1.-.078*abs(strand))-.85*strand;
        if(abs(strand)<=2.&&abs(thread)<.69&&abs(z-lines)<.93)
            return mod(floor(p.x+motionClock*3.7+strand),11.)<2.?9.:7.;
    }
    if(abs(abs(x)-base)<1.8&&abs(y)<4.&&z<5.-abs(y)*.68)return mod(floor(z),3.)<1.?7.:1.;
    return 0.;
}
// Gravity Loom — no landscape under the machinery. Between the suspended
// crossbeams run taut warps, catenary wefts and weights at different heights.
float weightLoomWorld(vec3 cell){
    vec3 p=cell+.5;
    float home=orbitHome(p.xy);
    float site=floor((p.x-1.)/29.),x=mod(p.x-1.,29.)-14.5;
    float r=orbitSalt(site,8.),s=orbitSalt(site,31.);
    float y=p.y-24.-3.8*sin(p.x*.037+worldSeed),z=p.z;
    if(home>.65)return 0.;
    float girder=22.5+1.9*sin((p.x-1.)*.076);
    // The near edge consists of short cantilevers. The distant spine and
    // the suspended fabric remain visible through the space between them.
    if(y>8.2&&y<9.8&&abs(z-girder)<.76)return mod(floor(p.x),7.)<1.?8.:3.;
    if(y< -7.6&&y> -9.2&&abs(x)<4.1&&abs(z-girder)<.83)return 3.;
    if(abs(x)<.90&&y> -9.&&y<11.7&&abs(z-girder)<.83)return 3.;
    if(home>.23)return 0.;
    float strand=floor((y+8.)/3.4+.5);
    float warpY=-8.+strand*3.4;
    float sag=3.6+1.18*strand;
    float u=(x+14.5)/29.;
    float warpZ=girder-1.2-4.*u*(1.-u)*sag;
    if(strand>=0.&&strand<=5.&&abs(y-warpY)<.51&&abs(z-warpZ)<.60)return mod(strand,2.)<.5?12.:4.;
    float cross=abs(x-2.6*sin(y*.27+r*4.));
    float weft=girder-6.1+.042*y*y+1.15*sin(motionClock*.31+y*.17);
    if(cross<.78&&abs(y)<9.5&&abs(z-weft)<.71)return 5.;
    float lateral=3.+5.*s,drop=6.7+6.4*r+1.15*sin(motionClock*.45+r*6.);
    float weightZ=girder-drop;
    if(abs(x)<.72&&abs(y-lateral)<.70&&z>weightZ&&z<girder)return 8.;
    float bob=abs(x)+abs(y-lateral)*.85+abs(z-weightZ)*.76;
    if(bob<3.35)return z>weightZ+.9?12.:3.;
    return 0.;
}
float orbitWorld(vec3 cell){
    if(sceneIndex<.5)return patrolServiceWorld(cell);
    if(sceneIndex<1.5)return soundingShelfWorld(cell);
    if(sceneIndex<2.5)return coronagraphWorld(cell);
    if(sceneIndex<3.5)return doubleShadowWorld(cell);
    if(sceneIndex<4.5)return shepherdBeltsWorld(cell);
    if(sceneIndex<5.5)return foldedSailsWorld(cell);
    if(sceneIndex<6.5)return magneticFaultWorld(cell);
    return weightLoomWorld(cell);
}
