/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Iron Corona and Field Reversal. Surface flux lifts into arches or escapes through a bipolar jet.",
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

// Four groups of field lines have two footpoints on the photosphere. The
// observer sees only the parts of each line in front of the stellar surface.
vec3 archPoint(float u,float group,float filament,float t,float mode,float radius) {
    // The curve begins and ends below the photosphere in either polarity.
    // Longitudes, latitudes and heights interpolate independently so no free
    // terminal is introduced at the middle of the console stroke.
    float phase=group*1.71+0.25*sin(t*0.24+group)+0.12*t;
    float latitude=mix(0.69-0.20*group+0.23*sin(2.3*group),0.08+0.13*sin(group*1.9),mode);
    float longitude=phase+mix(-0.72,0.45,mode);
    vec3 outward=vec3(cos(latitude)*cos(longitude),sin(latitude),cos(latitude)*sin(longitude));
    vec3 east=vec3(-sin(longitude),0.0,cos(longitude));
    vec3 north=cross(east,outward);
    float tilt=mix(0.77*sin(group*1.84+0.31),0.16*sin(group+t*0.12),mode);
    vec3 tangent=cos(tilt)*east+sin(tilt)*north;
    vec3 binormal=cross(outward,tangent);
    float crown=sin(3.14159265*u);
    float asym=sin(6.2831853*u)*(0.07+0.10*sin(group*1.29+0.3*t));
    float extent=mix(0.53+0.20*group,1.86+0.21*group,mode);
    float arc=(2.0*u-1.0)*extent + asym*crown;
    float separation=(0.029+0.019*structure+0.023*sin(group+3.0*u))*filament;
    float shear=crown*crown*(0.12*sin(group+5.0*u+0.23*t)+0.065*snare*sin(3.0*u));
    vec3 radial=normalize(cos(arc)*outward+sin(arc)*tangent+(separation+shear)*binormal);
    float height=mix(0.39+0.095*group,0.19+0.072*group,mode)*(0.64+0.91*structure+0.24*bass);
    float lift=crown*(height+0.045*filament*(0.38+0.62*crown))*(1.0+asym);
    return radial*(radius*(0.897+0.06*crown)+lift);
}

void main() {
    float t=motionClock*0.35, mode=smoothstep(0.03,0.97,opposite);
    float px=2.0/RENDERSIZE.y;
    vec2 p=frame();
    vec2 center=mix(vec2(-0.38,-0.30),vec2(0.16,-0.02),mode)+vec2(0.06*sin(t*0.17),0.05*(width-0.5));
    vec2 q=rot(mix(-0.17,0.77,mode)+0.04*sin(t*0.29))*(p-center);
    vec3 ember=paint(0.053+accentHue,0.86,1.0), mag=paint(0.893+bodyHue,0.83,0.87);
    vec3 ice=paint(0.543+accentHue,0.77,0.97), dusk=paint(0.734+bodyHue,0.72,0.44);
    // Violet carries the inversion between hot and cold poles.
    vec3 inversion=paint(0.817+accentHue,0.79,0.90);
    vec3 filament=mix(mix(ember*0.88+mag*0.13,inversion,smoothstep(.12,.53,mode)),
                      ice*0.84+dusk*0.21,smoothstep(.51,.94,mode));
    float vapor=cloud(q*1.8+vec2(t*0.032,7.1));
    vec3 col=mix(mag,dusk,mode)*(0.013+0.050*vapor);
    float radius=mix(0.68+0.19*shape,0.49+0.09*shape,mode)*(1.0+0.018*kick);
    float r=length(q);
    col+=filament*exp(-max(0.0,r-radius)*11.0)*(0.08+0.14*vapor);
    // Both jets narrow to the same magnetic pole and have a moving knot at
    // different distances. They remain behind the dark core and its belt.
    if(mode>0.001) {
        float axial=abs(q.y);
        float bend=q.x-0.047*sin(5.2*axial-0.65*t)*axial;
        float beam=exp(-sq(bend/(0.024+0.13*axial+0.045*width)));
        float shock=exp(-sq((axial-0.91-0.20*sin(t*0.49))/0.083));
        float twist=0.5+0.5*cos(42.0*bend+15.0*axial-1.6*t+2.5*sin(9.0*axial));
        col+=mode*ice*beam*(0.12+0.36*twist+0.27*shock+0.13*snare)*smoothstep(0.19,0.54,axial);
        col+=mode*dusk*exp(-sq(bend/(0.14+0.21*axial)))*0.17;
    }
    float surface=-3.0;
    if(r<radius) {
        vec2 uv=q/radius;
        float z=sqrt(max(0.0,1.0-dot(uv,uv)));surface=z*radius;
        vec3 n=vec3(uv,z);
        vec2 st=vec2(atan(uv.x,z+0.00001),asin(clamp(uv.y,-1.0,1.0)));
        st.x+=t*0.10;
        float basalt=cloud(st*6.4+1.5*vec2(sin(st.y*3.2),cos(st.x*4.0)));
        float grains=noiseField(st*67.0+basalt*3.0);
        float fissure=exp(-sq((basalt+grains*0.042-0.50)/0.029));
        float lambert=max(0.0,dot(n,normalize(vec3(-0.78,0.83,0.23))));
        float rim=pow(1.0-z,2.1);
        vec3 crust=mix(mag*0.20,ember*0.62,basalt)*(.36+0.84*lambert);
        crust+=ember*fissure*(0.25+0.50*lambert+0.15*energy)*(.61+.39*detail);
        vec3 metal=dusk*(0.035+0.15*basalt)+ice*(0.025+0.24*lambert)*fissure;
        col=mix(crust,metal,mode)+filament*rim*(0.34+0.35*lambert);
    }
    for(int g=0;g<4;++g) {
        float family=float(g);
        for(int j=0;j<3;++j) {
            float k=float(j)-1.0;
            vec3 a=archPoint(0.0,family,k,t,mode,radius);
            float best=2.0,depth=-3.0,along=0.0;
            for(int l=1;l<=21;++l) {
                float u=float(l)/21.0;
                vec3 b=archPoint(u,family,k,t,mode,radius);
                float h;
                float d=segment(q,a.xy,b.xy,h);
                if(d<best) {best=d;depth=mix(a.z,b.z,h);along=(float(l)-1.0+h)/21.0;}
                a=b;
            }
            float visibility=smoothstep(surface-0.017,surface+0.025,depth);
            float crown=sin(3.14159265*along);
            float thinRoot=smoothstep(0.025,0.22,min(along,1.0-along));
            float thick=(0.0033+0.0043*crown+0.0014*detail)*(1.0-0.27*abs(k));
            float wire=inside(best-thick,px);
            float spark=pow(0.5+0.5*cos(12.3*along-t*1.05-family*1.57-k*.42),12.0);
            float luminous=0.36+0.45*thinRoot+0.45*spark;
            float plasmaMode=smoothstep(0.24,0.79,mode+0.11*family-0.13);
            vec3 stream=mix(mix(ember,mag,.18+.21*abs(k)),inversion,plasmaMode);
            stream=mix(stream,ice,smoothstep(.61,1.04,mode+.067*family));
            vec3 hot=mix(stream,vec3(1.0,.85,.69),spark*(.28+.26*hats));
            col+=visibility*(hot*wire*luminous
                +stream*exp(-best/(thick*3.4))*(.075+.14*spark)*(.48+.52*thinRoot));
        }
    }
    gl_FragColor=finish(col);
}
