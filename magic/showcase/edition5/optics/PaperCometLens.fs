/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "The sheets of an engraved celestial atlas lift from their spine into the tail of an incandescent comet.",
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

// Each leaf is a double-sided tilted plane. Its contour, engraving and cut edge
// share page coordinates. The closest surviving leaf physically occludes its peers.
vec3 pageInk(vec2 uv,float id,float f,float t,float lighting) {
    float grain=lattice(uv*vec2(206.,162.)+id);
    float pulp=weather(uv*vec2(12.,6.)+id*2.);
    vec3 rag=dye(mix(vec3(.89,.65,.34),vec3(.69,.51,.31),f),bodyHue);
    vec3 ink=dye(mix(vec3(.025,.07,.092),vec3(.055,.085,.20),f),accentHue);
    vec2 margins=vec2(1.)-abs(uv);
    float border=min(margins.x,margins.y);
    float rule=exp(-sq((border-.090)/.008))+.65*exp(-sq((border-.114)/.005));
    vec2 cart=turn(.27*id)*uv+vec2(.17*id,.20*id);
    float elevation=weather(cart*2.3+vec2(0.,id))+.075*sin(cart.x*8.+2.2*cart.y);
    float rings=abs(fract(elevation*11.+.5)-.5);
    float atlas=exp(-rings*(17.+13.*detail))*(.25+.55*smoothstep(.16,.62,elevation));
    float parallels=abs(fract(cart.y*4.9+.53*sin(cart.x*2.4)+.5)-.5);
    float meridian=abs(fract(cart.x*4.1+.38*cart.y*cart.y+.5)-.5);
    float grid=.26*exp(-43.*min(parallels,meridian));
    vec2 starGrid=cart*7.2,cell=floor(starGrid),jitter=vec2(hash(cell),hash(cell+3.));
    float point=exp(-dot(fract(starGrid)-jitter,fract(starGrid)-jitter)*193.)*step(.79,hash(cell+29.));
    float compass=abs(length((uv-vec2(.34,-.36))*vec2(.95,1.15))-.222);
    float hatch=(.5+.5*sin(uv.x*290.+uv.y*74.))*smoothstep(.53,.69,elevation)*.13;
    float markings=max(rule,(atlas+grid+hatch+point*.87)*smoothstep(.105,.14,border));
    markings=max(markings,.65*exp(-sq(compass/.007)));
    vec3 col=mix(rag*(.77+.19*pulp+.12*grain),ink,sat(markings)*(1.-.61*f));
    float gilt=exp(-sq((border-.025)/.018))*(.56+.37*grain);
    return col*(.39+.83*lighting)+dye(vec3(.93,.43,.085),accentHue)*gilt*(.7+.6*hats);
}
void main() {
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,f=smoothstep(0.,1.,opposite);
    vec3 ro=vec3(0.,0.,-4.),rd=normalize(vec3(p,1.8));
    vec3 ember=dye(vec3(1.46,.41,.12),accentHue),prussian=dye(vec3(.055,.15,.26),bodyHue);
    float grain=weather(p*2.+vec2(.04*t,.03*t));
    vec3 col=vec3(.009,.014,.020)+prussian*(.28+.41*grain);
    vec2 head=vec2(.74+.10*cos(.20*t),.31+.06*sin(.35*t));
    vec2 trail=p-head; float aft=max(-trail.x,0.);
    float lift=trail.y+.23*aft-.17*sin(aft*2.7-.3*t)*sat(aft);
    float spread=.05+aft*(.095+.075*structure);
    float smoke=weather(vec2(trail.x*2.55-.28*t,lift*8.)+grain*2.5);
    float wake=exp(-sq(lift/(spread+.002)))*smoothstep(-.11,.20,aft)*exp(-.49*aft);
    col+=f*wake*(prussian*2.25+ember*(.20+1.72*pow(smoke,3.0)));
    for(int n=0;n<6;++n) {
        float s=float(n)-2.5;
        float drift=s*.29*spread+.06*aft*sin(aft*(2.5+.27*s)+s-.3*t);
        col+=f*ember*exp(-abs(lift-drift)/(.009+.017*aft))*exp(-1.15*aft)*smoothstep(-.03,.08,-trail.x)*(.2+.14*energy);
    }
    float depth=99.;
    // A lumpy ice-and-carbon nucleus rides ahead of the atlas leaves.
    vec2 rock=turn(-.44)*trail/vec2(.35+.025*bass,.25+.026*kick);
    float phi=atan(rock.y,rock.x+.0001);
    float limb=.91+.07*cos(3.*phi+.16*t)+.055*sin(5.*phi-.12*t);
    float rr=length(rock);
    float edgeDistance=rr-limb;
    col+=f*ember*exp(-max(0.,edgeDistance)*8.0)*(.12+.18*max(0.,rock.x));
    if(f>.001 && rr<limb) {
        float hemisphere=sqrt(max(0.,1.-sq(rr/limb)));
        vec3 normal=normalize(vec3(rock.x,rock.y,-hemisphere));
        float crust=weather(rock*3.7+hemisphere*2.+.07*t);
        float strata=weather(rock*8.4+vec2(crust*2.6,2.3*hemisphere));
        float light=max(0.,dot(normal,normalize(vec3(.66,.56,-.79))));
        float fracture=exp(-abs(crust+.22*(strata-.50)-.54)*36.);
        vec3 crustInk=mix(prussian*.74,ember*.49,crust)*(.29+1.25*light)*(1.-.46*smoothstep(.55,.69,strata));
        float hotEdge=exp(-sq(edgeDistance/.091))*(.20+.91*max(0.,rock.x*.74+rock.y*.35));
        vec3 nucleus=crustInk+ember*(.13+1.12*fracture)*light+
                     vec3(2.7,1.54,.68)*(hotEdge+.32*pow(fracture,3.));
        col=mix(col,nucleus,f);
        if(f>.70) depth=4.03-.34*hemisphere;
    }
    for(int j=0;j<15;++j) {
        float i=float(j),n=i/14.,spreadPages=(.53+.55*structure);
        float angle=mix(-1.13+.18*sin(.17*t),1.18,n)*spreadPages;
        // Local U starts at the binding. The V direction follows the paper grain.
        vec3 U=normalize(vec3(cos(angle),.35*sin(angle),sin(angle)));
        vec3 V=normalize(vec3(-.23*sin(angle),.92+.05*n,.28+.13*n));
        vec3 anchor=vec3(-.83,-.46,-.84)+vec3(.042*i,.023*i,.028*i);
        // Small sheets break from the heated rim. The broad foreground leaves
        // follow the same wake curl, so the comet leads a continuous train.
        float aftPos=.10+2.95*(1.-n);
        float mote=sin(i*1.94+t*.26);
        vec2 place=head+vec2(-aftPos,-.23*aftPos+.17*sin(aftPos*2.7-.3*t)*sat(aftPos));
        place.y+=mote*(.025+.24*(1.-n));
        float scatterZ=.12+.35*cos(1.26*i+.17*t)-.65*(1.-n);
        vec3 scatter=vec3(place*(scatterZ-ro.z)/1.8,scatterZ);
        anchor=mix(anchor,scatter,f);
        vec3 outwards=normalize(vec3(-.89,.29*mote-.05,.65*cos(i*1.59+.18*t)));
        U=normalize(mix(U,outwards,f*.95));
        vec3 rolledV=vec3(.05, .42+.50*cos(i*1.43+.23*t), .73*sin(i*1.27+.19*t));
        V=mix(V,normalize(rolledV),f*.92);
        V=normalize(V-U*dot(U,V)); vec3 N=normalize(cross(U,V));
        float span=(2.54+.09*sin(i))*(.90+.18*shape)*mix(1.,.055+.41*pow(1.-n,.77),f);
        float tall=mix(1.04,.075+.44*pow(1.-n,.8),f);
        float swing=f*(.77+1.54*(.5+.5*cos(i*1.27+.22*t)))+.007;
        // A ray crosses the exact cylinder of a curled sheet at most twice.
        // The angular interval clips that cylinder back to the paper; let the
        // reverse face self-occlude when a leaf turns its edge toward the lens.
        float hw=span/swing;
        vec3 rel=ro-anchor;
        vec2 origin=vec2(dot(rel,U),dot(rel,N)-hw);
        vec2 slope=vec2(dot(rd,U),dot(rd,N));
        float qa=dot(slope,slope), qb=dot(origin,slope),qc=dot(origin,origin)-hw*hw;
        float discriminant=qb*qb-qa*qc;
        if(discriminant<0. || qa<.00001) continue;
        for(int k=0;k<2;++k) {
            float hit=(-qb+(k==0?-1.:1.)*sqrt(discriminant))/qa;
            if(hit<.05 || hit>=depth) continue;
            vec3 d=ro+rd*hit-anchor;
            float theta=atan(dot(d,U),hw-dot(d,N));
            float u=theta/swing, v=dot(d,V)/tall;
            if(u<0. || u>1.) continue;
            v+=.14*sin(u*2.8+i*.37+.16*t)*u+.045*kick*sin(i+.4*t);
            float curl=sin(PI*u)*.12*(.3+.7*n);
            float corner=.035*lattice(vec2(u*21.,i))+.012*lattice(vec2(u*67.,i));
            if(abs(v)>.71+curl-corner) continue;
            vec3 face=normalize(N*cos(theta)-U*sin(theta));
            vec2 uv=vec2(u*2.-1.,v/(.71+curl));
            vec3 toHead=normalize(vec3(head*4./1.8,0.)-(ro+hit*rd));
            float kiln=max(.0,dot(face,toHead));
            float soft=.20+.62*abs(dot(face,normalize(vec3(-.45,.72,-.67))))+.16*cos(u*3.4+i*.17);
            float skim=pow(max(0.,1.-abs(dot(face,-rd))),3.);
            col=pageInk(uv,i,f,t,soft+f*kiln*.32);
            col*=mix(.49+.51*smoothstep(-.08,.45,u),.50+.48*soft+.28*kiln,f);
            float reverse=step(0.,dot(face,rd));
            col=mix(col,col*.63+prussian*.26,f*reverse*.70);
            float torn=.68-abs(v)+.034*sin(u*17.+.8*i);
            float burned=exp(-abs(torn)/(.026+.012*n));
            col+=f*(ember*(.16+.73*n+.45*snare)*burned + vec3(.83,.54,.27)*skim*(.27+.53*kiln));
            depth=hit;
        }
    }
    gl_FragColor=vec4(film(col*(.94+.14*width)),1.);
}
