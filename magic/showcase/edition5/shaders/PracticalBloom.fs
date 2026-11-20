/*{"ISFVSN":"2.0","DESCRIPTION":"Short optical glow concentrated around hot practical lights, ice rims and sunlit metal.","CREDIT":"Night Orchard","CATEGORIES":["Blur"],"INPUTS":[{"NAME":"inputImage","TYPE":"image"},{"NAME":"gain","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.72},{"NAME":"pulse","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0}]}*/
vec3 radiance(vec2 uv) {
    vec3 c = IMG_NORM_PIXEL(inputImage, clamp(uv, 0.0, 1.0)).rgb;
    float light = max(c.r, max(c.g, c.b));
    return c*c*smoothstep(0.46, 0.95, light);
}
void main() {
    vec2 uv = isf_FragNormCoord;
    vec3 source = IMG_NORM_PIXEL(inputImage, uv).rgb;
    vec2 unit = vec2(RENDERSIZE.y/RENDERSIZE.x, 1.0);
    vec3 bloom = vec3(0.0);
    for (int i=0; i<8; i++) {
        float a=float(i)*0.785398;
        vec2 spoke=vec2(cos(a),sin(a))*unit;
        bloom+=radiance(uv+0.0032*spoke)*0.0625;
        bloom+=radiance(uv+(0.0105+0.005*pulse)*spoke)*0.0375;
        bloom+=radiance(uv+(0.025+0.011*pulse)*spoke)*0.014;
    }
    vec2 streak=vec2(0.018*unit.x, 0.);
    bloom+=0.044*(radiance(uv+streak)+radiance(uv-streak));
    gl_FragColor=vec4(source+(1.-source)*(1.-exp(-bloom*gain*(1.12+0.8*pulse))),1.);
}
