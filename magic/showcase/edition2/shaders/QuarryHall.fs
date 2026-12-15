/*{
  "ISFVSN":"2.0",
  "DESCRIPTION":"Sluice Hall and Black Quarry. Ribbed spillway vaults open into a fracture between wet granite faces.",
  "CREDIT":"Original artwork for bossi3dj by Codex, November 2026",
  "CATEGORIES":["Generator"],
  "INPUTS":[
    {"NAME":"motionClock","TYPE":"float","MIN":0.0,"MAX":1000000.0,"DEFAULT":0.0},
    {"NAME":"opposite","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"bodyHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"accentHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"detail","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"shape","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"bass","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"kick","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"snare","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"hats","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"energy","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"width","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5}
  ]
}*/

// Reference: the changing corridor widths and tipping planes in Richard Serra's
// The Matter of Time, Guggenheim Bilbao. hextunnel.txt (synesthesia-visuals)
// informed the repeated structure. Both spaces and their materials are original.
vec3 stoneColor(float h,float s,float v) {
    vec3 ramp=clamp(abs(fract(h+vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return v*mix(vec3(1.0),ramp,s);
}
float seed2(vec2 p) {
    vec2 a=fract(p*vec2(0.1031,0.1137));
    a+=dot(a,a.yx+19.19);
    return fract((a.x+a.y)*a.x);
}
// Three coplanar samples give fractured surfaces flat cleavage planes. Adjacent
// cells share vertices, so the rock never tears or swims when the camera moves.
float mineral(vec2 p) {
    vec2 cell=floor(p), f=fract(p);
    float diagonal=step(f.x,f.y);
    vec2 corner=vec2(1.0-diagonal,diagonal);
    float h0=seed2(cell), h1=seed2(cell+corner), h2=seed2(cell+1.0);
    return h0*(1.0-max(f.x,f.y))+h1*abs(f.x-f.y)+h2*min(f.x,f.y);
}
float softBand(float phase) {
    return sin(phase)*(1.0-smoothstep(0.60,2.55,fwidth(phase)));
}
float line(float d,float radius) {
    float aa=max(1.0/RENDERSIZE.y,0.70*fwidth(d));
    return 1.0-smoothstep(radius-aa,radius+aa,abs(d));
}
vec3 cameraRay(vec2 screen,vec3 from,vec3 to,float focal,float roll) {
    vec2 p=mat2(cos(roll),-sin(roll),sin(roll),cos(roll))*screen;
    vec3 f=normalize(to-from);
    vec3 right=normalize(cross(f,vec3(0.0,1.0,0.0)));
    return normalize(f*focal+p.x*right+p.y*cross(right,f));
}

float arch(vec2 p) {
    // A segmental vault lands on long vertical piers. Each casting has a rolled lip.
    vec2 crown=vec2(p.x,max(0.0,p.y-0.36)/(1.02+0.18*shape));
    return length(crown)-(1.02+0.25*width);
}

vec3 sluiceHall(vec2 p) {
    float t=motionClock;
    float yaw=0.13*sin(t*0.19);
    vec3 eye=vec3(0.13+yaw,-0.32+0.045*sin(t*0.12),-1.03+0.31*sin(t*0.16));
    vec3 rd=cameraRay(p,eye,vec3(-0.13,0.16,8.5),1.45,0.026*sin(t*0.11));
    vec3 cold=stoneColor(bodyHue+0.57,0.41,0.59);
    vec3 rust=stoneColor(accentHue+0.074,0.78,0.82);
    vec3 lamp=stoneColor(accentHue+0.100,0.42,1.0);
    float floorT=rd.y < -0.0001 ? (-1.15-eye.y)/rd.y : 200.0;
    float endT=(16.8-eye.z)/rd.z;
    float hitT=min(floorT,endT), mat=floorT<endT ? 1.0:0.0;
    vec3 n=vec3(0.0,1.0,0.0);
    float edge=2.0, rib=0.0, hitIndex=0.0;
    vec3 stonePos=eye+rd*hitT;
    // Each rib has a near face, bevel and a recessed return. Both sides pick
    // intersections on the camera ray, including the side facing the spillway.
    for(int j=0;j<12;j++){
        float bay=float(j);
        float z=0.12+1.38*bay;
        float at=(z-eye.z)/rd.z;
        vec2 xy=eye.xy+rd.xy*at;
        xy.x-=0.115*sin(0.56*bay+0.19*t);
        float e=arch(xy);
        float nextT=(z+0.23-eye.z)/rd.z;
        vec2 back=xy+rd.xy*(nextT-at);
        float backEdge=arch(back);
        if(at>0.0 && at<hitT && e>=0.0){
            hitT=at; mat=2.0; edge=e; rib=0.0; hitIndex=bay; stonePos=eye+rd*hitT;
            vec2 radial=vec2(xy.x,max(0.0,xy.y-0.36));
            radial/=max(length(radial),0.001);
            float rounded=0.82*exp(-18.0*e);
            n=normalize(vec3(-radial*rounded,-1.0+rounded));
        } else if(at>0.0 && at<hitT && e<0.0 && backEdge>0.0){
            float frac=-e/max(0.0001,backEdge-e);
            float distance=mix(at,nextT,frac);
            if(distance<hitT){
                hitT=distance; mat=2.0; edge=0.0; rib=frac; hitIndex=bay; stonePos=eye+rd*hitT;
                vec2 side=mix(xy,back,frac);
                n=normalize(vec3(-side.x,-max(0.0,side.y-0.36),0.09));
            }
        }
    }
    vec3 pos=eye+rd*hitT;
    float z=max(0.0,pos.z);
    float falloff=exp(-0.049*z);
    vec3 col;
    if(mat<0.5){
        vec2 gateUV=pos.xy-vec2(-0.10,0.19);
        float slit=exp(-4.6*abs(gateUV.x))*smoothstep(-1.54,-0.65,gateUV.y)*(1.0-smoothstep(0.91,2.34,gateUV.y));
        // At the vanishing point an amber practical spills from behind a steel door.
        float open=1.0-smoothstep(0.14+0.055*bass,0.21+0.055*bass,abs(gateUV.x));
        col=cold*0.15+rust*(0.33*slit+0.43*open);
    } else if(mat<1.5){
        vec2 flow=vec2(6.5*pos.x+0.42*pos.z,1.85*pos.z);
        float water=mineral(flow+vec2(0.0,-0.16*t));
        float wave=softBand(12.0*pos.z+2.4*water-0.61*t);
        float drain=exp(-2.1*abs(pos.x+0.09*sin(2.5*pos.z+0.2*t)));
        vec3 surf=cold*(0.12+0.07*water);
        surf+=rust*drain*(0.23+0.22*water+0.13*kick+0.06*wave);
        // The strip light is reflected in short runs where the wet floor faces it.
        float flare=exp(-6.0*abs(pos.x+0.11*wave+0.035*z-0.24));
        surf+=lamp*flare*(0.08+0.21*smoothstep(0.05,0.87,wave));
        float joints=abs(fract(0.77*z+0.08)-0.5);
        surf*=0.76+0.24*smoothstep(0.012,0.045,joints);
        col=surf;
    } else {
        vec2 uv=stonePos.xy+vec2(hitIndex*2.3,0.43*hitIndex);
        float mottle=mineral(uv*vec2(2.3,1.4)) + 0.40*mineral(uv*7.7);
        float pores=mineral(uv*37.0);
        float run=0.5+0.5*softBand(14.0*uv.x+3.0*mineral(uv*vec2(7.0,1.2)));
        float wet=0.17+0.62*smoothstep(0.4,0.77,run*0.6+0.42*mottle);
        float graze=max(dot(n,normalize(vec3(-0.82,0.57,-0.38))),0.0);
        vec3 base=mix(cold*0.67,rust*0.55,smoothstep(0.22,1.04,mottle)*0.56);
        col=base*(0.36+0.67*graze+0.15*mottle+0.050*(pores-0.5)*detail);
        vec3 refl=reflect(rd,n);
        float strip=exp(-5.6*abs(refl.x+0.24*refl.y-0.53));
        col+=lamp*wet*strip*(0.08+0.25*exp(-3.1*edge));
        float aged=1.0-smoothstep(0.016,0.079,edge);
        col+=rust*0.16*aged;
        // Lamps are in one spring line, not painted around every arch.
        float socket=line(edge-0.047,0.010)*smoothstep(0.29,0.68,abs(stonePos.x))
                     *exp(-3.0*abs(stonePos.y-0.11-0.29*sin(hitIndex)));
        col+=lamp*socket*(0.38+0.20*snare+0.13*hats);
        if(rib>0.0) col*=0.67+0.22*(1.0-rib)+0.18*graze;
        col*=0.90+0.10*cos(hitIndex*0.85);
    }
    col=mix(cold*0.28+rust*0.05,col,falloff);
    float mist=exp(-4.5*abs(rd.x+0.09*rd.y-0.018))*smoothstep(2.0,12.0,z);
    return col+rust*mist*(0.08+0.035*energy);
}

// Quarry coordinates are measured in lengths of the narrowest gap. The centre
// wanders along z and leans along y: near and far edges cannot line up as decals.
float crackCenter(vec2 yz) {
    return 0.25*yz.x+0.31*sin(0.89*yz.y)+0.13*abs(sin(1.63*yz.y+0.71))
          +0.17*mineral(vec2(yz.y*1.5,yz.x*0.72));
}
float rockDistance(vec3 p) {
    float axis=p.x-crackCenter(p.yz);
    float face=axis<0.0?-1.0:1.0;
    vec2 uv=p.xz+face*vec2(5.1,2.83);
    float tilt=0.105*p.x-0.037*p.z;
    float top=0.15*face+tilt+0.29*mineral(uv*1.48)+0.10*mineral(uv*4.0);
    float gap=(0.20+0.20*shape+0.085*bass)*(1.0+0.18*sin(1.4*p.z));
    gap+=0.060*mineral(vec2(p.z*4.0,p.y*5.0))+0.065*sin(4.0*p.y+0.9*p.z);
    float wall=gap-abs(axis);
    // A small negative radius rounds only the chipped top lip.
    return max(p.y-top,wall)+0.018*exp(-16.0*abs(p.y-top-wall));
}
vec3 rockNormal(vec3 p,float e) {
    return normalize(vec3(rockDistance(p+vec3(e,0.0,0.0))-rockDistance(p-vec3(e,0.0,0.0)),
                          rockDistance(p+vec3(0.0,e,0.0))-rockDistance(p-vec3(0.0,e,0.0)),
                          rockDistance(p+vec3(0.0,0.0,e))-rockDistance(p-vec3(0.0,0.0,e))));
}

vec3 blackQuarry(vec2 screen) {
    float t=motionClock;
    vec3 eye=vec3(0.65+0.27*sin(t*0.13),2.80,2.42+0.22*cos(t*0.11));
    vec3 rd=cameraRay(screen,eye,vec3(0.10,-0.25,-0.35),1.88,-0.36+0.11*(width-0.5));
    float floorT=(-0.91-eye.y)/min(-0.01,rd.y);
    float travel=max(0.0,(1.12-eye.y)/min(-0.01,rd.y));
    float d=1.0;
    for(int i=0;i<42;i++){
        vec3 here=eye+rd*travel;
        d=rockDistance(here);
        if(d<0.0018 || travel>=floorT) break;
        travel+=0.65*d;
    }
    travel=min(travel,floorT);
    vec3 pos=eye+rd*travel;
    vec3 body=stoneColor(bodyHue+0.60,0.38,0.58);
    vec3 shale=stoneColor(bodyHue+0.76,0.45,0.40);
    vec3 copper=stoneColor(accentHue+0.043,0.84,0.90);
    vec3 quartz=stoneColor(accentHue+0.106,0.37,0.99);
    float axis=pos.x-crackCenter(pos.yz);
    float core=exp(-6.0*abs(axis));
    if(travel>=floorT-0.015){
        float flow=0.53*mineral(vec2(pos.z*3.8-t*0.19,axis*4.2))
                  +0.47*mineral(vec2(pos.z*9.2-t*0.27,axis*5.6));
        float current=smoothstep(0.27,0.83,flow+0.23*core);
        return mix(shale*0.30,copper*0.86,current)*0.85 + quartz*core*(0.20+0.28*kick+0.11*hats);
    }
    vec3 n=rockNormal(pos,0.0045);
    vec3 key=normalize(vec3(-0.71,0.47,-0.45));
    float light=max(dot(n,key),0.0);
    // Folded bands continue over the top and through the vertical face. They
    // break into flakes as the sampling direction changes at a fracture.
    vec2 uv=vec2(0.64*pos.x+0.76*pos.z+0.58*pos.y,1.42*pos.y+0.31*pos.x-0.49*pos.z);
    float m=mineral(uv*2.4)+0.36*mineral(uv*6.0);
    float split=pos.x<crackCenter(pos.yz)?-0.64:0.19;
    float bedding=uv.y+0.174*m+0.095*sin(uv.x*2.4)+split;
    float phases=bedding*(23.0+8.0*detail);
    float striations=0.5+0.5*softBand(phases);
    float flake=mineral(uv*vec2(13.7,24.2));
    vec3 material=mix(body,shale,smoothstep(0.21,0.91,m));
    float side=1.0-smoothstep(0.19,0.92,n.y);
    float cavity=clamp((pos.y+0.96)*0.83,0.13,1.0);
    vec3 col=material*(0.22+0.64*light+0.14*m+0.07*striations+0.04*flake*detail);
    col*=mix(1.0,cavity,side);
    vec3 reflection=reflect(rd,n);
    float wet=0.25+0.57*smoothstep(0.37,0.79,m);
    float shine=exp(-6.8*abs(reflection.y+reflection.x*0.29-0.32));
    col+=mix(body,quartz,0.33)*wet*shine*(0.11+0.18*striations);
    float veins=smoothstep(0.92,0.995,0.5+0.5*softBand(phases*0.42+0.9*m))
              *smoothstep(0.26,0.84,m+0.13*flake);
    col=mix(col,mix(body,quartz,0.50)*(0.58+0.27*light),veins*(0.48+0.41*detail));
    float reflectionHeat=exp(-2.8*abs(axis))*(0.40+0.60*side);
    col+=copper*reflectionHeat*(0.12+0.25*snare+0.16*energy)*(0.8+0.37*striations);
    return col;
}

void main(){
    vec2 p=(isf_FragNormCoord*2.0-1.0)*vec2(RENDERSIZE.x/RENDERSIZE.y,1.0);
    vec3 col;
    if(opposite<=0.001) col=sluiceHall(p);
    else if(opposite>=0.999) col=blackQuarry(p);
    else{
        float gate=abs(p.x-0.28*p.y+0.13*sin(2.2*p.y));
        float travel=opposite*(RENDERSIZE.x/RENDERSIZE.y+0.73)-0.18-gate;
        col=travel>0.0?blackQuarry(p):sluiceHall(p);
        float leaf=1.0-smoothstep(0.002,0.10,abs(travel));
        vec3 bevel=stoneColor(bodyHue+0.62,0.48,0.085)
                   +stoneColor(accentHue+0.083,0.73,0.64)*exp(-60.0*abs(travel+0.062));
        col=mix(col,bevel,leaf);
    }
    gl_FragColor=vec4(clamp(col,0.0,1.0),1.0);
}
