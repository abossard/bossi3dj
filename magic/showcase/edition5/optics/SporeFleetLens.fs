/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Sailing Seeds and Rootfall. Spinning winged seeds settle, split and produce their first roots.",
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

float inside(float d,float px) { return 1.0-smoothstep(-px,px,d); }

float segment(vec2 p,vec2 a,vec2 b,out float u) {
    vec2 line=b-a;
    u=sat(dot(p-a,line)/max(0.000001,dot(line,line)));
    return length(p-a-line*u);
}

vec2 frame() { return (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y; }

vec4 finish(vec3 col) {
    return vec4(clamp(pow(max(vec3(0.0),col),vec3(0.85)),0.0,1.0),1.0);
}

// A samara's asymmetric sail, its central keel and its forked radicle all
// grow from the same hilum. The central seam opens as the seed settles.
void rootlet(inout vec3 col,vec2 q,vec2 attach,float side,float len,float t,float seed,
             vec3 ivory,float px,float abundance) {
    float down=attach.y-q.y;
    if(down< -px || down>len+px || len<.002)return;
    float u=sat(down/len);
    float axis=attach.x+side*(.090*sin(5.9*u+seed)+.12*u)+.071*u*sin(8.6*u-t*.42);
    float root=inside(abs(q.x-axis)-mix(.025,.0024,u),px);
    col=mix(col,ivory*(.56+.29*sin(u*3.4+seed)),root*(1.-smoothstep(.91,1.,u)));
    for(int i=0;i<5;++i){
        float n=float(i),v=(n+.72)/5.8;
        float x=attach.x+side*(.090*sin(5.9*v+seed)+.12*v)+.071*v*sin(8.6*v-t*.42);
        vec2 a=vec2(x,attach.y-v*len);
        vec2 b=a+vec2(side*(.06+.12*abundance),-.10-.045*sin(seed+n));
        float h;float d=segment(q,a,b,h);
        col=mix(col,ivory*.61,inside(d-mix(.005,.001,h),px)*.76);
    }
}
void samara(inout vec3 col,vec2 p,vec2 at,float size,float bank,float seed,float m,float t,
            vec3 gold,vec3 hull,float px) {
    vec2 q=rot(bank)*(p-at)/size;
    float aa=px/size;
    if(abs(q.x)>1.38 || q.y>1.17 || q.y< -1.44)return;
    float grow=smoothstep(.33,.95,m);
    rootlet(col,q,vec2(-.09,-.09),-1.,grow*(.87+.31*structure),t,seed,gold,aa,detail);
    rootlet(col,q,vec2(.08,-.07),1.,grow*(.54+.22*bass),t,seed+.80,gold,aa,detail);
    // One longer sail catches the light. The smaller opposing cotyledon
    // starts nearly edge-on and unfolds as the capsule splits.
    for(int j=0;j<2;++j){
        float side=j==0?-1.:1.;
        float openness=j==0?1.:.20+.80*grow;
        vec2 leaf=rot(side*(.33+.42*grow+.13*sin(t*.45+seed)))*q;
        float len=(j==0?1.02:.74)*(.85+.19*shape);
        float u=(side*leaf.x-.065)/len;
        if(u>0. && u<1.){
            float curve=.048+.44*sin(1.85*u)+.13*u*u*sin(seed+.39*t);
            float widest=(.16+.16*structure)*openness*pow(sin(3.14159*u),.76);
            float v=(leaf.y-curve)/max(.009,widest);
            float notch=.069*sin(17.2*u+seed)+.035*cos(37.*u+seed);
            float membrane=inside(abs(v)-1.-notch,aa/max(.006,widest));
            float rib=exp(-sq((v+.14*sin(3.4*u))/.10));
            float shoot=fract(u*13.+.87*abs(v)+.09*sin(5.*v+seed));
            float veins=exp(-sq((shoot-.49)/.12));
            float cells=noiseField(vec2(27.*u,7.7*v)+seed);
            vec3 sap=mix(hull,gold,.31+.32*cells+.10*grow);
            float facing=.44+.50*sat(.52-.52*v+.28*sin(4.7*u+seed));
            vec3 skin=sap*facing+gold*(.21*rib+.17*veins*detail);
            skin+=gold*exp(-sq((abs(v)-.91)/.064))*(.19+.24*hats);
            col=mix(col,skin,membrane*(.78+.17*rib));
        }
    }
    // The pearly kernel becomes visible only between the two separating valves.
    vec2 center=vec2(0.0,-.025);
    vec2 embryo=(q-center)/vec2(.158,.223);
    float rr=dot(embryo,embryo);
    if(rr<1. && grow>.04){
        float z=sqrt(1.-rr);
        col=mix(col,gold*(.52+.42*z)+vec3(.12,.08,.035)*energy,inside(sqrt(rr)-1.,aa/.15)*grow);
    }
    for(int h=0;h<2;++h){
        float side=h==0?-1.:1.;
        vec2 shell=rot(side*.42*grow)*(q-vec2(side*(.055+.12*grow),0.));
        vec2 ellipse=shell/vec2(.112,.265+.023*kick);
        float r=length(ellipse);
        if(r<1.+aa/.1){
            float z=sqrt(max(0.,1.-min(1.,r*r)));
            float vein=.5+.5*cos(17.*ellipse.x+2.3*sin(4.1*ellipse.y));
            float sheen=pow(max(0.,dot(normalize(vec3(ellipse,z)),normalize(vec3(-.52,.64,.66)))),11.);
            col=mix(col,hull*(.22+.45*z+.12*vein)+gold*sheen*(.45+.20*snare),
                    inside(r-1.,aa/.11));
        }
    }
}
void main(){
    vec2 p=frame();float t=motionClock*.39,m=smoothstep(.035,.97,opposite),px=2./RENDERSIZE.y;
    p+=vec2(.10*(width-.5),.028*sin(t*.21));
    vec3 oldGold=paint(.096+accentHue,.70,.91),copper=paint(.043+bodyHue,.72,.65);
    vec3 sprout=paint(.272+accentHue,.61,.83),bark=paint(.129+bodyHue,.69,.47);
    vec3 gold=mix(oldGold,sprout,.75*m),hull=mix(copper,bark,m);
    float mist=cloud(p*vec2(1.5,4.1)+vec2(.11*t,.17));
    float glow=exp(-.53*sq(p.x+.75)-.62*sq(p.y-.46));
    vec3 col=mix(paint(.565+bodyHue,.59,.36),oldGold*.69,.58*glow)*(.43+.41*mist);
    float bank=-.66+.08*sin(p.x*2.)+.08*cloud(vec2(2.2*p.x,.12*t));
    float soil=cloud(p*vec2(5.4,11.2)+mist);
    float bed=inside(p.y-bank-.33*m,px*2.);
    col=mix(col,bark*(.10+.40*soil),bed*(.36+.64*m));
    samara(col,p,vec2(1.27+.12*sin(t*.49),.51-.57*m+.09*cos(t*.53)),.44,
           -1.04+.19*cos(t*.43),.7,m,t,gold*.66,hull*.66,px);
    samara(col,p,vec2(-1.39+.11*cos(t*.66),.35-.43*m+.095*sin(t*.46)),.49,
           .72+.37*sin(t*.28),3.1,m,t,gold*.65,hull*.58,px);
    samara(col,p,vec2(.64+.15*sin(t*.43),-.25+.10*cos(t*.34)),.79,
           -.48+.17*cos(t*.39)+.42*m,6.4,m,t,gold*.85,hull*.88,px);
    samara(col,p,vec2(-.35+.13*sin(t*.30),.09-.21*m+.09*cos(t*.31)),1.25,
           .38+.23*sin(t*.26)-.38*m,1.8,m,t,gold,hull,px);
    gl_FragColor=finish(col);
}
