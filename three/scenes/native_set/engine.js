const {min,max,exp,sqrt,sin,PI}=Math;
const clamp=x=>max(0,min(1,x));

export function engine(){
  const s={wheel:.78,pressure:.72,heat:.14,stroke:1,spread:0,bank:0,head:0,beat:0,shutter:0,
    gait:0,phase:0,flow:0,breathing:0,breath:0,flash:0,tail:0,rotor:0,
    captured:0,work:0,vented:0,radiated:0,burst:0};
  s.advance=(dt,c,hits,load,braking,sun)=>{
    const n=max(1,Math.ceil(dt*120)),h=dt/n;
    s.burst=0;
    if(hits.pulse){
      const draw=min(s.pressure,.31*c.pulse_power*hits.pulse);
      s.pressure-=draw;
      s.heat+=.19*draw;
      s.vented+=.81*draw;
      s.burst=clamp(draw/.31);
      s.flash=clamp(s.flash+s.burst);
      s.tail=clamp(s.tail+s.burst);
    }
    for(let i=0;i<n;i++){
      const air=clamp(load);
      s.shutter+=(clamp(1-c.collector/.72)-s.shutter)*(1-exp(-h*3.62));
      const intake=min(1-s.wheel,h*(.25*c.collector*(.35+.65*sun)+.056*braking));
      s.wheel+=intake;
      s.captured+=intake;
      const rpm=sqrt(s.wheel),limit=1-.79*clamp((s.heat-.46)*2.4);
      const rate=.92*c.throttle*rpm*limit;
      const pump=min(s.wheel,(1-s.pressure)/.81,h*rate*(1-.62*s.pressure));
      s.wheel-=pump;
      s.pressure+=.81*pump;
      const torque=sqrt(s.pressure)*limit;
      const out=min(s.pressure,h*torque*(.028+.066*c.throttle+.18*air*(.35+c.stroke)*(.71+.58*c.cadence)
        +.045*s.flash+.027*(.5+.5*s.breath)));
      s.pressure-=out;
      s.work+=out*.76;
      s.heat+=pump*.19+out*.24;
      const cooling=s.heat*(1-exp(-h*(.086+.49*c.cooling+.089*air)));
      s.heat-=cooling;
      s.radiated+=cooling;
      s.flash*=exp(-h*3.71);
      s.tail*=exp(-h/(.16+2.34*c.afterglow));
      s.rotor+=h*rpm*1.86;
      s.phase+=h*(.54+1.37*c.cadence)*(.38+.76*torque)*2*PI/2.688;
      s.gait+=h*(.44+1.16*c.stride)*1.18*torque;
      s.breathing+=h*(.42+1.67*c.respiration)*(.57+.63*torque)*2*PI/3.67;
      s.breath=sin(s.breathing)*(.26+.74*torque);
      s.beat=(.5+.5*sin(s.breathing*2.0-.48))**4*torque;
      s.flow+=h*(.15+1.98*c.flow)*(.34+.86*torque+.45*s.flash);
      const follow=1-exp(-h*4.4);
      s.stroke+=((.26+1.46*c.stroke)*torque-s.stroke)*follow;
      s.spread+=((c.wing_spread-.5)*.84*torque-s.spread)*follow;
      s.bank+=((c.bank-.5)*1.34*torque-s.bank)*follow;
      s.head+=((c.head_tilt-.5)*.96*torque-s.head)*follow;
    }
  };
  return s;
}
