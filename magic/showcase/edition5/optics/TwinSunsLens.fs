/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A binary sunset over a moisture farm becomes a buried droid bazaar under a moving canvas awning.",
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
 ]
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


// World coordinates use a frame one unit high. Derivatives keep carved lines
// and hard edges measurable at both preview and stage resolution.
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+31.32);return fract((q.x+q.y)*q.z);}
float grain(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float field(vec2 p){return .54*grain(p)+.27*grain(vec2(p.y,-p.x)*2.07+17.)+.13*grain(p*4.24-9.)+.06*grain(vec2(-p.y,p.x)*8.37);}
float ink(float d){float a=max(.72/RENDERSIZE.y,.62*fwidth(d));return 1.-smoothstep(-a,a,d);}
float line(float d,float r){return ink(abs(d)-r);}
float rect(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float seg(vec2 p,vec2 a,vec2 b){vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/max(.000001,dot(d,d)),0.,1.));}
mat2 spin(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec3 dye(vec3 c,float h){vec3 k=vec3(.57735);float a=6.283185*h;return max(vec3(0),c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)));}

vec3 starDisc(vec3 sky,vec2 p,vec2 center,float r,vec3 light){
    vec2 q=(p-center)/r;float u=length(q);
    float corona=.12*exp(-max(0.,u-1.)*3.2)+.034*exp(-max(0.,u-1.)*.65);
    vec3 core=light*(.66+.34*sqrt(max(0.,1.-u*u)))*(.91+.09*field(q*6.));
    return mix(sky+light*corona,core,ink((u-1.)*r));
}
void vaporator(inout vec3 col,vec2 q,float scale){
    q/=scale;
    float mast=min(rect(q-vec2(0,.09),vec2(.006,.085)),rect(q-vec2(.010,.213),vec2(.002,.039)));
    float drum=max(abs(q.x)-(.018-.031*abs(q.y-.116)),abs(q.y-.114)-.051);
    float collar=min(rect(q-vec2(0,.065),vec2(.023,.005)),rect(q-vec2(0,.162),vec2(.024,.004)));
    float web=seg(q,vec2(-.032,.005),vec2(-.008,.084))-.0015;
    float k=ink(min(min(mast,drum),min(collar,web))*scale);
    vec3 paint=mix(vec3(.095,.063,.052),vec3(.67,.49,.30),smoothstep(-.009,.018,q.x));
    paint*=.68+.32*abs(sin(q.y*405.))*step(.073,q.y);
    col=mix(col,dye(paint,bodyHue),k);
}
void droid(inout vec3 c,vec2 p,float s){
    vec2 q=p/s;
    // Two warm, low sources cast a long umbra and a more diffuse secondary
    // shadow across the sand; the contacts stay directly below the metal feet.
    vec2 castPos=q-vec2(.073,-.001);
    float contact=exp(-75.*abs(castPos.y+.035*castPos.x))*exp(-5.0*length(castPos*vec2(2.7,1.)));
    float soles=exp(-10000.*pow(q.y-.001,2.))*exp(-100.*pow(abs(q.x)-.070,2.));
    c*=1.-clamp(.56*contact+.30*soles,0.,.82);
    float lean=.018*sin(.83*motionClock)+.027*kick;q=spin(lean)*q;
    float dome=max(length((q-vec2(0.,.143))*vec2(1.,1.05))-.053,.135-q.y);
    float body=rect(q-vec2(0,.085),vec2(.052,.052))-.003;
    float legs=min(seg(q,vec2(-.060,.120),vec2(-.074,.021)),seg(q,vec2(.057,.12),vec2(.075,.022)))-.010;
    float feet=min(rect(q-vec2(-.071,.012),vec2(.022,.010)),rect(q-vec2(.077,.012),vec2(.024,.009)));
    float centerFoot=rect(q-vec2(.014,.014),vec2(.014,.009));
    float silhouette=min(min(body,dome),min(legs,min(feet,centerFoot)));
    float castShadow=1.-smoothstep(.002,.016,abs(q.y-.131));
    // A cylindrical barrel, polished steel crown and two separate shoulder
    // castings have distinct normals under the same sunset key.
    float cyl=clamp(q.x/.055,-1.,1.);float nz=sqrt(max(0.,1.-cyl*cyl));
    float nd=clamp(-.60*cyl+.71*nz,0.,1.);
    float scuff=field(q*vec2(102.,122.));
    vec3 enamel=mix(vec3(.145,.133,.139),vec3(.93,.75,.51),.12+.84*nd)*(.80+.24*scuff);
    enamel*=1.-.29*castShadow;
    if(q.y>.135){
        vec2 end=(q-vec2(0,.143))/.053;
        vec3 n=normalize(vec3(end,sqrt(max(.002,1.-dot(end,end)))));
        float reflection=smoothstep(-.47,.78,dot(n,normalize(vec3(-.68,.47,.71))));
        enamel=mix(vec3(.112,.155,.18),vec3(.85,.66,.43),reflection);
        enamel+=vec3(.62,.60,.45)*exp(-abs(n.x+.59+.10*n.y)*10.)*.73;
        float trim=ink((abs(q.y-.149)-.005)*s)+ink((abs(q.y-.14)-.002)*s);
        enamel=mix(enamel,vec3(.070,.18,.235)*(.77+.45*nd),clamp(trim,0.,.86));
    }
    vec2 hatch=q-vec2(-.009,.085);
    float hatchEdge=line(rect(hatch,vec2(.022,.027)),.0018);
    float vents=ink((abs(hatch.x)-.018)*s)*ink((abs(hatch.y)-.021)*s)*line(fract((hatch.y+.025)*130.)-.5,.16);
    enamel=mix(enamel,vec3(.08,.15,.17),clamp(.88*hatchEdge+.79*vents,0.,1.));
    float panels=ink(rect(q-vec2(.029,.102),vec2(.008,.016))*s)+ink(rect(q-vec2(-.033,.111),vec2(.007,.011))*s);
    enamel=mix(enamel,vec3(.089,.23,.29)*(.75+.25*nd),min(1.,panels));
    float shoulder=abs(length(vec2(abs(q.x)-.058,q.y-.116))-.0085);
    enamel+=vec3(.33,.29,.23)*line(shoulder,.0015);
    float eye=length(q-vec2(-.014,.165));
    enamel=mix(enamel,vec3(.58,.48,.34),ink((eye-.014)*s));
    enamel=mix(enamel,vec3(.037,.051,.061),ink((eye-.011)*s));
    enamel+=vec3(.32,.60,.71)*ink((length(q-vec2(-.017,.169))-.004)*s);
    enamel+=vec3(.21,.135,.07)*line(silhouette+.0018,.0013)*step(q.x,.025);
    c=mix(c,dye(enamel,accentHue),ink(silhouette*s));
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,o=smoothstep(.05,.95,opposite),travel=.016*sin(t*.12);
    vec2 w=p+vec2(.28*o+travel+.19*(structure-.5),-.023*o);
    vec3 sky=mix(vec3(.98,.54,.30),vec3(.13,.17,.31),smoothstep(-.15,.51,w.y));
    float dust=field(vec2(w.x*3.-.022*t,w.y*22.+.11*width));
    sky+=vec3(.19,.097,.039)*(dust-.42)*(1.-smoothstep(-.1,.39,w.y));
    sky=starDisc(sky,w,vec2(-.31+.055*shape-.12*(structure-.5),.21+.065*(structure-.5)),.049+.066*structure,vec3(1.27,.96,.58));
    sky=starDisc(sky,w,vec2(-.135+.21*(structure-.5),.125+.015*width-.06*(structure-.5)),.025+.016*structure,vec3(1.18,.57,.32));
    vec3 c=dye(sky,bodyHue);
    for(int i=0;i<4;i++){
        float j=float(i),x=w.x*(2.1+.72*j)+j*6.;
        float mesa=.030+.017*j+.062*grain(vec2(x,.8))+.09*smoothstep(.42,.7,grain(vec2(x*1.45,j)))-.039*j;
        mesa+=.012*grain(vec2(18.*x,j));
        float front=mesa-w.y;vec3 ridge=mix(vec3(.56,.33,.31),vec3(.29,.17,.18),j/3.);
        ridge+=vec3(.15,.073,.035)*exp(-max(0.,front)*62.)*(.3+.7*grain(vec2(x*9.,2.)));
        c=mix(c,dye(ridge,bodyHue),ink(-front));
    }
    float crest=-.141+(.028+.09*structure)*sin(3.2*w.x+.43)+.075*(structure-.5)+.006*grain(vec2(w.x*13.,1.));
    float sand=crest-w.y;vec2 u=vec2(w.x*1.6,sand*(3.2+2.8*max(sand,0.)));
    float ripple=sin(158.*u.y+24.*u.x+5.4*grain(u*10.)-.21*t-.65*bass);
    float filtered=1.-smoothstep(.20,1.34,fwidth(158.*u.y+24.*u.x));
    vec3 sandCol=mix(vec3(.62,.35,.24),vec3(.92,.62,.37),.52+.28*sin(2.4*w.x)+.24*exp(-max(0.,sand)*15.));
    for(int j=0;j<2;j++){
        float k=float(j);
        float ridge=-.286-.19*k+(.075+.059*k)*sin((2.28-.15*k)*w.x-.75+2.46*k)+.037*sin(4.35*w.x-.6*k);
        float dip=ridge-w.y;float windward=.50+.37*cos((2.28-.15*k)*w.x-.75+2.46*k);
        float lee=smoothstep(.20,.86,windward)*exp(-max(.0,dip)*(8.+2.*k));
        vec3 slope=mix(vec3(.86,.53,.295),vec3(.38,.19,.17),lee);
        slope+=vec3(.13,.084,.044)*exp(-abs(dip)*139.)*(.46+.54*(1.-windward));
        slope+=vec3(.063,.043,.025)*(field(vec2(w.x*8.6,dip*58.)+k)-.5);
        sandCol=mix(sandCol,slope,ink(-dip));
    }
    sandCol+=vec3(.062,.042,.021)*(ripple*filtered*(.3+.65*detail)+field(u*19.)-.4);
    c=mix(c,dye(sandCol,bodyHue),ink(-sand));
    // Fine windborne sand lifts off the lee of the crest in packets; the bazaar and
    // moisture towers are drawn in front of it. Its darker foot stays on the ground.
    float fetch=w.x-.21*t;
    float pocket=grain(vec2(fetch*4.7,4.1))*.68+grain(vec2(fetch*11.3,7.8))*.32;
    float lift=.003+.049*smoothstep(.22,.72,pocket);
    float wake=w.y-crest;
    float ribbon=.47+.53*grain(vec2(fetch*21.,wake*58.-.28*t));
    float lampSide=.49+.51*smoothstep(.16,.74,pocket);
    float drift=exp(-pow((wake-lift)/(.010+.014*pocket),2.))*lampSide*ribbon;
    float foot=exp(-pow((wake+.009)/.015,2.))*pocket;
    c*=1.-.19*foot;
    c=mix(c,dye(vec3(.99,.77,.48),bodyHue),drift*(.60+.18*snare));
    for(int i=0;i<5;i++){float k=float(i),x=-.59+.32*k-.17*o;vaporator(c,p-vec2(x,-.185+.027*sin(k*2.3)),.22+.14*hash(vec2(k,1.)));}
    // Crossing the market threshold lowers the actual fringed awning over the suns.
    vec2 m=(p-vec2(.98-.96*o+.18*(.5-structure),-.35+.04*o))/(.52+.66*o+.46*(structure-.5));
    for(int i=0;i<3;i++){
        float f=float(i);vec2 q=m-vec2(-.61+.53*f,.029+.049*hash(vec2(f,4.)));
        float roof=max(length(q*vec2(1.,1.15))-(.19+.035*f),-q.y);
        float wall=rect(q-vec2(0,-.043),vec2(.20+.023*f,.045));
        float door=ink(max(length((q-vec2(.044,-.012))*vec2(1.,.68))-.044,q.y-.028));
        vec3 mud=mix(vec3(.19,.12,.113),vec3(.61,.40,.25),clamp(.60+q.x*2.+q.y*2.,0.,1.))*(.85+.28*field(q*27.));
        mud=mix(mud,vec3(.064,.040,.046),door);c=mix(c,dye(mud,bodyHue),ink(min(roof,wall)));
    }
    // Raised market fittings sit in front of the half-buried plaster shells.
    for(int j=0;j<3;j++){
        float jj=float(j);vec2 z=m-vec2(-.64+.51*jj,.071+.016*jj);
        float duct=seg(z,vec2(.11,-.048),vec2(.11,.15))-.006;
        duct=min(duct,seg(z,vec2(.11,.14),vec2(.063,.14))-.009);
        c=mix(c,dye(vec3(.33,.24,.19),bodyHue),ink(duct));
        float valance=rect(z-vec2(.04,.015+.006*sin(z.x*33.)),vec2(.16,.011));
        c=mix(c,dye(vec3(.43,.23,.14),accentHue),ink(valance));
        float mast=seg(z,vec2(-.113,.02),vec2(-.113,-.13))-.0025;
        c=mix(c,vec3(.18,.13,.10),ink(mast));
    }
    droid(c,m-vec2(-.075,-.103),mix(.70,1.56,o)+.31*structure);
    droid(c,m-vec2(.28,-.055),.46+.17*o);
    vec2 v=p-vec2(.067,1.02-.58*o+.18*(structure-.5));float sag=.185+.27*(v.x+.1)*(v.x+.1)+.11*v.x+.011*sin(v.x*23.+.52*t)*(.4+bass);
    float hem=v.y+sag;float awning=ink(-hem)*o;
    float warp=grain(vec2(v.x*38.,v.y*3.));
    float band=smoothstep(.24,.49,cos(v.x*20.+3.*sag+.7*warp));
    float pleat=.55+.45*cos(22.*v.x+.42*cos(12.*v.x)+2.3*sag);
    float seam=exp(-abs(fract(v.x*3.9+.11*v.y)-.5)*86.);
    float weave=field(vec2(v.x*37.,v.y*91.));
    vec3 canvas=mix(vec3(.14,.089,.073),vec3(.46,.232,.145),.32+.47*band)*(.53+.66*pleat+.20*weave);
    canvas+=vec3(.31,.19,.084)*seam*(.4+.6*weave);
    canvas+=vec3(.5,.24,.096)*exp(-abs(hem)*91.)*(.85+.15*hats);
    c=mix(c,dye(canvas,accentHue),awning);
    float fringe=ink(abs(hem+.012)-.014)*smoothstep(.0,.47,cos(v.x*280.))*o;
    c=mix(c,vec3(.21,.12,.089),fringe);
    for(int i=0;i<3;i++){
        float k=float(i);vec2 q=v-vec2(-.49+.47*k,-.248-.041*abs(k-1.));
        float cable=seg(q,vec2(0,.10),vec2(.005,-.007))-.0011;
        vec2 lamp=q-vec2(.005,-.028);
        float bell=max(abs(lamp.x)-(.015+.004*cos(lamp.y*106.)),abs(lamp.y)-.024);
        vec3 brass=mix(vec3(.20,.13,.08),vec3(.88,.59,.23),exp(-abs(lamp.x+.004)*85.));
        brass+=vec3(.36,.21,.083)*exp(-abs(lamp.y+.003)*105.);
        c=mix(c,vec3(.14,.10,.079),ink(cable)*o);
        c=mix(c,dye(brass,accentHue),ink(bell)*o);
    }
    float pole=seg(p,vec2(-.66,-.53),vec2(-.62,.63))-.009;
    c=mix(c,vec3(.124,.092,.074),ink(pole)*o);
    float gust=exp(-abs(sand-.06-.02*sin(w.x*12.+t*.6))*81.)*(.12*snare+.043*energy);
    gl_FragColor=vec4(clamp(c+vec3(.97,.60,.32)*gust,0.,1.),1.);
}
