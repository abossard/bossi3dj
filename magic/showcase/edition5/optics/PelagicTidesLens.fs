/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Tidal Glass and Night Bloom. Sunlit shoals open into a pelagic drift beneath a refracted ceiling of water.",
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
    col += (grainAt(floor(orchardLensPixel().xy))-0.5)*(0.012+0.015*detail);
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

// A ray travels along camera Z. Its origin and direction are transformed into
// bell coordinates. Both ellipsoid walls are met analytically, even edge-on.
vec2 ellipsoidInterval(vec3 o, vec3 d, vec3 radii) {
    vec3 origin = o/radii;
    vec3 direction = d/radii;
    float a = dot(direction,direction);
    float b = dot(origin,direction);
    float disc = b*b-a*(dot(origin,origin)-1.0);
    if (disc <= 0.0) return vec2(1.0,-1.0);
    float root = sqrt(disc);
    return vec2(-b-root,-b+root)/a;
}

float scallop(float longitude, float phase) {
    float phi = longitude+0.058*sin(3.0*longitude+0.19*phase)+0.035*sin(2.0*longitude-0.23*phase);
    float lappet = 0.5+0.5*cos(11.0*phi+0.29*sin(phase));
    return 0.012+0.034*lappet*lappet + 0.018*sin(3.0*longitude+0.38*phase);
}

// Project the marginal tentacles onto each side of the skirt. Angular spacing
// bunches them together at grazing angles. Subpixel hairs fade into a soft veil.
float marginalFringe(vec2 q, vec3 radii, float tilt, float cs, float side,
                     float phase, float px, float light) {
    if (abs(q.x)>radii.x || q.y>abs(tilt)*radii.z+0.09) return 0.0;
    float u = clamp(q.x/radii.x,-0.999,0.999);
    float longitude = side*acos(u);
    float root = cs*scallop(longitude,phase)-tilt*radii.z*sin(longitude);
    float descent = root-q.y;
    float spread = 0.53+0.47*sin(4.0*longitude+1.6*sin(2.0*longitude+0.2*phase));
    float reach = 0.055+0.105*spread+0.052*detail;
    if (descent < -px || descent > reach+px) return 0.0;
    float s = clamp(descent/reach,0.0,1.0);
    float slip = (0.019*sin(4.0*longitude-0.63*phase)+0.027*sin(8.0*s-0.54*phase+longitude))*s;
    float origin = clamp((q.x-slip)/radii.x,-0.999,0.999);
    float theta = side*acos(origin);
    float spacing = radii.x*max(0.04,sqrt(1.0-origin*origin))*TAU/185.0;
    float index = theta*185.0/TAU+0.27*sin(24.0*theta);
    float edgeDistance = abs(fract(index+0.5)-0.5)*spacing;
    float hair = below(0.0012,px*0.76,edgeDistance);
    hair = mix(0.11,hair,smoothstep(0.75,2.0,spacing/px));
    float ends = 1.0-smoothstep(0.46+0.23*spread,1.0,s);
    float bundles = 0.14+0.86*smoothstep(-0.3,0.85,cos(6.0*theta+0.32*phase)+0.33*sin(19.0*theta));
    return hair*ends*bundles*smoothstep(-px,px,descent)*(0.19+0.52*light);
}

// Each oral arm is a twisted sheet. Its folds occlude one another at the neck,
// then separate into ruffles with a delayed response farther from the mouth.
vec3 mouthParts(vec3 under, vec2 q, float span, float phase, float px,
                vec3 nacre, vec3 roe, float light) {
    float down = 0.067-q.y;
    if (down < -0.025 || down > 1.10 || abs(q.x)>0.67) return under;
    vec3 col = under;
    float entry = smoothstep(-0.025,0.055,down);
    for (int j=0; j<4; ++j) {
        float n = float(j);
        float around = 0.50+1.52*n;
        float lengthArm = 0.60+0.23*(0.5+0.5*cos(around*1.55+0.43)) + 0.065*shape;
        float h = clamp(down/lengthArm,0.0,1.0);
        float tail = 1.0-smoothstep(0.73,1.0,h);
        float lag = phase*0.64-down*3.7;
        float swing = 0.095*sin(lag+0.32*n)+0.070*sin(5.1*down+around+lag*0.37);
        float twist = around+down*(7.5+0.57*n)-0.29*phase;
        float lateral = cos(around)*span*0.20 + h*(swing+0.054*width);
        lateral += 0.028*sin(twist)+h*0.088*cos(around+1.86*down);
        float seam = 0.5+0.5*cos(11.0*down+2.0*sin(twist)-0.31*phase);
        float serration = 0.50+0.50*cos(41.0*down+2.7*sin(8.3*down+around)+1.3*twist);
        float breadth = (0.049+0.046*seam+0.016*serration)*(0.87+0.22*shape)*max(0.06,tail);
        float u = (q.x-lateral)/breadth;
        if (abs(u) < 1.0+px/breadth && tail > 0.0) {
            float membrane = below(1.0,px/breadth,abs(u))*entry*tail;
            float channel = sin(5.4*u+2.35*sin(twist)+19.0*down);
            float folds = smoothstep(-0.48,0.86,channel+0.22*sin(17.0*u+31.0*down+around));
            float ruffle = smoothstep(0.42,0.97,abs(u))*(0.25+0.75*serration);
            float transfer = 1.0-exp(-membrane*(0.12+0.93*folds+0.68*ruffle));
            vec3 silk = mix(roe,nacre,0.32+0.45*ruffle+0.13*seam);
            col = mix(col,silk*(0.45+0.33*light+0.13*folds),transfer);
        }
    }
    return col;
}

// Local optical density gives broad translucent tissue in thick areas. The
// grazing contribution depends on the overhead source and changes with pitch.
vec3 tissueSheet(vec3 under, float lengthInGel, vec3 local, vec3 radii,
                 vec3 key, vec3 view, vec3 nacre, vec3 violet, float light,
                 float phase, float px, float crownSlope) {
    if (lengthInGel <= 0.0) return under;
    vec3 gradient = local/(radii*radii);
    gradient.x += crownSlope*(view.z*gradient.y-view.y*gradient.z);
    vec3 normal = normalize(gradient);
    float incident = max(0.0,dot(normal,key));
    float axial = clamp(local.y/radii.y,0.0,1.0);
    float longitude = atan(local.x,local.z+0.00001);
    float meridian = longitude+0.064*sin(3.0*longitude+2.8*axial+0.24*phase);
    float ribs = 0.5+0.5*cos(meridian*24.0+1.45*sin(axial*4.5+longitude));
    float capillaries = 0.5+0.5*cos(meridian*86.0+1.8*cos(meridian*17.0+12.0*axial));
    float lattice = ribs*ribs*(0.3+0.7*capillaries)*smoothstep(0.0,0.34,1.0-axial);
    lattice *= 1.0-smoothstep(0.009,0.030,px);
    float transmittance = exp(-lengthInGel*(3.0+0.66*detail*lattice));
    float wrap = clamp(0.48+0.52*dot(normal,key),0.0,1.0);
    vec3 pigmentInGel = mix(violet,nacre,0.21+0.65*wrap);
    float scattering = 0.43+0.37*wrap+0.26*light;
    vec3 col = mix(pigmentInGel*scattering,under,transmittance);
    float slope = 1.0-abs(dot(normal,view));
    float glare = max(0.0,dot(normal,normalize(key+view)));
    float glint = pow(glare,18.0);
    float localized = pow(incident,3.0)*slope*slope;
    float coverage = 1.0-exp(-lengthInGel*19.0);
    col += nacre*coverage*(0.066*localized+0.19*glint+0.08*glint*energy);
    col += nacre*lattice*(1.0-transmittance)*(0.045+0.13*detail+0.07*hats)*(0.27+incident);
    return col;
}

vec3 medusa(vec3 under, vec2 p, vec2 center, float size, float roll,
            float tilt, float phase, float distance, float pixel, float t,
            float sunX, float shafts) {
    vec2 q = rotation2(roll)*(p-center)/size;
    if (abs(q.x)>0.86 || q.y>0.77 || q.y < -1.15) return under;
    float px = pixel/size;
    // Contraction is quick. The following relaxation is spread over the cycle.
    float transit = phase+0.62*sin(phase-0.44);
    float closure = 0.5+0.5*cos(transit);
    q.y += 0.041*closure;
    q.x -= 0.036*sin(3.2*q.y+0.62*phase)+0.016*q.y;
    q.y -= 0.023*sin(3.6*q.x+0.71*phase)+0.03*q.x*q.x;
    // An oblique trough and its displaced shoulder roll part of the crown
    // inward. Both intersections and the surface gradient follow the fold.
    float crownSlope = 0.0;
    if (distance<0.3) {
        float climb = smoothstep(0.005,0.30,q.y);
        float seamX = 0.09+0.49*q.y+0.036*sin(0.44*phase+3.3*q.y);
        float foldWidth = 0.082+0.019*(1.0-closure);
        float trough = (q.x-seamX)/foldWidth;
        float shoulder = (q.x-seamX-0.115)/0.103;
        float cut = (0.106+0.028*closure)*exp(-trough*trough);
        float rollUp = 0.048*exp(-shoulder*shoulder);
        q.y += climb*(cut-rollUp);
        crownSlope = climb*(-2.0*trough*cut/foldWidth+2.0*shoulder*rollUp/0.103);
    }
    float span = 0.64+0.054*(shape-0.5)-0.088*closure+0.023*bass;
    float height = 0.34+0.135*closure+0.022*kick;
    vec3 radii = vec3(span,height,span*(0.78+0.08*shape));
    float cs = sqrt(1.0-tilt*tilt);
    vec3 ray = vec3(0.0,tilt,cs);
    vec3 origin = vec3(q.x,cs*q.y,-tilt*q.y);
    vec2 towardSky = rotation2(roll)*normalize(vec2(sunX+0.14*sin(t*0.47),1.38)-center);
    vec3 key = normalize(vec3(towardSky.x,cs*towardSky.y+0.19*tilt,-tilt*towardSky.y+cs*0.19));
    vec3 nacre = mix(pigment(0.535+bodyHue),vec3(0.94,0.965,1.0),0.77);
    vec3 violet = mix(pigment(0.775+accentHue),vec3(0.535,0.575,0.74),0.67);
    vec3 roe = mix(pigment(0.030+accentHue),vec3(0.74,0.65,0.62),0.67);
    float light = 0.36+0.64*clamp(shafts*1.43+0.20*(p.y+0.7),0.0,1.0);
    vec2 outer = ellipsoidInterval(origin,ray,radii);
    vec2 farSheet = vec2(0.0);
    vec2 nearSheet = vec2(0.0);
    vec3 normalHit = vec3(0.0);
    if (outer.y>outer.x) {
        float plane = -origin.y/tilt;
        vec3 lipPoint = origin+plane*ray;
        float hem = scallop(atan(lipPoint.z/radii.z,lipPoint.x/radii.x+0.00001),phase);
        float clipPoint = (hem-origin.y)/tilt;
        float lo = outer.x;
        float hi = outer.y;
        if (tilt>0.0) lo = max(lo,clipPoint);
        else hi = min(hi,clipPoint);
        if (lo<hi) {
            vec3 innerRadii = radii*vec3(0.968,0.831,0.967);
            vec2 inner = ellipsoidInterval(origin+vec3(0.0,0.036,0.0),ray,innerRadii);
            if (inner.y>inner.x) {
                farSheet = vec2(lo,clamp(inner.x,lo,hi));
                nearSheet = vec2(clamp(inner.y,lo,hi),hi);
            } else nearSheet = vec2(lo,hi);
            normalHit = origin+ray*outer.y;
        }
    }
    vec3 col = under;
    if (farSheet.y>farSheet.x || nearSheet.y>nearSheet.x) {
        vec3 surfaceNormal = normalize(normalHit/(radii*radii));
        vec2 screenNormal = vec2(surfaceNormal.x,cs*surfaceNormal.y-tilt*surfaceNormal.z);
        vec2 refractOffset = rotation2(-roll)*screenNormal*(farSheet.y-farSheet.x+nearSheet.y-nearSheet.x)*size*0.35;
        float refracted = daylight(p+refractOffset,t,sunX)-shafts;
        col += nacre*clamp(refracted,-0.20,0.33)*0.55;
    }
    vec3 farPoint = origin+ray*outer.x;
    col = tissueSheet(col,farSheet.y-farSheet.x,farPoint,radii,key,ray,nacre,violet,light,phase,px,crownSlope);
    float backHair = marginalFringe(q,radii,tilt,cs,-1.0,phase,px,light);
    col += nacre*backHair*(0.13+0.22*detail);
    col = mouthParts(col,q,span,phase,px,nacre,roe,light);

    // The four open horseshoes lie together in the tilted subumbrellar plane.
    // Viewing pitch, front wall and rear wall naturally change their appearance.
    vec2 plane = vec2(q.x/radii.x,(q.y-0.11*cs)/(-tilt*radii.z));
    if (dot(plane,plane)<0.45) {
        vec2 organs = rotation2(0.32+0.11*sin(phase*0.57))*plane;
        vec2 lobe = (abs(organs)-vec2(0.189,0.180))/vec2(0.138,0.153);
        float radius = length(lobe);
        float opening = smoothstep(-1.20,-0.14,lobe.x+lobe.y);
        float vein = exp(-17.0*(radius-0.78)*(radius-0.78))*opening;
        float petal = below(1.0,0.20,radius);
        col = mix(col,mix(roe,nacre,0.47)*(0.69+0.31*light),
                  clamp(0.095*petal+vein*(0.42+0.16*bass+0.065*snare),0.0,1.0));
    }
    col = tissueSheet(col,nearSheet.y-nearSheet.x,normalHit,radii,key,ray,nacre,violet,light,phase,px,crownSlope);
    float frontHair = marginalFringe(q,radii,tilt,cs,1.0,phase,px,light);
    col += nacre*frontHair*(0.25+0.42*detail);
    // Long water paths extinguish the red channel first and soften everything.
    vec3 transmission = exp(-distance*vec3(0.67,0.38,0.29));
    return under+(col-under)*transmission;
}

// A colonial drifter has two large swimming bells, a loose fan of smaller
// feeding polyps and one trailing tentacle. A tilted helix makes overlapping
// loops of uneven size, with a shaded far turn and brighter forward turn.
vec2 filamentPoint(float u, float t) {
    float turn = 17.8*u+1.9*u*u-0.54*t;
    float radius = (0.023+0.054*sin(3.14159*u))*(0.87+0.13*sin(7.2*u+0.32*t));
    vec2 center = vec2(-0.047-0.78*u,0.018-0.11*sin(3.7*u)+0.036*u*sin(t*0.49+4.6*u));
    return center+radius*vec2(sin(turn),cos(turn));
}

float segmentDistance(vec2 p, vec2 start, vec2 end) {
    vec2 line = end-start;
    return length(p-start-line*clamp(dot(p-start,line)/max(0.000001,dot(line,line)),0.0,1.0));
}

float colonySpine(float x, float t) {
    float sweep = 0.43*sin(t*0.49)-0.23;
    return 0.025+0.14*(sin(5.4*x+sweep)-sin(sweep))
           +0.028*sin(8.0*x-0.50*t)+0.020*cos(13.3*x+0.28*t);
}

vec3 colony(vec3 under, vec2 p, vec2 eye, float t, float pixel, float shafts) {
    vec2 center = vec2(0.52+0.065*sin(t*0.43),-0.48+0.084*sin(t*0.36))-eye/1.41;
    vec2 q = rotation2(0.36+0.083*sin(t*0.29))*(p-center);
    if (q.x < -0.94 || q.x > 0.85 || abs(q.y)>0.39) return under;
    float key = (0.55+0.44*clamp(2.0*shafts,0.0,1.0))*(0.69+0.31*detail);
    vec3 ice = mix(pigment(0.52+bodyHue),vec3(0.79,0.88,0.95),0.57);
    vec3 amber = mix(pigment(0.045+accentHue),vec3(0.72,0.56,0.62),0.58);
    vec3 col = under;
    if (q.x < 0.09) {
        float light = 0.0;
        vec2 prev = filamentPoint(0.0,t);
        for (int i=1; i<=28; ++i) {
            float u = float(i)/28.0;
            vec2 next = filamentPoint(u,t);
            if (q.x>min(prev.x,next.x)-pixel*1.5 && q.x<max(prev.x,next.x)+pixel*1.5) {
                float d = segmentDistance(q,prev,next);
                float turn = 17.8*u+1.9*u*u-0.54*t;
                float fade = (0.55+0.36*cos(turn))*(1.0-smoothstep(0.64,1.0,u));
                light = max(light,below(0.0029-0.0012*u,0.9*pixel,d)*fade);
            }
            prev=next;
        }
        col += mix(ice,amber,0.28)*light*key*0.67;
    }
    if (q.x < -0.10) return col;
    float spineY = colonySpine(q.x,t);
    float stalk = below(0.0037,pixel,abs(q.y-spineY))*smoothstep(-0.09,-0.015,q.x)
                *(1.0-smoothstep(0.53,0.70,q.x));
    col += ice*stalk*0.25*key;
    for (int i=0; i<7; ++i) {
        float n = float(i);
        float x = 0.011+0.097*n+0.034*sin(n*2.7);
        float base = colonySpine(x,t);
        float side = cos(3.14*n);
        float beat = 0.5+0.5*cos(2.1*t-0.90*n);
        // The mature swimming bells are much broader than the feeding buds.
        float mature = (i==2 || i==5) ? 1.0 : 0.0;
        float lengthUnit = 0.067+0.055*n/6.0+0.022*sin(n*1.24)+0.073*mature;
        vec2 branch = normalize(vec2(0.20+0.65*sin(n*1.92+0.43*t),side*(0.78+0.19*beat)));
        vec2 crossBranch = vec2(branch.y,-branch.x);
        vec2 d = q-vec2(x,base);
        vec2 local = vec2(dot(d,crossBranch),dot(d,branch))/lengthUnit;
        if (local.y < -0.08 || local.y > 1.4 || abs(local.x) > 0.92) continue;
        float narrow = (0.12+0.22*smoothstep(0.10,0.91,local.y))*(0.77+0.70*mature);
        float bodySize = (0.72+0.28*beat)*(0.80+0.2*cos(n*0.97));
        float spineCurl = 0.14*sin(local.y*4.4+n)
                        +side*(0.07+0.23*mature)*local.y*local.y;
        vec2 sac = vec2((local.x-spineCurl)/narrow,(local.y-0.66)/(0.58*bodySize));
        float radius = dot(sac,sac);
        if (radius < 1.0) {
            float path = sqrt(max(0.0,1.0-radius));
            float margin = path-sqrt(max(0.0,0.72-radius));
            float spokes = pow(0.5+0.5*cos(19.0*local.y+1.7*sac.x+n),3.0);
            float shine = margin*(0.60+0.40*smoothstep(-0.4,0.9,sac.x))
                        +0.23*path*(0.30+0.70*spokes);
            vec2 gut = (sac-vec2(0.10,-0.24))*vec2(2.8,2.7);
            col += key*(ice*shine*0.72+amber*exp(-dot(gut,gut))*0.43);
        }
    }
    return col;
}

vec3 pelagic(vec2 p, float pixel, float dive) {
    float t = motionClock*0.23;
    float sunX = -0.46-0.20*width;
    float shafts = daylight(p,t,sunX);
    vec2 eye = vec2(0.17*sin(t*0.34)+0.44*(dive-1.0),1.95*(1.0-dive)+0.091*cos(t*0.25));
    vec3 col = ocean(p,t,dive,sunX,shafts);
    float waterCloud = 0.5+0.5*sin(2.4*p.x+1.1*p.y-0.17*t+1.4*cos(2.0*p.y+0.12*t));
    col = col*(0.87+0.13*waterCloud)+pigment(0.637+bodyHue)*0.037*(0.46+waterCloud);
    vec3 snowLight = mix(pigment(0.55+bodyHue),vec3(0.85,0.94,1.0),0.54);
    float litDust = (0.19+0.59*shafts)*(0.36+0.64*waterCloud)*detail;
    col += snowLight*snow(p,eye,3.6,t,pixel)*litDust;
    vec2 farLeft = vec2(-1.27+0.13*sin(0.79*t),0.39+0.14*cos(0.64*t))-eye/2.95;
    col = medusa(col,p,farLeft,0.43,0.64+0.19*sin(t*0.33),-0.30,2.5*t+1.1,2.45,pixel,t,sunX,shafts);
    vec2 juvenile = vec2(1.30+0.11*cos(t*0.59),0.12+0.17*sin(t*0.48))-eye/2.65;
    col = medusa(col,p,juvenile,0.60,-1.44+0.29*cos(t*0.53),-0.86,
                 3.38*t+2.4,1.78,pixel,t,sunX,shafts);
    vec2 lead = vec2(-0.33+0.115*sin(t*0.42),0.14+0.13*cos(t*0.39))-eye/1.03;
    float roll = 0.22+0.134*sin(t*0.44);
    // The near umbrella bends the image behind it. Only the rear swimming
    // animal is sampled through the lens; the near rim remains in focus.
    vec2 through = rotation2(roll)*(p-lead)/1.67;
    vec2 lens = vec2(through.x/0.59,(through.y-0.10)/0.34);
    float interior = 1.0-smoothstep(0.49,0.99,dot(lens,lens));
    vec2 backgroundRay = p+rotation2(-roll)*lens*interior*0.112;
    // The rear animal swims almost upside-down. Its left lip passes behind the
    // near umbrella while its oral arms unfurl to the right into open water.
    vec2 crossing = vec2(0.60+0.104*cos(t*0.43),0.20+0.078*sin(t*0.57))-eye/1.61;
    col = medusa(col,backgroundRay,crossing,0.86,3.58+0.19*cos(t*0.51),
                 0.25+0.11*sin(t*0.48),2.57*t+3.8,0.78,pixel,t,sunX,shafts);
    col += snowLight*snow(p,eye,1.65,t,pixel)*litDust;
    col = colony(col,p,eye,t,pixel,shafts);
    col = medusa(col,p,lead,1.67,roll,-0.46+0.12*sin(t*0.68),
                 3.72*t,0.13,pixel,t,sunX,shafts);
    col += snowLight*snow(p,eye,0.62,t,pixel)*(litDust+0.045*detail);
    return col;
}

void main() {
    float pixel = 2.0/RENDERSIZE.y;
    vec2 p = (2.0*orchardLensPixel().xy-RENDERSIZE.xy)/RENDERSIZE.y;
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
