/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Circle archive adaptation. Retains the folded torus distance and accumulated inverse-glow rendering; the thirty componentwise folds are evaluated analytically for show performance.",
 "CREDIT": "Original twigl.app shader by @YoheiNishitsuji (https://x.com/YoheiNishitsuji?ref_src=twsrc%5Egoogle%7Ctwcamp%5Eserp%7Ctwgr%5Eauthor), ISF V2.0 Version by @dot2dot",
 "CATEGORIES": [
  "Generator"
 ],
 "INPUTS": [
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1000000.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "bodyHue",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "accentHue",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "detail",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "shape",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "bass",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "kick",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "snare",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "hats",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "energy",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "width",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "structure",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "lensZoom",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensX",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensY",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensRoll",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  }
 ]
}*/

// Performer lens, applied before scene geometry and material evaluation.
vec2 orchardLensUV() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 film = (gl_FragCoord.xy / RENDERSIZE - 0.5) * aspect;
    float a = (lensRoll - 0.5) * 6.283185307;
    film = mat2(cos(a), sin(a), -sin(a), cos(a)) * film;
    return 0.5 + film * exp2((0.5-lensZoom)*2.4) / aspect + (vec2(lensX,lensY)-0.5)*0.84;
}
vec4 orchardLensPixel() {
    return vec4(orchardLensUV() * RENDERSIZE, gl_FragCoord.zw);
}




// MIT License
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in all
// copies or substantial portions of the Software.
//
// ADDITIONAL ATTRIBUTION REQUIREMENT:
// When using, modifying, or distributing this software, proper acknowledgment
// and credit must be maintained for both the original authors and any
// substantial contributors to derivative works.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.


// Night Orchard port. Magic supplies a continuous, speed-integrated transport.
vec3 orchardTint(vec3 color, float hue) {
    vec3 axis=vec3(.57735027);float a=hue*6.2831853;
    return max(vec3(0.),color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)));
}
// For positive fold c, 30 iterations of abs(p)-c reduce componentwise
// to a triangular wave inside 30c and abs(p)-30c outside it.
vec3 foldedThirty(vec3 p,float c){
    vec3 a=abs(p);vec3 f=mod(a,2.*c);
    return max(a-30.*c, -min(f,2.*c-f));
}
void main(){
    float animTime=motionClock*.13+.94*opposite;
    float radius=1.63+1.46*structure;
    vec3 origin=vec3(cos(animTime)*radius,.27*(width-.5),sin(animTime)*radius);
    vec3 rd=(vec3(orchardLensPixel().x,0.,orchardLensPixel().y)*2.-RENDERSIZE.xxy)/RENDERSIZE.x;
    float fold=.57+.38*shape+.022*bass, major=.77+.36*opposite,minor=.19+.25*detail;
    float total=0.,d=0.,signal=0.;
    for(int i=0;i<96;i++){
        total+=d;vec3 p=foldedThirty(origin+rd*total,fold);
        d=abs(length(vec2(length(p.xz)-major,p.y))-minor)+.0008;
        signal+=.008-.02*exp(-(.60+.65*detail)*99.*d);
    }
    signal=clamp(signal*1.62,0.,1.);
    vec3 ice=orchardTint(vec3(.69,.81,.91),bodyHue);
    vec3 umbra=orchardTint(vec3(.22,.11,.10),accentHue);
    vec3 col=mix(umbra*.19,ice,pow(signal,1.14))*(.85+.14*energy+.07*kick+.04*hats+.04*snare);
    gl_FragColor=vec4(col,1.);
}
