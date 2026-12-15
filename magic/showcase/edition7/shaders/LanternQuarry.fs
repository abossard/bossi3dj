/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Lantern Quarry. Nine original side-scrolling dioramas assembled from four-pixel terrain blocks. One world-anchored volley cuts a repairable crater and launches fragments along ballistic paths.",
 "CREDIT": "Original raster art and road engine for bossi3dj, 2026",
 "CATEGORIES": [
  "Generator"
 ],
 "INPUTS": [
  {
   "NAME": "vignette",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 8.0,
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
  },
  {
   "NAME": "shotClock",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1000000.0,
   "DEFAULT": 11.5
  },
  {
   "NAME": "leap",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "lantern",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "picked",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  }
 ],
 "IMPORTED": {
  "castAtlas": {
   "PATH": "LanternQuarryCast.png"
  }
 }
}*/
const float TAU=6.2831853;
const float FRAME_WIDTH=2048.;
float quarryEpoch;
// Absolute ordinal + a nearby pixel coordinate. Older shots on the previous
// side of a rebase still address the same block.
float worldX(float nearby){return quarryEpoch*FRAME_WIDTH+nearby;}
float fieldWave(float x){return TAU*(mod(quarryEpoch,4.)*FRAME_WIDTH+x)/8192.;}
const float BLOCK=4.;
struct Ink {vec3 deep;vec3 dark;vec3 earth;vec3 bark;vec3 rim;vec3 mist;vec3 sky;vec3 signal;vec3 cream;};
float sat(float v){return clamp(v,0.,1.);}
float sq(float v){return v*v;}
float rng(float x,float s){vec3 h=fract(vec3(x,s,x+s)*vec3(.1031,.1137,.0973));h+=dot(h,h.zxy+27.14);return fract((h.x+h.y)*h.z);}
vec3 hueShift(vec3 c,float h){
 const vec3 v=vec3(.57735);float a=TAU*h;
 return clamp(c*cos(a)+cross(v,c)*sin(a)+v*dot(v,c)*(1.-cos(a)),0.,1.);
}
float grid(vec2 q){vec2 p=mod(floor(q),4.);return (mod(p.x,2.)*8.+mod(p.y,2.)*4.+floor(p.x*.5)*2.+floor(p.y*.5)+.5)/16.;}
bool slab(vec2 p,vec2 halfSize){return abs(p.x)<=halfSize.x&&abs(p.y)<=halfSize.y;}
bool ov(vec2 p,vec2 size){vec2 u=p/size;return dot(u,u)<=1.;}
bool rim(vec2 p,vec2 size,float e){return ov(p,size)&&!ov(p,max(vec2(.5),size-e));}
bool reed(vec2 p,vec2 a,vec2 b,float r){
 vec2 d=b-a;float u=sat(dot(p-a,d)/max(dot(d,d),.001));
 vec2 v=abs(p-floor(a+u*d+.5));return max(v.x,v.y)<=r;
}
float trip(float time){
 return (floor(time/128.)-quarryEpoch)*FRAME_WIDTH+mod(time,128.)*16.;
}
float difference(float x,float y){return x-y;}
float siteRandom(float id,float salt){
 float high=floor(id/251.),low=id-high*251.;
 return rng(low,salt+19.*rng(high,salt+6.));
}
float field(float x,float spacing,float salt){
 float u=fract(x/spacing);u=u*u*(3.-2.*u);
 float id=quarryEpoch*(FRAME_WIDTH/spacing)+floor(x/spacing);
 return mix(siteRandom(id,salt),siteRandom(id+1.,salt),u);
}
Ink colors(float k,float m){
 vec3 sky,haze,lo,hi,accent,other;
 if(k<.5){sky=vec3(.09,.18,.24);haze=vec3(.48,.61,.48);lo=vec3(.22,.23,.20);hi=vec3(.63,.56,.43);accent=vec3(.74,.98,.65);other=vec3(1.,.39,.22);}
 else if(k<1.5){sky=vec3(.24,.32,.45);haze=vec3(.88,.82,.63);lo=vec3(.39,.30,.26);hi=vec3(.86,.71,.51);accent=vec3(.87,.39,.28);other=vec3(1.,.72,.32);}
 else if(k<2.5){sky=vec3(.19,.12,.29);haze=vec3(.73,.40,.52);lo=vec3(.30,.14,.27);hi=vec3(.66,.35,.50);accent=vec3(.98,.71,.36);other=vec3(.53,.98,.65);}
 else if(k<3.5){sky=vec3(.23,.33,.48);haze=vec3(.76,.83,.83);lo=vec3(.22,.28,.43);hi=vec3(.78,.78,.74);accent=vec3(.22,.42,.72);other=vec3(.99,.69,.33);}
 else if(k<4.5){sky=vec3(.09,.20,.29);haze=vec3(.63,.68,.43);lo=vec3(.15,.30,.23);hi=vec3(.46,.60,.37);accent=vec3(.98,.37,.32);other=vec3(.85,.73,.35);}
 else if(k<5.5){sky=vec3(.09,.33,.49);haze=vec3(.50,.76,.71);lo=vec3(.18,.35,.36);hi=vec3(.44,.62,.53);accent=vec3(.96,.70,.43);other=vec3(.59,.87,1.);}
 else if(k<6.5){sky=vec3(.15,.17,.31);haze=vec3(.91,.55,.41);lo=vec3(.37,.22,.28);hi=vec3(.69,.43,.38);accent=vec3(1.,.82,.39);other=vec3(.83,.89,.69);}
 else if(k<7.5){sky=vec3(.15,.25,.29);haze=vec3(.69,.74,.55);lo=vec3(.24,.32,.27);hi=vec3(.52,.58,.39);accent=vec3(.98,.43,.40);other=vec3(.72,.95,.91);}
 else{sky=vec3(.046,.12,.20);haze=vec3(.26,.46,.50);lo=vec3(.16,.29,.30);hi=vec3(.42,.46,.39);accent=vec3(.50,.86,.90);other=vec3(1.,.58,.30);}
 float f=smoothstep(.03,.97,m);
 if(k<.5){sky=mix(sky,vec3(.22,.09,.17),f);haze=mix(haze,vec3(.57,.37,.34),f);}
 else if(k<1.5){sky=mix(sky,vec3(.14,.14,.24),f);haze=mix(haze,vec3(.68,.45,.38),f);}
 else if(k<2.5){sky=mix(sky,vec3(.05,.16,.20),f);haze=mix(haze,vec3(.34,.59,.47),f);}
 else if(k<3.5){sky=mix(sky,vec3(.10,.15,.20),f);haze=mix(haze,vec3(.44,.40,.37),f);hi=mix(hi,vec3(.42,.41,.43),f);}
 else if(k<4.5){sky=mix(sky,vec3(.22,.12,.25),f);haze=mix(haze,vec3(.66,.43,.42),f);}
 else if(k<5.5){sky=mix(sky,vec3(.033,.074,.18),f);haze=mix(haze,vec3(.20,.35,.48),f);}
 else if(k<6.5){sky=mix(sky,vec3(.13,.23,.29),f);haze=mix(haze,vec3(.61,.70,.69),f);}
 else if(k<7.5){sky=mix(sky,vec3(.29,.29,.37),f);haze=mix(haze,vec3(.83,.79,.75),f);}
 else{sky=mix(sky,vec3(.08,.08,.16),f);haze=mix(haze,vec3(.34,.27,.33),f);}
 Ink a;a.sky=hueShift(sky,bodyHue);a.mist=hueShift(haze,bodyHue);
 a.earth=hueShift(mix(lo,sky,.16*f),bodyHue);a.bark=hueShift(hi,bodyHue);
 a.dark=mix(a.earth,vec3(.043,.044,.064),.61);a.deep=mix(a.dark,vec3(.023,.027,.044),.58);
 a.signal=hueShift(mix(accent,other,f),accentHue);a.rim=mix(a.bark,a.mist,.60);a.cream=mix(a.signal,vec3(.98,.96,.81),.68);
 return a;
}
float ground(float x,float k,float seed){
 float col=floor(x/BLOCK)*BLOCK;
 float u=fieldWave(col);
 float sea=(k>4.5&&k<5.5||k>7.5)?-5.:0.;
 float grade=field(col,256.,seed+12.);
 float outcrop=field(col,64.,seed+28.);
 float h=45.+sea+7.*sin(19.*u+seed)+4.*sin(47.*u+2.*seed)+2.*sin(81.*u-seed)
       +25.*(grade-.42)+11.*(outcrop-.45);
 if(k>2.5&&k<3.5||k>6.5&&k<7.5)h+=6.*max(0.,sin(13.*u+.4));
 return BLOCK*floor(h/BLOCK);
}
void gradSky(inout vec3 color,vec2 p,float tr,float k,float face,float seed,Ink a){
 float xx=p.x+floor(tr*.125)+quarryEpoch*(FRAME_WIDTH*.125);
 vec2 q=vec2(xx,p.y);
 float d=clamp((p.y-38.)/146.,0.,1.);
 float strata=floor(d*13.+grid(q)*.44)/13.;
 color=mix(a.mist,a.sky,strata);
 float tile=floor(xx/64.),x=mod(xx,64.);
 float fog=108.+floor(8.*sin(xx*TAU*7./1024.+seed));
 if(p.y>=fog&&p.y<fog+2.&&mod(xx+floor(p.y/3.),48.)>22.)color=mix(color,a.mist,.28);
 if(k>4.5&&k<5.5||k>7.5){
    float ray=mod(xx-floor(p.y*.31)+floor(3.*sin(fieldWave(tr)*13.)),66.);
    if(ray<3.+(164.-p.y)*.026&&p.y>52.)color=mix(color,a.mist,.20);
    if(mod(floor(xx/2.)+floor(p.y)*9.,53.)==1.&&mod(floor(p.y),11.)<3.)color=mix(color,a.cream,.30);
 }else if(k<1.5||k>5.5){
    vec2 moon=vec2(p.x-(205.+28.*sin(seed+fieldWave(tr)*3.)),p.y-140.);
    if(ov(moon,vec2(15.))&&!ov(moon-vec2(9.+k,3.),vec2(13.)))color=mix(a.cream,a.mist,.44);
 }
 // A low distant silhouette changes height continuously across site boundaries.
 float v=mix(siteRandom(tile,seed+4.),siteRandom(tile+1.,seed+4.),x/64.);
 float hill=69.+floor(v*31.+2.4*sin(xx*TAU*37./1024.));
 if(p.y<=hill)color=mix(a.rim,a.mist,.42);
 float xx2=p.x+floor(tr*.375)+quarryEpoch*(FRAME_WIDTH*.375);
 float key=floor(xx2/64.),s=mod(xx2,64.);
 float crown=86.+floor(28.*siteRandom(key,seed+44.));
 if(k<.5||k>3.5&&k<4.5||k>6.5&&k<7.5){
   if(abs(s-32.)<2.&&p.y<crown||ov(vec2(s-32.,p.y-crown),vec2(18.,7.)))color=mix(a.earth,a.mist,.54);
 }else if(k<1.5){
   float sheet=99.+floor(18.*siteRandom(key,seed))-floor(s*.27);
   if(s>9.&&s<57.&&p.y<=sheet&&p.y>=sheet-6.)color=mix(a.bark,a.mist,.68);
 }else if(k<3.5||k>5.5&&k<6.5){
   if(abs(s-28.)<9.&&p.y<crown-abs(s-28.)*.81||s>41.&&s<45.&&p.y<crown-7.)color=mix(a.earth,a.mist,.49);
 }else{
   float bed=81.+floor(13.*sin(TAU*xx2*17./3072.+seed));
   if(p.y<bed)color=mix(a.earth,a.mist,.59);
 }
}
void limb(inout vec3 col,vec2 p,vec2 a,vec2 b,float r,Ink ink){
 if(reed(p,a,b,r))col=ink.earth;
 if(reed(p,a+vec2(-r,.6),b+vec2(-r,.6),.65))col=ink.bark;
}
void blossom(inout vec3 col,vec2 p,Ink a){
 if(abs(p.x)+abs(p.y)>7.||abs(p.y)>4.||abs(p.x)>5.)return;
 col=a.dark;if(abs(p.x)+abs(p.y)<5.7)col=a.signal;
 if(slab(p-vec2(-1,1),vec2(1.5,.5)))col=a.cream;
}
void jelly(inout vec3 col,vec2 p,float size,float angle,Ink a){
 vec2 q=p/size;
 float b=1.+.10*sin(angle);
 if(ov(q,vec2(13.*b,9./b))&&q.y>=-3.){
    col=mix(col,a.rim,.50);
    if(rim(q,vec2(13.*b,9./b),1.)||q.y<=-2.)col=a.cream;
    if(ov(q-vec2(-3,2),vec2(2.,3.))||ov(q-vec2(3,1),vec2(2,3)))col=a.signal;
 }
 for(int i=0;i<5;i++){
    float x=(float(i)-2.)*4.;
    vec2 tip=vec2(x+3.*sin(angle+float(i)), -11.-float(i)*1.8);
    if(reed(q,vec2(x,-3),tip,.55))col=mix(a.rim,a.signal,.48);
 }
}
// Landmarks are assembled in their own material coordinates at the middle
// plane. Major sites alternate with smaller companions along the journey.
void landmark(inout vec3 c,vec2 p,float k,float m,float id,float time,Ink a){
 if(abs(p.x)>104.||p.y< -3.||p.y>105.)return;
 float r=rng(id,41.+worldSeed*7.);
 float h=47.+floor(13.*r);
 if(k<.5){
   if(m<.5){
     limb(c,p,vec2(-63,1),vec2(-35,17),3.,a);limb(c,p,vec2(-35,17),vec2(-8,22),4.,a);
     limb(c,p,vec2(-8,22),vec2(14,41),4.,a);limb(c,p,vec2(13,40),vec2(35,52),3.,a);
     limb(c,p,vec2(-14,20),vec2(-20,43),3.,a);limb(c,p,vec2(-20,43),vec2(-41,54),2.,a);
     limb(c,p,vec2(21,45),vec2(22,65),2.,a);
     for(int i=0;i<4;i++){float j=float(i);vec2 bud=p-vec2(-36.+19.*j,36.+floor(12.*sin(j*2.+r)));
       if(ov(bud,vec2(5,8)))c=bud.x< -1.?a.cream:a.bark;
       if(ov(bud-vec2(1,-2),vec2(2,4)))c=a.signal;}
   }else{
     limb(c,p,vec2(-12,-2),vec2(2,36),8.,a);limb(c,p,vec2(2,36),vec2(-3,h+9.),6.,a);
     for(int i=0;i<6;i++){float j=float(i),side=mod(j,2.)<1.?1.:-1.;
        vec2 u=p-vec2(side*(9.+2.*sin(j)),11.+j*8.);
        if(ov(u,vec2(16.-j*.8,6.))&&u.y>=-3.){c=u.y>-1.?a.signal:a.bark;if(rim(u,vec2(16.-j*.8,6.),1.))c=a.cream;}}
   }
 }else if(k<1.5){
   if(m<.5){
     for(int i=0;i<5;i++){float j=float(i);vec2 u=p-vec2(0,9.+j*3.);
       float fold=6.+floor(.31*abs(u.x))+floor(2.*sin(.14*u.x+j*.4));
       if(abs(u.x)<47.&&u.y<fold&&u.y>=fold-3.)c=mod(j,2.)<1.?a.rim:a.bark;
       if(abs(u.x)<45.&&u.y==fold-3.)c=a.earth;}
     vec2 sail=p-vec2(10,40);
     if(sail.x>= -19.&&sail.x<19.&&sail.y>=-8.&&sail.y<13.-abs(sail.x)*.63)
       c=sail.y<sail.x*.19?a.rim:a.cream;
     if(reed(sail,vec2(-19,-8),vec2(5,9),.6))c=a.signal;
   }else{
     vec2 head=p-vec2(17,35);
     if(abs(head.x)*.70+abs(head.y)<13.)c=head.x<0.?a.signal:a.rim;
     for(int i=0;i<4;i++){float j=float(i);
       if(reed(head,vec2(-5,1.+j),vec2(-43.+2.*j,14.+6.*j),1.1))c=j<2.?a.bark:a.signal;}
     if(reed(p,vec2(-36,2),vec2(6,20),2.)||reed(p,vec2(6,20),vec2(31,13),1.5))c=a.bark;
   }
 }else if(k<2.5){
   if(m<.5){
     vec2 u=p-vec2(-7,0);
     if(abs(u.x)<47.&&u.y>0.&&u.y<h-floor(abs(u.x)*.14)){
       float pleat=mod(u.x+48.+floor(2.*sin(u.y*.09)),10.);
       c=pleat<3.?a.earth:pleat<7.?a.bark:a.dark;
       if(u.y>h-8.-abs(u.x)*.14)c=a.rim;
       if(abs(u.x)<9.+u.y*.19&&u.y<39.)c=a.deep;
     }
     if(reed(u,vec2(-45,49),vec2(-16,24),1.)||reed(u,vec2(44,49),vec2(16,24),1.))c=a.signal;
   }else{
     limb(c,p,vec2(-18,0),vec2(0,22),3.,a);limb(c,p,vec2(18,0),vec2(0,22),3.,a);
     vec2 u=p-vec2(-3,34);u.y-=floor(u.x*.34);
     if(rim(u,vec2(29,13),3.)&&u.y<4.)c=a.rim;
     if(reed(u,vec2(-22,-5),vec2(5,13),.6)||reed(u,vec2(22,-6),vec2(5,13),.6))c=a.bark;
     if(ov(u-vec2(5,13),vec2(3.)))c=a.signal;
     if(reed(u,vec2(5,14),vec2(31,24.+floor(4.*sin(time))),.6))c=mix(a.rim,a.signal,.69);
   }
 }else if(k<3.5){
   vec2 u=p-vec2(-4,23);
   if(ov(u,vec2(31,22))){c=u.x< -12.?a.cream:u.x<10.?a.rim:a.bark;
     if(abs(u.y-5.-floor(4.*sin(u.x*.18)))<1.7)c=a.signal;
     if(abs(u.x+5.+floor(3.*sin(u.y*.29)))<1.)c=m>.5?a.signal:a.earth;
     if(m>.5&&reed(u,vec2(-6,0),vec2(13,13),.8))c=a.signal;}
   if(rim(u-vec2(30,4),vec2(13,12),3.)&&u.x>24.)c=a.rim;
   if(m<.5){
     if(reed(u,vec2(-26,0),vec2(-40,14),3.)||reed(u,vec2(-40,14),vec2(-49,16),2.))c=a.rim;
     if(slab(u-vec2(0,22),vec2(16,2))||ov(u-vec2(0,26),vec2(5,4)))c=a.bark;
   }else{
     if(abs(u.x+1.)<.50*(u.y+4.)&&u.y>-3.&&u.y<24.)c=a.deep;
     if(reed(u,vec2(-16,16),vec2(-5,2),1.)||reed(u,vec2(-5,2),vec2(6,19),1.))c=a.signal;
     vec2 shard=p-vec2(-40,8);if(abs(shard.x)+abs(shard.y*1.4)<10.)c=a.rim;
   }
 }else if(k<4.5){
   if(m<.5){
     for(int j=0;j<3;j++){float f=float(j),xx=-28.+f*29.,h1=h+13.*sin(f*2.4+id);
       limb(c,p,vec2(xx,0),vec2(xx+5.,h1),1.2,a);
       for(int l=0;l<4;l++){float n=float(l),side=mod(n,2.)<1.?1.:-1.;
         vec2 u=p-vec2(xx+4.+side*5.,h1-6.-n*8.);u.y-=floor(u.x*side*.62);
         if(ov(u,vec2(10,4)))c=n<2.?a.signal:a.bark;if(abs(u.y)<1.&&abs(u.x)<8.)c=a.cream;}
     }
   }else{
     vec2 v=p-vec2(-2,14);
     if(slab(v,vec2(38,9)))c=a.earth;if(slab(v-vec2(0,7),vec2(40,3)))c=a.bark;
     vec2 u=p-vec2(-7,35);
     if(ov(u,vec2(24.,19.))){c=a.deep;if(mod(floor(length(u*vec2(.84,1.05))),4.)<1.)c=a.earth;
       if(ov(u,vec2(7,5)))c=a.signal;if(ov(u,vec2(2)))c=a.cream;}
     if(reed(p,vec2(32,21),vec2(30,45),1.)||reed(p,vec2(30,45),vec2(6,39),1.))c=a.rim;
   }
 }else if(k<5.5){
   if(m<.5){
     for(int j=0;j<6;j++){float f=float(j);float xx=-32.+f*11.,sway=5.*sin(time*.55+f);
       limb(c,p,vec2(xx,0),vec2(xx+sway,18.+5.*sin(f)),1.,a);
       limb(c,p,vec2(xx+sway,18.+5.*sin(f)),vec2(xx-3.+sway,34.+7.*sin(f*3.)),1.,a);
       if(ov(p-vec2(xx+2.,7.),vec2(5,3)))c=a.bark;}
   }else{
     jelly(c,p-vec2(-19.,41.+3.*sin(time*.4)),1.24,time,a);
     jelly(c,p-vec2(22.,26.+2.*sin(time*.5)),.80,time+2.,a);
     jelly(c,p-vec2(-33.,14.),.49,time+4.,a);
   }
 }else if(k<6.5){
   if(m<.5){
     if(abs(p.x)<38.&&p.y>=1.&&p.y<34.)c=a.earth;
     if(abs(p.x)<42.&&p.y>=31.&&p.y<h-abs(p.x)*.48)c=mod(floor((p.x+42.)/6.),2.)<1.?a.signal:a.rim;
     if(slab(p-vec2(0,18),vec2(27,9)))c=a.deep;
     if(slab(p-vec2(0,9),vec2(32,2)))c=a.bark;
     for(int j=0;j<3;j++){float x=float(j)*15.-15.;if(ov(p-vec2(x,21),vec2(3,4)))c=a.cream;}
   }else{
     vec2 u=p-vec2(0,28);
     limb(c,p,vec2(-17,0),vec2(0,28),1.5,a);limb(c,p,vec2(17,0),vec2(0,28),1.5,a);
     if(rim(u,vec2(24),2.))c=a.earth;
     for(int j=0;j<7;j++){float f=float(j),h1=f*TAU/7.+id*.37;
       vec2 end=floor(24.*vec2(cos(h1),sin(h1))+.5);
       if(reed(u,vec2(0),end,.5))c=a.bark;
       if(slab(u-end+vec2(0,4),vec2(3.,1.)))c=a.rim;}
     if(ov(u,vec2(3)))c=a.signal;
   }
 }else if(k<7.5){
   if(m<.5){
     for(int j=0;j<2;j++){float sg=float(j)*2.-1.;vec2 u=vec2(p.x*sg,p.y);
       limb(c,u,vec2(-38,0),vec2(-33,26),4.,a);limb(c,u,vec2(-33,26),vec2(-19,48),3.,a);
       limb(c,u,vec2(-19,48),vec2(1,h),3.,a);limb(c,u,vec2(-26,37),vec2(-43,47),1.,a);
       blossom(c,u-vec2(-29,36),a);blossom(c,u-vec2(-15,51),a);}
   }else{
     for(int i=0;i<4;i++){float j=float(i),xx=-31.+21.*j,ht=28.+floor(14.*rng(id+j,31.));
       limb(c,p,vec2(xx,0),vec2(xx+3.,ht),2.5,a);
       if(reed(p,vec2(xx+2.,ht),vec2(xx+8.,ht+6.),1.)||reed(p,vec2(xx+8.,ht+6.),vec2(xx+11.,ht+2.),.7))c=a.rim;
       if(reed(p,vec2(xx+10.,ht+1.),vec2(xx+10.,ht-7.),0.))c=a.earth;
       if(ov(p-vec2(xx+10.,ht-9.),vec2(3.)))c=a.signal;}
   }
 }else{
   // The living engine swims above the seabed, with mantle, exposed anterior
   // eye, a near rowing fin and independent siphon filaments.
   vec2 q=p-vec2(4.*sin(time*.27+id),34.+3.*sin(time*.44+id));
   if(ov(q,vec2(37,18))){
     float line=floor(sqrt(sq(q.x*.72+11.)+sq(q.y+3.)));
     c=q.y>6.?a.bark:q.y< -5.?a.dark:a.earth;
     if(mod(line+floor(q.x*.13),5.)<1.)c=a.rim;
     if(m>.5&&q.x> -7.&&q.x<23.&&q.y>-11.&&q.y<6.&&mod(q.x+floor(q.y*.36),6.)<2.)c=a.signal;}
   vec2 fin=q-vec2(-9,-7);fin.y-=floor(fin.x*.28+4.*sin(time*.72)*fin.x/18.);
   if(ov(fin,vec2(16,5))){c=mod(fin.x,4.)<1.?a.signal:a.bark;}
   if(ov(q-vec2(28.,2.),vec2(5.,4.)))c=a.cream;
   if(ov(q-vec2(29.,2.),vec2(2.)))c=a.deep;
   for(int j=0;j<6;j++){float k2=float(j);vec2 bend=vec2(40.+3.*k2,-6.-k2+4.*sin(time+k2));
     vec2 tip=bend+vec2(10.+k2,-6.+5.*sin(time*.74+k2));
     if(reed(q,vec2(26,-4.-k2),bend,1.1)||reed(q,bend,tip,.6))c=mod(k2,2.)<1.?a.bark:a.rim;}
 }
}
void companions(inout vec3 c,vec2 p,float k,float tm,Ink a){
 if(abs(p.x)>37.||p.y<0.||p.y>36.)return;
 if(k<.5||k>3.5&&k<4.5||k>6.5&&k<7.5){
   limb(c,p,vec2(-7,0),vec2(2,20),2.,a);limb(c,p,vec2(2,19),vec2(16,31),1.,a);
   if(ov(p-vec2(-1,12),vec2(7,3)))c=a.bark;if(ov(p-vec2(12,29),vec2(5,3)))c=a.signal;
 }else if(k>4.5&&k<5.5||k>7.5){
   for(int i=0;i<4;i++){float j=float(i),x=-13.+j*8.;
    if(reed(p,vec2(x,0),vec2(x+floor(2.*sin(tm+j)),8.+j*3.),1.))c=a.bark;
    if(rim(p-vec2(x+2.,19.+4.*sin(tm+j)),vec2(2.),.8))c=a.rim;}
 }else if(k<1.5||k>2.5&&k<3.5){
   if(p.y>=1.&&p.y<11.-abs(p.x+4.)*.35&&abs(p.x+4.)<23.)c=a.bark;
   if(reed(p,vec2(-12,2),vec2(3,16),1.))c=a.rim;
   if(reed(p,vec2(3,16),vec2(10,5),.8))c=a.signal;
 }else{
   if(slab(p-vec2(0,8),vec2(17,7)))c=a.earth;
   if(slab(p-vec2(0,16),vec2(19,2)))c=a.bark;
   if(rim(p-vec2(-10,2),vec2(4),1.5)||rim(p-vec2(11,2),vec2(4),1.5))c=a.dark;
 }
}
float cavity(vec2 where,float k,float seed){
 float site=quarryEpoch*16.+floor(where.x/128.);
 float dx=mod(where.x,128.)-(39.+floor(48.*siteRandom(site,seed+22.)));
 float y=8.+floor(22.*siteRandom(site,seed+8.));
 vec2 q=vec2(dx,where.y-y)/vec2(7.+17.*siteRandom(site,4.),5.+10.*siteRandom(site,5.));
 return dot(q,q);
}
float mineRadius(float age){
 float grow=smoothstep(.60,.82,age),heal=1.-smoothstep(2.75,3.92,age);
 return (12.+16.*fracture)*grow*heal;
}
vec2 cutCenter(float captured,float k,float seed){
 // The firing coordinates stay in world space even while the camera scrolls.
 float aim=96.+floor(23.*siteRandom(floor(captured),seed+17.));
 float x=BLOCK*(floor((trip(captured)+83.+aim)/BLOCK)+.5);
 return vec2(x,ground(x,k,seed)-6.);
}
bool missing(vec2 bc,vec2 hit,float radius){
 if(radius<1.)return false;
 vec2 d=vec2(difference(bc.x,hit.x),bc.y-hit.y);
 float jitter=1.8*(siteRandom(quarryEpoch*(FRAME_WIDTH/4.)+floor(bc.x/4.),floor(bc.y/4.)+27.)-.5);
 return dot(d*vec2(.94,1.),d*vec2(.94,1.))<sq(max(0.,radius+jitter));
}
float supportHeight(float x,float surface,vec2 hit,float radius){
 if(radius<1.||abs(difference(x,hit.x))>radius+4.)return surface;
 for(int i=0;i<13;i++){
   float y=surface-float(i)*BLOCK;
   vec2 block=BLOCK*(floor(vec2(x,y-1.)/BLOCK)+.5);
   if(!missing(block,hit,radius))return y;
 }
 return surface-52.;
}
vec3 mineral(vec2 w,float k,float face,float g,float seed,Ink a){
 vec2 cell=floor(w/BLOCK),local=mod(floor(w),BLOCK);
 float d=g-w.y, grain=siteRandom(cell.x,cell.y+3.*seed);
 vec3 v=mix(a.earth,a.bark,.10+.22*floor(grain*4.)/3.);
 if(k<.5){
    float hypha=abs(mod(cell.y+floor(3.*sin(cell.x*.13))+floor(cell.x*.23),13.)-6.);
    if(hypha<1.&&local.y<1.5)v=mix(a.rim,a.signal,.45);
 }else if(k<1.5){
    float sheet=mod(w.y+floor(2.*sin(w.x*.08))+floor(cell.x*.05),7.);
    v=sheet<1.?a.earth:sheet<4.?a.bark:a.rim;
    if(face>.5&&grain>.68)v=mix(v,a.deep,.52);
 }else if(k<2.5){
    v=mix(a.earth,a.bark,.20+.28*step(.52,fract(cell.x*.126+cell.y*.026)));
    if(mod(w.x+floor(3.*sin(w.y*.18)),8.)<1.&&detail>.25)v=a.bark;
 }else if(k<3.5){
    v=grain>.66?a.rim:a.bark;
    float crack=abs(mod(w.x+2.*w.y+floor(cell.y*.57)*3.,41.)-20.);
    if(crack<1.8)v=face>.5?a.signal:a.earth;
    if(mod(w.y+floor(3.*sin(w.x*.11)),17.)<2.&&d<26.)v=mix(a.earth,a.signal,.45);
 }else if(k<4.5){
    if(face<.5&&mod(cell.x+floor(2.*sin(cell.y)),19.)<2.)v=a.bark;
    if(face>.5&&mod(floor(length(vec2(mod(w.x,128.)-64.,w.y-5.))),5.)<1.)v=a.rim;
 }else if(k<5.5||k>7.5){
    if(grain>.88&&local.y>2.&&local.x<2.)v=a.rim;
    if(mod(cell.x-floor(cell.y*.38),23.)<1.&&d>9.)v=a.dark;
 }else if(k<6.5){
    float plank=mod(w.x+floor(w.y/14.)*6.,13.);
    v=plank<1.?a.dark:plank<3.?a.bark:a.earth;
    if(plank==6.&&mod(w.y,14.)<2.)v=a.rim;
 }else{
    if(mod(w.y,8.)<1.||mod(w.x+floor(w.y/8.)*8.,17.)<1.)v=a.dark;
    if(mod(w.y,8.)>6.&&d<29.)v=a.bark;
 }
 if(d<1.)v=mix(a.rim,a.cream,.38);
 else if(d<4.)v=a.bark;
 else if(d<7.&&local.y<2.&&grain>.38)v=a.dark;
 if(d>25.)v=mix(v,a.deep,.24+.15*step(.45,grain));
 if((local.x==0.||local.y==0.)&&grain>.60&&texels>.26)v=mix(v,a.dark,.26);
 return v;
}
void stamp(inout vec3 c,vec2 p,vec2 foot,float col,float row,float scale,float lit){
 vec2 q=floor((p-foot)/scale)+vec2(16.,2.);
 if(min(q.x,q.y)<0.||max(q.x,q.y)>31.)return;
 vec4 s=IMG_NORM_PIXEL(castAtlas,(32.*vec2(col,row)+q+.5)/vec2(256,128));
 if(s.a>.5)c=s.rgb*lit;
}
void worker(inout vec3 c,vec2 q,float k,float face,float tm,float hostile,Ink a){
 if(abs(q.x)>22.||q.y<0.||q.y>33.)return;
 if(hostile>.5)q.x=-q.x;
 float f=floor(2.*sin(tm*2.2+hostile*2.));
 vec3 trim=hostile>.5?a.bark:a.signal;
 if(k>4.5&&k<5.5||k>7.5){
    vec2 u=q-vec2(0,9.+floor(1.6*sin(tm)));
    if(ov(u,vec2(13.,6.)))c=u.y>2.?a.rim:a.earth;
    if(ov(u-vec2(5,4),vec2(6.,5.)))c=a.bark;
    if(ov(u-vec2(6,5),vec2(4.,3.)))c=trim;
    if(slab(u-vec2(15,0),vec2(4.,1.)))c=a.cream;
    if(reed(u,vec2(-9,1),vec2(-15,5.+f),1.)||reed(u,vec2(-9,-1),vec2(-14,-4.-f),1.))c=a.bark;
 }else{
    if(reed(q,vec2(-2,9),vec2(-5.-f,1),1.)||reed(q,vec2(2,9),vec2(4.+f,1),1.))c=a.dark;
    if(slab(q-vec2(0,11),vec2(5.,5.)))c=a.earth;
    if(slab(q-vec2(-3,11),vec2(1.,4.)))c=a.rim;
    if(ov(q-vec2(0,20),vec2(5.5,6.)))c=trim;
    if(slab(q-vec2(3,20),vec2(3.,2.)))c=a.dark;
    if(slab(q-vec2(4,21),vec2(1.2,.6)))c=a.cream;
    if(reed(q,vec2(3,14),vec2(8,12),1.)||reed(q,vec2(8,12),vec2(14,16),1.))c=a.bark;
    if(slab(q-vec2(14,16),vec2(3.,1.)))c=a.rim;
    if(k<.5&&ov(q-vec2(-1,25),vec2(7.,3.)))c=a.rim;
    if(k> .5&&k<1.5&&q.y>=24.&&q.y<31.-abs(q.x)*.81)c=a.cream;
    if(k>1.5&&k<2.5&&rim(q-vec2(-4,22),vec2(5),1.2))c=a.signal;
    if(k>2.5&&k<3.5&&q.y>=21.&&q.y<=24.&&q.x>=-6.&&q.x<=1.)c=a.cream;
    if(k>3.5&&k<4.5&&q.y>24.&&q.y<29.-abs(q.x+1.)*.51)c=a.signal;
 }
}
void disturbance(inout vec3 color,vec2 w,vec2 hit,float k,float m,float time,Ink a){
 float age=fireAge-.60;
 if(age<0.||age>2.6)return;
 vec2 q=vec2(difference(w.x,hit.x),w.y-hit.y);
 if(abs(q.x)>116.||q.y< -32.||q.y>66.)return;
 float spread=sqrt(sat(age/.61))*(10.+17.*fracture);
 float distance=length(q*vec2(.83,.97));
 float flash=1.-smoothstep(.08,.72,age);
 if(distance<spread&&age<.74&&grid(w)<.20+.55*flash)
    color=mix(color,a.signal,flash*(.26+.32*flare));
 if(age<.60&&abs(distance-spread)<1.3&&q.y> -4.)color=mix(a.cream,a.signal,age);
 for(int i=0;i<18;i++){
    float f=float(i),angle=.21+2.72*rng(f,27.+worldSeed),speed=19.+53.*rng(f,79.);
    vec2 v=vec2(cos(angle)*speed*(.78+.45*fracture),sin(angle)*speed);
    vec2 center=floor(vec2(v.x*age,v.y*age-35.*age*age)+.5);
    vec2 delta=q-center;
    if(abs(delta.x)>6.||abs(delta.y)>6.||w.y<ground(w.x,k,worldSeed*TAU+k*.49)-3.)continue;
    float r=1.+floor(2.5*rng(f,9.));
    if(abs(delta.x)+abs(delta.y)*.83<r*1.55&&abs(delta.x)<r+1.)
       color=delta.y>0.?a.rim:mod(f,4.)<1.?a.signal:a.earth;
 }
}
void main(){
 vec2 screen=floor(gl_FragCoord.xy/RENDERSIZE*vec2(320.,180.))+.5;
 float k=clamp(floor(vignette+.5),0.,8.);
 float m=smoothstep(.12,.88,opposite),seed=worldSeed*TAU+k*.49;
 quarryEpoch=floor(motionClock/128.);
 float tr=trip(motionClock),tm=motionClock*(TAU/8.);
 float zoom=exp2((cameraZoom-.5)*1.58);
 vec2 p=floor((screen-vec2(110.,51.))/zoom+vec2(110.,51.)+vec2((cameraX-.5)*76.,(cameraY-.5)*51.));
 Ink a=colors(k,m);vec3 c=a.sky;
 gradSky(c,p,tr,k,m,seed,a);
 float mx=p.x+floor(tr*.625),site=quarryEpoch*5.+floor(mx/256.);
 float localX=mod(mx,256.)-(116.+floor(48.*siteRandom(site,seed+11.)));
 if(site==1.)localX=mod(mx,256.)-95.;
 float scaleX=.82+.38*siteRandom(site,seed+18.);
 float scaleY=.74+.50*siteRandom(site,seed+34.);
 vec2 set=vec2(localX/(scaleX*(.87+.26*width)),(p.y-(42.+floor(14.*siteRandom(site,seed+7.))))/scaleY)/(.87+.26*shape);
 float kindOfSite=siteRandom(site,seed+56.);
 float look=floor(4093.*siteRandom(site,seed+5.));
 if(kindOfSite>.76)set.x=-set.x;
 if(k>7.5){
    vec2 animal=vec2(p.x-(175.+54.*sin(fieldWave(tr)*3.+seed)),p.y-52.);
    animal/=vec2(.86+.30*field(tr,512.,seed+75.),.84+.35*field(tr,256.,seed+91.));
    landmark(c,animal,k,m,1.,tm,a);
    companions(c,set,k,tm,a);
 }else{
    // At least one full subject in each adjacent pair; the other site may
    // carry an open cutting or a group of small local props.
    bool mainSite=mod(site,2.)==floor(2.*siteRandom(floor(site*.5),seed+111.))||kindOfSite>.72;
    if(site==1.)mainSite=true;
    if(mainSite){
      landmark(c,set,k,m,look,tm,a);
      if(kindOfSite>.48)companions(c,(set-vec2(-72.,0.))/.73,k,tm,a);
    }else{
      companions(c,set,k,tm,a);
      if(kindOfSite>.29)companions(c,vec2(-1.,1.)*(set-vec2(48.+11.*kindOfSite,3.))/.64,k,tm,a);
    }
 }
 vec2 w=vec2(p.x+floor(tr),p.y);
 float g=ground(w.x,k,seed);
 vec2 bc=BLOCK*(floor(w/BLOCK)+.5);
 vec2 hit=cutCenter(shotClock,k,seed);
 float radius=mineRadius(fireAge);
 bool hole=missing(bc,hit,radius);
 float cv=cavity(bc,k,seed);
 vec3 behindTerrain=c;
 if(w.y<=g){
    c=mix(a.deep,a.earth,.21+.09*step(.54,grid(w)));
    if(!hole&&cv>.65)c=mineral(vec2(worldX(w.x),w.y),k,m,g,seed,a);
    else if(!hole&&cv>.40)c=mix(a.dark,a.bark,.31);
    if(!hole&&cv>.65&&missing(bc+vec2(0,BLOCK),hit,radius))c=a.rim;
    if(hole){
      // An actual opening through the roadbed exposes the far wall and the
      // severed rock courses. Each 4-pixel cell shares its topology.
      float seam=mod(w.x+floor(w.y*.20),8.);
      c=mix(behindTerrain,a.dark,.17+.28*smoothstep(2.,23.,hit.y-w.y));
      if(seam<1.&&w.y<hit.y-5.)c=mix(c,a.earth,.16);
      if(!missing(bc-vec2(0,BLOCK),hit,radius))c=a.dark;
    }
 }
 // A second figure occupies a world site, not a mirrored copy of the courier.
 float workerCell=floor(w.x/256.);
 float workerID=quarryEpoch*8.+workerCell;
 float npcWorld=workerCell*256.+60.+floor(132.*siteRandom(workerID,seed+82.));
 if(abs(npcWorld-w.x)<35.){
    vec2 npc=vec2(npcWorld-floor(tr),supportHeight(npcWorld,ground(npcWorld,k,seed),hit,radius)+1.);
    if(k>5.5&&k<7.5)stamp(c,p,npc,1.+mod(floor(motionClock*1.5),6.),1.,.82,.80);
    else worker(c,p-npc,k,m,tm,1.,a);
 }
 float runnerWorld=83.+floor(tr);
 vec2 runner=vec2(83.,supportHeight(runnerWorld,ground(runnerWorld,k,seed),hit,radius)+1.);
 float jumpPx=floor(leap*30.+.5);
 if(k>5.5&&k<7.5){
    stamp(c,p,runner+vec2(0,jumpPx),leap>.02?7.:1.+mod(floor(motionClock*4.5),6.),0.,1.,1.);
    vec2 token=runner+vec2(144.*(.5-fract(motionClock/5.)),35.);
    if(picked<.5)stamp(c,p,token-vec2(0,6),0.,3.,.57,.90);
 }else worker(c,p-runner-vec2(0,jumpPx),k,m,tm,0.,a);
 // The full flight, crater and fragments use the position stored on the
 // trigger edge. Camera movement cannot drag the landing point.
 float flight=sat(fireAge/.60);
 if(fireAge<.60){
    vec2 origin=vec2(trip(shotClock)+96.,ground(trip(shotClock)+83.,k,seed)+15.);
    float dx=difference(hit.x,origin.x);
    vec2 missile=vec2(origin.x+dx*flight,mix(origin.y,hit.y,flight)+39.*4.*flight*(1.-flight));
    vec2 q=vec2(difference(w.x,missile.x),w.y-missile.y);
    vec2 tail=q+vec2(4.,(1.-2.*flight)*5.);
    if(ov(q,vec2(3.,2.)))c=a.cream;
    else if(ov(tail,vec2(4.,1.3)))c=a.signal;
 }
 disturbance(c,w,hit,k,m,tm,a);
 float practical=max(sat(burst),sat(lantern));
 vec2 hand=p-runner-vec2(12.,15.+jumpPx);
 if(practical>.015){
    float optic=length(hand);
    if(optic<3.+9.*practical&&grid(p)<practical*.7)c=mix(c,a.signal,.27+.48*flare);
    if((abs(hand.y)<.7&&abs(hand.x)<4.+16.*flare*practical)||
       (abs(hand.x)<.7&&abs(hand.y)<3.+7.*practical))c=mix(a.signal,a.cream,practical);
 }
 // Low notes excite the exposed seam, snares lift tiny chips beside the
 // local worker and hats catch suspended dust. They do not relight the sky.
 float seamX=mod(worldX(w.x)+46.,97.)-48.;
 if(abs(seamX)<9.&&w.y>g-5.&&w.y<=g&&kick>.15)
    c=mix(c,a.signal,kick*(.35+.30*step(abs(seamX),3.+4.*bass)));
 vec2 fx=p-runner;
 if(abs(fx.x+21.)<4.&&fx.y>=0.&&fx.y<2.+floor(6.*bass)){
    float core=abs(fx.x+21.)+.45*fx.y;
    if(core<3.4)c=mix(a.bark,a.signal,.32+.59*bass);
 }
 if(abs(fx.x-19.)<7.&&fx.y>0.&&fx.y<4.+13.*snare&&mod(fx.x+fx.y,5.)<1.)
     c=mix(c,a.rim,snare*.75);
 float grain=siteRandom(floor(worldX(w.x)/13.),floor(w.y/13.));
 vec2 mote=mod(vec2(worldX(w.x),w.y)+vec2(floor(3.*sin(tm*.5)),floor(7.*sin(tm*.5))),13.);
 if(w.y>g+2.&&grain>.88-.17*detail&&mote.x<1.1&&mote.y<1.1)
    c=mix(c,a.cream,.28+.48*hats+.16*energy);
 gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
