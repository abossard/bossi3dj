/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A gas refinery floats above an illuminated cloud sea; the camera rolls beneath its suspended storm city.",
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

vec3 skybed(vec2 p,float t,float storm){
    float h=clamp(.48+p.y*.9,0.,1.);
    vec3 col=mix(mix(vec3(.99,.62,.37),vec3(.24,.26,.42),h),mix(vec3(.25,.29,.34),vec3(.042,.080,.17),h),storm);
    vec2 sun=p-vec2(.47,.135);float sd=length(sun);
    col+=mix(vec3(.54,.31,.13),vec3(.092,.12,.14),storm)*(.28*exp(-sd*6.)+.64*ink(sd-.045));
    for(int i=0;i<5;i++){
        float j=float(i),scale=1.43+.79*j;
        vec2 u=vec2(p.x*scale-.008*t*(1.+.29*j)+j*13.,p.y*(3.9+j*.47)+j*4.);
        float rolling=field(u+vec2(.36*grain(u*.73),.15*cos(u.x)));
        float surface=-.008-j*.069+(.051+j*.013)*sin(1.3*p.x+.6*j)+(.13+j*.013)*(rolling-.45);
        float z=surface-p.y;
        float vapor=smoothstep(-.029-.008*j,.041,z);
        float billow=field(u*2.4+rolling*3.);float silver=exp(-max(0.,z)*(.98-j*.07)*22.);
        vec3 body=mix(vec3(.30,.24,.32),vec3(.91,.63,.47),clamp(.52*billow+.54*silver,0.,1.));
        body=mix(body,mix(vec3(.075,.095,.17),vec3(.42,.50,.56),silver*.66+billow*.31),storm);
        col=mix(col,body,vapor*(.93-.08*j));
    }
    return col;
}
void refinery(inout vec3 col,vec2 q,float s,float distant,float o){
    q/=s;
    // Open the docking saucer from a compact vertical spindle into a broad
    // city deck. Towers and the below-deck mooring spine travel with the rim.
    q.x/=mix(.64,1.36,structure);
    q.y/=mix(.83,1.17,structure);
    float x=q.x,y=q.y;
    float halfDeck=.34+.052*structure;
    float radial=abs(x)/halfDeck;
    float roof=.044*sqrt(max(0.,1.-radial*radial));
    float belly=-.018-.17*pow(max(0.,1.-radial),1.55);
    float plate=max(abs(x)-halfDeck,max(y-roof,belly-y));
    float drum=max(abs(x)-.081,max(y-.08,-y-.201));
    float keel=.16+.38*structure;
    float pendant=max(abs(x)-(.011+.044*clamp((y+keel)/.17,0.,1.)),max(y+.129,-keel-y));
    float shell=min(plate,min(drum,pendant));
    float ridges=cos(32.*atan(x,.11)+2.*y);
    float side=smoothstep(-.32,.12,x);
    vec3 bronze=mix(vec3(.13,.096,.13),vec3(.78,.52,.33),.14+.71*side);
    bronze*=.71+.24*field(q*vec2(28.,66.))+.053*ridges;
    float daylight=ink(-y)*ink(y-roof);
    bronze=mix(bronze,vec3(.87,.73,.57)*(.75+.25*side),.62*daylight);
    float strake=line(y+.014+.012*(1.-radial*radial),.0033)+line(y+.035+.017*(1.-radial),.0024);
    bronze+=vec3(.32,.26,.21)*strake;
    vec2 panes=vec2((x+.03*y)*88.,y*111.);float lit=step(.32,hash(floor(panes)));
    bronze+=dye(vec3(.90,.64,.28),accentHue)*lit*ink(rect(fract(panes)-.5,vec2(.26,.12)))*step(y,-.018)*(.25+.43*energy);
    vec3 cold=vec3(.58,.76,.91)*line(y-belly-.010,.0037)*(.55+.45*hats);
    bronze+=cold*(o+.13);
    float shaft=min(rect(q-vec2(-.075,.091),vec2(.016,.059)),rect(q-vec2(-.073,.165),vec2(.0037,.058)));
    for(int i=0;i<7;i++){
        float k=float(i),u=hash(vec2(k,2.));float xx=-.23+.064*k+.016*u;
        float top=.047+.037*u+.028*o+.012*structure;
        shaft=min(shaft,rect(q-vec2(xx,top*.55+.020),vec2(.004+.008*u,top*.5)));
    }
    float port=min(rect(q-vec2(.132,.049),vec2(.049,.014)),length((q-vec2(.132,.059))*vec2(1.,2.1))-.048);
    float flare=line(x-.005*sin(32.*y+.5*motionClock),.0035)*smoothstep(-.48,-.34,y)*step(y,-.32);
    // Vapor leaves the raised port under pressure. The plume rolls away from its
    // mouth, curls up in the slipstream, then disappears behind the near rim.
    vec2 jet=q-vec2(.132,.076);
    float reach=max(0.,jet.x);
    float run=reach*18.-3.55*motionClock;
    float fade=smoothstep(-.007,.045,jet.x)*(1.-smoothstep(.24,.54,reach));
    float wobble=sin(run)*(.009+.045*reach)+.013*sin(1.81*run+.8);
    float mid=.215*reach+.029*sin(reach*7.)+wobble*smoothstep(0.,.11,reach);
    float plumeWidth=.010+.145*reach;
    float section=(jet.y-mid)/plumeWidth;
    float eddy=grain(vec2(7.9*reach-.78*motionClock,1.4*section));
    float vapor=exp(-section*section*1.15)*fade*(.26+.69*eddy);
    float rim=exp(-pow((jet.y-mid-.80*plumeWidth)/(.006+.27*plumeWidth),2.))*fade;
    vec3 mist=mix(vec3(.90,.71,.57),vec3(.44,.61,.74),o);
    col=mix(col,dye(mist,bodyHue),(.72*vapor+.35*rim*(.4+.6*eddy))*(1.-distant));
    float cover=ink(min(shell,min(shaft,port))*s);
    vec3 surface=mix(dye(bronze,bodyHue),vec3(.48,.43,.44),distant*.46);
    col=mix(col,surface,cover*(1.-.17*distant));col+=vec3(.33,.61,.72)*flare*(.23+.5*bass);
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;float t=motionClock,o=smoothstep(.07,.96,opposite);
    float roll=3.141593*o+.015*sin(t*.17);vec2 w=spin(roll)*p;
    vec2 wind=vec2(.017*sin(t*.083),.013*cos(t*.13));
    vec3 c=dye(skybed(w+wind,t,o),bodyHue);
    refinery(c,w-vec2(.56,.041+.011*sin(t*.21)),.31,.97,o);
    refinery(c,w-vec2(-.64,.037),.23,.90,o);
    vec2 center=vec2(-.14+.13*o+.012*sin(.22*t),.087+.057*o+.006*bass+.097*(structure-.5));
    refinery(c,w-center,.96+.18*shape,0.,o);
    // A convoy passes behind the closest vapour, giving the platform scale.
    for(int i=0;i<3;i++){
        float f=float(i);vec2 q=w-vec2(mod(t*.025+.13*f,1.5)-.75,-.028+.014*f+.035*width+.019*kick*(1.-.23*f));
        float pod=min(length(q*vec2(.45,1.))-.004,rect(q-vec2(.001,.004),vec2(.006,.003)));
        c=mix(c,vec3(.18,.17,.22),ink(pod));c+=dye(vec3(.76,.46,.19),accentHue)*ink(length(q-vec2(-.009-.005*kick,0))-(.0018+.0033*kick));
    }
    float cloud=field(vec2(w.x*3.2-.031*t,w.y*8.1))+.065*sin(w.x*4.);
    float nearBank=smoothstep(.40,.72,cloud+.73*(-w.y-.24)+.36*sin(3.14159*o));
    vec3 mist=mix(vec3(.74,.51,.43),vec3(.18,.24,.34),o)*(.59+.67*cloud);
    c=mix(c,dye(mist,bodyHue),nearBank*.61);
    float fork=seg(w,vec2(.51,-.29),vec2(.48,-.115))+.002*sin(w.y*70.);
    c+=vec3(.46,.54,.68)*o*snare*exp(-abs(fork)*165.);
    c+=vec3(.020,.016,.016)*(field(w*47.)-.5)*detail;
    gl_FragColor=vec4(clamp(c,0.,1.),1.);
}
