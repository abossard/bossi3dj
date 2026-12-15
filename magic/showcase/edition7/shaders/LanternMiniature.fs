/*{
  "ISFVSN":"2.0",
  "DESCRIPTION":"Depth-staged miniature focus with layered optical glow in the world views.",
  "INPUTS":[
    {"NAME":"inputImage","TYPE":"image"},
    {"NAME":"amount","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.3},
    {"NAME":"focus","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"worldView","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"bloom","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.35}
  ]
}*/
vec3 samplePlate(vec2 uv){return IMG_NORM_PIXEL(inputImage,clamp(uv,0.,1.)).rgb;}
vec3 opticalGlow(vec2 uv,vec2 pitch){
    vec3 sum=vec3(0.);
    for(int i=0;i<8;i++){
        float direction=float(i)*2.3999632;
        float radius=i<4?2.6:7.5;
        vec3 sampleColor=samplePlate(uv+vec2(cos(direction),sin(direction))*pitch*radius);
        float hot=smoothstep(.57,.94,max(sampleColor.r,max(sampleColor.g,sampleColor.b)));
        sum+=sampleColor*hot*(i<4?.17:.08);
    }
    return sum;
}
void main(){
    vec2 raster=vec2(320.,180.);
    vec2 cell=worldView>.5?isf_FragNormCoord:(floor(isf_FragNormCoord*raster)+.5)/raster;
    vec3 center=samplePlate(cell);
    if(worldView>.5){
        vec2 pitch=1./max(vec2(1.),RENDERSIZE);
        vec2 f=pitch*vec2(1920./1080.,1.);
        float farFocus=smoothstep(.08,.44,abs(cell.y-mix(.27,.68,focus)))*amount;
        vec2 blur=f*(1.+10.*farFocus);
        vec3 surround=(samplePlate(cell+blur)+samplePlate(cell-blur)+
                       samplePlate(cell+vec2(-blur.x,blur.y))+samplePlate(cell+vec2(blur.x,-blur.y)))*.25;
        vec3 image=mix(center,surround,.66*farFocus);
        image+=opticalGlow(cell,f)*(.09+.25*bloom);
        gl_FragColor=vec4(clamp(image,0.,1.),1.);
        return;
    }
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
