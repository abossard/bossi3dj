/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Torsion and Strike Press. A suspended braid of forged foil coils under load. Opposing dies press an incandescent billet.",
  "CREDIT": "Original for bossi3dj by Codex, November 2026.",
  "CATEGORIES": ["Generator"],
  "INPUTS": [
    {"NAME":"motionClock","TYPE":"float","MIN":0,"MAX":1000000,"DEFAULT":0},
    {"NAME":"opposite","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"bodyHue","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"accentHue","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"detail","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"shape","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.5},
    {"NAME":"bass","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"kick","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"snare","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"hats","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"energy","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"width","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0}
  ]
}*/

const float TAU = 6.28318531;

vec3 pigment(float h) {
    vec3 wheel = clamp(abs(fract(h+vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return 0.036+0.964*wheel*wheel*(3.0-2.0*wheel);
}

float band(float d, float radius, float feather) {
    return 1.0-smoothstep(radius-feather,radius+feather,abs(d));
}

// An elliptical strip swept along a spatial curve. For a given screen x its
// cross-section lies in the yz plane, so each pixel needs just one ray/ellipse
// intersection per strip. z supplies actual occlusion when the ribbons cross.
vec4 ribbon(vec2 p, float id, float pixel, out float z, out vec2 castShadow) {
    z = -10.0;
    float t = motionClock*0.53;
    float x = p.x;
    float strand = id*TAU/3.0;
    float bend = sin(1.62*x-0.22*t);
    float waist = exp(-2.8*(x+0.11)*(x+0.11));
    float arc = 0.31 + 0.22*shape + 0.16*bass - 0.18*waist;
    float phase = (3.34+0.52*shape)*x + t + strand + 0.34*bend
                + 0.23*kick*waist - 0.8*x*width;
    float phaseSlope = 3.34+0.52*shape+0.551*cos(1.62*x-0.22*t)-0.8*width;
    float sa = sin(phase), ca = cos(phase);
    float backbone = 0.035 + 0.21*bend + 0.15*x;
    float axisY = backbone + arc*sa;
    float axisZ = arc*ca;
    float twist = phase*0.83 + 0.47*sin(x*2.3-0.24*t+id) + strand*0.48;
    float ct = cos(twist), st = sin(twist);
    float major = (0.215+0.080*shape+0.028*bass)*(1.0-0.10*id);
    float minor = 0.048+0.018*shape;
    float aa = major*major, bb = minor*minor;
    float variance = aa*ct*ct + bb*st*st;
    float projected = sqrt(variance);
    float dy = p.y-axisY;
    // A lamp above the braid casts a soft strip shadow down onto the next fold.
    castShadow = vec2(axisZ,1.0-smoothstep(projected,projected+0.085,abs(dy+0.095)));
    float mask = 1.0-smoothstep(projected-1.4*pixel,projected+1.4*pixel,abs(dy));
    if (mask <= 0.0) return vec4(0.0);
    float semicircle = sqrt(max(0.0,1.0-dy*dy/variance));
    float dz = ((aa-bb)*ct*st*dy + major*minor*projected*semicircle)/variance;
    z = axisZ+dz;
    float u = (ct*dy+st*dz)/major;
    float v = (-st*dy+ct*dz)/minor;
    vec2 normalYZ = vec2(ct*u/major-st*v/minor, st*u/major+ct*v/minor);
    float arcSlope = 1.008*(x+0.11)*waist;
    float ySlope = 0.15+0.34*cos(1.62*x-0.22*t)+arcSlope*sa+arc*ca*phaseSlope;
    float zSlope = arcSlope*ca-arc*sa*phaseSlope;
    float twistSlope = phaseSlope*0.83+1.081*cos(x*2.3-0.24*t+id);
    float nx = -dot(normalYZ,vec2(ySlope-dz*twistSlope,zSlope+dy*twistSlope));
    vec3 n = normalize(vec3(nx,normalYZ));
    vec3 r = reflect(vec3(0.0,0.0,-1.0),n);

    // Long softboxes and a warm practical are reflected in the bent surface.
    // The image features a turquoise alloy, a copper foil and an unpainted sheet.
    vec3 body = pigment(0.509+bodyHue);
    vec3 copper = pigment(0.064+accentHue);
    vec3 pearl = mix(body,vec3(0.97,0.93,0.86),0.79);
    vec3 alloy = id < 0.5 ? mix(body,pearl,0.15) : (id < 1.5 ? copper : pearl);
    float top = smoothstep(-0.45,0.76,r.y);
    float darkCard = smoothstep(-0.18,0.13,r.y+0.35*r.z)
                   * (1.0-smoothstep(0.13,0.30,r.y+0.35*r.z));
    float longBox = band(r.y+0.29*r.x-0.46,0.15,0.095);
    float sideBox = band(r.x-0.74*r.z+0.35,0.16,0.085);
    float grazing = 1.0-clamp(n.z,0.0,1.0);
    vec3 color = alloy*(0.19+0.47*top)*(1.0-0.71*darkCard);
    color += mix(alloy,vec3(1.0),0.69)*longBox*(0.39+0.22*energy);
    color += mix(copper,pearl,0.20)*sideBox*(0.27+0.10*snare);
    color += pearl*0.28*grazing*grazing;

    // A rolled lip and paired grooves stay attached to the metal as it turns.
    float rim = smoothstep(0.865,0.97,abs(u));
    float groove = band(abs(u)-0.79,0.020,0.013) + band(abs(u)-0.68,0.009,0.009);
    color *= 1.0-detail*(0.32*groove + 0.050*(0.5+0.5*cos(u*65.0+2.6*x)));
    color = mix(color,mix(copper,pearl,0.48)*(0.53+0.43*top+0.16*hats),rim*0.78);
    float foot = smoothstep(-0.48,0.45,z);
    color *= 0.64+0.36*foot;
    return vec4(color,mask);
}

void sortPair(inout float a, inout vec4 ca, inout float b, inout vec4 cb) {
    if (a > b) {
        float z = a; a = b; b = z;
        vec4 c = ca; ca = cb; cb = c;
    }
}

vec3 torsionStage(vec2 p) {
    float t = motionClock*0.095;
    vec3 body = pigment(0.509+bodyHue);
    vec3 warm = pigment(0.064+accentHue);
    // A broad, softly lit cyclorama gives the front strips a silhouette at either CG hue.
    vec2 pool = (p-vec2(-0.37,0.19))*vec2(0.76,1.0);
    float falloff = exp(-1.2*dot(pool,pool));
    float lift = 0.24+0.23*clamp(0.5+0.5*p.y,0.0,1.0);
    vec3 col = vec3(0.016,0.018,0.025) + body*(0.047+lift*falloff)
             + warm*0.052*exp(-1.8*abs(p.x-1.1));
    float caustic = sin(0.86*p.x+0.46*t+0.37*p.y)*0.26-p.y-0.66;
    col += body*exp(-caustic*caustic*17.0)*0.066*(0.67+0.33*detail);
    float shadow = exp(-11.0*(p.y+0.56-0.12*p.x)*(p.y+0.56-0.12*p.x));
    return col*(1.0-0.26*shadow);
}

vec3 torsion(vec3 col, vec2 p, float pixel) {
    float z0, z1, z2;
    vec2 s0, s1, s2;
    vec4 c0 = ribbon(p,0.0,pixel,z0,s0);
    vec4 c1 = ribbon(p,1.0,pixel,z1,s1);
    vec4 c2 = ribbon(p,2.0,pixel,z2,s2);
    c0.rgb *= 1.0-0.46*max(s1.y*smoothstep(0.02,0.34,s1.x-z0),s2.y*smoothstep(0.02,0.34,s2.x-z0));
    c1.rgb *= 1.0-0.46*max(s0.y*smoothstep(0.02,0.34,s0.x-z1),s2.y*smoothstep(0.02,0.34,s2.x-z1));
    c2.rgb *= 1.0-0.46*max(s0.y*smoothstep(0.02,0.34,s0.x-z2),s1.y*smoothstep(0.02,0.34,s1.x-z2));
    sortPair(z0,c0,z1,c1);
    sortPair(z1,c1,z2,c2);
    sortPair(z0,c0,z1,c1);
    col = mix(col,c0.rgb,c0.a);
    col = mix(col,c1.rgb,c1.a);
    return mix(col,c2.rgb,c2.a);
}

// The rear die bank has a separate pitch and stroke. The main bank reveals it
// through its throats and between the pistons at the back of the platen.
vec3 dieBank(vec3 under,vec2 p,float rear,float pixel,float billetRadius,float travel) {
    float t = motionClock*0.60;
    float side = p.y < 0.0 ? -1.0 : 1.0;
    float pitch = mix(0.55+0.17*shape+width*0.12,0.40,rear);
    // The setting dies on the right of centre line up across the billet.
    float setting = exp(-24.0*(p.x/pitch-0.5)*(p.x/pitch-0.5));
    float x = p.x/pitch + 0.27*side*(1.0-setting) + 0.36*rear;
    float index = floor(x);
    float u = fract(x)-0.5;
    float distance = abs(u);
    float cycle = 0.5+0.5*cos(t*(1.0-0.16*rear) + index*1.79 + side*(0.88+0.58*width));
    float hammer = smoothstep(0.0,1.0,cycle);
    float gap = 0.105+0.48*hammer+0.09*(1.0-shape)-kick*(0.063+0.09*hammer);
    gap = max(0.048,gap-0.055*rear);
    if (index == 0.0 && rear < 0.5) gap = billetRadius*(0.96-0.22*kick);
    gap += travel;
    float chamfer = max(0.0,distance-0.23)*0.52 + max(0.0,-u-0.35)*0.18;
    float d = abs(p.y)-gap-chamfer;
    float shaft = 0.26+0.17*(1.0-smoothstep(0.17,0.29,d));
    float collar = smoothstep(0.30,0.315,d)*(1.0-smoothstep(0.365,0.38,d));
    shaft += 0.095*collar;
    float mask = smoothstep(-1.5*pixel,1.5*pixel,d)
               * (1.0-smoothstep(shaft-pixel/pitch,shaft+pixel/pitch,distance));
    if (mask <= 0.0) return under;
    vec3 gunmetal = pigment(0.61+bodyHue);
    vec3 hot = pigment(0.057+accentHue);
    vec3 steel = mix(gunmetal,vec3(0.78,0.83,0.88),0.63);
    float normalX = clamp(u/shaft,-1.0,1.0);
    float curve = sqrt(max(0.0,1.0-normalX*normalX));
    float key = band(normalX+0.43,0.16,0.08);
    float black = band(normalX-0.31,0.15,0.05);
    vec3 metal = steel*(0.12+0.42*curve+0.35*key-0.27*black);
    float hotNose = 1.0-smoothstep(0.045,0.17,d);
    metal = mix(metal,hot*(0.25+0.57*curve)+steel*(0.10+0.44*key),
                hotNose*(0.82-0.36*rear));
    float polished = band(d-0.021,0.013,1.25*pixel);
    float coldRim = band(distance-shaft+0.018,0.009,1.25*pixel/pitch);
    metal += hot*polished*(0.42+0.31*snare)+steel*coldRim*(0.14+0.28*hats);
    metal *= 1.0-detail*(0.04*(0.5+0.5*cos(135.0*d+2.0*u))
                          +0.35*band(d-0.12,0.007,2.0*pixel));
    metal += steel*collar*(0.17+0.21*key);
    float inset = clamp((d-0.44)*4.0,0.0,1.0)*band(normalX+0.06,0.18,0.035);
    metal *= 1.0-0.43*inset*detail;
    metal = mix(metal,gunmetal*0.13+metal*0.18,rear);
    return mix(under,metal,mask);
}

void main() {
    float pixel = 2.0/RENDERSIZE.y;
    vec2 camera = (2.0*gl_FragCoord.xy-RENDERSIZE.xy)/RENDERSIZE.y;
    if (opposite <= 0.0) {
        gl_FragColor = vec4(clamp(torsion(torsionStage(camera), camera, pixel),0.0,1.0),1.0);
        return;
    }
    float t = motionClock*0.30;
    float ridge = -0.22*camera.x + 0.028*sin(2.4*camera.x+t) + 0.014*sin(5.0*camera.x-0.71*t);
    vec2 p = vec2(camera.x,camera.y-ridge);
    float y = abs(p.y);
    vec3 hot = pigment(0.057+accentHue);
    vec3 gold = mix(pigment(0.113+accentHue),vec3(1.0),0.30);
    vec3 steel = pigment(0.61+bodyHue);
    float heat = exp(-5.5*y)*(0.23+0.09*energy);
    vec3 col = vec3(0.018,0.016,0.026)+steel*0.04+hot*heat;
    float wave = 0.5+0.5*sin(p.x*3.43-t+0.31*sin(6.0*p.x+t*0.6));
    float pitch = 0.55+0.17*shape+0.12*width;
    float contact = exp(-70.0*(p.x/pitch-0.5)*(p.x/pitch-0.5));
    float girth = (0.029+0.038*wave+0.042*bass)*(1.0-contact*(0.12+0.13*kick));
    float close = smoothstep(0.0,0.95,opposite);
    float travel = 1.22*(1.0-smoothstep(0.0,0.9,sqrt(opposite)));
    col = mix(torsionStage(camera), col, smoothstep(0.03,0.65,opposite));
    col = dieBank(col,p,1.0,pixel,girth,travel);
    // The dies gather the three strips onto a common work plane. They still
    // pass behind each other as their thickness collapses into the hot stock.
    if (opposite < 0.98) {
        float thickness = mix(1.0,0.043,close);
        vec2 folded = vec2(camera.x, (camera.y-ridge*close)/thickness);
        col = torsion(col,folded,pixel/thickness);
    }
    float billet = 1.0-smoothstep(girth-2.0*pixel,girth+2.0*pixel,y);
    float relativeY = clamp(p.y/girth,-1.0,1.0);
    float core = 1.0-abs(relativeY);
    float scale = 0.5+0.5*sin(9.3*p.x+relativeY*2.1-t*0.74+sin(16.0*p.x+relativeY));
    vec3 steelHeat = mix(hot*(0.44+0.30*scale),gold,0.13+0.66*core);
    steelHeat += gold*band(relativeY+0.42,0.095,0.07)*(0.18+0.11*hats);
    steelHeat += gold*contact*(0.15+0.24*kick)*abs(relativeY);
    float heatUp = smoothstep(0.56,0.97,opposite);
    col = mix(col,steelHeat,billet*heatUp);
    col += hot*exp(-max(0.0,y-girth)*25.0)*(1.0-billet)*(0.15+0.16*snare)*heatUp;
    col = dieBank(col,p,0.0,pixel,girth,travel);
    gl_FragColor = vec4(clamp(col,0.0,1.0),1.0);
}
