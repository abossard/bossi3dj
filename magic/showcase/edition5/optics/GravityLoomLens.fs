/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A crank feeds a powered Jacquard mill. Releasing its brake leaves a pale silk sheet hanging from two fixed pins and a calibration load.",
 "CREDIT": "Original procedural artwork for Night Orchard by Codex.",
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

const float PI=3.14159265;
const float TAU=6.28318531;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
mat2 spin(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float hash21(vec2 p){vec3 h=fract(vec3(p.xyx)*.1031);h+=dot(h,h.yzx+31.32);return fract((h.x+h.y)*h.z);}
float noiseField(vec2 p){vec2 k=floor(p),u=fract(p);u=u*u*(3.-2.*u);
    return mix(mix(hash21(k),hash21(k+vec2(1.,0.)),u.x),mix(hash21(k+vec2(0.,1.)),hash21(k+1.),u.x),u.y);}
float fb(vec2 p){return .55*noiseField(p)+.29*noiseField(spin(.59)*p*2.18+7.1)+.16*noiseField(p*4.93-3.41);}
vec3 dye(vec3 c,float h){vec3 axis=vec3(.57735027);float a=TAU*h;
    return max(vec3(0.),c*cos(a)+cross(axis,c)*sin(a)+axis*dot(axis,c)*(1.-cos(a)));}
struct Hit{float t;vec3 n;float mat;vec2 uv;};
void recordHit(float t,vec3 n,float m,vec2 uv,inout Hit h){
    if(t>.003 && t<h.t){h.t=t;h.n=n;h.mat=m;h.uv=uv;}
}
void box(vec3 ro,vec3 rd,vec3 at,vec3 extent,float mat,inout Hit h){
    vec3 dir=sign(rd+1.e-8)*max(abs(rd),vec3(.00001));
    vec3 a=(at-extent-ro)/dir,b=(at+extent-ro)/dir,lo=min(a,b),hi=max(a,b);
    float t=max(lo.x,max(lo.y,lo.z));if(t<=.003 || t>=h.t || t>min(hi.x,min(hi.y,hi.z)))return;
    vec3 face=normalize(-sign(rd)*step(vec3(t-.00001),lo));
    vec3 q=ro+t*rd-at;
    // Curved reflected edge at the junction of the cast faces.
    vec3 edge=smoothstep(extent-vec3(.022),extent,max(abs(q),vec3(0.)))*sign(q);
    recordHit(t,normalize(face+.38*edge),mat,abs(face.y)>.5?q.xz:(abs(face.z)>.5?q.xy:q.zy),h);
}
void shaft(vec3 ro,vec3 rd,vec3 a,vec3 b,float radius,float m,inout Hit h){
    vec3 span=b-a;float len=length(span);vec3 axis=span/len,q=ro-a;float u=dot(q,axis),w=dot(rd,axis);
    vec3 v=rd-w*axis,o=q-u*axis;float aa=max(.00001,dot(v,v)),bb=dot(o,v),disc=bb*bb-aa*(dot(o,o)-radius*radius);
    if(disc>=0.){float t=(-bb-sqrt(disc))/aa,y=u+t*w;
        if(t>.003 && t<h.t && y>0. && y<len){vec3 n=normalize(o+t*v);
            vec3 e=normalize(cross(axis,abs(axis.y)>.91?vec3(0.,0.,1.):vec3(0.,1.,0.)));
            float phi=atan(dot(n,cross(axis,e)),dot(n,e)+.000001);
            recordHit(t,n,m,vec2(y,phi),h);}}
    if(abs(w)>.00001){float y=w<0.?len:0.,t=(y-u)/w;vec3 delta=o+t*v;
        if(t>.003 && t<h.t && dot(delta,delta)<radius*radius)recordHit(t,w<0.?axis:-axis,m,delta.xy+delta.z*.43,h);}
}
vec3 metalSurface(vec3 p,vec3 n,vec3 rd,vec3 base,vec3 key,float shadow,float rough){
    float diffuse=max(0.,dot(n,key)),sky=sat(.44+.55*n.y),edge=pow(1.-sat(dot(-rd,n)),4.);
    vec3 r=reflect(rd,n);
    float softbox=exp(-sq((r.x+.42*r.z+.36)/(.09+.16*rough)))*smoothstep(-.30,.62,r.y);
    float strip=exp(-sq((r.y+.44*r.z-.16)/(.029+.07*rough)))*smoothstep(-.62,.62,r.x);
    float shine=pow(sat(dot(n,normalize(key-rd))),mix(100.,18.,rough));
    float grain=noiseField(p.xy*68.+p.z*12.);
    return base*(.16+.27*sky+.72*diffuse*shadow)*(.91+.12*grain)+
      (mix(base,vec3(.94,.97,1.),.46))*(softbox*.72+strip*.58+shine*(.79+.16*hats))*shadow
      +vec3(.20,.26,.31)*edge;
}
vec3 printLight(vec3 c){return pow(max(c,vec3(0.))/(.78+max(c,vec3(0.))*.55),vec3(.82));}
// Both looks use the same edge binding. The brake drum pays out the body of
// the cloth; the two suspending pins remain at the upper corners of the sheet.
vec3 silkPoint(float u,float v,float m,float t){
    float x=(2.*u-1.)*(1.46+.18*shape);
    float wave=sin(PI*u),lat=sin(PI*v);
    float pulse=sin(4.3*v-1.07*t+.42*sin(4.0*u));
    float lift=.045*lat*wave*pulse*(.56+.58*bass);
    vec3 working=vec3(x,.45+.59*v+.073*lat+lift,-.93+1.95*v);
    // The leading edge of the woven cloth stays wrapped over the rotating beam.
    float radius=.407,wrap=clamp(v/.15,0.,1.)*1.56;
    if(v<.15)working.yz=vec2(.04+radius*sin(wrap),-.92-radius*cos(wrap));
    else working.yz=vec2(.454+.590*(v-.15)/.85+lift,-.92+1.90*(v-.15)/.85);
    float loadX=.55+.089*sin(t*.41);
    float load=exp(-sq((u-loadX)/.25)),release=.20+.68*structure;
    float sag=release*wave*(.33+.67*load)*(.55+.45*(1.-v));
    float crease=u-mix(loadX,0.,v);
    float ridge=exp(-sq(crease/(.052+.105*v)))*sin(PI*(.05+.88*v));
    float trough=exp(-sq((crease-.19)/(.11+.10*v)))*lat;
    vec3 loose=vec3(x+.094*wave*lat*sin(5.7*v+.37*t),
                    mix(-.47,.87,v)-sag+(1.-v)*.045*pulse-.20*trough*release,
                    -.52+.40*v+.24*wave*lat*sin(2.9*v-.43*t)
                    -(.30+.34*release)*ridge+(.18+.20*release)*trough
                    +.064*sin(14.*u+.41*t)*lat*wave);
    return mix(working,loose,smoothstep(.13,1.,m));
}
void sheetTri(vec3 ro,vec3 rd,vec3 a,vec3 b,vec3 c,vec2 ta,vec2 tb,vec2 tc,inout Hit h){
    vec3 ab=b-a,ac=c-a,v=cross(rd,ac);float det=dot(ab,v);if(abs(det)<1.e-6)return;
    vec3 s=ro-a;float u=dot(s,v)/det;if(u<0.||u>1.)return;
    vec3 w=cross(s,ab);float v2=dot(rd,w)/det;if(v2<0.||u+v2>1.)return;
    float t=dot(ac,w)/det;
    recordHit(t,normalize(cross(ab,ac))*sign(det),20.,ta*(1.-u-v2)+tb*u+tc*v2,h);
}
void textile(vec3 ro,vec3 rd,float m,float t,inout Hit h){
    // The four surface intersections per broad strip follow the descending
    // load; the yarn relief and moving material coordinates are finer than the mesh.
    for(int j=0;j<10;++j){
        float v=float(j)/10.,vn=(float(j)+1.)/10.;
        vec3 a=silkPoint(0.,v,m,t),b=silkPoint(0.,vn,m,t);
        for(int i=0;i<20;++i){
            float u=float(i)/20.,un=(float(i)+1.)/20.;
            vec3 c=silkPoint(un,v,m,t),d=silkPoint(un,vn,m,t);
            sheetTri(ro,rd,a,c,b,vec2(u,v),vec2(un,v),vec2(u,vn),h);
            sheetTri(ro,rd,b,c,d,vec2(u,vn),vec2(un,v),vec2(un,vn),h);a=c;b=d;
        }
    }
}
vec3 textileLight(vec3 backdrop,Hit h,vec3 rd,float m,float t){
    vec2 uv=h.uv;float u=uv.x,v=uv.y;
    // Pick an over- or under-crossing, and shade a cylindrical ribbon at that pick.
    float feed=.076*t*(1.-m)+.010*sin(t*.61)*m;
    vec2 loom=vec2(u*mix(66.,112.,m),(v-feed)*mix(46.,96.,m));
    vec2 screen=max(fwidth(loom),vec2(.0001));
    vec2 cell=floor(loom),d=abs(fract(loom)-.5);
    vec2 yarn=1.-smoothstep(vec2(.33)-screen*.34,vec2(.42)+screen*.34,d);
    float upper=mod(cell.x+cell.y,2.);
    float lineX=yarn.x*(1.-yarn.y*(1.-upper));
    float lineY=yarn.y*(1.-yarn.x*upper);
    float openness=1.-smoothstep(.46+.16*m,.62+.23*m,v);
    lineY*=mix(openness,1.,m);
    float cloth=sat(lineX+lineY);
    float across=sin(u*8.4-4.32*v+.12*t);
    float bird=sin((v-feed)*30.+8.*sin(12.*u)+2.6*across);
    float band=smoothstep(-.20,.25,bird)*(.57+.43*cos(11.*u-8.*v));
    float binding=1.-smoothstep(.052,.084,abs(fract((4.5+4.*detail)*u+.17*sin((v-feed)*11.))-.5));
    band=mix(band,.93,binding*.83);
    vec3 copper=dye(vec3(.83,.28,.061),bodyHue),blue=dye(vec3(.054,.39,.40),accentHue);
    vec3 warp=mix(blue,copper,band*.79),weft=mix(copper,vec3(.90,.66,.29),(.60+.40*across)*.75);
    float transverse=sat(.43+.52*cos(TAU*(fract(loom.x)-.5)));
    float lengthwise=sat(.46+.47*cos(TAU*(fract(loom.y)-.5)));
    float veil=fb(uv*vec2(26.,4.8)+3.9*vec2(sin(v*2.8),u));
    vec3 silk=dye(mix(vec3(.42,.48,.51),vec3(.92,.89,.76),veil),.23*bodyHue);
    warp=mix(warp,silk,m);weft=mix(weft,silk*.76,m);
    vec3 lit=(warp*lineX*(.62+.38*transverse)+weft*lineY*(.62+.38*lengthwise))/max(.08,lineX+lineY);
    float silkMix=smoothstep(.30,.98,m);
    float loadX=.55+.089*sin(t*.41);
    float crease=u-mix(loadX,0.,v),ridgeWidth=.023+.038*v;
    float ridge=exp(-sq((crease+.013)/ridgeWidth))*sin(PI*(.08+.80*v));
    float shadowFold=exp(-sq((crease-.093)/(.055+.047*v)))*sin(PI*(.08+.82*v));
    float twill=.5+.5*cos(15.*u+2.1*sin(5.3*v-.20*t));
    // Evaluate the smooth physical surface at the actual yarn coordinate.
    // Adjacent rasterized triangles therefore share a continuous optical normal.
    const float eps=.0016;
    vec3 du=silkPoint(u+eps,v,m,t)-silkPoint(u-eps,v,m,t);
    vec3 dv=silkPoint(u,v+eps,m,t)-silkPoint(u,v-eps,m,t);
    vec3 geometric=normalize(cross(du,dv));
    if(dot(geometric,rd)>0.)geometric=-geometric;
    vec3 n=normalize(geometric+.029*silkMix*vec3(twill-.5,0.,sin(14.*u+.19*t)));
    vec3 lamp=normalize(vec3(-.43,.77,-.46));
    float facing=.43+.61*abs(dot(n,lamp)),skim=pow(1.-abs(dot(rd,n)),2.5);
    float gloss=pow(sat(dot(normalize(lamp-rd),n)),14.);
    lit*=facing*(.86+.14*veil);lit+=silk*(.14*skim+gloss*(.44+.38*hats));
    // Subpixel fibrils change the reflected lobe; bulk silk is closed, with
    // a narrow tensile reflection interrupted where slack buckles beside it.
    vec3 satin=silk*(.15+.66*facing+.061*veil+.047*twill)*
                (1.-.64*shadowFold);
    satin+=vec3(.84,.89,.88)*(ridge*(.62+.28*structure+.09*hats)
                      +.30*gloss+.17*skim);
    lit=mix(lit,satin,silkMix);
    float hem=exp(-sq(min(min(u,1.-u),min(v,1.-v))/.012));
    lit+=mix(copper,silk,m)*hem*.19;
    float wave=exp(-sq((v-fract(.21*t+.18*u))/(.019+.030*kick+.014*snare)));
    lit+=mix(blue,silk,m)*wave*(.05+.43*snare)*cloth;
    float opacity=mix(cloth,mix(.86,.99,ridge),silkMix);
    return mix(backdrop,lit,opacity);
}
float drivePhase(float t){return 1.76*t+.13*sin(1.76*t)+.43*kick+.13*bass;}
void wheel(vec3 ro,vec3 rd,float x,vec2 yz,float radius,float t,inout Hit h){
    vec3 shaftAt=vec3(x,yz);shaft(ro,rd,shaftAt-vec3(.11,0.,0.),shaftAt+vec3(.20,0.,0.),.12,4.,h);
    // A pierced flywheel carries the connecting rod on a real eccentric pin.
    for(int j=0;j<8;++j){
        float a=TAU*float(j)/8.+t;vec3 spoke=vec3(0.,cos(a),sin(a));
        shaft(ro,rd,shaftAt+spoke*.085,shaftAt+spoke*radius,.035,2.,h);
    }
    if(abs(rd.x)>.00001){
        for(int j=0;j<2;++j){
            float xx=x+float(j)*.087,dt=(xx-ro.x)/rd.x;vec2 xy=(ro+dt*rd).yz-yz;
            float rr=length(xy);
            if(rr<radius+.057 && rr>radius-.087)
                recordHit(dt,vec3(rd.x>0.?-1.:1.,0.,0.),3.,vec2(rr,atan(xy.y,xy.x+.0001)-t),h);
        }
    }
}
void mechanism(vec3 ro,vec3 rd,float t,float m,inout Hit h){
    float ph=drivePhase(t),withdraw=smoothstep(.35,1.,m)*3.65;
    vec3 move=vec3(0.,-.69*m,withdraw),o=ro-move;
    for(int j=0;j<2;++j){
        float side=2.*float(j)-1.,x=side*1.74;
        box(o,rd,vec3(x,-.28,.06),vec3(.105,.107,1.45),1.,h);
        box(o,rd,vec3(x,-.58,-.96),vec3(.116,.62,.125),1.,h);
        box(o,rd,vec3(x,-.07,.98),vec3(.105,.99,.132),1.,h);
        shaft(o,rd,vec3(x,-.92,-.80),vec3(x,.51,.98),.055,2.,h);
        box(o,rd,vec3(x,-.99,.04),vec3(.14,.07,1.20),2.,h);
        box(o,rd,vec3(x,.16,-.87),vec3(.16,.19,.19),1.,h);
    }
    shaft(o,rd,vec3(-1.94,.04,-.92),vec3(1.92,.04,-.92),.393,7.,h);
    shaft(o,rd,vec3(-1.86,.58,.97),vec3(1.97,.58,.97),.453,7.,h);
    shaft(o,rd,vec3(-1.91,-.41,.41),vec3(2.08,-.41,.41),.115,4.,h);
    for(int j=0;j<4;++j){
        float x=-1.78+.057*float(j);shaft(o,rd,vec3(x,.04,-.92),vec3(x+.025,.04,-.92),.408,3.,h);
    }
    vec2 hub=vec2(-.30,.26);wheel(o,rd,1.91,hub,.73,ph,h);
    vec3 pin=vec3(2.035,hub+vec2(cos(ph),sin(ph))*.49);
    shaft(o,rd,pin-vec3(.06,0.,0.),pin+vec3(.11,0.,0.),.071,3.,h);
    float reedZ=.17+(.085+.12*structure)*cos(ph)-.19*snare,reedY=.54+(.093+.17*bass)*sin(ph);
    shaft(o,rd,pin+vec3(.076,0.,0.),vec3(1.91,reedY,reedZ),.060,3.,h);
    box(o,rd,vec3(0.,reedY+.21,reedZ),vec3(1.75,.047,.045),2.,h);
    for(int j=0;j<26;++j){
        float x=-1.58+3.16*float(j)/25.;
        float y=reedY+.09*sin(ph+PI*mod(float(j),2.));
        shaft(o,rd,vec3(x,y+.18,reedZ),vec3(x,y-.08,reedZ-.013),.009,4.,h);
    }
    float shuttleX=1.47*sin(ph);
    box(o,rd,vec3(shuttleX,.51+.04*cos(ph),-.015),vec3(.205,.058,.069),3.,h);
    // Pinned binding and one slotted weight remain fixed to the real sheet.
    for(int j=0;j<2;++j){
        float u=float(j);vec3 peg=silkPoint(u,1.,m,t);
        shaft(ro,rd,peg-vec3(0.,.02,.09),peg+vec3(0.,.06,-.13),.083,2.,h);
    }
    if(m>.006){
        float loadX=.55+.089*sin(.41*t);vec3 knot=silkPoint(loadX,0.,m,t);
        vec3 end=knot+vec3(.05*sin(.49*t),-.15-.17*structure,-.015)*m;
        shaft(ro,rd,knot,end,.010,4.,h);
        shaft(ro,rd,end,end-vec3(.0,.19*m,.0),.073*m,3.,h);
        shaft(ro,rd,end-vec3(.0,.095*m,.0),end-vec3(.0,.12*m,.0),.080*m,2.,h);
    }
}
vec3 millRoom(vec3 ro,vec3 rd,float m,float t){
    vec3 cool=dye(vec3(.10,.20,.22),bodyHue),gold=dye(vec3(.51,.29,.13),accentHue);
    float z=(6.8-ro.z)/max(.02,rd.z);vec3 wall=ro+rd*z;
    float shafts=exp(-sq((wall.x+.22*wall.y-2.8)/.51))+.57*exp(-sq((wall.x+.22*wall.y-1.2)/.31));
    float slats=.58+.42*smoothstep(-.64,.52,cos(wall.y*9.4));
    float fleck=fb(wall.xy*.7);
    vec3 room=cool*(.27+.26*fleck)+gold*shafts*slats*.71;
    if(rd.y<-.012){float dt=(-1.2-ro.y)/rd.y;vec3 p=ro+dt*rd;
        if(dt<z){float seam=exp(-sq((fract(p.x*.43)-.5)/.009));
            room=cool*(.25+.28*fb(p.xz*vec2(.62,2.7))+.14*seam)+gold*.095*shafts;}}
    return mix(room,vec3(.023,.034,.042)*(.78+.5*fleck),m*.82);
}
void main(){
    float t=motionClock,m=smoothstep(.014,.97,opposite);
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    vec3 ro=mix(vec3(2.66,1.56,-3.75),vec3(.72,.29,-3.64),m);
    ro.x+=.21*(width-.5)+.083*sin(t*.13)+.29*(structure-.5)*(1.-m);
    vec3 aim=mix(vec3(.02,.20,.12),vec3(.02,-.12,-.45),m);
    vec3 f=normalize(aim-ro),s=normalize(cross(vec3(0.,1.,0.),f)),up=cross(f,s);
    vec3 rd=normalize(f+(s*p.x+up*p.y)*mix(.407,.419,m));
    vec3 backdrop=millRoom(ro,rd,m,t),key=normalize(vec3(-.60,.83,-.45));
    Hit h;h.t=100.;h.n=key;h.mat=0.;h.uv=vec2(0.);
    if(m<.98){
        // Two receding production bays, overhead line shaft, and broad fixed
        // stanchions give the moving front reed a scale and a stationary reference.
        for(int bay=0;bay<2;++bay){
            float depth=3.7+3.1*float(bay);
            for(int j=0;j<3;++j){
                float x=-4.4+3.8*float(j);
                box(ro,rd,vec3(x,.55,depth),vec3(.11,1.8,.13),8.,h);
                box(ro,rd,vec3(x,.92,depth+.44),vec3(1.72,.11,.40),8.,h);
                shaft(ro,rd,vec3(x-1.5,.94,depth-.27),vec3(x+1.46,.94,depth-.27),.28,9.,h);
                shaft(ro,rd,vec3(x-1.38,-.85,depth),vec3(x-.55,.85,depth),.09,8.,h);
            }
            box(ro,rd,vec3(-.45,2.24,depth),vec3(5.7,.095,.18),8.,h);
        }
        shaft(ro,rd,vec3(-3.60,1.85,-.4),vec3(-3.60,1.85,8.),.080,9.,h);
    }
    mechanism(ro,rd,t,m,h);
    if(h.mat>.1){
        vec3 at=ro+rd*h.t;
        vec3 oxide=dye(vec3(.096,.256,.255),bodyHue),iron=dye(vec3(.22,.28,.31),bodyHue);
        vec3 brass=dye(vec3(.69,.41,.139),accentHue),metal=oxide;
        if(h.mat>1.5)metal=iron;
        if(h.mat>2.5)metal=brass;
        if(h.mat>3.5)metal=vec3(.41,.47,.48);
        if(h.mat>6.5 && h.mat<7.5){
            float turning=h.uv.y+drivePhase(t)*.51,course=noiseField(vec2(h.uv.x*38.,turning*2.));
            float stripes=.5+.5*cos(11.5*h.uv.x+turning*2.+.76*sin(h.uv.x*7.));
            metal=mix(oxide,brass,stripes*(.21+.55*course))*(.74+.26*course);
        }
        float wear=fb(h.uv*vec2(9.7,18.4));
        metal=mix(metal,vec3(.37,.34,.29),smoothstep(.61,.85,wear)*.47*detail);
        float shadow=.60+.40*smoothstep(-.72,.62,at.y);
        backdrop=metalSurface(at,h.n,rd,metal,key,shadow,.37);
        if(h.mat>6.5 && h.mat<7.5)backdrop+=brass*exp(-sq((fract(h.uv.y/TAU+drivePhase(t)*.07)-.40)/.043))*.11;
        if(h.mat>7.5){
            vec3 factory=mix(oxide,iron,.38);
            if(h.mat>8.5)factory=mix(factory,brass,.22);
            backdrop=mix(millRoom(ro,rd,m,t),metalSurface(at,h.n,rd,factory,key,.67,.52),.67-.17*m);
        }
        backdrop=mix(backdrop,millRoom(ro,rd,m,t),m*.90*smoothstep(.77,2.6,at.z));
    }
    Hit cloth;cloth.t=h.t;cloth.mat=0.;cloth.n=key;cloth.uv=vec2(.5);
    textile(ro,rd,m,t,cloth);
    vec3 col=cloth.mat>19.?textileLight(backdrop,cloth,rd,m,t):backdrop;
    gl_FragColor=vec4(printLight(col*(.94+.12*energy)),1.);
}
