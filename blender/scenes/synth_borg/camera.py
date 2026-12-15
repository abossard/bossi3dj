from math import sin,cos,exp,atan2,ceil,copysign,hypot,radians
import numpy as np
from random import Random

from .fabric import project, unproject, RADIUS, EXCHANGE as STATION
from .traffic import make_stops
from .section import towers
from .wards import EXCHANGE,wards
from .exchange import CENTRE as TERMINAL
from .transfer import GROUND

SHOTS=("Director","Orbit","Approach","Night Exchange","Ride","Street","Platform","Swarm","Skyline","Power grid")


def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)


def descent(q,t=0):
    h=63*exp(q*6.16)
    turn=ease((h-660)/5700)
    low=project(-282-h*.36,2,h+8)
    far=(-282-h*.36,2-h*.361*turn,h+8)
    pos=tuple(a+(b-a)*turn for a,b in zip(low,far))
    home=project(120,-83,143)
    aim=(home[0],home[1],home[2]-RADIUS*ease((h-2900)/22800))
    return pos,aim,27.2,.043*sin(t*.12)*(1-q)


def shot(which,t,fabric,c):
    u=t*.084
    if which==1:
        a=t*.033-.64
        pos=(20400*sin(a),-20400*cos(a),30800+1210*sin(u*.67))
        return pos,(910,-275,-RADIUS+140),25.5,.132*sin(u*.41)
    if which==2:
        return descent(c.get("height",.3),t)
    if which==3:
        market=wards()[EXCHANGE].lid
        x,y=TERMINAL
        angle=radians(-67+9*sin(u))
        radius=.68*hypot(market.x-x,market.y-y)
        pos=project(x+radius*sin(angle),y+radius*cos(angle),GROUND+.35*(market.top-GROUND))
        platform=(fabric.traffic.stops if fabric else make_stops())[STATION]
        face=market.width*.22
        target=project(x+face*sin(angle),y+.19*(platform.y-y)+face*cos(angle),.515*market.top)
        return pos,target,16.,.014*cos(.68*u)
    if which==5:
        return project(-147+39*sin(u*.79),-21.9-2.6*sin(u),2.25+.72*cos(u)),project(-55,-13,4.62+1.3*sin(u*.64)),28,-.008
    if which==6:
        return project(144+3.2*cos(u),-39.6+1.8*sin(u),78.14+.25*cos(u*.83)),project(123,-30.8,77.84),29,.013*cos(u)
    if which==7:
        wake=fabric.wake[0]
        centre=np.array(project(*wake[(fabric.head-19)%100]))
        path=np.array(project(*wake[fabric.head]))-project(*wake[(fabric.head-44)%100])
        path[2]=0
        path/=max(.01,np.linalg.norm(path))
        side=np.array([-path[1],path[0],0])
        pos=centre-path*(54+12*cos(1.9*u))+side*(12*sin(2.1*u))+[0,0,32+5*sin(u)]
        return tuple(pos),tuple(centre+path*4),29,.052*sin(2*u)
    peak=max(towers().values(),key=lambda core:core.top)
    if which==8:
        height=peak.top
        a=1.03+.29*sin(.46*u)
        reach=height*(.51+.06*sin(.18*u))
        rise=height-peak.bottom
        pos=project(peak.x+reach*cos(a),peak.y+reach*sin(a),peak.bottom+rise*(.59+.053*cos(u*.31)))
        return pos,project(peak.x,peak.y,peak.bottom+rise*.69),41,.012*cos(u*.2)
    return project(120+526*cos(u*.41),-61,peak.top+607+292*cos(u*.38)),project(116,-24,0),34,.12*sin(u*.2)


class Director:
    def __init__(self,seed):
        self.rng=Random(seed^11209)
        self.time=self.age=0
        self.which=3
        self.mode=0
        self.length=8.
        self.height=.3
        self.following=None
        self.name=SHOTS[3]

    def follow(self,dt,car,energy):
        t=self.time
        a=car.heading
        load=car.load/max(1,car.capacity)
        accel=getattr(car,"acceleration",0.)
        mass=getattr(car,"mass_kg",8000.)/8000
        distance=car.length*1.28+9.3+car.speed*.21+accel*.38
        side=5.5*sin(.21*t)+3.5+car.bank*9.6
        anchor=np.array(project(car.x,car.y,car.h))
        lead=np.array(project(car.x+cos(a)*6,car.y+sin(a)*6,car.h))
        yaw=atan2(lead[1]-anchor[1],lead[0]-anchor[0])
        along=np.array([cos(yaw),sin(yaw),0])
        cross=np.array([-sin(yaw),cos(yaw),0])
        height=4.7+.11*car.speed+1.6*cos(t*.217)+.55*load
        goal=anchor-distance*along+side*cross+[0,0,height]
        focus=anchor+along*(2+car.speed*.16)+cross*car.bank*8+[0,0,1.2+.19*car.pitch]
        desired=np.array([*goal,*focus,34.6,.28*car.bank+.013*sin(t*.4)])
        if self.following!=car.id:
            self.following=car.id
            self.rig=desired.copy()
            self.velocity=np.zeros(8)
        rate=5.35/(1+.085*min(5,mass))
        omega=np.array([rate,rate,4.7,8.4,8.4,7.6,2.18,3.26])
        steps=max(1,ceil(dt*90))
        for _ in range(steps):
            force=omega**2*(desired-self.rig)-1.92*omega*self.velocity
            self.velocity+=force*dt/steps
            self.rig+=self.velocity*dt/steps
        x,y,h=unproject(self.rig[:3])
        dx=x-round(x/240)*240
        dy=y-round(y/240)*240
        a,b=abs(dx)-18,abs(dy)-18
        if min(a,b)>0:
            x-=copysign(a*a/(a+5)*ease(b/10)*ease(1+(b-a)/28),dx)
            y-=copysign(b*b/(b+5)*ease(a/10)*ease(1+(a-b)/28),dy)
        return project(x,y,max(4.8,h)),tuple(self.rig[3:6]),self.rig[6],self.rig[7]

    def frame(self,dt,fabric,c):
        elapsed=dt
        mode=int(c.get("city_view",0))
        dt*=.45+2.2*c.get("cam_speed",.25)
        self.time+=dt
        self.age+=dt
        if mode!=self.mode:
            self.which=mode or 3
            self.age=0.
            self.mode=mode
            if mode==2:self.height=c.get("height",.3)
            self.length=self.rng.uniform(7,12)
        if not mode and self.age>=self.length:
            old=self.which
            rider=fabric.traffic.vehicles[0]
            if old==1:self.which=2
            elif rider.destination=="stop:night_exchange" and rider.state in ("approach","dwell") and old!=6:self.which=6
            elif old==3 and rider.destination=="stop:night_exchange":self.which=4
            elif fabric.tear>.38 and old!=7:self.which=7
            else:self.which=self.rng.choice([i for i in (1,3,4,4,5,7,8,9) if i!=old])
            self.length=23 if self.which==2 else self.rng.uniform(6,12)
            self.age=0
        self.name=SHOTS[self.which]
        if self.which==4:
            return self.follow(elapsed,fabric.traffic.vehicles[int(c.get("rider",0))],c.get("energy",.3))
        self.following=None
        if self.which==2:
            if not mode:
                return descent(1-ease(self.age/self.length),self.time)
            self.height+=(c.get("height",.3)-self.height)*(1-exp(-dt*1.8))
            return descent(self.height,self.time)
        return shot(self.which,self.time,fabric,c)
