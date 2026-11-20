/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Corona Engine and Strike Press. Turning enamel turbine vanes open on the bass. Opposed steel teeth close on a hot seam.",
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

// Hue on a continuous circle, with a little ink in each primary.
vec3 enamel(float h) {
    vec3 wheel = clamp(abs(fract(h + vec3(0.0, 0.66667, 0.33333))*6.0 - 3.0)-1.0, 0.0, 1.0);
    return 0.045 + 0.955 * wheel * wheel * (3.0 - 2.0 * wheel);
}

float inside(float edge, float feather, float value) {
    return 1.0 - smoothstep(edge - feather, edge + feather, value);
}

vec3 corona(vec2 p, float pixel) {
    vec3 lacquer = enamel(0.023 + bodyHue);
    vec3 alloy = enamel(0.125 + accentHue);
    vec3 blue = enamel(0.63 + bodyHue);
    p.x /= 1.0 + width * 0.16;
    float r = length(p);
    // A defined vector at the axle keeps the angular field finite at odd resolutions.
    float a = atan(p.y, p.x + 0.00001);
    // Ease the blades toward the press bed without snapping when the closest blade changes.
    float phase = motionClock * 0.17;
    float correction = sin(12.0*(-0.20-phase))/12.0;
    float spin = phase+correction*smoothstep(0.0,0.52,opposite);
    float hub = 0.19 + 0.085*bass;
    float tip = 0.79 + shape*0.13 + kick*0.075;
    float span = max(tip - hub, 0.25);
    float reach = clamp((r - hub)/span, 0.0, 1.0);
    float sweep = a - spin + reach*(0.26 + shape*0.46);
    // The front and back faces of each curved blade meet on a crisp bevel.
    float blade = fract(sweep * 12.0 / TAU);
    float broad = mix(0.82, 0.30, reach*reach);
    float angularPixel = min(0.06, 2.0*pixel/max(r,0.06));
    float bladeMask = smoothstep(0.018, 0.018 + angularPixel, blade)
                    * inside(broad, angularPixel, blade)
                    * smoothstep(hub-0.025, hub, r) * inside(tip,pixel*2.0,r);
    float bevel = smoothstep(0.0, 0.13, blade) * inside(0.24,0.075,blade);
    float diffuse = 0.39 + 0.39*(0.5+0.5*cos(a-1.1)) + 0.19*reach;
    vec3 face = mix(lacquer,alloy, 0.04 + 0.68*bevel);
    float vent = inside(0.052,0.035,abs(fract(reach*8.0+blade*0.45)-0.5));
    face *= diffuse * (1.0 - 0.5*detail*vent*smoothstep(0.30,0.46,blade));
    float cutEdge = inside(0.018,angularPixel,abs(blade-broad));
    face += mix(alloy,vec3(1.0),0.48)*cutEdge*(0.40+0.42*snare);

    // Rotating vents in the cast back plate show between the vanes.
    float sleeve = inside(tip+0.055,0.007,r);
    float ventLight = smoothstep(0.20,0.88,cos(8.0*(a+spin*0.6)+12.0*r));
    vec3 ink = blue * (0.027 + 0.030*(0.5+0.5*p.y));
    float splash = exp(-2.3*abs(r-tip));
    vec3 col = ink + lacquer*(0.045+0.040*energy)*splash;
    col = mix(col, ink + (0.055 + 0.14*ventLight)*blue + lacquer*0.09, sleeve);
    col = mix(col, face, bladeMask);
    float shell = abs(r-tip-0.037);
    float rim = inside(0.015,2.0*pixel,shell);
    float studs = smoothstep(0.86,0.99,cos(32.0*a))*(0.25+0.35*hats);
    col += alloy*rim*(0.28+studs);

    float axle = inside(hub,2.0*pixel,r);
    float inset = abs(r - 0.73*hub);
    vec3 metal = mix(blue, lacquer, 0.30)*(0.18+0.38*(0.5+0.5*sin(a-spin)));
    metal += alloy*(0.36*inside(0.012,2.0*pixel,inset)
            +0.34*inside(0.016,2.0*pixel,abs(r-hub)));
    float flange = max(abs(p.x)*0.88+abs(p.y)*0.5,abs(p.y));
    float medallion = inside(hub*(0.43+0.04*kick),pixel*2.0,flange);
    metal = mix(metal,alloy*(0.67+0.24*cos(a+spin)),medallion);
    col = mix(col, metal, axle);

    // Outer tracks carry percussion into the wings of a wide screen.
    float track = fract((r-tip)*3.7);
    float dash = smoothstep(-0.18,0.30,cos(16.0*a+spin*2.0+floor((r-tip)*3.7)));
    float trackInk = inside(0.05,0.025,abs(track-0.45)) * dash * smoothstep(tip+0.07,tip+0.15,r);
    col += mix(lacquer,alloy,0.36)*trackInk*(0.25+0.40*hats)*detail;
    return col;
}

vec3 strike(vec2 p, float pixel) {
    vec3 steel = enamel(0.59 + bodyHue);
    vec3 hot = enamel(0.065 + accentHue);
    vec3 cool = enamel(0.50 + accentHue);
    // The whole tooling bed cants across the screen. Opposing combs share one press stroke.
    p.y += 0.20*p.x;
    float t = motionClock*0.50;
    float seam = 0.055*sin(2.0*p.x+t) + 0.025*sin(6.0*p.x-0.7*t);
    float side = sign(p.y-seam);
    float y = abs(p.y-seam);
    float pitch = 0.29+0.22*width+0.075*shape;
    float index = floor(p.x/pitch + side*0.24);
    float u = fract(p.x/pitch + side*0.24);
    float bevel = abs(u-0.50)*2.0;
    float cycle = 0.5+0.5*sin(index*1.92+side*0.55+t);
    float nose = 0.066 + 0.34*cycle + 0.20*(1.0-shape)
                    + 0.105*bevel - 0.13*kick - 0.045*bass;
    nose = max(0.034,nose);
    float depth = y-nose;
    float jaw = smoothstep(-2.0*pixel,2.0*pixel,depth)
              * inside(0.96,0.016,bevel);
    vec3 ink = steel*0.030 + hot*0.014;
    vec3 col = ink + hot*(0.055 + 0.11*energy)*exp(-5.0*y);
    float contact = inside(0.008+0.008*snare,2.0*pixel,y);
    float sparks = smoothstep(0.25,0.90,cos(p.x*12.0-t));
    col += hot*(0.26+0.35*sparks)*contact;
    float cap = inside(0.13,0.018,depth);
    float panel = mix(0.72,0.26,smoothstep(0.54,0.64,u));
    float machineMark = 0.5+0.5*cos((depth+0.07*u)*60.0);
    vec3 metal = steel*(0.22+0.54*panel) * (0.79+0.16*cycle);
    metal *= 1.0-0.22*detail*machineMark;
    metal = mix(metal,mix(hot,cool,0.14)*(0.40+0.51*panel),cap);
    metal += mix(cool,vec3(1.0),0.35) * inside(0.014,2.0*pixel,abs(u-0.10)) * 0.59;
    metal += hot*inside(0.02,2.0*pixel,abs(depth))*(0.48+0.36*snare);
    // Each jaw has a recessed port with a bright screw head and an engraved diagonal slot.
    vec2 port = vec2((u-0.38)*pitch, depth-0.236);
    float recess = inside(0.045,2.0*pixel,length(port));
    metal = mix(metal,steel*0.10,recess*detail);
    float screw = inside(0.028,2.0*pixel,length(port));
    float slot = inside(0.005,1.5*pixel,abs(port.x+0.7*port.y));
    metal = mix(metal,cool*(0.20+0.35*(1.0-slot)+0.14*hats),screw*detail);
    col = mix(col,metal,jaw);
    float die = inside(0.97,0.02,abs(p.x)) * exp(-30.0*abs(y-0.45*nose));
    col += hot * die * (0.08+0.25*kick) * (1.0-jaw);
    return col;
}

void main() {
    float pixel = 2.0/RENDERSIZE.y;
    vec2 p = (2.0*gl_FragCoord.xy - RENDERSIZE.xy) / RENDERSIZE.y;
    float fade = smoothstep(0.0,1.0,opposite);
    vec3 color;
    if (fade <= 0.0) color = corona(p,pixel);
    else if (fade >= 1.0) color = strike(p,pixel);
    else {
        float seam = abs(p.y+0.20*p.x);
        float extent = 1.0+0.20*RENDERSIZE.x/RENDERSIZE.y;
        float arrival = seam / extent;
        float reveal = smoothstep(arrival,arrival+0.32,fade*1.32);
        color = mix(corona(p,pixel),strike(p,pixel),reveal);
    }
    gl_FragColor = vec4(clamp(color,0.0,1.0),1.0);
}
