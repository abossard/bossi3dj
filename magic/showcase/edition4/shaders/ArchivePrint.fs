/*{
  "ISFVSN":"2.0",
  "CREDIT":"Original two-source projection mix for Night Orchard IV",
  "DESCRIPTION":"Archives appear first in grazing light and midtones before taking over the entire projection.",
  "INPUTS":[
    {"NAME":"sceneImage","TYPE":"image"},
    {"NAME":"archiveImage","TYPE":"image"},
    {"NAME":"archiveMix","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0},
    {"NAME":"archiveBias","TYPE":"float","MIN":-1,"MAX":1,"DEFAULT":0}
  ]
}*/

// Preserve the outer shape for the first half of the throw. Stage-black pockets
// fill later, so the projected texture can first be read on the original form.
void main() {
    vec2 uv = isf_FragNormCoord;
    if (archiveMix <= 0.0) { gl_FragColor = IMG_NORM_PIXEL(sceneImage, uv); return; }
    if (archiveMix >= 1.0) { gl_FragColor = IMG_NORM_PIXEL(archiveImage, uv); return; }
    vec3 plate = IMG_NORM_PIXEL(sceneImage, uv).rgb;
    vec3 pigment = IMG_NORM_PIXEL(archiveImage, uv).rgb;
    const vec3 weights = vec3(0.2126, 0.7152, 0.0722);
    float light = dot(plate, weights);
    float ink = dot(pigment, weights);
    float support = smoothstep(0.035, 0.47, light);
    float relief = smoothstep(0.025, 0.34, ink);
    float exposure = archiveMix + archiveBias*archiveMix*(1.0-archiveMix);
    float first = smoothstep(0.0, 0.56, exposure);
    vec3 printed = mix(plate, pigment*(0.73+0.40*support) + plate*0.24,
                       first*(0.16+0.72*support)*(0.42+0.58*relief));
    float threshold = 0.12 + 0.34*(1.0-support) + 0.16*(1.0-relief);
    float flood = smoothstep(threshold, 0.98, exposure);
    gl_FragColor = vec4(mix(printed, pigment, flood),1.0);
}
