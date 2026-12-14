from math import sin,cos,exp,pi
from random import Random

from .fabric import project, RADIUS

SHOTS=("Director","Orbit","Approach","Night Exchange","Ride","Street","Platform","Swarm","Skyline","Power grid")


def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)


def descent(q,t=0):
    h=43*exp(q*6.55)
    turn=ease((h-660)/5700)
    pos=(-282-h*.36, 2-h*.361*turn,h+8)
    home=project(120,-71,102)
    aim=(home[0],home[1],home[2]-RADIUS*ease((h-2900)/22800))
    return pos,aim,28+6.8*(1-q),.043*sin(t*.12)*(1-q)


def shot(which,t,fabric,c):
    u=t*.084
    if which==1:
        a=t*.033-.64
        pos=(20400*sin(a),-20400*cos(a),30800+1210*sin(u*.67))
        return pos,(910,-275,-RADIUS+140),25.5,.132*sin(u*.41)
    if which==2:
        return descent(c.get("height",.3),t)
    if which==3:
        return project(-247+80*sin(u),11+22*cos(u),132+48*sin(.71*u)),project(118,-104,129),32,.049*cos(.68*u)
    if which==4:
        car=fabric.traffic.vehicles[int(c.get("rider",0))%len(fabric.traffic.vehicles)]
        x,y,z=car.x,car.y,car.h
        dx,dy=cos(car.heading),sin(car.heading)
        length=car.length*1.38+11
        lateral=4.6+1.8*sin(u*2)
        a,b=x-dx*length-dy*lateral,y-dy*length+dx*lateral
        if abs(a-round(a/240)*240)>26 and abs(b-round(b/240)*240)>26:
            if abs(dx)>abs(dy):b=round(y/240)*240+max(-25,min(25,y-round(y/240)*240))
            else:a=round(x/240)*240+max(-25,min(25,x-round(x/240)*240))
        return project(a,b,z+6.9+1.75*sin(.87*u)),project(x+dx*7,y+dy*7,z+1.2),32,car.bank*.38
    if which==5:
        return project(-178+53*sin(u*.79),-23.8-2.6*sin(u),3.5+1.25*cos(u)),project(10,-8,22+7*sin(u*.64)),24,-.019
    if which==6:
        return project(179+6*cos(u),-9.1+5.1*sin(u),80.8+1.9*cos(u*.83)),project(110,-37,79.7),41,.023*cos(u)
    if which==7:
        a,b,h=fabric.wake[0,fabric.head]
        return project(a-53,b+8,h+48),project(a,b,h),27,.17*sin(.89*u)
    if which==8:
        return project(-963+187*cos(u),-576+228*sin(u),547+76*cos(u*.54)),project(210,6,146),42,.025
    return project(21+480*cos(u*.54),-410,1670+411*cos(u*.57)),project(116,-24,0),29,.18*sin(u*.2)


class Director:
    def __init__(self,seed):
        self.rng=Random(seed^11209)
        self.time=self.age=0
        self.which=3
        self.mode=0
        self.length=8.
        self.height=.3
        self.returning=False
        self.name=SHOTS[3]

    def frame(self,dt,fabric,c):
        mode=int(c.get("city_view",0))
        dt*=.45+2.2*c.get("cam_speed",.25)
        self.time+=dt
        self.age+=dt
        if mode!=self.mode:
            self.which=mode or 3
            self.age=0.
            self.mode=mode
            self.length=self.rng.uniform(7,12)
        if not mode and self.age>=self.length:
            old=self.which
            self.which=2 if old==1 else self.rng.choice([i for i in (1,3,4,4,5,6,8,9) if i!=old])
            self.length=23 if self.which==2 else self.rng.uniform(6,12)
            self.age=0
        self.name=SHOTS[self.which]
        if self.which==2:
            if not mode:
                return descent(1-ease(self.age/self.length),self.time)
            self.height+=(c.get("height",.3)-self.height)*(1-exp(-dt*1.8))
            return descent(self.height,self.time)
        return shot(self.which,self.time,fabric,c)
