/*{
  "ISFVSN":"2.0",
  "DESCRIPTION":"Eight original first-person lantern expeditions. Grid walls, projected floors, room fittings, guardians and the hand-held projector are drawn on a 320 by 180 art grid.",
  "CREDIT":"Night Orchard. Original level design, pixel materials and characters for bossi3dj.",
  "CATEGORIES":["Generator"],
  "INPUTS":[
    {"NAME":"vignette","TYPE":"float","MIN":0,"MAX":7,"DEFAULT":0},
    {"NAME":"motionClock","TYPE":"float","MIN":0,"MAX":1000000,"DEFAULT":12},
    {"NAME":"opposite","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"cameraZoom","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"cameraX","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"cameraY","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"bodyHue","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"accentHue","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"detail","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.58},
    {"NAME":"shape","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"bass","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"kick","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"snare","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"hats","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"energy","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"width","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"fireAge","TYPE":"float","MIN":0,"MAX":4,"DEFAULT":4},
    {"NAME":"shotClock","TYPE":"float","MIN":0,"MAX":1000000,"DEFAULT":11.5},
    {"NAME":"burst","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"flare","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.35},
    {"NAME":"fracture","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"texels","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"worldSeed","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.33}
  ]
}*/
const float TAU=6.2831853;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float hash(vec2 p){
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1197,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float materialNoise(vec2 p){
    vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
               mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
}
float box2(vec2 p,vec2 e){return max(abs(p.x)-e.x,abs(p.y)-e.y);}
float bar(vec2 p,vec2 a,vec2 b){
    vec2 d=b-a; return length(p-a-d*clamp(dot(p-a,d)/max(dot(d,d),.0001),0.,1.));
}
float ink(float d,float r){return 1.-step(r,d);}
float strip(float x,float pitch,float radius){return ink(abs(mod(x+pitch*.5,pitch)-pitch*.5),radius);}
vec3 hue(vec3 c,float v){
    vec3 axis=vec3(.57735);
    return max(vec3(0.),axis*dot(axis,c)*(1.-cos(TAU*v))+c*cos(TAU*v)+cross(axis,c)*sin(TAU*v));
}
struct Paint {vec3 dark;vec3 metal;vec3 edge;vec3 lamp;vec3 ember;};
Paint paints(float r,float o){
    Paint c;
    if(r<.5){c.dark=vec3(.028,.049,.083);c.metal=vec3(.32,.39,.43);c.edge=vec3(.66,.75,.70);c.lamp=vec3(.98,.55,.17);c.ember=vec3(.29,.84,1.);}
    else if(r<1.5){c.dark=vec3(.09,.10,.23);c.metal=vec3(.54,.45,.60);c.edge=vec3(.90,.73,.57);c.lamp=vec3(1.,.64,.36);c.ember=vec3(.52,.86,1.);}
    else if(r<2.5){c.dark=vec3(.026,.015,.085);c.metal=vec3(.30,.24,.47);c.edge=vec3(.58,.62,.85);c.lamp=vec3(.91,.43,.91);c.ember=vec3(.53,.88,1.);}
    else if(r<3.5){c.dark=vec3(.008,.081,.116);c.metal=vec3(.17,.43,.43);c.edge=vec3(.62,.77,.55);c.lamp=vec3(.32,1.,.74);c.ember=vec3(.98,.48,.36);}
    else if(r<4.5){c.dark=vec3(.118,.055,.045);c.metal=vec3(.63,.37,.105);c.edge=vec3(.99,.76,.37);c.lamp=vec3(1.,.75,.22);c.ember=vec3(.25,.95,.89);}
    else if(r<5.5){c.dark=vec3(.05,.045,.105);c.metal=vec3(.43,.33,.30);c.edge=vec3(.86,.70,.54);c.lamp=vec3(.48,.79,1.);c.ember=vec3(1.,.40,.23);}
    else if(r<6.5){c.dark=vec3(.063,.075,.083);c.metal=vec3(.40,.36,.29);c.edge=vec3(.72,.64,.45);c.lamp=vec3(1.,.54,.13);c.ember=vec3(.35,.79,.73);}
    else{c.dark=vec3(.084,.028,.054);c.metal=vec3(.46,.16,.18);c.edge=vec3(.81,.49,.34);c.lamp=vec3(1.,.76,.36);c.ember=vec3(.63,.74,1.);}
    float polar=smoothstep(0.,1.,o);
    vec3 old=c.lamp;c.lamp=mix(c.lamp,c.ember,polar);c.ember=mix(c.ember,old,polar);
    c.dark=hue(c.dark,bodyHue);c.metal=hue(c.metal,bodyHue);c.edge=hue(c.edge,bodyHue);
    c.lamp=hue(c.lamp,accentHue);c.ember=hue(c.ember,accentHue);
    return c;
}

// Every seven and a half seconds the path crosses a gallery threshold.
// The offset world-space galleries join the two trunks at every turn. The
// camera finishes the transversal before accelerating up the next trunk.
float lengthOfBay(float r){return 8.+mod(r,3.);}
// Grid arithmetic is local to a 64-bay neighbourhood of the lens. Its
// integer address is retained by entrances, floor anchors, lantern fittings
// and launch positions when the camera crosses the floating origin.
float originBay;
float bayKey(float n,float r,float salt){
    vec2 address=vec2(mod(n,257.),floor(n/257.))+vec2(7.73,12.91)*r+vec2(13.61,4.17)*salt;
    float seed=worldSeed*31.;
    address+=floor(seed)*vec2(3.93,7.67);
    return mix(hash(address),hash(address+vec2(3.93,7.67)),smoothstep(0.,1.,fract(seed)));
}
bool prologue(float n){return n>=-2. && n<=4.;}
float trunk(float n,float r){
    if(prologue(n)){
        float a=TAU*n/16.;
        return .5+floor(3.5*sin(a*3.+.63*r+worldSeed*2.)+2.2*cos(a*5.-.74*r));
    }
    // Neighbouring bays share a district's bearing; the smaller individual
    // offset makes its stair, crossover and approach different on each visit.
    float district=bayKey(floor(n/5.),r,3.);
    return .5+floor(8.4*(district-.5)+7.1*(bayKey(n,r,1.)-.5)+.5);
}
vec2 path(float progress,float r){
    float n=floor(progress),f=fract(progress),len=lengthOfBay(r);
    return vec2(mix(trunk(n,r),trunk(n+1.,r),smoothstep(.53,.98,f)),
                (n-originBay+smoothstep(0.,.79,f))*len+.5);
}
float course(float t,float r){return t/7.5+.12+.035*mod(r*3.,5.);}
vec2 heading(float a,float r){
    vec2 d=path(a+.081,r)-path(a-.036,r);
    return normalize(d+vec2(0.,.045));
}
float occupied(vec2 cell,float r,float o){
    float len=lengthOfBay(r);
    float localBay=floor((cell.y-.5)/len),n=localBay+originBay,y=cell.y-.5-localBay*len;
    float ctr=trunk(n,r),prev=trunk(n-1.,r),next=trunk(n+1.,r);
    float radius=1.54+.36*mod(r,3.)+.32*shape;
    float crossDepth=2.05+.33*mod(r,2.);
    if(abs(cell.x-ctr)<=radius)return 0.;
    if(y<=crossDepth && cell.x>=min(prev,ctr)-radius && cell.x<=max(prev,ctr)+radius)return 0.;
    if(y>=len-crossDepth && cell.x>=min(ctr,next)-radius && cell.x<=max(ctr,next)+radius)return 0.;
    // Secondary aisles have real recesses and isolated buttresses at their
    // corners. As the face opens, selected rooms gain a second side gallery.
    if(prologue(n)){
        float side=mod(n+r,2.)<1.?1.:-1.;
        float alcove=(cell.x-ctr)*side;
        if(abs(y-len*.5)<1.6+o && alcove>0. && alcove<3.4+o*1.9)return 0.;
        return 1.;
    }
    float wing=bayKey(n,r,4.),plan=bayKey(n,r,5.),cut=bayKey(n,r,6.);
    float side=wing<.5?-1.:1.;
    float outboard=(cell.x-ctr)*side;
    float door=len*(.32+.35*cut);
    float along=abs(y-door),depth=3.+floor(3.9*plan)+1.9*o;
    // Off the public path, a narrow doorway can open out into a wider room.
    // Some halls have a second doorway facing an isolated square pier.
    float mouth=.71+1.43*wing+.88*o;
    if(outboard>0. && outboard<depth && along<mouth+step(radius+1.1,outboard)*1.28)return 0.;
    if(plan>.48 && -outboard>0. && -outboard<2.75+2.35*cut && abs(y-(len-door))<.95+.75*o){
        if(plan<.80 || -outboard<radius+.5 || abs(y-(len-door))>.43)return 0.;
    }
    return 1.;
}
struct Face {float depth;vec2 cell;vec2 normal;};
Face castGrid(vec2 ro,vec2 ray,float r,float o){
    vec2 signRay=step(vec2(0.),ray)*2.-1.,delta=1./max(abs(ray),vec2(.0001));
    vec2 cell=floor(ro),next=(mix(ro-cell,cell+1.-ro,step(vec2(0.),ray)))*delta;
    Face hit;hit.depth=45.;hit.cell=cell;hit.normal=vec2(0.);
    for(int i=0;i<46;i++){
        float x=step(next.x,next.y);
        vec2 crossAxis=vec2(x,1.-x);
        float z=dot(next,crossAxis);
        cell+=crossAxis*signRay;next+=crossAxis*delta;
        if(z>45.)break;
        if(occupied(cell+.5,r,o)>.5){hit.depth=z;hit.cell=cell;hit.normal=-crossAxis*signRay;break;}
    }
    return hit;
}
float wallHeight(float r){
    if(r<.5)return 3.30;if(r<1.5)return 3.55;if(r<2.5)return 3.62;
    if(r<3.5)return 2.76;if(r<4.5)return 3.03;if(r<5.5)return 4.45;
    if(r<6.5)return 2.99;return 3.72;
}
float cellPitch(){return mix(18.,48.,texels);}
float rivet(vec2 p){vec2 q=abs(p-.5)-vec2(.405,.39);return ink(length(q),.038);}
float hexDistance(vec2 v){vec2 a=abs(v);return max(a.x*.8660254+a.y*.5,a.y);}
vec2 honey(vec2 p){
    vec2 size=vec2(1.73205,1.);
    vec2 a=mod(p,size)-.5*size,b=mod(p+.5*size,size)-.5*size;
    return dot(a,a)<dot(b,b)?a:b;
}
float irisShutter(vec2 p,float phase){
    float a=atan(p.y,p.x),r=length(p);
    return strip(a/TAU+.63*r+phase,1./8.,.011)*smoothstep(.08,.30,r);
}
float porthole(vec2 q){return max(abs(q.y),abs(q.x)*.77+abs(q.y)*.38);}

float masonryY(float localZ,float r){
    float len=lengthOfBay(r),localBay=floor((localZ-.5)/len),n=localBay+originBay;
    // The texture origin belongs to the masonry of this particular bay, so
    // the joints remain in their original place through every camera rebase.
    float anchor=prologue(n)?n:floor(119.*bayKey(n,r,8.))-57.;
    return (localZ-localBay*len)+anchor*len;
}
vec3 wall(vec2 at,float y,Face face,float r,float o,float t,Paint c){
    at.y=masonryY(at.y,r);
    float u=dot(at,vec2(-face.normal.y,face.normal.x)),height=wallHeight(r);
    float pitch=cellPitch();
    vec2 uv=(floor(vec2(u,y)*pitch)+.5)/pitch;
    float h=uv.y/height;
    vec2 tile=fract(uv*vec2(1.,.93)),section=floor(uv*vec2(1.,.93));
    vec2 seam=min(tile,1.-tile);
    float grit=hash(floor(uv*pitch)+r*19.),wear=materialNoise(uv*vec2(2.4,7.));
    vec3 col=c.metal*(.49+.17*wear+.12*hash(section)+.072*grit*detail);
    col*=.65+.35*step(.034,min(seam.x,seam.y));
    col+=c.edge*(.11*rivet(tile)+.071*strip(tile.y-.053,1.,.015));
    float beat=.70+.30*energy;
    float emit=0.;
    if(r<.5){
        // Punched steel panels, inset louvres and an alternating chevron band.
        vec2 box=abs(tile-.5);
        float plate=ink(max(box.x-.335,box.y-(.245+.063*snare)),0.);
        col=mix(col,c.dark*1.8,plate);
        col+=c.edge*plate*strip(tile.y+.11*tile.x,.118,.018)*.55;
        float race=ink(abs(h-.23),.064);
        col=mix(col,mix(c.dark,c.lamp,.72*step(.54,fract(uv.x*2.5+uv.y*2.8))),race);
        float ladder=strip(uv.x,2.,.095);
        col=mix(col,c.edge*(.41+.33*strip(uv.y,.21,.043)),ladder*(.35+.65*o));
        emit=strip(uv.x+.19,2.,.19)*ink(abs(h-(.77-.20*o)),.030+.018*o);
    }else if(r<1.5){
        // Ribbed spiral conduits alternate with windows cut into cloud towers.
        vec2 q=vec2(mod(uv.x,2.)-1.,(h-.60)*3.);
        float window=porthole(q/vec2(.72,.69));
        col=mix(col,c.edge*.80,ink(window,1.05));
        float cloud=materialNoise(vec2(uv.x*2.3-.12*t,uv.y*3.2))*.53+materialNoise(uv*5.)*.22;
        vec3 sky=mix(vec3(.38,.44,.65),vec3(.99,.66,.46),smoothstep(.28,.62,cloud+.23*(1.-h)));
        sky=mix(sky,vec3(.14,.20,.41)+c.lamp*cloud*.8,o);
        col=mix(col,hue(sky,bodyHue),ink(window,.92));
        col=mix(col,c.edge*.44,ink(window,.92)*strip(uv.x-.10,1.,.033));
        float k=mod(uv.y+.11*sin(uv.x*1.8),.42)/.42;
        float pipe=ink(k,.66)*step(h,.31+.10*o);
        col=mix(col,c.metal*(.27+1.27*sin(3.14159*sat(k/.66)))+c.edge*.18*strip(uv.x,.78,.045),pipe);
        emit=ink(window,.92)*o*ink(abs(q.x+.61*q.y+.18*sin(8.*q.y+t)),.034)*(.40+.60*hats);
    }else if(r<2.5){
        // Violet observatory prisms meet at a recessed, gravitationally lensed aperture.
        vec2 q=vec2(mod(uv.x,3.)-1.5,(h-.53)*3.08);
        float bands=abs(abs(q.x)*.82+q.y);
        col*=.55+.56*step(.48,fract(bands*1.65+q.x*.13));
        col+=c.edge*.37*strip(bands,1.10,.045);
        float d=length(q*vec2(.95,1.06));
        col=mix(col,c.dark*.68,ink(d,.69+.18*o));
        float rim=ink(abs(d-(.68+.18*o)),.057);
        float fold=ink(abs(abs(q.y+.23*sin(q.x*3.+.27*t))-.115/(.15+abs(q.x))),.044)*ink(d,.83);
        emit=rim*(.38+.38*step(-.2,q.y))+fold*(.68+.32*o);
        emit+=ink(d,.6)*step(.958,grit)*.67;
    }else if(r<3.5){
        // Thick brass pressure windows, a hatch wheel, and passing shoals.
        vec2 q=vec2(mod(uv.x,2.)-1.,(h-.55)*2.54);
        float d=length(q),port=ink(d,.74);
        col=mix(col,c.edge*(.60+.28*q.y+.13*grit),port);
        vec3 sea=vec3(.013,.16,.23)+c.lamp*(.10+.26*materialNoise(uv*2.1+vec2(.14*t,0.)));
        float kelp=abs(q.x+.23*sin(q.y*4.+.35*t)+.20*cos(q.y*6.-.42*t));
        sea*=1.-.61*ink(kelp,.048)*smoothstep(-.12,.5,-q.y);
        vec2 fish=vec2(mod(q.x+.13*t+q.y*.75,.45)-.225,mod(q.y,.23)-.115);
        sea+=c.edge*.45*ink(length(fish*vec2(1.,2.6)),.048);
        col=mix(col,sea,ink(d,.59));
        float wheel=max(ink(abs(d-.39),.051),irisShutter(q,.03*t+.12*bass)*ink(d,.41));
        col=mix(col,c.ember*(.57+.32*q.y),wheel*o);
        emit=ink(abs(d-.64),.022)*(.45+.55*hats)+strip(uv.x+.11,1.,.13)*ink(abs(h-.16),.025);
    }else if(r<4.5){
        // Each cell has a bevel, a resin interior and a suspended folded larva.
        vec2 q=honey(uv*vec2(1.37,1.29));
        float d=hexDistance(q);
        vec3 glass=mix(c.metal,vec3(.09,.47,.49),o);
        col=glass*(.31+.37*(q.y+.55)+.29*wear)+c.edge*.16*step(.23,q.x+q.y);
        col=mix(col,c.dark*1.1,step(.439,d));
        col+=c.lamp*(.61*ink(abs(d-.420),.035)+.31*ink(abs(d-.35),.021));
        vec2 egg=q-vec2(.035*sin(t*.71+section.y),0.);
        float body=length(egg*vec2(1.7,1.));
        col=mix(col,c.ember*(.45+.43*grit),ink(body,.207)*o);
        emit=ink(abs(body-.20),.025)*o+ink(abs(d-.372),.020)*(.42+.40*o);
    }else if(r<5.5){
        // Tapered pipe mouths beneath an ogival cusped arch.
        vec2 q=vec2(mod(uv.x,2.5)-1.25,h);
        float curve=.93-.24*abs(q.x)-.14*q.x*q.x;
        col=mix(col,c.dark*1.15,step(h,curve-.04));
        float cx=mod(uv.x,.34)/.34;
        float head=.38+.28*(1.-abs(q.x)/1.25)+.09*o*sin(9.*uv.x);
        if(h<head){
            float barrel=sin(3.14159*cx);
            col=c.metal*(.30+1.29*barrel*barrel)+c.edge*.28*strip(cx-.29,1.,.08);
            col*=1.-.79*ink(abs(h-(head-.042-.044*abs(cx-.5))),.023);
        }
        emit=ink(abs(h-curve),.018)+ink(abs(h-curve+.059),.009)*.70;
        emit+=o*ink(abs(q.x-.19*sin(h*20.+t*1.1)-.16*sin(h*8.)),.036)*step(head,h)*step(h,curve);
    }else if(r<6.5){
        // The quarry is split into chipped bedrock and an iron water gate.
        float joint=uv.y+.08*sin(uv.x*3.)+.08*materialNoise(uv*3.);
        float strata=fract(joint*2.7);
        col=c.metal*(.50+.34*materialNoise(uv*4.)+.26*strata+.12*grit);
        col*=1.-.54*ink(strata,.092+.035*wear);
        vec2 q=vec2(mod(uv.x,3.)-1.5,h-.49);
        float gate=ink(max(abs(q.x)-(.46+.47*o),abs(q.y)-.36),0.);
        float teeth=strip(q.x+.07*uv.y,.23,.055);
        col=mix(col,mix(c.dark,c.edge*(.39+.24*grit),teeth),gate);
        float water=gate*ink(abs(q.y+.19+.11*sin(.8*t-uv.x*3.)),.057+.085*o);
        col=mix(col,c.ember*(.61+.32*strip(uv.y,.22,.035)),water);
        emit=ink(abs(h-.86),.037)*strip(uv.x,3.,.26);
    }else{
        // Velvet theatre legs part to reveal a blue painted cyclorama and brass fly lines.
        vec2 q=vec2(mod(uv.x,3.)-1.5,h);
        float spread=.35+.75*o+.44*sq(1.-h);
        float cut=abs(q.x)-spread;
        float fold=.5+.5*cos(16.*q.x+3.5*h*h+1.2*sin(q.x*4.-h*2.));
        col=c.metal*(.32+1.03*fold*fold)+c.edge*.11*pow(fold,8.);
        if(cut<0.){
            col=c.dark+vec3(.09,.085,.19)*(.54+.48*h)+c.ember*.23*ink(length(vec2(q.x+.12,(h-.65)*2.6)),.23);
            col*=.55+.45*step(.11+.13*abs(sin(q.x*4.+.7)),h);
            col+=c.edge*.54*strip(q.x-.35,.52,.019);
        }
        emit=ink(abs(cut),.036)*(.53+.43*h)+strip(uv.x,.37,.060)*ink(abs(h-.90),.032);
    }
    float foot=ink(h,.105),cornice=step(.948,h);
    col=mix(col,c.dark*1.28+c.metal*.23,foot*.81+cornice*.73);
    col+=c.edge*.32*(ink(abs(h-.111),.009)+ink(abs(h-.94),.009));
    float aspect=.68+.23*max(0.,dot(face.normal,vec2(-.74,.67)))+.09*wear;
    col*=aspect*(.73+.27*smoothstep(0.,.24,h));
    float shoulder=.5+.5*dot(face.normal,vec2(.83,-.55));
    float stereo=1.+(width-.5)*(shoulder-.5)*.94;
    // Only each third fitting discharges; the rest of the building holds
    // its exposure while the low band throws light across the jamb below it.
    float contact=strip(uv.x-.32,3.,.24)*exp(-5.4*abs(h-.74+.13*bass));
    return col+c.lamp*stereo*(emit*beat*(.75+.25*hats)+contact*(.47*bass+.30*kick));
}

vec3 planes(vec2 w,bool top,float r,float o,float t,Paint c){
    float pitch=cellPitch();
    float n=originBay+floor((w.y-.5)/lengthOfBay(r));
    w.y=masonryY(w.y,r);
    vec2 uv=(floor(w*pitch)+.5)/pitch,unit=fract(uv),edge=min(unit,1.-unit);
    float seam=ink(min(edge.x,edge.y),.037),grain=hash(floor(uv*pitch));
    float x=uv.x-trunk(n,r);
    float rail=ink(abs(abs(x)-1.18),.068);
    vec3 col=c.metal*(.37+.12*hash(floor(uv))+.09*grain*detail);
    float light=0.;
    if(top){
        col*=.61;
        if(r<2.5){
            float aperture=step(.24,unit.y)*step(abs(x),1.32+.44*o);
            vec3 overhead=c.dark*.51;
            if(r<.5){
                overhead+=c.edge*step(.982,hash(floor(uv*13.)))*.74;
                overhead+=c.metal*.24*strip(uv.x+.72*uv.y,3.2,.12);
            }else if(r<1.5){
                overhead=mix(vec3(.22,.29,.48),vec3(.76,.54,.46),materialNoise(uv*.8+vec2(.09*t,0.)));
                overhead=mix(overhead,overhead*vec3(.49,.60,.86),o);
            }else{
                float lens=length(vec2(x,mod(uv.y,5.)-2.5)*vec2(1.,.71));
                overhead+=c.lamp*.59*ink(abs(lens-(1.05+.16*o)),.077)+c.edge*.80*step(.982,grain);
            }
            col=mix(col,overhead,aperture);
            col+=c.edge*.22*ink(abs(unit.y-.20),.034);
        }else if(r<3.5){
            col+=c.lamp*.45*ink(abs(sin(uv.y*2.05+.29*t)+sin(uv.x*2.31-.30*t)),.14)*(.44+.56*o);
            col*=.43+.57*step(.14,unit.y);
        }else if(r<4.5){
            float d=hexDistance(honey(uv*.95));
            col+=c.lamp*(.48*ink(abs(d-.43),.053)+.13*ink(d,.2)*o);
        }else if(r<5.5){
            float groin=min(abs(mod(uv.y+x+1.5,3.)-1.5),abs(mod(uv.y-x+1.5,3.)-1.5));
            col=c.dark+c.edge*.49*ink(groin,.09)+c.lamp*.49*ink(abs(x),.040);
        }else if(r<6.5){
            col+=c.metal*.40*ink(unit.y,.18)+c.lamp*.54*ink(unit.y,.09)*rail;
        }else{
            col=c.dark*.65+c.edge*.41*(strip(uv.y,2.,.085)+.40*strip(uv.x,.8,.039));
            light=strip(uv.y-.42,2.,.11)*rail;
        }
    }else{
        if(r<.5){
            vec2 mesh=abs(unit-.5);
            col*=.25+.75*step(.31,max(mesh.x,mesh.y));
            col+=c.edge*.25*strip(uv.x+uv.y,.19,.044)*ink(max(mesh.x,mesh.y),.32);
            light=rail*(.33+.58*step(.58,unit.y));
        }else if(r<1.5){
            float medallion=length(vec2(x,mod(uv.y,4.)-2.));
            col+=c.edge*(.22*ink(abs(medallion-1.03),.047)+.20*rail);
            col*=1.-.36*seam;
        }else if(r<2.5){
            float bent=uv.x+uv.y*.23+.39*sin(uv.y*.83);
            col=c.dark*1.22+c.metal*(.27+.23*step(.5,fract(bent*.53))+.13*grain);
            light=strip(bent,2.3,.035)+.47*strip(uv.y-.37*uv.x,3.6,.039);
        }else if(r<3.5){
            float sand=materialNoise(uv*2.4);
            col=c.dark*.70+c.metal*(.27+.45*sand+.10*grain);
            col+=c.lamp*.36*ink(abs(sin(uv.x*3.15+.32*t)+sin(uv.y*2.41-.24*t+.73*sand)),.15);
            light=.50*rail*step(.71,unit.y);
        }else if(r<4.5){
            float d=hexDistance(honey(uv*1.08));
            col=mix(c.metal, c.lamp*.61,o)*(.32+.17*grain+.29*step(.38,d));
            light=.48*ink(abs(d-.42),.028);
        }else if(r<5.5){
            float aisle=ink(abs(x),.83);
            col=mix(col,c.dark+c.metal*.27,aisle);
            col+=c.edge*.31*strip(uv.y,1.6,.038)*aisle;
            light=.54*rail+strip(uv.y,3.2,.055)*ink(abs(abs(x)-.66),.099);
        }else if(r<6.5){
            float sluice=ink(abs(x),.68+.44*o);
            vec3 runoff=c.ember*(.20+.22*materialNoise(uv*vec2(4.,1.)-vec2(0.,.46*t)));
            runoff+=c.edge*.43*strip(uv.y+.23*sin(uv.x*6.+t*.2),1.76,.048);
            col=mix(col*(.63+.55*materialNoise(uv*4.)),runoff,sluice);
            light=.36*rail*step(.56,unit.y);
        }else{
            float plank=fract(uv.x*2.5+.5);
            col=c.metal*vec3(1.,1.22,.82)*(.39+.29*materialNoise(uv*vec2(7.,.85))+.11*grain);
            col*=.35+.65*step(.064,plank);
            light=rail*strip(uv.y,.55,.065)*(.58+.35*o);
        }
    }
    return col*(1.-.21*seam)+c.lamp*light*(.63+.37*energy);
}

float sizeOf(float r){return r<.5?1.44:(r<1.5?1.23:(r<2.5?1.57:(r<3.5?1.43:(r<4.5?1.22:(r<5.5?1.81:(r<6.5?1.34:1.69))))));}
vec2 resident(float mark,float r,float t){
    float a=mark*.5+.215;
    vec2 d=heading(a,r),side=vec2(d.y,-d.x);
    float shoulder=.42*sin(mark*4.08+r)+.16*sin(.71*t+mark);
    return path(a,r)+side*shoulder;
}
// Each character is drawn in a small, independent grid tied to its feet.
// Limbs deform inside that grid before the silhouette and its edge are inked.
vec4 guardian(vec2 local,float r,float o,float t,float mark,float hurt,Paint c){
    float res=30.+floor(10.*texels);
    vec2 p=(floor(local*res)+.5)/res;
    if(abs(p.x)>.91 || p.y<-.02 || p.y>1.47)return vec4(0.);
    float bob=sin(2.7*t+mark);
    p.y+=.083*kick*smoothstep(.08,.70,p.y);
    p.x-=.074*snare*smoothstep(.23,.78,p.y)*cos(mark+2.);
    p.x-=(.17+.07*o)*hurt*smoothstep(.05,.85,p.y);
    p.y+=hurt*.13*smoothstep(.1,.9,p.y);
    float skin=2.,metal=2.,gem=2.,line=2.,strut=2.,gloss=0.;
    vec2 q;
    if(r<.5){
        q=p-vec2(0.,.15);
        skin=max(abs(q.x)-.44,abs(q.y)-.125+.15*max(abs(q.x)-.31,0.));
        metal=box2(p-vec2(0.,.38),vec2(.30,.17));
        vec2 a=p-vec2(.05*sin(.72*t)+hurt*.12,.67);
        metal=min(metal,max(abs(a.x)-.28,abs(a.y)-.20+.37*abs(a.x)));
        strut=min(bar(p,vec2(-.24,.55),vec2(-.46,.37+.10*o)),bar(p,vec2(.22,.54),vec2(.50,.59+.13*o)))-.066;
        gem=box2(a-vec2(.024,.043),vec2(.18,.045));
        line=max(abs(q.y)-.056,abs(fract((q.x+.05)*9.)-.5)-.19);
    }else if(r<1.5){
        q=p-vec2(0.,.53+.05*bob);
        skin=length(q*vec2(1.,.86))-.24;
        vec2 arm=vec2(abs(q.x),q.y);
        strut=bar(arm,vec2(.14,.06),vec2(.48,.21+.12*o))-.044;
        vec2 vane=arm-vec2(.50,.24+.12*o);
        metal=min(length(vane*vec2(.61,2.7))-.16,box2(q+vec2(0.,.27),vec2(.105,.075)));
        gem=length((q-vec2(.006,.03))*vec2(1.,1.32))-.115;
        line=abs(length(q)-.184)-.022;
    }else if(r<2.5){
        q=p-vec2(0.,.57+.07*bob);
        float rad=length(q);
        skin=rad-.20;
        metal=abs(length(vec2(q.x+.28*q.y,q.y*1.60))-(.38+.07*o))-.039;
        strut=abs(length(vec2(q.x*1.61,q.y-.36*q.x))-.41)-.032;
        gem=abs(rad-.17)-.040;
        line=abs(q.y+.13*q.x)-.03;
    }else if(r<3.5){
        q=p-vec2(.04*bob,.63+.04*bob);
        skin=max(length(q*vec2(.92,1.05))-.31,-q.y-.14-.46*abs(q.x));
        float curls=abs(q.x+.038*sin(22.*q.y+t*2.7));
        strut=max(abs(mod(curls+.044,.134)-.067)-.029,max(-q.y-.57+1.22*curls,q.y+.103));
        float shell=length(q-vec2(.015,.014));
        metal=max(abs(shell+(.053*atan(q.y,q.x))-.19)-.037,skin-.015);
        gem=min(length(q-vec2(.135,.01))-.058,length(q-vec2(-.105,-.01))-.042);
        line=abs(q.y-.18-.24*q.x)-.028;
    }else if(r<4.5){
        q=p-vec2(0.,.56+.054*bob);
        skin=hexDistance(q*vec2(1.60,.88))-.245;
        vec2 wing=vec2(abs(q.x)-.23,q.y-.105-.18*o);
        wing.y-=.50*wing.x+.034*bob;
        metal=max(abs(wing.x)-.25,abs(wing.y)-(.104-.22*abs(wing.x)));
        strut=min(bar(abs(q),vec2(.09,.04),vec2(.32,.25)),bar(q,vec2(0.,-.16),vec2(.04,-.39)))-.025;
        gem=hexDistance(q-vec2(0.,.051))-.103;
        line=abs(q.y+.094)-.032;
    }else if(r<5.5){
        q=p-vec2(0.,.64);
        skin=max(abs(q.x)-(.245-.11*q.y),abs(q.y)-.37);
        metal=abs(length(q-vec2(0.,.245))-.186)-.055;
        vec2 arm=vec2(abs(q.x),q.y);
        strut=min(bar(arm,vec2(.15,-.12),vec2(.35,.19+.14*o)),
                  bar(arm,vec2(.35,.19+.14*o),vec2(.35,.56+.14*o)))-.053;
        metal=min(metal,min(box2(arm-vec2(.11,-.39),vec2(.071,.16)),box2(arm-vec2(.35,.36+.14*o),vec2(.09,.04))));
        gem=box2(q-vec2(0.,.25),vec2(.094,.058));
        line=abs(mod(q.x+.06,.097)-.048)-.014;
    }else if(r<6.5){
        q=p-vec2(0.,.45);
        skin=max(abs(q.x)-.27,abs(q.y)-.21+.20*abs(q.x));
        metal=min(box2(vec2(abs(q.x)-.15,q.y+.28),vec2(.10,.16)),length((q-vec2(-.018,.277))*vec2(.93,1.10))-.182);
        vec2 tool=q-vec2(.24,.00+.09*o);
        strut=min(max(max(-tool.x,tool.x-.38),abs(tool.y+.30*tool.x)-(.12-.27*tool.x)),
                  bar(q,vec2(-.21,.10),vec2(-.40,-.09))-.084);
        gem=length(q-vec2(-.011,.34))-.063;
        line=abs(mod(tool.x*7.6+tool.y*3.,1.)-.5)-.16;
    }else{
        q=p-vec2(0.,.61+.025*bob);
        float lean=.17+.19*sin(t*1.42+mark)+.32*o;
        skin=max(abs(q.x)-(.14-.11*q.y),abs(q.y)-.21);
        metal=length((q-vec2(.026,.315))*vec2(1.01,.90))-.141;
        vec2 arm=vec2(abs(q.x),q.y);
        strut=min(bar(arm,vec2(.105,.115),vec2(.34,.01+lean)),bar(arm,vec2(.34,.01+lean),vec2(.45,.23+lean)))-.036;
        strut=min(strut,min(bar(arm,vec2(.055,-.13),vec2(.18,-.36)),bar(arm,vec2(.18,-.36),vec2(.12+.10*o,-.545)))-.036);
        float thread=bar(arm,vec2(.45,.23+lean),vec2(.43,.84))-.012;
        strut=min(strut,thread);
        gem=min(length(q-vec2(.077,.340)),length(q-vec2(-.044,.340)))-.031;
        line=abs(q.x)-.037;
    }
    float edge=min(min(skin,metal),strut);
    if(edge>.028)return vec4(0.);
    float scratch=hash(floor(p*res)+mark);
    vec3 paint=c.dark*.56;
    if(strut<.004)paint=c.edge*(.47+.37*step(.41,scratch));
    if(skin<.005)paint=c.metal*(.53+.28*p.y+.35*step(p.x,-.053)+.13*scratch);
    if(metal<.005)paint=c.edge*(.49+.34*step(p.x,.02)+.22*p.y);
    if(edge<-.021 && line<0.)paint*=.46;
    if(edge<0. && edge>-.032 && p.x<.03)paint+=c.edge*.37;
    if(gem<0.)paint=c.lamp*(1.05+.53*hats+.24*o)+vec3(.16,.12,.08);
    paint=mix(paint,c.ember+vec3(.23),hurt*(.35+.48*step(.44,scratch)));
    return vec4(paint,1.);
}

vec3 camera(float a,float r,float t,out vec2 fwd,out vec2 side){
    fwd=heading(a,r);side=vec2(fwd.y,-fwd.x);
    vec2 location=path(a,r)+side*((cameraX-.5)*1.10+.035*sin(t*3.17));
    float eye=1.12+.60*(cameraY-.5)+.025*cos(t*6.34);
    return vec3(location,eye);
}
vec3 depthFog(vec3 c,float z,float r,Paint mat){
    float haze=1.-exp(-z*(r>2.5&&r<3.5?.063:.043));
    return mix(c,mat.dark*.73+mat.lamp*.047,haze);
}
void bolt(inout vec3 image,float blockDepth,vec3 pos,float radius,vec3 light,float strength,
          vec3 eye,vec2 fwd,vec2 side,vec2 ray,float slope){
    vec2 d=pos.xy-eye.xy;float z=dot(d,fwd);
    if(z<.21 || z>blockDepth+.018 || strength<=0.)return;
    vec2 gap=vec2(dot(eye.xy+ray*z-pos.xy,side),eye.z+slope*z-pos.z);
    float dist=length(gap)/radius;
    if(dist<3.15){
        // A small amber core is surrounded by one or two softer pixel bands.
        image+=light*strength*(.19*exp(-1.01*dist*dist)+.72*ink(dist,.88)+.66*ink(dist,.41));
    }
}
vec3 handheld(vec3 background,vec2 centered,float t,float shot,Paint c){
    // Steel ribs run the length of the portable lantern. The eye looks past
    // its offset barrel, with the wrist and two fingers under the rear yoke.
    vec2 p=centered-vec2(.215+.012*sin(t*3.17),-.395+.008*cos(t*6.34)-.064*shot);
    float grow=1.0+.20*shot;p/=grow;
    vec2 b=p-vec2(.001,.009);
    b.x+=.365*b.y;
    float grip=max(abs(b.x-.056)-(.070+.08*b.y),abs(b.y+.125)-.145);
    float cuff=max(abs(b.x-.124)-.084,abs(b.y+.172)-.116);
    float hull=max(abs(b.x)-(.088-.275*b.y),max(b.y-.093,-b.y-.110));
    float lens=length((p-vec2(-.037,.105))*vec2(.88,1.74));
    float band=abs(lens-.044)-.012;
    float outer=min(min(cuff,grip),min(hull,band));
    if(outer>.007)return background;
    vec3 outColor=c.dark*.39;
    if(cuff<0.)outColor=c.metal*(.37+.42*step(b.x,.14))+
                             c.edge*.38*ink(abs(b.y+.135+.48*b.x),.012);
    if(grip<0.){
        outColor=mix(c.metal,vec3(.67,.39,.22),.49)*(.49+.42*step(.33,fract(b.y*25.+b.x*4.)));
        outColor+=c.edge*.22*step(b.x,.032);
    }
    if(hull<0.){
        float facet=step(-.037,b.x-.19*b.y)+step(.039,b.x-.19*b.y);
        outColor=c.metal*(1.04-.29*facet)+c.edge*.25*strip(b.x-.16*b.y,.073,.005);
        float rail=ink(abs(abs(b.x)-.041+.12*b.y),.007);
        outColor+=c.ember*.46*rail*step(-.06,b.y);
        float meter=ink(box2(b-vec2(-.003,-.039),vec2(.022,.037)),0.);
        outColor=mix(outColor,c.dark+c.lamp*.92*strip(b.y+.016,.017,.005),meter);
    }
    if(band<0.)outColor=c.edge*(.86+.32*step(p.y,.111));
    if(lens<.041)outColor=c.dark+c.lamp*(.23+.32*kick+1.0*shot);
    return outColor;
}

void main(){
    float r=clamp(floor(vignette+.5),0.,7.);
    float o=smoothstep(0.,1.,opposite);
    // Quantize the primary ray itself. The same pixel grid is used for the
    // hand, surface shading, geometry silhouettes and all projected effects.
    vec2 pixel=floor(gl_FragCoord.xy/RENDERSIZE*vec2(320.,180.))+.5;
    float aspect=RENDERSIZE.x/RENDERSIZE.y;
    vec2 screen=(pixel/vec2(320.,180.)-.5)*vec2(aspect,1.);
    float t=motionClock;
    float a=course(t,r),height=wallHeight(r);
    originBay=floor(a/64.)*64.;
    vec2 fwd,side;
    vec3 eye=camera(a,r,t,fwd,side);
    float focal=mix(.58,1.28,cameraZoom);
    vec2 ray=fwd+side*screen.x/focal;
    float slope=(screen.y+.056*(cameraY-.5)+.006*sin(.63*t))/focal;
    Paint c=paints(r,o);
    Face face=castGrid(eye.xy,ray,r,o);
    float zPlane=slope>.0001?(height-eye.z)/slope:(slope<-.0001?-eye.z/slope:160.);
    float terrain=min(face.depth,zPlane);
    vec2 hit=eye.xy+terrain*ray;
    float elevation=eye.z+terrain*slope;
    bool plane=zPlane<face.depth;
    bool floorVisible=plane && slope<0.;
    vec3 col;
    if(plane)col=planes(hit,!floorVisible,r,o,t,c);
    else col=wall(hit,elevation,face,r,o,t,c);
    // Lamps hang from physical crossbeams, so their pools continue over
    // returns and the floor under the occupants, and decay in the side aisles.
    float fixtures=mod(masonryY(hit.y,r)+1.22,3.7)-1.85;
    float fall=exp(-1.54*abs(fixtures))*(.45+.55*sat(elevation/height));
    col*=.85+.28*fall;
    col=depthFog(col,terrain,r,c);

    // Aim and launch positions are reconstructed at the instant of a cue.
    // The projectile keeps its world path when the audience rounds a corner.
    float age=clamp(fireAge,0.,4.);
    float fired=1.-step(2.0,age);
    float launchTime=shotClock;
    float launchA=course(launchTime,r);
    vec2 launchForward,launchSide;
    vec3 origin=camera(launchA,r,launchTime,launchForward,launchSide);
    vec3 source=vec3(origin.xy+launchForward*.29+launchSide*.12,origin.z-.15);
    float targetMark=-10000.;
    vec3 target=vec3(source.xy+launchForward*9.,source.z+.07);
    float impactAt=1.;
    if(fired>.5){
        float best=100.;
        for(int j=0;j<5;j++){
            float m=floor(launchA*2.)+float(j);
            vec2 person=resident(m,r,launchTime);
            vec2 gap=person-source.xy;
            float forward=dot(gap,launchForward);
            float off=abs(dot(gap,launchSide));
            if(forward>1.05 && forward<10.5 && off<.42+forward*.54 && forward+1.8*off<best){
                best=forward+1.8*off;targetMark=m;target=vec3(person,sizeOf(r)*.57);
            }
        }
        vec2 displacement=target.xy-source.xy;
        float range=max(length(displacement),.01);
        Face block=castGrid(source.xy,displacement/range,r,o);
        if(block.depth<range-.08){
            target=mix(source,target,max(.015,block.depth-.09)/range);targetMark=-10000.;
        }
        impactAt=clamp(length(target-source)/10.,.14,1.4);
    }
    float elapsed=age-impactAt;
    float shock=fired*step(0.,elapsed)*exp(-max(elapsed,0.)*5.8);
    float opaque=terrain;
    // Far sprites composite first. Object depth tests also handle slots that
    // double back through a transverse gallery.
    for(int j=0;j<6;j++){
        float m=floor(a*2.)+4.-float(j);
        vec2 person=resident(m,r,t),gap=person-eye.xy;
        float z=dot(fwd,gap),size=sizeOf(r)*(1.+.08*(shape-.5));
        if(floorVisible){
            vec2 g=hit-person;
            float penumbra=exp(-dot(g,g)*5./(size*size));
            col*=1.-.38*penumbra;
        }
        // Keep a passerby from filling the full raster as the lens crosses
        // its camera-facing plane. It fades before reaching the near plane.
        float clearance=smoothstep(size*focal*1.08,size*focal*1.95,z);
        if(clearance>0. && z<opaque){
            float u=dot(eye.xy+ray*z-person,side);
            float v=eye.z+slope*z;
            float hurt=shock*(1.-step(.25,abs(m-targetMark)));
            vec4 sprite=guardian(vec2(u,v)/size,r,o,t,m,hurt,c);
            if(sprite.a>.5){
                col=mix(col,depthFog(sprite.rgb,z,r,c),clearance);
                if(clearance>.65)opaque=z;
            }
        }
    }
    // Incoming lantern seeds originate at their owner's lens. The trace
    // stops each shot at the first obstructing wall in that lane.
    for(int j=0;j<3;j++){
        float m=floor(a*2.)+float(j);
        float period=4.85+.22*mod(m,4.);
        float cycle=mod(t+.72*m+1.49*r,period);
        if(cycle<2.3){
            vec2 person=resident(m,r,t-cycle);
            vec2 tangent=heading(m*.5+.215,r);
            vec2 toward=normalize(-tangent+vec2(.085*sin(m),0.));
            float run=cycle*(2.05+.53*o);
            Face stop=castGrid(person,toward,r,o);
            if(run<stop.depth-.09){
                vec3 pos=vec3(person+toward*run,sizeOf(r)*.60+.09*sin(cycle*4.));
                bolt(col,opaque,pos,.061+.020*o,c.ember,.97,eye,fwd,side,ray,slope);
            }
        }
    }
    if(fired>.5){
        float travel=sat(age/impactAt);
        if(travel<1.){
            vec3 pos=mix(source,target,travel);
            vec3 trail=mix(source,target,max(0.,travel-.085));
            bolt(col,opaque,trail,.076,c.lamp,.75,eye,fwd,side,ray,slope);
            bolt(col,opaque,pos,.095+.045*burst,c.lamp,1.42,eye,fwd,side,ray,slope);
        }
        if(shock>.018){
            vec3 hub=target;hub.xy-=launchForward*.16;
            bolt(col,opaque,hub,(.13+.37*fracture)*(.75+.48*shock),c.ember,shock*(.80+.63*burst),eye,fwd,side,ray,slope);
            for(int j=0;j<8;j++){
                float k=float(j),angle=k*2.39996+.34*r+worldSeed*TAU;
                float d=(.48+.95*fracture)*elapsed*(.65+.31*sin(k*1.52));
                vec3 pos=hub+vec3(launchSide*(d*cos(angle)),d*sin(angle)-.50*elapsed*elapsed);
                bolt(col,opaque,pos,.041+.027*burst,c.lamp,shock,eye,fwd,side,ray,slope);
            }
        }
    }
    float flash=fired*exp(-age*12.);
    col=handheld(col,screen,t,flash,c);
    vec2 muzzle=screen-vec2(.178+.012*sin(t*3.17),-.282+.008*cos(t*6.34)-.064*flash);
    float distanceToMuzzle=length(muzzle);
    float petal=.5+.5*cos(5.*atan(muzzle.y,muzzle.x)+.44);
    float corona=exp(-distanceToMuzzle/(.026+.032*flare));
    col+=c.lamp*flash*(.45+.95*flare)*(corona+.69*ink(distanceToMuzzle,(.023+.037*petal)*(.71+.79*flare)));
    // A quiet ordered dither keeps gradients in palette steps at a held cue.
    float ordered=mod(pixel.x-.5,2.)*.50+mod(pixel.y-.5,2.)*.25;
    float grades=30.+floor(9.*detail);
    col=floor(clamp(col,0.,1.)*grades+.24+.47*ordered)/grades;
    gl_FragColor=vec4(col,1.);
}
