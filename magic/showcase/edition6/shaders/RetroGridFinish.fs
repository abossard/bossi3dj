/*{
  "ISFVSN":"2.0",
  "DESCRIPTION":"Keep the final projection grading inside the authored 320 by 180 raster on Lantern Run.",
  "INPUTS":[
    {"NAME":"inputImage","TYPE":"image"},
    {"NAME":"retroMix","TYPE":"float","DEFAULT":0.0,"MIN":0.0,"MAX":1.0}
  ]
}*/
void main() {
    vec2 uv=isf_FragNormCoord;
    if(retroMix<=0.0) {
        gl_FragColor=IMG_NORM_PIXEL(inputImage,uv);
        return;
    }
    vec2 raster=vec2(320.0,180.0);
    vec2 cell=(floor(uv*raster)+0.5)/raster;
    vec4 pixel=IMG_NORM_PIXEL(inputImage,cell);
    gl_FragColor=retroMix>=1.0 ? pixel : mix(IMG_NORM_PIXEL(inputImage,uv),pixel,retroMix);
}
