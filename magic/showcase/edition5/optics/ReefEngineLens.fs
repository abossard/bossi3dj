/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Antler Reef and Tube Choir. A branching stony colony grows into an array of fluted vase sponges.",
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

// The front depth of a tapered cylindrical branch decides which organism is
// visible where the fans overlap. The little dark calices are attached to it.
void twig(inout vec3 col,inout float depth,vec2 p,vec3 a,vec3 b,float ra,float rb,
          vec3 shell,vec3 buds,float seed,float t,float px) {
    float h;float d=segment(p,a.xy,b.xy,h);
    float radius=mix(ra,rb,h);
    if(d>radius+px)return;
    vec2 v=b.xy-a.xy;
    vec2 side=normalize(vec2(-v.y,v.x)+vec2(.000001));
    float across=dot(p-mix(a.xy,b.xy,h),side)/radius;
    float front=sqrt(max(0.,1.-min(1.,across*across)));
    float z=mix(a.z,b.z,h)+radius*front;
    if(z<depth)return;
    float st=h*length(v);
    float circum=asin(clamp(across,-1.,1.));
    vec2 tissue=vec2(st*42.,circum*3.7)+seed;
    vec2 f=fract(tissue)-.5;
    f.y+=.14*sin(6.28*f.x+seed);
    float cavity=length(f*vec2(1.2,.90));
    float lips=exp(-sq((cavity-.25)/.078));
    float mouth=exp(-sq(cavity/.18));
    float light=.35+.60*max(0.,dot(vec3(side*across,front),normalize(vec3(-.62,.72,.52))));
    vec3 material=shell*light*(.80+.20*cloud(tissue*.42));
    material=mix(material,buds,lips*(.35+.30*detail));
    material*=1.-.49*mouth;
    material+=buds*pow(h,6.)*(.19+.27*hats)+buds*mouth*.18*snare;
    col=mix(col,material,inside(d-radius,px)); depth=z;
}
void fan(inout vec3 col,inout float depth,vec2 p,vec2 at,float size,float roll,float z0,
         float seed,float m,float t,vec3 shell,vec3 buds,float px) {
    vec2 q=rot(roll)*(p-at)/size;float localPx=px/size;
    if(abs(q.x)>1.55 || q.y<-.18 || q.y>1.95) return;
    float shrink=1.-.70*m;
    q.y/=shrink;
    for(int j=0;j<7;++j) {
        float n=float(j)-3.,id=hash(vec2(n+seed,21.7));
        vec3 root=vec3(.11*n,.015,z0+.050*sin(n*2.11));
        vec3 elbow=root+vec3(.098*n,.32+.16*id,.08*sin(n));
        vec3 top=elbow+vec3(.071*n+.10*sin(n+seed+t*.23),.49+.36*id+.10*bass,.12*cos(n));
        twig(col,depth,q,root,elbow,.12,.082,shell,buds,seed,t,localPx);
        twig(col,depth,q,elbow,top,.084,.045,shell,buds,seed+n,t,localPx);
        for(int k=0;k<3;++k) {
            float f=float(k),side=mod(f+n+9.,2.)*2.-1.;
            vec3 joint=mix(elbow,top,.23+.24*f);
            vec3 fork=joint+vec3(side*(.20+.12*id),(.13+.15*id+.10*structure),.06*cos(f+n));
            vec3 tip=fork+vec3(side*(.045+.06*sin(t*.39+n)),.18+.12*id+.04*snare,.04);
            twig(col,depth,q,joint,fork,.058,.037,shell,buds,seed+n+f,t,localPx);
            twig(col,depth,q,fork,tip,.038,.019,shell,buds,seed+n+f,t,localPx);
        }
    }
}
void vase(inout vec3 col,inout float depth,vec2 p,vec2 root,float radius,float height,
          float tilt,float z0,float m,float t,float seed,vec3 tissue,vec3 gold,float px) {
    if(m<=.005)return;
    vec2 q=rot(tilt)*(p-root);
    float len=height*m;
    float y=q.y/len;
    float bend=.12*sin(sat(y)*2.6+seed+t*.22)*sat(y);
    float x=q.x-bend;
    float flute=.5+.5*cos(18.0*x/radius+1.9*sin(y*5.8+seed));
    float r=radius*(.32+.52*smoothstep(.00,.91,y)+.11*sin(3.14159*sat(y))+.06*flute);
    float h=y-1.;
    float capR=radius*.87;
    float cap=length(vec2(x/capR,(q.y-len)/(.31*capR)));
    bool top=cap<1.05 && y>.75;
    if(!top && (y<0. || y>1. || abs(x)>r+px))return;
    float u=clamp(x/max(.001,r),-1.,1.),front=sqrt(max(0.,1.-u*u));
    float z=z0+.34*r*front+.09*y;
    if(z<depth)return;
    float vein=cloud(vec2(13.*u,5.*y)+seed);
    float sponge=noiseField(vec2(39.*u,49.*y)+4.*vein);
    vec3 mat=tissue*(.37+.43*front-.16*u)*(.74+.25*vein+.19*flute);
    mat*=1.-.43*smoothstep(.63,.91,sponge)*detail;
    float mask=inside(abs(x)-r,px)*smoothstep(0.,.06,y);
    if(top){
        float opening=.69+.033*sin(7.*atan(h,x+0.00001)+seed);
        float edge=px/max(.018,.31*capR);
        vec3 throat=mix(tissue*.045,tissue*.22,smoothstep(.40,opening,cap));
        mat=mix(throat,mix(tissue,gold,.51)*(.61+.40*flute),smoothstep(opening-edge,opening+edge,cap));
        mat+=gold*exp(-sq((cap-.88)/.086))*(.28+.18*hats)*sat(.60-.72*u);
        mask=inside(cap-1.,edge);z+=.01;
    }
    col=mix(col,mat,mask);depth=z;
}
void main(){
    float t=motionClock*.37,m=smoothstep(.025,.97,opposite),px=2./RENDERSIZE.y;
    vec2 p=frame();p.x+=.099*(width-.5)+.044*sin(t*.21);
    vec3 deep=paint(.546+bodyHue,.79,.33),tide=paint(.466+bodyHue,.70,.65);
    float light=exp(-1.1*sq(p.x+.57-.18*p.y))*(.42+.58*smoothstep(-1.,1.,p.y));
    float stream=cloud(p*vec2(3.3,1.8)+vec2(.09*t,.04*t));
    vec3 col=deep*(.11+.23*stream)+tide*light*(.14+.12*stream);
    float floorY=-.68+.07*sin(p.x*4.+.24*t)+.09*cloud(p*2.7);
    if(p.y<floorY) {
        float s=cloud(p*vec2(8.7,18.6));
        col=mix(deep*.20,tide*.22,s)+paint(.092+accentHue,.55,.44)*pow(s,4.);
    }
    vec3 coral=mix(paint(.023+bodyHue,.73,.94),vec3(.95,.73,.58),.26);
    vec3 tip=mix(paint(.105+accentHue,.69,.98),vec3(.96,.90,.76),.31);
    float z=-8.;
    fan(col,z,p,vec2(1.04,-.64),.77,-.18,-1.4,8.4,m,t,coral*.52,tip*.49,px);
    fan(col,z,p,vec2(-.68,-.91),1.05+.11*shape,.16,-.43,2.3,m,t,coral,tip,px);
    vec3 purple=paint(.774+bodyHue,.60,.81),gold=paint(.071+accentHue,.72,.95);
    for(int i=0;i<7;++i){
        float k=float(i),h=hash(vec2(k,12.1));
        vec2 at=vec2(-1.13+.37*k+.14*sin(k*2.10),-.84+.07*cos(1.79*k));
        vase(col,z,p,at,.16+.18*h,(.82+.94*h+.13*shape)*(1.+.035*kick),
             -.24+.54*h,.01+.08*k,m,t,k*1.38,purple*(.82+.18*h),gold,px);
    }
    col+=tide*light*energy*.035;gl_FragColor=finish(col);
}
