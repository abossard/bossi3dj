/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A vaulted reed organ unfolds into high-voltage singing electrodes.",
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


// Stage coordinates have a two-unit vertical aperture. Width follows the projector.
const float PI = 3.14159265;
const float TAU = 6.28318531;
float sat(float x) { return clamp(x,0.0,1.0); }
float sq(float x) { return x*x; }
mat2 turn(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
float hash(vec2 p) { vec3 h=fract(vec3(p.x,p.y,p.x)*vec3(.1031,.11369,.13787)); h+=dot(h,h.yzx+19.19); return fract((h.x+h.y)*h.z); }
float lattice(vec2 p) {
    vec2 i=floor(p),f=fract(p); f=f*f*(3.0-2.0*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);
}
float weather(vec2 p) {
    mat2 r=mat2(1.58,1.24,-1.24,1.58);
    float n=.56*lattice(p); p=r*p+8.37;
    n+=.27*lattice(p); p=r*p-4.28;
    return n+.13*lattice(p)+.04*lattice(r*p+7.91);
}
vec3 dye(vec3 rgb,float wheel) {
    vec3 axis=vec3(.57735027);
    float a=TAU*wheel;
    return max(vec3(0),rgb*cos(a)+cross(axis,rgb)*sin(a)+axis*dot(axis,rgb)*(1.0-cos(a)));
}
vec3 film(vec3 light) {
    light=max(light,vec3(0)); return pow(light/(vec3(.72)+light),vec3(.80));
}

// The analytic cylinder intersection includes its upper annulus and the dark resonator.
vec2 pipeFoot(float i,float side,float m) {
    float rank=mod(i,4.0), row=floor(i/4.0);
    return vec2(side*(.63+.52*rank+.22*row+m*(.23+.28*rank)),
                .55+row*1.10-.31*rank+.13*cos(i*2.71));
}
float pipeTop(float i,float side,float m,float t) {
    float rank=mod(i,4.0),row=floor(i/4.0);
    float cathedral=-.24+.54*rank+.53*row+.15*sin(i*1.78+side);
    float electrode=.84+.44*sin(i*1.93+side+.17*t)+.21*rank;
    return mix(cathedral,electrode,m)+.11*structure*(row+rank)+.065*bass*sin(i+side);
}
// The reed ranks hinge into two opposing combs. Their outer mounts turn toward
// the side walls while their inner contacts face the dark discharge chamber.
void reed(float id,float side,float f,float t,out vec3 root,out vec3 tip) {
    vec2 cc=pipeFoot(id,side,0.);
    float col=mod(id,4.), row=floor(id/4.);
    vec3 foot=vec3(cc.x,-1.52,cc.y);
    vec3 lip=vec3(cc.x,pipeTop(id,side,0.,t),cc.y);
    float fan=(col-1.5)*(.43+.25*structure);
    vec3 mount=vec3(side*(4.20+.45*row+.23*col),
                    .67+side*.96+(col-1.5)*.89+.13*row, .92*row-.22*col);
    vec3 pole=vec3(side*(.85+.29*row+.14*cos(col*1.81+row)),
                   .58+fan+side*(.26+.055*col)+.23*row+.08*bass*sin(id),
                   -.56+row*1.37+.30*col);
    root=mix(foot,mount,f); tip=mix(lip,pole,f);
}
vec2 project(vec3 p,vec3 eye) { vec3 d=p-eye; return 1.60*d.xy/d.z; }

void main() {
    vec2 p=(2.0*orchardLensPixel().xy-RENDERSIZE)/RENDERSIZE.y;
    float f=smoothstep(0.,1.,opposite),t=motionClock;
    vec3 eye=vec3(.30*sin(t*.12)+.13*width,.65+.20*shape,-5.1+.12*sin(.18*t));
    p.y-=.09;
    vec3 ray=normalize(vec3(p,1.60));
    vec3 brass=dye(vec3(.64,.294,.10),bodyHue);
    vec3 ion=dye(mix(vec3(.29,.55,.61),vec3(.22,.48,1.45),f),accentHue);
    vec3 lamps=normalize(vec3(-.65,.74,-.54));
    float mist=weather(p*vec2(2.,.82)+vec2(.04*t,0.));
    float ceiling=exp(-1.7*length(p-vec2(-.26,.93)));
    vec3 col=vec3(.009,.014,.023)+ion*(.035+.15*f)*mist+brass*ceiling*.20;
    float nearZ=90.;
    if(ray.y<-.006) {
        float d=(-1.52-eye.y)/ray.y;
        vec3 point=eye+ray*d;
        float rail=abs(fract(point.x*1.34+.5)-.5);
        float shoe=.12+.52*weather(point.xz*.68);
        col=mix(col,(brass*.095+ion*.055)*shoe+brass*exp(-48.*rail)*.48,exp(-.043*d));
        nearZ=d;
    }
    for(int n=0;n<24;++n) {
        float id=mod(float(n),12.0),side=n<12?-1.0:1.0;
        vec3 root,tip;reed(id,side,f,t,root,tip);
        vec3 axis=normalize(tip-root);float axial=length(tip-root);
        float radius=(.151+.018*mod(id,4.)+.011*floor(id/4.))*(.86+.29*structure);
        float taper=-.57*f*radius/axial;
        vec3 offset=eye-root;
        float originH=dot(offset,axis), dirH=dot(ray,axis);
        vec3 radialOrigin=offset-axis*originH,slope=ray-axis*dirH;
        float originR=radius+taper*originH;
        float aa=dot(slope,slope)-sq(taper*dirH);
        float bb=dot(radialOrigin,slope)-originR*taper*dirH;
        float cc=dot(radialOrigin,radialOrigin)-sq(originR);
        float disc=bb*bb-aa*cc;
        if(disc>=0. && abs(aa)>.00001) {
            float hit=(-bb-sqrt(disc))/aa, h=originH+dirH*hit;
            if(h>=0. && h<=axial && hit<nearZ && hit>0.) {
                vec3 point=eye+hit*ray;
                vec3 radial=normalize(point-root-axis*h);
                vec3 N=normalize(radial-axis*taper);
                vec3 sideBasis=normalize(cross(vec3(0,0,-1),axis));
                vec3 forwardBasis=cross(axis,sideBasis);
                float phi=atan(dot(radial,sideBasis),dot(radial,forwardBasis)),height=axial-h;
                float nd=max(0.,dot(N,lamps));
                float reflection=.11+.62*exp(-sq((phi+.42)/.28))+1.45*exp(-sq((phi-.52)/.11))+.51*exp(-sq((phi-1.16)/.19));
                float collar=exp(-sq((height-.055)/.024))+exp(-sq((height-.34)/.023))+.8*exp(-sq((h-.51)/.050));
                float brushing=.94+.06*lattice(vec2(phi*9.+7.*id,h*(74.+112.*detail)));
                vec3 metal=mix(brass,dye(vec3(.21,.32,.39),bodyHue),f*.94);
                vec3 surface=metal*(.15+reflection+nd*.20)*brushing+vec3(.9,.83,.66)*.62*pow(reflection*.70,3.);
                float flue=abs(phi+side*.14)/.60+abs((height-.56)/.13);
                surface=mix(surface,vec3(.008,.009,.013),(1.-f)*(1.-smoothstep(.84,1.,flue)));
                surface+=metal*collar*(.48+.42*nd);
                float skirting=smoothstep(.12,.27,height)*(1.-smoothstep(.84,1.05,height));
                float insulator=.47+.49*cos(height*49.-.14*phi);
                surface=mix(surface,surface*.37+ion*insulator*(.36+.55*nd),f*skirting);
                surface+=ion*f*(.32+.85*energy)*exp(-sq((height-.09)/.065));
                float engraving=abs(fract(phi*4.5+height*3.+.5)-.5);
                surface+=metal*detail*.10*exp(-55.*engraving)*smoothstep(.72,1.1,height);
                col=surface; nearZ=hit;
            }
        }
        if(abs(dirH)>.0001) {
            float capT=(axial-originH)/dirH;
            vec3 cap=eye+ray*capT-tip; float rr=length(cap)/(radius+taper*axial);
            if(capT>.01 && capT<nearZ && rr<1.) {
                float edge=smoothstep(.74,.87,rr);
                col=mix(ion*(.012+f*.23),brass*(.65+.6*sat(-cap.x/radius*.5+.5)),edge);
                col+=ion*f*(.5+.8*hats)*exp(-sq((rr-.77)/.09)); nearZ=capT;
            }
        }
        if(f>.03) {
            vec3 oc=eye-tip;float pp=dot(oc,ray),rad=radius*(.45+.43*f);
            float disc2=pp*pp-dot(oc,oc)+rad*rad;
            if(disc2>0.) {
                float contact=-pp-sqrt(disc2);
                if(contact>0. && contact<nearZ) {
                    vec3 N=normalize(eye+ray*contact-tip);
                    float spec=pow(max(0.,dot(N,normalize(lamps-ray))),19.);
                    col=ion*(.22+.42*max(0.,dot(lamps,N))+.86*pow(1.-max(0.,dot(-ray,N)),3.))
                        +vec3(.96,1.28,1.65)*spec*2.4;
                    nearZ=contact;
                }
            }
        }
    }
    // Short segments are projected with their own Z so a near reed masks a rear arc.
    vec3 arcLight=vec3(0.);
    for(int k=0;k<5;++k) {
        float m=float(k), id=mod(1.+m*2.,12.);
        vec3 rootA,rootB,a,b;
        reed(id,-1.,f,t,rootA,a);reed(mod(id+2.,12.),1.,f,t,rootB,b);
        vec3 prev=a; float closest=9.,z=99.,wire=.0032;
        for(int j=1;j<=22;++j) {
            float u=float(j)/22., env=sin(PI*u);
            vec3 next=mix(a,b,u);
            next.y+=env*(.34+(.15+.17*kick)*sin(3.*TAU*u+t*1.8+m)+.07*sin(43.*u-t*3.+m));
            next.z+=env*(.52*sin(u*TAU-m+.4*t)+.30*structure);
            vec2 pa=project(prev,eye),pb=project(next,eye),ab=pb-pa;
            float v=sat(dot(p-pa,ab)/max(.00001,dot(ab,ab)));
            float d=length(p-pa-ab*v);
            if(d<closest) { closest=d; z=distance(eye,mix(prev,next,v)); }
            prev=next;
        }
        if(z<nearZ+.07) {
            float charge=f*(.45+.55*f)*(.57+.66*snare+.38*energy);
            arcLight+=charge*(ion*(.58*exp(-closest/.027)+.26*exp(-closest/.080))+vec3(.82,.91,1.2)*exp(-sq(closest/wire)));
        }
    }
    gl_FragColor=vec4(film(col+arcLight),1.);
}
