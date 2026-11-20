/*{
  "ISFVSN":"2.0",
  "CREDIT":"Night Orchard",
  "DESCRIPTION":"Finite aperture gather on registered inverse-distance rays. Near silhouettes occlude the background blur.",
  "INPUTS":[
    {"NAME":"beauty","TYPE":"image"},{"NAME":"depthImage","TYPE":"image"},
    {"NAME":"aperture","TYPE":"float","DEFAULT":0.42,"MIN":0,"MAX":1},
    {"NAME":"focusPlane","TYPE":"float","DEFAULT":0.50,"MIN":0,"MAX":1}
  ]
}*/
vec2 filmEdge(vec2 uv) {return clamp(uv, .5/RENDERSIZE, 1.-.5/RENDERSIZE);}
float depthAt(vec2 uv) {return IMG_NORM_PIXEL(depthImage,filmEdge(uv)).r;}
vec3 colorAt(vec2 uv) {return IMG_NORM_PIXEL(beauty,filmEdge(uv)).rgb;}
void main() {
    vec2 uv=isf_FragNormCoord;
    vec3 center=colorAt(uv);
    float d=depthAt(uv);
    float extent=RENDERSIZE.y*.026*aperture*aperture;
    // Circle of confusion is linear in diopters, zero at the selected focal plane.
    float radius=extent*abs(d-focusPlane);
    if(radius<.36){gl_FragColor=vec4(center,1.);return;}
    float total=1.;
    vec3 light=center*center;
    for(int i=0;i<24;i++) {
        float k=float(i)+.5,a=k*2.399963;
        vec2 disk=vec2(cos(a),sin(a))*sqrt(k/24.);
        vec2 sampleUV=uv+disk*radius/RENDERSIZE;
        float tap=depthAt(sampleUV);
        // Keep a near silhouette in front of the far bokeh disc. Soften
        // depth discontinuities slightly at the sampling precision of the map.
        float w=1.-smoothstep(.018,.085,tap-d);
        vec3 c=colorAt(sampleUV);
        light+=w*c*c;total+=w;
    }
    gl_FragColor=vec4(sqrt(max(vec3(0.),light/total)),1.);
}
