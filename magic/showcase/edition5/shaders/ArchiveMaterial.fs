/*{
 "ISFVSN": "2.0",
 "CATEGORIES": [
  "Mixer"
 ],
 "CREDIT": "Original Night Orchard material compositor. Partner images and their credits are supplied by the corresponding archive generators.",
 "DESCRIPTION": "Route-registered atmosphere, combustion, discharge, membrane circuitry, hyphal transport and ring ice. The end stops reproduce the two inputs exactly.",
 "INPUTS": [
  {
   "NAME": "sceneImage",
   "TYPE": "image"
  },
  {
   "NAME": "archiveImage",
   "TYPE": "image"
  },
  {
   "NAME": "archiveMix",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "archiveBias",
   "TYPE": "float",
   "MIN": -1,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "routeMaterial",
   "TYPE": "float",
   "MIN": 1,
   "MAX": 6,
   "DEFAULT": 1
  },
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1000000.0,
   "DEFAULT": 0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "structure",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "shape",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "bass",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "kick",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "snare",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "width",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "lensZoom",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "lensX",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "lensY",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "lensRoll",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  }
 ],
 "IMPORTED": {
  "organismMap": {
   "PATH": "MyceliumHyphae.png"
  }
 }
}*/

const float PI=3.14159265;
float sq(float x){return x*x;}
float sat(float x){return clamp(x,0.,1.);}
float luma(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
mat2 spin(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+31.32);return fract((q.x+q.y)*q.z);}
float grain(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float rect(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float ink(float d){float a=max(.72/RENDERSIZE.y,.62*fwidth(d));return 1.-smoothstep(-a,a,d);}
float seg(vec2 p,vec2 a,vec2 b){vec2 v=b-a;return length(p-a-v*clamp(dot(p-a,v)/max(.000001,dot(v,v)),0.,1.));}
vec2 ratio(){return vec2(RENDERSIZE.x/RENDERSIZE.y,1.);}
// Coordinate pair for magic/orchard_lens.py. Scene masks use source film units;
// registering a point from the archive's generator requires the inverse map.
vec2 sourceFilm(vec2 uv){
    return spin((lensRoll-.5)*6.283185307)*((uv-.5)*ratio())*exp2((.5-lensZoom)*2.4)
         +(vec2(lensX,lensY)-.5)*.84*ratio();
}
vec2 screenAt(vec2 film){
    vec2 centered=film-(vec2(lensX,lensY)-.5)*.84*ratio();
    return .5+spin(-((lensRoll-.5)*6.283185307))*centered*exp2((lensZoom-.5)*2.4)/ratio();
}
// Never stretch an unavailable pan crop into a band at the edge of the screen.
vec3 archiveAt(vec2 uv){
    vec2 halfTexel=.5/RENDERSIZE;
    return IMG_NORM_PIXEL(archiveImage,clamp(uv,halfTexel,1.-halfTexel)).rgb;
}
float inFrame(vec2 uv){
    vec2 edge=min(uv,1.-uv)*ratio();
    return smoothstep(-.002,.027,min(edge.x,edge.y));
}
struct Surface {vec3 color;float protect;};

float cityCover(vec2 q,float s,float o){
    q/=s;
    // Open the docking saucer from a compact vertical spindle into a broad
    // city deck. Towers and the below-deck mooring spine travel with the rim.
    q.x/=mix(.64,1.36,structure);
    q.y/=mix(.83,1.17,structure);
    float x=q.x,y=q.y;
    float halfDeck=.34+.052*structure;
    float radial=abs(x)/halfDeck;
    float roof=.044*sqrt(max(0.,1.-radial*radial));
    float belly=-.018-.17*pow(max(0.,1.-radial),1.55);
    float plate=max(abs(x)-halfDeck,max(y-roof,belly-y));
    float drum=max(abs(x)-.081,max(y-.08,-y-.201));
    float keel=.16+.38*structure;
    float pendant=max(abs(x)-(.011+.044*clamp((y+keel)/.17,0.,1.)),max(y+.129,-keel-y));
    float shell=min(plate,min(drum,pendant));
    float shaft=min(rect(q-vec2(-.075,.091),vec2(.016,.059)),rect(q-vec2(-.073,.165),vec2(.0037,.058)));
    for(int i=0;i<7;i++){
        float k=float(i),u=hash(vec2(k,2.));float xx=-.23+.064*k+.016*u;
        float top=.047+.037*u+.028*o+.012*structure;
        shaft=min(shaft,rect(q-vec2(xx,top*.55+.020),vec2(.004+.008*u,top*.5)));
    }
    float port=min(rect(q-vec2(.132,.049),vec2(.049,.014)),length((q-vec2(.132,.059))*vec2(1.,2.1))-.048);

    return ink(min(shell,min(shaft,port))*s);
}

Surface cityMist(vec2 p,vec2 uv,vec3 base,vec3 partner,float amount){
    float t=motionClock,o=smoothstep(.07,.96,opposite);
    vec2 w=spin(PI*o+.015*sin(t*.17))*p;
    vec2 center=vec2(-.14+.13*o+.012*sin(.22*t),.087+.057*o+.006*bass+.097*(structure-.5));
    float metal=cityCover(w-center,.96+.18*shape,o);
    metal=max(metal,cityCover(w-vec2(.56,.041+.011*sin(t*.21)),.31,o));
    metal=max(metal,cityCover(w-vec2(-.64,.037),.23,o));
    for(int i=0;i<3;++i){
        float k=float(i);vec2 vessel=w-vec2(mod(t*.025+.13*k,1.5)-.75,-.028+.014*k+.035*width+.019*kick*(1.-.23*k));
        metal=max(metal,ink(min(length(vessel*vec2(.45,1.))-.004,rect(vessel-vec2(.001,.004),vec2(.006,.003)))));
    }
    // Dense decks of moisture sit below the long saucer rim. A second thinner
    // stratum can rise in front of the distant clouds, always behind buildings.
    float smoke=luma(partner);
    float level=-.035+.081*sin(2.94*w.x+.19*t)+.22*(smoke-.43);
    float bank=1.-smoothstep(level-.24,level+.16,w.y);
    float high=exp(-sq((w.y-.205-.073*cos(3.4*w.x-.11*t))/.105));
    float coverage=(1.-metal)*sat(.16+bank*.71+high*.22);
    vec3 vapor=partner*(.62+.34*luma(base))+base*(.11+.27*(1.-smoke));
    Surface result;result.color=mix(base,vapor,amount*coverage);
    result.protect=sat(metal+.25*(1.-bank));
    return result;
}
// Transport both objects into a single moving lens. A blend of an anchored
// nucleus and an untransformed full-frame archive would leave two rocks in view.
vec3 cometFire(vec2 film,float x){
    float t=motionClock;
    vec2 head=vec2(.74+.10*cos(.20*t),.31+.06*sin(.35*t));
    vec2 originalR=vec2(.35+.025*bass,.25+.026*kick);
    float distance=6.75-2.04*opposite-.35*structure;
    float archiveR=3./(sqrt(max(1.,distance*distance-4.))*mix(1.16,.86,shape));
    float handoff=smoothstep(.48,.995,x);
    vec2 center=mix(head,vec2(0.),handoff);
    float angle=.44*(1.-handoff);
    vec2 radii=mix(originalR,vec2(archiveR),handoff);
    vec2 local=spin(-angle)*(film*2.-center)/radii;
    vec2 originalP=head+spin(.44)*(local*originalR);
    vec2 firstUV=screenAt(.5*originalP);
    vec3 paper=IMG_NORM_PIXEL(sceneImage,clamp(firstUV,.5/RENDERSIZE,1.-.5/RENDERSIZE)).rgb;
    // Wide pan crops still return the visible illustration; remove any clamped
    // source edge while it leaves rather than extending a sheet into a stripe.
    vec3 archiveBg=vec3(.045,.010,.013);
    paper=mix(paper,archiveBg,(1.-inFrame(firstUV))*handoff);
    vec2 partnerUV=screenAt(.5*archiveR*local);
    vec3 fire=archiveAt(partnerUV);
    vec2 delta=originalP-head;float aft=max(-delta.x,0.);
    float lift=delta.y+.23*aft-.17*sin(aft*2.7-.3*t)*sat(aft);
    float tail=exp(-sq(lift/(.061+aft*(.091+.069*structure))))*smoothstep(.03,.24,aft)*exp(-1.29*aft);
    float theta=atan(local.y,local.x+.0001);
    float limb=.91+.07*cos(3.*theta+.16*t)+.055*sin(5.*theta-.12*t);
    float shell=length(local)/limb;
    float mask=(1.-smoothstep(.90,1.12,shell))*inFrame(partnerUV);
    float hot=smoothstep(.045,.69,luma(fire));
    vec3 charcoal=mix(paper*.62,fire*(.75+.32*smoothstep(.25,.86,shell))+.17*paper,.79+.20*hot);
    vec3 warmed=paper+vec3(.37,.088,.022)*tail*(.33+.75*hot);
    vec3 ignition=mix(warmed,charcoal,mask);
    float build=smoothstep(0.,.49,x);
    float protect=1.-max(mask,tail);
    float takeover=smoothstep(.48+.16*protect,.987+.012*protect,x);
    return mix(mix(paper,ignition,build),fire,takeover);
}

vec2 pipeFoot(float i,float side,float m) {
    float rank=mod(i,4.0), row=floor(i/4.0);
    return vec2(side*(.63+.52*rank+.22*row+m*(.23+.28*rank)),
                .55+row*1.10-.31*rank+.13*cos(i*2.71));
}
float pipeTop(float i,float side,float m,float t) {
    float rank=mod(i,4.0),row=floor(i/4.0);
    float cathedral=-.24+.54*rank+.53*row+.15*sin(i*1.78+side);
    float electrode=.84+.44*sin(i*1.93+side+.17*t)+.21*rank;
    return mix(cathedral,electrode,m)+.11*structure*(row+rank)+.065*bass*sin(i+side);
}
// The reed ranks hinge into two opposing combs. Their outer mounts turn toward
// the side walls while their inner contacts face the dark discharge chamber.
void reed(float id,float side,float f,float t,out vec3 root,out vec3 tip) {
    vec2 cc=pipeFoot(id,side,0.);
    float col=mod(id,4.), row=floor(id/4.);
    vec3 foot=vec3(cc.x,-1.52,cc.y);
    vec3 lip=vec3(cc.x,pipeTop(id,side,0.,t),cc.y);
    float fan=(col-1.5)*(.43+.25*structure);
    vec3 mount=vec3(side*(4.20+.45*row+.23*col),
                    .67+side*.96+(col-1.5)*.89+.13*row, .92*row-.22*col);
    vec3 pole=vec3(side*(.85+.29*row+.14*cos(col*1.81+row)),
                   .58+fan+side*(.26+.055*col)+.23*row+.08*bass*sin(id),
                   -.56+row*1.37+.30*col);
    root=mix(foot,mount,f); tip=mix(lip,pole,f);
}
vec2 project(vec3 p,vec3 eye) { vec3 d=p-eye; return 1.60*d.xy/d.z; }

// A conical brass/ceramic reed, its lip and rounded electrode all occlude the
// distant discharge. Solve the same nearest visible silhouettes as Ion Choir.
bool blocksCurrent(vec3 eye,vec3 ray,vec3 root,vec3 tip,float radius,float f){
    vec3 span=tip-root;float lengthReed=length(span);vec3 axis=span/lengthReed;
    float taper=-.57*f*radius/lengthReed;
    vec3 offset=eye-root;float h0=dot(offset,axis),dh=dot(ray,axis);
    vec3 q=offset-axis*h0,v=ray-axis*dh;float r0=radius+taper*h0;
    float a=dot(v,v)-sq(taper*dh),b=dot(q,v)-r0*taper*dh,c=dot(q,q)-sq(r0);
    float disc=b*b-a*c;
    if(disc>=0. && abs(a)>.00001){
        float t=(-b-sqrt(disc))/a,h=h0+dh*t;
        if(t>0. && h>=0. && h<=lengthReed)return true;
    }
    if(abs(dh)>.0001){
        float cap=(lengthReed-h0)/dh;
        if(cap>.01 && length(eye+ray*cap-tip)<radius+taper*lengthReed)return true;
    }
    vec3 qtip=eye-tip;float projection=dot(qtip,ray);
    return f>.03 && projection<0. && dot(qtip,qtip)-projection*projection<sq(radius*(.45+.43*f));
}
Surface ionChamber(vec2 film,vec3 base,vec3 archive,float amount){
    float t=motionClock,f=smoothstep(0.,1.,opposite);
    vec3 eye=vec3(.30*sin(t*.12)+.13*width,.65+.20*shape,-5.1+.12*sin(.18*t));
    vec2 p=film*2.-vec2(0.,.09);vec3 ray=normalize(vec3(p,1.60));
    float cover=0.,light=luma(base);
    for(int i=0;i<24;++i){
        float id=mod(float(i),12.),side=i<12?-1.:1.;
        vec3 root,tip;reed(id,side,f,t,root,tip);
        float radius=(.151+.018*mod(id,4.)+.011*floor(id/4.))*(.86+.29*structure);
        if(blocksCurrent(eye,ray,root,tip,radius,f)){cover=1.;break;}
    }
    float field=0.;
    for(int i=0;i<5;++i){
        float id=mod(1.+2.*float(i),12.);
        vec3 ra,rb,a,b;reed(id,-1.,f,t,ra,a);reed(mod(id+2.,12.),1.,f,t,rb,b);
        vec2 left=project(a,eye),right=project(b,eye);
        float widthGap=max(.03,right.x-left.x),u=sat((p.x-left.x)/widthGap);
        float center=mix(left.y,right.y,u)+.08*sin(PI*u);
        float horizontal=smoothstep(-.22,.085,p.x-left.x)*(1.-smoothstep(-.085,.22,p.x-right.x));
        field=max(field,horizontal*exp(-sq((p.y-center)/(.15+.26*sin(PI*u)))));
    }
    float reserve=1.-smoothstep(.23,.71,light);
    float density=(1.-cover)*(.09+.90*field)*reserve;
    vec3 gas=archive*(.72+.31*smoothstep(.13,.66,luma(archive)))+base*.39;
    Surface result;result.color=mix(base,gas,density*amount);result.protect=sat(.80*cover+.40*(1.-field)+.49*(1.-reserve));
    return result;
}

struct SailHit{float t;vec3 n;vec2 uv;float part;};
void triangle(vec3 ro,vec3 rd,vec3 a,vec3 b,vec3 c,vec2 ua,vec2 ub,vec2 uc,float part,inout SailHit hit){
    vec3 e=b-a,f=c-a,v=cross(rd,f);float det=dot(e,v);
    if(abs(det)<.00001)return;
    vec3 delta=ro-a;float u=dot(delta,v)/det;
    if(u<0.||u>1.)return;
    vec3 w=cross(delta,e);float v2=dot(rd,w)/det;float d=dot(f,w)/det;
    if(v2<0.||u+v2>1.||d<.01||d>=hit.t)return;
    hit.t=d;hit.n=normalize(cross(e,f))*sign(det);hit.uv=ua*(1.-u-v2)+ub*u+uc*v2;hit.part=part;
}
void rod(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float kind,inout SailHit hit){
    vec3 axis=b-a,w=ro-a;float len2=dot(axis,axis),k=dot(rd,axis);
    float u=clamp((dot(w,axis)-dot(rd,w)*k)/max(.0001,len2-k*k),0.,1.);
    vec3 center=a+axis*u;float d=dot(center-ro,rd);
    vec3 diff=ro+rd*d-center;float h=radius*radius-dot(diff,diff);
    if(h<0.)return;d-=sqrt(h);if(d<.01||d>hit.t)return;
    hit.t=d;hit.n=normalize(ro+rd*d-center);hit.uv=vec2(u,0);hit.part=kind;
}
vec3 tip(int i,float o,float t){
    float k=float(i),a=1.570796*k+.16;
    vec2 v=vec2(cos(a),sin(a))*vec2(1.65,1.11);
    float bend=o*(.55+.33*sin(k*2.1+.2));float fold=.18+2.16*bend;
    v.x*=mix(1.,.49,o);v.y*=mix(1.,.89,o);
    vec3 q=vec3(v.x,v.y*cos(fold*.58),sin(fold)*(.21+.48*abs(v.y))+.08*sin(k*1.73));
    q.z+=.046*sin(t*.43+k)*(.6+.6*bass)+.023*snare*sin(k*1.95);
    // A stopped, rigid hinge defines each deployed spar and its cradled pose.
    // At the dock the two side tips sweep aft beside the load-bearing keel.
    vec3 stop=vec3(.99,-.39,.54);
    if(i==1)stop=vec3(-.13,1.03,.24);
    if(i==2)stop=vec3(-.91,-.46,.70);
    if(i==3)stop=vec3(.10,-.96,-.12);
    q=mix(q,stop+vec3(0,0,.019*sin(.29*t+k)*(.4+.6*bass)),smoothstep(.48,1.,o));
    q.xy=spin(-.20+.47*o+.043*sin(t*.14))*q.xy;
    return q;
}

SailHit sailCast(vec2 p){
    float t=motionClock,o=smoothstep(.04,.96,opposite);
    vec3 ro=vec3(.57+.90*o+.13*sin(t*.16),.34-.55*o,3.08-.26*o);
    vec3 aim=vec3(.13-.50*o,.07-.11*o,.08),f=normalize(aim-ro),right=normalize(cross(f,vec3(0,1,0))),up=cross(right,f);
    vec3 rd=normalize(f*1.33+right*p.x+up*p.y);
    SailHit h;h.t=99.;h.part=-1.;h.uv=vec2(0);h.n=vec3(0);
    for(int i=0;i<4;i++){
        int j=i+1;if(j==4)j=0;float k=float(i);
        vec3 A=tip(i,o,t),B=tip(j,o,t);
        vec3 hub=.021*(A+B),left=A*.991+B*.004,rightP=B*.991+A*.004;
        vec3 mid=(A+B)*(.43+.051*structure);
        mid.z+=.105+.13*sin(k*1.74+.39*t)*(.34+.67*bass)+.07*kick*(.5+.5*sin(k));
        mid.z+=o*(.25+.38*sin(k*2.3));vec2 uv0=vec2(.019),uA=vec2(1.,.015),uB=vec2(.014,1.),uM=vec2(.446);
        triangle(ro,rd,hub,left,mid,uv0,uA,uM,k,h);
        triangle(ro,rd,hub,mid,rightP,uv0,uM,uB,k,h);
        vec3 rim=(A+B)*(.46+.035*shape)+vec3(0,0,.021);
        triangle(ro,rd,left,rim,mid,uA,vec2(.5),uM,k,h);
        triangle(ro,rd,mid,rim,rightP,uM,vec2(.5),uB,k,h);
        rod(ro,rd,vec3(0,0,.025),A,.012+.007*o,7.,h);
        rod(ro,rd, A-vec3(.012,0,0),A+vec3(.012,0,0),.020+.008*o,9.,h);
        rod(ro,rd, rim-vec3(.009,0,0),rim+vec3(.009,0,0),.013,8.,h);
        rod(ro,rd,A,rim,.0055,8.,h);rod(ro,rd,rim,B,.0055,8.,h);
    }
    rod(ro,rd,vec3(0,0,-.095),vec3(.018,.014,.17),.078,9.,h);
    if(o>.05){
        vec3 hub=vec3(0,0,.16),elbow=vec3(.35,-.54,.22),foot=vec3(1.67,-.78,.13);
        rod(ro,rd,hub-vec3(.06,0,0),hub+vec3(.06,0,0),.080*o,11.,h);
        rod(ro,rd,elbow-vec3(.05,0,0),elbow+vec3(.05,0,0),.065*o,11.,h);
        rod(ro,rd,hub,vec3(.15,-.18,.24),.044*o,11.,h);
        rod(ro,rd,hub,elbow,.030*o,10.,h);rod(ro,rd,elbow,foot,.040*o,10.,h);
        rod(ro,rd,elbow+vec3(.021,.07,-.17),foot+vec3(.02,.19,-.17),.020*o,8.,h);
        for(int i=0;i<6;i++){float k=float(i);vec3 a=mix(elbow,foot,k/6.),b=mix(elbow,foot,(k+1.)/6.);
            rod(ro,rd,a,b+vec3(.02,.19,-.17),.010*o,8.,h);}
    }

    return h;
}

Surface membrane(vec2 film,vec2 uv,vec3 plate,float amount,float unwrap){
    SailHit hit=sailCast(film);Surface result;result.color=plate;result.protect=.94;
    if(hit.part<0. || hit.part>4.)return result;
    // Carry the etched signal around each fold in barycentric coordinates.
    // It terminates at the bronze spar and reappears on the adjacent triangle.
    float a=(hit.part+.5)*1.570796;
    vec2 panel=spin(a)*((hit.uv-vec2(.25))*vec2(.69,.83));
    vec2 atlas=.5+panel/ratio()+vec2(.069*sin(a),.043*cos(a));
    vec3 trace=archiveAt(mix(atlas,uv,unwrap));
    float exposure=luma(plate),copper=luma(trace);
    float spec=pow(sat(dot(hit.n,normalize(vec3(-.26,.55,.79)))),7.);
    vec3 foil=plate*(.47+.35*copper)+trace*(.42+.80*sqrt(exposure));
    foil+=plate*spec*.10;
    result.color=mix(plate,foil,amount*.95);result.protect=.11+.19*spec;
    return result;
}
// Registration shared with the archive optics: stage is a screen coordinate
// spanning -1 to +1 vertically, and the front root is at (.20,-.46).
vec2 myceliumPlane(vec2 stage,float layer,float t,float m){
    vec2 sway=vec2(.082*sin(.20*t)+.031*(width-.5),.035*cos(.24*t));
    float z=.18+.41*layer;
    return spin(-.092+.15*m+.015*z*sin(.14*t))*(stage+sway*z)*(1.08-.056*layer);
}
vec2 fanLocal(vec2 material,float m,float index,float t){
    float fold=.024*bass+.015*kick;
    vec2 q=material-vec2(.20,-.46);
    float yaw=index<.5?-.23:.82;
    q=spin(yaw+.055*sin(.31*t+index)+fold)*q;
    float reach=(index<.5?1.:.57)*(.43+.65*m)*(1.+.11*(shape-.5));
    return vec2((q.x-.31*q.y-.077*q.y*q.y)/(1.16*reach),q.y/(.83*reach));
}
vec4 fanSheet(vec2 q,float index,float t){
    float r=length(q),a=atan(q.x,q.y+.0001),ridge=sin(16.*a+2.4*r+.39*sin(5.*a+index));
    float rim=.98+.13*cos(3.1*a+index+1.1)+.048*cos(11.*a+index)+.034*ridge;
    float edge=max(r-rim,(abs(a+.095*sin(3.*r+index))-(1.19+.12*sin(r*4.4+index)))*r);
    float angular=.20+1.27*smoothstep(.11,.54,r);
    return vec4(r,a,edge,angular);
}
Surface mycelium(vec2 film,vec2 uv,vec3 plate,float amount,float unwrap){
    float t=motionClock*.77,m=smoothstep(.015,.98,opposite);
    float tissue=0.;vec2 material=vec2(0.),atlas=uv;
    for(int i=0;i<3;++i){
        float layer=float(i);material=myceliumPlane(2.*film,layer,t,m);
        vec2 st=clamp(material/vec2(4.90,2.96)+.5,vec2(3./1360.,3./820.),1.-vec2(3./1360.,3./820.));
        vec4 bed=IMG_NORM_PIXEL(organismMap,vec2((layer+st.x)/3.,st.y));
        // The source atlas stores strand coverage in red, path length in blue.
        // Look up the circuit along the physical transport route at each depth.
        float weight=bed.r*(.36+.29*layer);
        vec2 strand=vec2(.12+.73*bed.b,.44+.28*st.y+.079*layer);
        atlas=mix(atlas,strand,weight);tissue=max(tissue,weight);
    }
    for(int i=1;i>=0;--i){
        float index=float(i);
        vec2 tissueUV=fanLocal(material,m,index,t);
        vec4 sheet=fanSheet(tissueUV,index,t);
        float r=sheet.x,theta=sheet.y;
        float flesh=1.-smoothstep(-.036,.004,sheet.z);
        // Run the Truchet paths up the radiating structure of the shelf,
        // maintaining its scalloped lip, fold contrast and bearing.
        float splay=theta+.065*sin(2.7*r+4.2*theta)+.033*cos(6.3*r-3.*theta);
        vec2 fan=vec2(.5+.32*splay+.026*sin(7.4*r+theta),.12+.69*r);
        atlas=mix(atlas,fan,flesh);tissue=max(tissue,flesh);
    }
    vec3 trace=archiveAt(mix(atlas,uv,unwrap));
    float conduction=smoothstep(.14,.77,luma(trace));
    vec3 channels=plate*(.45+.51*conduction)+trace*(.19+.41*sqrt(luma(plate)));
    Surface result;result.color=mix(plate,channels,tissue*amount);
    result.protect=sat(.95-.82*tissue);return result;
}

float sphereHit(vec3 ro,vec3 rd,vec3 center,float r){
    vec3 p=ro-center;float b=dot(p,rd),disc=b*b-dot(p,p)+r*r;
    if(disc<0.)return 100.;float dist=-b-sqrt(disc);return dist>.006?dist:100.;
}
Surface shepherd(vec2 film,vec2 uv,vec3 plate,float amount,float unwrap){
    float t=motionClock,o=smoothstep(.03,.96,opposite);
    float orb=.54+.074*sin(.13*t);vec3 moon=vec3(2.01*cos(orb),.076-.204*o,2.01*sin(orb));
    vec3 ro=mix(vec3(3.85,2.36,5.36),moon+vec3(.38,-.096,.51),o);
    vec3 aim=mix(vec3(.23,.015,.06),moon+vec3(-.19,.078,-.086),o),f=normalize(aim-ro);
    vec3 right=normalize(cross(f,vec3(0,1,0))),up=cross(right,f);
    vec2 tilt=spin(.33-.46*o+.018*sin(.16*t))*film;
    vec3 ray=normalize(f*(1.22+.08*shape)+tilt.x*right+tilt.y*up);
    float visible=min(sphereHit(ro,ray,vec3(0.),1.),sphereHit(ro,ray,moon,.16));
    Surface result;result.color=plate;result.protect=.85;
    if(abs(ray.y)<.00005)return result;
    float plane=-ro.y/ray.y;if(plane<=0. || plane>=visible)return result;
    vec3 pos=ro+ray*plane;float r=length(pos.xz);
    if(r<1.25 || r>2.69)return result;
    // Develop the sampled archive optic on the particle plane in radial bands.
    vec2 radial=pos.xz/max(.001,r);
    vec2 atlas=.5+vec2(radial.x*.26+.093*sin(3.*r),.44*(r-1.95)+radial.y*.071);
    vec3 crystal=archiveAt(mix(atlas,uv,unwrap));
    float rim=smoothstep(1.25,1.36,r)*(1.-smoothstep(2.52,2.69,r));
    float grains=smoothstep(.045,.33,luma(plate));
    float coating=rim*(.34+.66*grains);
    vec3 albedo=plate*(.58+.34*luma(crystal))+crystal*(.34+.74*grains);
    result.color=mix(plate,albedo,amount*coating);result.protect=.87-.78*coating;
    return result;
}

void main(){
    vec2 uv=isf_FragNormCoord;
    if(archiveMix<=0.){gl_FragColor=IMG_NORM_PIXEL(sceneImage,uv);return;}
    if(archiveMix>=1.){gl_FragColor=IMG_NORM_PIXEL(archiveImage,uv);return;}
    vec3 plate=IMG_NORM_PIXEL(sceneImage,uv).rgb,archive=archiveAt(uv);
    float x=sat(archiveMix+.32*archiveBias*archiveMix*(1.-archiveMix));
    float build=smoothstep(0.,.54,x),unwrap=smoothstep(.68,.995,x);
    vec2 film=sourceFilm(uv);
    Surface scene;
    if(routeMaterial<1.5)scene=cityMist(film,uv,plate,archive,build);
    else if(routeMaterial<2.5){gl_FragColor=vec4(cometFire(film,x),1.);return;}
    else if(routeMaterial<3.5)scene=ionChamber(film,plate,archive,build);
    else if(routeMaterial<4.5)scene=membrane(film,uv,plate,build,unwrap);
    else if(routeMaterial<5.5)scene=mycelium(film,uv,plate,build,unwrap);
    else scene=shepherd(film,uv,plate,build,unwrap);
    // Archive takeover starts in the active material, then reaches the solid
    // foreground. At the last stop both sources of this blend converge to B.
    float takeover=smoothstep(.60+.22*scene.protect,.974+.025*scene.protect,x);
    gl_FragColor=vec4(mix(scene.color,archive,takeover),1.);
}
