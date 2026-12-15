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
    if(bay>=0.0 && opposite>0.10) {
        vec3 joint=vec3(0.46*bevel.x,0.94,0.71);
        float cleavage=smoothstep(0.10,0.93,opposite)*(0.95+0.35*sin(1.3*bay+center.x));
        clipFace(o,d,joint,dot(abs(joint),halfSize)-cleavage,enter,leave,n);
    }
    // Two halves of the hanging beds are physically separated by a cross-fault.
    // Transform the geological plane into the sheared coordinates of this block.
    if(bay>=0.0 && mat>=6.0 && mat<8.0) {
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

// The road cuts across bands of rock. Radius is measured from the same
// irregular contour for the benches, road, wheel contact and road paint.
const float PIT_TURN=6.283185307;

vec2 pitLocal(vec2 p) {
    return (p-vec2(.32,5.9))*vec2(.81,1.0);
}
float pitRim(float a) {
    return 1.0+.124*sin(2.0*a+.65)+.079*sin(3.0*a-1.43)+.063*cos(5.0*a+.61);
}
vec2 pitPolar(vec2 p) {
    vec2 q=pitLocal(p);
    float a=atan(q.y,q.x);
    return vec2(length(q)/pitRim(a),a);
}
vec2 haulPlan(float s) {
    float a=-.16+PIT_TURN*1.11*s;
    float r=mix(3.45,13.31,s)*pitRim(a);
    return vec2(.32,5.9)+r*vec2(cos(a)/.81,sin(a));
}
float haulY(float s) {
    return -5.45+8.23*s+.14*sin(5.9*s);
}
vec2 roadCourse(vec2 polar) {
    float a=mod(polar.y+.16,PIT_TURN);
    float s=a/(PIT_TURN*1.11);
    float next=s+1.0/1.11;
    if(next<1.06 && abs(polar.x-mix(3.45,13.31,next))<abs(polar.x-mix(3.45,13.31,s))) s=next;
    float flank=polar.x-mix(3.45,13.31,s);
    return vec2(s,flank);
}
float quarryHeight(vec2 p) {
    vec2 polar=pitPolar(p);
    float r=polar.x;
    float blockId=mineral(p*.24+8.5);
    float edgeBreak=smoothstep(-.47,.54,sin(p.x*.93+.35*p.y+.50*sin(p.y*.51)));
    float broad=sin(p.x*.35+p.y*.18)*(.64+.43*edgeBreak)
              +.36*sin(p.x*.74-p.y*.41+1.8)
              +(.22+.39*blockId)*sin(.36*p.x-.19*p.y);
    float fracture=sin(p.x*1.61+p.y*.78-1.1)*cos(p.y*.69-.31*p.x);
    float fan=smoothstep(.15,.74,.5+.5*sin(polar.y*3.0+.66));
    float along=r+.66*broad+(.13+.19*fan)*sin(polar.y*7.0+.31*r)
                  +.24*sin(p.x*.68-p.y*.43)*smoothstep(6.0,11.3,r);
    // Irregular lifts with talus against the base of each exposed wall.
    float benches=-5.19+(1.11+.38*fan)*smoothstep(3.0,3.86,along)
                  +(1.76-.43*fan)*smoothstep(4.83,5.43+.76*fan,along)
                  +(2.12+.20*fan)*smoothstep(6.98+.53*fan,7.66+1.15*fan,along)
                  +(1.03+.65*fan)*smoothstep(9.71,10.22+.87*fan,along)
                  +(1.90-.57*fan)*smoothstep(12.31,13.11,along);
    float rockShed=smoothstep(3.3,5.1,r);
    float ribs=.14*broad+.18*rockShed*fracture;
    float rubble=(.031+.072*fan)*sin(p.x*5.33+p.y*1.07+.3)
                                    *sin(p.y*5.89-p.x*.81+.65*sin(.73*p.x));
    float outer=smoothstep(13.1,18.5,r);
    float distant=3.4*pow(.5+.5*cos(.11*p.y+.155*p.x+.7*broad),3.0)
                +2.3*pow(.5+.5*sin(.29*p.x-.08*p.y),4.0);
    float floorLevel=benches+ribs+rubble+outer*distant;
    vec2 road=roadCourse(polar);
    float opening=smoothstep(.012,.063,road.x)*(1.0-smoothstep(.976,1.035,road.x));
    float edge=1.0-smoothstep(.42,.95,abs(road.y));
    float roadY=haulY(road.x)+.13*road.y;
    float shoulder=smoothstep(.08,.70,abs(road.y));
    return mix(floorLevel,roadY+.032*fracture*shoulder,edge*opening);
}
vec3 quarryNormal(vec3 p, float width) {
    vec2 dx=vec2(width,0.0), dz=dx.yx;
    float x=quarryHeight(p.xz+dx)-quarryHeight(p.xz-dx);
    float z=quarryHeight(p.xz+dz)-quarryHeight(p.xz-dz);
    return normalize(vec3(-x,2.0*width,-z));
}
float quarryShadow(vec3 p,vec3 l) {
    float shadow=1.0;
    for(int j=2;j<=13;j++){
        float i=float(j),d=.036*i*i;
        vec3 q=p+l*d+vec3(0.,.084,0.);
        float clear=q.y-quarryHeight(q.xz);
        shadow=min(shadow,smoothstep(-.18,.35+.073*d,clear));
    }
    return shadow;
}
float flint(vec2 p) {
    vec2 i=floor(p), f=fract(p)-.5;
    float seed=grain(i+17.0), skew=grain(i+61.21)-.5;
    f.x+=.32*f.y+skew*.45;
    float size=max(abs(f.x)*(.9+seed*.4),abs(f.y-.17*cos(13.0*seed)));
    return (1.0-smoothstep(.13+.13*seed,.29+.16*seed,size))*(.38+.62*seed);
}
vec3 quarryRock(vec3 p,vec3 n,vec3 ray,float d,vec3 sun,vec3 lamp,vec2 truckForward) {
    vec2 road=roadCourse(pitPolar(p.xz));
    float roadVisible=(1.0-smoothstep(.39,.49,abs(road.y)))*smoothstep(.023,.079,road.x)
                     *(1.0-smoothstep(.96,1.025,road.x))*smoothstep(.34,.73,n.y);
    vec2 along=p.xz*.37;
    float fault=sin(p.y*.96-p.x*.16+p.z*.21)+.28*sin(p.z*.74-.41*p.x);
    float rockPlane=p.y+.18*p.x-.13*p.z+fault*.42+.22*mineral(along);
    float stratum=fract(rockPlane*2.21+.22*mineral(p.xz*.54));
    float chipped=mineral(vec2(.32*p.x+.16*p.z,.83*p.y-.24*p.z)+1.8);
    float section=smoothstep(.28,.69,chipped);
    float fracture=exp(-21.0*min(stratum,1.0-stratum))*section;
    float seam=exp(-35.0*abs(fract(rockPlane*.61+.18)-.16));
    float chalk=mineral(p.xz*.43+vec2(p.y*.39,-p.y*.21));
    float plates=flint(vec2(p.x+.32*p.z,rockPlane*1.5)*2.91);
    float grit=flint((p.xz+vec2(.29,-.47)*p.y)*8.6)*(1.0-smoothstep(13.0,45.0,d));
    float cut=abs(fract((p.x+.51*p.z)*2.63+rockPlane*.18+.26*mineral(p.xz*.81))-.5);
    float scoring=(1.0-smoothstep(.018,.112,cut))*(1.0-smoothstep(.35,.73,n.y))
                  *smoothstep(.67,.88,chalk)*section;
    float shade=quarryShadow(p,sun);
    float direct=max(0.,dot(n,sun))*shade;
    float openness=smoothstep(-5.2,2.3,p.y);
    vec3 cold=mix(vec3(.135,.172,.181),tint(bodyHue+.555,.44)*.28,.34);
    vec3 oxide=mix(vec3(.42,.37,.30),tint(accentHue+.071,.39)*.50,.45);
    vec3 stone=mix(cold,oxide,smoothstep(.25,.77,chalk));
    float softBed=smoothstep(.09,.64,stratum);
    stone*=.67+(.10+.23*section)*softBed+.37*plates-.16*fracture-.16*scoring;
    stone=mix(stone,stone*.63+vec3(.118,.119,.101),smoothstep(.79,.95,chipped));
    stone+=vec3(.10,.11,.106)*(grit*.67+seam*.23);
    float rut=exp(-abs(abs(road.y)-.17)*60.0);
    float roadWear=.43+.26*mineral(p.xz*2.1)+.23*grit-.19*rut;
    vec3 gravel=mix(vec3(.32,.343,.32),oxide,.38)*roadWear;
    gravel+=vec3(.36,.33,.23)*(.08+.24*grit)*(1.0-smoothstep(.019,.068,abs(abs(road.y)-.36)));
    vec3 c=mix(stone,gravel,roadVisible);
    c*=.25+.17*openness+1.19*direct;
    c+=vec3(.30,.33,.27)*direct*(.11+.18*seam);
    float waterline=exp(-abs(p.y+4.98)*1.6);
    vec3 ref=reflect(ray,n);
    float grazing=pow(1.0-abs(dot(n,ray)),3.0);
    float puddles=roadVisible*waterline*smoothstep(.45,.77,mineral(p.xz*1.16));
    float glints=exp(-9.0*abs(ref.y-.24))*exp(-3.8*abs(ref.z+.52));
    c=mix(c,c*.37+vec3(.25,.35,.37)*glints*(.27+.58*grazing),.71*puddles);
    vec3 toward=p-lamp;
    float lampDist=max(.11,length(toward));
    float beam=smoothstep(.88,.99,dot(toward.xz/lampDist,truckForward));
    float wetFront=max(0.,dot(n,-toward/lampDist))+.11*smoothstep(.75,.94,n.y);
    c+=mix(vec3(1.0,.65,.37),tint(accentHue+.075,.28),.25)*wetFront*beam
       *exp(-.26*lampDist)*(1.48+.66*kick)/(.41+lampDist*lampDist);
    // Short-lived light scatters in wet seams downstream of the nearest face.
    float press=exp(-2.9*abs(fault+.27*sin(p.z*.81-.41*tan(.3*n.x))));
    c+=vec3(.48,.37,.22)*seam*press*(.068+.23*bass)*(1.0-smoothstep(.22,.72,n.y));
    return c;
}

vec3 haulBody(vec3 eye,vec3 rd,vec3 truck,vec2 v,inout Surface hit) {
    vec3 forward=vec3(v.x,0.,v.y), axle=vec3(-v.y,0.,v.x);
    vec3 local=vec3(dot(eye-truck,forward),eye.y-truck.y,dot(eye-truck,axle));
    vec3 ray=vec3(dot(rd,forward),rd.y,dot(rd,axle));
    if(length(cross(local,ray))>1.13) return vec3(0.);
    float before=hit.distance;
    block(local,ray,vec3(-.08,.23,0.),vec3(.57,.10,.245),vec3(0.),vec3(1.,1.,-.6),.06,6.,-1.,hit);
    block(local,ray,vec3(-.24,.48,0.),vec3(.42,.14,.282),vec3(.019,.04,.07),vec3(.8,1.,-.6),.10,6.1,-1.,hit);
    block(local,ray,vec3(-.233,.566,0.),vec3(.37,.089,.222),vec3(.026,0.,.1),vec3(.62,1.,-.58),.09,6.2,-1.,hit);
    block(local,ray,vec3(.41,.47,.079),vec3(.178,.177,.172),vec3(-.065,0.,0.),vec3(.73,1.,-.53),.08,6.4,-1.,hit);
    block(local,ray,vec3(.451,.579,.079),vec3(.172,.068,.173),vec3(-.10,0.,0.),vec3(.71,1.,.71),.07,6.7,-1.,hit);
    for(int wheel=0;wheel<4;wheel++){
        float j=float(wheel),side=2.0*mod(j,2.0)-1.0, x= floor(j/2.0)*.715-.398;
        vec2 wheelPoint=vec2(x,.154), origin=local.xy-wheelPoint;
        float speed=dot(ray.xy,ray.xy);
        float b=dot(origin,ray.xy), disc=b*b-speed*(dot(origin,origin)-.158*.158);
        float d=(-b-sqrt(max(0.,disc)))/max(.0001,speed);
        float across=local.z+ray.z*d;
        if(disc>0. && d>.001 && d<hit.distance && abs(across-side*.245)<.087) {
            vec2 nn=(origin+ray.xy*d)/.158;
            hit=Surface(d,vec3(nn,0.0),6.8,0.,vec3(0.));
        }
        float cap=(side*.329-local.z)/(ray.z+1.e-6);
        vec2 radial=origin+ray.xy*cap;
        if(cap>.001 && cap<hit.distance && length(radial)<.158){
            float m=step(.094,length(radial));
            hit=Surface(cap,vec3(0.,0.,side),mix(6.5,6.8,m),0.,vec3(0.));
        }
    }
    if(hit.distance>=before) return vec3(0.);
    vec3 p=local+ray*hit.distance,n=hit.normal;
    float light=.20+.80*max(0.,dot(n,vec3(.56,.68,-.44)));
    vec3 metal=mix(vec3(.17,.19,.16),vec3(.67,.43,.109),.5+.23*detail);
    if(hit.material>6.75) metal=vec3(.071,.081,.077)*(.79+.21*cos(145.0*p.x+.8*p.y));
    else if(hit.material>6.6) metal=vec3(.14,.23,.25)+vec3(.34,.43,.49)*max(n.y,0.);
    else if(hit.material>6.45) metal=vec3(.41,.4,.33);
    else if(hit.material>6.15 && hit.material<6.3) metal=vec3(.35,.31,.26)*(.76+.29*mineral(p.xz*17.));
    else if(hit.material>6.0 && hit.material<6.15){
        float stencil=smoothstep(.15,.60,sin(43.0*p.x+27.3*p.y));
        metal=mix(metal*.54,vec3(.71,.55,.27),stencil*.72);
    }
    float panel=exp(-abs(fract((p.x+.027*p.z)*7.4)-.5)*24.);
    return metal*light*(1.0-.21*panel);
}

vec3 workingPit(vec2 screen,float t) {
    vec3 eye=vec3(-6.0+1.5*sin(.079*t),6.51+.29*sin(.061*t),-7.7+.64*cos(.067*t));
    vec3 target=vec3(1.15+.64*(width-.5),-1.56+.19*(shape-.5),6.42);
    vec3 forward=normalize(target-eye),right=normalize(cross(vec3(0.,1.,0.),forward)),up=cross(forward,right);
    vec3 rd=normalize(1.48*forward+right*screen.x+up*screen.y);
    vec3 sun=normalize(vec3(-.68,.382,.51));
    float truckS=.586+.134*(.5-.5*cos(t*.049+1.32));
    vec2 route=haulPlan(truckS);
    vec2 truckForward=normalize(haulPlan(truckS-.002)-haulPlan(truckS+.002));
    vec3 truck=vec3(route.x,quarryHeight(route),route.y);
    vec3 lamp=truck+vec3(truckForward.x*.60,.38,truckForward.y*.60);
    Surface hit=Surface(99.,vec3(0.,1.,0.),-1.,0.,vec3(0.));
    float last=0.0;
    for(int i=1;i<=128;i++){
        float j=float(i),d=.072*j+.00450*j*j;
        vec3 p=eye+rd*d;
        if(p.y<=quarryHeight(p.xz)){
            float hi=d,lo=last;
            for(int k=0;k<7;k++){
                float mid=(hi+lo)*.5;
                vec3 q=eye+rd*mid;
                if(q.y<=quarryHeight(q.xz)) hi=mid;else lo=mid;
            }
            vec3 q=eye+rd*hi;
            hit=Surface(hi,quarryNormal(q,.017+.00138*hi),4.,0.,vec3(0.));
            break;
        }
        last=d;
    }
    // Work stopped at these broad faces when it hit a harder cross-cut bed.
    // Their angled fronts truncate the horizontal benches and carry distinct
    // fracture, lithology and debris over the older curved weathered layers.
    if(rd.z>.18) {
        block(eye,rd,vec3(4.29,1.89,15.66),vec3(4.22,1.78,1.05),vec3(-.45,.36,.22),
              vec3(.61,1.0,.79),.92,4.45,0.0,hit);
        block(eye,rd,vec3(6.48,3.09,16.02),vec3(2.15,1.09,.92),vec3(-.43,-.21,.24),
              vec3(.64,1.0,-.68),.61,4.51,0.0,hit);
        block(eye,rd,vec3(-3.86,-.36,10.96),vec3(2.53,1.21,1.17),vec3(.55,.59,.22),
              vec3(-.76,1.0,.63),.78,4.52,0.0,hit);
        block(eye,rd,vec3(-2.38,.23,11.47),vec3(1.27,1.15,.95),vec3(.67,-.23,.12),
              vec3(-.71,1.0,.73),.62,4.48,0.0,hit);
        for(int made=0;made<7;made++){
            float i=float(made), u=grain(vec2(i+8.1,31.0));
            vec2 fall=vec2(-3.64+1.91*u,.42+.42*sin(i*2.50)+9.43);
            vec3 floorPos=vec3(fall.x,quarryHeight(fall)+.12,fall.y);
            float size=.29+.63*u*u;
            block(eye,rd,floorPos,vec3(.87,.63,.71)*size,vec3(.31,-.48,.27),
                  vec3(.73,1.0,-.62),.23*size,4.57,0.0,hit);
        }
    }
    vec3 car=haulBody(eye,rd,truck,truckForward,hit);
    float depth=hit.distance;
    vec3 color;
    if(hit.material>5.0) color=car;
    else if(hit.material>0.0) {
        vec3 surface=eye+rd*depth;
        color=quarryRock(surface,hit.normal,rd,depth,sun,lamp,truckForward);
        if(hit.material>4.30) {
            vec3 n=hit.normal;
            float plane=surface.x*.91-.48*surface.y+.64*surface.z;
            float crack=sin(plane*2.70)+.31*sin(plane*5.25+.37*surface.z);
            float dry=mineral(vec2(.62*surface.x+.29*surface.z,surface.y*.55));
            float shear=exp(-23.0*abs(crack+.21*dry));
            float fractured=smoothstep(.26,.74,dry);
            float rind=flint(vec2(surface.z*.66+.49*surface.x,surface.y)*4.1);
            float sunward=max(dot(n,sun),0.0)*quarryShadow(surface,sun);
            vec3 pale=mix(vec3(.196,.217,.221),vec3(.441,.42,.355),fractured);
            pale*=.58+.21*rind-.23*shear;
            float scarp=smoothstep(.25,.80,n.y);
            color=mix(color,pale*(.57+.96*sunward+.28*scarp),.88);
            color+=vec3(.26,.22,.15)*shear*fractured*(.05+.19*bass);
        }
        // White limestone faces and deep seams remain distinct where the
        // diffuse dust from the haul road crosses the moving work light.
        vec2 location=roadCourse(pitPolar(surface.xz));
        float edge=abs(abs(location.y)-.382);
        float paint=1.0-smoothstep(.020,.044,edge);
        float farSide=smoothstep(.025,.09,location.x)*(1.0-smoothstep(.93,1.,location.x));
        float stamps=smoothstep(.67,.90,cos(77.0*location.x+1.2));
        color+=paint*farSide*stamps*smoothstep(.55,.82,hit.normal.y)
            *vec3(.46,.426,.324)*(.33+.39*max(0.0,dot(hit.normal,sun)));
    }
    else{
        float horizon=pow(1.0-clamp(rd.y*2.66,0.,1.),3.);
        vec2 stratus=vec2(rd.x*3.1,rd.y*11.7)+vec2(-t*.008,.0);
        float clouds=smoothstep(.29,.73,mineral(stratus));
        float pool=pow(max(0.,dot(rd,sun)),8.0);
        color=mix(vec3(.15,.23,.28),vec3(.56,.56,.45),horizon)
             +clouds*vec3(.16,.133,.088)*(horizon+.23)+vec3(.24,.17,.086)*pool;
    }
    // Integrate backlit silica and damp air below the benches. The near lip
    // occludes the illuminated mine haze and also stays clear of far scatter.
    float scatter=0.,total=0.;
    for(int j=0;j<14;j++){
        float u=(float(j)+.5)/14.0;
        vec3 q=eye+rd*(u*min(54.0,depth));
        float height=exp(-.115*max(0.,q.y+3.6));
        float dust=mineral(q.xz*.29+vec2(t*.049,-t*.018)+q.y*.17);
        float slip=mineral(q.xz*.73+vec2(.025,-.017)*t+q.y*.12);
        float light=smoothstep(-.1,1.4,(q.z+.51*q.x)*.45+.47*q.y);
        total+=height*(.25+.75*dust);
        scatter+=height*light*(.19+.81*pow(dust,2.0))*(.62+.38*slip);
    }
    vec3 haze=mix(vec3(.27,.329,.341),vec3(.60,.525,.388),clamp(scatter*0.135,0.,1.));
    float transfer=exp(-total*min(depth,43.)*.00169);
    color=color*transfer+haze*(1.0-transfer);
    vec3 toLamp=lamp-eye;
    float z=dot(toLamp,forward);
    vec2 bulb=vec2(dot(toLamp,right),dot(toLamp,up))*1.48/max(.1,z);
    if(depth+.23>length(toLamp)){
        float radius=length(screen-bulb);
        color+=vec3(1.0,.72,.47)*(.77+.29*kick)*exp(-radius/.008)
              +vec3(.66,.49,.31)*.16*exp(-radius/.04);
    }
    return pow(max(color,vec3(0.)),vec3(.91));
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
