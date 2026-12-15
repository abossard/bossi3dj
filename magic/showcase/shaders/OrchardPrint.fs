/*{
  "ISFVSN":"2.0",
  "CREDIT":"Night Orchard / bossi3dj",
  "DESCRIPTION":"A second ink printed through a movable slit or iris, after camera framing.",
  "CATEGORIES":["Color Adjustment"],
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
    {"NAME":"zoneShape","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"zoneHue","TYPE":"float","DEFAULT":0.09,"MIN":0,"MAX":1},
    {"NAME":"saturation","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"contrast","TYPE":"float","DEFAULT":0.5,"MIN":0,"MAX":1},
    {"NAME":"inkLift","TYPE":"float","DEFAULT":0,"MIN":0,"MAX":1},
    {"NAME":"masterLight","TYPE":"float","DEFAULT":1,"MIN":0,"MAX":1}
  ]
}*/
vec3 pigment(float hue) {
    vec3 wheel = abs(fract(hue + vec3(0.0, 0.666667, 0.333333)) * 6.0 - 3.0);
    return mix(vec3(0.13), vec3(1.0), clamp(wheel - 1.0, 0.0, 1.0));
}

void main() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 paper = (isf_FragNormCoord - 0.5) * aspect;
    float angle = (rotation - 0.5) * 6.283185;
    mat2 swivel = mat2(cos(angle), sin(angle), -sin(angle), cos(angle));
    vec2 uv = (swivel * paper / exp2((zoom - 0.5) * 2.4)) / aspect
            + vec2(0.5) + (vec2(centerX, centerY) - 0.5) * 0.84;
    // Mirror extensions keep the frame covered during rotation and the wide zoom.
    uv = 1.0 - abs(mod(uv, 2.0) - 1.0);
    vec3 rgb = IMG_NORM_PIXEL(inputImage, uv).rgb;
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
