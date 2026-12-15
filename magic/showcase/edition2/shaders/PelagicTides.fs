/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Tidal Glass and Night Bloom. Sunlit shoals open into a pelagic drift beneath a refracted ceiling of water.",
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
    vec3 primaries = clamp(abs(fract(h+vec3(0.0,0.66667,0.33333))*6.0-3.0)-1.0,0.0,1.0);
    return mix(vec3(0.055),vec3(1.0),primaries*primaries*(3.0-2.0*primaries));
}

float below(float edge, float aa, float value) {
    return 1.0-smoothstep(edge-aa,edge+aa,value);
}

// Sine-free, repeatable hand-print grain. It never changes from one frame to the next.
float grainAt(vec2 cell) {
    vec3 v = fract(vec3(cell.x,cell.y,cell.x)*vec3(0.1031,0.11369,0.13787));
    v += dot(v,v.yzx+19.19);
    return fract((v.x+v.y)*v.z);
}

vec3 tidalGlass(vec2 p, float pixel) {
    float t = motionClock*0.19;
    vec3 salmon = mix(pigment(0.043+accentHue),vec3(0.99),0.26);
    vec3 teal = pigment(0.519+bodyHue);
    vec3 orchid = mix(pigment(0.89+accentHue),vec3(0.8),0.28);
    vec3 pearl = mix(pigment(0.119+accentHue),vec3(1.0),0.56);
    float horizon = 0.03+0.08*(shape-0.5);
    vec2 sun = vec2(-0.46-0.20*width,horizon+0.23+0.12*shape);
    float radius = 0.30+0.13*shape+0.025*bass;
    vec2 disc = p-sun;
    float distanceToSun = length(disc);
    vec3 sky = mix(salmon,orchid*0.46+teal*0.13,smoothstep(horizon,1.17,p.y));
    sky = mix(sky,pearl,0.17*exp(-3.0*distanceToSun));
    float sunMask = below(radius,2.0*pixel,distanceToSun);
    float sunShade = 0.5+0.5*clamp(disc.y/radius,-1.0,1.0);
    sky = mix(sky,mix(salmon*0.93,pearl,0.35+0.62*sunShade),sunMask);
    float arc = below(0.006,1.4*pixel,abs(distanceToSun-radius-0.033));
    sky += pearl*arc*0.2*detail;
    // Dry-brush cloud bands briefly cross the luminous disk.
    float cloudY = 0.16*sin(1.6*p.x+0.2*t) + 0.044*cos(4.0*p.x-t*0.17);
    float cloud = smoothstep(0.68,0.98,sin(17.0*(p.y-cloudY)))
                * smoothstep(0.14,0.84,cos(2.2*p.x+7.0*p.y+0.16*t));
    sky = mix(sky,orchid*0.68+salmon*0.16,cloud*detail*0.29);

    // Three continuous shore profiles overlap from the far bank to the tide line.
    for (int i=0; i<3; ++i) {
        float layer = float(i);
        float u = p.x*(1.0+0.30*layer)+layer*2.8;
        float ridge = horizon+0.19-0.064*layer+0.065*sin(u*2.15)
                    +0.034*cos(4.8*u+layer)+0.013*sin(10.6*u);
        vec3 cut = mix(orchid*0.64,teal*0.16+salmon*0.12,layer*0.5);
        sky = mix(sky,cut,below(ridge,1.5*pixel,p.y));
    }

    float depth = max(horizon-p.y,0.0);
    float far = exp(-2.6*depth);
    vec3 sea = mix(teal*0.25+orchid*0.08,teal*0.39+salmon*0.12,far);
    // Near wavelets are longer, more widely spaced and travel more slowly than surface glints.
    float rows = log(1.0+3.6*depth)*26.0;
    float wobble = sin(p.x*5.6+depth*12.0+t)+0.34*sin(12.7*p.x-0.70*t+depth*22.0);
    float line = cos(rows+0.72*wobble-0.40*t);
    float crest = smoothstep(0.45-0.1*bass,0.91,line);
    float w = 0.13+0.31*depth+0.10*width;
    float offset = (p.x-sun.x-wobble*(0.023+0.07*depth))/w;
    float reflected = exp(-offset*offset);
    float breakup = smoothstep(-0.35,0.68,sin(9.0*p.x+rows*0.45+t)+0.43*wobble);
    sea += teal*crest*(0.10+0.13*detail)*(1.0-reflected);
    sea = mix(sea,salmon*(0.65+0.18*far),reflected*(0.23+0.58*crest));
    sea += pearl*reflected*crest*breakup*(0.28+0.22*hats+0.10*snare);
    sea += teal*breakup*crest*energy*0.066;
    float sand = 0.07*sin(3.2*p.x+0.22*t) + 0.013*cos(8.7*p.x)
               - 0.74 + 0.06*p.x + 0.10*kick;
    float sandMask = below(sand,2.0*pixel,p.y) * smoothstep(-0.65,0.70,p.x);
    vec3 sandColor = mix(salmon*0.44,orchid*0.39,0.45+0.36*sin(12.0*p.y+p.x));
    sea = mix(sea,sandColor,sandMask);
    float foam = below(0.011,2.0*pixel,abs(p.y-sand));
    sea += pearl*foam*(0.19+0.20*snare)*smoothstep(-0.7,0.8,p.x);
    vec3 col = mix(sky,sea,below(horizon,pixel*1.5,p.y));
    col += (grainAt(floor(gl_FragCoord.xy))-0.5)*(0.012+0.015*detail);
    return col;
}

mat2 rotation2(float a) {
    return mat2(cos(a),sin(a),-sin(a),cos(a));
}

// The pool of sky and three shafts share a point of origin with the sunset.
// A narrow source near the ceiling spreads and extinguishes in the water below.
float daylight(vec2 p, float t, float sunX) {
    float depth = max(0.0,1.19-p.y);
    float f = p.x-sunX;
    float drift = 0.042*sin(t*0.47+3.0*depth)+0.032*cos(2.2*depth-t*0.29);
    float a = (f-0.16*depth-drift)/(0.05+0.14*depth);
    float b = (f-0.16-0.46*depth-drift*1.3)/(0.034+0.075*depth);
    float c = (f+0.18+0.14*depth+drift*0.5)/(0.026+0.065*depth);
    return (exp(-a*a)*0.62+exp(-b*b)*0.37+exp(-c*c)*0.26)*exp(-0.92*depth);
}

vec3 ocean(vec2 p, float t, float dive, float sunX, float shafts) {
    vec3 blue = pigment(0.547+bodyHue);
    vec3 green = pigment(0.489+bodyHue);
    vec3 sunColor = mix(pigment(0.106+accentHue),vec3(1.0),0.68);
    float depth = clamp(1.12-p.y,0.0,2.8);
    float attenuation = exp(-1.48*depth);
    float dome = exp(-1.55*(p.x-sunX)*(p.x-sunX));
    vec3 col = vec3(0.0025,0.005,0.008) + blue*(0.012+0.25*attenuation);
    col += green*(0.10*dome*attenuation + 0.28*shafts);
    col += mix(green,sunColor,0.41)*shafts*0.23;

    // Ripples are seen in foreshortening across the underside of the ceiling.
    float roof = smoothstep(0.38,1.03,p.y);
    if (roof > 0.0) {
        float ripple = sin(p.x*7.3 + 2.6*sin(p.x*2.8-t*0.54) + t*0.67);
        float z = 1.0/(0.56+max(0.0,1.2-p.y));
        float wave = sin(z*33.0 + ripple*1.6+2.8*sin(p.x*2.6-z*3.5+t*0.37)-t*0.9);
        float crossing = sin(z*13.0 - 4.2*p.x + 1.3*cos(p.x*5.1+t*0.31));
        float caustic = smoothstep(0.48,0.91,wave)*smoothstep(-0.16,0.95,crossing);
        col += green*roof*caustic*(0.08+0.16*dome)*(0.73+0.25*detail);
        float sx = (p.x-sunX+0.065*ripple)/(0.23+0.09*shape);
        float sy = (p.y-(0.86+0.065*dive))/(0.10+0.024*sin(4.0*p.x+t*0.21));
        float window = exp(-sx*sx-sy*sy);
        col += sunColor*window*(0.25+0.22*caustic+0.08*hats);
    }
    return col;
}

// Each depth plane has world-space particle positions. Descent, camera drift
// and the local current move near flakes farther than particles across the bay.
float snow(vec2 p, vec2 eye, float depth, float t, float pixel) {
    vec2 space = p*depth + eye;
    space += t*vec2(0.050,-0.055)*(0.72+0.18*depth);
    space.x += 0.16*sin(space.y*1.4+t*0.29);
    vec2 cell = floor(space*2.8);
    vec2 f = fract(space*2.8);
    float seed = grainAt(cell+depth*17.0);
    if (seed < 0.70) return 0.0;
    vec2 center = 0.18+0.64*vec2(fract(seed*29.47),fract(seed*93.41));
    vec2 off = (f-center)/2.8;
    off.x *= 1.32;
    off.y += off.x*(0.45-seed);
    float radius = 0.0037+0.008*fract(seed*17.4);
    float blur = pixel*depth + 0.004/(0.3+depth);
    float mote = below(radius,blur,length(off));
    return mote*(0.20+0.56*fract(seed*13.6))*exp(-0.24*depth);
}

// Two ruffled oral arms and finer trailing tentacles are drawn behind the
// transparent skirt. Their lengths, folds and widths all taper continuously.
vec3 arms(vec3 under, vec2 q, float span, float stage, float phase, float pixel,
          vec3 amber, vec3 mint, float distance) {
    float down = max(0.0,-q.y);
    float flow = 0.20*sin(3.2*down-0.76*phase) + 0.13*width;
    float density = exp(-0.29*distance);
    vec3 color = under;
    for (int i=0; i<8; ++i) {
        float n = float(i);
        float laggedSpan = span+0.0335*(sin(phase-down*2.8)-sin(phase));
        float at = (n-3.5)*laggedSpan*0.240;
        float stop = 0.78 + 0.47*(0.5+0.5*sin(n*2.71+1.1));
        float lengthMask = (1.0-smoothstep(stop-0.19,stop,down))*stage;
        float phaseLag = down*(5.4+0.18*n)-phase+n*0.41;
        float center = at*(1.0-0.14*down) + down*(flow+0.09*sin(phaseLag));
        float d = abs(q.x-center);
        float radius = mix(0.0095,0.003,smoothstep(0.04,stop,down));
        float thread = below(radius,pixel*1.1,d);
        color += mix(mint,amber,0.20+0.26*sin(n))*thread*lengthMask*density*(0.37+0.10*snare);
    }
    for (int i=0;i<2;++i) {
        float n = float(i);
        float end = 1.02-0.20*n;
        float along = clamp(down/end,0.0,1.0);
        float tail = 1.0-smoothstep(0.58,1.0,along);
        float fold = 10.0*down+3.0*n-0.63*phase;
        float mid = (n-0.55)*span*0.43 + down*flow + 0.068*sin(fold)*(0.3+down);
        float frill = 0.5+0.5*cos(fold*1.80+2.0*sin(fold));
        float breadth = max(0.008,(0.056+0.040*frill+0.015*bass)*tail);
        float axis = (q.x-mid)/breadth;
        float mask = below(1.0,pixel/breadth,abs(axis))*tail*stage;
        float silk = 0.5+0.5*cos(2.4*axis+1.7*sin(fold)+fold*0.70);
        vec3 tissue = mix(amber*0.17+mint*0.19,amber*0.76+mint*0.26,silk);
        color = mix(color,tissue,mask*density*(0.30+0.56*frill));
        color += mint*mask*density*0.23*smoothstep(0.62,0.96,abs(axis));
    }
    return color;
}

vec3 animal(vec3 under, vec2 p, vec2 center, float size, float angle, float phase,
            float distance, float pixel, float t, float sunX, float ambientShaft) {
    vec2 q = rotation2(angle)*(p-center)/size;
    if (abs(q.x)>0.97 || q.y>0.65 || q.y < -1.32) return under;
    float px = pixel/size;
    phase += 0.47*sin(phase+0.58);
    q.y += 0.042*cos(phase);
    float breath = 0.5+0.5*sin(phase);
    float span = 0.49+0.060*shape+0.067*breath+0.035*bass;
    float height = 0.31+0.114*(1.0-breath)+0.025*kick;
    float u = q.x/span;
    float ring = sqrt(max(0.0,1.0-u*u));
    float sideRipple = 0.010*cos(24.0*u-0.41*phase);
    float hem = 0.028*u*u+0.014*sin(3.2*u+0.38*phase);
    float backLip = hem+0.084*ring+sideRipple;
    float frontLip = hem-0.085*ring+sideRipple;
    float distLight = exp(-0.33*distance);
    vec3 mint = mix(pigment(0.493+bodyHue),vec3(0.91,0.99,1.0),0.25);
    vec3 amber = mix(pigment(0.971+accentHue),pigment(0.071+accentHue),0.48);
    vec3 ivory = mix(mint,vec3(0.97,0.92,0.88),0.58);
    vec3 waterLight = pigment(0.522+bodyHue);
    float fringe = below(span,px*1.4,abs(q.x));
    float back = below(0.008,px*1.5,abs(q.y-backLip))*fringe;
    bool nearBell = distance < 0.38;
    vec2 lamp = rotation2(angle)*normalize(vec2(sunX + 0.11*sin(t*0.53),1.34)-center);
    float rearLight = 1.0;
    if (nearBell) {
        // Rear lip is seen through the whole bell. Only a small part catches the sky window.
        float glancing = (u+0.64-0.14*lamp.x)/0.22;
        rearLight = 0.065+0.57*exp(-glancing*glancing);
    }
    vec3 color = under+mint*back*(0.17+0.19*distLight)*rearLight;
    if (q.y < backLip) {
        float stage = below(backLip,px*1.3,q.y);
        color = arms(color,vec2(q.x,q.y-backLip),span,stage,phase,px,amber,mint,distance);
    }

    vec2 shell = vec2(u,(q.y-hem)/height);
    float radius = length(shell);
    float shellMask = below(1.0,px*1.5/height,radius)*smoothstep(frontLip-px,frontLip+px,q.y);
    if (shellMask > 0.0) {
        float z = sqrt(max(0.0,1.0-dot(shell,shell)));
        float meridian = atan(shell.x,z+0.005);
        float longitude = meridian*14.0 + 0.42*sin(4.0*shell.y+phase*0.32);
        float rib = pow(0.5+0.5*cos(longitude),4.0);
        float rim = smoothstep(0.73,0.995,radius);
        float interior = below(0.90,0.06,radius);
        // Light refracts through the thickest central tissue. The two opposing
        // curves in the rim separate the inner wall from the external surface.
        vec2 offset = rotation2(-angle)*vec2(u,-shell.y*0.46)*size*(0.075+0.09*z);
        float bentLight = daylight(p+offset,t,sunX)-ambientShaft;
        float fresnel = (1.0-z)*(1.0-z);
        vec3 glass = color*(1.0-0.27*rim)+mint*clamp(bentLight,-0.30,0.47)*0.43;
        float innerWall = below(0.015,px/height,abs(radius-0.89));
        float edge = below(0.022,px/height,abs(radius-0.975));
        vec3 tissue = mix(mint*0.64,amber,0.36+0.22*(0.5+0.5*cos(meridian)));
        glass += tissue*(0.083+0.17*z+0.20*rib*detail);
        if (nearBell) {
            vec3 n = normalize(vec3(shell.x/span,shell.y/height,z/(span*0.82)));
            vec3 key = normalize(vec3(lamp,0.18));
            float facing = max(0.0,dot(n,key));
            // Different parts of the inner wall refract the overhead window as the
            // umbrella contracts. Its highlight narrows and rejoins the outside edge.
            float arc = atan(shell.y,shell.x+0.0001);
            float innerRadius = 0.924+0.045*cos(2.1*arc+0.23*sin(phase));
            float inner = below(0.013,px/height,abs(radius-innerRadius));
            float innerPatch = smoothstep(0.09,0.81,cos(2.8*arc-0.95+0.28*sin(phase)));
            float seam = below(0.011,px/height,abs(radius-0.980));
            float lens = smoothstep(0.20,0.91,facing)*smoothstep(-0.14,0.44,shell.y);
            float broken = 0.56+0.44*smoothstep(-0.66,0.62,cos(5.4*arc+0.38*sin(phase)));
            glass += ivory*(0.59*seam*broken+0.24*inner*innerPatch)*lens;
            glass += mix(waterLight,ivory,0.36)*fresnel*(0.025+0.17*lens);
            glass *= 1.0-0.16*rim*(1.0-lens);
        } else {
            glass += ivory*(0.20*innerWall+0.39*edge+0.21*fresnel);
        }
        // Four translucent radial pouches, displaced within the bell rather
        // than painted over its silhouette. Their colour extinguishes at range.
        vec2 womb = vec2(shell.x,(shell.y-0.14)*1.60);
        float lobeAngle = atan(womb.y,womb.x+0.00001);
        float pouches = 0.21+0.115*cos(4.0*lobeAngle+0.15*sin(phase));
        float pouch = below(0.032,0.033,abs(length(womb)-pouches));
        glass += amber*pouch*interior*(0.19+0.13*bass+0.055*snare);
        float patina = pow(0.5+0.5*cos(longitude*0.53+shell.y*15.0-0.42*phase),6.0);
        glass += ivory*(0.028+0.11*hats)*patina*rib*(0.40+ambientShaft);
        float topLight = pow(max(0.0,-0.34*shell.x+0.64*shell.y+0.48*z),5.0);
        glass += ivory*topLight*(0.23+0.08*energy);
        color = mix(color,max(vec3(0.0),glass),shellMask*(0.40+0.60*distLight));
    }
    float front = below(0.014,px*1.45,abs(q.y-frontLip))*fringe;
    float lips = 0.57+0.43*cos(19.6*u+0.19*sin(phase));
    float frontLight = 1.0;
    if (nearBell) {
        float forward = (u+0.31-0.22*lamp.x)/0.30;
        float skim = (u-0.70-0.04*sin(phase))/0.12;
        frontLight = 0.10+0.89*exp(-forward*forward)+0.47*exp(-skim*skim);
    }
    color += ivory*front*(0.31+0.32*lips)*(0.74+0.13*hats)*frontLight;
    // Long-path scatter lowers contrast and absorbs warm hues on distant animals.
    vec3 scatter = (color-under)*mix(waterLight,vec3(1.0),distLight);
    return under+scatter*distLight;
}

vec3 pelagic(vec2 p, float pixel, float dive) {
    float t = motionClock*0.23;
    float sunX = -0.46-0.20*width;
    float shafts = daylight(p,t,sunX);
    vec3 col = ocean(p,t,dive,sunX,shafts);
    vec2 eye = vec2(0.14*sin(t*0.34)+0.44*(dive-1.0),1.95*(1.0-dive)+0.075*cos(t*0.25));
    vec3 snowLight = mix(pigment(0.52+bodyHue),vec3(0.83,0.99,1.0),0.38);
    float litDust = (0.15+0.60*shafts)*detail;
    col += snowLight*snow(p,eye,3.6,t,pixel)*litDust;
    col = animal(col,p,vec2(0.28,0.56)-eye/3.5,0.32,-0.32,2.10*t+2.5,2.8,pixel,t,sunX,shafts);
    col = animal(col,p,vec2(-1.19,0.42)-eye/2.8,0.43,0.30,2.75*t+4.8,2.1,pixel,t,sunX,shafts);
    vec2 mid = vec2(0.97+0.056*cos(t*0.41),0.13+0.082*sin(t*0.37))-eye/1.65;
    col = animal(col,p,mid,0.77,-0.29+0.052*cos(t*0.29),t*3.16+3.5,1.27,pixel,t,sunX,shafts);
    col += snowLight*snow(p,eye,1.65,t,pixel)*litDust;
    vec2 lead = vec2(-0.33+0.085*sin(t*0.42),0.17+0.105*cos(t*0.40))-eye/1.06;
    col = animal(col,p,lead,1.53,0.19+0.074*sin(t*0.37),t*3.92,0.15,pixel,t,sunX,shafts);
    col += snowLight*snow(p,eye,0.62,t,pixel)*(litDust+0.045*detail);
    return col;
}

void main() {
    float pixel = 2.0/RENDERSIZE.y;
    vec2 p = (2.0*gl_FragCoord.xy-RENDERSIZE.xy)/RENDERSIZE.y;
    float dive = smoothstep(0.0,1.0,opposite);
    vec3 color;
    if (dive <= 0.0) color = tidalGlass(p,pixel);
    else if (dive >= 1.0) color = pelagic(p,pixel,1.0);
    else {
        // The waterline climbs past the lens. Refraction first breaks the
        // image of the sun in the meniscus, then leaves its light overhead.
        float t = motionClock*0.23;
        float travel = smoothstep(0.0,0.92,dive);
        float wave = 0.048*sin(2.8*p.x+t)+0.020*cos(6.2*p.x-0.43*t);
        float line = -1.16+2.36*travel+wave*sin(3.141593*travel);
        float belowLine = line-p.y;
        float wet = smoothstep(-0.031,0.037,belowLine);
        float lens = exp(-43.0*abs(belowLine))*sin(3.141593*travel);
        vec2 above = p-vec2(0.0,0.36*dive);
        above.y += lens*(0.12+0.018*sin(p.x*7.6+t));
        if (wet <= 0.0) color = tidalGlass(above,pixel);
        else {
            color = pelagic(p+lens*vec2(0.020*wave,0.05),pixel,dive);
            // Only a thin band of underwater sky reflection remains during immersion.
            float reflection = exp(-8.4*max(0.0,belowLine))*(1.0-smoothstep(0.60,0.96,dive));
            if (reflection > 0.001 || wet < 1.0) {
                vec3 sky = tidalGlass(above,pixel);
                vec3 reflected = sky*vec3(0.45,0.70,0.80);
                color = mix(color,reflected,reflection*0.60);
                color = mix(sky,color,wet);
            }
            color += lens*vec3(0.08,0.10,0.095);
        }
    }
    gl_FragColor = vec4(clamp(color,0.0,1.0),1.0);
}

