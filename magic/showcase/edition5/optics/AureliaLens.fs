/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Aurelia. A school of moon jellies tips from a rising edge-on swim to a close study through overlapping bells. Pressure shortens the skirt; a sector of the radial canals lights under hats.",
 "CREDIT": "Original for bossi3dj by Codex, November 2026.",
 "CATEGORIES": [
  "Generator"
 ],
 "INPUTS": [
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1000000,
   "DEFAULT": 0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "bodyHue",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "accentHue",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "detail",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "shape",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0.5
  },
  {
   "NAME": "bass",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "kick",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "snare",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "hats",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "energy",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
  },
  {
   "NAME": "width",
   "TYPE": "float",
   "MIN": 0,
   "MAX": 1,
   "DEFAULT": 0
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

// Coordinates and attachment points belong to the animal. Camera Z increases
// toward the viewer. The oral plane divides far tissue from the near mantle.
const float TAU=6.283185307;
mat2 spin(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
float sq(float a) {return a*a;}
float sat(float a) {return clamp(a,0.0,1.0);}
float inside(float d,float w) {return 1.0-smoothstep(-w,w,d);}
float hash(vec2 cell) {
    vec3 v=fract(vec3(cell.x,cell.y,cell.x)*vec3(0.1031,0.11369,0.13787));
    v+=dot(v,v.yzx+19.19); return fract((v.x+v.y)*v.z);
}
float tissueNoise(vec2 p) {
    vec2 i=floor(p),u=fract(p);
    u=u*u*(3.0-2.0*u);
    return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),u.x),
               mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),u.x),u.y);
}
vec3 tint(float h,float s,float v) {
    vec3 prim=clamp(abs(fract(h+vec3(0.0,0.666667,0.333333))*6.0-3.0)-1.0,0.0,1.0);
    return mix(vec3(1.0),prim,s)*v;
}
vec3 tank(vec2 p,float t) {
    vec3 deep=tint(0.693+bodyHue,0.73,0.130);
    vec3 blue=tint(0.608+bodyHue,0.79,0.51);
    float broad=exp(-0.72*sq(p.x+0.44+0.18*sin(0.16*t))-0.80*sq(p.y-0.91));
    float glow=exp(-1.72*sq(p.x-1.59)-0.91*sq(p.y+0.36));
    float m=tissueNoise(p*1.67+vec2(0.06*t,5.4));
    return deep*(0.30+0.31*m)+blue*(0.029+0.165*broad+0.085*glow);
}
vec2 screenOf(vec3 cell,float tilt,float cs) {return vec2(cell.x,cs*cell.y-tilt*cell.z);}
// A single everted quadrant on the nearest animal, fixed in its material
// coordinate system. The remaining three quarters retain the normal profile.
float rolled(float a,float phase,float seed) {
    if(abs(seed-0.76)>0.01) return 0.0;
    float v=a-0.16-0.055*sin(0.41*phase);
    return pow(smoothstep(0.38,0.98,cos(v)),1.17)*(0.83+0.17*cos(3.0*v-0.37));
}
float lip(float a,float beat,float seed) {
    float b=a+0.078*sin(3.0*a+seed)+0.036*cos(5.0*a-0.26*beat);
    float lobes=0.5+0.5*cos(9.0*b+0.33*sin(beat)+seed);
    return -0.014+0.110*lobes*lobes+0.040*cos(3.0*a+seed+0.19*beat)
           +0.218*rolled(a,beat,seed);
}
// Rolled marginal folds change both the radius and the rim height. The broad
// lobes bend the actual silhouette, including their shadowed reverse faces.
float outerRadius(float a,float yn,float beat,float seed) {
    float skirt=1.0-smoothstep(0.045,0.76,yn);
    float b=a+0.075*sin(2.0*a+seed+0.21*sin(beat));
    float curl1=exp(-8.0*sq(sin(0.5*(a-0.74-seed))));
    float curl2=exp(-13.0*sq(sin(0.5*(a+1.49+0.13*seed))));
    return 1.0-0.13*rolled(a,beat,seed)*exp(-sq((yn-0.46)/0.29))+0.060*cos(2.0*b+seed)+0.024*sin(3.0*b-0.21*beat)
        +skirt*(0.036*cos(9.0*b+seed)+0.026*sin(5.0*b+0.4*beat)
            -0.16*curl1*exp(-sq((yn-0.28)/0.24))+0.082*curl2);
}
vec3 field(vec3 P,float H,float R,float beat,float seed) {
    float a=atan(P.z,P.x+0.000001);
    float yn=P.y/H;
    float u=outerRadius(a,yn,beat,seed)*R;
    float radial=dot(P.xz,P.xz)/(u*u);
    // The mesoglea is deepest under the crown. The rim thins and rolls back.
    float d=0.045+0.139*smoothstep(0.03,0.90,yn)+0.032*cos(a+seed)*smoothstep(0.21,0.91,yn);
    float inner=radial/sq(0.973-0.021*smoothstep(0.2,0.81,yn))+sq((P.y+0.020)/(H*(1.0-d)))-1.0;
    return vec3(radial+yn*yn-1.0,inner,lip(a,beat,seed)-P.y);
}
vec2 negativeInterval(float a,float b) {
    if(a<=0.0 && b<=0.0) return vec2(0.0,1.0);
    if(a>=0.0 && b>=0.0) return vec2(1.0,0.0);
    float u=clamp(a/(a-b),0.0,1.0);
    return a<0.0?vec2(0.0,u):vec2(u,1.0);
}
float span(vec2 i) {return max(0.0,i.y-i.x);}
vec2 intersect(vec2 a,vec2 b) {return vec2(max(a.x,b.x),min(a.y,b.y));}

vec3 rectLight(vec3 normal,vec3 ray,vec3 key,vec3 milk,vec3 lilac,
               vec3 P,float H,float radial,float t,float seed,float fine) {
    float facing=sat(dot(normal,key)*0.53+0.52);
    float direct=max(0.0,dot(normal,key));
    float sky=sat(0.5+0.45*normal.y+0.20*normal.z);
    float phi=atan(P.z,P.x+0.00001);
    float x=phi*12.0/TAU;
    float displaced=x+0.065*sin(phi*4.0+3.9*radial+seed)+0.055*sin(7.2*radial+phi);
    float nearest=floor(displaced+0.5);
    float lane=abs(fract(displaced+0.5)-0.5);
    // Successive anastomoses branch at different radii in each sector.
    float split1=0.245*smoothstep(0.32+0.045*cos(nearest),0.85,radial);
    float split2=0.112*smoothstep(0.63+0.04*sin(nearest+seed),0.97,radial);
    float split3=0.049*smoothstep(0.81,1.02,radial);
    float d=abs(abs(abs(lane-split1)-split2)-split3);
    float canal=exp(-sq(d/(0.015+0.012*(1.0-radial))))*smoothstep(0.18,0.49,radial);
    float fibres=pow(0.5+0.5*cos(phi*150.0+5.1*sin(5.3*phi+8.0*radial)+7.6*radial),5.0);
    float pearl=0.6*tissueNoise(vec2(14.0*radial,4.1*phi+8.4*radial)+seed)
               +0.4*tissueNoise(vec2(47.0*radial,9.0*phi+11.2*radial)-seed);
    float halfSpec=pow(max(0.0,dot(normal,normalize(key+ray))),13.0);
    vec3 col=mix(lilac,milk,0.18+0.66*facing);
    col*=0.56+0.41*facing+0.18*sky+0.10*(pearl-0.48);
    col+=milk*((0.25+0.10*energy)*halfSpec+0.055*direct+fine*(0.115*canal+0.044*fibres)*(0.4+0.6*sky));
    return col;
}

// Four individual horseshoes share the tilted oral plane. Their ends curl in
// toward the mouth and their thicker external margins scatter warm skylight.
vec3 gonads(vec3 under,vec2 q,float tilt,float cs,float R,float phase,float seed,
            vec3 cream,vec3 lilac,float px,float fine) {
    vec2 uv=vec2(q.x,(0.115*cs-q.y)/tilt)/R;
    if(dot(uv,uv)>0.48) return under;
    vec3 col=under;
    for(int j=0;j<4;++j) {
        float k=float(j);
        float a=k*TAU*0.25+seed*0.46+0.17*sin(phase*0.42)+0.09*sin(2.4*k+seed);
        vec2 axis=vec2(cos(a),sin(a));
        vec2 norm=vec2(-axis.y,axis.x);
        vec2 t=uv-axis*(0.222+0.021*cos(k*2.6+seed));
        vec2 g=vec2(dot(t,axis),dot(t,norm))/vec2(0.177+0.019*sin(k+seed),0.144+0.014*cos(1.8*k));
        float phi=atan(g.y,g.x+0.000001);
        float radius=length(g);
        float pad=0.816+0.086*cos(3.0*phi+0.48*k)+0.047*sin(2.0*phi+seed);
        float gap=abs(phi);
        float open=1.0-smoothstep(2.21,2.87,gap+0.13*sin(k+seed));
        float outer=exp(-sq((radius-pad)/0.248))*open;
        float lumen=exp(-sq((radius-pad+0.17)/0.082))*open;
        float thickRidge=exp(-sq((radius-pad-0.05)/0.108))*open;
        float lobules=0.42+0.41*tissueNoise(uv*63.0+9.0*k)+0.17*sin(21.0*phi+1.7*cos(8.0*phi+k));
        vec3 body=mix(lilac,cream,0.46+0.40*lobules);
        col=mix(col,body*(0.69+0.20*lobules),outer*(0.65+0.11*bass));
        col+=cream*thickRidge*(0.15+0.10*fine)*(0.39+0.61*lobules);
        col=mix(col,lilac*0.43,lumen*0.25);
    }
    return col;
}

vec3 oralArm(vec3 under,vec2 q,float tilt,float cs,float phase,float seed,
             float id,vec3 milk,vec3 lilac,float blur,float fine) {
    float a0=id*1.59+seed+0.18*sin(phase);
    float stride=0.68+0.26*cos(2.8*id+0.81+seed);
    float best=10.0;
    float where=0.0,across=0.0;
    vec2 prev=vec2(0.0);
    for(int i=0;i<=11;++i) {
        float u=float(i)/11.0;
        float lag=phase*0.68-u*2.9;
        float az=a0+u*1.02+0.27*sin(lag+3.3*u);
        float spread=0.065+u*(0.23+0.10*cos(a0))+0.088*u*u*sin(1.7*lag+1.8*id);
        vec3 point=vec3(cos(az)*spread+0.08*u*sin(u*6.0+lag+id),
                        0.102-stride*u+0.052*u*sin(u*6.7+a0+lag),
                        sin(az)*spread+0.119*u*sin(lag+1.9*id));
        vec2 next=screenOf(point,tilt,cs);
        if(i>0) {
            vec2 ab=next-prev;
            float h=sat(dot(q-prev,ab)/max(0.00001,dot(ab,ab)));
            vec2 off=q-prev-h*ab;
            float dist=length(off);
            if(dist<best) {
                best=dist; where=(float(i)-1.0+h)/11.0;
                across=dot(off,normalize(vec2(-ab.y,ab.x)+vec2(0.0000001)));
            }
        }
        prev=next;
    }
    float envelope=(0.37+0.63*sin(3.14159*pow(where,0.69)))*(1.0-smoothstep(0.69,1.0,where));
    float twist=where*(17.0+1.87*id)-1.58*phase+id*2.7;
    float fold=0.5+0.5*cos(twist+1.62*sin(twist*0.49));
    float frill=0.5+0.5*cos(78.0*where+4.0*sin(17.0*where+id)+5.0*across);
    float w=(0.073+0.079*fold+0.023*frill)*(0.86+0.14*shape)*envelope;
    if (best>w+blur||w<0.001) return under;
    float u=across/(w+0.00001);
    float mask=inside(best-w,blur)*(1.0-smoothstep(0.83,1.0,where));
    float tissue=0.48+0.52*cos(6.2*u+twist+2.4*sin(7.8*where+u));
    float grain=tissueNoise(vec2(82.0*where,7.0*u)+seed+id);
    float lace=smoothstep(0.45,1.0,abs(u))*(0.31+0.69*frill);
    vec3 jelly=mix(lilac,milk,0.37+0.45*lace+0.14*grain);
    return mix(under,jelly*(0.51+0.36*tissue+0.18*lace+fine*0.09*grain),
               mask*(0.20+0.42*tissue+lace*(0.16+0.09*snare)));
}

vec3 rimPos(float a,float R,float H,float beat,float seed) {
    float y=lip(a,beat,seed);
    float r=R*outerRadius(a,y/H,beat,seed)*sqrt(max(0.10,1.0-sq(y/H)));
    return vec3(r*cos(a),y,r*sin(a));
}
vec3 rollPoint(float a,float v,float R,float H,float phase,float seed) {
    vec3 root=rimPos(a,R,H,phase,seed);
    float lobe=0.5+0.5*cos(9.0*a+0.76*sin(3.0*a+seed)+0.23*phase);
    float radius=(0.104+0.057*lobe)*rolled(a,phase,seed);
    float reach=radius*(sin(v)-0.42*(1.0-cos(v)));
    return root+vec3(cos(a)*reach,radius*(cos(v)-1.0)*0.92,sin(a)*reach);
}
float foldEnd(float a,float phase) {
    return 2.31+0.34*sin(7.1*a+0.28*phase)+0.14*cos(13.0*a-0.37*phase);
}
float wedge(vec2 a,vec2 b) { return a.x*b.y-a.y*b.x; }

vec3 triangleWeights(vec2 q,vec2 a,vec2 b,vec2 c) {
    vec2 ab=b-a,ac=c-a;
    float area=wedge(ab,ac);
    if(abs(area)<0.00000001) return vec3(-1.0);
    float u=wedge(q-a,ac)/area;
    float v=wedge(ab,q-a)/area;
    return vec3(1.0-u-v,u,v);
}

// Intersect the camera ray with a section of turned-over mantle, using a strip
// sampled in azimuth and curl angle. The frontmost strand of tissue obscures
// its return underneath. The internal negative space is the raised rim opening.
vec3 turnLip(vec3 under,vec2 q,float R,float H,float tilt,float cs,float phase,float seed,
             vec3 view,vec3 key,vec3 milk,vec3 lilac,float px) {
    if(abs(seed-0.76)>0.01 || q.x<0.06 || q.y< -1.17 || q.y>1.12) return under;
    float front=-9.0;
    float cover=0.0;
    vec3 pigment=under;
    for(int i=0;i<31;++i) {
        float a=-1.08+2.48*float(i)/31.0;
        float b=-1.08+2.48*float(i+1)/31.0;
        vec3 a0=rollPoint(a,0.0,R,H,phase,seed);
        vec3 b0=rollPoint(b,0.0,R,H,phase,seed);
        if(length(screenOf((a0+b0)*0.5,tilt,cs)-q)>0.41) continue;
        for(int k=0;k<9;++k) {
            float v1=float(k+1)/9.0;
            vec3 a1=rollPoint(a,foldEnd(a,phase)*v1,R,H,phase,seed);
            vec3 b1=rollPoint(b,foldEnd(b,phase)*v1,R,H,phase,seed);
            vec2 A=screenOf(a0,tilt,cs),B=screenOf(b0,tilt,cs);
            vec2 C=screenOf(a1,tilt,cs),D=screenOf(b1,tilt,cs);
            vec3 abc=triangleWeights(q,A,B,C);
            vec3 dcb=triangleWeights(q,D,C,B);
            float z=-9.0;
            vec2 uv=vec2(0.0);
            // The triangles share the B-C diagonal. Where a fold overlaps
            // itself in projection, select the surface closer to the camera.
            if(min(abc.x,min(abc.y,abc.z))>=-0.00001) {
                z=dot(abc.x*a0+abc.y*b0+abc.z*a1,view);
                uv=abc.yz;
            }
            if(min(dcb.x,min(dcb.y,dcb.z))>=-0.00001) {
                float otherZ=dot(dcb.x*b1+dcb.y*a1+dcb.z*b0,view);
                if(otherZ>z) {
                    z=otherZ;
                    uv=vec2(1.0)-dcb.yz;
                }
            }
            if(z>front) {
                front=z;
                float theta=mix(a,b,sat(uv.x));
                float angle=(float(k)+sat(uv.y))*foldEnd(theta,phase)/9.0;
                vec3 radial=vec3(cos(theta),0.0,sin(theta));
                vec3 n=normalize(0.92*sin(angle)*radial+vec3(0.0,cos(angle)-0.42*sin(angle),0.0));
                float turning=smoothstep(0.78,2.10,angle);
                float shoulder=smoothstep(0.17,0.84,dot(n,key)*0.5+0.5);
                float foldGrain=tissueNoise(vec2(19.0*theta,4.8*angle+seed));
                vec3 milkBlue=mix(tint(0.548+bodyHue,0.38,0.91),milk,0.58);
                vec3 shade=mix(tint(0.736+accentHue,0.59,0.39),lilac*0.45,0.26);
                pigment=mix(milkBlue*(0.72+0.29*shoulder),shade,turning*(0.88+0.10*foldGrain));
                float spec=exp(-sq((angle-0.68-0.21*cos(theta*6.1))/0.29))
                          *exp(-sq((theta-0.22-0.08*sin(phase))/0.51));
                pigment+=milk*(0.27+0.10*hats)*spec;
                cover=smoothstep(0.02,0.35,rolled(theta,phase,seed))*(0.71+0.18*turning);
                // Only the exposed terminal edge of the rolled tissue is antialiased.
                // Every interior triangle carries the same continuous material.
                if(k==8) {
                    vec2 lipEdge=D-C;
                    float lipDistance=abs(wedge(lipEdge,q-C))/max(0.00001,length(lipEdge));
                    cover*=smoothstep(-0.70*px,0.70*px,lipDistance);
                }
            }
            a0=a1;b0=b1;
        }
    }
    return mix(under,pigment,cover);
}
void fringes(vec2 q,float R,float H,float tilt,float cs,float beat,float seed,
             vec3 milk,vec3 lilac,float px,float fine,out vec4 rear,out vec4 front) {
    rear=vec4(0.0);front=vec4(0.0);
    vec3 prev=rollPoint(0.0,foldEnd(0.0,beat),R,H,beat,seed);
    for(int i=1;i<=60;++i) {
        float theta=TAU*float(i)/60.0;
        vec3 next=rollPoint(theta,foldEnd(theta,beat),R,H,beat,seed);
        vec2 a=screenOf(prev,tilt,cs),b=screenOf(next,tilt,cs),mid=0.5*(a+b);
        if(abs(q.x-mid.x)<0.37 && abs(q.y-mid.y)<0.37) {
            float ang=theta-0.5*TAU/60.0;
            vec3 radial=vec3(cos(ang),0.0,sin(ang));
            vec3 side=vec3(-radial.z,0.0,radial.x);
            float bunch=0.5+0.5*sin(4.0*ang+1.8*sin(2.0*ang+seed)+0.34*beat);
            float reach=(0.053+0.118*bunch+0.043*detail)*(1.0-0.44*rolled(ang,beat,seed));
            vec3 sweep=normalize(0.62*radial-vec3(0.0,0.91,0.0)
                                 +side*(0.49*sin(3.0*ang+seed-0.52*beat)+0.18));
            vec2 v=screenOf(sweep,tilt,cs)*reach;
            vec2 ab=b-a;
            float det=ab.x*v.y-ab.y*v.x;
            if(abs(det)>0.000025) {
                vec2 d=q-a;
                float h=(ab.x*d.y-ab.y*d.x)/det;
                float along=(d.x*v.y-d.y*v.x)/det;
                // Both the cilia and their bright hem end at this segment's
                // physical endpoints. Beyond them the tangent lies in open water.
                if(h> -0.065 && h<1.14 && along>=0.0 && along<=1.0) {
                    float arc=theta+(along-1.0)*TAU/60.0;
                    float wave=0.58*sin(4.7*h+5.4*arc-0.44*beat)+0.45*sin(7.3*h-4.0*arc+0.21*beat);
                    float material=arc+0.033*h*h*wave;
                    float phase=material*347.0/TAU+0.54*sin(37.0*material+seed);
                    float spacing=length(ab)*60.0/347.0;
                    float wire=abs(fract(phase+0.5)-0.5)*spacing;
                    float strand=inside(wire-0.0014,px*0.70);
                    strand=mix(0.16,strand,smoothstep(0.66,2.1,spacing/px));
                    float strands=0.5+0.5*cos(41.0*material+1.8*sin(16.0*material+seed));
                    float ends=1.0-smoothstep(0.40+0.21*strands,0.73+0.32*strands,h);
                    float within=smoothstep(-0.055,0.035,h)*ends
                               *smoothstep(-0.10,0.06,along)*(1.0-smoothstep(0.94,1.10,along));
                    float backZ=prev.z*cs+prev.y*tilt;
                    float lit=0.28+0.72*smoothstep(-0.61,0.74,cos(ang+0.76+0.3*seed));
                    float cilia=within*(0.20+0.80*strand)*(0.17+0.83*strands)*lit*(0.32+0.67*fine);
                    float hem=exp(-sq(h*reach/(0.005+0.96*px)))*smoothstep(0.0,0.23,strands)*lit;
                    float alpha=clamp((0.61+0.15*hats)*cilia+0.36*hem,0.0,0.86);
                    vec3 color=mix(lilac,milk,0.60+0.23*strands);
                    if(backZ<0.0 && alpha>rear.a) rear=vec4(color,alpha);
                    if(backZ>=0.0 && alpha>front.a) front=vec4(color,alpha);
                }
            }
        }
        prev=next;
    }
}

vec3 animal(vec3 behind,vec2 p,vec2 center,float size,float roll,float tilt,
            float phase,float seed,float distance,float pixel,float t) {
    vec2 q=spin(roll)*(p-center)/size;
    if(abs(q.x)>1.48 || abs(q.y)>1.47) return behind;
    float cs=sqrt(1.0-tilt*tilt);
    float beat=phase+0.54*sin(phase-0.40);
    float stroke=0.5+0.5*cos(beat);
    // Contraction narrows the mouth and deepens the dome before the rim
    // recoils. The arms lag behind the enclosed bell near full compression.
    float pressure=sat(0.93*kick+0.37*bass);
    float squeeze=pressure*(0.70+0.30*stroke);
    float H=0.47+0.23*stroke+0.23*squeeze;
    float R=(1.015-0.125*stroke)*(1.0-0.225*squeeze);
    q.y+=0.043*stroke-0.095*squeeze;
    q.x+=0.069*squeeze*(1.0-smoothstep(-0.5,0.15,q.y))*sin(beat-2.2*q.y);
    q.x-=0.032*sin(3.13*q.y+seed+0.63*beat);
    float px=pixel/size;
    float defocus=0.002+0.010*distance*distance;
    float fine=(0.52+0.48*detail)*exp(-0.49*distance*distance);
    vec3 milk=mix(tint(0.552+bodyHue,0.38,1.0),vec3(0.93,0.963,1.0),0.60);
    vec3 lilac=mix(tint(0.744+accentHue,0.35,0.95),vec3(0.62,0.69,0.85),0.29);
    vec3 cream=mix(tint(0.008+accentHue,0.19,0.97),milk,0.47);
    vec2 lightDir=spin(roll)*normalize(vec2(-0.42+0.09*sin(t*0.18),1.0));
    vec3 view=vec3(0.0,tilt,cs);
    vec3 key=normalize(vec3(lightDir.x,cs*lightDir.y+0.63*tilt,-tilt*lightDir.y+0.63*cs));
    vec3 origin=vec3(q.x,q.y*cs,-q.y*tilt);
    float zOrg=(0.115-origin.y)/tilt;
    vec3 farInk=behind, frontInk=vec3(0.0);
    float frontClear=1.0;
    if(dot(q,q)<1.48) {
        float extent=sqrt(max(0.0,1.49-dot(q,q)));
        float dz=(2.0*extent)/22.0;
        float z=-extent;
        vec3 f0=field(origin+z*view,H,R,beat,seed);
        for(int i=0;i<22;++i) {
            float z1=z+dz;
            vec3 f1=field(origin+z1*view,H,R,beat,seed);
            vec2 outer=intersect(negativeInterval(f0.x,f1.x),negativeInterval(f0.z,f1.z));
            vec2 cavity=intersect(outer,negativeInterval(f0.y,f1.y));
            float gel=dz*(span(outer)-span(cavity));
            if(gel>0.00001) {
                float zmid=z+dz*0.5*(outer.x+outer.y);
                vec3 pos=origin+zmid*view;
                float rad=length(pos.xz)/R;
                float phi=atan(pos.z,pos.x+0.000001);
                // Local gradients of the actual warped surface include grazing curl
                // shadows. The diffuse source is broad enough to reveal gel depth.
                float yp=pos.y/H;
                float rr=outerRadius(phi,yp,beat,seed);
                float dr=(outerRadius(phi+0.019,yp,beat,seed)-outerRadius(phi-0.019,yp,beat,seed))/0.038;
                vec3 normal=normalize(vec3(pos.x+pos.z*dr/rr,pos.y*sq(R*rr/H),pos.z-pos.x*dr/rr));
                vec3 scatter=rectLight(normal,view,key,milk,lilac,pos,H,rad,t,seed,fine);
                // A conduction front chases the eight forked radial canals
                // through the mantle. It lives on the tissue, including the
                // back face passing behind the gonads and the curled lip.
                float arc=phi-(1.48*t+2.1*seed+0.22*sin(beat));
                float branch=phi+0.14*sin(5.4*rad+seed)+0.085*cos(yp*4.8-3.0*phi);
                float canals=pow(0.5+0.5*cos(8.0*branch),7.0);
                canals+=0.46*smoothstep(0.50,0.94,rad)*pow(0.5+0.5*cos(16.0*branch+2.1*rad),10.0);
                float nerve=exp(-2.7*(1.0-cos(arc)))*smoothstep(0.24,0.86,rad);
                float front=exp(-11.8*sq(rad-(0.52+0.25*cos(arc))));
                scatter+=tint(0.48+accentHue,0.63,1.0)*
                         (0.17+2.45*canals+0.40*front)*nerve*hats;
                float ang=0.5+0.5*cos(3.0*phi+seed);
                float density=(3.10+1.02*ang+0.36*bass)*(0.84+0.16*smoothstep(0.02,0.44,yp));
                float transmission=exp(-gel*density);
                if(zmid<zOrg) farInk=mix(scatter,farInk,transmission);
                else {
                    frontInk=mix(scatter,frontInk,transmission);
                    frontClear*=transmission;
                }
            }
            z=z1;f0=f1;
        }
    }
    vec4 backHair,frontHair;
    fringes(q,R,H,tilt,cs,beat,seed,milk,lilac,px+defocus*0.38,fine,backHair,frontHair);
    vec3 col=mix(farInk,backHair.rgb,backHair.a*0.66);
    if(abs(q.x)<0.68 && abs(q.y)<1.04) {
        for(int j=0;j<4;++j) col=oralArm(col,q,tilt,cs,beat,seed,float(j),milk,lilac,
                                        px+defocus*0.38,fine);
    }
    col=gonads(col,q,tilt,cs,R,beat,seed,cream,lilac,px,fine);
    col=frontInk+frontClear*col;
    col=turnLip(col,q,R,H,tilt,cs,beat,seed,view,key,milk,lilac,px);
    col=mix(col,frontHair.rgb,frontHair.a);
    float clarity=exp(-0.42*distance*distance);
    return mix(behind,col,clarity);
}

void main() {
    float pixel=2.0/RENDERSIZE.y;
    vec2 p=(2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
    float t=motionClock*0.31;
    float swim=1.0-smoothstep(0.0,1.0,opposite);
    p*=1.08-0.11*shape;
    p+=vec2(0.035*sin(0.38*t)+0.11*(width-0.5),0.052*cos(0.29*t)+0.065*(opposite-0.5));
    vec3 col=tank(p,t);
    vec2 mainCenter=vec2(-0.49+0.095*sin(t*0.33),-0.14+0.085*cos(t*0.38));
    vec2 foreground=vec2(1.25+0.09*cos(t*0.28),-0.67+0.072*sin(t*0.52));
    float glide=0.5+0.5*sin(1.88*t-0.76);
    mainCenter+=swim*vec2(0.36+0.27*glide,0.31+0.19*glide);
    foreground+=swim*vec2(-0.25+0.085*sin(1.1*t),0.05);
    // Image of the two posterior swimmers is bent by the near body before
    // its actual thickness is integrated. Refraction vanishes in the water.
    vec2 through=(p-mainCenter)/1.06;
    float lens=1.0-smoothstep(0.66,1.06,dot(through,through));
    vec2 shifted=p+through*lens*(0.085+0.030*shape);
    vec2 fg=(p-foreground)*vec2(0.86,1.44);
    shifted+=fg*(1.0-smoothstep(0.33,1.03,dot(fg,fg)))*0.075;
    vec2 rear=vec2(1.10+0.085*cos(t*.70),1.00+0.08*sin(t*0.43));
    col=animal(col,shifted,rear+swim*vec2(0.05,-0.32),0.91-0.38*swim,
               -2.42+0.14*cos(t*0.31)+swim,0.45+0.08*sin(t*0.29),1.42*t+3.1,0.20,1.10+0.31*swim,pixel,t);
    vec2 flank=vec2(-1.20+0.105*sin(t*.37),0.81+0.077*cos(t*0.43));
    col=animal(col,shifted,flank+swim*vec2(0.22,-0.77),1.13-0.42*swim,
               2.45+0.13*cos(t*0.32)-2.00*swim,-0.51+0.07*sin(t*0.31),1.29*t+1.6,1.34,0.64+0.28*swim,pixel,t);
    col=animal(col,p,mainCenter,1.035+0.13*shape-0.13*swim,-0.34+0.13*sin(t*0.31)+1.24*swim,
               -0.908+0.056*cos(t*0.36)+0.66*swim,1.88*t,0.76,0.13,pixel,t);
    col=animal(col,p,foreground,1.21-0.38*swim,-0.69+0.13*cos(t*.43)+1.25*swim,
               0.35+0.09*sin(t*0.28)+0.24*swim,1.56*t+4.2,2.20,0.54+0.11*swim,pixel,t);
    float vignette=1.0-0.095*min(1.0,dot(p*vec2(0.52,0.76),p*vec2(0.52,0.76)));
    col=pow(max(col*vec3(0.998,1.115,1.115)*vignette,vec3(0.0)),vec3(0.86));
    gl_FragColor=vec4(clamp(col,0.0,1.0),1.0);
}
