/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "A spillway beneath a broken concrete portal. The portal opens into two displaced banks of basalt above a copper-bearing fault.",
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


// Each casting is a convex solid. The wet channel reflects a second view of
// the same solids. At full Opposite the footings meet along a continuous fault.
struct Surface {
    float distance;
    vec3 normal;
    float material;
    float course;
    vec3 local;
};

vec3 tint(float hue, float saturation) {
    vec3 ramps = clamp(abs(fract(hue + vec3(0.0, 0.66667, 0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return mix(vec3(1.0),ramps*ramps*(3.0-2.0*ramps),saturation);
}

float grain(vec2 v) {
    vec2 q=fract(v*vec2(0.1031,0.1137));
    q+=dot(q,q.yx+19.19);
    return fract((q.x+q.y)*q.x);
}

float mineral(vec2 v) {
    vec2 cell=floor(v), f=fract(v);
    vec2 corner=f.x>f.y ? vec2(1.0,0.0) : vec2(0.0,1.0);
    return grain(cell)*(1.0-max(f.x,f.y))+grain(cell+corner)*abs(f.x-f.y)+grain(cell+1.0)*min(f.x,f.y);
}

// Constant slope within one cleavage facet. Adjacent triangles share their
// edge heights; the change of normal is a physical fold rather than a grid line.
vec2 cleavageSlope(vec2 v) {
    vec2 cell=floor(v), f=fract(v);
    float a=grain(cell), b=grain(cell+1.0);
    bool lower=f.x>f.y;
    float m=grain(cell+(lower ? vec2(1.0,0.0) : vec2(0.0,1.0)));
    return lower ? vec2(m-a,b-m) : vec2(b-m,m-a);
}

float crossBreak(vec3 p) {
    return p.z-0.39*p.x-0.15*p.y-0.70;
}

// Intersect a plane with a running ray interval. The normal at the furthest
// entrance is the visible facet. Clipping the corners produces real return faces.
void clipFace(vec3 o, vec3 d, vec3 n, float bound, inout float enter, inout float leave, inout vec3 normal) {
    float denom=dot(n,d), h=bound-dot(n,o);
    if(abs(denom)<0.00001) {
        if(h<0.0) leave=-1.0;
    } else {
        float t=h/denom;
        if(denom<0.0) {
            if(t>enter) { enter=t; normal=n; }
        } else leave=min(leave,t);
    }
}

void block(vec3 ro, vec3 rd, vec3 center, vec3 halfSize, vec3 shear,
           vec3 bevel, float cut, float mat, float bay, inout Surface hit) {
    vec3 o=ro-center, d=rd;
    o.y-=shear.y*o.x+shear.z*o.z;
    d.y-=shear.y*d.x+shear.z*d.z;
    o.x-=shear.x*o.z;
    d.x-=shear.x*d.z;
    vec3 reciprocal=mix(vec3(-1.0),vec3(1.0),step(vec3(0.0),d))/max(abs(d),vec3(0.000001));
    vec3 t0=(-halfSize-o)*reciprocal, t1=(halfSize-o)*reciprocal;
    vec3 nearT=min(t0,t1), farT=max(t0,t1);
    float enter=max(nearT.x,max(nearT.y,nearT.z)), leave=min(farT.x,min(farT.y,farT.z));
    if(enter>leave || enter>=hit.distance || leave<=0.001) return;
    vec3 n=nearT.y>nearT.x && nearT.y>nearT.z ? vec3(0.0,-sign(d.y),0.0) :
           nearT.x>nearT.z ? vec3(-sign(d.x),0.0,0.0) : vec3(0.0,0.0,-sign(d.z));
    clipFace(o,d,bevel,dot(abs(bevel),halfSize)-cut,enter,leave,n);
    vec3 heel=vec3(bevel.x*0.77,-0.70,0.30);
    clipFace(o,d,heel,dot(abs(heel),halfSize)-cut*0.41,enter,leave,n);
    if(opposite>0.10) {
        vec3 joint=vec3(0.46*bevel.x,0.94,0.71);
        float cleavage=smoothstep(0.10,0.93,opposite)*(0.95+0.35*sin(1.3*bay+center.x));
        clipFace(o,d,joint,dot(abs(joint),halfSize)-cleavage,enter,leave,n);
    }
    // Two halves of the hanging beds are physically separated by a cross-fault.
    // Transform the geological plane into the sheared coordinates of this block.
    if(mat>=6.0 && mat<8.0) {
        float bank=fract(mat)<0.2 ? 1.0 : -1.0;
        vec3 plane=vec3(-0.39-0.15*shear.y,-0.15,1.0);
        plane.z+=shear.x*plane.x-0.15*shear.z;
        clipFace(o,d,bank*plane,-bank*crossBreak(center)-0.12,enter,leave,n);
    }
    if(enter>0.001 && enter<leave && enter<hit.distance) {
        hit.distance=enter;
        hit.normal=normalize(vec3(n.x-shear.y*n.y,n.y,n.z-shear.x*n.x-shear.z*n.y));
        hit.material=mat; hit.course=bay; hit.local=o+d*enter;
    }
}

// Shared vertices on neighboring benches keep the void connected for every
// Opposite position, even where a projecting buttress hides it from the eye.
float faultStation(float k) {
    return 0.38*k + 1.09*sin(k*1.74-0.90) + 0.42*sin(k*3.73+1.79);
}

float faultLine(float z) {
    float k=(z+2.75)/4.8;
    return mix(faultStation(floor(k)),faultStation(floor(k)+1.0),fract(k));
}

float pressure(float z) {
    // The falling edge of a kick moves the pressure front away from the viewer.
    // The front spends most of its time in shadow between actual bay stations.
    float strength=smoothstep(0.015,0.40,kick);
    float front=-2.5+23.0*(1.0-smoothstep(0.035,0.94,kick));
    float q=(z-front)/(1.35+0.85*bass);
    return strength*exp(-q*q);
}

Surface structure(vec3 ro,vec3 rd,float quarry,float limit) {
    Surface hit=Surface(limit,vec3(0.0,0.0,-1.0),0.0,0.0,vec3(0.0));
    for(int j=0;j<6;j++) {
        float k=float(j), z=-0.35+4.8*k;
        float f0=faultStation(k), f1=faultStation(k+1.0);
        float shear=(f1-f0)/4.8, center=0.5*(f0+f1);
        for(int s=0;s<2;s++) {
            float side=s==0 ? -1.0 : 1.0;
            float shift=sin(2.12*k+1.45*side);
            float xHall=side*(3.92+0.42*shift);
            float xRock=center+side*(4.72+0.21*shift+0.19*width);
            float halfX=mix(1.37,3.94,quarry);
            float halfY=mix(2.40+0.44*shift,1.24+0.38*shift+(side<0.0?0.1:0.49),quarry);
            float halfZ=mix(0.91+0.13*shift,2.405,quarry);
            vec3 base=vec3(mix(xHall,xRock,quarry),halfY-0.08,z+(1.0-quarry)*side*0.31);
            vec3 tilt=vec3(mix(0.10*side,shear,quarry),quarry*side*(0.16+0.09*shift),0.13*quarry*shift);
            vec3 bevel=vec3(-side,0.8,-0.58);
            if(j==0 && s==0 && quarry>0.10) {
                // A massive lower bed supports a projecting ferruginous lens and
                // a much thinner, slipped cap. Hanging pieces expose true soffits.
                float split=smoothstep(0.10,0.92,quarry);
                float fullTop=2.0*halfY;
                halfY*=1.0-0.53*split;
                base.y=halfY-0.08;
                for(int layer=0;layer<2;layer++) {
                    float l=float(layer);
                    vec3 shelf=vec3(halfX-(0.47+0.20*l)*split,
                                    max(0.025,(0.37-0.17*l)*split),
                                    halfZ-(0.13+0.23*l)*split);
                    vec3 ledge=base+vec3((0.86+0.60*l)*split,0.0,(0.08-0.20*l)*split);
                    ledge.y=mix(0.47*fullTop,fullTop*(0.69+0.21*l),split);
                    vec3 skew=tilt+split*vec3(-0.13+0.24*l,0.18-0.20*l,0.12-0.20*l);
                    for(int piece=0;piece<2;piece++) {
                        vec3 slip=split*float(piece)*vec3(-0.21,-0.19+0.12*l,0.14);
                        block(ro,rd,ledge+slip,shelf,skew,
                              vec3(1.0,0.99-0.17*l,-0.86+0.15*l),
                              0.49+0.36*l,6.0+l+0.5*float(piece),k,hit);
                    }
                }
                // A fallen blade leans against the face; two much shorter
                // splinters wedge underneath, leaving triangular pockets of air.
                for(int chip=0;chip<3;chip++) {
                    float c=float(chip);
                    float zChip=-1.79+1.43*c;
                    float high=(chip==0 ? 1.39 : (chip==1 ? 0.63 : 0.97))*split;
                    vec3 foot=vec3(faultLine(zChip)-0.57-0.17*c,high*0.69,zChip);
                    foot.x-=4.1*(1.0-split);
                    block(ro,rd,foot,vec3(0.46-0.08*c,high+0.02,0.57-0.12*c),
                          vec3(0.53-0.43*c,0.64-0.22*c,-0.35+0.24*c),
                          vec3(0.88,1.0,-0.84),0.48,8.0+c*0.1,k,hit);
                }
            }
            block(ro,rd,base,vec3(halfX,halfY,halfZ),tilt,bevel,mix(0.65,1.24,quarry),1.0,k,hit);
            // Deep stepped footings are visible through the open bays in the hall.
            // The same lifts of stone become displaced bedding in the cut.
            vec3 toe=vec3(base.x+side*mix(0.45,-0.14,quarry),0.34+0.10*shift,z+0.05);
            block(ro,rd,toe,vec3(halfX+0.27,0.43,halfZ+0.16*(1.0-quarry)),
                  tilt*vec3(1.0,0.65,0.40),bevel,0.35,2.0,k,hit);
        }
        // There is no repeated tunnel profile. The first corbel stops above an
        // empty seat; alternate downstream lintels carry the load from either bank.
        float side=mod(k,3.0)<1.5 ? -1.0 : 1.0;
        float reach=(j==0 ? 2.66 : 1.78+0.35*cos(k))*(1.0-0.80*quarry);
        float raised=mix(4.53+0.66*sin(k*1.4),2.63+0.56*cos(k*1.7),quarry);
        float centerX=mix(side*(3.52-reach*0.37),center+side*3.62,quarry);
        block(ro,rd,vec3(centerX,raised,z-0.17),vec3(reach,0.87-0.27*quarry,1.11+0.71*quarry),
              vec3(0.12*side+quarry*shear,side*(0.16+0.15*quarry),-0.07),
              vec3(-side,-0.83,-0.45),0.79,3.0,k,hit);
        // A narrow set-back cheek catches light behind the main crossing.
        if(j==1 || j==3 || j==5) {
            float across=mix(2.99,1.39,quarry);
            block(ro,rd,vec3(-side*(3.65-across*0.53)+quarry*center,raised+0.68,z+1.16),
                  vec3(across,0.52,0.60+quarry*0.2),vec3(0.0,-side*0.08,0.08),
                  vec3(side,-0.69,-0.35),0.69,3.0,k,hit);
        }
    }
    // A single mid-hall gate seen past the near black pier. Its skewed return
    // is a broad second face. The ivory register follows both faces and the wet floor.
    float lift=1.0-smoothstep(0.36,0.91,quarry);
    if(lift>0.001) {
        block(ro,rd,vec3(-2.61,1.97*lift-0.11,3.52),vec3(2.21,1.94*lift,1.50),
              vec3(0.82,0.024,-0.04),vec3(0.70,0.43,-0.83),0.38,4.0,1.0,hit);
    }
    return hit;
}

vec3 atmosphere(vec3 rd,float quarry) {
    vec3 air=tint(bodyHue+0.566,0.62);
    float horizon=exp(-abs(rd.y-0.055)*5.5);
    return air*(0.026+0.118*horizon+0.050*max(rd.y,0.0)) + vec3(0.009,0.010,0.014);
}

vec3 backdrop(vec3 ro,vec3 rd,float quarry) {
    vec3 air=atmosphere(rd,quarry);
    if(rd.z<=0.025) return air;
    float t=(28.5-ro.z)/rd.z;
    if(t<=0.0) return air;
    vec2 p=ro.xy+rd.xy*t;
    float lintel=8.8+0.55*sin(p.x*0.41)+0.19*abs(mod(p.x+0.4,2.4)-1.2);
    vec3 farStone=tint(bodyHue+0.592,0.43)*(0.113+0.053*mineral(p*0.31));
    float jamb=mix(1.91,0.84,quarry);
    float door=max(abs(p.x-jamb)-mix(0.51,0.70,quarry),abs(p.y-2.53)-1.54);
    float bevel=max(abs(p.x-jamb)-mix(0.86,1.15,quarry),abs(p.y-2.53)-1.95);
    float gate=1.0-smoothstep(-0.01,0.10,door);
    vec3 amber=tint(accentHue+0.075,0.73);
    farStone+=amber*(mix(0.92,0.72,quarry)*gate+0.14*exp(-1.3*max(bevel,0.0)));
    farStone*=0.76+0.24*smoothstep(-0.10,0.16,p.x-0.27*p.y+0.61);
    return mix(farStone,air,smoothstep(lintel-0.03,lintel+0.03,p.y));
}

vec3 casting(Surface hit,vec3 ro,vec3 rd,float quarry) {
    vec3 p=ro+rd*hit.distance, n=hit.normal;
    vec2 uv=abs(n.y)>0.68 ? p.xz : (abs(n.z)>0.70 ? p.xy : vec2(p.z,p.y));
    vec3 geometryNormal=n;
    vec3 tangent=normalize(abs(n.y)>0.64 ? cross(vec3(0.0,0.0,1.0),n) : cross(vec3(0.0,1.0,0.0),n));
    vec3 bitangent=cross(n,tangent);
    vec2 folds=cleavageSlope(uv*vec2(1.40,2.65)+0.54*hit.course);
    vec2 spalls=cleavageSlope(uv*vec2(5.35,6.61)+vec2(7.17,1.51));
    vec2 rough=0.38*folds+(0.07+0.14*detail)*spalls;
    n=normalize(n+quarry*(rough.x*tangent+rough.y*bitangent));
    vec3 cold=tint(bodyHue+0.59,0.45), ochre=tint(accentHue+0.068,0.72);
    float macro=mineral(uv*vec2(0.61,0.41)+hit.course*0.74);
    float fine=mineral(uv*vec2(8.6,11.0));
    float layer=p.y+0.117*p.x+0.088*p.z+0.20*macro;
    float seam=abs(fract(layer*(1.2+0.31*detail))-0.5);
    float aa=clamp(fwidth(layer)*1.1,0.01,0.26);
    float bed=1.0-smoothstep(0.020,0.026+aa,seam);
    float joint=min(abs(fract((uv.x+0.27)*0.72)-0.5),abs(fract((uv.y+0.19)*0.85)-0.5));
    float castingLines=1.0-smoothstep(0.0006,0.003+min(0.12,fwidth(uv.x)+fwidth(uv.y))*0.46,joint);
    float pressureFront=pressure(p.z);
    float openSky=max(0.0,dot(n,normalize(vec3(-0.62,0.88,-0.28))));
    float rake=max(0.0,dot(n,normalize(vec3(0.86,0.32,-0.41))));
    // Alternating gaps in the distant service deck admit shafts across specific
    // courses. The footprint and normal change at the two ends of each casting.
    float aperture=abs(mod(p.z+0.54*p.x-0.47*p.y+1.2,10.6)-5.3);
    float sun=1.0-smoothstep(0.62,2.10,aperture);
    float contact=smoothstep(-0.28,1.25,p.y+0.14*macro);
    float albedo=0.72+0.31*macro+0.071*detail*(fine-0.5);
    albedo*=1.0-mix(castingLines*0.23,bed*(0.08+0.10*detail),quarry);
    if(hit.material>1.5 && hit.material<2.5) albedo*=0.71;
    vec3 c=cold*(0.052+0.167*openSky+0.039*max(0.0,n.y))*(0.64+0.36*contact);
    c+=ochre*(0.034+0.48*sun+0.34*pressureFront)*rake;
    c+=mix(cold,ochre,0.34)*(0.035+0.102*sun+0.085*quarry)*(0.5+0.5*n.y);
    if(hit.material>2.5 && hit.material<3.5) c*=0.85+0.22*max(-n.z,0.0);
    // One rectangular louver, mounted above the sluice on the east bank.
    // The same incident cone crosses front, chamfer, and recessed return at
    // different angles. The shutter's lower edge cuts the beam above the lens.
    vec3 lightPoint=mix(vec3(1.55,4.9,-3.5),vec3(-3.6,7.7,0.3),quarry);
    vec3 beamAxis=normalize(mix(vec3(-0.78,-0.34,0.53),vec3(0.51,-0.75,0.38),quarry));
    vec3 toLight=lightPoint-p;
    float range2=dot(toLight,toLight);
    vec3 lightDirection=toLight*inversesqrt(max(0.001,range2));
    float cone=smoothstep(0.72,0.955,dot(beamAxis,-lightDirection));
    float shutter=smoothstep(-0.07,0.19,p.y-(0.39+0.35*p.x-0.08*p.z));
    float lantern=cone*shutter*max(dot(n,lightDirection),0.0)/(1.0+0.024*range2);
    vec3 lamp=mix(mix(ochre,vec3(1.0,0.89,0.70),0.42),tint(bodyHue+0.555,0.30),quarry);
    c+=lamp*lantern*(0.94+0.33*pressureFront+0.12*snare);
    // A second shutter opens over the loaded gate as sub energy rises. Its
    // oblique footprint crosses the pier and its return; the same material
    // calculation is called for the reflected ray on the wet floor.
    float load=smoothstep(0.08,0.88,bass);
    float gateBand=p.y-0.28*p.x-0.085*p.z-(1.20+1.14*load);
    float grazing=1.0-smoothstep(0.21,0.96,abs(gateBand));
    float gateSide=(0.35+0.65*max(0.0,dot(geometryNormal,normalize(vec3(0.56,0.28,-0.84)))));
    vec3 honey=mix(ochre,vec3(0.98,0.84,0.67),0.30);
    c+=honey*grazing*gateSide*(1.0-quarry)*load*(0.21+0.18*energy);

    // A rust tide mark runs around corners in world height. Tie sockets establish
    // scale high on the otherwise uninterrupted foreground casting.
    vec2 ties=fract(uv*vec2(0.77,0.88)+vec2(0.12,0.39))-0.5;
    float socket=1.0-smoothstep(0.018,0.031+aa*0.16,length(ties));
    albedo*=1.0-0.40*socket*(1.0-quarry);
    float tide=exp(-4.0*abs(p.y-0.61-0.083*macro));
    c+=ochre*tide*(0.12+0.21*pressureFront)*(1.0-abs(n.y));
    vec3 halfway=normalize(-rd+normalize(vec3(0.82,0.65,-0.32)));
    c+=mix(cold,ochre,0.31)*pow(max(dot(n,halfway),0.0),22.0)*(0.09+0.23*sun+0.13*snare);
    float faultBounce=exp(-0.76*abs(p.x-faultLine(p.z)))*exp(-0.67*p.y);
    c+=ochre*quarry*faultBounce*(0.23+0.66*pressureFront);
    // A single bed of pale feldspar dips through both terraces. The hanging
    // wall slipped vertically; its outcrop lines up again at the next station.
    float geode=layer+0.30*mineral(p.xz*0.61)+0.16*sin(p.z*0.87);
    float throwHeight=p.x<faultLine(p.z) ? 1.12 : 1.69;
    float intrusion=1.0-smoothstep(0.024,0.069+aa,abs(geode-throwHeight));
    c+=mix(cold,ochre,0.34)*quarry*intrusion*(0.06+0.13*openSky+0.15*lantern);
    if(hit.material>=6.0 && hit.material<8.0) {
        bool cap=hit.material>=7.0;
        c*=cap ? vec3(0.65,0.74,0.86) : vec3(1.22,0.83,0.64);
        c*=0.34+0.66*smoothstep(-0.70,-0.04,geometryNormal.y);
        c+=cold*max(0.0,folds.x+0.36*folds.y)*(cap ? 0.18 : 0.10);
    }
    if(hit.material>=8.0) {
        float exposed=0.5+0.5*dot(geometryNormal,normalize(vec3(0.85,0.42,-0.61)));
        c*=0.27+1.05*exposed;
        c+=ochre*0.15*exposed;
    }
    // The hot break is wider on fresh splinter faces, thinner on the oxide
    // crust. It continues out of the near bench into the submerged main fault.
    float broken=crossBreak(p)+0.18*(mineral(p.xz*1.74+p.y)-0.5);
    float west=smoothstep(-1.14,-0.24,faultLine(p.z)-p.x);
    float reach=west*(1.0-smoothstep(3.5,6.0,faultLine(p.z)-p.x));
    float ember=exp(-abs(broken)*(6.0+2.0*macro));
    float cutFace=abs(dot(geometryNormal,normalize(vec3(-0.39,-0.15,1.0))));
    float hot=0.71*ember+0.50*smoothstep(0.86,0.99,cutFace)*exp(-abs(broken)*1.85);
    c+=mix(ochre,vec3(1.0,0.67,0.32),0.31)*quarry*reach*hot*(0.63+0.53*pressureFront);
    if(hit.course>=2.0 && hit.course<4.0) c*=mix(0.19,1.0,quarry);
    if(hit.course<0.5 && p.x<0.0) {
        float front=smoothstep(0.61,0.92,-geometryNormal.z);
        c*=1.0-(1.0-quarry)*front*0.69;
    }
    if(hit.material==4.0) {
        float face=clamp(0.64+0.35*(-geometryNormal.z)-0.12*geometryNormal.x,0.40,1.0);
        float bandAxis=p.y-2.32-0.12*p.x-0.045*p.z;
        float soften=clamp(fwidth(bandAxis)*0.8,0.015,0.10);
        float feather=smoothstep(-0.75,0.54,p.x+0.08*(p.z-3.52));
        float bandWidth=mix(0.41,0.20,feather);
        float shutter=1.0-smoothstep(0.78,1.0,feather);
        float ivory=shutter*(1.0-smoothstep(bandWidth-soften,bandWidth+soften,abs(bandAxis)));
        vec3 phosphor=mix(vec3(0.99,0.955,0.86),tint(accentHue+0.109,0.25),0.27);
        c=mix(c*0.46,phosphor*face*(0.95+0.10*pressureFront),ivory);
        // The lip of the gate housing picks up a narrow counter-reflection.
        c+=phosphor*0.08*shutter*exp(-13.0*abs(bandAxis+bandWidth+0.13));
        albedo=mix(albedo,0.94+0.055*macro,ivory);
    }
    return mix(c*albedo,atmosphere(rd,quarry),0.32*(1.0-exp(-0.046*hit.distance)));
}

vec3 water(vec3 p,vec3 rd,float quarry) {
    float swell=pressure(p.z);
    float phase=3.7*p.z+0.58*p.x-0.38*motionClock+0.62*bass;
    float ripple=sin(phase+1.4*mineral(p.xz*0.82));
    float shortWave=sin(8.7*p.z+3.1*p.x-0.83*motionClock);
    vec3 n=normalize(vec3(0.006*ripple+0.010*swell,1.0,
                          (0.019+0.022*swell+0.009*bass)*ripple+(0.005+0.004*hats)*shortWave));
    vec3 reflected=reflect(rd,n);
    vec3 start=p+vec3(0.0,0.012,0.0);
    Surface mirrored=structure(start,reflected,quarry,90.0);
    vec3 image=mirrored.material>0.5 ? casting(mirrored,start,reflected,quarry) : backdrop(start,reflected,quarry);
    float fresnel=pow(1.0-clamp(dot(-rd,n),0.0,1.0),3.0);
    float bed=mineral(p.xz*vec2(1.38,0.52));
    if(mirrored.material==4.0) {
        // Only occasional water facets return the narrow register to the eye.
        // Its broken impression is still located by the gate's reflected ray.
        float crests=sin(15.6*p.z+2.4*mineral(p.xz*vec2(2.3,0.68))-0.74*motionClock);
        float shards=smoothstep(-0.09,0.70,crests)*(0.49+0.51*bed);
        image*=0.14+0.51*shards;
    }
    vec3 result=image*(0.39+0.49*fresnel)+tint(bodyHue+0.54,0.74)*(0.028+0.029*bed);
    float offset=p.x-faultLine(p.z);
    float ore=exp(-abs(offset+0.16*mineral(p.xz*1.41))*(3.0+1.25*shape));
    float rift=smoothstep(0.32,0.85,quarry);
    float lateral=exp(-6.0*abs(crossBreak(p)+0.11*mineral(p.xz*2.1)));
    lateral*=smoothstep(-0.45,0.15,-offset)*(1.0-smoothstep(1.2,3.6,-offset));
    float copper=(ore+0.75*lateral)*rift*(0.27+0.21*bed+0.59*swell);
    float standing=abs(p.z-(-2.5+23.0*(1.0-smoothstep(0.035,0.94,kick))));
    float bankSlap=exp(-standing*standing*3.0)*smoothstep(0.028,0.39,kick)
                  *(0.23+0.64*smoothstep(-0.1,0.88,ripple));
    return result+tint(accentHue+0.076,0.73)*(copper+bankSlap*(0.135+0.08*energy));
}

// Open-pit benches. Every tread and exposed rear face is a ray intersection.
// The seven-sided rim expands by a different amount at each digging level.
float rawFace(vec2 n,vec2 p,float k,float side) {
    float biased=.28*sin(1.73*side+.50*k)+.16*cos(side*.91-1.19*k);
    return dot(n,p)-(2.03+1.10*k+biased);
}
vec2 pitPoint(vec3 p) {return vec2((p.x-.74)-.23*(p.z-4.18),(p.z-4.18)*1.05);}
float pitHeight(float i) {
    return -4.95+1.21*i+.073*i*i;
}
// Surrounding spoil fans and beds run past the camera. Keep the shoulder flat
// where it meets the upper cut. Further back, scree gives way to bedding ridges.
float rimGround(vec2 q) {
    float outward=smoothstep(6.7,9.4,length(q));
    float sweep=q.y*.35+.61*sin(.26*q.x)+.24*sin(.53*q.x);
    float bedding=mineral(q*.27)+.34*mineral(q*.91+.73);
    float spoil=.31*sin(sweep)+.69*bedding-.30;
    float far=smoothstep(8.3,17.0,q.y+.18*q.x);
    float ridge=1.45+3.7*pow(.5+.5*cos(sweep+1.9*bedding),3.);
    return pitHeight(5.)+outward*(spoil+far*ridge);
}
float planeY(vec3 p) {return p.y-.037*(p.z-4.18)+.026*(p.x-.74);}
vec3 faceLight(vec3 p,vec3 norm,float tier,float mat,float dist,vec3 ray,float t) {
    vec3 N=normalize(norm);
    bool horizontal=N.y>.72;
    vec2 uv=horizontal?p.xz:vec2(abs(N.x)>.67?p.z:p.x,p.y);
    float bed=planeY(p)+.16*sin(p.z*.78+p.x*.21)+.14*mineral(p.xz*.85);
    float shelf=fract(bed*1.52+.23*sin(p.z*.69)+.22*mineral(uv*1.8));
    float coarse=mineral(uv*1.36+vec2(5.2,.0));
    float gravel=mineral(uv*11.3+coarse);
    vec2 slope=cleavageSlope(uv*(horizontal?3.1:1.8));
    vec3 normal=normalize(N+vec3(slope.x*.24,.18*slope.y,slope.y*.19));
    float rake=max(0.,dot(normal,normalize(vec3(-.33,.58,-.71))));
    vec3 blue=tint(.573+bodyHue,.51),rust=tint(.068+accentHue,.65);
    vec3 basalt=mix(blue*.25,rust*.47,smoothstep(.33,.81,coarse));
    float darkBed=1.-smoothstep(.045,.31,shelf);
    float seam=exp(-abs(shelf-.54)*34.)*smoothstep(.21,.52,coarse);
    float near=1.-smoothstep(-1.,4.6,p.z);
    float wallShade=(horizontal?.88:.56)+.18*gravel;
    float back=smoothstep(3.0,11.5,p.z);
    float lightWindow=smoothstep(-.5,2.8,p.x+.72*p.y+1.34)*back;
    float notch=horizontal?0.:exp(-abs(fract((uv.x+.11*sin(3.3*uv.y)+coarse*.16)*2.7)-.5)*21.);
    vec3 c=basalt*(.36+.92*rake)*wallShade*(.71+.31*coarse+.21*gravel);
    c*=1.-.31*darkBed-.19*notch;
    c+=rust*seam*(.12+.46*lightWindow)*(.52+.48*detail);
    c+=mix(vec3(.89,.72,.51),rust,.37)*lightWindow*(.20+.47*rake)*(.66+.34*coarse);
    // The upper back wall catches a narrow diagonal cut of late sun.
    float shaft=p.x+.48*p.y-.30*p.z+2.0+.33*bass;
    c+=mix(vec3(.89,.75,.61),rust,.25)*back*exp(-shaft*shaft*.092)*(.22+.44*rake)*(.65+.32*gravel);
    // Darken the foot of each cut; the narrow bench by the wall remains visible.
    if(mat>0.5 && mat<1.5) {
        float toe=clamp((planeY(p)-pitHeight(tier))/1.63,0.,1.);
        c*=.57+.43*smoothstep(.0,.64,toe);
    }
    if(mat>=2. && mat<3.) {
        c*=mix(.29,.75,smoothstep(.08,.90,N.y));
        c+=blue*.082*gravel+rust*.082*seam;
    }
    if(mat>3. && mat<4.) c=mix(blue*.10,rust*.58,gravel)*(.42+.86*rake);
    if(mat>3.95) {
        float shingle=mineral(p.xz*3.3+vec2(1.2,3.3));
        float chip=mineral(p.xz*19.7+shingle*2.);
        float dip=p.z*.43+p.x*.29+.38*mineral(p.xz*.63);
        float row=abs(fract(dip)-.53);
        float seamrock=exp(-row*14.);
        float rut=abs(p.x+.47*p.z-3.3);
        float track=1.-smoothstep(.045,.13,abs(rut-.36));
        float warm=back*(.4+.6*coarse);
        c=mix(blue*.23,rust*.67,warm+.15*shingle)*(.36+.58*rake)*(.62+.55*shingle+.29*chip);
        c+=mix(blue,rust,.41)*(.032+.14*seamrock)*(.4+.6*shingle);
        c*=1.-.29*track;
    }
    float travelling=sin(2.3*p.x+.72*p.z-.83*t);
    c+=blue*.025*travelling*snare*(1.-near)*(horizontal?1.:0.);
    vec3 atmosphere=mix(vec3(.095,.116,.133),vec3(.29,.22,.17),back);
    return mix(c,atmosphere,.48*(1.-exp(-dist*.036)));
}
vec3 workingPit(vec2 screen,float t) {
    vec3 eye=vec3(-2.71+.42*sin(.087*t),5.16+.075*cos(.14*t),-5.81+.40*sin(.103*t));
    vec3 target=vec3(.95+.32*width,-.82+.23*shape,4.18);
    vec3 forward=normalize(target-eye),right=normalize(cross(vec3(0.,1.,0.),forward)),up=cross(forward,right);
    vec3 rd=normalize(1.61*forward+screen.x*right+screen.y*up);
    vec2 o=pitPoint(eye),d=vec2(rd.x-.23*rd.z,1.05*rd.z);
    float oy=planeY(eye),dy=rd.y-.037*rd.z+.026*rd.x;
    Surface hit=Surface(100.,vec3(0.,1.,0.),-1.,0.,vec3(0.));
    float innerEnter=1000.,innerLeave=-1000.;
    for(int lift=0;lift<5;++lift){
        float k=float(lift);
        float low=pitHeight(k), high=pitHeight(k+1.);
        float enter=-1000.,leave=1000.;vec2 frontN=vec2(0),rearN=vec2(0);
        for(int s=0;s<7;++s){
            float side=float(s);
            float angle=side*.8975979+.13+.054*sin(2.5*side);
            vec2 n=vec2(cos(angle),sin(angle));
            float nd=dot(n,d);
            if(abs(nd)<.000001)continue;
            float at=-rawFace(n,o,k,side)/nd;
            if(nd<0. && at>enter){enter=at;frontN=n;}
            if(nd>0. && at<leave){leave=at;rearN=n;}
        }
        float oldEnter=innerEnter,oldLeave=innerLeave;
        innerEnter=enter; innerLeave=leave;
        if(enter>leave) continue;
        if(dy<-.0001){
            float ground=(low-oy)/dy;
            bool ring=ground<oldEnter || ground>oldLeave;
            if(ring && ground>0. && ground<hit.distance && ground>=enter && ground<=leave)
                hit=Surface(ground,normalize(vec3(.026,1.,-.037)),0.,k,vec3(0.));
        }
        for(int end=0;end<2;++end){
            float at=end==0?enter:leave;
            float y=oy+dy*at;
            if(y<low || y>high || at<=.001 || at>=hit.distance)continue;
            vec2 n=end==0?frontN:rearN;
            hit=Surface(at,normalize(-vec3(n.x,0.,1.05*n.y-.23*n.x)),1.,k,vec3(0.));
        }
    }
    // The solid exterior is the complement of the outermost excavation.
    // Intersect its continuous ground before the quarry geometry. In particular
    // the camera looks over this surface, and can never see the mine underside.
    float last=0.;
    for(int stepIndex=1;stepIndex<=61;++stepIndex) {
        float j=float(stepIndex),at=.18*j+.030*j*j;
        if(last>=hit.distance)break;
        at=min(at,hit.distance);
        vec2 q=o+d*at;
        if((at<innerEnter || at>innerLeave) && oy+dy*at<=rimGround(q)) {
            float lo=last,hi=at;
            for(int refine=0;refine<6;++refine) {
                float mid=(lo+hi)*.5;
                bool rock=(mid<innerEnter || mid>innerLeave) && oy+dy*mid<=rimGround(o+d*mid);
                if(rock)hi=mid;else lo=mid;
            }
            vec3 wp=eye+rd*hi;vec2 qp=pitPoint(wp);
            float dx=(rimGround(qp+vec2(.032,0))-rimGround(qp-vec2(.032,0)))/.064;
            float dz=(rimGround(qp+vec2(0,.032))-rimGround(qp-vec2(0,.032)))/.064;
            vec3 normal=normalize(vec3(.026-dx,1.,-.037+.23*dx-1.05*dz));
            hit=Surface(hi,normal,4.,5.,vec3(0.));break;
        }
        last=at;
    }
    // An outcrop and its displaced cap have true lateral and underside faces.
    // Their intersection wins in front of the benches and the far wall.
    block(eye,rd,vec3(-4.84,1.41,-2.38),vec3(2.64,1.22,1.46),vec3(.29,-.07,.14),
          vec3(1.,.65,-.63),.43,2.,0.,hit);
    block(eye,rd,vec3(-4.71,2.67,-2.24),vec3(2.72,.24,1.39),vec3(.31,-.08,.12),
          vec3(.83,1.,-.71),.34,2.2,0.,hit);
    block(eye,rd,vec3(-5.62,2.99,-2.22),vec3(1.16,.16,.80),vec3(-.14,-.12,.09),
          vec3(1.,.66,-.64),.26,2.1,0.,hit);
    // A slowly hauling ore dumper at the lowest level gives the terraces scale.
    float truckX=.67+.91*sin(.094*t);vec3 truck=vec3(truckX,pitHeight(0.)+.19,4.04);
    block(eye,rd,truck,vec3(.35,.14,.17),vec3(.07,.05,.0),vec3(.85,1.,.34),.07,3.2,0.,hit);
    block(eye,rd,truck+vec3(.31,.034,0.),vec3(.099,.112,.14),vec3(0.,-.16,0.),vec3(.7,1.,.4),.055,3.3,0.,hit);
    vec3 color;
    if(hit.material>=0.) color=faceLight(eye+rd*hit.distance,hit.normal,hit.course,hit.material,hit.distance,rd,t);
    else{
        float horizon=.055+.046*sin(rd.x*12.7)+.022*mineral(vec2(rd.x*31.,.8));
        float sky=smoothstep(horizon-.006,horizon+.008,rd.y);
        color=mix(vec3(.204,.183,.172)*(.81+.32*mineral(rd.xz*33.)),vec3(.131,.177,.218)+.24*max(rd.y,0.),sky);
    }
    // Local raking work lamps sit on the haul road, without lifting the dark lip.
    vec3 lamp=truck+vec3(.39,.115,-.12),toward=lamp-eye;
    float z=dot(toward,forward);
    vec2 bulb=vec2(dot(toward,right),dot(toward,up))*1.61/z;
    if(hit.distance+1.0>length(toward)){
        float radius=length(screen-bulb);
        color+=tint(accentHue+.088,.46)*(.56+.25*hats)*exp(-radius/.0095);
    }
    return color;
}

void main() {
    vec2 screen=(2.0*orchardLensUV()-1.0)*vec2(RENDERSIZE.x/RENDERSIZE.y,1.0);
    float q=smoothstep(0.04,0.96,opposite), t=motionClock;
    if(q>.985){gl_FragColor=vec4(clamp(workingPit(screen,t),0.,1.),1.);return;}
    vec3 eye=mix(vec3(0.67,1.47,-5.9),vec3(1.16,6.68,-6.2),q);
    eye+=vec3(0.34*sin(t*0.095),0.09*sin(t*0.12),0.43*sin(t*0.074));
    vec3 aim=mix(vec3(-0.38,2.29,6.8),vec3(0.12,0.27,3.1),q);
    vec3 forward=normalize(aim-eye);
    vec3 right=normalize(cross(vec3(0.0,1.0,0.0),forward));
    vec3 up=cross(forward,right);
    float roll=q*(-0.16+0.08*(width-0.5));
    screen=mat2(cos(roll),-sin(roll),sin(roll),cos(roll))*screen;
    vec3 rd=normalize(forward*(1.44+0.18*shape)+right*screen.x+up*screen.y);
    float floorDist=rd.y< -0.0001 ? -eye.y/rd.y : 90.0;
    Surface hit=structure(eye,rd,q,min(90.0,floorDist));
    vec3 col;
    if(hit.material>0.5) col=casting(hit,eye,rd,q);
    else if(floorDist<89.9) col=water(eye+rd*floorDist,rd,q);
    else col=backdrop(eye,rd,q);
    if(q>.24) col=mix(col,workingPit(screen,t),smoothstep(.24,.985,q));
    gl_FragColor=vec4(clamp(col,0.0,1.0),1.0);
}
