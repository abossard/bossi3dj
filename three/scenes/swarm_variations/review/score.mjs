const {cos,exp,max,min,PI}=Math;
const ramp=x=>(x=max(0,min(1,x)),x*x*(3-2*x));
export function cue(t){
  const time=t%15,age=time-7.5;
  const beat=(.5+.5*cos(t*2*PI*128/60))**8;
  const build=ramp((time-2.2)/4.98)*(1-ramp(age/.134));
  const release=age>=0?exp(-age*.681)*(1-ramp((age-5)/2)):0;
  const energy=.297+build*.553+release*.675;
  return {
    level:.401+.441*energy,beat:.715*beat,bass:energy*(.25+.614*beat),
    intensity:.53+.117*energy,hue:.024-.024*cos(t*2*PI/15),cam:0,
    build,energy,drop_env:release,drop:Math.abs(age)<1e-7?1:0
  };
}
