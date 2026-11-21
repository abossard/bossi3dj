// The visible world wraps around the landmark, including its foreground.
// Coordinates are continuous across districts. Stationary props never follow the camera.

float duneFreightWorld(vec3 cell) {
    // Bent haul road cut between salt pans, a transition to wide alluvial valleys,
    // then a second line of eroded mesas on the far side of the basin.
    vec2 p=cell.xy;
    float shoulder=abs(p.y-channelAt(p.x));
    float mesaBelt=sin((p.x+18.)*.027+1.2*cos(p.y*.045));
    float valley=smoothstep(.12,.66,mesaBelt)*smoothstep(44.,63.,p.x);
    vec2 grid=floor((p+vec2(7.,0.))/vec2(34.,23.));
    vec2 local=mod(p+vec2(7.,0.),vec2(34.,23.))-vec2(16.,11.);
    local+=vec2(10.*(seed(grid,77.)-.5),6.*(seed(grid,92.)-.5));
    float scarp=max(abs(local.x)*.65,abs(local.y));
    float mesa=step(shoulder,29.)*smoothstep(9.,15.,shoulder)*
        max(0.,18.-floor(max(0.,scarp-4.)*.37)*3.)*(1.-.91*valley)*step(.28,seed(grid,83.));
    float roof=3.+floor(1.25*max(0.,sin(p.x*.108+p.y*.08)-.10))+floor(mesa);
    if(cell.z>=roof)return 0.;
    if(mesa>1.)return mod(cell.z,6.)<2.?8.:2.;
    if(shoulder<3.5 && cell.z==roof-1.)
        return shoulder<.65&&mod(p.x,9.)<4.?8.:1.;
    return mod(floor(p.x*.55+p.y*.18),7.)<1.?8.:10.;
}

float hyperdriveWorld(vec3 cell) {
    // Oblique paired guide rails inside a segmented accelerator. Stator crowns
    // open upward for an overhead camera and walk backward through the drive.
    vec2 p=cell.xy;
    float center=channelAt(p.x);
    float y=p.y-center;
    float railHeight=5.+floor(1.6*sin(p.x*.053));
    float rail=abs(abs(y)-4.);
    if(rail<1.15&&abs(cell.z-railHeight)<1.05)return rail<.4?9.:3.;
    if(abs(y)<6.&&cell.z==railHeight-2.)return mod(p.x,8.)<1.?12.:3.;
    float station=floor((p.x+7.)/20.);
    float x=mod(p.x+7.,20.)-10.;
    float crown=sqrt(y*y+pow((cell.z-8.)*.81,2.));
    float shell=9.8+2.*seed(vec2(station,3.),74.);
    if(abs(x)<1.3&&abs(crown-shell)<1.45&&cell.z>2.)return mod(cell.z+floor(abs(y)),6.)<1.?7.:3.;
    if(abs(x-3.)<.7&&abs(crown-shell+2.)<.85&&cell.z>5.)return 11.;
    if(abs(y)>12.&&abs(y)<29.&&abs(x)<7.&&cell.z<4.+floor(abs(y)*.43))
        return mod(cell.z,5.)==2.?5.:1.;
    return 0.;
}

float sporeFleetWorld(vec3 cell) {
    // Sharp fans grow from twisted stalks on isolated mossy shelves. Vary the
    // canopy's axis, profile and height, leaving air paths between spores.
    vec2 p=cell.xy;
    vec2 grid=floor(p/16.);
    vec2 at=(grid+.5)*16.+5.*vec2(seed(grid,91.)-.5,seed(grid,88.)-.5);
    vec2 q=p-at;
    float z=cell.z;
    float plateau=3.+floor(1.5*seed(grid,92.));
    if(z<plateau&&length(q*vec2(.8,1.2))<7.8)return z==plateau-1.?4.:1.;
    float h=11.+floor(11.*seed(grid,94.));
    if(seed(grid,96.)<.20||z<plateau)return 0.;
    float a=seed(grid,97.)*6.2831853;
    vec2 axis=vec2(cos(a),sin(a));
    vec2 lean=axis*(z-plateau)*.22;
    vec2 offset=q-lean;
    if(length(offset)<1.8-.029*z&&z<h)return 4.;
    vec2 uv=vec2(dot(offset,axis),dot(offset,vec2(-axis.y,axis.x)));
    float span=length(uv*vec2(.74,1.28));
    float fold=atan(uv.y,uv.x+1.e-4);
    float roof=h+.49*uv.x-.08*uv.y*uv.y+1.2*sin(fold*5.);
    if(abs(z-roof)<1.35&&span<6.7)return z>roof?12.:(mod(floor(4.+fold*8.),3.)==1.?9.:5.);
    return 0.;
}

float asteroidFoundryWorld(vec3 cell) {
    // Kilns are bored through free-floating, ore-bearing fragments. Suspended
    // feeders link the ore mouths while the vacuum stays open around each kiln.
    vec2 p=cell.xy;
    vec2 grid=floor((p+9.)/24.);
    vec2 center=(grid+.5)*24.-9.+4.*vec2(seed(grid,104.)-.5,seed(grid,105.)-.5);
    vec2 q=p-center;
    float deck=6.+floor(6.*seed(grid,106.));
    float z=cell.z-deck;
    float bore=abs(q.y+.32*q.x);
    float stone=length(vec3(q*vec2(.72,.89),z*.97)) +
        .93*sin(p.x*.84+p.y*.51)*cos(z*.91);
    if(stone<8.+2.*seed(grid,108.)&&!(bore<2.5&&abs(z)<2.4))
        return stone>6.&&mod(floor(q.x+q.y+z),8.)<2.?12.:1.;
    if(bore<1.7&&abs(z+2.)<.7)return 7.;
    if(abs(q.x+3.)<1.2&&abs(q.y-3.)<1.4&&z>3.&&z<17.)return z>14.?9.:3.;
    if(abs(q.y-3.)<1.5&&abs(z-6.)<.7&&abs(q.x)<10.)return 3.;
    return 0.;
}

float clockworkEclipseWorld(vec3 cell) {
    // Great toothed drums alternate with escapement racks. Their rotation is
    // slow and world anchored. The fixed chassis remains visible during motion.
    vec2 p=cell.xy;
    float bay=floor((p.x+2.)/30.);
    vec2 q=p-vec2((bay+.5)*30.-2.,23.+8.*sin(bay*2.4));
    float gearZ=10.+3.*seed(vec2(bay,5.),123.);
    float a=atan(q.y,q.x+1.e-4);
    float phase=motionClock*.055*(1.-2.*mod(bay,2.));
    float radius=8.3+1.9*step(.18,cos(12.*(a-phase)));
    float r=length(q);
    if(abs(cell.z-gearZ)<1.1&&r<radius&&r>6.0)return r>8.?12.:3.;
    if(abs(cell.z-gearZ)<.75&&r<6.5&&abs(sin((a-phase)*3.))<.18)return 12.;
    if(r<1.85&&cell.z<gearZ+4.&&cell.z>3.)return cell.z>gearZ+1.?9.:3.;
    if(abs(q.y)<12.&&abs(q.x)<13.&&abs(cell.z-3.)<.5)
        return abs(q.y)>10.?3.:2.;
    if(abs(abs(q.y)-11.)<1.1&&abs(q.x)<12.&&cell.z>4.&&cell.z<6.+2.*mod(floor(abs(q.x)),3.))
        return 3.;
    return 0.;
}

float lavaBalletWorld(vec3 cell) {
    // Lava occupies the basin only. Hexagonal basalt stacks and natural arches
    // rise in front of moving tongues of light, with broad open sky above.
    vec2 p=cell.xy;
    float axis=channelAt(p.x);
    float r=abs(p.y-axis);
    vec2 skew=vec2(p.x*.106+p.y*.059,p.y*.118);
    vec2 id=floor(skew);
    vec2 q=fract(skew)-.5;
    float hex=max(abs(q.y),abs(q.x)+.44*abs(q.y));
    float ledge=floor((6.+18.*pow(seed(id,141.),1.65))*smoothstep(4.5,19.,r));
    if(cell.z<2.&&r<27.)return r<6.+1.5*sin(.17*p.x)?7.:1.;
    if(hex<.48&&cell.z<ledge&&r>5.)return mod(cell.z,7.)==2.?2.:1.;
    float arch=mod(p.x+19.,38.)-19.;
    float opening=length(vec2((p.y-axis)*.8,(cell.z-4.)*.77));
    if(abs(arch)<1.5&&abs(opening-9.)<1.1&&cell.z>=2.)return cell.z>13.?12.:1.;
    if(r<7.&&cell.z==2.&&sin(p.x*.21-p.y*.26-motionClock*1.8)>.63)return 7.;
    return 0.;
}

float peakWorld(vec3 cell) {
    // A taut lattice converges into a double ascending braid, held above a
    // dark void by thin tension cables. The silhouette reads as an instrument.
    vec2 p=cell.xy;
    float segment=floor((p.x+8.)/36.);
    vec2 hub=vec2((segment+.5)*36.-8.,24.+6.*sin(segment*1.1));
    float z=cell.z;
    vec2 q=p-hub;
    float phase=z*.27+segment*1.47+motionClock*.22;
    vec2 swing=vec2(cos(phase),sin(phase))*(3.+z*.23);
    float tips=min(length(q-swing),length(q+swing));
    if(z>4.&&z<29.&&tips<1.46)return mod(z,5.)<1.?9.:11.;
    float along=dot(q,normalize(swing));
    float rail=abs(dot(q,normalize(vec2(-swing.y,swing.x))));
    if(z>5.&&z<26.&&mod(z,4.)==1.&&rail<.87&&abs(along)<length(swing))return 7.;
    float s=abs(q.y-(q.x*.31+sin(segment)*3.));
    if(s<.9&&abs(q.x)<18.&&abs(z-6.)<.8)return 3.;
    if(abs(q.y)>13.&&abs(q.y)<16.&&z>2.&&z<23.&&abs(q.x)<1.5)return 1.;
    return 0.;
}

float puppetMillWorld(vec3 cell) {
    // A row of textile mills follows a bent hillside. Waterwheels share a
    // shaft through the walls and cast moving stepped shadows over the millrace.
    vec2 p=cell.xy;
    float race=channelAt(p.x);
    float y=p.y-race;
    float land=2.+floor(3.2*smoothstep(4.,12.,abs(y)))+floor(1.5*max(0.,sin(p.x*.09+p.y*.02)));
    if(cell.z<land){
        if(abs(y)<3.)return 6.;
        return cell.z==land-1.?10.:8.;
    }
    float lot=floor((p.x+2.)/25.);
    float x=mod(p.x+2.,25.)-12.;
    float house=y-8.-2.*seed(vec2(lot,5.),169.);
    float eave=12.+floor(2.*seed(vec2(lot,2.),170.));
    float shingle=eave+max(0.,5.-abs(house)*.9);
    if(abs(x)<7.&&abs(house)<5.3&&cell.z<shingle){
        if(cell.z>shingle-1.7)return 2.;
        if(abs(house+4.)<1.1&&mod(x+7.,4.)==1.&&mod(cell.z,4.)==2.)return 9.;
        return 8.;
    }
    float wheelY=abs(y-3.2);
    float wheelZ=cell.z-8.;
    float r=length(vec2(x,wheelZ));
    float a=atan(wheelZ,x+1.e-4)-.52*motionClock;
    if(wheelY<1.2&&r<6.6&&(r>5.2||abs(sin(a*4.))<.16))return r>5.7?12.:3.;
    if(abs(x)<1.1&&abs(wheelZ)<1.&&abs(y-5.)<4.)return 3.;
    return 0.;
}

float circuitWorld(vec3 cell) {
    if(sceneIndex<8.5)return duneFreightWorld(cell);
    if(sceneIndex<9.5)return hyperdriveWorld(cell);
    if(sceneIndex<10.5)return sporeFleetWorld(cell);
    if(sceneIndex<11.5)return asteroidFoundryWorld(cell);
    if(sceneIndex<12.5)return clockworkEclipseWorld(cell);
    if(sceneIndex<13.5)return lavaBalletWorld(cell);
    if(sceneIndex<14.5)return peakWorld(cell);
    return puppetMillWorld(cell);
}
