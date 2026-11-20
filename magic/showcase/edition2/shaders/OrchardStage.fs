/*{
  "ISFVSN":"2.0",
  "CREDIT":"Night Orchard / bossi3dj",
  "DESCRIPTION":"Six momentary optical gestures before Orchard Print's framing, second ink and output grade.",
  "CATEGORIES":["Distortion Effect","Color Adjustment"],
  "INPUTS":[
    {"NAME":"inputImage","TYPE":"image"},
    {"NAME":"zoom","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"centerX","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"centerY","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"rotation","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"zoneMix","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"zonePosition","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"zoneWidth","TYPE":"float","DEFAULT":0.36,"MIN":0,"MAX":1},
    {"NAME":"zoneAngle","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"zoneSoftness","TYPE":"float","DEFAULT":0.2,"MIN":0,"MAX":1},
    {"NAME":"zoneShape","TYPE":"float","DEFAULT":0.0,"MIN":0,"MAX":1},
    {"NAME":"zoneHue","TYPE":"float","DEFAULT":0.09,"MIN":0,"MAX":1},
    {"NAME":"saturation","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"contrast","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"inkLift","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"masterLight","TYPE":"float","DEFAULT":1,"MIN":0,"MAX":1},
    {"NAME":"blast","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"shards","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"echo","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"irisHit","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"orbitHit","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"flare","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"beatPhase","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"beatPulse","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1}
  ]
}*/

const float TAU = 6.28318531;
const vec3 LUMA = vec3(0.2126,0.7152,0.0722);

vec3 pigment(float hue) {
    vec3 wheel = abs(fract(hue + vec3(0.0, 0.666667, 0.333333)) * 6.0 - 3.0);
    return mix(vec3(0.13), vec3(1.0), clamp(wheel - 1.0, 0.0, 1.0));
}

mat2 turn(float a) {
    return mat2(cos(a),sin(a),-sin(a),cos(a));
}

// Camera and mirror extension are identical for the original plate and each optical tap.
vec3 plate(vec2 p, mat2 swivel, vec2 aspect) {
    vec2 uv = (swivel * p / exp2((zoom - 0.5) * 2.4)) / aspect
            + vec2(0.5) + (vec2(centerX, centerY) - 0.5) * 0.84;
    uv = 1.0 - abs(mod(uv, 2.0) - 1.0);
    return IMG_NORM_PIXEL(inputImage, uv).rgb;
}

float glassSeed(vec2 id) {
    vec3 n = fract(vec3(id.x,id.y,id.x)*vec3(0.1093,0.1377,0.1411));
    n += dot(n,n.yzx+27.31);
    return fract((n.x+n.y)*n.z);
}

// blast, shards, iris and orbit all deform the same source coordinates. The
// nested exposures, dispersion and travelling lamp then see this composed plate.
vec3 perform(vec2 paper, mat2 swivel, vec2 aspect) {
    vec2 p = paper;
    vec2 spread = vec2(0.0);
    vec2 extent = aspect*0.5;
    float px = 1.0/RENDERSIZE.y;
    float beat = cos(TAU*beatPhase);
    float transmission = 1.0;
    float glint = 0.0;
    float stroke = 0.0;

    if (orbitHit > 0.0) {
        vec2 pivot = vec2(-0.12*aspect.x,0.045);
        vec2 arm = p-pivot;
        float r = length(arm);
        float core = 1.0-smoothstep(0.02,0.79,r);
        float counter = exp(-24.0*(r-0.62)*(r-0.62));
        float twist = orbitHit*((3.6+0.38*beatPulse)*core-0.58*counter);
        p = pivot+turn(twist)*arm*(1.0-0.11*orbitHit*core);
    }

    if (blast > 0.0) {
        vec2 origin = vec2(0.04*aspect.x,-0.035);
        vec2 ray = p-origin;
        float r = length(ray);
        vec2 direction = ray/max(0.002,r);
        float front = 0.12+pow(1.0-blast,0.88)*length(extent)*1.12;
        float d = r-front;
        float crest = exp(-d*d*145.0);
        float trough = exp(-(d+0.12)*(d+0.12)*105.0);
        float swell = (0.33+0.04*beatPulse)*exp(-3.7*r*r)*blast;
        p = origin+ray*(1.0-swell)+direction*blast*(0.18*crest-0.10*trough);
        spread += direction*(0.014*crest*blast);
        glint += crest*blast*0.19;
    }

    if (shards > 0.0) {
        // A fixed sheared triangular lattice means the glass does not choose a
        // new pattern on every MIDI event or at the start of the next beat.
        float scale = 3.15;
        vec2 grid = vec2(p.x+0.61*p.y,p.y-0.18*p.x)*scale+vec2(0.29,0.13);
        vec2 cell = floor(grid);
        vec2 f = fract(grid);
        float upper = step(1.0,f.x+f.y);
        float seed = glassSeed(cell+vec2(upper*13.0,upper*6.0));
        float seed2 = glassSeed(cell.yx+vec2(2.1+upper,19.17));
        float a = TAU*seed;
        vec2 normal = vec2(cos(a),sin(a));
        // Invert the lattice transformation at the triangle's centroid; each
        // plate can pivot on its own hinge and show a different part of the image.
        vec2 c = (cell+vec2((1.0+upper)/3.0)-vec2(0.29,0.13))/scale;
        vec2 hinge = vec2(c.x-0.61*c.y,c.y+0.18*c.x)/1.1098;
        p = hinge+turn((seed2-0.5)*1.60*shards)*(p-hinge)
          + normal*(0.073+0.19*seed2)*shards;
        float edge = min(min(min(f.x,1.0-f.x),min(f.y,1.0-f.y)),abs(f.x+f.y-1.0)*0.7071);
        float bevel = 1.0-smoothstep(px*scale,px*scale+0.026,edge);
        transmission *= 1.0-shards*(0.23*(1.0-seed2)+0.30*bevel);
        glint += shards*bevel*(0.13+0.34*seed);
        spread += normal*shards*(0.007+0.011*seed2);
    }

    if (irisHit > 0.0) {
        vec2 ray = p-vec2(0.04,0.01);
        float r = length(ray);
        float a = atan(ray.y,ray.x+0.00001)+0.37*irisHit;
        float sector = mod(a+0.523599,1.047198)-0.523599;
        float stop = mix(length(extent)+0.12,0.105,irisHit);
        float aperture = r*cos(sector);
        float blade = smoothstep(stop-2.0*px,stop+2.0*px,aperture);
        float bevel = 1.0-smoothstep(px,0.013+2.0*px,abs(aperture-stop));
        float strength = irisHit*blade;
        // Each blade is a dark, angled reflection of the image beneath it.
        p = mix(p,vec2(0.04,0.01)+turn(0.24+0.65*sector)*ray*0.75,strength);
        transmission *= 1.0-strength*(0.70+0.20*smoothstep(-0.52,0.52,sector));
        glint += bevel*irisHit*0.29;
    }

    float beam = 0.0;
    float tail = 0.0;
    vec2 beamAxis = vec2(0.83,-0.55776);
    if (flare > 0.0) {
        float range = dot(abs(beamAxis),extent);
        float d = dot(paper,beamAxis)/range - (-0.43+(1.0-flare)*1.68);
        beam = exp(-22.0*d*d)*sqrt(flare);
        tail = exp(-85.0*(d+0.26)*(d+0.26))*flare;
        stroke = (1.0-smoothstep(0.025,0.092+0.04*beatPulse,abs(d)))*flare;
        p += beamAxis*(0.055*beam-0.029*tail);
    }

    vec3 rgb = plate(p,swivel,aspect);
    if (blast > 0.0 || shards > 0.0) {
        rgb.r = plate(p+spread,swivel,aspect).r;
        rgb.b = plate(p-spread,swivel,aspect).b;
    }
    if (echo > 0.0) {
        // Two successive optical prints sit inside the first. Each has a sharp
        // leading edge and displaced timing, like three frames of a crash zoom.
        vec2 origin = vec2(-0.06*aspect.x,0.014);
        vec2 q = (paper-origin)/extent;
        float frame = max(abs(q.x+0.08*q.y),abs(q.y-0.05*q.x));
        float outer = 0.71+0.048*beat+0.09*(1.0-echo);
        float inner = 0.42+0.025*beat+0.06*(1.0-echo);
        float edge = 1.5*px/min(extent.x,extent.y);
        float first = 1.0-smoothstep(outer-edge,outer+edge,frame);
        float second = 1.0-smoothstep(inner-edge,inner+edge,frame);
        vec3 exposure1 = plate(origin+(p-origin)/outer,swivel,aspect);
        vec3 exposure2 = plate(origin+(p-origin)/inner,swivel,aspect);
        rgb = mix(rgb,exposure1*(0.76+0.10*beatPulse),echo*first);
        rgb = mix(rgb,exposure2,echo*second);
        transmission *= 1.0-0.19*echo*(1.0-first);
        glint += echo*0.18*(1.0-smoothstep(edge,edge+0.011,min(abs(frame-outer),abs(frame-inner))));
    }
    vec3 ink = pigment(zoneHue);
    if (flare > 0.0) {
        vec3 upstream = plate(p-beamAxis*(0.026+0.039*flare),swivel,aspect);
        float relief = max(0.0,dot(upstream-rgb,LUMA));
        float light = dot(rgb,LUMA);
        vec3 lamp = mix(rgb,ink,0.30);
        rgb = rgb*(1.0-0.36*tail) + (1.0-rgb)*lamp*beam*(0.60+0.15*beatPulse);
        rgb += (1.0-rgb)*mix(ink,vec3(1.0),0.40)*stroke*(0.12+0.52*light+0.84*relief);
    }
    rgb *= transmission;
    return rgb+(1.0-rgb)*mix(ink,vec3(1.0),0.34)*min(glint,0.61)*(0.32+0.68*dot(rgb,LUMA));
}

void main() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 paper = (isf_FragNormCoord - 0.5) * aspect;
    float angle = (rotation - 0.5) * 6.283185;
    mat2 swivel = mat2(cos(angle), sin(angle), -sin(angle), cos(angle));
    float activePad = max(max(max(blast,shards),max(echo,irisHit)),max(orbitHit,flare));
    vec3 rgb;
    if (activePad > 0.0) rgb = perform(paper,swivel,aspect);
    else rgb = plate(paper,swivel,aspect);
    float luma = dot(rgb, vec3(0.2126, 0.7152, 0.0722));

    float theta = (zoneAngle - 0.5) * 3.141593;
    vec2 axis = vec2(cos(theta), sin(theta));
    float reach = dot(abs(axis), 0.5 * aspect);
    vec2 local = paper - axis * ((zonePosition * 2.0 - 1.0) * reach);
    float distanceToCenter = mix(abs(dot(local, axis)), length(local), zoneShape);
    float feather = 1.5 / RENDERSIZE.y + 0.16 * zoneSoftness;
    float radius = 0.015 + zoneWidth * 0.9;
    float stencil = 1.0 - smoothstep(radius, radius + feather, distanceToCenter);
    vec3 spot = mix(luma * pigment(zoneHue) * 1.65, vec3(luma), smoothstep(0.48, 0.96, luma));
    rgb = mix(rgb, spot, stencil * zoneMix);
    luma = dot(rgb, vec3(0.2126, 0.7152, 0.0722));
    rgb = mix(vec3(luma), rgb, saturation * 2.0);
    rgb = (rgb - 0.26) * exp2((contrast - 0.5) * 1.5) + 0.26;
    rgb += inkLift * vec3(0.09, 0.07, 0.11) * (1.0 - smoothstep(0.1, 0.65, luma));
    gl_FragColor = vec4(clamp(rgb, 0.0, 1.0) * masterLight, 1.0);
}
