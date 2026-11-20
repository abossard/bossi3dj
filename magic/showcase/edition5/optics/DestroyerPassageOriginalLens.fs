/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A real-time fly-around of an Imperial Star Destroyer above an atmosphere. Thermal observation resolves armor, machinery, bridge windows and thruster bells.",
 "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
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
  "armorMap": {
   "PATH": "DestroyerPassageOriginal-DestroyerArmor.png"
  },
  "worldMap": {
   "PATH": "DestroyerPassageOriginal-DestroyerWorld.png"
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


// Ship coordinates: the bow points along -X, the bridge is +Z. All occlusion,
// shadow tests, perspective and navigation lights are in this world space.
struct Hit {float t;vec3 n;float id;};
struct Clip {float a;float b;vec3 n;};
float randomCell(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float fleck(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(randomCell(i),randomCell(i+vec2(1,0)),f.x),mix(randomCell(i+vec2(0,1)),randomCell(i+1.),f.x),f.y);}
vec3 tint(vec3 p,float h){vec3 a=vec3(.57735);float b=h*6.283185;return max(vec3(0),p*cos(b)+cross(a,p)*sin(b)+a*dot(a,p)*(1.-cos(b)));}
vec2 mirrored(vec2 v){return 1.-abs(2.*fract(v*.5)-1.);}
float ball(vec3 origin,vec3 ray,vec3 ctr,float r){vec3 q=origin-ctr;float b=dot(q,ray),h=b*b-dot(q,q)+r*r;if(h<0.)return 900.;float d=-b-sqrt(h);return d>.006?d:900.;}
void sphereHit(vec3 ro,vec3 rd,vec3 ctr,float r,float id,inout Hit h){float d=ball(ro,rd,ctr,r);if(d<h.t){h.t=d;h.n=normalize(ro+d*rd-ctr);h.id=id;}}
void plane(vec3 ro,vec3 rd,vec3 normal,float cap,inout Clip s){
    float c=cap-dot(normal,ro),k=dot(rd,normal);
    if(abs(k)<.00001){if(c<0.)s.b=-1.;return;}float t=c/k;
    if(k<0.){if(t>s.a){s.a=t;s.n=normal;}}else s.b=min(s.b,t);
}
// A tapered casting with both peaked and bevelled top and bottom faces.
void wedge(vec3 ro,vec3 rd,float nose,float stern,float frontW,float aftW,float zLo,float zHi,float pitch,float camber,float id,inout Hit h){
    Clip s;s.a=.001;s.b=h.t;s.n=vec3(0);float slope=(aftW-frontW)/(stern-nose),base=frontW-slope*nose;
    plane(ro,rd,vec3(-1,0,0),-nose,s);plane(ro,rd,vec3(1,0,0),stern,s);
    plane(ro,rd,vec3(-slope,-1,0),base,s);plane(ro,rd,vec3(-slope,1,0),base,s);
    plane(ro,rd,vec3(-pitch,camber,1),zHi,s);plane(ro,rd,vec3(-pitch,-camber,1),zHi,s);
    plane(ro,rd,vec3(0,0,-1),-zLo,s);
    if(s.a<s.b&&s.a>.002){h.t=s.a;h.n=normalize(s.n);h.id=id;}
}
void box(vec3 ro,vec3 rd,vec3 ctr,vec3 r,float id,inout Hit h){
    vec3 inv=(2.*step(vec3(0),rd)-1.)/max(abs(rd),vec3(.00001));vec3 mid=(ctr-ro)*inv,rad=r*abs(inv);
    vec3 a=mid-rad,b=mid+rad;float t=max(a.x,max(a.y,a.z));
    if(t>.003 && t<h.t && t<min(b.x,min(b.y,b.z))){h.t=t;h.id=id;
        h.n=a.x>=max(a.y,a.z)?vec3(-sign(rd.x),0,0):(a.y>a.z?vec3(0,-sign(rd.y),0):vec3(0,0,-sign(rd.z)));}
}
void cruiser(vec3 ro,vec3 rd,inout Hit h){
    // Upper and lower wedges flank a genuinely recessed gun trench.
    wedge(ro,rd,-2.70,1.44,.011,1.18,.032,.197,.056,.121,1.,h);
    wedge(ro*vec3(1,1,-1),rd*vec3(1,1,-1),-2.67,1.42,.010,1.172,.026,.151,.041,.102,2.,h);
    if(h.id==2.)h.n.z=-h.n.z;
    wedge(ro,rd,-2.57,1.42,.010,1.142,-.039,.043,0.,0.,3.,h);
    // Three nested wedge citadels, topped by the command neck and wide bridge.
    wedge(ro,rd,-.84,1.29,.030,.65,.105,.333,.063,.081,4.,h);
    wedge(ro,rd,-.31,1.23,.041,.53,.257,.453,.046,.052,5.,h);
    wedge(ro,rd,.12,1.18,.060,.39,.389,.535,.036,.045,6.,h);
    wedge(ro,rd,.62,1.13,.089,.206,.499,.699,.014,.065,7.,h);
    wedge(ro,rd,.74,1.11,.077,.104,.657,.80,.006,.01,7.,h);
    wedge(ro,rd,.72,1.14,.286,.347,.746,.847,.012,.06,8.,h);
    box(ro,rd,vec3(.959,0,.866),vec3(.112,.218,.027),8.,h);
    sphereHit(ro,rd,vec3(.985,-.232,.919),.068,9.,h);
    sphereHit(ro,rd,vec3(.985,.232,.919),.068,9.,h);
    box(ro,rd,vec3(1.028,0,.943),vec3(.013,.018,.083),10.,h);
    box(ro,rd,vec3(1.028,0,1.006),vec3(.035,.089,.009),10.,h);
    for(int i=0;i<3;i++){
        float k=float(i);float x=.23+.29*k;
        for(int j=0;j<2;j++){
            float s=2.*float(j)-1.;vec3 ctr=vec3(x,s*(.40+.078*k),.223+.009*k);
            box(ro,rd,ctr,vec3(.071,.059,.051),11.,h);
            box(ro,rd,ctr+vec3(-.074,.021,.027),vec3(.064,.008,.008),10.,h);
            box(ro,rd,ctr+vec3(-.074,-.021,.027),vec3(.064,.008,.008),10.,h);
        }
    }
}
void solarWing(vec3 ro,vec3 rd,vec3 ctr,float sc,inout Hit h){
    vec3 v=(ro-ctr)/sc,ray=rd/sc;Clip edge;edge.a=.001;edge.b=h.t;edge.n=vec3(0);
    plane(v,ray,vec3(0,1,0),.057,edge);plane(v,ray,vec3(0,-1,0),.057,edge);
    plane(v,ray,vec3(0,0,1),.94,edge);plane(v,ray,vec3(0,0,-1),.94,edge);
    plane(v,ray,vec3(1,0,.58),.91,edge);plane(v,ray,vec3(1,0,-.58),.91,edge);
    plane(v,ray,vec3(-1,0,.58),.91,edge);plane(v,ray,vec3(-1,0,-.58),.91,edge);
    if(edge.a<edge.b&&edge.a>.002){h.t=edge.a;h.n=normalize(edge.n);h.id=22.;}
}
// Small flight silhouettes have real bearings and can pass behind either hull.
vec3 squadron(float k,float phase){
    return vec3(-1.30+.62*k+.43*sin(.24*phase+2.*k)+(.075+.035*k)*snare,-1.15-.19*k+.30*cos(.31*phase+k)-.078*bass,.26+.25*k+.121*sin(.34*phase+k)+.048*kick);
}
void escorts(vec3 ro,vec3 rd,float phase,inout Hit h){
    for(int i=0;i<3;i++){
        float k=float(i);vec3 ctr=squadron(k,phase);
        float sc=.034+.009*k;
        sphereHit(ro,rd,ctr,sc*.62,21.,h);
        for(int j=0;j<2;j++){float side=2.*float(j)-1.;
            solarWing(ro,rd,ctr+vec3(0,side*sc*.78,0),sc,h);}
        box(ro,rd,ctr,vec3(.008,sc*.90,.006),21.,h);
    }
}
Hit trace(vec3 ro,vec3 rd,float farT,float t,bool flights){
    Hit h;h.t=farT;h.id=0.;h.n=vec3(0,0,1);
    if(ball(ro,rd,vec3(-.20,0,.12),2.83)<farT || length(ro-vec3(-.20,0,.12))<2.85)cruiser(ro,rd,h);
    if(flights)escorts(ro,rd,t,h);
    return h;
}
vec3 atmosphere(vec3 ro,vec3 rd,vec3 light,float t){
    vec2 v=rd.xy*333.+rd.z*53.;float dotS=randomCell(floor(v));
    vec3 sky=vec3(.003,.005,.011)+vec3(.44,.51,.61)*smoothstep(.986,.998,dotS)*(1.-smoothstep(.06,.23,length(fract(v)-.5)));
    vec3 planet=vec3(4.,39.,-60.);float radius=62.;
    vec3 w=ro-planet;float along=dot(-w,rd);float miss=length(w+rd*along)-radius;
    if(along<0.)return sky;
    float d=ball(ro,rd,planet,radius);float thin=exp(-max(0.,miss)*2.23);
    vec3 haze=tint(vec3(.17,.53,.87),accentHue*.45);
    if(d>800.)return sky+haze*.60*thin;
    vec3 n=normalize(ro+rd*d-planet);
    vec2 uv=vec2(atan(n.y,n.x)*.78+.99+.00044*t,.46+asin(clamp(n.z,-1.,1.))*.69);
    vec3 ground=IMG_NORM_PIXEL(worldMap,mirrored(uv)).rgb;
    ground=.50*ground+.125*(IMG_NORM_PIXEL(worldMap,mirrored(uv+vec2(.003,0))).rgb
       +IMG_NORM_PIXEL(worldMap,mirrored(uv-vec2(.003,0))).rgb
       +IMG_NORM_PIXEL(worldMap,mirrored(uv+vec2(0,.003))).rgb
       +IMG_NORM_PIXEL(worldMap,mirrored(uv-vec2(0,.003))).rgb);
    ground=mix(ground,vec3(.18,.33,.37),.18);
    float daylight=max(0.,dot(n,light));float fres=pow(1.-clamp(dot(-rd,n),0.,1.),5.);
    return tint(ground,bodyHue*.33)*(.22+.56*daylight)*(1.-.48*fres)+haze*(.055+.39*fres)+vec3(.32,.59,.75)*exp(-abs(miss)*2.8);
}
float bands(float v,float repeat,float width){float d=abs(fract(v*repeat)-.5);return 1.-smoothstep(width,width+max(.008,fwidth(v*repeat)),d);}
vec3 radiometry(float heat){vec3 cool=vec3(.025,.033,.087),mid=vec3(.43,.13,.32),hot=vec3(1.0,.66,.29);return mix(mix(cool,mid,smoothstep(.04,.60,heat)),mix(hot,vec3(1.,.96,.75),smoothstep(.72,1.,heat)),smoothstep(.50,.86,heat));}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,o=smoothstep(.015,.985,opposite);
    float path=.115*t;float zoom=.16*(shape-.5);
    // Photograph a passing body from the planet frame. At the stern the
    // observer keeps pace, retaining the intimate reverse angle.
    float flight=.48*(t-2.2);
    vec3 passage=vec3(-2.16*sin(flight),.26*(cos(flight)-1.),.23*sin(flight));
    vec3 tracking=passage*(.94*o);
    vec3 ro=mix(vec3(-2.82,-4.52,2.12),vec3(2.56,-2.56,-.48),o);
    ro+=tracking+(.10+.90*o)*vec3(.44*sin(path),-.17*cos(path*.91),.14*sin(path*.83));
    vec3 aim=mix(vec3(-.36,.02,.20),vec3(.51,-.045,-.03),o)+vec3(.18*(structure-.5),.04*sin(path),.046*(width-.5));
    aim+=tracking;
    vec3 forward=normalize(aim-ro),right=normalize(cross(forward,vec3(0,0,1))),up=cross(right,forward);
    float roll=(.12+.88*o)*.068*sin(.082*t)-.116+.18*o;
    p=mat2(cos(roll),sin(roll),-sin(roll),cos(roll))*p;
    vec3 rd=normalize(forward*(2.15-.35*o+zoom)+right*p.x+up*p.y);
    vec3 sun=normalize(vec3(-.64,-.48,.69));vec3 col=atmosphere(ro,rd,sun,t);
    float bank=.132*sin(.43*t-.75),yaw=.10*sin(.39*t-.66);
    mat2 fromYaw=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw));
    mat2 fromBank=mat2(cos(bank),-sin(bank),sin(bank),cos(bank));
    ro-=passage;ro.xy=fromYaw*ro.xy;ro.yz=fromBank*ro.yz;
    rd.xy=fromYaw*rd.xy;rd.yz=fromBank*rd.yz;
    sun.xy=fromYaw*sun.xy;sun.yz=fromBank*sun.yz;
    Hit h=trace(ro,rd,80.,t,true);
    if(h.id>.5){
        vec3 q=ro+rd*h.t,n=h.n;vec2 uv;
        if(abs(n.z)>.42)uv=vec2(q.x*.85,q.y*.74);
        else if(abs(n.y)>.32)uv=vec2(q.x*.94,q.z*1.97);
        else uv=vec2(q.y*1.17,q.z*1.63);
        float magnify=.65+.58*detail;uv*=magnify;
        vec2 uvA=mirrored(uv+vec2(.24,.55));vec3 plate=IMG_NORM_PIXEL(armorMap,uvA).rgb;
        float l=dot(plate,vec3(.21,.72,.07));float g=dot(IMG_NORM_PIXEL(armorMap,mirrored(uv+vec2(.2422,.551))).rgb,vec3(.21,.72,.07))-l;
        float nw=max(0.,dot(n,sun));Hit shade=trace(q+n*.007,sun,5.,t,false);float visible=shade.id>.5?.11:1.;
        float albedo=.45+.56*l;float rough=.69+.31*plate.g;
        if(h.id==3.)albedo*=.47;
        if(h.id>6.5&&h.id<9.5)albedo*=1.07;
        if(h.id>20.)albedo*=h.id>21.5?.32:.72;
        vec3 key=vec3(1.,.91,.78),bounce=vec3(.17,.246,.282);
        float bevel=dot(n,-rd);float spec=pow(max(.0,dot(reflect(-sun,n),-rd)),17.);
        vec3 base=mix(vec3(l),plate,.57)*.52+vec3(.27,.30,.31);
        col=tint(base,bodyHue)*(albedo*(bounce*(.94+.20*n.z)+key*(nw+.28*g)*visible)) +key*spec*rough*.22*visible;
        if(h.id>20.){
            for(int i=0;i<3;i++){
                float k=float(i),scale=.034+.009*k;
                vec3 local=(q-squadron(k,t))/scale;
                if(length(local)<2.0){
                    if(h.id>21.5){
                        float radial=max(abs(local.z)/.94,(abs(local.x)+.58*abs(local.z))/.91);
                        float spoke=min(abs(local.z),min(abs(local.x-.57*local.z),abs(local.x+.57*local.z)));
                        float support=max(smoothstep(.78,.94,radial),1.-smoothstep(.032,.105,spoke));
                        vec3 ceramic=mix(vec3(.027,.043,.065),vec3(.37,.405,.396),support);
                        col=ceramic*(.67+.52*nw);
                    }else{
                        float lens=pow(max(0.,-n.x),5.);
                        col=mix(vec3(.42,.43,.405)*(.45+.63*nw),vec3(.027,.092,.12),lens);
                    }
                }
            }
        }
        float deck=h.id<8.5?bands(q.x*1.19+.03,q.y<0.?61.:47.,.14):bands(q.y,83.,.18);
        float row=0.;
        if(h.id==3.)row=exp(-abs(q.z+.002)*118.);
        if(h.id==8. && abs(n.z)<.5)row=max(row,exp(-abs(q.z-.794)*125.));
        if(h.id==4.||h.id==5.||h.id==6.)row=max(row,.63*float(abs(n.z)<.5)*bands(q.z+.002,29.,.12));
        float windows=deck*row*smoothstep(.24,.76,randomCell(floor(uv*vec2(61.,47.))));
        // The survey escort carries a real, moving inspection lamp. Its aim
        // travels over one bulkhead; grazing roofs and recesses answer differently.
        if(h.id<18.){
            vec3 tender=squadron(1.,t);
            vec3 target=vec3(-.56+.42*sin(.29*t)+.46*bass,-.30+.15*sin(.36*t),.21);
            vec3 axis=normalize(target-tender);
            vec3 rel=q-tender;float depth=dot(rel,axis);
            float spread=.108+.182*max(0.,depth);
            vec3 spill=rel-depth*axis;
            float focus=exp(-dot(spill,spill)/(spread*spread));
            float grazing=.15+.85*max(0.,dot(n,normalize(-rel)));
            if(depth>0.)col+=tint(vec3(.58,.80,.89),accentHue)*focus*grazing*(.13+1.75*kick+.56*energy);
        }
        vec3 practical=tint(vec3(.86,.68,.38),accentHue);
        col+=practical*windows*(.39+.65*energy+.24*hats);
        // Recessed, nested engine bells on the stern plane. Three separate hot
        // apertures leave substantial dark metal between the exhausts.
        float engine=0.;
        if(n.x>.94&&q.x>1.39){
            for(int i=0;i<3;i++){
                float dy=q.y-(float(i)-1.)*.378;float r=length(vec2(dy,(q.z+.011)*1.12));
                float cone=.078+.014*structure;
                float aperture=1.-smoothstep(cone*.87,cone,r);
                float rib=.60+.40*cos(r/cone*30.);
                col=mix(col,vec3(.057,.073,.093)+vec3(.14,.20,.24)*rib,1.-smoothstep(cone*1.18,cone*1.32,r));
                float core=aperture*(.57+.43*exp(-r*r/(cone*cone*.2)));
                engine=max(engine,core); col+=tint(vec3(.36,.67,.97),accentHue)*core*(1.+.26*bass+.30*kick);
            }
        }
        // Blue exhaust throws a confined, oblique bounce onto the stern metal.
        if(q.x>1.25&&h.id<7.){
            float internal=min(abs(q.y),abs(abs(q.y)-.378));
            float spill=exp(-8.8*internal-8.1*abs(q.z+.01)-10.*abs(1.43-q.x));
            col+=tint(vec3(.037,.157,.254),accentHue)*spill*(.62+.41*bass);
        }
        float edgeBeacon=h.id==9.? .46*pow(max(.0,cos(.64*t)),17.):0.;
        col+=vec3(.52,.15,.057)*edgeBeacon*(.43+.57*snare);
        float hot=.12+.25*l+.15*nw+.10*(1.-visible)+.47*engine+.62*windows+.17*edgeBeacon;
        if(h.id==11.)hot+=.14+.12*kick;
        if(h.id>20.)hot=.36+.24*max(.0,-n.x);
        vec3 thermal=radiometry(clamp(hot,0.,1.))*(.79+.28*l);
        col=mix(col,thermal,smoothstep(.01,.98,instrumentMix));
    }
    // Each exhaust has a short volume in actual world coordinates. Its first
    // samples pass the depth test against the nearest plate or escort.
    float sternView=smoothstep(-.13,.57,normalize(ro-vec3(1.44,0,0)).x);
    if(sternView>.001){
        for(int i=0;i<3;i++){
            vec3 bell=vec3(1.455,(float(i)-1.)*.378,-.011);
            for(int j=0;j<4;j++){
                float k=float(j);
                vec3 center=bell+vec3(.038+.070*k,0,0);
                float d=dot(center-ro,rd),r=.056+.018*k;
                float dist2=dot(ro+rd*d-center,ro+rd*d-center);
                float mist=exp(-dist2/(r*r))*(.22-.04*k)*sternView;
                if(d>0.&&d<h.t+.035){
                    vec3 scatter=mix(tint(vec3(.30,.63,1.),accentHue),vec3(.94,.422,.14),instrumentMix);
                    col+=scatter*mist*(.78+.5*bass+.42*kick);
                }
            }
        }
    }
    gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
