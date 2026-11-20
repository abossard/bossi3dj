/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Taut Weft and Falling Warp. An interlaced silk panel releases into weighted catenaries.",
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

vec2 frame() { return (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y; }

vec4 finish(vec3 col) {
    return vec4(clamp(pow(max(vec3(0.0),col),vec3(0.85)),0.0,1.0),1.0);
}

// The warp and weft have opposing heights at each crossing. A brake release
// feeds unequal lengths of warp through the upper beam and adds slack to weft.
void cord(inout vec3 col,inout float front,float offset,float radius,float z,
          float materialAlong,float lift,float px,vec3 dyeColor,vec3 gloss,float t) {
    if(abs(offset)>radius+px)return;
    float u=clamp(offset/radius,-1.,1.),ridge=sqrt(max(0.,1.-u*u));
    float faceZ=z+radius*.62*ridge;
    if(faceZ<front)return;
    float twist=materialAlong*29.4+0.73*sin(6.1*materialAlong+.29*t);
    float ply=pow(.5+.5*cos(13.4*u+twist),3.4);
    float tooth=.5+.5*cos(72.*u+1.7*sin(8.*materialAlong));
    float broad=.34+.44*ridge+.13*u;
    vec3 surface=dyeColor*(broad+.11*ply+.052*tooth*detail);
    float spec=exp(-sq((u+.39-.19*sin(twist*.25))/.21));
    surface+=gloss*spec*(.22+.13*hats)*(.39+.61*ply);
    surface*=.79+.21*lift;
    col=mix(col,surface,inside(abs(offset)-radius,px));front=faceZ;
}
void weight(inout vec3 col,inout float front,vec2 p,vec2 at,float scale,float seed,float t,
            vec3 iron,vec3 brass,float px) {
    vec2 q=rot(.12*sin(.49*t+seed))*(p-at)/scale;
    float hanger=length(vec2(q.x,q.y-.72));
    float ellipse=length(q*vec2(1.24,1.06));
    if(ellipse>1.06 && hanger>.28)return;
    float z=sqrt(max(0.,1.-min(1.,ellipse*ellipse)));
    float level=.25+scale*z;
    if(level<front)return;
    vec3 n=normalize(vec3(1.24*q.x,1.06*q.y,z));
    float diffuse=.25+.75*max(0.,dot(n,normalize(vec3(-.62,.73,.55))));
    float cut=exp(-sq((ellipse-.77)/.066));
    vec3 mat=mix(iron,brass,.28+cut*.47)*diffuse;
    mat+=brass*pow(max(0.,dot(n,normalize(vec3(-.35,.38,.85)))),19.)*.72;
    if(hanger<.28){if(hanger<.13)return;mat=brass*(.53+.24*z);}
    col=mix(col,mat,inside(min(ellipse-1.,hanger-.28),px/scale));front=level;
}
void main(){
    float t=motionClock*.34,m=smoothstep(.02,.97,opposite),px=2./RENDERSIZE.y;
    vec2 p=frame();
    vec2 q=rot(.23-.46*m+.035*sin(.27*t))*(p+vec2(.12*(width-.5),-.05+.07*m));
    q.x*=1.0+.11*q.y*(1.-.5*m);
    vec3 copper=paint(.054+bodyHue,.75,.81),silk=paint(.468+accentHue,.78,.75);
    vec3 ice=paint(.568+accentHue,.55,.95),brass=paint(.123+bodyHue,.62,.89);
    vec3 metal=mix(paint(.655+bodyHue,.51,.51),brass,.20);
    float halo=exp(-1.13*sq(q.x-.50)-1.34*sq(q.y-.25));
    float stone=cloud(q*3.1+vec2(.025*t,7.2));
    vec3 col=metal*(.035+.14*stone)+silk*halo*.16;
    float xExtent=1.39+.13*shape,pitchX=2.*xExtent/14.,pitchY=.139+.019*shape;
    // The wooden frame is lit from upper left. The neighbouring strand casts
    // a contact shadow across the lower bead of the extrusion.
    float bar=min(abs(abs(q.x)-xExtent),abs(abs(q.y)-.83));
    float bounds=max(abs(q.x)-xExtent-.10,abs(q.y)-.92);
    if(bar<.079 && bounds<0.){
        float ridge=sqrt(max(0.,1.-sq(bar/.079)));
        float grain=noiseField(vec2(q.x*7.+q.y*45.,q.y*3.));
        col=metal*(.32+.65*ridge+.12*grain)+brass*exp(-sq((bar-.051)/.009))*.29;
    }
    float z=-10.;
    for(int i=0;i<14;++i) {
        float n=float(i),id=hash(vec2(n,18.3));
        float base=-xExtent+(n+.5)*pitchX;
        float release=smoothstep(.04+.20*id,.65+.22*id,m);
        float bottom=mix(-.81,-.98+.68*id+.08*cos(.63*t+n),release);
        float h=sat((.81-q.y)/max(.2,.81-bottom));
        float swing=release*h*(.12+.14*id)*sin(2.23*h+.68*t+4.8*id);
        float x=base+swing+.021*sin(4.2*h+n+.26*t);
        if(q.y>bottom && q.y<.84) {
            float crossHeight=cos(3.14159*(q.y/pitchY+n));
            float hZ=mix(.078*crossHeight,.12*sin(2.8*h+id*6.+.42*t),release);
            float breadth=pitchX*(.24+.07*structure)*(1.-.34*release);
            vec3 thread=mix(copper,brass,.16+.37*id);
            cord(col,z,q.x-x,breadth,hZ,q.y+n,.5+.5*crossHeight,px,thread,brass,t);
        }
        if(m>.21){
            float swingEnd=release*(.12+.14*id)*sin(2.23+.68*t+4.8*id)+.021*sin(4.2+n+.26*t);
            float radius=(.037+.046*id)*release;
            if(radius>.003)weight(col,z,q,vec2(base+swingEnd,bottom-radius*.63),radius,id*7.,t,metal,brass,px);
        }
    }
    for(int j=-5;j<=5;++j){
        float n=float(j),id=hash(vec2(n,-2.7)),u=sat((q.x+xExtent)/(2.*xExtent));
        if(abs(q.x)>xExtent)continue;
        float free=smoothstep(.07+.22*id,.78+.14*id,m);
        float catenary=4.*u*(1.-u);
        float slack=free*(.17+.51*id+.18*structure)*catenary;
        float y=n*pitchY-slack+.11*free*sin(5.7*u+id*5.+t*.53)*catenary;
        float xIndex=(q.x+xExtent)/pitchX-.5;
        float height=-cos(3.14159*(xIndex+n));
        float hZ=mix(.078*height,-.14-.10*id+.095*sin(5.3*u+n*1.73),free);
        float radius=.037+.010*(.5+.5*sin(1.9*n))+.008*bass;
        vec3 thread=mix(silk,ice,.14+.35*id);
        cord(col,z,q.y-y,radius*(1.-.36*free),hZ,q.x+n,.5+.5*height,px,thread,ice,t);
        float messenger=exp(-sq((u-fract(t*.10+n*.271))/(.026+.021*kick)));
        col+=ice*messenger*exp(-sq((q.y-y)/(.013+radius*.81)))*(.10+.22*snare+.09*energy);
    }
    gl_FragColor=finish(col);
}
