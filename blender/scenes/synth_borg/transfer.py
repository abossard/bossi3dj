"""Street-to-market journey. Walking distances and lift travel use survey metres."""
from bisect import bisect_right
from itertools import accumulate
from math import atan2,cos,dist,pi,sin

from .strata import HEIGHTS

GROUND=75.75
MARKET=HEIGHTS[0]
LIFTS=((103.8,-61.5),(125.4,-61.5))
TRAVEL=31.5
DWELL=2.1
LOBBY=114.,94.2
START=126.1,-30.5
RIDES=("inbound","ascent","market","inside","return","descent","concourse","complete")


def walk_point(side,t):
    weight=t*t*(3-2*t)
    x=LIFTS[side][0]
    offset=side*2-1
    end=LOBBY[0]+offset*3.57
    return x+(end-x)*weight+offset*14.5*sin(pi*t)**2,-44+87*t


def reach(t):
    return 5.1+3.6*cos(t*2*pi)**4


class Walk:
    def __init__(self,points,speed):
        self.speed=speed
        self.path=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            before=points[max(i-1,0)]
            after=points[min(len(points)-1,i+2)]
            length=dist(a,b)
            v=min(1.,length/dist(before,b))
            w=min(1.,length/dist(a,after))
            for j in range(10):
                t=j/10
                smooth=t*t*(3-2*t)
                self.path.append(tuple(a[k]+smooth*(b[k]-a[k])+
                                    t*(1-t)*((1-t)*v*(b[k]-before[k])-t*w*(after[k]-a[k])) for k in range(2)))
        self.path.append(points[-1])
        self.samples=list(accumulate((dist(a,b) for a,b in zip(self.path,self.path[1:])),initial=0.))
        self.duration=self.samples[-1]/speed+.64

    def position(self,t):
        elapsed=min(self.duration,max(0.,t))
        edge=min(elapsed,self.duration-elapsed)
        ramp=min(1.,edge/.64)
        covered=self.speed*(edge-min(.64,edge)*.5)*ramp
        if elapsed>self.duration*.5:covered=self.samples[-1]-covered
        i=min(len(self.samples)-2,bisect_right(self.samples,covered)-1)
        a,b=self.path[i],self.path[i+1]
        f=(covered-self.samples[i])/(self.samples[i+1]-self.samples[i])
        left=self.path[max(0,i-1)]
        right=self.path[min(len(self.path)-1,i+2)]
        dx=(b[0]-left[0])*(1-f)+(right[0]-a[0])*f
        dy=(b[1]-left[1])*(1-f)+(right[1]-a[1])*f
        return (a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f),atan2(dy,dx),covered,ramp


OUT=Walk((START,(126.04,-32.46),(125.13,-33.02),(116.,-38.22),(105.21,-40.04),
          (103.8,-45.03),(103.8,-53.4),LIFTS[0]),1.56)
UP=Walk((LIFTS[0],(103.8,-53.),*(walk_point(0,i/24) for i in range(25)),(110.43,63.),(110.43,77.),(114.,84.),(114.,89.),LOBBY),1.49)
BACK=Walk((LOBBY,(114.,89.),(114.,84.),(117.57,77.),(117.57,63.),*(walk_point(1,i/24) for i in range(24,-1,-1)),
           (125.4,-53.),LIFTS[1]),1.53)
HOME=Walk((LIFTS[1],(125.4,-53.),(128.4,-47.5),(133.7,-48.64),(134.16,-52.38),(136.14,-54.05)),1.43)
TIMES=tuple(accumulate((OUT.duration,DWELL*2+TRAVEL,UP.duration,7.4,BACK.duration,
                        DWELL*2+TRAVEL,HOME.duration),initial=.76))
DURATION=TIMES[-1]+DWELL+TRAVEL


def elevation(t):
    u=min(1.,max(0.,t/TRAVEL))
    return (MARKET-GROUND)*u**3*(10+u*(6*u-15))


def journey(age):
    phase=max(0,bisect_right(TIMES,age)-1)
    local=age-TIMES[phase]
    first=age-TIMES[1]-DWELL
    second=age-TIMES[5]-DWELL
    lifts=(GROUND+elevation(first)-elevation(first-TRAVEL-13),
           MARKET-elevation(second)+elevation(second-TRAVEL-13))
    walk=OUT if phase<2 else UP if phase<4 else BACK if phase<6 else HOME
    xy,yaw,covered,ramp=walk.position(age-TIMES[phase-phase%2])
    if phase in (1,5):
        z=lifts[phase//4]
        turn=min(1.,max(0.,local/2))
        yaw+=pi*turn*turn*(3-2*turn)
    elif phase in (2,3,4):
        z=MARKET
        if phase==3:
            delta=BACK.position(0.)[1]-yaw
            u=min(1.,max(0.,(local-4.6)/2.5))
            yaw+=atan2(sin(delta),cos(delta))*u*u*(3-2*u)
    else:
        z=GROUND+.08*min(1.,max(0.,(xy[1]+32.)/.52))
    return RIDES[phase],(*xy,z),yaw,covered,ramp,lifts


def build():
    from .architecture import Batch
    b=Batch()
    centre=sum(x for x,y in LIFTS)/2
    for i in range(6):
        b.box("industrial",centre+(i-2.5)*58/6,-51.1,MARKET-12,58/6,14.2,12.,roof="deck")
    for x,y in LIFTS:
        for s in (-1,1):
            b.box("hull",x+3.35*s,y+1,GROUND-1.4,2.6,5.7,MARKET-GROUND+1.7,cut=.49)
            b.beam("iron",(x+3.35*s,y+2,MARKET-52),(x+4*s,-44,MARKET-4),3.16)
            b.box("metal",x+3.35*s,y+3.72,GROUND+4,.69,.34,MARKET-GROUND-5)
            for k in range(11):
                b.box("service",x+3.35*s,y+3.83,GROUND+5+16.4*k,.38,.32,3.11)
    for side in (0,1):
        def cross(j):
            t=j/32
            x,y=walk_point(side,t)
            half=reach(t)
            opposite=walk_point(1-side,t)[0]
            inward=min(half,abs(opposite-x)*.43)
            return (x-(inward if side else half),y),(x+(half if side else inward),y)
        for i in range(32):
            a,d=cross(i)
            c,e=cross(i+1)
            crown=3.25+8.31*(2*(i+.5)/32-1)**2
            b.prism("tower" if i%4 else "hull",[a,d,e,c],MARKET-crown,crown,roof="deck")
            for p,q in ((a,c),(d,e)):
                b.beam("hull",(*p,MARKET-.55),(*q,MARKET-.55),1.16)
                for height in (.52,1.14):
                    b.beam("metal",(*p,MARKET+height),(*q,MARKET+height),.113)
                b.beam("metal",(*p,MARKET-.1),(*p,MARKET+1.22),.17)
                if i%3!=2:
                    b.beam("amber" if side else "service",(*p,MARKET+1.21),(*q,MARKET+1.21),.081)
            if i%4==1:
                x,y=(d if side else a)
                b.drum("iron",x,y,MARKET-.55,.41,3.45,12,.68)
                b.drum("bay" if side else "service",x,y,MARKET+2.84,.37,.41,12)
                b.drum("panel",x,y,MARKET+3.24,.49,.11,12)
    return b
