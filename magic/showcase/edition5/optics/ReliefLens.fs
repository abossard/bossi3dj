/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Reredos. An exterior stage relief of offset painted plywood castings. Two projection heads illuminate an original travelling engraving; both read the same folded relief.",
 "CREDIT": "Original study for bossi3dj by Codex, November 2026.",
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


// Closed plywood chambers are hung from two canted back frames. The audience
// sees the front return of the right bank and the deep cut between the frames.
struct Hit {float t; vec3 n; vec3 panel; vec3 extent; float id; float bank;};
mat2 rotation(float a) {float c=cos(a),s=sin(a); return mat2(c,s,-s,c);}
float tilt(float side){return mix(-.092,.043,side);}
void rayFrame(vec3 ro,vec3 rd,float side,out vec3 a,out vec3 b){
    vec2 pivot=vec2(mix(-1.75,1.31,side),-.74);
    mat2 r=rotation(-tilt(side)); a=ro; b=rd;
    a.xy=pivot+r*(a.xy-pivot); b.xy=r*b.xy;
}
vec3 safeInv(vec3 d){return (step(vec3(0.),d)*2.-1.)/max(abs(d),vec3(.00001));}
bool slab(vec3 a,vec3 inv,vec3 center,vec3 halfSize,out float lo,out float hi){
    vec3 mid=(center-a)*inv, spread=halfSize*abs(inv);
    vec3 near=mid-spread,far=mid+spread;
    lo=max(max(near.x,near.y),near.z); hi=min(min(far.x,far.y),far.z);
    return lo<hi && hi>0.;
}
void box(vec3 a,vec3 inv,vec3 center,vec3 extent,float id,float bank,inout Hit result){
    vec3 mid=(center-a)*inv,spread=extent*abs(inv);
    vec3 near=mid-spread,far=mid+spread;
    float t=max(max(near.x,near.y),near.z);
    if(t>0.&&t<result.t&&t<min(min(far.x,far.y),far.z)){
        vec3 n=near.x>=max(near.y,near.z)?vec3(-sign(inv.x),0,0):
            (near.y>=near.z?vec3(0,-sign(inv.y),0):vec3(0,0,-sign(inv.z)));
        result.t=t; result.n=n; result.panel=a+t/inv-center;
        result.extent=extent;result.id=id;result.bank=bank;
    }
}
Hit trace(vec3 ro,vec3 rd,float limit){
    Hit result;
    result.t=limit;result.id=-1.;result.n=vec3(0);result.extent=vec3(0);result.panel=vec3(0);result.bank=0.;
    vec3 a,b,inv; float bounds,farEdge;
    rayFrame(ro,rd,0.000,a,b); inv=safeInv(b);
    if(slab(a,inv,vec3(-2.165,-0.015,0.090),vec3(1.988,1.668,1.373),bounds,farEdge) && bounds<result.t){
        if(slab(a,inv,vec3(-2.615,-0.015,-0.055),vec3(1.538,1.668,1.228),bounds,farEdge) && bounds<result.t){
            if(slab(a,inv,vec3(-2.615,-0.550,-0.055),vec3(1.538,1.133,1.228),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(-3.515,-0.865,-0.040),vec3(0.638,0.758,0.803),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-3.660,-1.040,-0.630),vec3(0.360,0.240,0.210),13.000,0.000,result);
                    box(a,inv,vec3(-3.550,-1.460,-0.555),vec3(0.600,0.160,0.285),1.000,0.000,result);
                    box(a,inv,vec3(-3.520,-0.520,-0.445),vec3(0.420,0.260,0.395),25.000,0.000,result);
                    box(a,inv,vec3(-3.195,-0.540,0.075),vec3(0.315,0.430,0.685),131.000,0.000,result);
                }
                if(slab(a,inv,vec3(-2.430,-0.550,-0.055),vec3(1.353,1.133,1.228),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-2.775,-1.040,-0.380),vec3(0.505,0.240,0.460),14.000,0.000,result);
                    box(a,inv,vec3(-2.700,-0.520,-0.325),vec3(0.380,0.260,0.515),26.000,0.000,result);
                    box(a,inv,vec3(-2.430,-0.550,-1.035),vec3(1.350,1.130,0.245),113.000,0.000,result);
                    box(a,inv,vec3(-2.270,-1.460,-0.410),vec3(0.650,0.160,0.430),2.000,0.000,result);
                    box(a,inv,vec3(-2.140,-0.050,0.280),vec3(0.350,0.420,0.890),134.000,0.000,result);
                }
            }
            if(slab(a,inv,vec3(-2.645,0.705,-0.120),vec3(1.038,0.948,1.103),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(-3.030,0.220,0.070),vec3(0.653,0.463,0.913),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-3.295,-0.005,-0.520),vec3(0.385,0.235,0.320),37.000,0.000,result);
                    box(a,inv,vec3(-2.640,-0.005,-0.210),vec3(0.250,0.235,0.630),38.000,0.000,result);
                    box(a,inv,vec3(-2.800,0.280,0.185),vec3(0.330,0.390,0.795),132.000,0.000,result);
                    box(a,inv,vec3(-3.125,0.465,-0.555),vec3(0.225,0.215,0.285),49.000,0.000,result);
                    box(a,inv,vec3(-2.630,0.465,-0.170),vec3(0.250,0.215,0.670),50.000,0.000,result);
                }
                if(slab(a,inv,vec3(-2.260,0.930,-0.290),vec3(0.653,0.723,0.933),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-2.255,0.730,-1.015),vec3(0.645,0.520,0.205),115.000,0.000,result);
                    box(a,inv,vec3(-2.665,0.925,-0.320),vec3(0.245,0.225,0.520),61.000,0.000,result);
                    box(a,inv,vec3(-2.180,0.925,-0.230),vec3(0.220,0.225,0.610),62.000,0.000,result);
                    box(a,inv,vec3(-2.575,1.010,0.015),vec3(0.295,0.320,0.625),133.000,0.000,result);
                    box(a,inv,vec3(-2.375,1.410,-0.410),vec3(0.235,0.240,0.430),73.000,0.000,result);
                }
            }
        }
        if(slab(a,inv,vec3(-1.285,-0.235,0.310),vec3(1.108,1.388,1.153),bounds,farEdge) && bounds<result.t){
            if(slab(a,inv,vec3(-1.285,-0.940,-0.005),vec3(1.108,0.683,0.838),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(-1.660,-0.770,-0.005),vec3(0.733,0.513,0.838),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-1.975,-0.520,-0.150),vec3(0.325,0.260,0.690),27.000,0.000,result);
                    box(a,inv,vec3(-1.910,-0.865,0.110),vec3(0.480,0.365,0.720),138.000,0.000,result);
                    box(a,inv,vec3(-1.765,-1.040,-0.230),vec3(0.485,0.240,0.610),15.000,0.000,result);
                    box(a,inv,vec3(-1.280,-0.520,-0.045),vec3(0.350,0.260,0.795),28.000,0.000,result);
                }
                if(slab(a,inv,vec3(-0.890,-0.940,-0.080),vec3(0.713,0.683,0.763),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-1.190,-1.460,-0.360),vec3(0.410,0.160,0.480),3.000,0.000,result);
                    box(a,inv,vec3(-1.175,-0.925,0.035),vec3(0.235,0.295,0.645),139.000,0.000,result);
                    box(a,inv,vec3(-1.040,-1.040,-0.190),vec3(0.220,0.240,0.650),16.000,0.000,result);
                    box(a,inv,vec3(-0.650,-0.520,-0.655),vec3(0.260,0.260,0.185),29.000,0.000,result);
                    box(a,inv,vec3(-0.495,-1.040,-0.665),vec3(0.315,0.240,0.175),17.000,0.000,result);
                }
            }
            if(slab(a,inv,vec3(-1.305,0.455,0.310),vec3(1.068,0.698,1.153),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(-1.780,0.455,0.310),vec3(0.593,0.698,1.153),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-2.055,0.465,-0.135),vec3(0.305,0.215,0.705),51.000,0.000,result);
                    box(a,inv,vec3(-2.055,0.755,0.175),vec3(0.285,0.365,0.785),135.000,0.000,result);
                    box(a,inv,vec3(-2.010,-0.005,-0.075),vec3(0.360,0.235,0.765),39.000,0.000,result);
                    box(a,inv,vec3(-1.715,0.925,-0.360),vec3(0.225,0.225,0.480),63.000,0.000,result);
                    box(a,inv,vec3(-1.475,0.135,0.425),vec3(0.285,0.355,1.035),136.000,0.000,result);
                }
                if(slab(a,inv,vec3(-0.985,0.220,0.050),vec3(0.748,0.463,0.893),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-1.440,0.465,-0.095),vec3(0.290,0.215,0.745),52.000,0.000,result);
                    box(a,inv,vec3(-1.365,-0.005,0.050),vec3(0.265,0.235,0.890),40.000,0.000,result);
                    box(a,inv,vec3(-0.960,0.465,-0.415),vec3(0.170,0.215,0.425),53.000,0.000,result);
                    box(a,inv,vec3(-0.875,-0.005,-0.320),vec3(0.205,0.235,0.520),41.000,0.000,result);
                    box(a,inv,vec3(-0.445,-0.005,-0.725),vec3(0.205,0.235,0.115),42.000,0.000,result);
                }
            }
        }
    }
    rayFrame(ro,rd,1.000,a,b); inv=safeInv(b);
    if(slab(a,inv,vec3(-0.090,0.185,0.365),vec3(4.033,2.218,1.778),bounds,farEdge) && bounds<result.t){
        if(slab(a,inv,vec3(-0.330,-0.190,0.365),vec3(3.793,1.843,1.778),bounds,farEdge) && bounds<result.t){
            if(slab(a,inv,vec3(-0.330,-0.675,-0.285),vec3(3.793,1.358,1.128),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(-0.330,-1.145,-0.595),vec3(3.793,0.888,0.818),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(-3.505,-1.880,-0.710),vec3(0.105,0.150,0.330),123.000,1.000,result);
                    box(a,inv,vec3(-0.400,-1.165,-0.235),vec3(0.510,0.385,0.375),141.000,1.000,result);
                    box(a,inv,vec3(-0.330,-1.735,-0.830),vec3(3.790,0.075,0.580),124.000,1.000,result);
                    box(a,inv,vec3(-0.185,-1.460,-0.410),vec3(0.565,0.160,0.430),4.000,1.000,result);
                    box(a,inv,vec3(-0.110,-0.520,-0.710),vec3(0.260,0.260,0.130),30.000,1.000,result);
                    box(a,inv,vec3(0.270,-1.040,-0.310),vec3(0.420,0.240,0.530),18.000,1.000,result);
                }
                if(slab(a,inv,vec3(0.785,-0.485,-0.190),vec3(0.868,1.168,1.033),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(0.420,-0.005,-0.630),vec3(0.310,0.235,0.210),43.000,1.000,result);
                    box(a,inv,vec3(0.480,-0.715,0.115),vec3(0.360,0.435,0.725),142.000,1.000,result);
                    box(a,inv,vec3(0.570,-0.520,-0.170),vec3(0.400,0.260,0.670),31.000,1.000,result);
                    box(a,inv,vec3(0.765,0.465,-0.580),vec3(0.265,0.215,0.260),54.000,1.000,result);
                    box(a,inv,vec3(0.785,-0.945,-1.025),vec3(0.865,0.705,0.195),118.000,1.000,result);
                    box(a,inv,vec3(0.960,-1.460,-0.160),vec3(0.560,0.160,0.680),5.000,1.000,result);
                }
            }
            if(slab(a,inv,vec3(1.390,-0.190,0.550),vec3(0.883,1.843,1.593),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(1.490,-0.900,0.385),vec3(0.783,1.133,1.428),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(1.170,-1.870,-0.710),vec3(0.110,0.160,0.330),121.000,1.000,result);
                    box(a,inv,vec3(1.130,-1.040,-0.070),vec3(0.420,0.240,0.770),19.000,1.000,result);
                    box(a,inv,vec3(1.165,-0.905,0.375),vec3(0.305,0.495,0.985),143.000,1.000,result);
                    box(a,inv,vec3(1.285,-0.520,0.075),vec3(0.295,0.260,0.915),32.000,1.000,result);
                    box(a,inv,vec3(1.880,-0.270,0.600),vec3(0.390,0.460,1.210),149.000,1.000,result);
                    box(a,inv,vec3(1.030,-0.005,-0.130),vec3(0.280,0.235,0.710),44.000,1.000,result);
                }
                if(slab(a,inv,vec3(1.385,0.695,0.650),vec3(0.878,0.958,1.493),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(1.795,-0.005,0.095),vec3(0.465,0.235,0.935),45.000,1.000,result);
                    box(a,inv,vec3(1.105,0.180,0.765),vec3(0.595,0.440,1.375),144.000,1.000,result);
                    box(a,inv,vec3(1.370,0.465,-0.105),vec3(0.320,0.215,0.735),55.000,1.000,result);
                    box(a,inv,vec3(1.720,0.905,0.435),vec3(0.380,0.415,1.045),147.000,1.000,result);
                    box(a,inv,vec3(1.205,0.925,-0.510),vec3(0.325,0.225,0.330),64.000,1.000,result);
                    box(a,inv,vec3(1.835,0.925,-0.120),vec3(0.285,0.225,0.720),65.000,1.000,result);
                    box(a,inv,vec3(1.415,1.410,-0.580),vec3(0.235,0.240,0.260),74.000,1.000,result);
                }
            }
        }
        if(slab(a,inv,vec3(2.285,0.185,0.005),vec3(1.658,2.218,1.308),bounds,farEdge) && bounds<result.t){
            if(slab(a,inv,vec3(2.285,-0.510,0.005),vec3(1.658,1.523,1.308),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(2.690,-1.130,0.145),vec3(1.153,0.903,1.168),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(2.965,-1.870,-0.700),vec3(0.105,0.160,0.320),120.000,1.000,result);
                    box(a,inv,vec3(2.085,-1.460,-0.265),vec3(0.545,0.160,0.575),6.000,1.000,result);
                    box(a,inv,vec3(3.245,-1.460,-0.430),vec3(0.595,0.160,0.410),7.000,1.000,result);
                    box(a,inv,vec3(2.115,-1.040,-0.105),vec3(0.545,0.240,0.735),20.000,1.000,result);
                    box(a,inv,vec3(3.115,-1.040,-0.330),vec3(0.435,0.240,0.510),21.000,1.000,result);
                    box(a,inv,vec3(2.610,-0.745,0.350),vec3(0.320,0.515,0.960),150.000,1.000,result);
                }
                if(slab(a,inv,vec3(2.285,-0.345,-0.190),vec3(1.658,1.358,1.113),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(2.160,-0.520,0.025),vec3(0.560,0.260,0.865),33.000,1.000,result);
                    box(a,inv,vec3(3.340,-0.520,-0.320),vec3(0.600,0.260,0.520),34.000,1.000,result);
                    box(a,inv,vec3(2.080,-0.345,-1.045),vec3(1.450,1.355,0.255),116.000,1.000,result);
                    box(a,inv,vec3(3.430,-0.285,0.155),vec3(0.480,0.325,0.765),153.000,1.000,result);
                    box(a,inv,vec3(2.590,-0.005,-0.080),vec3(0.310,0.235,0.760),46.000,1.000,result);
                    box(a,inv,vec3(3.345,-0.005,-0.400),vec3(0.425,0.235,0.440),47.000,1.000,result);
                    box(a,inv,vec3(3.380,0.370,-0.045),vec3(0.290,0.310,0.565),154.000,1.000,result);
                }
            }
            if(slab(a,inv,vec3(2.655,1.310,-0.080),vec3(1.048,1.093,1.223),bounds,farEdge) && bounds<result.t){
                if(slab(a,inv,vec3(2.705,0.685,0.150),vec3(0.998,0.468,0.993),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(2.095,0.465,-0.005),vec3(0.385,0.215,0.835),56.000,1.000,result);
                    box(a,inv,vec3(2.805,0.465,-0.180),vec3(0.305,0.215,0.660),57.000,1.000,result);
                    box(a,inv,vec3(3.415,0.465,-0.520),vec3(0.285,0.215,0.320),58.000,1.000,result);
                    box(a,inv,vec3(2.565,0.620,0.265),vec3(0.365,0.400,0.875),152.000,1.000,result);
                    box(a,inv,vec3(2.430,0.925,-0.090),vec3(0.290,0.225,0.750),66.000,1.000,result);
                    box(a,inv,vec3(2.940,0.925,-0.320),vec3(0.200,0.225,0.520),67.000,1.000,result);
                }
                if(slab(a,inv,vec3(2.230,1.645,-0.290),vec3(0.623,0.758,1.013),bounds,farEdge) && bounds<result.t){
                    box(a,inv,vec3(2.180,1.360,-1.050),vec3(0.570,0.470,0.250),117.000,1.000,result);
                    box(a,inv,vec3(1.895,1.410,-0.265),vec3(0.225,0.240,0.575),75.000,1.000,result);
                    box(a,inv,vec3(2.495,1.410,-0.115),vec3(0.355,0.240,0.725),76.000,1.000,result);
                    box(a,inv,vec3(2.230,1.700,0.055),vec3(0.340,0.350,0.665),148.000,1.000,result);
                    box(a,inv,vec3(2.110,1.885,-0.340),vec3(0.230,0.215,0.500),85.000,1.000,result);
                    box(a,inv,vec3(2.565,1.885,-0.265),vec3(0.205,0.215,0.575),86.000,1.000,result);
                    box(a,inv,vec3(2.585,2.260,-0.440),vec3(0.135,0.140,0.400),97.000,1.000,result);
                }
            }
        }
    }
    result.n.xy=rotation(tilt(result.bank))*result.n.xy;
    return result;
}

float h1(float n){return fract(sin(n*127.1+11.27)*4375.51);}
float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.3);return fract((q.x+q.y)*q.z);}
float paintNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+1.),f.x),f.y);
}
vec3 pigment(float h,float s){
    vec3 k=clamp(abs(fract(h+vec3(0,.66667,.33333))*6.-3.)-1.,0.,1.);
    return mix(vec3(1),k,s);
}
float lineMask(float d,float radius,float aa){return 1.-smoothstep(radius-aa,radius+aa,abs(d));}
float stripe(float x,float w,float aa){return 1.-smoothstep(w-aa,w+aa,abs(fract(x+.5)-.5));}

// The projector coordinates are physically shared by every ply face; a turn
// or setback changes incidence and the drawing narrows over the edge. A
// displaced copy of the drawing is used only on the shuttered plates.
vec2 projectorUV(vec3 p,vec3 source){
    float plane=source.z/(source.z-p.z);
    return source.xy+(p.xy-source.xy)*plane;
}
vec3 drawing(vec2 p,float t,float id,float a){
    float clock=mod(t,1040.);
    float sweep=.27*clock+.19*bass;
    float pulse=exp(-4.2*abs(fract(.122*p.x+.080*p.y-.18*clock+.4)-.5));
    float offset=(h1(id+2.)-.5)*(.027+.22*opposite);
    p.x+=offset+.12*sin(clock*.14)+.13*(width-.5);
    p.y+=.45*sin(.61*p.x+.24)+.065*sin(p.x*2.1+.6)-.13*p.x;
    float scroll=.10*clock+.023*kick*pulse;
    // A single folded ribbon cuts diagonally into the void. Registration
    // lines flank a strip of ragged, hard white masking film.
    float channel=p.y+.37+.20*cos(1.07*p.x-scroll)-.065*sin(2.4*p.x-.45*scroll);
    float rails=lineMask(channel-.29,.023,a)+lineMask(channel+.23,.031,a);
    float nested=(lineMask(channel-.346,.009,a)+lineMask(channel+.292,.010,a))*(.48+.4*detail);
    float band=lineMask(channel-.025,.112+.028*shape,a);
    float bites=smoothstep(-.12,.28,sin(1.54*p.x-.43*scroll)+.29*sin(4.1*p.x));
    float teeth=stripe(5.8*p.x+1.84*p.y-.41*scroll,.21,a*5.8);
    float keel=clamp(rails+nested+band*mix(.07+.93*teeth,1.,bites),0.,1.);
    // Cabinetmaker's compass engraving: asymmetrical elliptical paths with an
    // inked broad segment, interrupted near one tangent by a comb of strokes.
    vec2 q=p-vec2(-1.23+.12*sin(scroll),.16);
    q.y+=.12*sin(1.5*q.x+.18*clock);
    float radius=length(q*vec2(.69,1.18));
    float ring=lineMask(radius-.714,.034,a)+lineMask(radius-.86,.019,a)+lineMask(radius-.943,.012,a);
    float rim=lineMask(radius-1.095,.047,a);
    float angle=atan(q.y*1.18,q.x*.69);
    float fan=step(-.25,q.y)*smoothstep(-.88,-.70,cos(angle+.49));
    float strokes=stripe(angle*15.25+radius*.79-.10*scroll,.20,a*13./max(.45,radius));
    float comb=fan*lineMask(radius-.80,.48,a)*(.14+(.76+.22*hats)*strokes);
    ring*=smoothstep(-.76,-.53,sin(angle+.78+.2*sin(scroll)));
    rim*=smoothstep(-.69,.63,cos(angle-.97));
    // Rising sails are separately cued by the second staggered shutter.
    float rung=p.y-.105*sin(p.x*3.0)-.42*p.x-.12*sin(.25*clock);
    float ladder=stripe(rung*4.15+.13*scroll,.155+.035*snare,a*4.15);
    float sail=smoothstep(.49,1.32,p.x)*smoothstep(.15,.67,p.y-.15*p.x)
              *(1.-smoothstep(1.67,2.35,abs(p.x-2.1)))*ladder;
    float fold=clamp(keel+ring+rim+comb+sail,0.,1.);
    float quiet=(.49+.51*smoothstep(-.63,.22,cos(.81*p.x-.81*p.y-.33*sweep)));
    float travelling=.83+.17*sin(.8*p.x+.51*p.y-.46*sweep);
    return vec3(fold*quiet*travelling,max(max(rim,comb),sail),pulse);
}

vec3 plywood(Hit hit,vec3 p,vec3 N,float a){
    vec3 l=hit.panel,h=hit.extent;
    vec3 face=abs(hit.n); face.xy=abs(rotation(-tilt(hit.bank))*hit.n.xy);
    vec2 local,extent;
    if(face.z>.8){local=l.xy;extent=h.xy;}
    else if(face.x>.8){local=l.zy;extent=h.zy;}
    else{local=l.xz;extent=h.xz;}
    vec2 edge=extent-abs(local);
    float border=min(edge.x,edge.y);
    float tooth=clamp(1.-border/(.015+a),0.,1.);
    float variation=h1(hit.id*1.93);
    vec2 wood=local*vec2(3.15,49.)+vec2(2.*variation,hit.id);
    float rings=paintNoise(wood+vec2(.9*sin(6.*local.y),4.*paintNoise(local*2.8)));
    float veneer=1.-smoothstep(.011,.042,abs(border-.023));
    float skim=smoothstep(-.45,.8,dot(N,normalize(vec3(-3.,2.,1.))));
    float ply=.3+.7*smoothstep(-.33,.37,sin(410.*local.y+4.*variation));
    vec2 screwDist=abs(local)-extent+vec2(.046,.046);
    float screw=lineMask(length(screwDist)-.009,.0035,a)*step(.1,min(extent.x,extent.y));
    vec3 timber=vec3(.13,.076,.041)*(.57+.43*rings);
    vec3 coat=mix(vec3(.004,.007,.012),vec3(.044,.047,.054),rings*skim+.13*variation);
    vec3 col=mix(coat,timber,(.065+.28*veneer+.18*tooth)*(.5+.5*ply));
    col+=vec3(.23,.19,.15)*(tooth*(.10+.31*skim)+.42*screw);
    col+=vec3(.022,.026,.029)*veneer*skim;
    return col;
}
float rod(vec2 p,vec2 a,vec2 b,float aa){vec2 d=b-a;return lineMask(length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.)),.009,aa);}
vec3 stage(vec2 p,vec3 ro,vec3 rd,float aa){
    vec3 col=vec3(.002,.003,.005);
    // Black masking legs, a hoisted rail and backline flats give the scale of
    // an empty auditorium. They sit four metres behind the plywood relief.
    float tt=(-4.7-ro.z)/rd.z;vec2 w=ro.xy+tt*rd.xy;
    float legs=rod(w,vec2(-5.28,-2.14),vec2(-5.28,3.73),aa)
            +rod(w,vec2(-5.03,-2.14),vec2(-5.03,3.73),aa);
    float panels=abs(fract((w.y+1.36)*1.14)-.5)*2.;
    legs+=lineMask(w.x+5.155+(panels-.5)*.244,.009,aa)*(1.-smoothstep(.10,.17,abs(w.x+5.155)));
    float rail=rod(w,vec2(-5.31,2.92),vec2(4.70,3.22),aa);
    float curtain=paintNoise(vec2(w.x*3.4,0.8))*smoothstep(-1.1,1.4,w.y);
    col+=vec3(.006,.010,.014)*curtain+vec3(.055,.064,.070)*min(1.,legs+.54*rail);
    if(rd.y<-.001){
        float fg=(-2.04-ro.y)/rd.y;
        if(fg>0. && fg<tt){vec3 floorP=ro+rd*fg;
            float splice=stripe(floorP.z*1.36+.13,.015,aa)*.013;
            float falloff=exp(-.20*abs(floorP.x)-.43*abs(floorP.z));
            col=vec3(.015,.018,.022)+vec3(.031,.032,.033)*(falloff+.18*paintNoise(floorP.xz*vec2(2.,19.)))+splice;
        }
    }
    return col;
}
void main(){
    vec2 p=(orchardLensPixel().xy-.5*RENDERSIZE)/RENDERSIZE.y;
    float t=motionClock;
    float rake=smoothstep(0.,1.,opposite);
    vec3 ro=mix(vec3(4.63,-1.13,10.20),vec3(-.71,.38,10.65),rake)
            +vec3(.36*sin(.09*t),.18*sin(.13*t+.9),0.)*(1.-.77*rake);
    vec3 aim=vec3(-.08+.085*sin(.12*t),.16+.048*cos(.16*t),-.13);
    vec3 look=normalize(aim-ro),right=normalize(cross(look,vec3(0,1,0))),up=cross(right,look);
    vec3 rd=normalize(look*(1.94+.052*shape)+p.x*right+p.y*up);
    Hit hit=trace(ro,rd,29.);
    float aa=4.95/RENDERSIZE.y;
    vec3 col=stage(p,ro,rd,aa);
    if(hit.id>0.){
        vec3 pos=ro+rd*hit.t;
        vec3 N=hit.n;
        vec3 material=plywood(hit,pos,N,aa);
        // A side balcony lantern takes over from the high front projector.
        // The shadows trace the same box geometry as the audience ray.
        vec3 source=mix(vec3(3.6,3.35,8.50),vec3(-7.75,2.48,4.38),rake);
        vec3 toLamp=source-pos;float dist=length(toLamp);vec3 light=toLamp/dist;
        float facing=dot(N,light), lightCover=0.;
        if(facing>.01){
            Hit shadow=trace(pos+N*.009,light,dist);
            lightCover=step(-.5,-shadow.id);
        }
        vec2 uv=projectorUV(pos,source);
        float pixel=clamp(aa*.86,.0015,.032);
        vec3 marks=drawing(uv,t,hit.id,pixel);
        float perm=h1(hit.id*3.+7.);
        float bayDim=mix(.35,1.,smoothstep(.015,.47,perm));
        float reflection=sqrt(max(.0,facing));
        float receiving=lightCover*reflection;
        vec3 ivory=vec3(1.,.961,.875)*pigment(bodyHue+.095,clamp(bodyHue*2.2,0.,.68));
        vec3 silver=vec3(.75,.88,1.)*pigment(accentHue+.58,clamp(accentHue*2.2,0.,.78));
        vec3 ink=mix(ivory,silver,.14+.34*marks.y);
        float projected=marks.x*bayDim*(1.16+.19*energy+.18*kick*marks.z);
        float prismatic=.35+.65*pow(max(0.,1.-.38*abs(uv.x-2.52)-.6*abs(uv.y-.46)),2.);
        float pilot=.047+.25*smoothstep(.21,.85,perm)*(.36+.64*marks.z)*prismatic;
        // Selected plate shutters open a solid field so the map has strong
        // cast white shapes to set off its fine curves.
        float shutter=smoothstep(.615,.79,perm)*smoothstep(-.55,.47,sin(uv.y*.93+uv.x*.66-.17*t));
        float solid=.95*shutter*(.58+.42*marks.z);
        float mirrorPlate=step(.0,.27-abs(hit.id-152.));
        float cutFilm=smoothstep(.28,.32,pos.y+.34*pos.x-.31+.036*sin(.19*t));
        solid+=.62*mirrorPlate*cutFilm;
        vec3 colLight=(ink*(projected+solid*(1.-.64*marks.x))+silver*pilot)*receiving;
        // A slotted metal iris throws broad strips on to the facade. Opening
        // it shifts the knife edges by over one cassette; the shift in each
        // received image depends on its depth and includes actual occlusion.
        float iris=smoothstep(0.,1.,.70*kick+.40*bass);
        float leaf=uv.y+.27*uv.x-.21*sin(.68*uv.x-.14*t);
        float position=leaf-(.56+.88*sin(.20*t)+1.48*iris);
        float blade=1.-smoothstep(.26,.30,abs(position)-.15*iris);
        float edge=lineMask(abs(position)-(.32+.15*iris),.019,pixel);
        float divisions=stripe(2.02*uv.x-.53*uv.y+.12*t,.024+.017*hats,pixel*2.);
        float slots=stripe(.755*leaf-.26*sin(.18*t)-.73*iris,.125+.075*iris,pixel);
        float warmField=blade*(.62+.32*divisions)+.65*edge+.36*slots;
        vec3 copper=mix(vec3(1.,.49,.22),ivory,.27)*pigment(bodyHue,.42*bodyHue);
        vec3 raking=receiving*(copper*(.043+warmField)+ivory*(.17*marks.x+.40*edge));
        colLight=mix(colLight,raking,rake);
        // Narrow veneer grain remains visible beneath lit pigment.
        // A lower stage-right projector illuminates the returns concealed from
        // the upper machine. Its engraved section follows the actual depth of
        // every cassette, with a real occlusion test for both beams.
        vec3 lowHead=mix(vec3(5.9,-1.47,5.25),vec3(7.2,-.78,4.25),rake);
        vec3 lowVec=lowHead-pos;
        float lowDist=length(lowVec);
        vec3 lowDir=lowVec/lowDist;
        float lowFacing=max(0.,dot(N,lowDir));
        vec2 reg=lowHead.xy+(pos.xy-lowHead.xy)*(lowHead.z/(lowHead.z-pos.z));
        vec2 mech=reg-vec2(1.09,-.45);
        mech.y+=.12*sin(mech.x*1.8+.06*t);
        float realRad=length(mech*vec2(.65,1.01));
        float dial=lineMask(realRad-.89,.031,pixel)+lineMask(realRad-.98,.012,pixel);
        float skirt=lineMask(mech.y+.52+.11*cos(mech.x*2.-.16*t),.038,pixel);
        float plate=(.32+.68*smoothstep(.16,.75,N.x-.51*N.y))*
                    smoothstep(-1.4,.52,reg.x)*(.57+.43*snare);
        float returnLine=reg.x-.35*reg.y-.76*cos(.11*t);
        float louvers=stripe(.55*returnLine-.21*t-.56*snare,.115+.035*hats,pixel);
        float aperture=exp(-.27*abs(reg.y-.18*reg.x))*smoothstep(-3.8,-.8,reg.x);
        float lowerInk=mix(.74*plate*min(1.,dial+skirt),(.10+.73*louvers)*aperture,rake);
        if(lowFacing>.03 && lowerInk>.005){
            Hit lowerShadow=trace(pos+N*.009,lowDir,lowDist);
            vec3 lowerGel=mix(ivory,vec3(.37,.67,1.)*pigment(.61+accentHue,.4*accentHue),rake);
            colLight+=lowerGel*sqrt(lowFacing)*lowerInk*step(-.5,-lowerShadow.id);
        }
        // With the shutters closed the routered rims are almost black. Their
        // layers pick up the beams only where the mapped image crosses them.
        float edgeExposure=.18+.82*smoothstep(.065,.51,max(max(colLight.r,colLight.g),colLight.b));
        col=material*edgeExposure+colLight*(.94+.36*material.g);
        // The cantilever has a long wraparound registration stroke from its
        // nose to its attachment. Its underside drops back into the stage.
        if(abs(hit.id-144.)<.25){
            vec2 framePos=rotation(-tilt(hit.bank))*pos.xy;
            float phi=framePos.y+.041*sin(.15*t)+.048*pos.z-.23;
            float returnMark=lineMask(phi,.018+.007*bass,pixel);
            float secondary=lineMask(phi+.087,.009,pixel)*smoothstep(-.28,.82,sin(.19*t+framePos.x));
            float wrap=max(N.z,.86*abs(N.x));
            col+=ivory*(.89*returnMark+.43*secondary)*wrap;
        }
        float grazing=pow(1.-max(.0,dot(N,-rd)),2.);
        col+=vec3(.015,.024,.029)*(grazing*(.4+.6*perm));
    }
    gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
