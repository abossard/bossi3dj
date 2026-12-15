/*{"ISFVSN":"2.0","CREDIT":"Night Orchard","DESCRIPTION":"Two full 16:9 frames letterboxed side by side in one 16:9 Syphon program.","INPUTS":[{"NAME":"previousImage","TYPE":"image"},{"NAME":"revisionImage","TYPE":"image"}]}*/
void main(){
    vec2 uv=isf_FragNormCoord;
    if(uv.y<.25 || uv.y>.75){gl_FragColor=vec4(0.,0.,0.,1.);return;}
    vec2 p=vec2(uv.x*2.,2.*(uv.y-.25));
    if(uv.x<.5)gl_FragColor=IMG_NORM_PIXEL(previousImage,p);
    else gl_FragColor=IMG_NORM_PIXEL(revisionImage,p-vec2(1.,0.));
}
