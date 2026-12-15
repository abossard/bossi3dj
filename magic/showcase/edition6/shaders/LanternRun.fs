/*{
 "ISFVSN":"2.0",
 "DESCRIPTION":"Lantern Run. Four travelling cut-paper tableaux on a 320 by 180 pixel stage.",
 "CREDIT":"Original world art for bossi3dj, 2026",
 "CATEGORIES":["Generator"],
 "IMPORTED":{"characters":{"PATH":"LanternSprites.png"}},
 "INPUTS":[
 {"NAME":"motionClock","TYPE":"float","MIN":0.0,"MAX":1000000.0,"DEFAULT":0.0},
 {"NAME":"opposite","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"bodyHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"accentHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"detail","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.55},
 {"NAME":"shape","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
 {"NAME":"bass","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"kick","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"snare","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"hats","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"energy","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"width","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
 {"NAME":"episode","TYPE":"float","MIN":0.0,"MAX":3.0,"DEFAULT":0.0},
 {"NAME":"leap","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"lantern","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"picked","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
 {"NAME":"cameraZoom","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
 {"NAME":"cameraX","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
 {"NAME":"cameraY","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5}
 ]
}*/

const float TAU=6.2831853;
struct Ink { vec3 voidColor; vec3 dark; vec3 far; vec3 mid; vec3 face; vec3 rim; vec3 sky; vec3 lowSky; vec3 flame; vec3 gold; };
float sq(float x){return x*x;}
float clamp01(float x){return clamp(x,0.,1.);}
vec3 shiftHue(vec3 c,float turns){
    vec3 axis=vec3(.5773503);
    float a=turns*TAU;
    return clamp(c*cos(a)+cross(axis,c)*sin(a)+axis*dot(axis,c)*(1.-cos(a)),0.,1.);
}
Ink colors(float ep,float reverse) {
    Ink a;
    vec3 high,low,stone,light,fire;
    if(ep<.5){
        high=mix(vec3(.105,.12,.25),vec3(.10,.19,.26),reverse);
        low=mix(vec3(.93,.51,.38),vec3(.49,.66,.66),reverse);
        stone=mix(vec3(.38,.17,.27),vec3(.19,.30,.31),reverse);
        light=mix(vec3(.84,.48,.49),vec3(.55,.66,.56),reverse);
        fire=mix(vec3(1.,.82,.36),vec3(.99,.74,.34),reverse);
    }else if(ep<1.5){
        high=mix(vec3(.065,.18,.22),vec3(.28,.27,.34),reverse);
        low=mix(vec3(.60,.74,.51),vec3(.91,.81,.69),reverse);
        stone=mix(vec3(.18,.31,.27),vec3(.32,.30,.36),reverse);
        light=mix(vec3(.50,.64,.41),vec3(.74,.65,.65),reverse);
        fire=mix(vec3(1.,.43,.36),vec3(.79,1.,.86),reverse);
    }else if(ep<2.5){
        high=mix(vec3(.25,.12,.18),vec3(.10,.17,.29),reverse);
        low=mix(vec3(.97,.59,.32),vec3(.66,.64,.73),reverse);
        stone=mix(vec3(.39,.20,.16),vec3(.26,.29,.38),reverse);
        light=mix(vec3(.85,.47,.27),vec3(.61,.65,.70),reverse);
        fire=mix(vec3(1.,.85,.47),vec3(.65,.90,.87),reverse);
    }else{
        high=mix(vec3(.17,.11,.27),vec3(.18,.16,.24),reverse);
        low=mix(vec3(.76,.51,.73),vec3(.54,.60,.66),reverse);
        stone=mix(vec3(.33,.20,.36),vec3(.27,.25,.32),reverse);
        light=mix(vec3(.65,.44,.61),vec3(.68,.68,.71),reverse);
        fire=mix(vec3(1.,.70,.40),vec3(.91,.92,.78),reverse);
    }
    a.sky=shiftHue(high,bodyHue);a.lowSky=shiftHue(low,bodyHue);
    a.mid=shiftHue(stone,bodyHue);a.face=shiftHue(mix(stone,light,.48),bodyHue);
    a.rim=shiftHue(light,bodyHue);
    a.far=mix(a.mid,a.lowSky,.34);
    a.voidColor=mix(vec3(.038,.035,.058),a.mid,.11);
    a.dark=mix(a.voidColor,a.mid,.40);
    a.flame=shiftHue(fire,accentHue);
    a.gold=mix(a.flame,vec3(1.,.99,.88),.63);
    return a;
}
float randSite(float i,float salt) {
    vec2 p=fract(vec2(i*.03713+salt*.01721,i*.01967+salt*.05431));
    p+=dot(p,p.yx+19.17);
    return fract(p.x*p.y);
}
bool rect(vec2 q,float x,float y,float w,float h){return q.x>=x&&q.x<x+w&&q.y>=y&&q.y<y+h;}
bool disc(vec2 q,vec2 r){vec2 d=q/r;return dot(d,d)<=1.;}
bool ring(vec2 q,vec2 r,float w){return disc(q,r)&&!disc(q,max(vec2(.5),r-vec2(w)));}
bool beam(vec2 p,vec2 a,vec2 b,float w){
    vec2 v=b-a;float u=clamp01(dot(p-a,v)/max(1.,dot(v,v)));
    vec2 d=p-floor(a+v*u+.5);return max(abs(d.x),abs(d.y))<=w;
}
bool pointed(vec2 p,vec2 r){return abs(p.x)<=r.x&&p.y>=0.&&p.y<r.y-abs(p.x)*.76;}
float stipple(vec2 p){
    vec2 q=mod(floor(p),4.);
    float a=mod(q.x,2.)*2.+mod(q.y,2.);
    float b=mod(floor(q.x*.5),2.)*2.+mod(floor(q.y*.5),2.);
    return (4.*a+b+.5)/16.;
}
float clockAngle(float t,float cycles){return TAU*(t/480.)*cycles;}
// Every layer closes at a whole number of unique sites. Neighbours of the
// last and first site are shared, including their skyline silhouettes.
float site(float x,float cell,float loop){return floor(mod(x,loop)/cell);}
float lane(float x,float cell){return mod(x,cell);}
void lamp(inout vec3 c,vec2 q,Ink a,float lit) {
    if(abs(q.x)>5.||abs(q.y)>7.)return;
    if(beam(q,vec2(-2,4),vec2(0,6),.5)||beam(q,vec2(0,6),vec2(2,4),.5))c=a.dark;
    if(rect(q,-3.,-3.,7.,7.))c=a.voidColor;
    if(rect(q,-2.,-2.,5.,5.))c=mix(a.mid,a.flame,.36+.64*lit);
    if(rect(q,-1.,-1.,2.,3.))c=mix(a.face,a.gold,lit);
    if(rect(q,-4.,3.,9.,1.)||rect(q,-2.,-4.,5.,1.))c=a.dark;
    if(q.x==-3.&&q.y>-3.&&q.y<3.)c=a.rim;
}
void backdrop(inout vec3 c,vec2 p,float t,float ep,float rev,Ink a){
    float xx=mod(p.x+floor(t*2.4),1152.);
    float stars=randSite(site(xx,16.,1152.),21.);
    float threshold=clamp01((p.y-39.)/149.);
    float bands=floor(threshold*11.+stipple(vec2(xx,p.y))*.58)/11.;
    c=mix(a.lowSky,a.sky,bands);
    float cl=lane(xx,192.);
    float ci=site(xx,192.,1152.);
    float yt=118.+floor(31.*randSite(ci,6.));
    float cloudHeight=4.+floor(3.*sin(cl*.14+ci));
    if(cl>12.&&cl<102.&&abs(p.y-yt)<cloudHeight-abs(cl-56.)*.07)
        c=mix(c,a.lowSky,.18);
    if(p.y==floor(126.+49.*stars)&&mod(xx,16.)==floor(stars*14.))
        c=mix(c,a.gold,.53);
    float mx=mod(xx+62.,576.)-288.,my=p.y-(137.+ep*3.);
    vec2 m=vec2(mx,my);float moonRadius=mix(20.,27.,rev);
    if(ep<.5){
        if(disc(m,vec2(moonRadius))&&!disc(m-vec2(11.+rev*14.,4.),vec2(moonRadius-5.)))
            c=mix(a.gold,a.lowSky,.40+.18*stipple(m));
    }else if(ep<1.5){
        // A low copper seed moon is scored by the winter branches.
        vec2 seedMoon=vec2(mod(xx+184.,576.)-288.,p.y-124.);
        if(disc(seedMoon,vec2(18,15))&&mod(seedMoon.y+floor(seedMoon.x*.19),10.)!=0.)
            c=mix(a.flame,a.lowSky,.59+.11*stipple(seedMoon));
        if(disc(seedMoon-vec2(4,3),vec2(4,2)))c=mix(a.sky,a.lowSky,.60);
    }else if(ep<2.5){
        // Rows of kiln smoke break the low iron sun into moving hot slivers.
        vec2 kiln=vec2(mod(xx+194.,576.)-288.,p.y-115.);
        if(disc(kiln,vec2(26.,14.))&&mod(kiln.y+floor(kiln.x*.095),8.)>2.)
            c=mix(a.flame,a.lowSky,.57);
        if(cl<79.&&p.y>115.+floor(cl*.20)&&p.y<119.+floor(cl*.20)+floor(3.*sin(cl*.19)))
            c=mix(c,a.mid,.26);
    }else{
        // High rigging: five punched stars connected like the joints of a hand.
        vec2 rig=vec2(mod(xx+188.,576.)-288.,p.y-139.);
        for(int g=0;g<5;g++){
            float k=float(g);
            vec2 pin=vec2(k*8.-16.,floor(6.*sin(k*1.1)));
            if(beam(rig,vec2(-3,-12),pin,0.))c=mix(c,a.rim,.52);
            if(abs(rig.x-pin.x)+abs(rig.y-pin.y)<2.5)c=a.gold;
        }
    }
    // Hand-cut serrated slopes, evaluated across the join between sites.
    float hx=mod(p.x+floor(t*4.8),2304.),hSite=site(hx,64.,2304.);
    float u=lane(hx,64.)/64.;
    float v=mix(randSite(hSite,11.+ep),randSite(mod(hSite+1.,36.),11.+ep),u);
    float ridge=floor(80.+v*27.+3.*abs(mod(hx,11.)-5.)/5.);
    if(detail>.30&&p.y>ridge+4.&&p.y<ridge+8.&&mod(xx+floor(p.y),83.)==2.)
        c=mix(c,a.gold,.31);
    if(p.y<=ridge)c=mix(a.far,a.lowSky,.22);
    if(p.y==ridge-2.&&mod(hx,13.)<8.)c=mix(a.rim,a.lowSky,.48);
    float bx=mod(p.x+floor(t*9.6),4608.);
    float cell=site(bx,64.,4608.),b=lane(bx,64.);
    float hh=74.+floor(30.*randSite(cell,12.+ep));
    if(ep<.5||ep>2.5){
        float turret=hh-abs(b-23.)*.76;
        if(b>12.&&b<35.&&p.y<turret)c=a.far;
        if(b==23.&&p.y>=hh&&p.y<=hh+7.)c=a.far;
        if(b>=24.&&b<31.&&p.y==hh+6.-floor((b-24.)*.32))c=a.rim;
        if(b>35.&&p.y<68.+5.*step(6.,mod(b,12.)))c=a.far;
        if(abs(b-23.)<=1.&&p.y>hh-18.&&p.y<hh-13.)c=a.lowSky;
    }else if(ep<1.5){
        float crown=hh-abs(b-31.)*.76;
        if(b>5.&&b<57.&&p.y<crown&&p.y>crown-12.-4.*step(4.,mod(b,9.)))c=a.far;
        if(abs(b-31.)<2.&&p.y<hh-9.)c=a.far;
        if(beam(vec2(b,p.y),vec2(31,64),vec2(17,hh-10.),1.))c=a.far;
    }else{
        if(b<56.&&p.y<68.+mod(b,17.)*.5)c=a.far;
        if(b>=36.&&b<=40.&&p.y<hh+4.)c=a.far;
        if(b>=35.&&b<=41.&&p.y>hh&&p.y<hh+4.)c=a.rim;
        if(p.y==60.&&mod(b,10.)<3.)c=a.lowSky;
    }
}
void pennants(inout vec3 c,vec2 q,Ink a,float seed,float t) {
    float x=mod(q.x,128.);
    float y=floor(132.+shape*6.+seed*9.)+floor(9.*sq((x-64.)/64.));
    if(q.y==y)c=a.dark;
    vec2 s=vec2(mod(x+2.,16.)-7.,q.y-y);
    if(s.y<0.&&s.y> -8.+abs(s.x)*1.1)
        c=mix(a.flame,a.rim,step(1.,mod(floor(x/16.),3.))*.72);
}
// Half-lit painted timber, keyed blocks and edge cuts rather than screen noise.
void post(inout vec3 c,vec2 p,float x,float y,float w,float h,Ink a) {
    if(!rect(p,x,y,w,h))return;
    c=a.dark;
    if(p.x==x||p.y==y+h-1.)c=a.rim;
    if(p.x==x+1.||mod(p.y-y,23.)==0.)c=a.face;
    if(w>5.&&p.x==x+w-2.)c=a.mid;
}
void canopy(inout vec3 c,vec2 q,float t,float h,Ink a){
    float ax=abs(q.x);
    float top=h-floor(ax*.39)-floor(1.7*abs(sin(ax*.105)));
    if(ax<=55.&&q.y>h-25.&&q.y<=top){
        float stripe=mod(floor((q.x+64.)/8.),2.);
        c=mix(a.face,mix(a.rim,a.flame,.36),stripe);
        if(q.y==top||mod(ax,16.)==0.)c=a.gold;
    }
    if(ax<57.&&q.y<=h-25.&&q.y>h-30.-floor((4.-abs(mod(q.x+1.,8.)-4.))*.73))
        c=mix(a.dark,a.rim,step(4.,mod(q.x+1.,8.)));
    if(ax<=1.&&q.y>h&&q.y<h+13.)c=a.gold;
    if(q.x>=1.&&q.x<14.&&q.y>=h+6.+floor(2.*sin(clockAngle(t,24.)+q.x*.2))
       &&q.y<h+12.-floor(q.x*.3))c=a.flame;
    for(int j=0;j<3;j++){
        float k=float(j),x=-36.+36.*k;
        post(c,q,x,47.,3.,h-78.,a);
        float swing=floor(2.*sin(clockAngle(t,48.)+k*2.));
        vec2 animal=q-vec2(x+swing,62.+floor(2.*sin(clockAngle(t,72.)+k*2.)));
        if(disc(animal,vec2(10,4))||beam(animal,vec2(5,1),vec2(10,9),1.)||
           rect(animal,8.,6.,7.,3.)||beam(animal,vec2(-5,-2),vec2(-8,-8),.7)||
           beam(animal,vec2(5,-1),vec2(6,-7),.7))c=mix(a.flame,a.rim,.45);
        if(rect(animal,-5.,1.,7.,2.))c=a.mid;
    }
    if(rect(q,-56.,42.,113.,5.))c=a.dark;
    if(rect(q,-57.,46.,115.,2.))c=a.rim;
}
void wheel(inout vec3 c,vec2 q,float t,float siteId,Ink a){
    float radius=31.+floor(7.*randSite(siteId,22.)+6.*shape);
    vec2 pivot=vec2(0.,83.);
    vec2 w=q-pivot;
    if(beam(q,vec2(-23,43),pivot,2.)||beam(q,vec2(23,43),pivot,2.))c=a.dark;
    if(beam(q,vec2(-23,43),pivot,0.)||beam(q,vec2(23,43),pivot,0.))c=a.face;
    if(ring(w,vec2(radius),2.)||ring(w,vec2(radius-4.),1.1))c=a.dark;
    float phase=siteId*.77+.06*sin(clockAngle(t,3.));
    for(int j=0;j<8;j++){
        float ang=phase+TAU*float(j)/8.;
        vec2 tip=floor(vec2(cos(ang),sin(ang))*radius+.5);
        if(beam(w,vec2(0),tip,.55))c=a.mid;
        vec2 seat=w-tip;
        if(rect(seat,-4.,-9.,9.,2.)||rect(seat,-4.,-8.,1.,7.)||rect(seat,4.,-8.,1.,7.))c=a.dark;
        if(seat.y==-10.&&abs(seat.x)<4.)c=a.rim;
    }
    if(disc(w,vec2(4)))c=a.face;
    if(disc(w,vec2(2)))c=a.flame;
}
void fair(inout vec3 c,vec2 q,float id,float t,float rev,Ink a){
    if(rev<.5){
        pennants(c,q,a,randSite(id,9.),t);
        if(mod(id,3.)<1.) {
            canopy(c,q-vec2(82.+floor(13.*randSite(id,2.)),0.),t,116.+floor(15.*randSite(id,8.)),a);
        }else if(mod(id,3.)<2.) {
            // A tethered paper ferry rises above the ticket wagon.
            vec2 kite=q-vec2(73.,110.+floor(4.*sin(clockAngle(t,16.))));
            if(disc(kite,vec2(24,21))){
                c=mod(floor((kite.x+25.)/7.),2.)<1.?a.rim:a.face;
                if(ring(kite,vec2(24,21),1.4))c=a.dark;
                if(kite.y< -15.)c=a.dark;
            }
            if(beam(kite,vec2(-11,-16),vec2(-5,-28),0.)||beam(kite,vec2(11,-16),vec2(5,-28),0.))c=a.mid;
            if(rect(kite,-6.,-32.,13.,5.))c=a.face;
            if(beam(q,vec2(29,45),vec2(71.,88.+floor(4.*sin(clockAngle(t,16.)))),0.))c=a.dark;
            if(rect(q,20.,44.,30.,18.))c=a.mid;
            if(rect(q,17.,59.,36.,5.))c=a.rim;
        }else{
            // A serpentine wooden shooting gallery has a narrow sawtooth roof.
            vec2 booth=q-vec2(83.,42.);
            post(c,booth,-34.,0.,4.,34.,a);post(c,booth,30.,0.,4.,34.,a);
            if(abs(booth.x)<37.&&booth.y>=30.&&booth.y<41.-mod(booth.x,11.)*.47)c=a.face;
            if(rect(booth,-35.,0.,70.,13.))c=a.mid;
            for(int k=0;k<3;k++){
                vec2 duck=booth-vec2(-23.+float(k)*20.,18.+floor(2.*sin(clockAngle(t,48.)+float(k))));
                if(disc(duck,vec2(5,2))||rect(duck,2.,0.,3.,5.)||rect(duck,4.,3.,3.,1.))c=a.flame;
            }
        }
    }else{
        if(mod(id,3.)<1.5)wheel(c,q-vec2(83.,0.),t,id,a);
        else{
            post(c,q,32.,43.,8.,60.,a);post(c,q,95.,43.,7.,47.,a);
            if(beam(q,vec2(36,103),vec2(99,90),1.))c=a.face;
            if(abs(q.x-60.)<=1.&&q.y>66.&&q.y<98.)c=a.dark;
            if(ring(q-vec2(60,62),vec2(8,6),1.5))c=a.face;
        }
        if(rect(q,130.,46.,9.,54.))c=a.dark;
        if(rect(q,132.,100.,34.,2.)||beam(q,vec2(132,88),vec2(150,101),.7))c=a.face;
        if(q.x==164.&&q.y>73.&&q.y<=100.)c=a.dark;
        lamp(c,q-vec2(164,70),a,.68+.29*bass);
    }
    vec2 b=q-vec2(206,0);
    if(abs(b.x)<29.&&b.y>=41.&&b.y<72.)c=a.dark;
    if(abs(b.x)<30.&&b.y<79.-floor(abs(b.x)*.25)&&b.y>=69.)
        c=mix(a.face,a.mid,step(5.,mod(b.x,9.)));
    if(rect(b,-25.,48.,51.,16.))c=rev<.5?a.face:a.voidColor;
    if(rect(b,-27.,47.,55.,2.))c=a.rim;
    for(int i=0;i<3;i++){
        float x=float(i)*15.-16.;
        if(rev<.5){lamp(c,b-vec2(x,56),a,.53+.17*cos(clockAngle(t,24.)+x)+.26*bass);}
        else if(beam(b,vec2(x-4.,49.),vec2(x+6.,61.),.8))c=a.mid;
    }
}
void thorn(inout vec3 c,vec2 p,vec2 a0,vec2 b,float w,float side,Ink a){
    if(beam(p,a0,b,w))c=a.dark;
    if(beam(p,a0+vec2(-w,1.),b+vec2(-w,1.),0.))c=a.face;
    for(int j=1;j<=3;j++){
        vec2 n=floor(mix(a0,b,float(j)/4.));
        vec2 tip=n+vec2(side*(5.+float(j)),7.);
        if(beam(p,n,tip,.6)||beam(p,n+vec2(0,2),tip,0.))c=a.mid;
    }
}
void rose(inout vec3 c,vec2 q,Ink a) {
    if(abs(q.x)+abs(q.y)>7.||abs(q.y)>4.||abs(q.x)>5.)return;
    c=a.dark;
    if(abs(q.x)+abs(q.y)<6.&&!(q.x==3.&&q.y==1.))c=mix(a.flame,a.mid,.34);
    if(rect(q,-3.,0.,3.,2.)||rect(q,0.,-2.,2.,1.))c=a.flame;
}
void briar(inout vec3 c,vec2 q,float id,float t,float rev,Ink a){
    float summit=117.+floor(11.*randSite(id,10.)+8.*shape);
    if(rev<.5&&mod(id,3.)>.5){
        // A fallen bole cuts diagonally across the low, open next clearing.
        thorn(c,q,vec2(14,41),vec2(42,69),4.,-1.,a);
        thorn(c,q,vec2(42,69),vec2(88,78),4.,1.,a);
        thorn(c,q,vec2(88,78),vec2(127,92),2.,1.,a);
        thorn(c,q,vec2(43,66),vec2(34,88),2.,-1.,a);
        rose(c,q-vec2(81,81),a);rose(c,q-vec2(119,93),a);
    }else if(rev<.5){
        for(int j=0;j<2;j++){
            float side=1.-2.*float(j);
            vec2 z=vec2((q.x-95.)*side,q.y);
            thorn(c,z,vec2(-64,37),vec2(-56,81),6.,-1.,a);
            thorn(c,z,vec2(-56,81),vec2(-36,107),5.,-1.,a);
            thorn(c,z,vec2(-36,107),vec2(-8,summit),4.,1.,a);
            thorn(c,z,vec2(-8,summit),vec2(14,summit-6.),2.,1.,a);
            thorn(c,z,vec2(-56,76),vec2(-78,95),2.,-1.,a);
            rose(c,z-vec2(-48,97),a);rose(c,z-vec2(-21,summit-2.),a);
        }
        if(q.x==96.&&q.y>88.&&q.y<summit-1.)c=a.dark;
        lamp(c,q-vec2(96,84),a,.84);
    }else{
        for(int j=0;j<3;j++){
            float k=float(j),x=28.+28.*k+floor(19.*randSite(id+k,5.));
            if(mod(id,3.)>1.5&&j==1)continue;
            float h=85.+floor(12.*randSite(id+k,23.))+7.*k;
            vec2 shaft=q-vec2(x,0.);
            post(c,shaft,-4.,41.,9.,h-41.,a);
            if(abs(shaft.x)+abs(shaft.y-h)<9.)c=a.rim;
            if(rect(shaft,-1.,h-5.,3.,10.))c=a.voidColor;
            if(abs(shaft.x)<8.&&shaft.y==h-12.)c=a.face;
            if(beam(shaft,vec2(2,h-16.),vec2(12,h-8.),1.))c=a.rim;
            if(shaft.x==11.&&shaft.y<h-8.&&shaft.y>h-27.)c=a.dark;
            if(disc(shaft-vec2(11,h-28.),vec2(4,5)))c=a.mid;
            if(rect(shaft,6.,h-32.,11.,2.))c=a.flame;
        }
    }
    vec2 trunk=q-vec2(199.,0.);
    thorn(c,trunk,vec2(2,37),vec2(10,76),5.,-1.,a);
    thorn(c,trunk,vec2(10,76),vec2(-4,104),3.,1.,a);
    thorn(c,trunk,vec2(-3,102),vec2(-25,116),2.,-1.,a);
    thorn(c,trunk,vec2(6,79),vec2(32,99),3.,1.,a);
    if(rev<.5){rose(c,trunk-vec2(28,98),a);rose(c,trunk-vec2(-19,112),a);}
}
void stamp(inout vec3 c,vec2 p,vec2 root,float col,float row,float size,float light){
    vec2 local=floor((p-root)/size)+vec2(16,2);
    if(local.x<0.||local.y<0.||local.x>=32.||local.y>=32.)return;
    vec2 uv=(vec2(col,row)*32.+local+.5)/vec2(256,128);
    vec4 s=IMG_NORM_PIXEL(characters,uv);
    if(s.a>.5)c=s.rgb*light;
}
void gear(inout vec3 c,vec2 q,float r,float angle,Ink a){
    float radius=length(q);
    if(radius>r+4.)return;
    float sectors=floor(r*.54);
    float phase=atan(q.y,q.x)+angle;
    float tooth=mod(phase*sectors/TAU,1.);
    if((radius>=r-3.&&radius<r)||(radius>=r&&radius<r+3.&&tooth>.15&&tooth<.61))
        c=radius>r-.75?a.rim:a.dark;
    for(int j=0;j<6;j++){
        float ang=TAU*float(j)/6.-angle;
        if(beam(q,vec2(0.),floor((r-3.)*vec2(cos(ang),sin(ang))),1.))c=a.face;
    }
    if(disc(q,vec2(4.)))c=a.voidColor;
    if(disc(q,vec2(1.4)))c=a.gold;
}
void mill(inout vec3 c,vec2 q,float id,float t,float rev,Ink a){
    float vibration=clockAngle(t,80.);
    if(rev<.5){
        float top=99.+floor(16.*randSite(id,4.)+8.*shape);
        if(rect(q,12.,40.,94.,top-40.)){
            c=a.mid;
            if(mod(q.y,8.)==0.&&mod(q.x+floor(q.y/8.)*6.,17.)<15.)c=a.dark;
            if(mod(q.x+floor(q.y/8.)*6.,17.)==0.)c=a.dark;
        }
        float roof=top+floor(mod(q.x-12.,31.)*.38);
        if(q.x>=11.&&q.x<106.&&q.y>=top&&q.y<=roof)c=q.y==roof?a.rim:a.dark;
        for(int j=0;j<3;j++){
            float k=float(j),xx=26.+31.*k;
            vec2 v=q-vec2(xx,65.);
            if(pointed(v,vec2(8.,22.))){
                c=mix(a.flame,a.face,.28+.23*step(2.,mod(v.y,6.)));
                if(abs(v.x)<1.||v.y==7.||v.y==13.)c=a.dark;
            }
        }
        post(c,q,18.,top,7.,26.,a);post(c,q,28.,top,5.,17.,a);
        gear(c,q-vec2(119,80),25.,vibration*.5,a);
        gear(c,q-vec2(151,60),12.,-vibration,a);
        post(c,q,163.,42.,5.,86.,a);post(c,q,222.,42.,5.,86.,a);
        post(c,q,162.,124.,66.,5.,a);
        float hook=84.+floor((9.+5.*shape)*sin(vibration*.5)+4.*kick);
        if(q.x==193.&&q.y>=hook+14.&&q.y<126.)c=a.rim;
        if(beam(q,vec2(193,hook+14.),vec2(184,hook+8.),.6)||beam(q,vec2(193,hook+14.),vec2(201,hook+8.),.6))c=a.face;
        stamp(c,q,vec2(192.,hook-22.),4.+mod(floor(t*1.5),4.),2.,1.,.88);
    }else{
        vec2 v=q-vec2(89.,39.);
        if(abs(v.x)<53.&&v.y>=0.&&v.y<84.-floor(abs(v.x)*.47)){
            c=a.mid;
            if(mod(floor(v.y/7.)+floor((v.x+floor(v.y/7.)*5.)/15.),4.)==0.)c=a.face;
            if(abs(v.x)<31.&&v.y<54.-floor(abs(v.x)*.75)){
                c=a.voidColor;
                float slat=mod(v.x+33.,9.);
                if(slat<2.&&v.y>5.+floor(11.*sin(vibration*.25)))c=a.face;
                if(v.y<8.&&mod(v.x+floor(t*3.),12.)<7.)c=a.rim;
            }
        }
        gear(c,q-vec2(180,72),29.,-vibration*.25,a);
        gear(c,q-vec2(220,88),13.,vibration*.5,a);
        if(rect(q,169.,44.,23.,3.)||beam(q,vec2(172,43),vec2(180,72),1.))c=a.dark;
    }
}
void parade(inout vec3 c,vec2 q,float id,float t,float rev,Ink a){
    if(rev<.5){
        for(int j=0;j<3;j++){
            float k=float(j),base=34.+k*81.+floor(6.*randSite(id+k,7.));
            if(mod(id,3.)>.5&&j==1)continue;
            float march=clockAngle(t,64.)+k*2.4;
            vec2 foot=vec2(base+floor(2.*sin(march)),43.);
            if(beam(q,foot+vec2(-12,0),foot+vec2(-7,29),1.)||
               beam(q,foot+vec2(12,0),foot+vec2(6,29),1.))c=a.dark;
            float scale=j==1?1.37:.84+.13*randSite(id+k,39.);
            if(j==1){
                // The lead figure carries a tall jointed ibis. Its paper bill
                // nods with the lifted knee; its copper wing folds at a hinge.
                vec2 bird=q-(foot+vec2(-3,41));
                float wing=floor(6.*sin(march));
                if(disc(bird,vec2(19,11)))c=a.dark;
                if(beam(bird,vec2(12,3),vec2(14,21),2.)||beam(bird,vec2(14,21),vec2(25,25.+wing*.5),2.))c=a.face;
                if(beam(bird,vec2(24,25.+wing*.5),vec2(41,21.+wing*.6),1.))c=a.gold;
                if(beam(bird,vec2(3,4),vec2(-21.,15.+wing),3.))c=a.rim;
                if(beam(bird,vec2(-2,1),vec2(-20.,7.+wing),1.))c=a.face;
            }else stamp(c,q,foot+vec2(0,17.+floor(sin(march))),4.+mod(floor(t*2.)+k,4.),2.,scale,.69);
            post(c,q,base+18.,48.,2.,70.+k*3.,a);
            vec2 v=q-vec2(base+20.,111.+k*3.);
            float rim=floor(2.*sin(march*.5+v.x*.13));
            if(v.x>=0.&&v.x<21.&&v.y<rim+5.&&v.y>rim-8.+floor(v.x*.22))
                c=mod(v.x+v.y+18.,6.)<2.?a.flame:a.face;
        }
    }else{
        // A draped proscenium frames the quiet glove. The stool and its anatomy
        // share a sprite, so the hanging curtain cannot slide under its feet.
        if(mod(id,3.)>.5){
            // Empty wings and a rope rack precede the single curtained stool.
            vec2 wing=q-vec2(128.,42.);
            if(abs(wing.x)<76.&&wing.y>=0.&&wing.y<12.-abs(wing.x)*.035)c=a.mid;
            post(c,wing,-59.,0.,4.,56.,a);post(c,wing,55.,0.,4.,65.,a);
            if(beam(wing,vec2(-57,56),vec2(57,65),0.))c=a.dark;
            for(int j=0;j<4;j++){
                float x=-45.+float(j)*28.;
                if(wing.x==x&&wing.y>26.+mod(x,13.)&&wing.y<58.+(x+45.)*.08)c=a.mid;
            }
            return;
        }
        vec2 s=q-vec2(127.,40.);
        if(abs(s.x)<79.&&s.y>=0.&&s.y<86.-floor(abs(s.x)*.13)){
            float pleat=mod(s.x+79.,12.);
            c=mix(a.dark,a.mid,.20+.52*step(7.,pleat));
            if(s.y<5.)c=a.dark;
            if(s.y>78.-floor(abs(s.x)*.14))c=a.rim;
        }
        float fringe=69.+floor(8.*abs(s.x)/76.);
        if(abs(s.x)<75.&&s.y>fringe&&s.y<fringe+3.)c=a.face;
        stamp(c,q,vec2(134.,43.),6.,3.,1.5,1.02);
        for(int j=0;j<5;j++){
            vec2 f=q-vec2(68.+float(j)*28.,42.);
            if(abs(f.x)<5.&&f.y>=0.&&f.y<=2.)c=a.voidColor;
            if(abs(f.x)<2.&&f.y==3.)c=a.flame;
            if(abs(f.x)<4.&&f.y==4.)c=mix(a.face,a.flame,.38);
        }
    }
}
void road(inout vec3 c,vec2 p,float tx,float ep,Ink a){
    if(p.y>38.)return;
    float x=mod(p.x+tx,13824.);
    if(p.y==38.){c=a.rim;return;}
    if(p.y>=34.){
        float seam=mod(x+floor((38.-p.y)*.5),23.);
        c=seam<1.?a.dark:a.face;
        if(mod(x,17.)<9.&&p.y==37.)c=mix(a.rim,a.gold,.28);
        return;
    }
    if(ep<.5||ep>2.5){
        c=mix(a.dark,a.mid,.30);
        float plank=mod(x,13.);
        if(plank<2.)c=a.voidColor;
        if(plank==2.)c=a.face;
        if(mod(p.y+floor(x/13.)*3.,18.)==0.&&plank>=4.&&plank<=7.)c=a.mid;
        if(p.y<18.+floor(3.*sin(TAU*x*88./13824.))){c=a.voidColor;}
        if(p.y==28.&&plank==8.)c=a.rim;
    }else{
        vec2 stone=vec2(mod(x+floor(p.y/8.)*9.,19.),mod(p.y,8.));
        c=stone.y<1.||stone.x<2.?a.voidColor:a.dark;
        if(stone.y==7.&&stone.x>2.)c=a.mid;
        if(mod(x,97.)<12.&&p.y<25.&&mod(x+floor(p.y*.4),6.)==1.)c=a.face;
    }
}
// Travelling footlights, thorn blossoms, pressure gauges or marionette
// footlights share the track's coordinates. Kick actuates their shutters;
// hats move the separate foil pennant, leaf, gauge needle or paper moth.
void verge(inout vec3 c,vec2 p,float tx,float ep,Ink a) {
    float world=mod(p.x+tx,13824.);
    vec2 q=vec2(mod(world+17.,96.)-48.,p.y-38.);
    if(abs(q.x)>13.||q.y<0.||q.y>16.)return;
    float lid=floor(3.*kick+.49);
    float turn=floor(3.*hats+.49);
    if(ep<.5){
        if(rect(q,-7.,0.,13.,3.))c=a.dark;
        if(rect(q,-5.,2.,9.,3.+lid))c=mix(a.rim,a.gold,.23+.73*kick);
        if(rect(q,-6.,4.+lid,11.,1.))c=a.face;
        if(rect(q,6.,1.,1.,12.))c=a.dark;
        if(beam(q,vec2(7,12),vec2(12.,9.+turn*2.),1.))c=a.flame;
    }else if(ep<1.5){
        if(beam(q,vec2(-5,0),vec2(-3,8),1.)||beam(q,vec2(-2,1),vec2(5,6),.7))c=a.dark;
        vec2 blossom=q-vec2(-3.,8.+lid);
        if(abs(blossom.x)+abs(blossom.y)<4.+lid)c=mix(a.rim,a.flame,.30+.70*kick);
        if(rect(blossom,-1.,0.,2.,2.))c=a.gold;
        if(beam(q,vec2(4,5),vec2(11.,6.+turn*2.),1.))c=a.rim;
    }else if(ep<2.5){
        if(rect(q,-8.,0.,15.,4.))c=a.voidColor;
        if(rect(q,-7.,1.,13.,2.))c=mix(a.face,a.flame,.05+.87*kick);
        if(rect(q,-6.,4.,2.,1.+lid)||rect(q,-2.,4.,2.,2.+lid)||rect(q,2.,4.,2.,1.+lid))c=a.flame;
        if(disc(q-vec2(8,8),vec2(5.,5.)))c=a.dark;
        if(disc(q-vec2(8,8),vec2(4.,4.)))c=a.rim;
        if(beam(q,vec2(8,7),vec2(5.+turn*2.,10.),.6))c=a.voidColor;
    }else{
        if(rect(q,-8.,0.,16.,3.))c=a.dark;
        for(int j=0;j<3;j++){
            float x=-6.+5.*float(j);
            if(rect(q,x,3.,3.,2.+lid))c=mix(a.rim,a.gold,.20+.80*kick);
        }
        if(beam(q,vec2(4,5),vec2(7,10),.6))c=a.mid;
        if(beam(q,vec2(7,10),vec2(10.,11.+turn),1.)||
           beam(q,vec2(7,10),vec2(3.,12.-turn),.7))c=a.rim;
    }
}
void frontRail(inout vec3 c,vec2 p,float t,float ep,Ink a) {
    float x=mod(p.x+floor(t*32.),15360.);
    float id=site(x,256.,15360.),q=lane(x,256.);
    float x0=21.+floor(31.*randSite(id,27.));vec2 d=vec2(q-x0,p.y);
    if(ep<.5||ep>2.5){
        if(abs(d.x)<3.&&d.y>17.&&d.y<44.)c=a.voidColor;
        if(d.x==-3.&&d.y>23.&&d.y<43.)c=a.face;
        if(abs(d.x)<=4.&&d.y>=42.&&d.y<45.)c=a.dark;
        if(d.y==45.&&abs(d.x)<3.)c=a.rim;
        if(rect(d,-15.,22.,27.,3.)||beam(d,vec2(3,24),vec2(19,17),1.))c=a.voidColor;
    }else{
        if(beam(d,vec2(-14,13),vec2(0,39),1.)||beam(d,vec2(0,36),vec2(-4,44),.7)||
           beam(d,vec2(-2,31),vec2(8,36),.6))c=a.voidColor;
        if(d.x== -4.&&d.y==44.)c=a.face;
    }
}
void main(){
    // Rasterize the design at logical pixel centers before looking up the
    // art, light, dither, depth planes or moving actors.
    vec2 screen=floor(gl_FragCoord.xy/RENDERSIZE*vec2(320,180))+.5;
    vec2 pivot=vec2(104.5,38.5);
    float zoom=exp2((cameraZoom-.5)*1.65);
    vec2 p=floor((screen-pivot)/zoom+pivot+vec2((cameraX-.5)*76.,(cameraY-.5)*52.));
    float t=mod(motionClock,480.),ep=floor(episode+.5),rev=smoothstep(.16,.84,opposite);
    Ink a=colors(ep,rev);
    vec3 c=a.sky;backdrop(c,p,t,ep,rev,a);
    // Two art cuts share a registration line. A four-pixel ordered pattern
    // exposes the opposite set piece in order without translucent ghost shapes.
    float side=rev>stipple(p)?1.:0.;
    float b=mod(p.x+floor(t*19.2)-(ep>2.5&&side>.5?141.:0.),9216.);
    vec2 q=vec2(lane(b,256.),p.y);
    float id=site(b,256.,9216.);
    if(ep<.5)fair(c,q,id,t,side,a);
    else if(ep<1.5)briar(c,q,id,t,side,a);
    else if(ep<2.5)mill(c,q,id,t,side,a);
    else parade(c,q,id,t,side,a);
    // Small creatures cross the middle plane, above the road in silhouette.
    float mx=mod(p.x+floor(t*12.8),6144.);
    float swarm=site(mx,128.,6144.);
    float baseY=90.+floor(18.*randSite(swarm,83.));
    float flyers=2.+floor(3.*detail+2.*hats);
    for(int k=0;k<7;k++){
        float j=float(k);if(j>=flyers)break;
        float ang=clockAngle(t,48.)+swarm*2.+j*1.9;
        vec2 perch=vec2(12.+13.*j+(4.+5.*width)*sin(ang),
                        baseY+7.*cos(ang+j)+9.*snare*sin(j+1.));
        vec2 air=vec2(lane(mx,128.),p.y);
        if(ep<1.5){
            if(abs(air.x-floor(perch.x))<=1.&&air.y==floor(perch.y))c=mix(a.rim,a.gold,.50+.48*hats);
        }else if(side<.5&&k<2){
            stamp(c,air,floor(perch),1.+mod(floor(t*3.)+j,3.),2.,.50,.64);
        }
    }
    float tx=floor(t*28.8);road(c,p,tx,ep,a);
    if(p.y>=35.&&p.y<=42.){
        float pool=clamp01(1.-abs(q.x-(ep<.5?164.:134.))/(19.+11.*width));
        if(pool>.0)c=mix(c,a.flame,pool*(.08+.17*bass+.15*energy));
    }
    verge(c,p,tx,ep,a);
    vec2 runner=vec2(104.,38.+floor(32.*clamp01(leap)+.5));
    float gait=1.+mod(floor(t*4.8),6.);
    float pose=leap>.02?7.:gait;
    vec2 chaser=vec2(48.+floor(6.*sin(clockAngle(t,40.))),38.);
    if(ep>1.5&&!(ep>2.5&&side>.5))
        stamp(c,p,chaser,gait,1.,1.,.70);
    // Ground contact stays below the actor after launch.
    if(p.y==38.&&abs(p.x-runner.x)<8.-3.*leap)c=mix(a.dark,a.mid,.1);
    float tokenPhase=fract(t/5.);
    float tokenX=104.+floor(144.*(.5-tokenPhase)+.5);
    vec2 token=vec2(tokenX,74.);
    float presented=smoothstep(.005,.075,tokenPhase)*(1.-smoothstep(.91,.995,tokenPhase));
    if(picked<.5&&presented>0.){
        vec3 noToken=c;
        vec2 dd=p-token;
        float halo=1.-clamp01((abs(dd.x)*.83+abs(dd.y))/12.);
        if(halo>.04)c=mix(c,a.flame,.095*floor(halo*5.)/5.);
        stamp(c,p,token-vec2(0,7.),0.,3.,.56,.90);
        c=mix(noToken,c,presented);
    }
    float spark=lantern;
    if(spark>.035){
        vec2 center=runner+vec2(9.,13.);
        vec2 d=p-center;float radius=5.+(1.-spark)*24.;
        if(abs(length(d)-radius)<1.3&&mod(floor(atan(d.y,d.x)*8.),3.)<1.)
            c=mix(c,a.flame,.30+.65*spark);
        stamp(c,p,center-vec2(0,12),1.+min(3.,floor((1.-spark)*4.)),3.,1.,.76+.22*spark);
    }
    stamp(c,p,runner,pose,0.,1.,1.);
    frontRail(c,p,t,ep,a);
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
