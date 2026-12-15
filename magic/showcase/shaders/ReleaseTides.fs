/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Tidal Glass and Night Bloom. A low sun casts a broken reflection across shoals. Three glass bells trail their filaments up through dark water.",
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

// Each animal is drawn in local units. Its tentacles emerge under a translucent
// hem, so the bell can squeeze on a note without leaving detached filament tips.
vec3 medusa(vec3 water, vec2 q, float phase, float pixel, float distanceTint) {
    // Outside the maximum bell or filament envelope every coverage term is zero.
    if (abs(q.x) > 1.10 || q.y > 0.58 || q.y < -1.40) return water;
    float contraction = 0.5+0.5*sin(phase);
    float span = 0.45+0.07*shape+0.052*contraction+0.046*bass;
    float height = 0.31+0.08*(1.0-contraction)+0.05*kick;
    vec3 veil = pigment(0.51+bodyHue);
    vec3 lip = pigment(0.91+accentHue);
    vec3 ivory = mix(lip,vec3(1.0),0.64);
    float rimY = 0.021*sin(4.0*q.x/span+0.65*phase) + 0.021*(q.x*q.x/(span*span)-0.55);
    float down = max(0.0,rimY-q.y);
    float reach = min(down,1.45);
    float threads = 0.0;
    float curls = 0.0;
    for (int i=0; i<9; ++i) {
        float n = float(i);
        float root = (n-4.0)*span*0.205;
        float stop = 0.54 + 0.55*(0.5+0.5*sin(n*3.73)) + 0.12*shape;
        float tail = 1.0-smoothstep(stop-0.16,stop,down);
        float wave = 0.16*sin(4.3*reach-phase*0.72+n*0.19)
                   + 0.064*sin((8.8+shape*2.0)*reach+phase+n*0.55);
        float filamentX = root*(1.0-0.26*reach) + reach*(wave + 0.14*width);
        float d = abs(q.x-filamentX);
        float taper = mix(0.013,0.003,smoothstep(0.0,stop,down));
        threads += below(taper,pixel*1.25,d)*tail*(0.40+0.36*cos(3.1*n));
        float curl = exp(-d*(67.0+20.0*detail));
        curls += curl*tail*(0.55+0.26*sin(32.0*down+n-phase));
    }
    float underneath = below(rimY+0.015,pixel*1.5,q.y);
    vec3 col = water + distanceTint*(lip*threads*(0.62+0.20*snare)
             + veil*curls*(0.18+0.09*hats)) * underneath;
    vec2 shell = vec2(q.x/span,(q.y-rimY)/height);
    float ellipse = length(shell);
    float canopy = below(1.0,pixel*2.0/span,ellipse)
                 * smoothstep(-0.024,0.008,q.y-rimY);
    float z = sqrt(max(0.0,1.0-dot(shell,shell)));
    float meridian = atan(shell.x,z+0.001);
    float pleats = 0.5+0.5*cos(12.0*meridian + 0.9*shell.y + 0.35*sin(phase));
    float ribs = pow(pleats,3.0+3.0*detail);
    float edge = exp(-abs(1.0-ellipse)*15.0);
    float light = 0.45+0.46*max(0.0, -shell.x*0.40+shell.y*0.25+z*0.68);
    vec3 tissue = mix(veil,lip,0.29+0.35*shell.y+0.18*shell.x);
    col += canopy*distanceTint*(tissue*(0.12+0.33*light+0.31*ribs)
                 + ivory*edge*(0.45+0.15*energy));
    // The faint internal loop and beaded skirt remain visible through the bell.
    float organ = length(vec2((q.x+0.02)/(span*0.31),(q.y-rimY-0.073)/(height*0.30)));
    col += lip*canopy*distanceTint*exp(-5.0*abs(organ-1.0))*(0.30+0.25*bass);
    float skirt = below(0.012,pixel*1.5,abs(q.y-rimY)) * below(span,pixel*1.5,abs(q.x));
    float beads = 0.57+0.40*cos(q.x/span*31.42+0.20*sin(phase));
    col += ivory*skirt*beads*distanceTint*(0.58+0.22*hats);
    return col;
}

vec3 nightBloom(vec2 p, float pixel) {
    float t = motionClock*0.24;
    vec3 deep = pigment(0.635+bodyHue);
    vec3 light = pigment(0.51+bodyHue);
    vec3 col = deep*(0.041+0.055*(0.5+0.5*p.y));
    float shaft = 0.5+0.5*cos(4.8*p.x+1.2*p.y+0.22*t+sin(1.7*p.x+0.3*t));
    col += light*shaft*shaft*0.069*(0.70+0.30*p.y);
    // Defocused drifting specks are sparse enough for the bells to retain their silhouettes.
    vec2 dust = vec2(p.x-0.013*t,p.y-0.037*t)*9.0;
    float seed = grainAt(floor(dust));
    vec2 center = 0.21+0.58*vec2(seed,fract(seed*15.3));
    float speck = below(0.033+0.05*seed,0.038,length(fract(dust)-center));
    col += light * speck * detail * (0.12+0.16*hats);

    vec2 left = vec2(-1.04-width*0.14+0.07*sin(t*0.44),0.43+0.08*cos(t*0.57));
    vec2 right = vec2(0.98+width*0.15+0.05*cos(t*0.54),-0.18+0.09*sin(t*0.60));
    vec2 lead = vec2(-0.46-0.20*width+0.09*sin(t*0.43),0.12+0.07*cos(t*0.54));
    col = medusa(col,(p-left)/0.57,t*0.89+3.3,pixel/0.57,0.41);
    col = medusa(col,(p-right)/0.69,t*1.14+1.8,pixel/0.69,0.60);
    col = medusa(col,(p-lead)/1.28,t,pixel/1.28,1.0);
    return col;
}

void main() {
    float pixel = 2.0/RENDERSIZE.y;
    vec2 p = (2.0*gl_FragCoord.xy-RENDERSIZE.xy)/RENDERSIZE.y;
    float fade = smoothstep(0.0,1.0,opposite);
    vec3 color;
    if (fade <= 0.0) color = tidalGlass(p,pixel);
    else if (fade >= 1.0) color = nightBloom(p,pixel);
    else {
        vec2 sun = vec2(-0.46-0.20*width,0.26+0.08*(shape-0.5)+0.12*shape);
        vec2 extent = vec2(RENDERSIZE.x/RENDERSIZE.y,1.0)+abs(sun);
        float arrival = length(p-sun)/length(extent);
        float reveal = smoothstep(arrival,arrival+0.38,fade*1.38);
        color = mix(tidalGlass(p,pixel),nightBloom(p,pixel),reveal);
    }
    gl_FragColor = vec4(clamp(color,0.0,1.0),1.0);
}
