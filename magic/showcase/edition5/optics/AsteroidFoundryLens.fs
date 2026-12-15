/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Slag Crucible and Orbital Saw. A seated charge is fed into a diamond wheel, scored, severed, opened by its jaws and reset.",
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


mat2 rot(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }

float sq(float x) { return x*x; }

float sat(float x) { return clamp(x,0.0,1.0); }

float hash(vec2 cell) {
    vec3 p=fract(vec3(cell.x,cell.y,cell.x)*vec3(0.1031,0.11369,0.13787));
    p+=dot(p,p.yzx+19.19);
    return fract((p.x+p.y)*p.z);
}

float noiseField(vec2 p) {
    vec2 id=floor(p),uv=fract(p);
    uv=uv*uv*(3.0-2.0*uv);
    return mix(mix(hash(id),hash(id+vec2(1.0,0.0)),uv.x),
               mix(hash(id+vec2(0.0,1.0)),hash(id+vec2(1.0,1.0)),uv.x),uv.y);
}

float cloud(vec2 p) {
    return 0.54*noiseField(p)+0.29*noiseField(rot(0.68)*p*2.27+3.7)
         +0.17*noiseField(rot(-0.43)*p*5.07-8.3);
}

vec3 paint(float h,float s,float v) {
    vec3 c=clamp(abs(fract(h+vec3(0.0,0.666667,0.333333))*6.0-3.0)-1.0,0.0,1.0);
    return v*mix(vec3(1.0),c,s);
}

vec2 frame() { return (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y; }

vec4 finish(vec3 col) {
    return vec4(clamp(pow(max(vec3(0.0),col),vec3(0.85)),0.0,1.0),1.0);
}

// Structure offsets the carriage governor. The wheel reaches the charge first,
// the advancing circular kerf removes material, then the two bed jaws open.
float cutPhase, wheelHeight, heldDepth, jawSpace, jawRing, sawAmount, wheelRadius;
const vec3 seat=vec3(-.15,-.04,.025);
float boxD(vec3 p,vec3 e){vec3 q=abs(p)-e;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.);}
float cylinderY(vec3 p,float r,float h){vec2 a=abs(vec2(length(p.xz),p.y))-vec2(r,h);return min(max(a.x,a.y),0.)+length(max(a,0.));}
vec2 nearer(vec2 a,vec2 b){return a.x<b.x?a:b;}
void carriage(float t,float m){
    cutPhase=fract(.065*t+.038+.61*(structure-.5));
    float plunge=smoothstep(.08,.56,cutPhase);
    float release=1.-smoothstep(.66,.87,cutPhase);
    float reload=1.-smoothstep(.865,1.,cutPhase);
    float cut=smoothstep(.555,.737,cutPhase)*reload;
    // A single damped displacement belongs to both jaw, saddle and workpiece.
    float age=max(0.,cutPhase-.575);
    jawRing=cut*exp(-24.*age)*sin(age*87.);
    sawAmount=smoothstep(.15,.82,m);
    jawSpace=sawAmount*(.47+.14*shape)*(cut+.16*jawRing);
    wheelRadius=.805+.055*shape;
    wheelHeight=2.02-(2.02+.18)*plunge*release;
    heldDepth=2.02-(2.02+.18)*plunge*reload;
}
float oreField(vec3 s){
    float r=length(s/vec3(1.05,.73,.75))-.89;
    r+=.059*sin(5.6*s.x+1.45*s.z)*cos(5.1*s.y-.97*s.x)+.030*cos(11.2*s.z+4.2*s.y)*sin(6.7*s.x);
    r=max(r,dot(s,normalize(vec3(.62,.67,-.3)))-.76);
    return .72*max(r,dot(s,normalize(vec3(-.73,.24,.64)))-.77);
}
vec3 grainFrame(vec3 p,float side){
    vec3 s=p-seat;
    s.x-=side*jawSpace;
    s.y+=jawSpace*.20;
    s.xy=rot(-side*jawSpace*.185)*s.xy;
    return s;
}
vec2 station(vec3 p,float m,float t){
    float side=p.x<seat.x?-1.:1.;
    vec3 s=grainFrame(p,side);
    float rock=oreField(s),plane=-side*s.x;
    float bite=wheelRadius*wheelRadius-sq(s.z+.015);
    // Kerf exists only above the wheel's reached circumference. At preload
    // with closed jaws a continuous outer surface spans the future cut.
    float depth=heldDepth-sqrt(max(0.,bite));
    float kerf=sawAmount*(.028+.007*snare);
    float reached=min(kerf-abs(s.x),min(s.y-depth,bite));
    float gap=jawSpace>.0001?plane:-3.;
    float interior=max(gap,reached);
    vec2 hit=vec2(max(rock,interior),interior>rock?2.:1.);
    float lift=mix(-.68,-1.06,m);
    vec3 bowl=p-vec3(seat.x,lift,seat.z);
    float r=length(bowl.xz), outer=max(r-(1.16+.31*bowl.y),abs(bowl.y)-.28);
    float inner=max(r-(1.03+.46*bowl.y),-bowl.y-.17);
    hit=nearer(hit,vec2(max(outer,-inner),3.));
    hit=nearer(hit,vec2(length(vec2(r-1.235,bowl.y-.237))-.060,4.));
    // Continuous load path from drum to tapered, bolted pedestal and floor.
    vec3 foot=p-vec3(seat.x,-1.35,seat.z);
    hit=nearer(hit,vec2(cylinderY(foot,.56+.17*smoothstep(-.24,.34,foot.y),.46),6.));
    hit=nearer(hit,vec2(cylinderY(foot+vec3(0,.36,0),.91,.12),4.));
    if(m>.01) {
        // V saddles surround the charge and slide out with its severed pieces.
        vec3 saddle=p-vec3(seat.x+side*(.50+jawSpace),-.60-jawSpace*.2,seat.z);
        saddle.xy=rot(-side*.23)*saddle.xy;
        hit=nearer(hit,vec2(boxD(saddle,vec3(.29,.17,.42)*sawAmount)-.04*sawAmount,6.));
        vec3 leg=p-vec3(seat.x+side*(.48+jawSpace*.78),-.95,seat.z);
        hit=nearer(hit,vec2(cylinderY(leg,.17*sawAmount,.36*sawAmount),4.));
        // Thin mounted radial blade with toothed stock, and a cast yoke at its rear.
        vec3 disc=p-vec3(seat.x,wheelHeight+seat.y,seat.z-.015);
        float rad=length(disc.yz),angle=atan(disc.y,disc.z+.00001);
        float teeth=.028*smoothstep(-.25,.62,cos(42.*angle-6.1*t));
        float blade=max(abs(disc.x)-.025,rad-(wheelRadius+teeth)*sawAmount);
        blade=max(blade,.091*sawAmount-rad);
        hit=nearer(hit,vec2(blade,5.));
        hit=nearer(hit,vec2(cylinderY(vec3(disc.y,disc.x+.14*sawAmount,disc.z),.105*sawAmount,.19*sawAmount),4.));
        vec3 arm=p-vec3(seat.x-.33,wheelHeight+seat.y+.14,-.54);
        arm.yz=rot(.26)*arm.yz;
        hit=nearer(hit,vec2(boxD(arm,vec3(.126,.159,.65)*sawAmount)-.052*sawAmount,6.));
        vec3 post=p-vec3(seat.x-.38,-.11,-1.03);
        hit=nearer(hit,vec2(cylinderY(post,.145*sawAmount,1.72*sawAmount),4.));
    }
    return hit;
}
vec3 normalAt(vec3 p,float m,float t) {
    float e=.0019,d=station(p,m,t).x;
    return normalize(vec3(station(p+vec3(e,0.,0.),m,t).x-d,station(p+vec3(0.,e,0.),m,t).x-d,station(p+vec3(0.,0.,e),m,t).x-d));
}
void main(){
    vec2 uv=frame();float t=motionClock,m=smoothstep(.04,.97,opposite);
    carriage(t,m);
    vec3 eye=vec3(2.47+.10*width,1.25+.11*m,3.63-.16*shape);
    vec3 aim=vec3(-.14,-.21,.02),front=normalize(aim-eye),right=normalize(cross(front,vec3(0,1,0))),up=cross(right,front);
    vec3 ray=normalize(front+(right*uv.x+up*uv.y)*.375);
    vec3 flame=paint(.050+accentHue,.88,1.0),ice=paint(.54+bodyHue,.34,.83);
    vec3 rust=paint(.059+bodyHue,.58,.37),graphite=paint(.602+bodyHue,.21,.27);
    vec3 col=(vec3(.028,.033,.035)+rust*.19)*( .47+.56*cloud(uv*3.6+vec2(.025*t,0.)));
    float floorT=ray.y<-.001?(-1.82-eye.y)/ray.y:60.;
    float travel=1.35,hazeT=travel;vec2 h=vec2(1.,0.);
    for(int i=0;i<92;++i){h=station(eye+ray*travel,m,t);if(h.x<.0025 || travel>min(10.,floorT))break;travel+=max(.002,h.x*.78);}
    float contact=smoothstep(.25,.34,cutPhase)*(1.-smoothstep(.53,.595,cutPhase))*sawAmount;
    vec3 lamp=normalize(vec3(-.54,.81,.65));
    if(travel<min(10.,floorT) && h.x<.0045){
        vec3 p=eye+ray*travel,n=normalAt(p,m,t),halfway=normalize(lamp-ray);
        float nd=max(0.,dot(n,lamp)),sp=max(0.,dot(n,halfway));
        float ao=.4+.6*sat(station(p+n*.13,m,t).x/.13);
        float shadow=1.; for(int j=1;j<=5;++j){float l=.045*float(j*j);shadow=min(shadow,sat(6.*station(p+lamp*l,m,t).x/l));}
        float light=.14+.85*nd*(.22+.78*shadow);
        float side=p.x<seat.x?-1.:1.; vec3 s=grainFrame(p,side);
        if(h.y<2.5){
            float rough=cloud(s.xy*5.+s.zy*2.), fleck=noiseField(s.xz*38.+s.xy*8.+rough*3.);
            float crack=exp(-sq((rough+.085*fleck-.57)/.034));
            float silicate=exp(-sq((rough+.09*fleck-.46)/.049));
            vec3 crust=mix(graphite*.76,rust*1.29,rough)*(.73+.58*fleck);
            crust+=mix(ice,vec3(.88,.72,.51),.62)*(.16+.39*silicate)*smoothstep(.12,.77,rough);
            float sideKey=max(0.,dot(n,normalize(vec3(.63,.36,-.68))));
            col=crust*(light+.22*sideKey)*ao+ice*pow(sp,20.)*(.25+.19*detail);
            col+=flame*.25*(1.-m)*max(0.,-n.y+.29)+ice*.16*sideKey*smoothstep(.30,.81,fleck);
            col+=flame*crack*(1.-m*.88)*(.31+.31*bass);
            if(h.y>1.5){float striation=.5+.5*cos(51.*s.y+11.*sin(2.*s.z)+6.*rough);
                col=mix(rust*.75,ice*.91,.35+.41*striation)*(.42+.58*light)+ice*pow(sp,30.)*.67;}
            float reach=wheelHeight-sqrt(max(0.,sq(wheelRadius)-sq(s.z+.015)));
            float kerf=exp(-sq(s.x/.074)-sq((s.y-reach)/.17));
            col+=mix(flame,vec3(1.36,.87,.47),.51)*kerf*contact*(2.4+.92*kick);
        }else if(h.y<3.5){
            float a=atan(p.z-seat.z,p.x-seat.x), lining=.5+.5*cos(27.*a+.9*sin(p.y*14.));
            col=mix(graphite*.75,rust*1.43,lining)*(.22+.97*light)*ao;
            col+=flame*exp(-sq((p.y+.59+.36*m)/.19))*(1.-.83*m)*(.29+.26*snare);
        }else if(h.y>4.5 && h.y<5.5){
            vec2 blade=p.yz-vec2(wheelHeight+seat.y,seat.z-.015);float rr=length(blade);
            float brush=.86+.11*sin(rr*224.+noiseField(blade*68.)*1.7);
            float hole=.5+.5*cos(11.*atan(blade.x,blade.y+.0001)-2.5*t);
            float sector=.5+.5*cos(2.*atan(blade.x,blade.y+.0001)+.68);
            col=ice*(.24+.53*light+.34*pow(sector,3.))*brush+ice*pow(sp,46.)*.83;
            col*=1.-.62*exp(-sq((rr-.55)/.055))*smoothstep(.65,.94,hole);
            col+=flame*contact*exp(-sq((rr-wheelRadius)/.044))*smoothstep(.15,.77,-blade.x/wheelRadius)*1.5;
        }else{
            float pocks=noiseField(p.xy*43.+p.z*16.);
            col=mix(graphite,rust*1.42,.22+.28*pocks)*(.15+1.04*light)*ao;
            col+=ice*pow(sp,24.)*(.26+.15*hats)+flame*.14*(1.-m)*sat(-n.y+.3);
        }
        hazeT=travel;
    }else if(floorT<50.){
        vec3 floorP=eye+floorT*ray;
        float shadow=exp(-.8*dot(floorP.xz-seat.xz,floorP.xz-seat.xz));
        col=mix(col,(graphite*.23+rust*.14)*(.55+.45*cloud(floorP.xz*3.))*(1.-.84*shadow),exp(-.06*floorT));
        hazeT=floorT;
    }else hazeT=30.;
    // Sparks originate where the near circumference meets the front rock face.
    // Tracers move ballistically away from this one point and disappear in front
    // of any jaw that occludes them.
    if(contact>.001){
        float zFront=.51;float hotY=wheelHeight-sqrt(max(.0,sq(wheelRadius)-sq(zFront)));
        vec3 source=seat+vec3(.032,hotY,zFront-.015);
        for(int i=0;i<16;++i){
            float fi=float(i),seed=hash(vec2(fi,4.2)),age=fract(.89*t+fi*.618)*.77;
            vec3 vel=vec3((seed-.28)*1.8,.33+1.22*hash(vec2(fi,3.1)),.5+1.58*seed);
            vec3 pos=source+vel*age-vec3(0,1.6,0)*age*age;
            vec3 d=pos-eye;float z=dot(d,front);if(z>hazeT+.10 || z<.10)continue;
            vec2 xy=vec2(dot(d,right),dot(d,up))/(.375*z);
            vec2 trail=normalize(vec2(dot(vel-vec3(0,3.2*age,0),right),dot(vel-vec3(0,3.2*age,0),up))+.0001);
            vec2 off=uv-xy;float along=clamp(dot(off,trail),-.017,.0);
            float dist=length(off-trail*along);
            col+=(flame+vec3(.20,.14,.055))*contact*(1.-age/.80)*exp(-sq(dist/(.0027+.0017*seed)))*(.65+.62*kick);
        }
    }
    gl_FragColor=finish(col);
}
