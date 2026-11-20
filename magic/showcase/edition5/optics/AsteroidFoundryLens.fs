/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Slag Crucible and Orbital Saw. A furnace opens onto a cold cutting station and a severed meteor.",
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

// A section cut through two offset halves of the meteor exposes polished ore.
// The refractory bowl and independent running saw share one physical station.
float boxD(vec3 p,vec3 e) {vec3 q=abs(p)-e;return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0);}
float cappedY(vec3 p,float r,float h){vec2 a=abs(vec2(length(p.xz),p.y))-vec2(r,h);return min(max(a.x,a.y),0.)+length(max(a,0.));}
vec2 nearer(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec3 stoneSpace(vec3 p,float m,float t) {
    p-=vec3(-.23+.20*m,.13+.25*structure+.13*bass+.055*sin(t*.38),.06);
    p.xz=rot(.18*t+.09*shape)*p.xz;
    p.xy=rot(.22+.18*sin(t*.21))*p.xy;
    return p;
}
float meteor(vec3 s) {
    float n=.060*sin(6.0*s.x+1.5*s.z)*cos(5.4*s.y-.81*s.x)
           +.024*cos(13.0*s.z+4.0*s.y)*sin(8.2*s.x);
    float body=length(s/vec3(.99,.80,.83))-.84+n;
    body=max(body,dot(s,vec3(.67,.68,-.29))-.66);
    body=max(body,dot(s,vec3(-.74,.21,.64))-.69);
    return body*.76;
}
vec3 sectionSpace(vec3 s,float m,float stroke,out float polarity) {
    polarity=s.x<0.0?-1.0:1.0;
    float gap=.012+.34*stroke*(.52+.64*m)+.06*m;
    s.x-=polarity*gap;
    s.y-=polarity*(.08+.13*m)*stroke;
    s.xy=rot(polarity*stroke*(.11+.13*m))*s.xy;
    return s;
}
vec2 station(vec3 p,float m,float t) {
    vec3 s=stoneSpace(p,m,t);
    // Pull the split pieces physically apart. The nearest material marks the polished faces.
    // One handle controls the actual die stroke: a compact glowing charge
    // opens into two offset, counter-tilted sections. Both grains stay in
    // their own rest space, avoiding spectral texture sliding on the faces.
    float stroke=smoothstep(.03,.97,structure);
    float polarity;
    s=sectionSpace(s,m,stroke,polarity);
    float rock=meteor(s);
    float plane=-polarity*s.x;
    vec2 hit=vec2(max(rock,plane),plane>rock?2.:1.);
    vec3 bowl=p-vec3(-.14,-.62-.69*m,.08);
    float r=length(bowl.xz);
    float outer=max(r-(1.29+.28*bowl.y),abs(bowl.y)-.31);
    float inner=max(r-(1.13+.40*bowl.y),-bowl.y-.17);
    float ceramic=max(outer,-inner);
    hit=nearer(hit,vec2(ceramic,3.));
    float lip=length(vec2(r-1.34,bowl.y-.27))-.058;
    hit=nearer(hit,vec2(lip,4.));
    vec3 jig=p-vec3(.05,-.96,.02);
    float rail=boxD(jig,vec3(1.74,.094,.43))-.022;
    hit=nearer(hit,vec2(rail,4.));
    if(m>.008){
        vec3 disc=p-vec3(.89+.52*(1.-m)-.42*stroke,.41-.24*stroke+.10*sin(t*.43),-.11);
        disc.xz=rot(.62+.15*width)*disc.xz;
        disc.yz=rot(-.30)*disc.yz;
        // A rotating circular, toothed diamond wheel carried by the trunnion.
        float wheelR=length(disc.yz);
        float teeth=.028*smoothstep(-.28,.74,cos(32.*atan(disc.z,disc.y+0.00001)-3.2*t));
        float rim=(.62+.26*stroke)*m+teeth*m;
        float disk=max(wheelR-rim,abs(disc.x)-.030);
        disk=max(disk,.13*m-wheelR);
        hit=nearer(hit,vec2(disk,5.));
        vec3 axle=disc; axle.xy=axle.yx;
        hit=nearer(hit,vec2(cappedY(axle,.11,.36*m),4.));
        vec3 jaw=p-vec3(-.74-.47*stroke,-.36+.08*stroke,.10);
        hit=nearer(hit,vec2(boxD(jaw,vec3(.16+.16*m,.34*m,.43))-.035,4.));
    }
    return hit;
}
vec3 normalAt(vec3 p,float m,float t) {
    float e=.0019,d=station(p,m,t).x;
    return normalize(vec3(station(p+vec3(e,0.,0.),m,t).x-d,station(p+vec3(0.,e,0.),m,t).x-d,
                          station(p+vec3(0.,0.,e),m,t).x-d));
}
void main(){
    vec2 uv=frame();float t=motionClock*.34,m=smoothstep(.04,.97,opposite);
    vec3 eye=vec3(2.26+.24*width,1.37+.19*m,3.88-.20*shape);
    vec3 look=vec3(-.04,-.11,.03),f=normalize(look-eye),side=normalize(cross(f,vec3(0.,1.,0.)));
    vec3 up=cross(side,f);
    vec3 ray=normalize(f+(side*uv.x+up*uv.y)*.49);
    vec3 fire=paint(.053+accentHue,.90,1.0),steel=paint(.564+bodyHue,.43,.67);
    vec3 blue=paint(.682+bodyHue,.68,.37);
    float haze=cloud(uv*2.1+vec2(.04*t,0.));
    vec3 col=mix(fire*.19,blue*.51,m)*(.16+.63*haze);
    float travel=1.8;vec2 h=vec2(1.,0.);
    for(int i=0;i<72;++i) {
        h=station(eye+ray*travel,m,t);
        if(h.x<.0024 || travel>8.1) break;
        travel+=max(.002,h.x*.72);
    }
    if(travel<8.1 && h.x<.004){
        vec3 p=eye+ray*travel,n=normalAt(p,m,t);
        vec3 lamp=normalize(vec3(-.65,.85,.56)),halfway=normalize(lamp-ray);
        float key=max(0.,dot(n,lamp)),shine=max(0.,dot(n,halfway));
        float ao=sat(station(p+n*.11,m,t).x/.11)*.40+.60;
        float shadow=1.;
        for(int j=1;j<=5;++j){float x=.042*float(j*j);shadow=min(shadow,sat(6.7*station(p+lamp*x,m,t).x/x));}
        float diff=.14+.86*key*(.25+.75*shadow);
        if(h.y<2.5) {
            float polarity;
            vec3 s=sectionSpace(stoneSpace(p,m,t),m,smoothstep(.03,.97,structure),polarity);
            float crust=cloud(6.0*s.xy+3.1*s.z), fine=noiseField(s.xz*31.0+crust*3.8);
            float fissure=exp(-sq((crust+.064*fine-.52)/(.023+.018*structure)));
            vec3 ore=mix(blue*.21,steel*.62,crust)*diff*ao;
            ore+=fire*fissure*(.49+.31*kick+.23*energy)*(1.-.68*m);
            if(h.y>1.5){
                float band=.5+.5*cos(25.6*s.y+7.3*sin(3.7*s.z)+6.0*crust);
                ore=mix(steel*.67,fire*.87,band*.67)*(.34+.66*diff)+steel*pow(shine,26.)*.71;
            }
            col=ore+steel*pow(shine,15.)*(.22+.14*detail);
        } else if(h.y<3.5){
            float brick=.5+.5*cos(24.*atan(p.z-.08,p.x+.14)+1.9*sin(9.*p.y));
            col=mix(blue*.20,fire*.49,brick*.42)*diff*ao;
            col+=fire*exp(-sq((p.y+.59+.69*m)/.22))*(.24+.26*snare)*(1.-.73*m);
        } else if(h.y<4.5){
            col=steel*(.23+.57*diff)*ao+steel*pow(shine,33.)*(.64+.24*hats);
            col+=fire*.16*(1.-m)*sat(-n.y+.26);
        } else {
            float rings=.5+.5*cos(61.*length(p.yz-vec2(.26,-.11))+2.*t);
            col=steel*(.26+.46*diff+.09*rings)+vec3(.94,.94,.88)*pow(shine,48.)*.84;
        }
    }
    gl_FragColor=finish(col);
}
