const {exp,cos,PI,max,min}=Math;
const ramp=x=>(x=max(0,min(1,x)),x*x*(3-2*x));

export function cue(t){
  const cycle=t%30;
  const night=t%60>=30;
  const end=cycle-15;
  const release=end>=0?exp(-end*.474)*(1-ramp((end-11)/3)):0;
  const build=ramp((cycle-8.1)/6.21)*(1-ramp(end/.23));
  const beat=((1+cos(t*2*PI*128/60))*.5)**8;
  const intensity=.497+.162*release-.171*build;
  const energy=.329+.118*ramp((cycle-4.5)/4)*(1-ramp((cycle-19.5)/5.22))+
    (night?.553:.134)*ramp((cycle-11)/3)*(1-ramp((cycle-19.5)/4.1));
  return {
    level:.345+energy*.28+.18*release, bass:energy*(.23+.64*beat),beat:.49*beat,
    hue:.032-.023*cos(t*PI/30),energy,intensity,cam:0,
    build,drop_env:release,drop:Math.abs(end)<1e-7?1:0
  };
}
