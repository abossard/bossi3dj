/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Lantern Circuit. Eight original indexed-pixel raceways with projected road geometry, rolling terrain, lane-registered scenery and playable local impacts.",
 "CREDIT": "Original raster art and road engine for bossi3dj, 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "INPUTS": [
  {
   "NAME": "vignette",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 7.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1000000.0,
   "DEFAULT": 12.0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "cameraZoom",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "cameraX",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "cameraY",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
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
   "DEFAULT": 0.58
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
   "NAME": "fireAge",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 4.0,
   "DEFAULT": 4.0
  },
  {
   "NAME": "burst",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "flare",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.35
  },
  {
   "NAME": "fracture",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "texels",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "worldSeed",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.33
  }
 ]
}*/
const float TAU=6.2831853;
// Nearby geometry remains in a small camera-relative 2048-unit frame. Its
// lattice addresses continue through every rebase, up to the clock's limit.
const float ROAD_FRAME=2048.;
float roadEpoch;
float roadWave(float local){return TAU*(local+mod(roadEpoch,4.)*ROAD_FRAME)/8192.;}
struct Paint {vec3 ink;vec3 shade;vec3 stone;vec3 face;vec3 edge;vec3 hot;vec3 star;vec3 sky;vec3 mist;vec3 lamp;};
struct Camera {float pos;float yaw;float eye;float f;float horizon;float cx;float side;float seed;float kind;float flip;};
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float hash(float x,float y){
 vec3 h=fract(vec3(x,y,x+y)*vec3(.1031,.1030,.0973)); h+=dot(h,h.yzx+33.33); return fract((h.x+h.y)*h.z);
}
// Two-word addresses avoid feeding large integer coordinates directly to a
// fractional hash. A whole site is selected before interpolation.
float routeRandom(float id,float salt){
 float high=floor(id/251.),low=id-251.*high;
 return hash(low,17.*hash(high,salt+9.)+salt);
}
vec2 terrainField(float s,float spacing,float salt){
 float u=fract(s/spacing);
 float id=roadEpoch*(ROAD_FRAME/spacing)+floor(s/spacing);
 float a=routeRandom(id,salt),b=routeRandom(id+1.,salt);
 float w=u*u*u*(u*(6.*u-15.)+10.);
 float derivative=30.*u*u*(u-1.)*(u-1.)/spacing;
 return vec2(mix(a,b,w)-.5,(b-a)*derivative);
}
float pixels(vec2 q){
 vec2 p=mod(floor(q),4.);
 return (mod(p.x,2.)*8.+mod(p.y,2.)*4.+floor(p.x*.5)*2.+floor(p.y*.5)+.5)/16.;
}
vec3 dye(vec3 c,float h){
 vec3 axis=vec3(.57735);float a=h*TAU;
 return clamp(c*cos(a)+cross(axis,c)*sin(a)+axis*dot(axis,c)*(1.-cos(a)),0.,1.);
}
Paint palette(float k,float m){
 vec3 a,b,l,d,e;
 if(k<.5){a=vec3(.19,.25,.38);b=vec3(.99,.69,.40);d=vec3(.32,.20,.20);e=vec3(.78,.42,.23);l=vec3(.52,.93,.91);
  if(m>.5){a=vec3(.11,.18,.30);b=vec3(.60,.66,.67);e=vec3(.47,.32,.28);l=vec3(.98,.63,.34);}}
 else if(k<1.5){a=vec3(.039,.055,.18);b=vec3(.32,.20,.48);d=vec3(.18,.13,.36);e=vec3(.43,.48,.70);l=vec3(.37,.95,.99);
  if(m>.5){a=vec3(.064,.08,.15);b=vec3(.43,.19,.29);e=vec3(.57,.31,.43);l=vec3(.99,.63,.26);}}
 else if(k<2.5){a=vec3(.10,.26,.31);b=vec3(.88,.79,.48);d=vec3(.17,.29,.23);e=vec3(.61,.42,.27);l=vec3(.98,.74,.45);
  if(m>.5){a=vec3(.06,.08,.23);b=vec3(.34,.31,.49);e=vec3(.30,.39,.43);l=vec3(.56,.94,.83);}}
 else if(k<3.5){a=vec3(.15,.12,.25);b=vec3(.83,.42,.29);d=vec3(.27,.20,.24);e=vec3(.61,.36,.27);l=vec3(1.,.68,.24);
  if(m>.5){a=vec3(.09,.19,.28);b=vec3(.43,.61,.65);e=vec3(.33,.46,.53);l=vec3(.86,.83,.53);}}
 else if(k<4.5){a=vec3(.12,.16,.29);b=vec3(.71,.62,.51);d=vec3(.26,.23,.27);e=vec3(.61,.43,.27);l=vec3(1.,.82,.45);
  if(m>.5){a=vec3(.054,.09,.19);b=vec3(.38,.40,.55);e=vec3(.32,.38,.51);l=vec3(.68,.87,1.);}}
 else if(k<5.5){a=vec3(.25,.10,.18);b=vec3(.84,.36,.21);d=vec3(.23,.16,.21);e=vec3(.53,.29,.25);l=vec3(1.,.72,.23);
  if(m>.5){a=vec3(.13,.17,.26);b=vec3(.62,.43,.48);e=vec3(.35,.34,.42);l=vec3(.98,.39,.40);}}
 else if(k<6.5){a=vec3(.14,.17,.27);b=vec3(.83,.57,.47);d=vec3(.29,.21,.24);e=vec3(.64,.37,.28);l=vec3(.99,.75,.50);
  if(m>.5){a=vec3(.09,.17,.22);b=vec3(.47,.73,.70);e=vec3(.33,.50,.47);l=vec3(.81,1.,.69);}}
 else{a=vec3(.19,.18,.29);b=vec3(.85,.65,.40);d=vec3(.29,.21,.23);e=vec3(.57,.38,.25);l=vec3(.99,.77,.40);
  if(m>.5){a=vec3(.11,.12,.22);b=vec3(.56,.53,.62);e=vec3(.38,.34,.41);l=vec3(.82,.89,.72);}}
 Paint p;p.sky=dye(a,bodyHue);p.mist=dye(b,bodyHue);p.stone=dye(d,bodyHue);p.face=dye(e,bodyHue);
 p.ink=mix(vec3(.041,.042,.063),p.stone,.23);p.shade=mix(p.ink,p.stone,.56);
 p.edge=mix(p.face,p.mist,.53);p.hot=dye(l,accentHue);p.star=mix(p.hot,vec3(1.,.98,.89),.70);
 p.lamp=mix(p.hot,p.face,.37);return p;
}
bool box(vec2 q,vec2 wh){return abs(q.x)<=wh.x&&abs(q.y)<=wh.y;}
bool oval(vec2 q,vec2 wh){vec2 n=q/wh;return dot(n,n)<=1.;}
bool hoop(vec2 q,vec2 wh,float thick){return oval(q,wh)&&!oval(q,max(vec2(.5),wh-vec2(thick)));}
bool stroke(vec2 p,vec2 a,vec2 b,float r){
 vec2 v=b-a;float u=sat(dot(p-a,v)/max(dot(v,v),.001));
 vec2 d=abs(p-floor(a+v*u+.5));return max(d.x,d.y)<=r;
}
float curve(float s,float seed,float k){
 float a=roadWave(s);
 float sculpt=66.*terrainField(s,256.,seed+4.).x+11.*terrainField(s,64.,seed+16.).x;
 return (.84+.32*shape)*((16.+k*.45)*sin(31.*a+seed)+8.8*sin(53.*a+seed*1.7)+4.6*sin(13.*a-seed)+sculpt);
}
float slope(float s,float seed,float k){
 float a=roadWave(s);
 float turnRate=66.*terrainField(s,256.,seed+4.).y+11.*terrainField(s,64.,seed+16.).y;
 return (.84+.32*shape)*(TAU/8192.*((16.+k*.45)*31.*cos(31.*a+seed)+8.8*53.*cos(53.*a+seed*1.7)+4.6*13.*cos(13.*a-seed))+turnRate);
}
float heightAt(float s,float seed){
 float a=roadWave(s);
 return 1.14*sin(41.*a+seed)+.65*sin(67.*a+seed*2.1)+.50*sin(17.*a-seed)
       +2.8*terrainField(s,128.,seed+41.).x;
}
float centerX(Camera c,float z){
 float x=curve(c.pos+z,c.seed,c.kind)-curve(c.pos,c.seed,c.kind)-z*c.yaw-c.side;
 return c.cx+c.f*x/z;
}
float bedY(Camera c,float z){
 return c.horizon+c.f*(heightAt(c.pos+z,c.seed)-c.eye)/z;
}
float roadWidth(float s,float seed){
 return 8.45+1.1*sin(roadWave(s)*19.+seed)+.75*width+3.6*terrainField(s,128.,seed+13.).x;
}
vec2 project(Camera c,float z,float lateral,float elevation){
 return vec2(centerX(c,z)+c.f*lateral/z,bedY(c,z)+c.f*elevation/z);
}
// March from near to far in inverse distance, then bisect the closest profile
// crossing. A crest can hide both the far road and a billboard's lower edge.
float roadDepth(Camera c,float sy){
 float before=.32, sampleAt=before;
 for(int i=1;i<=13;i++){
    sampleAt=.32*pow(.685,float(i));
    if(bedY(c,1./sampleAt)>=sy){
       float a=sampleAt,b=before;
       for(int j=0;j<6;j++){float h=(a+b)*.5;if(bedY(c,1./h)>=sy)a=h;else b=h;}
       return 1./((a+b)*.5);
    }
    before=sampleAt;
 }
 return 9999.;
}
float mesaLine(float x,float s){
 float cell=floor(x/49.),u=mod(x,49.);
 float start=4.+floor(7.*hash(cell,s)), w=14.+floor(13.*hash(cell,5.+s));
 float h=8.+floor(21.*hash(cell,s+7.));
 return floor(min(min((u-start)*2.4,(start+w+11.-u)*1.35),h)+floor(sin(u*.72)*1.3));
}
void horizonArt(inout vec3 col,vec2 p,Camera c,Paint ink){
 float y=(p.y-c.horizon)*145./c.f;
 float x=160.+(p.x-c.cx)*145./c.f-c.side*1.65+c.yaw*42.+16.*sin(roadWave(c.pos)*7.)+8.*sin(roadWave(c.pos)*13.);
 float angularX=x;
 // Celestial bodies use angle alone. The distant relief belongs to the world.
 x+=.0625*(roadEpoch*ROAD_FRAME+c.pos);
 float district=terrainField(c.pos,512.,c.seed+39.).x;
 float terrace=sin(x*.023+c.seed)+.5*sin(x*.054+c.seed)+district*.65;
 float tint=floor(11.*sat((y+6.)/105.)+.39*pixels(p))/11.;
 col=mix(ink.mist,ink.sky,tint);
 float k=c.kind,rev=c.flip;
 if(k>0.5&&k<1.5||k>3.5&&k<4.5||k>2.5&&k<3.5){
    vec2 cell=floor(vec2(x,p.y)/8.),g=mod(floor(vec2(x,p.y)),8.);
    if(g.x==floor(8.*hash(cell.x,cell.y))&&g.y==floor(8.*hash(cell.y+7.,cell.x))
       &&hash(cell.x*7.,cell.y+2.)>.58)col=mix(ink.mist,ink.star,.55);
 }
 // One celestial body on an angular sky. Widening the lens reveals fresh sky.
 float skyX=angularX-(212.+38.*sin(c.seed+1.7*c.kind)+13.*district);
 if(k<.5){
    if(oval(vec2(skyX,y-44.),vec2(19.,18.))){
       col=mix(ink.star,ink.mist,.34);if(mod(floor(y),9.)<2.&&y<43.)col=ink.mist;
    }
    float r=(rev<.5?9.:19.)+mesaLine(x*.73,c.seed);
    if(y<r){col=mix(ink.face,ink.mist,.47);if(y<r-3.&&mod(floor(y)+floor(x*.028),6.)<2.)col=mix(col,ink.face,.31);}
 }else if(k<1.5){
    vec2 planet=vec2(skyX,y-38.);planet.y+=planet.x*.17;
    if(hoop(planet,vec2(40,7),1.1))col=ink.edge;
    if(oval(planet,vec2(15.))){col=mix(ink.face,ink.mist,.41);if(planet.x>4.-planet.y*.22)col=ink.sky;}
    if(rev>.5&&abs(sin(x*.027)*7.+12.-y)<2.)col=mix(ink.lamp,ink.sky,.64);
 }else if(k<2.5){
    float xx=mod(x,39.)-20.,id=floor(x/39.),h=10.+floor(24.*hash(id,c.seed));
    if(abs(xx)<2.5&&y<h||oval(vec2(xx,y-h),vec2(12.+hash(id,3.)*8.,5.)))col=mix(ink.mist,ink.face,.52);
    if(y<10.+terrace*5.)col=mix(ink.mist,ink.face,.69);
 }else if(k<3.5){
    float xx=mod(x,60.),id=floor(x/60.),ht=18.+18.*hash(id,c.seed);
    if(y<12.+mod(xx,15.)*.5||xx>21.&&xx<26.&&y<ht)col=mix(ink.face,ink.mist,.44);
    if(xx>23.&&xx<51.&&y>ht&&y<ht+4.+floor((xx-23.)*.17))col=mix(ink.mist,ink.edge,.30);
 }else if(k<4.5){
    vec2 body=vec2(skyX,y-34.);
    if(hoop(vec2(body.x+.15*body.y,body.y-.35*body.x),vec2(52,9),1.5))col=ink.edge;
    if(oval(body,vec2(20.)))col=ink.star;
    if(oval(body-vec2(rev>.5?1.:12.,1.),vec2(18.)))col=ink.sky;
 }else if(k<5.5){
    float volcanic=10.+floor(15.*terrace)+max(0.,29.-abs(skyX)*.50);
    if(y<volcanic){col=mix(ink.face,ink.mist,.39);if(y>volcanic-2.&&abs(skyX)<13.)col=ink.hot;}
 }else if(k<6.5){
    float mast=mod(x,64.)-32.;
    if(abs(mast)<3.&&y<44.||abs(y-39.-floor(mast*.14))<2.&&abs(mast)<24.)col=mix(ink.face,ink.mist,.52);
    if(y<14.+4.*terrace)col=mix(ink.face,ink.mist,.42);
 }else{
    float xx=mod(x,51.),id=floor(x/51.),h=15.+floor(21.*hash(id,3.+c.seed));
    if(y<h-abs(xx-26.)*1.2&&abs(xx-26.)<15.||xx>36.&&xx<39.&&y<h+3.)col=mix(ink.face,ink.mist,.42);
 }
}
// A scan line samples world-space materials, with different edges and a
// different occupied surface for each route. Markings taper toward the crest.
void roadArt(inout vec3 col,vec2 p,Camera c,Paint ink,float z){
 if(z>850.)return;
 float localS=c.pos+z,w=roadWidth(localS,c.seed);
 float s=localS+roadEpoch*ROAD_FRAME;
 float x=(p.x-centerX(c,z))*z/c.f;
 float ax=abs(x),n=ax/w,k=c.kind,rev=c.flip;
 float segment=floor(s/16.),phase=mod(s,16.);
 float grit=hash(mod(floor(x*2.),251.),mod(floor(s*1.8),251.));
 float grain=floor(grit*(2.+4.*texels));
 
 float rake=.5+.5*sin(.7*x+.26*s+2.*sin(.11*s-.17*x));
 vec3 ground=mix(ink.stone,ink.face,.19+.15*step(.60,rake));
 vec3 track=mix(ink.shade,ink.stone,.74);
 if(k<.5){
    ground=mix(ink.face,ink.edge,.20+.23*step(.65,rake));
    track=mix(ink.stone,ink.face,.46+.11*step(.49,rake));
    if(abs(n-.54)<.052&&phase<10.)track=mix(track,ink.ink,.46);
    if(rev>.5&&n>1.3)ground=mix(ground,ink.shade,.39);
 }else if(k<1.5){
    ground=mix(ink.sky,ink.shade,.43);track=mix(ink.ink,ink.stone,.66);
    if(mod(s,9.)<.28||abs(n-.52)<.013)track=ink.face;
    if(n>1.1&&grit>.95)ground=ink.edge;
    if(rev>.5&&n<.15&&phase<3.)track=ink.lamp;
 }else if(k<2.5){
    ground=mix(ink.stone,ink.face,.30+grain*.055);
    track=mix(ink.face,ink.edge,.39);
    if(abs(.63-n+sin(.14*s+x)*.045)<.025&&phase>4.)track=mix(track,ink.stone,.62);
    if(rev>.5&&grit>.88&&n>1.12)ground=ink.lamp;
 }else if(k<3.5){
    ground=mix(ink.shade,ink.face,.16+grain*.066);
    track=mod(s,7.)<.44?ink.shade:mix(ink.stone,ink.face,.50);
    if(n>1.08&&n<1.68&&rev<.5)ground=mix(ink.face,ink.hot,.35+.47*step(.6,rake));
    if(n>.65&&n<.85&&mod(s+x*1.55,4.)<1.25)track=mix(ink.face,ink.lamp,.72);
 }else if(k<4.5){
    track=mix(ink.face,ink.stone,.52);ground=mix(ink.shade,ink.face,.25);
    if(mod(s,9.)<.65||abs(n-.62)<.020)track=ink.edge;
    if(fract((s+x*2.)*.21)<.15&&n>1.)ground=ink.stone;
 }else if(k<5.5){
    float river=1.28+.16*sin(s*.11);
    ground=n<river+.46?mix(ink.face,ink.hot,.54+.39*step(.67,rake)):mix(ink.shade,ink.stone,.88);
    track=mix(ink.ink,ink.face,.40+grain*.033);
    if(mod(s+x*2.+floor(x*.6)*3.,12.)<.25&&abs(x)>.5)track=mix(track,ink.hot,.48);
    if(rev>.5&&n<.85&&rake>.97)track=mix(track,ink.edge,.5);
 }else if(k<6.5){
    ground=mix(ink.ink,ink.stone,.44);track=mix(ink.face,ink.shade,.58);
    if(mod(s+x*.65,8.)<.45||abs(n-.58)<.024)track=ink.edge;
    if(n>1.02&&n<1.31&&mod(s,7.)<4.8)ground=ink.lamp;
 }else{
    ground=mix(ink.shade,ink.face,.26+grain*.044);
    track=mix(ink.face,ink.stone,.28+.29*step(2.,mod(floor(s*.55),4.)));
    if(mod(s,1.9)<.13||mod(x+.34*floor(s*.54),4.7)<.075)track=ink.shade;
    if(rev>.5&&n>1.01&&n<1.72)ground=mix(ink.sky,ink.edge,.3+.23*step(.72,rake));
 }
 col=n<1.?track:ground;
 float aa=z/c.f;
 float lip=max(.14,.64*aa);
 if(abs(ax-w)<lip)col=mix(ink.edge,ink.lamp,k>0.5&&k<1.5?.86:.35);
 if(n>.88&&n<.99&&mod(s,12.)<5.&&k!=2.&&k!=0.)
    col=mix(ink.face,ink.star,.40+.20*kick);
 if(n<.030+aa*.012&&mod(s,15.)<4.8&&k!=5.&&k!=7.)
    col=mix(ink.edge,ink.star,.37);
 if(z<62.&&detail>.20&&grit>.96&&n<.88)col=mix(col,ink.edge,.37);
 col=mix(col,ink.mist,.50*floor(9.*smoothstep(38.,250.,z))/9.);
}
void stalk(inout vec3 b,vec2 p,vec2 from,vec2 to,float radius,Paint a){
 if(stroke(p,from,to,radius))b=a.shade;
 if(stroke(p,from+vec2(-radius,0),to+vec2(-radius,0),.48))b=a.edge;
}
void cog(inout vec3 b,vec2 p,float r,float t,Paint a){
 if(length(p)>r+2.5)return;
 float ang=atan(p.y,p.x)+t;
 if(hoop(p,vec2(r),2.)||length(p)>r-.5&&length(p)<r+2.&&mod(ang*10./TAU,1.)>.53)b=a.face;
 for(int i=0;i<5;i++){
    float h=TAU*float(i)/5.-t;
    if(stroke(p,vec2(0),vec2(cos(h),sin(h))*(r-1.),.68))b=a.edge;
 }
 if(oval(p,vec2(2)))b=a.hot;
}
// Authored pixel cutouts are placed at projected ground roots. Transparent
// sentinel values are never written into the framebuffer.
vec3 landmark(vec2 v,float id,float k,float rev,float t,Paint a){
 vec2 p=floor(v+.5);vec3 b=vec3(-1.);
 float specimen=hash(id,47.+23.*worldSeed), style=mod(id,4.);
 if(abs(p.x)>50.||p.y<0.||p.y>61.)return b;
 if(k<.5){
    if(rev>.5&&style<1.5){
      // A pier in the buried freight viaduct. High girders alternate with
      // open trestlework above the cold canyon shoulder.
      stalk(b,p,vec2(-15,0),vec2(-12,32),3.,a);stalk(b,p,vec2(15,0),vec2(12,32),3.,a);
      if(box(p-vec2(0,33),vec2(26,3)))b=a.face;
      if(stroke(p,vec2(-12,11),vec2(12,30),1.)||stroke(p,vec2(12,11),vec2(-12,30),1.))b=a.stone;
      if(p.y==36.&&abs(p.x)<25.)b=a.edge;
      if(abs(p.x)<2.&&p.y>20.&&p.y<=30.)b=a.shade;
      if(box(p-vec2(0,19),vec2(3,2)))b=a.hot;
    }else if(style<1.5){
      // Freight convoy: bogies, side panels, offset cab and projecting crane.
      if(box(p-vec2(0,4),vec2(18,4)))b=a.ink;
      if(abs(p.x)<17.&&p.y>=2.&&p.y<=6.&&abs(mod(p.x+19.,6.)-3.)<1.8)b=a.edge;
      if(box(p-vec2(-2,10),vec2(16,4)))b=a.face;
      if(box(p-vec2(10,17),vec2(5,5)))b=a.edge;
      if(box(p-vec2(11,18),vec2(3,2)))b=a.ink;
      if(p.y==13.&&abs(p.x+3.)<12.)b=a.lamp;
      if(stroke(p,vec2(-10,13),vec2(-18,25),1.)||stroke(p,vec2(-18,25),vec2(1,27),1.))b=a.stone;
      if(p.x==1.&&p.y>=20.&&p.y<27.)b=a.edge;
    }else{
      float crown=(rev<.5?20.:35.)+floor(7.*specimen);
      float wall=18.-p.y*.29+floor(2.*sin(p.y*.58+id));
      if(abs(p.x+floor(p.y*.13))<wall&&p.y<crown){
       b=p.x<0.?a.face:a.stone;if(mod(p.y+floor(p.x*.12),6.)<1.)b=a.edge;
       if(p.x>1.&&mod(p.x+floor(p.y*.1),7.)<2.)b=a.shade;
      }
    }
 }else if(k<1.5){
    if(rev<.5){
       stalk(b,p,vec2(-12,0),vec2(-7,27),2.,a);
       stalk(b,p,vec2(-7,27),vec2(8,40),2.,a);
       stalk(b,p,vec2(8,40),vec2(18,39),1.,a);
       if(stroke(p,vec2(-3,26),vec2(9,36),.65))b=a.hot;
       if(box(p-vec2(-11,6),vec2(5,3)))b=a.face;
    }else{
       vec2 u=p-vec2(0,16);
       if(abs(u.x)*.60+abs(u.y)<16.)b=u.x<0.?a.face:a.shade;
       if(abs(u.x)*.62+abs(u.y)<10.)b=a.ink;
       if(abs(u.x)*.62+abs(u.y)<5.)b=a.hot;
       if(p.y<5.&&abs(p.x)<5.)b=a.edge;
    }
 }else if(k<2.5){
    float h=16.+floor(specimen*11.);
    vec2 u=p-vec2(0,h);float cap=13.+floor(specimen*6.);
    if(abs(p.x-floor(2.*sin(p.y*.16+id)))<2.+.1*p.y&&p.y<h)b=p.x<0.?a.edge:a.stone;
    if(rev<.5&&oval(u,vec2(cap,8.))&&u.y>= -3.){
      b=u.y>-1.?a.face:a.stone;
      if(u.y== -2.&&mod(p.x,5.)<2.)b=a.edge;
      if(abs(p.x+5.)+abs(u.y-3.)<2.7||abs(p.x-6.)+abs(u.y-1.)<2.)b=a.star;
    }else if(rev>.5){
      for(int i=0;i<4;i++){
       float j=float(i),xx=(j-1.5)*5.;
       if(stroke(p,vec2(1,h-10.),vec2(xx,h+5.+floor(4.*sin(j+id))),1.))b=a.face;
       if(oval(p-vec2(xx,h+5.+floor(4.*sin(j+id))),vec2(3.,5.)))b=mix(a.edge,a.hot,.77);
      }
    }
 }else if(k<3.5){
    if(rev<.5){
      stalk(b,p,vec2(-13,0),vec2(-10,25),2.,a);stalk(b,p,vec2(11,0),vec2(8,24),2.,a);
      if(p.y>=8.&&p.y<=22.&&abs(p.x)<5.+.43*(p.y-8.))b=p.x< -2.?a.face:a.shade;
      if(box(p-vec2(0,21),vec2(10,2)))b=a.hot;
      if(stroke(p,vec2(8,20),vec2(18,14),.7))b=a.star;
    }else{
      cog(b,p-vec2(1,19),13.,t*.17+id,a);
      stalk(b,p,vec2(-11,0),vec2(-1,17),1.,a);
      if(box(p-vec2(-1,5),vec2(13,2)))b=a.face;
    }
 }else if(k<4.5){
    vec2 orb=p-vec2(0,23);
    stalk(b,p,vec2(-6,0),vec2(0,21),2.,a);
    if(rev<.5){
      if(hoop(orb,vec2(16,13),1.8)||hoop(vec2(orb.x,orb.y-.48*orb.x),vec2(17,4),1.4))b=a.edge;
      if(oval(orb,vec2(5)))b=a.hot;
      if(oval(orb-vec2(9,8),vec2(2)))b=a.star;
    }else{
      cog(b,orb,14.,t*.15+id,a);
      if(oval(orb,vec2(8)))b=a.ink;
      if(hoop(orb,vec2(8),1.2))b=a.hot;
    }
 }else if(k<5.5){
    float crest=20.+floor(specimen*16.);
    if(rev<.5){
      if(p.y<crest&&abs(p.x)<12.-.23*p.y){
       b=p.x<0.?a.face:a.shade;if(mod(p.x+floor(p.y*.07),5.)==0.)b=a.stone;
       if(abs(p.x+2.+floor(sin(p.y*.25)*2.))<1.4)b=a.hot;
      }
    }else{
      vec2 z=p-vec2(0,1);
      if(oval(z,vec2(21.,crest))&&z.y>=0.&&!oval(z-vec2(2,-2),vec2(13.,crest-6.)))
        b=p.x< -10.?a.face:a.stone;
      if(p.y==floor(crest*.5)&&p.x< -10.&&p.x> -18.)b=a.hot;
    }
 }else if(k<6.5){
    if(rev<.5){
      if(p.y<51.){
        float x=7.*sin(p.y*.127+id);
        if(abs(p.x-x)<3.)b=a.face;
        if(abs(p.x+x)<2.)b=a.edge;
        if(mod(p.y,6.)<2.&&abs(p.x)<abs(x))b=a.stone;
      }
    }else{
      stalk(b,p,vec2(-12,0),vec2(-12,39),2.,a);stalk(b,p,vec2(13,0),vec2(13,39),2.,a);
      if(box(p-vec2(0,39),vec2(15,3)))b=a.face;
      float hammer=23.+floor(4.*sin(t*.7+id))-floor(4.*kick);
      if(abs(p.x)<2.&&p.y>=hammer&&p.y<37.)b=a.edge;
      if(box(p-vec2(0,hammer),vec2(7,3)))b=a.hot;
    }
 }else{
    if(rev<.5){
      stalk(b,p,vec2(-12,0),vec2(-12,34),2.,a);stalk(b,p,vec2(10,0),vec2(10,34),2.,a);
      if(box(p-vec2(-1,34),vec2(14,2)))b=a.face;
      float lift=14.+floor(4.*sin(t*.35+id));
      if(abs(p.x)<=.5&&p.y>=lift&&p.y<=33.)b=a.lamp;
      if(box(p-vec2(0,lift-4.),vec2(6,4)))b=a.edge;
      if(stroke(p,vec2(-11,14),vec2(8,30),.7))b=a.stone;
    }else{
      cog(b,p-vec2(-2,17),13.,t*.20,a);
      if(box(p-vec2(12,11),vec2(4,11)))b=a.stone;
      if(stroke(p,vec2(8,23),vec2(20,29),2.))b=a.face;
      if(p.y==17.&&abs(p.x+2.)<3.)b=a.hot;
    }
 }
 return b;
}
vec3 vessel(vec2 v,float k,float rev,float phase,Paint a){
 vec2 q=floor(v+.5);float x=q.x,y=q.y,h=abs(x);
 vec3 b=vec3(-1.);
 if(h>29.||y< -8.||y>35.)return b;
 if(k<.5){
    float twin=abs(h-13.);
    if(y>=0.&&y<13.&&twin<5.-.10*y){
       b=x<0.?a.stone:a.shade;
       if(mod(y,3.)==0.&&twin>1.)b=a.edge;
    }
    if(y>=4.&&y<17.&&h<13.-.23*y)b=y>13.?a.edge:a.face;
    if(box(q-vec2(0,17),vec2(6,3)))b=a.shade;
    if(box(q-vec2(0,17),vec2(4,1)))b=a.lamp;
    if(h<9.&&y>6.&&y<11.&&mod(x+11.,4.)<1.)b=a.stone;
    if(rev>.5&&stroke(q,vec2(-5,11),vec2(-18,22),1.))b=a.edge;
    if(y==4.&&h>7.&&h<12.)b=a.hot;
 }else if(k<1.5){
    float span=rev<.5?24.:15.;
    if(y>=0.&&y<25.&&h<span*(1.-y/27.)&&y>h*.27-1.){
      b=h>8.?a.face:a.edge;if(abs(h-6.-(17.-y)*.62)<2.)b=a.shade;
    }
    if(y>= -2.&&y<16.&&abs(h-13.)<2.7){b=y<3.?a.hot:a.shade;}
    if(oval(q-vec2(0,13),vec2(4.,7.)))b=a.ink;
    if(oval(q-vec2(-1,16),vec2(2.,3.)))b=a.lamp;
    if(y==3.&&h<5.)b=a.star;
 }else if(k<2.5){
    vec2 z=vec2(h-12.,y-11.-.45*(h-12.));
    if(oval(z,vec2(rev>.5?8.:14.,7.))){
       b=mix(a.face,a.hot,.19+.31*step(2.,mod(z.x-z.y*.85,5.)));
       if(hoop(z,vec2(rev>.5?8.:14.,7.),1.2))b=a.edge;
       if(abs(z.y+z.x*.09)<1.)b=a.star;
    }
    if(oval(q-vec2(0,8),vec2(5.,11.)))b=x<0.?a.face:a.stone;
    if(oval(q-vec2(-1,13),vec2(3,4)))b=a.lamp;
    if(h<1.2&&y>=0.&&y<9.)b=a.star;
    if(rev>.5&&oval(vec2(h-9.,y-2.),vec2(3.,5.)))b=a.hot;
 }else if(k<3.5){
    if(y>=0.&&y<15.&&h<=17.-floor(y*.15))b=y<3.?a.shade:a.face;
    if(box(q-vec2(0,16),vec2(8,5)))b=a.edge;
    if(box(q-vec2(0,17),vec2(6,2)))b=a.ink;
    if(box(q-vec2(-1,7),vec2(9,3)))b=mod(x,4.)<2.?a.ink:a.edge;
    if(box(vec2(h-15.,y-3.),vec2(3,2)))b=a.hot;
    if(rev<.5){if(stroke(q,vec2(9,11),vec2(17,22),1.4)||stroke(q,vec2(17,22),vec2(14,24),.7))b=a.lamp;}
    else if(hoop(q-vec2(-14,15),vec2(6),1.9))b=a.hot;
 }else if(k<4.5){
    vec2 o=q-vec2(0,9);if(hoop(o,vec2(21.,8.),2.6))b=x<0.?a.edge:a.face;
    if(hoop(vec2(o.x,o.y-.27*o.x),vec2(15.,6.),1.3))b=a.lamp;
    if(oval(q-vec2(0,12),vec2(5.,10.)))b=x<0.?a.edge:a.shade;
    if(oval(q-vec2(-1,15),vec2(2.,3.)))b=a.hot;
    if(rev>.5&&abs(h-9.)<2.&&y>-3.&&y<15.)b=y<0.?a.hot:a.face;
    if(y==3.&&h<=3.)b=a.star;
 }else if(k<5.5){
    float wing=rev<.5?25.:17.;
    if(y>=0.&&y<24.&&h<wing*(1.-y/25.)&&y>2.+h*.19-5.*step(11.,h)){
      b=h<6.?a.shade:a.stone;
      if(abs(y-13.+h*.51)<1.3||abs(y-8.+h*.24)<.8)b=a.hot;
      if(y<4.+h*.18)b=a.face;
    }
    if(oval(q-vec2(0,14),vec2(3,6)))b=a.edge;
    if(y<7.&&y>=0.&&abs(h-9.)<2.)b=a.lamp;
 }else if(k<6.5){
    if(oval(q-vec2(0,12),vec2(5.,12.)))b=a.stone;
    for(int j=0;j<2;j++){
     float side=2.*float(j)-1.;vec2 u=vec2(x*side,y);
     if(stroke(u,vec2(9,0),vec2(17,9),2.2)||stroke(u,vec2(17,9),vec2(7,23),2.))b=side<0.?a.edge:a.face;
     if(stroke(u,vec2(7,5),vec2(rev>.5?12.: -2.,18),1.))b=a.lamp;
    }
    if(box(q-vec2(0,16),vec2(3,2)))b=a.hot;
 }else{
    if(y>=2.&&y<20.&&h<11.-y*.32)b=mod(x+floor(y*.15),5.)==0.?a.stone:a.face;
    if(oval(vec2(h-13.,y-8.),vec2(6.,6.)))b=a.shade;
    if(hoop(vec2(h-13.,y-8.),vec2(6.,6.),1.5))b=a.edge;
    if(abs(y-8.)<1.&&h>7.&&h<19.)b=a.lamp;
    if(q.x==1.&&y>=15.&&y<30.)b=a.edge;
    if(rev<.5&&x>1.&&x<11.&&y>=22.+floor(x*.32)&&y<29.)b=a.hot;
    if(rev>.5&&box(q-vec2(0,19),vec2(5.,3.)))b=a.lamp;
    if(box(q-vec2(0,5),vec2(6.,1.)))b=a.ink;
 }
 if(b.x>=0.&&detail>.66&&h<9.&&y>5.&&y<12.&&mod(x+2.*y+27.,15.)==0.)b=mix(b,a.star,.33);
 return b;
}
void addScenery(inout vec3 col,vec2 p,Camera c,Paint ink,float terrain,float tm){
 for(int i=9;i>=0;i--){
    // Address staggered 32-unit sites by their full route position. They stay fixed as
    // the observer moves; their clipped feet can disappear behind a nearer crest.
    float at=floor(c.pos/32.)+float(i),id=roadEpoch*64.+at;
    float r=routeRandom(id,32.+worldSeed*7.);
    float root=at*32.+6.+13.*r;
    float z=root-c.pos;
    if(z<4.5||z>290.)continue;
    float kindOfSite=routeRandom(id,28.+c.seed);
    float side=routeRandom(id,11.)<.52?-1.:1.;
    float lane=side*(roadWidth(root,c.seed)+2.2+3.8*routeRandom(id,14.));
    float factor=c.f/z;
    vec2 anchor=project(c,z,lane,0.);
    float size=(.23+.18*routeRandom(id,4.))*factor;
    vec2 loc=(p-anchor)/size;
    loc.x/=.70+.66*routeRandom(id,61.);
    loc.y/=.75+.70*routeRandom(id,17.);
    if(kindOfSite>.74)loc.x=-loc.x;
    if(terrain>z-.80&&loc.y>=-1.&&loc.y<=62.&&abs(loc.x)<51.){
       float artID=floor(4093.*routeRandom(id,43.+c.seed));
       vec3 thing=landmark(loc,artID,c.kind,c.flip,tm,ink);
       // Some spurs carry a second assembly, others expose an open shoulder.
       // Both are fixed to their station, with unlike scales and orientations.
       if(kindOfSite>.68&&thing.x<0.){
         vec2 wing=(loc-vec2(side*(18.+11.*r),1.))/vec2(.61,.55+.21*r);
         thing=landmark(wing,artID+17.,c.kind,c.flip,tm,ink);
       }
       if(thing.x>=0.)col=mix(thing,ink.mist,.48*floor(8.*smoothstep(30.,265.,z))/8.);
    }
    if(kindOfSite<.43&&z>7.&&terrain>z-.7){
        float otherLane=-side*(roadWidth(root,c.seed)+2.);
        vec2 marker=(p-project(c,z,otherLane,0.))/max(.15,.29*factor);
        if(marker.y>=0.&&marker.y<8.&&abs(marker.x)<1.8)col=ink.shade;
        if(marker.y>=6.&&marker.y<9.&&abs(marker.x)<3.)col=ink.lamp;
    }
 }
}
float pilotLane(Camera c,float at){
 float a=roadWave(at);
 return 1.4*sin(a*27.+c.seed)+.60*sin(a*73.-c.seed);
}
vec2 otherDriver(Camera c){
 return vec2(30.+12.*sin(roadWave(c.pos)*19.+c.seed)+4.*cos(roadWave(c.pos)*7.),
             3.2+1.8*sin(roadWave(c.pos)*23.+c.seed));
}
void convoy(inout vec3 col,vec2 p,Camera c,Paint ink,float terrain,float tm){
 // Another driver maintains a changing gap, with the exact same road basis
 // and a different lane. The front craft can crest the hill ahead of it.
 vec2 other=otherDriver(c);float z=other.x,lateral=other.y;
 if(terrain<z-.7)return;
 vec2 anchor=project(c,z,lateral,.12);
 float zoom=c.f/z*.29;
 vec2 v=(p-anchor)/zoom;
 vec3 skin=vessel(v,c.kind,c.flip,tm,ink);
 if(skin.x>=0.)col=mix(skin,ink.mist,.19);
}
void impact(inout vec3 col,vec2 p,Camera c,Paint ink,float zbuf,float shipZ,float lane){
 // Projectile and impact are two positions along one continuing line of fire.
 float age=clamp(fireAge,0.,4.);
 float shot=sat(age/.36);
 vec2 other=otherDriver(c);
 float z=mix(shipZ+1.,other.x,shot);
 float lateral=mix(lane,other.y,shot);
 vec2 hit=project(c,other.x,other.y,1.85);
 if(age<.36&&zbuf>z-.6){
   vec2 muzzle=project(c,z,lateral,mix(.78,1.85,shot));
   vec2 tail=project(c,max(shipZ+.8,z-2.5),lateral,.80);
   if(stroke(p,tail,muzzle,1.))col=ink.hot;
   if(stroke(p,tail,muzzle,.1))col=ink.star;
 }
 float walk=age-.36,drive=age>=.36&&age<1.55?1.-sat(walk/1.19):0.;
 float power=max(drive,sat(burst));
 if(power<.015||zbuf<other.x-1.1)return;
 float life=drive>=burst?sat(walk/1.19):1.-sat(burst);
 vec2 q=p-hit;
 float radius=(4.+sqrt(life)*(31.+19.*fracture))*c.f/145.;
 if(max(abs(q.x),abs(q.y))>radius+9.)return;
 float dist=length(q*vec2(1.,1.20));
 if(dist<radius&&pixels(p)<.60*power)col=mix(col,ink.hot,(.16+.31*flare)*power);
 if(abs(dist-radius*.77)<1.2&&life>.07&&pixels(p)<power*.75)col=mix(ink.lamp,ink.star,.47);
 if(dist<3.+6.*power&&life<.30)col=ink.star;
 for(int i=0;i<10;i++){
    float j=float(i),theta=TAU*hash(j,worldSeed+5.);
    vec2 tip=floor(vec2(cos(theta),sin(theta))*(.65+.5*hash(j,11.))*radius+vec2(0.,5.*life-11.*life*life));
    if(stroke(q,tip*.69,tip,.6+flare*.65))col=mix(ink.lamp,ink.star,hash(j,21.));
 }
}
void main(){
 vec2 p=floor(gl_FragCoord.xy/RENDERSIZE*vec2(320.,180.))+.5;
 float k=clamp(floor(vignette+.5),0.,7.);
 // An ordered dissolve is pinned to the logical raster, so the operator can
 // exchange two materials/sets without a translucent doubling of geometry.
 float flip=opposite>=1.?1.:(opposite<=0.?0.:step(pixels(p),opposite));
 Camera c;c.kind=k;c.flip=flip;c.seed=worldSeed*TAU+k*.61;
 roadEpoch=floor(motionClock/160.);
 c.pos=mod(motionClock,160.)*12.8;
 c.f=145.*exp2((cameraZoom-.5)*1.43);
 c.cx=160.+(cameraX-.5)*43.;c.side=(cameraX-.5)*3.6;
 c.eye=heightAt(c.pos,c.seed)+4.7;
 c.yaw=slope(c.pos,c.seed,k);
 float grade=heightAt(c.pos+2.,c.seed)-heightAt(c.pos,c.seed);
 c.horizon=101.+(cameraY-.5)*36.-grade*c.f*.36;
 Paint ink=palette(k,0.),night=palette(k,1.);
 float f=smoothstep(.03,.97,opposite);
 ink.ink=mix(ink.ink,night.ink,f);ink.shade=mix(ink.shade,night.shade,f);
 ink.stone=mix(ink.stone,night.stone,f);ink.face=mix(ink.face,night.face,f);
 ink.edge=mix(ink.edge,night.edge,f);ink.hot=mix(ink.hot,night.hot,f);
 ink.star=mix(ink.star,night.star,f);ink.sky=mix(ink.sky,night.sky,f);
 ink.mist=mix(ink.mist,night.mist,f);ink.lamp=mix(ink.lamp,night.lamp,f);
 vec3 col=ink.sky;
 horizonArt(col,p,c,ink);
 float terrain=roadDepth(c,p.y);
 roadArt(col,p,c,ink,terrain);
 float tm=motionClock*(TAU/8.);
 addScenery(col,p,c,ink,terrain,tm);
 convoy(col,p,c,ink,terrain,tm);
 float shipZ=10.5, lane=pilotLane(c,c.pos+shipZ);
 impact(col,p,c,ink,terrain,shipZ,lane);
 vec2 foot=project(c,shipZ,lane,0.);
 float scale=c.f/shipZ*.134;
 vec2 local=(p-foot)/scale;
 float steer=clamp((slope(c.pos+shipZ+9.,c.seed,k)-c.yaw)*1.3,-.28,.28);
 local.x-=floor(local.y*steer+.5);
 if(oval(local-vec2(1,0),vec2(17.,2.6)))col=mix(col,ink.ink,.67);
 float strength=.34+.26*bass+.20*energy+.16*kick;
 float exhaust=6.+floor(5.*strength+2.*sin(tm*2.));
 if(local.y<1.&&local.y>-exhaust&&abs(abs(local.x)-7.)<1.9*(1.+local.y/(exhaust+1.))){
    col=mix(ink.lamp,ink.star,.47+.35*hats);
 }
 vec3 ship=vessel(local-vec2(0,1.5),k,flip,tm,ink);
 if(ship.x>=0.){
   col=ship;
   vec2 fin=vec2(abs(local.x)-7.,local.y-5.);
   if(abs(fin.x)<2.6&&abs(fin.y)<1.+floor(snare*2.))
      col=mix(col,ink.star,.10+.79*snare);
 }
 gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
