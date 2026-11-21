/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "An exposed brass orrery aligns its cold observatory iris with an eclipse and lowers a counterweight across the optical axis.",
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
const vec2 axisCenter=vec2(.23,.20);
// Involute-like flanks and an undercut root are cut through the entire wheel.
// There is real empty space between the spokes and behind the front bearings.
float gearBlank(vec2 q,float teeth,float arms){
    float r=max(.00001,length(q)),a=atan(q.y,q.x+.000001);
    float tooth=abs(fract(a*teeth/TAU+.5)-.5);
    float outside=.925+.075*(1.-smoothstep(.11,.35,tooth));
    float rim=max(r-outside,.765-r);
    float web=abs(sin(.5*arms*(a+.24*r)))*r-(.045+.012*(1.-r));
    web=max(web,r-.825);float hub=r-.235;
    float solid=max(.081-r,min(rim,min(hub,web)));
    // Counterbores punched into the rim travel with their own wheel.
    float index=floor(a*arms/TAU+.5);
    vec2 port=spin(-index*TAU/arms)*q-vec2(.842,0.);
    return max(solid,.031-length(port));
}
void gear(vec3 ro,vec3 rd,vec3 center,float radius,float thick,float teeth,float arms,
          float phase,float mat,inout Hit h){
    float slope=rd.z;if(abs(slope)<.0001)return;
    float a=(center.z-thick-ro.z)/slope,b=(center.z+thick-ro.z)/slope;
    float lo=max(.004,min(a,b)),hi=min(h.t,max(a,b));
    if(lo>=hi)return;
    vec2 start=spin(-phase)*(ro.xy+rd.xy*lo-center.xy)/radius;
    vec2 along=spin(-phase)*rd.xy/radius;
    float closest=clamp(-dot(start,along)/max(.00001,dot(along,along)),0.,hi-lo);
    if(length(start+along*closest)>1.012)return;
    float t=lo;vec2 uv=start;float g=gearBlank(uv,teeth,arms);
    bool front=g<.0002;
    if(!front){
        float speed=max(.018,length(along));
        for(int j=0;j<18;++j){
            t+=clamp(.66*g/speed,.0013,.087);
            if(t>hi)return;
            uv=start+(t-lo)*along;g=gearBlank(uv,teeth,arms);
            if(g<.0015)break;
        }
        if(g>.0025)return;
    }
    vec3 n=vec3(0.,0.,-sign(slope));
    if(g>-.037 || !front){
        float e=.0018;
        vec2 side=vec2(gearBlank(uv+vec2(e,0.),teeth,arms)-gearBlank(uv-vec2(e,0.),teeth,arms),
                       gearBlank(uv+vec2(0.,e),teeth,arms)-gearBlank(uv-vec2(0.,e),teeth,arms));
        vec3 edge=vec3(spin(phase)*(side/max(.0001,length(side))),0.);
        n=front?normalize(n+edge*.94*smoothstep(-.037,.0,g)):edge;
    }
    recordHit(t,n,mat,uv,h);
}
void annulus(vec3 ro,vec3 rd,vec2 center,float z,float inner,float outer,float thick,float mat,inout Hit h){
    if(abs(rd.z)<.0001)return;
    float lo=(z-sign(rd.z)*thick-ro.z)/rd.z;vec2 face=ro.xy+lo*rd.xy-center;
    if(length(face)>=inner && length(face)<=outer){
        float bevel=max(1.-smoothstep(0.,.024,length(face)-inner),1.-smoothstep(0.,.024,outer-length(face)));
        float signEdge=length(face)<.5*(inner+outer)?-1.:1.;
        vec2 normal=face/max(.0001,length(face))*signEdge;
        recordHit(lo,normalize(vec3(normal*bevel,-sign(rd.z))),mat,face,h);
    }
    vec2 o=ro.xy-center,v=rd.xy;
    float aa=max(.00001,dot(v,v)),bb=dot(o,v);
    for(int i=0;i<2;++i){
        float r=i==0?inner:outer,disc=bb*bb-aa*(dot(o,o)-r*r);
        if(disc<0.)continue;
        for(int j=0;j<2;++j){
            float t=(-bb+(j==0?-1.:1.)*sqrt(disc))/aa;
            if(t>.003 && t<h.t && abs(ro.z+t*rd.z-z)<thick){
                vec2 q=o+t*v;recordHit(t,vec3(normalize(q)*(i==0?-1.:1.),0.),mat,q,h);
            }
        }
    }
}
float aperture(vec2 q,float m,float t){
    float a=-.19+.39*m+.043*sin(.38*t)+.081*snare;
    vec2 slit=spin(a)*q;
    vec2 axes=mix(vec2(1.44+.08*shape,1.33+.11*structure),
                  vec2(.58+.23*structure,.058+.029*shape+.038*kick+.036*snare),m);
    float edge=(length(slit/axes)-1.)*min(axes.x,axes.y);
    return edge;
}
void iris(vec3 ro,vec3 rd,float t,float m,inout Hit h){
    float z=mix(-.49,-.77,m);
    annulus(ro,rd,axisCenter,z,1.32,1.61,.072,4.,h);
    annulus(ro,rd,axisCenter,z-.084,1.39,1.51,.024,2.,h);
    for(int i=0;i<9;++i){
        float k=float(i),ori=k*TAU/9.+.15+.27*m;
        vec3 n=normalize(vec3(.081*cos(ori),.081*sin(ori),-1.));
        float zi=z-.017*k;
        float dt=dot(vec3(axisCenter,zi)-ro,n)/dot(rd,n);
        if(dt<=.003 || dt>=h.t)continue;
        vec2 q=(ro+dt*rd).xy-axisCenter;float r=length(q);
        if(r>1.42 || aperture(q,m,t)<0.)continue;
        float az=atan(q.y,q.x+.000001),blade=az+.64*r+.29*m*r;
        float index=atan(sin(blade-ori),cos(blade-ori));
        if(abs(index)>.413)continue;
        float trailing=1.-smoothstep(.011,.056,.413-abs(index));
        vec2 face=spin(-ori)*q;
        vec3 bevel=n+vec3(-sin(ori),cos(ori),0.)*(.13*trailing);
        recordHit(dt,normalize(bevel),6.+.025*k,face,h);
    }
}
// The condenser forms a real secondary solar image in the optical train.
// Its polished shoulder sits behind the front shutter and before the gear deck.
vec2 opticalCenter(float m){
    return axisCenter+mix(vec2(.094,-.19),vec2(-.10,-.78),smoothstep(.26,.94,m));
}
float condenserRadius(float m){return mix(.492,.711,smoothstep(.27,.95,m));}
void condenser(vec3 ro,vec3 rd,float t,float m,inout Hit h){
    float z=-.054,d=(z-ro.z)/rd.z;
    if(d<.003 || d>=h.t)return;
    vec2 q=(ro+rd*d).xy-opticalCenter(m);float r=length(q);
    float a=atan(q.y,q.x+.000001);
    float lunar=condenserRadius(m)+.0016*sin(8.*a+.19*t);
    // A partly coated quartz optical element, clear across most of its area.
    if(r<lunar-.019-.133*m || r>lunar+.040)return;
    if(a<-.66+.94*m || a>2.68)return;
    float rim=r-lunar;
    vec3 n=normalize(vec3(q*(rim>.018?.51:-.18),-1.));
    recordHit(d,n,10.,vec2(a,rim),h);
}
float driveClock(float t){return .37*t+.28*bass+.12*kick;}
void watch(vec3 ro,vec3 rd,float t,float m,inout Hit h){
    float seconds=driveClock(t),open=mix(0.,.19,m);
    // A common pitch at the rim means adjacent teeth exchange at the same rate.
    vec3 c=vec3(-.68-open,-.28,.23),d=vec3(.77-open,-.43,.23);
    gear(ro,rd,c,1.03,.093,40.,6.,seconds*.50,1.,h);
    gear(ro,rd,d,.48,.092,18.,5.,-seconds*1.111+.090,2.,h);
    gear(ro,rd,vec3(.78-open,-.43,.66),.88,.102,36.,7.,-seconds*1.111+.14,1.,h);
    gear(ro,rd,vec3(-.14-open,.62,.69),.53,.082,22.,5.,seconds*1.818+.22,3.,h);
    gear(ro,rd,vec3(-1.13-open,.83,1.15),.76,.074,32.,5.,-seconds*.71+.12,3.,h);
    // Plate, deep rear optical cell, and two bridges at unequal axial positions.
    annulus(ro,rd,axisCenter,1.61,.58,1.37,.094,4.,h);
    annulus(ro,rd,axisCenter,1.46,.70,.755,.044,2.,h);
    annulus(ro,rd,axisCenter,1.84,.63,.92,.055,3.,h);
    for(int j=0;j<5;++j){
        float k=float(j),a=.41+k*TAU/5.;vec2 post=axisCenter+vec2(cos(a),sin(a))*1.30;
        shaft(ro,rd,vec3(post,-.34),vec3(post,1.79),.055,2.,h);
        annulus(ro,rd,post,-.32,.013,.107,.052,3.,h);
        shaft(ro,rd,vec3(post,-.397),vec3(post,-.330),.048,4.,h);
    }
    for(int j=0;j<2;++j){
        vec3 a=j==0?c:d;
        shaft(ro,rd,vec3(a.xy,-.23),vec3(a.xy,1.40),j==0?.112:.076,4.,h);
        annulus(ro,rd,a.xy,a.z-.13,.072,j==0?.199:.129,.046,2.,h);
        shaft(ro,rd,vec3(a.xy,-.22),vec3(a.xy,-.27),j==0?.081:.064,3.,h);
        vec2 b=a.xy+vec2(j==0?-.58:.50,.68);
        shaft(ro,rd,vec3(a.xy,-.112),vec3(b,-.104),.061,4.,h);
    }
    // The counterpoise moves along its own guide and draws the near shutter.
    vec2 pulley=axisCenter+vec2(-1.16,.74);
    gear(ro,rd,vec3(pulley,-.95),.181,.055,16.,4.,-seconds*1.92,2.,h);
    float drop=.28+.99*m+.16*(.5+.5*sin(.67*t))*(.68+.32*bass);
    vec3 tie=vec3(pulley+vec2(-.145,.026),-.95);
    vec3 base=tie-vec3(.026*sin(.67*t)*drop,drop,0.);
    shaft(ro,rd,tie,base,.015,3.,h);
    shaft(ro,rd,base,base-vec3(0.,.29,0.),.109,2.,h);
    shaft(ro,rd,base-vec3(0.,.17,0.),base-vec3(0.,.20,0.),.116,4.,h);
    condenser(ro,rd,t,m,h);
    iris(ro,rd,t,m,h);
}
vec3 stellar(vec3 ro,vec3 rd,float t,float m){
    vec2 p=(ro+rd*((3.42-ro.z)/rd.z)).xy-axisCenter;
    float radius=mix(.80,.54,m)+.12*shape,r=length(p),a=atan(p.y,p.x+.00001),outward=max(0.,r/radius-1.);
    float plume=.5+.5*sin(3.*a+.36*sin(7.*a)+.12*t);
    float gas=fb(vec2(cos(a),sin(a))*(7.+2.*outward)+vec2(outward*.81,-.22*t));
    float ray=.5+.5*cos(83.*a+22.*gas+4.*outward);
    vec3 solar=dye(vec3(1.1,.61,.21),accentHue),ember=dye(vec3(.94,.20,.056),bodyHue);
    vec3 col=vec3(.012,.019,.036)+solar*exp(-outward*(2.8+3.2*(1.-plume)))*(.16+.69*plume*gas)*(.52+.48*ray);
    col+=ember*exp(-sq((outward-.049-.040*sin(19.*a+t*.48))/.020))*plume*(.46+.31*snare);
    if(r<radius){
        float z=sqrt(max(.0,1.-sq(r/radius)));
        float grain=fb(p*26.+vec2(.083*t,0.));
        col=solar*(.81+.69*z)*(.72+.48*grain)+ember*.18*noiseField(p*96.);
    }
    vec2 offset=vec2(mix(.23,.021,m)+.025*sin(.31*t),.054-.061*m-.012*kick);
    float moon=length(p-offset)-radius*(.82+.156*m+.009*bass);
    col=mix(vec3(.012,.019,.028),col,smoothstep(-.004,.004,moon));
    float bead=length(p-normalize(-offset+vec2(.0,.003))*radius);
    col+=solar*exp(-sq(bead/.033))*(.74+.41*hats);
    return col;
}
float shadowAt(vec3 p,vec3 key,float m,float t){
    float z=mix(-.49,-.77,m);
    if(p.z<z+.01)return 1.;
    vec2 at=p.xy+key.xy*(z-p.z)/key.z-axisCenter;
    float gap=aperture(at,m,t);
    float outer=1.-smoothstep(1.51,1.63,length(at));
    float blocked=smoothstep(-.055,.049,gap)*outer;
    // The forward driving wheel projects a distinct oblique shadow on the rear
    // annulus. It stays attached to gear rotation as the camera crosses it.
    if(p.z>.48){
        vec2 castPoint=p.xy+key.xy*(.23-p.z)/key.z-vec2(-.68-.19*m,-.28);
        float casterDistance=gearBlank(spin(-.5*driveClock(t))*castPoint/1.03,40.,6.);
        blocked=max(blocked,1.-smoothstep(-.01,.07,casterDistance));
    }
    return 1.-.71*blocked;
}
void main(){
    float t=motionClock,m=smoothstep(.021,.977,opposite);
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    vec3 ro=mix(vec3(1.65,.85,-4.10),vec3(-.27,.47,-3.75),m);
    ro.x+=.20*(width-.5)+.076*sin(.16*t)+(.5-structure)*.46*(1.-m);
    ro.y+=(structure-.5)*.125*(1.-m);
    vec3 aim=mix(vec3(.04,.17,.20),vec3(.20,.20,.41),m);
    vec3 f=normalize(aim-ro),right=normalize(cross(vec3(0.,1.,0.),f)),up=cross(f,right);
    vec3 rd=normalize(f+(p.x*right+p.y*up)*mix(.357,.369,m));
    vec3 key=normalize(vec3(-.59,.65,-.54)),col=stellar(ro,rd,t,m);
    Hit h;h.t=100.;h.mat=0.;h.n=key;h.uv=vec2(0.);
    watch(ro,rd,t,m,h);
    if(h.mat>0.){
        vec3 point=ro+rd*h.t,n=h.n;
        vec3 brass=dye(vec3(.71,.37,.095),bodyHue),silver=dye(vec3(.52,.59,.60),accentHue);
        vec3 copper=dye(vec3(.59,.23,.075),accentHue),gunmetal=dye(vec3(.093,.145,.174),bodyHue);
        vec3 base=brass;
        if(h.mat>1.5)base=silver;
        if(h.mat>2.5)base=copper;
        if(h.mat>3.5)base=gunmetal;
        float r=length(h.uv),az=atan(h.uv.y,h.uv.x+.000001);
        float turning=cos(TAU*r*71.);
        float wear=fb(h.uv*vec2(14.,18.));
        base*=.83+.17*wear+.041*turning*detail;
        if(h.mat>=6. && h.mat<7.){
            float brushed=cos(h.uv.y*188.+11.*wear);
            float bevel=1.-smoothstep(.005,.050,abs(aperture(point.xy-axisCenter,m,t)));
            base=mix(gunmetal,brass*.63,.091+.12*wear+.047*(h.mat-6.));
            base*=.88+.049*brushed*detail;
            base+=silver*bevel*.36;
        }else if(h.mat<3.5){
            float inner=exp(-sq((r-.876)/.007))+.8*exp(-sq((r-.268)/.011));
            float marks=step(.83,fract(az*32./TAU))*(1.-smoothstep(.012,.031,abs(r-.900)));
            base*=1.-.46*inner-.26*marks*detail;
        }
        float shadow=shadowAt(point,key,m,t);
        col=metalSurface(point,n,rd,base,key,shadow,.27);
        // The bearing oil and the sliding edges catch a narrow second reflection.
        vec3 reflected=reflect(rd,n);
        float rake=exp(-sq((reflected.x+.67*reflected.y-.16)/.16))
                   +.51*exp(-sq((reflected.y-.12*reflected.z-.30)/.21));
        col+=silver*rake*(.025+.27*hats)*(.42+.58*shadow);
        if(h.mat>=6. && h.mat<7.){
            float nearSlit=exp(-sq(aperture(point.xy-axisCenter,m,t)/.084));
            float nearArc=exp(-sq((length(point.xy-opticalCenter(m))-condenserRadius(m))/.24));
            col+=gunmetal*(.063+.097*fb(h.uv*9.))+copper*nearSlit*nearArc*.42;
        }
        if(h.mat>9.5){
            float a=h.uv.x,rim=h.uv.y;
            float taper=smoothstep(-.66+.94*m,-.37+.94*m,a)*(1.-smoothstep(2.40,2.68,a));
            float plasma=.64+.36*fb(vec2(13.*a-.10*t,110.*rim+.14*t));
            float groove=exp(-sq((rim+.017)/.011));
            float core=exp(-sq((rim-.002)/(.0068+.0020*shape)));
            float corona=exp(-max(0.,rim)*77.)*smoothstep(-.003,.005,rim);
            vec3 hot=dye(vec3(1.12,.57,.17),accentHue);
            float intercepted=.55+.45*shadow;
            vec3 seat=metalSurface(point,n,rd,copper*.48,key,shadow,.28)*(.58+.34*groove);
            seat=mix(seat,vec3(.018,.026,.032),m*(1.-smoothstep(-.024,-.002,rim))*.92);
            col=seat+(hot*(1.95*core+corona*.54)+vec3(.83,.86,.75)*core*core)
                       *taper*plasma*intercepted*(.86+.16*energy+.09*snare);
        }
        if(h.mat<6.)col+=copper*.039*pow(sat(-n.z),4.)*(.30+.70*energy);
    }
    gl_FragColor=vec4(printLight(col*(.95+.11*energy)),1.);
}
