/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A brass escapement parts around a total eclipse reaching its diamond ring.",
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

// A cut wheel has an outer toothed hoop, a hub, and gently curved pierced spokes.
// Distances are in wheel radii, so the same bevel catches light on a tiny pinion.
float blank(vec2 uv,float teeth,float phase) {
    float r=max(.0001,length(uv)),a=atan(uv.y,uv.x)+phase;
    float profile=.5+.5*cos(teeth*a);
    float rimD=r-(.947+.053*smoothstep(.16,.71,profile));
    float spokes=min(abs(sin(3.5*(a+.20*r)))*r-.052,abs(sin(3.5*(a+.20*r)+.14))*.45*r-.019);
    float cutter=min(r-.216,min(spokes,.747-r));
    return max(rimD,max(.075-r,cutter));
}
vec3 wheel(vec3 behind,vec2 p,vec2 ctr,float scale,float teeth,float phase,float tilt,float metalId,float f) {
    vec2 uv=turn(.16+.07*f)*(p-ctr)/scale; uv.y/=tilt;
    if(abs(uv.x)>1.12 || abs(uv.y)>1.2) return behind;
    float px=max(.001,2./(RENDERSIZE.y*scale)),depth=.106;
    float surface=blank(uv,teeth,phase);
    float wall=1.; vec2 slide=vec2(.29,-1.)*depth;
    for(int j=1;j<=5;++j) wall=min(wall,blank(uv-slide*float(j)/5.,teeth,phase));
    float coverage=1.-smoothstep(-px,px,wall);
    vec3 alloy=dye(mix(vec3(.68,.347,.099),vec3(.27,.243,.202),metalId),bodyHue);
    vec3 edge=dye(mix(vec3(.66,.515,.31),vec3(.53,.63,.69),metalId),accentHue);
    float a=atan(uv.y,uv.x),r=length(uv);
    float side=.23+.24*sq(cos(a*teeth*.5+phase*teeth*.5));
    vec3 col=mix(behind,alloy*side+.04*edge,coverage);
    if(surface>.012+px) return col;
    float normals=blank(uv+vec2(-.004,.006),teeth,phase)-blank(uv-vec2(-.004,.006),teeth,phase);
    float brushed=.92+.08*sin(490.*r+1.1*lattice(uv*115.));
    float longitudinal=.28+.54*sq(cos(a+.52+.64*r))+.65*pow(max(0.,cos(a+1.7)),12.);
    float rise=exp(-abs(surface)/.020);
    vec3 top=alloy*longitudinal*brushed+.48*edge*pow(max(0.,cos(a+.73)),7.);
    top+=edge*rise*clamp(.12+65.*normals,0.,1.4);
    float seam=exp(-sq((r-.891)/.006))+exp(-sq((r-.246)/.010));
    float notch=step(.78,fract((a+phase)*teeth/TAU))*smoothstep(.853,.875,r)*(1.-smoothstep(.902,.924,r));
    top*=1.-.39*seam-.30*notch*detail;
    // The eight small screw seats travel with the turning wheel.
    vec2 bolt=turn(-(floor((a+phase)*8./TAU+.5)*TAU/8.-phase))*uv-vec2(.823,0.);
    float well=length(bolt);
    top=mix(top,edge*(.54+1.1*sat(.6-23.*bolt.y))*(1.-.65*exp(-sq((bolt.x+bolt.y)/.005))),
            1.-smoothstep(.026,.030,well));
    return mix(col,top,1.-smoothstep(-px,px,surface));
}
void main() {
    vec2 p=(2.*orchardLensPixel().xy-RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock,f=smoothstep(0.,1.,opposite), s=structure-.5;
    vec2 center=vec2(.27+.09*width+.09*sin(t*.08),.095);
    vec2 q=p-center, elliptical=q*vec2(1.,1.03);
    float r=length(elliptical),a=atan(q.y,q.x),solar=.37+.13*structure+.095*shape;
    vec3 copper=dye(vec3(.85,.32,.060),bodyHue), plasma=dye(vec3(.96,.67,.39),accentHue);
    float fog=weather(p*2.2+vec2(.026*t,-.014*t));
    vec3 col=vec3(.011,.016,.021)+copper*.11*fog;
    float radial=exp(-abs(r-solar)*6.);
    float streamer=.5+.5*cos(13.*a+3.*weather(q*3.)+1.1*sin(5.*a-r*5.-.07*t));
    float wind=weather(vec2(a*7.+19.,r*13.-.17*t));
    col+=plasma*(.17+.81*f)*radial*(.18+.60*streamer*streamer+.32*wind);
    col+=copper*f*exp(-abs(r-solar)*2.9)*(.10+.27*pow(streamer,4.));
    vec3 disk=plasma*(1.5+1.18*lattice(q*69.))+copper*1.1;
    col=mix(col,disk,1.-smoothstep(solar-.002,solar+.002,r));
    float moonSize=solar*(.73+.245*f+.023*bass);
    vec2 offset=vec2(.20*(1.-f)+.018*sin(.15*t),.08*(1.-f)-.009-.014*kick);
    float moon=length(elliptical-offset)-moonSize;
    col=mix(vec3(.010,.012,.014)*(1.+.28*fog),col,smoothstep(-.002,.002,moon));
    vec2 beadPos=normalize(-offset+vec2(-.02,.035))*solar;
    float bead=length(elliptical-beadPos);
    col+=plasma*f*(.55*exp(-bead/.060)+1.5*exp(-sq(bead/.016)))*(.58+.45*hats);
    float split=f*(.45+.45*structure); float rot=t*.16;
    // Different pitches and rotation signs keep neighbouring wheels moving in mesh.
    col=wheel(col,p,vec2(.84+split,.86+split*.68),.66,34.,-.70*rot,.73,.66,f);
    col=wheel(col,p,vec2(-.69-split*.5,.95+split*.3),.67,31.,.80*rot,.77,.25,f);
    col=wheel(col,p,vec2(.86+split,-.51-split*.65),.63,30.,rot*.831+.43,.79,.25,f);
    col=wheel(col,p,vec2(-.49-split*.71,-.25-split*.27),.88+.07*s,42.,-rot*.592,.78,0.,f);
    col=wheel(col,p,vec2(-1.46-split*.2,.15+split*.45),.42,20.,rot*1.24,.78,.95,f);
    col=wheel(col,p,vec2(.11+split*.45,-.85-split*.4),.36,17.,rot*1.46+.12,.83,.7,f);
    vec2 pp=turn(-.17+.14*sin(t*.95)+.10*kick)*(p-vec2(-1.04-split*.26,.98));
    float arm=abs(pp.x)-.020;
    if(pp.y<.0 && pp.y>-.96 && arm<.007) col=mix(col,copper*(.32+.67*sat(.5-22.*pp.x)),1.-smoothstep(-.004,.005,arm));
    float weight=length((pp-vec2(0.,-.95))*vec2(1.,.78));
    col=mix(col,plasma*(.3+.95*sat(.65-6.*pp.x)),1.-smoothstep(.083,.089,weight));
    col+=copper*.16*snare*radial*(.3+.7*wind);
    gl_FragColor=vec4(film(col*(.94+.10*energy)),1.);
}
