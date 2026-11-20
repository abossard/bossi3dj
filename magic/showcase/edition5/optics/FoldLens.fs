/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A macro flight inside an asymmetric aggregation of folded mineral filaments.",
 "CREDIT": "Original for bossi3dj by Codex, November 2026.",
 "CATEGORIES": [
  "Generator"
 ],
 "INPUTS": [
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1000000,
   "DEFAULT": 0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "bodyHue",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "accentHue",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "detail",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "shape",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "bass",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "kick",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "snare",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "hats",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "energy",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "width",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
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
 ],
 "IMPORTED": {
  "strandAtlas": {
   "PATH": "Fold-FoldData.png"
  }
 }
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

// The image is an integer atlas of an original spatial sculpture, not a render.
// 127 continuously folded paths, indexed into 24 x 18 x 43 world-space cells.
const vec2 atlasSize=vec2(1024.0,181.0);
const vec3 cells=vec3(24.0,18.0,43.0);
const vec3 cellWidth=vec3(0.4,0.4,0.37);
const vec3 lower=vec3(-4.8,-3.6,-1.55);
const vec3 extent=vec3(9.60,7.20,15.91);
const float refBase=37152.0;
const float vertBase=135112.0;

vec3 bytes(float i) {
    vec2 uv=(vec2(mod(i,atlasSize.x),floor(i/atlasSize.x))+0.5)/atlasSize;
    return floor(255.0*IMG_NORM_PIXEL(strandAtlas,uv).rgb+0.5);
}
vec4 vertexAt(float i) {
    float loc=vertBase+i*3.0;
    vec3 p=lower+extent*(256.0*bytes(loc)+bytes(loc+1.0))/65535.0;
    // A constriction travels through the packed walls, pulling the actual
    // vertices unevenly across the line of sight. Grid padding includes this flex.
    float t=motionClock;
    float wave=0.70*p.z-0.43*t+1.5*p.x;
    float slow=sin(0.47*p.z-0.16*t+0.23*p.y);
    vec2 bend=vec2(sin(wave+0.83*p.y),cos(0.93*wave-0.63*p.x));
    p.xy+=bend*(0.016+0.044*bass+0.014*snare)+vec2(0.021*slow,0.014*sin(0.65*p.z+0.13*t));
    p.z+=0.035*kick*sin(1.14*p.z-0.34*t+0.67*p.x);
    return vec4(p,bytes(loc+2.0).r*(0.075/255.0)*(0.82+0.25*detail));
}

struct Fibre {
    float t;
    float id;
    vec3 normal;
    vec3 tangent;
    float fraction;
};
float sphereTime(vec3 v,vec3 d,float radius) {
    float b=dot(v,d), disc=b*b-dot(v,v)+radius*radius;
    return disc>=0.0 ? -b-sqrt(max(0.0,disc)) : 1000.0;
}
void capsule(vec3 ro,vec3 rd,vec4 head,vec4 tail,float id,float lowest,float end,inout Fibre hit) {
    vec3 along=tail.xyz-head.xyz;
    float lengthAxis=max(0.00001,length(along));
    vec3 axis=along/lengthAxis;
    vec3 delta=ro-head.xyz;
    float od=dot(delta,axis), dd=dot(rd,axis);
    vec3 across=delta-axis*od;
    vec3 drift=rd-axis*dd;
    float aa=dot(drift,drift), bb=dot(drift,across);
    float radius=0.5*(head.w+tail.w);
    float discriminant=bb*bb-aa*(dot(across,across)-radius*radius);
    if(discriminant<0.0) return;
    float t=(-bb-sqrt(max(0.0,discriminant)))/max(aa,0.000001);
    float alongT=od+t*dd;
    if(alongT<=0.0 || alongT>=lengthAxis || aa<0.00001) {
        bool first=od+max(0.0,t)*dd<lengthAxis*0.5;
        t=sphereTime(ro-(first?head.xyz:tail.xyz),rd,radius);
    }
    if(t<lowest || t>end || t>=hit.t) return;
    alongT=clamp(od+t*dd,0.0,lengthAxis);
    hit.t=t; hit.id=id; hit.tangent=axis; hit.fraction=alongT/lengthAxis;
    hit.normal=normalize(delta+t*rd-axis*alongT);
}
Fibre trace(vec3 ro,vec3 rd,float end,float skipId) {
    Fibre hit=Fibre(end,-1.0,vec3(0.0),vec3(0.0),0.0);
    vec3 sig=mix(vec3(-1.0),vec3(1.0),step(vec3(0.0),rd)), inv=sig/max(abs(rd),vec3(0.000001));
    vec3 nearT=(lower-ro)*inv, farT=(lower+extent-ro)*inv;
    vec3 a=min(nearT,farT),b=max(nearT,farT);
    float enter=max(0.0002,max(a.x,max(a.y,a.z)))+0.00004;
    float leave=min(end,min(b.x,min(b.y,b.z)));
    if(leave<=enter) return hit;
    vec3 cell=clamp(floor((ro+enter*rd-lower)/cellWidth),vec3(0.0),cells-1.0);
    vec3 next=(lower+(cell+step(vec3(0.0),rd))*cellWidth-ro)*inv;
    vec3 stride=abs(inv)*cellWidth;
    for(int c=0;c<86;c++) {
        float grid=cell.x+cells.x*(cell.y+cells.y*cell.z);
        float n=bytes(2.0*grid+1.0).r;
        float stop=min(leave,min(next.x,min(next.y,next.z)));
        if(n>0.0) {
            vec3 address=bytes(2.0*grid);
            float refs=dot(address,vec3(1.0,256.0,65536.0))+refBase;
            for(int j=0;j<240;j++) {
                if(float(j)>=n) break;
                vec3 raw=bytes(refs+float(j)); float id=raw.x+256.0*raw.y;
                if(abs(skipId-id)<1.1) continue;
                vec4 h=vertexAt(id),t=vertexAt(id+1.0);
                capsule(ro,rd,h,t,id,enter-0.00009,stop+0.00009,hit);
                if(skipId>=0.0 && hit.id>=0.0) return hit;
            }
        }
        if(hit.id>=0.0 || stop>=leave-0.00007) break;
        vec3 take=step(next,vec3(stop+0.000035));
        cell+=take*sig;
        next+=take*stride;
        if(any(lessThan(cell,vec3(0.0))) || any(greaterThanEqual(cell,cells))) break;
        enter=stop;
    }
    return hit;
}
vec3 pigment(float h) {
    vec3 p=clamp(abs(fract(h+vec3(0.0,0.667,0.333))*6.0-3.0)-1.0,0.0,1.0);
    return 0.06+0.94*p*p*(3.0-2.0*p);
}
void main() {
    float t=motionClock;
    vec2 s=(2.0*orchardLensUV()-1.0)*vec2(RENDERSIZE.x/RENDERSIZE.y,1.0);
    vec3 eye=vec3(0.15+0.39*sin(0.13*t+0.37),0.04+0.18*sin(0.18*t-0.4),
                  -2.87+0.58*sin(0.105*t-0.25)+0.44*opposite+0.19*(shape-0.5));
    vec3 aim=vec3(0.07+0.24*sin(0.085*t+0.50),-0.06+0.14*sin(0.16*t+0.21),4.7);
    vec3 forward=normalize(aim-eye), right=normalize(cross(vec3(0.0,1.0,0.0),forward)),up=cross(forward,right);
    float roll=-0.16+0.11*sin(0.096*t+0.2)+0.19*(width-0.5);
    s=mat2(cos(roll),-sin(roll),sin(roll),cos(roll))*s;
    vec3 rd=normalize(forward*(1.96+0.25*shape)+s.x*right+s.y*up);
    Fibre hit=trace(eye,rd,21.0,-10.0);
    vec3 fog=mix(vec3(0.0028,0.0047,0.0092),vec3(0.014,0.018,0.023),
                 0.27+0.33*exp(-length(s-vec2(-0.65,0.78))*1.42));
    if(hit.id<0.0){gl_FragColor=vec4(fog,1.0);return;}
    vec3 p=eye+rd*hit.t,n=hit.normal;
    vec3 keyPos=vec3(-2.23,3.41,-2.95)+0.27*vec3(sin(0.17*t),0.0,cos(0.15*t));
    vec3 l=normalize(keyPos-p),v=-rd;
    float lambert=max(0.0,dot(n,l));
    float sh=0.0;
    for(int k=0;k<4;k++) {
        vec2 st=k==0?vec2(-0.69,-0.20):k==1?vec2(0.77,-0.45):k==2?vec2(-0.34,0.76):vec2(0.50,0.39);
        vec3 point=keyPos+vec3(st*1.38,st.x*0.68);
        vec3 toLight=normalize(point-p);
        Fibre blocker=trace(p+n*0.0055,toLight,min(2.8,length(point-p)),hit.id);
        sh+=blocker.id<0.0 ? 0.25 : 0.0;
    }
    vec3 slope=hit.tangent;
    float keyGlint=pow(max(0.0,dot(n,normalize(l+v))),13.0);
    float fiberGlint=pow(max(0.0,1.0-abs(dot(slope,normalize(l+v)))),3.3);
    float rim=pow(1.0-max(0.0,dot(n,v)),2.55);
    float dye=bytes(vertBase+3.0*hit.id+2.0).g/255.0;
    // Chalk, cool shadow, a narrow pearly grazing edge. Only a few selected
    // foreground paths reach the white of the lamp as they turn toward it.
    vec3 flax=mix(vec3(0.78,0.79,0.80),vec3(0.99,0.97,0.88),dye);
    flax=mix(flax,pigment(bodyHue+0.13),0.034+0.19*opposite);
    vec3 graze=mix(vec3(1.0,0.985,0.92),pigment(accentHue+0.15),0.07);
    float fall=1.0/(0.55+0.11*max(0.0,p.z+0.9)+0.035*max(0.0,p.z)*max(0.0,p.z));
    float bounce=max(0.0,dot(n,normalize(vec3(0.63,-0.15,-0.76))));
    vec3 coldFill=vec3(0.64,0.76,0.95)*(0.055+0.075*bounce);
    vec3 light=flax*(coldFill+0.61*lambert*(0.12+0.88*sh));
    float front=1.0-smoothstep(-0.10,4.35,p.z);
    float selected=front*smoothstep(0.52,0.82,dye);
    float lip=pow(1.0-max(0.0,dot(n,v)),0.94)*smoothstep(0.10,0.71,dot(n,l));
    light+=graze*((0.13+0.14*hats)*fiberGlint*keyGlint+0.10*rim)*(0.16+0.84*sh);
    light+=graze*selected*(0.87*lip+0.33*pow(max(0.0,dot(n,normalize(l+v))),22.0))*sh;
    float fade=clamp(fall*(0.97+0.12*energy),0.0,1.38);
    gl_FragColor=vec4(clamp(fog+light*fade,0.0,1.0),1.0);
}
