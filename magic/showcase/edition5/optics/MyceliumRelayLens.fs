/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Ghost Veins and Ember Truffles. A branching mycelium links cut fruiting bodies inside damp wood.",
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

// A trunk, its successive lateral forks and their fibrils share a parametric
// path. Each conduction pulse keeps that path distance at a branch junction.
vec2 trunk(float u,float t) {
    return vec2(-1.98+4.19*u,-0.57+1.20*u+0.20*sin(u*6.1+0.19*t)+0.053*sin(16.4*u));
}
void fibre(inout vec3 color,vec2 q,vec2 a,vec2 b,float radius,float path,float t,
           float seed,vec3 ivory,vec3 pulse,float px,float depth) {
    float along;
    float d=segment(q,a,b,along);
    if(d>radius*4.0+px*2.0) return;
    float mask=inside(d-radius,px);
    float progress=path+along*length(b-a);
    float wave=pow(0.5+0.5*cos(progress*8.9-1.67*t+seed),13.0);
    float cord=sqrt(max(0.0,1.0-sq(d/max(radius,0.001))));
    vec3 hypha=ivory*(0.19+0.58*cord)+pulse*wave*(0.29+0.40*hats);
    color=mix(color,hypha,mask*depth);
    color+=pulse*exp(-sq(d/(0.018+2.0*radius)))*wave*(0.08+0.12*snare)*depth;
}
void truffle(inout vec3 col,vec2 p,vec2 center,vec2 axes,float twist,float born,float seed,
             vec3 rind,vec3 honey,vec3 ivory,float t,float px) {
    if(born<=0.001) return;
    // A fleshy stem originates at the live central cord and passes behind the fruit.
    vec2 root=trunk(clamp((center.x+1.64)/4.19,0.0,1.0),t);
    vec2 collar=center-vec2(0.36*axes.x,0.60*axes.y)*born;
    vec2 elbow=mix(root,collar,.54)+vec2(-.042,.063*sin(seed));
    for(int j=0;j<4;++j) {
        float h=float(j)/3.0;
        vec2 foot=mix(root,elbow,h*.41);
        vec2 end=collar+vec2(.13*(h-.5),.10*(h-.5))*born;
        vec2 bend=elbow+vec2(.059*(h-.5),.072*(h-.5))*born;
        float along;
        float lineDist=min(segment(p,foot,bend,along),segment(p,bend,end,along));
        float castDistance=min(segment(p-vec2(.009,-.015),foot,bend,along),
                       segment(p-vec2(.009,-.015),bend,end,along));
        float thick=(.007+.012*(1.-h))*born;
        col*=1.-.42*exp(-sq(castDistance/(.019+thick)))*born;
        vec3 tendon=mix(rind,ivory,.21+.38*h)*(.47+.36*exp(-sq(lineDist/(thick+.002))));
        col=mix(col,tendon,inside(lineDist-thick,px)*born);
    }
    vec2 q=rot(twist)*(p-center)/(axes*born);
    float angle=atan(q.y,q.x+0.0001);
    float ridges=0.075*cos(5.0*angle+seed)+0.036*sin(12.0*angle+0.17*t);
    float r=length(q)*(1.0+ridges);
    float edge=px/(min(axes.x,axes.y)*born);
    if(r>1.32+edge) return;
    // Offset core and wider penumbra follow the displaced contour of the gnarled rind.
    vec2 shadowQ=q-vec2(.105,-.125);
    float shadowDistance=length(shadowQ)*(1.0+ridges);
    float shadow=1.-smoothstep(.82,1.22,shadowDistance);
    col*=1.0-(.43*shadow+.26*(1.-smoothstep(.75,1.04,shadowDistance)))*born;
    if(r>1.02+edge)return;
    float n=cloud(q*4.8+seed);
    float pits=noiseField(q*38.0+seed);
    float z=sqrt(max(0.0,1.0-min(1.0,r*r)));
    float rough=0.46+0.32*n+0.22*pits;
    vec3 normal=normalize(vec3(q.x+.08*(n-.5),q.y,z));
    float key=max(0.,dot(normal,normalize(vec3(-.57,.68,.48))));
    float wrinkles=.5+.5*cos(34.*angle+7.2*n+3.3*sin(angle*5.+seed));
    float papilla=smoothstep(.42,.75,pits)*(.4+.6*wrinkles);
    vec3 cortex=mix(rind*.64,honey*.78,.20+.60*n);
    vec3 flesh=cortex*(.37+.73*key)*(.49+.46*rough)
              +ivory*(.030+.094*key)*papilla;
    float cut=.84+.064*cos(angle*2.-seed*.26)+.032*sin(angle*7.+seed)+.031*(n-.5);
    cut+=.038*(q.y-q.x);
    if(r<cut){
        vec2 warped=q+0.10*vec2(sin(q.y*7.1),cos(5.6*q.x));
        float marrow=cloud(warped*3.8+seed+2.2*n);
        float lesser=noiseField(warped*20.0+4.3*marrow);
        float vein=exp(-sq((marrow+0.065*lesser-0.52)/0.052));
        float thin=exp(-sq((lesser+0.17*marrow-0.57)/0.060));
        float charge=pow(0.5+0.5*cos(marrow*8.0+angle*1.9-t*0.85),8.0);
        flesh=mix(rind*.24,honey*(.46+.20*pits),smoothstep(.28,.88,marrow));
        flesh+=ivory*(vein*(.35+.32*charge+.17*bass)+thin*(.10+.11*detail));
        flesh*=.67+.20*z+.20*key;
    }
    float rim=exp(-sq((r-cut)/0.026))*smoothstep(-0.7,0.8,q.y-q.x);
    flesh+=ivory*rim*(.19+.12*hats);
    col=mix(col,flesh,inside(r-1.0,edge));
}
void main(){
    vec2 p=frame();float t=motionClock*.43,px=2.0/RENDERSIZE.y;
    float m=smoothstep(.04,.98,opposite);
    vec2 q=rot(-.14+.24*m+.023*sin(.16*t))*(p+vec2(.12*(width-.5),.035*cos(t*.24)));
    float wood=cloud(q*vec2(1.8,9.4)+vec2(q.y+0.10*t,2.9));
    float bark=noiseField(q*vec2(4.,57.)+wood*4.6);
    vec3 peat=paint(.104+bodyHue,.64,.35), moss=paint(.302+bodyHue,.76,.58);
    vec3 ivory=mix(paint(.14+accentHue,.38,.92),vec3(.94,.94,.82),.32);
    vec3 pulse=mix(paint(.413+accentHue,.78,.89),paint(.054+accentHue,.80,.98),m);
    vec3 col=mix(peat*.11,moss*.35,wood)*(0.72+.28*bark);
    for(int i=0;i<14;++i) {
        float n=float(i),u0=n/14.0,u1=(n+1.)/14.;
        vec2 a=trunk(u0,t),b=trunk(u1,t);
        fibre(col,q,a,b,.015+.018*(1.-u0)+.010*bass,4.2*u0,t,0.,ivory,pulse,px,1.-.57*m);
        for(int j=0;j<2;++j) {
            float side=float(j)*2.-1.,seed=hash(vec2(n,float(j)+3.9));
            vec2 root=mix(a,b,.17+.62*seed);
            float scale=.19+.42*seed+.22*structure;
            vec2 mid=root+vec2(.21+.12*seed,side*scale*.57);
            vec2 tip=mid+vec2(.07+.15*seed,side*scale*(.52+.10*sin(.37*t+n)));
            float path=u0*4.2;
            fibre(col,q,root,mid,.009+.010*seed,path,t,0.,ivory,pulse,px,.81-.4*m);
            fibre(col,q,mid,tip,.0054+.004*seed,path+length(mid-root),t,0.,ivory,pulse,px,.71-.32*m);
            for(int k=0;k<3;++k){
                float z=float(k),h=(z+.40)/3.;
                vec2 start=mix(mid,tip,h);
                vec2 end=start+vec2(.085+.13*seed,side*(.03+.11*abs(sin(n+z))));
                fibre(col,q,start,end,.0036,path+length(mid-root)+length(start-mid),t,0.,
                      ivory,pulse,px,(.32+.50*detail)*(1.-.53*m));
            }
        }
    }
    vec3 rind=paint(.978+bodyHue,.73,.41),honey=paint(.066+accentHue,.81,.86);
    float open=m*(.91+.09*kick);
    truffle(col,q,vec2(-1.13,.48),vec2(.55,.37),.52,open*.82,5.1,rind,honey,ivory,t,px);
    truffle(col,q,vec2(.99,.62),vec2(.59,.45),-.22,open*.88,11.4,rind,honey,ivory,t,px);
    truffle(col,q,vec2(-.61,-.56),vec2(.44,.30),-.30,open*.79,18.3,rind,honey,ivory,t,px);
    truffle(col,q,vec2(.28,-.18),vec2(.87+.10*shape,.58),.29,open,2.4,rind,honey,ivory,t,px);
    col*=.89+.11*energy;gl_FragColor=finish(col);
}
