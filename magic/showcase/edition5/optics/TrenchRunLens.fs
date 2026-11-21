/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A panelled orbital trench opens along a fault into a living mineral canyon.",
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


// World coordinates use a frame one unit high. Derivatives keep carved lines
// and hard edges measurable at both preview and stage resolution.
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+31.32);return fract((q.x+q.y)*q.z);}
float grain(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float field(vec2 p){return .54*grain(p)+.27*grain(vec2(p.y,-p.x)*2.07+17.)+.13*grain(p*4.24-9.)+.06*grain(vec2(-p.y,p.x)*8.37);}
float ink(float d){float a=max(.72/RENDERSIZE.y,.62*fwidth(d));return 1.-smoothstep(-a,a,d);}
float line(float d,float r){return ink(abs(d)-r);}
float rect(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float seg(vec2 p,vec2 a,vec2 b){vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/max(.000001,dot(d,d)),0.,1.));}
mat2 spin(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec3 dye(vec3 c,float h){vec3 k=vec3(.57735);float a=6.283185*h;return max(vec3(0),c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)));}

float fault(float z,float run){return smoothstep(-1.4,1.4,mix(-2.3,49.,pow(opposite,3.14))-(z-run));}
vec3 lining(vec3 p,float run){
    float rock=fault(p.z,run);
    float lane=1.12+.47*structure;
    float dz=mod(p.z+1.55,3.1)-1.55;
    float bulk=.115*(1.-smoothstep(.07,.14,abs(dz)));
    float courses=.052*(1.-smoothstep(.17,.245,abs(mod(p.y+.28,.56)-.28)));
    float facet=.16*sin(p.z*.61+p.y*1.8)+.09*sin(3.5*p.y-p.z*.28);
    float offset=mix(.09*sin(p.z*.29),.31*sin(p.z*.39),rock);
    float wall=lane-abs(p.x-offset)-mix(bulk+courses,facet+.13*grain(vec2(p.z*.82,p.y*1.35)),rock);
    float roofline=1.27+.22*sin(p.z*.39)+rock*(.46+.26*sin(.8*p.z+p.x));
    wall=max(wall,p.y-roofline);
    float floorD=p.y+1.01-rock*(.10*sin(p.x*3.+p.z*.39)+.08*grain(p.xz*1.8));
    // Suspended braces descend over the mechanical end. Pipe clusters survive
    // the fault as broad suspended mineral bridges.
    float girder=max(max(abs(mod(p.z+4.,8.)-4.)-.096,abs(p.y-(.85+.29*rock))-.050),abs(p.x)-lane);
    girder+=rock*.15;
    float distance=min(wall,min(floorD,girder));
    float material=floorD<wall&&floorD<girder?1.:(girder<wall?2.:0.);
    if(rock>.15){
        // Embedded nodules grow into hollow, tilted organ pipes along each bank.
        float side=sign(p.x),cell=floor((p.z+.86*side)/1.83);
        float seed=hash(vec2(cell,side));float b=mod(p.z+.86*side,1.83)-.91;
        float height=.33+.64*seed+.13*structure;float y=p.y+.98;
        vec2 stem=vec2(abs(p.x)-(.86+.28*seed)+.12*y,b-.21*y*(seed-.5));
        float hex=max(abs(stem.x)*.86+abs(stem.y)*.50,abs(stem.y));
        float prism=max(hex-(.085+.052*seed)*(1.-.38*y),max(-y,y-height+.15*stem.x))+(1.-rock)*.38;
        if(prism<distance){distance=prism;material=3.;}
    }
    return vec3(distance,material,rock);
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,run=mod(t*.92,1116.);
    vec3 ro=vec3(.13*sin(t*.21)+.20*(width-.5),.10+.055*sin(t*.38),run);
    vec3 rd=normalize(vec3(p.x+.071*sin(t*.20),p.y-.005+.035*(shape-.5),.91));rd.xy=spin(.035*sin(t*.22))*rd.xy;
    float d=.11;vec3 h=vec3(0);
    for(int i=0;i<53;i++){h=lining(ro+rd*d,run);if(h.x<.009+.001*d||d>43.)break;d+=clamp(h.x*.77,.015,2.8);}
    vec3 c=mix(vec3(.069,.10,.14),vec3(.012,.017,.035),smoothstep(-.04,.51,p.y));
    float planet=length((p-vec2(-.36,.25))*vec2(1.,1.02));c+=vec3(.18,.23,.26)*ink(planet-.063)*smoothstep(-.43,-.29,p.x);
    // Derivatives need every lane in the fragment quad, including its missed rays.
    bool surfaceHit=d<43.&&h.x<.013+.001*d;
    vec3 sky=c;
    {
        vec3 q=ro+rd*d;float rock=h.z;
        vec2 v=h.y<.5?vec2(q.z,q.y):(h.y<1.5?q.xz:vec2(q.x,q.y));
        vec3 n=normalize(vec3(lining(q+vec3(.018,0,0),run).x-lining(q-vec3(.018,0,0),run).x,
                     lining(q+vec3(0,.018,0),run).x-lining(q-vec3(0,.018,0),run).x,
                     lining(q+vec3(0,0,.018),run).x-lining(q-vec3(0,0,.018),run).x)+vec3(.00001));
        float light=max(.0,dot(n,normalize(vec3(-.65,.82,-.24))));
        vec2 plat=v*vec2(1.26,3.05);plat.x+=.36*floor(plat.y);
        vec2 cell=fract(plat)-.5;float tile=hash(floor(plat));
        float seam=max(abs(cell.x),abs(cell.y));float gasket=smoothstep(.44,.487,seam);
        float conduit=abs(fract(v.y*4.4)-.5);float flange=line(conduit-.12,.036);
        float hatch=ink(rect(cell-vec2(.08,-.06),vec2(.20,.20)));
        vec3 metal=mix(vec3(.11,.15,.17),vec3(.53,.55,.48),.26+.65*tile);
        metal*=.45+.73*light;metal*=1.-.69*gasket;metal+=vec3(.054)*flange;
        metal-=vec3(.07)*hatch*step(.62,tile);
        float guideWall=line(q.y+.22+.06*step(.4,tile),.027);
        float guideFloor=line(abs(q.x)-.66,.024);
        float guide=mix(guideFloor,guideWall,float(h.y<.5));
        float shutter=smoothstep(-.34,.22,sin(q.z*1.92-.95*t-1.34*kick));
        vec3 lightInk=dye(vec3(.97,.38,.115),accentHue);
        metal+=lightInk*guide*(.28+.72*shutter);
        float fins=line(cell.y,.035)*step(.68,tile)*ink(abs(cell.x)-.25);
        metal+=vec3(.61,.76,.78)*fins*(.47+.24*hats);
        float layers=field(vec2(v.x*.78,v.y*4.1));float strata=sin(v.y*41.+9.*layers+2.*sin(v.x*.96));
        vec3 basalt=mix(vec3(.048,.043,.080),vec3(.29,.24,.31),layers)*(.55+.73*light);
        basalt+=vec3(.039,.027,.049)*strata*(.3+.7*detail);
        float river=abs(v.y+.33+.30*sin(.72*v.x+1.1)+.13*sin(.89*v.x+.55*t)*(.30+.7*bass));
        float twig=abs(v.y+.36+.28*sin(v.x*.72+1.1)+.18*sin(v.x*1.83+.45*t));
        float spores=grain(vec2(v.x*3.,v.y*9.));
        vec3 bio=dye(vec3(.12,.92,.73),accentHue);
        basalt+=bio*(exp(-river*48.)*(.74+.49*energy)+.17*exp(-river*9.)+.53*exp(-twig*71.)*smoothstep(.34,.7,spores));
        basalt+=dye(vec3(.91,.40,.27),bodyHue)*smoothstep(.79,.93,spores)*(.13+.24*snare);
        if(h.y>2.5){
            float grooves=.5+.5*sin(q.y*55.+q.z*.8);
            float tip=smoothstep(.13,.82,n.y);
            basalt=mix(vec3(.083,.16,.19),bio*.62,tip+.14*grooves);
            basalt+=dye(vec3(.62,.28,.45),bodyHue)*pow(max(0.,dot(n,normalize(vec3(.5,.4,-.4)))),6.);
            basalt+=bio*tip*(.31+.43*kick);
        }
        c=mix(dye(metal,bodyHue),basalt,rock);
        float haze=1.-exp(-d*.031);
        c=mix(c,mix(vec3(.14,.19,.20),vec3(.093,.19,.204),rock),haze);
    }
    gl_FragColor=vec4(clamp(mix(sky,c,float(surfaceHit)),0.,1.),1.);
}
