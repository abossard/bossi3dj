/*{
 "ISFVSN":"2.0","CREDIT":"Night Orchard","DESCRIPTION":"Lateral chromatic aberration and field curvature for the program lens.",
 "INPUTS":[{"NAME":"inputImage","TYPE":"image"},
 {"NAME":"aberration","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.26},
 {"NAME":"aperture","TYPE":"float","MIN":0,"MAX":1,"DEFAULT":0.42}]
}*/
vec3 readFilm(vec2 p){return IMG_NORM_PIXEL(inputImage,clamp(p,.5/RENDERSIZE,1.-.5/RENDERSIZE)).rgb;}
void main(){
    vec2 uv=isf_FragNormCoord;
    vec2 fromAxis=(uv-.5)*2.;
    float r2=dot(fromAxis,fromAxis);
    // Wavelength-dependent magnification; the principal point stays registered.
    vec2 dispersion=fromAxis*r2*aberration*(3.2/1080.);
    vec3 c=readFilm(uv);
    c.r=readFilm(uv+dispersion*.58).r;
    c.b=readFilm(uv-dispersion*.62).b;
    vec2 curvature=vec2(-fromAxis.y,fromAxis.x)*r2*aperture*2.8/RENDERSIZE;
    vec3 edge=.5*(readFilm(uv+curvature)+readFilm(uv-curvature));
    c=mix(c,edge,.18*clamp(r2,0.,1.));
    gl_FragColor=vec4(c,1.);
}
