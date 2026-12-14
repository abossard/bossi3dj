const {cos,exp,PI,min,max,floor}=Math;
const ramp=x=>(x=max(0,min(1,x)),x*x*(3-2*x));
export function cue(t,mode){
  const solo=mode==="kepler", age=solo?t%3-1:(t+5.5)%30-7.5;
  const beat=(.5+.5*cos(t*2*PI*128/60))**6;
  const build=solo?ramp((age+1)/.93)*(1-ramp(age/.14)):ramp((age+1.75)/1.68)*(1-ramp(age/.31));
  const burst=age<0?0:exp(-age*.752);
  return {level:.476+.143*beat+.235*burst,energy:.864,bass:.24+.453*beat,beat:beat*.517,build,
    drop:Math.abs(age)<1e-6?1:0,drop_env:burst,hue:.007,intensity:.541,cam:solo?min(5,floor(t/3)):0};
}
