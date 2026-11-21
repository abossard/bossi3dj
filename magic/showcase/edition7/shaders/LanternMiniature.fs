/*{
  "ISFVSN":"2.0",
  "DESCRIPTION":"Keep the narrow diorama focus band and soft foreground inside the logical pixel raster.",
  "INPUTS":[
    {"NAME":"inputImage","TYPE":"image"},
    {"NAME":"amount","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.3},
    {"NAME":"focus","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5}
  ]
}*/
void main(){
    vec2 raster=vec2(320.,180.);
    vec2 cell=(floor(isf_FragNormCoord*raster)+.5)/raster;
    vec3 center=IMG_NORM_PIXEL(inputImage,cell).rgb;
    float outOfFocus=smoothstep(.12,.43,abs(cell.y-mix(.27,.68,focus)))*amount;
    if(outOfFocus<=.01){gl_FragColor=vec4(center,1.);return;}
    vec2 offset=floor(1.+outOfFocus*5.)/raster;
    vec3 neighborhood=(
        IMG_NORM_PIXEL(inputImage,clamp(cell+vec2(offset.x,offset.y),0.,1.)).rgb+
        IMG_NORM_PIXEL(inputImage,clamp(cell+vec2(offset.x,-offset.y),0.,1.)).rgb+
        IMG_NORM_PIXEL(inputImage,clamp(cell+vec2(-offset.x,offset.y),0.,1.)).rgb+
        IMG_NORM_PIXEL(inputImage,clamp(cell-vec2(offset.x,offset.y),0.,1.)).rgb)*.25;
    float luma=dot(center,vec3(.2126,.7152,.0722));
    vec3 crisp=mix(vec3(luma),center,1.0+.18*amount*(1.-outOfFocus));
    gl_FragColor=vec4(clamp(mix(crisp,neighborhood,.86*outOfFocus),0.,1.),1.);
}
