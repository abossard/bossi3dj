/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A shepherd moon disturbs braided ring material. The camera crosses the ring plane and descends over its cratered surface.",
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

float sphere(vec3 ro,vec3 rd,vec3 c,float radius){
    vec3 oc=ro-c;float b=dot(oc,rd),disc=b*b-dot(oc,oc)+radius*radius;
    if(disc<0.)return 100.;float near=-b-sqrt(disc);return near>.006?near:100.;
}
vec3 moonBody(vec3 n,float t){
    vec2 uv=vec2(atan(n.z,n.x)/6.283185+.5,asin(clamp(n.y,-1.,1.))/3.14159+.5);
    float stone=field(uv*20.);vec2 tile=uv*vec2(53.,30.);float relief=0.;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
        vec2 off=vec2(float(i),float(j)),id=floor(tile)+off;
        vec2 center=off+.18+.64*vec2(hash(id),hash(id+8.));
        float r=.11+.23*hash(id+3.);float d=length(fract(tile)-center);
        relief+=.28*exp(-pow((d-r)*13.,2.))*(.55+.45*sin((fract(tile).x-center.x)*7.))-.18*(1.-smoothstep(.22*r,r,d));
    }
    vec3 axis=normalize(vec3(.54,-.22,.82));
    float cd=length(n-axis);float sunward=dot(n-axis,normalize(vec3(-.75,.52,.24)));
    float rim=.32*exp(-pow((cd-.33)*24.,2.))*(.65+2.*sunward);
    float basin=(1.-smoothstep(.255,.333,cd))*(-.13+.13*smoothstep(-.20,.08,sunward));
    return mix(vec3(.19,.18,.17),vec3(.73,.64,.52),stone)+vec3(relief*(.45+.55*detail)+rim+basin);
}
vec4 ring(vec3 ro,vec3 rd,float visible,vec3 M,float t,vec3 sun){
    if(abs(rd.y)<.00005)return vec4(0);
    float d=-ro.y/rd.y;if(d<0.||d>visible)return vec4(0);
    vec3 q=ro+d*rd;float r=length(q.xz);if(r<1.25||r>2.69)return vec4(0);
    float theta=atan(q.z,q.x),w=length(q.xz-M.xz);
    float ripple=.018*(.23+bass)*sin(19.*w-.53*t)*exp(-.65*w);
    float lane=r+ripple+.005*sin(7.*theta+.18*t),aa=max(.0012,min(.041,fwidth(r)));
    float bands=.48+.27*sin(lane*35.+.77*sin(lane*87.))+.13*sin(lane*143.)*(1.-smoothstep(.004,.025,aa));
    float gap=smoothstep(.017+structure*.018,.044+.035*structure,abs(lane-2.14));
    gap*=smoothstep(.010,.035,abs(lane-1.55));
    float density=clamp(bands*gap,0.,1.)*smoothstep(1.25,1.32,r)*(1.-smoothstep(2.58,2.69,r));
    float shade=sphere(q+sun*.012,sun,vec3(0),1.)<99.? .16:1.;
    shade*=sphere(q+sun*.012,sun,M,.16)<99.?.24:1.;
    vec3 ice=mix(vec3(.40,.31,.26),vec3(.89,.79,.63),.32+.56*bands);
    float wake=exp(-abs(w-.35-.052*sin(theta*11.-t*.4))*34.)*(.26+.44*kick);
    ice+=vec3(.24,.31,.39)*wake*step(r,2.42);
    return vec4(dye(ice,accentHue)*shade,clamp(density*(1.16+.55*(1.-abs(rd.y))),0.,.97));
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=motionClock,o=smoothstep(.03,.96,opposite);
    float orb=.54+.074*sin(.13*t);vec3 M=vec3(2.01*cos(orb),.076-.204*o,2.01*sin(orb));
    vec3 wide=vec3(3.85,2.36,5.36),nearEye=M+vec3(.38,-.096,.51);
    vec3 ro=mix(wide,nearEye,o);
    vec3 target=mix(vec3(.23,.015,.06),M+vec3(-.19,.078,-.086),o);
    vec3 f=normalize(target-ro),right=normalize(cross(f,vec3(0,1,0))),up=cross(right,f);
    vec2 uv=spin(.33-.46*o+.018*sin(.16*t))*p;vec3 rd=normalize(f*(1.22+.08*shape)+uv.x*right+uv.y*up);
    vec3 sun=normalize(vec3(-.56,.54,.72));
    vec2 sky=rd.xy*218.+rd.z*21.;float star=hash(floor(sky));vec3 c=vec3(.009,.014,.027)+vec3(.48,.53,.62)*step(.974,star)*ink((length(fract(sky)-.5)-.090)/218.);
    float planet=sphere(ro,rd,vec3(0),1.),luna=sphere(ro,rd,M,.16);
    float d=min(planet,luna);
    if(d<99.){
        vec3 pos=ro+rd*d;vec3 n=normalize(pos-(luna<planet?M:vec3(0)));
        float light=max(0.,dot(n,sun));float rim=pow(1.-max(0.,dot(n,-rd)),3.);
        if(luna<planet){c=dye(moonBody(n,t),bodyHue)*(.18+.82*light)+vec3(.13,.14,.14)*rim;}
        else{
            float lat=n.y;float flow=field(vec2(atan(n.z,n.x)*2.2+.021*t,lat*16.));
            float ribbon=.48+.33*sin(lat*27.+2.2*flow)+.13*sin(lat*65.-3.*flow);
            vec3 gas=mix(vec3(.38,.27,.24),vec3(.88,.71,.52),ribbon);
            float cyclone=length((n.xy-vec2(-.37,.18))*vec2(1.,2.9));gas+=vec3(.14,.086,.046)*exp(-13.*cyclone)*sin(42.*cyclone-flow*3.);
            float transmitted=1.;if(sun.y>0. && pos.y<0.){float shadowR=length((pos-pos.y/sun.y*sun).xz);transmitted-=.44*smoothstep(1.4,1.54,shadowR)*(1.-smoothstep(2.32,2.51,shadowR));}
            c=dye(gas,bodyHue)*(.088+.95*light)*transmitted+vec3(.29,.30,.30)*rim*(.60+.4*light);
        }
    }
    vec4 ice=ring(ro,rd,d,M,t,sun);c=mix(c,ice.rgb,ice.a);
    float flare=pow(max(0.,dot(rd,sun)),17.);c+=vec3(.18,.12,.082)*flare*(.36+.36*hats);
    c*=.94+.10*energy+.035*snare+.018*width;
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
