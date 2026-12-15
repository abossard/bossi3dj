"""The light, traffic and passenger state of the inhabited night."""
from collections import defaultdict, deque
from dataclasses import asdict
from heapq import heappop, heappush
import math
from random import Random
import secrets

import numpy as np

from .traffic import BLOCK, NODES, Traffic
from .layout import plane, survey
from .transfer import DURATION, journey

RADIUS = 16000.0
CENTRE = (0.0, 0.0, -RADIUS)
WORLD = 1979
SIDE = 17
EXCHANGE = "stop:night_exchange"
STEP = 1 / 30
CIRCUITS = ("amber_windows", "cool_windows", "street", "vehicle", "swarm")


def project(x, y, h):
    x,y=plane(x,y)
    k = (RADIUS+h) / math.sqrt(x*x+y*y+RADIUS**2)
    return x*k, y*k, RADIUS*(k-1)


def unproject(pos):
    x,y,z = pos
    k = RADIUS / (RADIUS+z)
    return (*survey(x*k,y*k), math.sqrt(x*x+y*y+(RADIUS+z)**2)-RADIUS)


def node(x,y):
    return max(-8,min(8,round(x/BLOCK))), max(-8,min(8,round(y/BLOCK)))


def sector(p):
    return f"junction:{p[0]},{p[1]}"


class Fabric:
    def __init__(self, seed=None, count=144):
        self.seed = secrets.randbits(32) if seed is None else seed
        self.rng = Random(self.seed)
        self.traffic = Traffic(self.seed,count)
        self.ticks = 0
        self.time = self.rest = self.charge = self.flash = self.shock = self.tear = 0.
        self.serial = 0
        self.next_pulse = 2+self.rng.random()*3
        self.sources = {}
        self.circuits = {}
        self.power_rng = Random(self.seed ^ 74359)
        self.last_circuit = None
        self.current = np.zeros((SIDE,SIDE,3),np.float32)
        self.feed = np.zeros_like(self.current)
        self.traction = np.zeros(count,np.float32)
        self.drive = np.zeros_like(self.traction)
        self.heat = np.zeros_like(self.traction)
        self.flock_boost = 0.
        self.queue = []
        self.events = deque(maxlen=192)
        self.subscribers = defaultdict(list)
        self.totals = defaultdict(int)
        self.wavefront = []
        self.transfers = deque(maxlen=160)
        self.last_arrival = {}
        self.passenger=None
        self.train=None
        self.trip_at=-DURATION
        self.trip_phase=None
        self.neighbours = {p:list(exits) for p,exits in NODES.items()}
        self.impedance = {(p,q):self.rng.uniform(.75,1.24) for p in self.neighbours for q in self.neighbours[p]}
        self.field = np.zeros((SIDE,SIDE,4),np.float32)
        self.field[:,:,3] = 1
        self.floor = np.array([self.rng.uniform(.025,.13) for _ in range(SIDE**2)],np.float32).reshape(SIDE,SIDE)
        self.field[:,:,1] = self.floor
        self.effects = []
        self.flocks = []
        for i in range(12):
            p = (self.rng.randint(-3,3),self.rng.randint(-2,2)) if i else (-2,0)
            q = self.rng.choice(self.neighbours[p]) if i else (-1,0)
            self.flocks.append([p,q,self.rng.random(),self.rng.random()*math.tau])
        self.wake = np.zeros((12,100,3),np.float32)
        self.head = 0
        self.noise = np.random.default_rng(self.seed).uniform(0,1,(12,128,4)).astype(np.float32)
        self.air_velocity = np.zeros((12,3))
        self.order = (self.noise[:,:,0]**1.38*93).astype(np.int32)
        self.swarm = np.zeros((12,128,3),np.float32)
        self.phase=self.scatter=0
        for _ in range(100):self._flock(STEP,.35)
        self._cloud(.35)

    def subscribe(self,kind,callback):
        self.subscribers[kind].append(callback)
        return lambda:self.subscribers[kind].remove(callback)

    def emit(self,kind,source,location,**payload):
        event=dict(version=1,kind=kind,time=self.time,source=source,location=tuple(location),payload=payload)
        self.events.append(event)
        self.totals[kind]+=1
        for topic in (kind,"*"):
            for callback in tuple(self.subscribers.get(topic,())):
                callback(event)
        return event

    def signal(self,p=(0,0),strength=1.,cause="signal",circuit=None,rider=None):
        if circuit is None:
            choices=(0,1,2,3,4) if cause!="arrival" else (0,2,3)
            options=[k for k in choices if k!=self.last_circuit]
            circuit=self.power_rng.choices(options,[1.+(k==0)*self.charge+(k==2)*self.tear for k in options])[0]
        self.last_circuit=circuit
        target=sector(p)
        location=(p[0]*BLOCK,p[1]*BLOCK,0)
        if circuit==3:
            fleet=self.traffic.vehicles
            index=rider if rider is not None else min(range(len(fleet)),key=lambda i:
                math.hypot(fleet[i].x-location[0],fleet[i].y-location[1]))
            car=fleet[index]
            self.traction[index]=max(self.traction[index],strength)
            target,location=car.id,(car.x,car.y,car.h)
        elif circuit==4:
            self.flock_boost=max(self.flock_boost,strength)
            target,location="flock:0",tuple(map(float,self.wake[0,self.head]))
        self.serial+=1
        ident=self.serial
        self.sources[ident]={p}
        self.circuits[ident]=circuit
        self.wavefront.append((self.time,p,strength))
        self.wavefront=self.wavefront[-8:]
        self.emit("signal",sector(p),location,wave=ident,strength=strength,cause=cause,
                  circuit=CIRCUITS[circuit],recipient=target)
        heappush(self.queue,(self.time,ident,p,strength,0))
        return target,location

    def cue(self,key,level=1,focus=EXCHANGE,rider=None):
        station=self.traffic.stops.get(focus,self.traffic.stops[EXCHANGE])
        p=node(station.x,station.y)
        if key=="disrupt":
            self.traffic.disturb(level)
            self.tear=max(self.tear,level)
            self.signal(p,.93*level,"diversion",circuit=2)
        elif key in ("shock","hit","signal"):
            recipient,location=self.signal(p,level,key,rider=rider)
            if key!="hit":
                self.shock=max(self.shock,level)
                if recipient.startswith("vehicle:") or recipient=="flock:0":
                    self.effect("particles",recipient,location,level)

    def effect(self,kind,source,location,amount):
        if kind not in ("particles","impact","explosion","shot"):
            raise ValueError(kind)
        level=min(1.,max(0.,float(amount)))
        self.effects=self.effects[-7:]+[(self.time,kind,tuple(location),level)]
        return self.emit(kind,source,location,strength=level)

    def _wave(self,resonance):
        while self.queue and self.queue[0][0]<=self.time:
            when,ident,p,strength,hops=heappop(self.queue)
            x,y=p
            value=self.field[y+8,x+8]
            value[0]=min(1.,value[0]+strength*(1-.54*value[2]))
            value[1]=min(1.,value[1]+.37*strength)
            value[2]=min(1.,value[2]+.76*strength)
            circuit=self.circuits[ident]
            if circuit<3:
                cell=self.feed[y+8,x+8]
                cell[circuit]=min(1.,cell[circuit]+strength)
            self.emit("pulse",sector(p),(x*BLOCK,y*BLOCK,0),wave=ident,hops=hops,strength=strength,
                      circuit=CIRCUITS[circuit])
            if hops>=12 or strength<.056:
                continue
            for q in self.neighbours[p]:
                if q in self.sources[ident] or (p,q) in self.traffic.closed:
                    continue
                self.sources[ident].add(q)
                r=self.impedance[p,q]
                delay=(.49-.27*resonance)*r*(.69 if p[1]==q[1]==0 else 1.)
                energy=strength*(.618+.319*resonance)*min(1.08,1.13-.15*r)
                if circuit==2:self.transfers.append((p,q,when,delay,energy))
                heappush(self.queue,(when+delay,ident,q,energy,hops+1))
        if len(self.sources)>32:
            active={event[1] for event in self.queue}
            self.sources={k:v for k,v in self.sources.items() if k in active}
            self.circuits={k:self.circuits[k] for k in active}

    def _flock(self,dt,energy):
        self.head=(self.head+1)%len(self.wake[0]) if dt else 0
        for i,group in enumerate(self.flocks):
            p,q,t,offset=group
            t+=dt*(.225+.055*(i%4)+.52*energy+.28*self.tear)
            if t>=1:
                options=[r for r in self.neighbours[q] if r!=p and (q,r) not in self.traffic.closed]
                if not options:
                    options=[r for r in self.neighbours[q] if (q,r) not in self.traffic.closed]
                if options:
                    def preference(r):
                        mass=self.field[8+r[1],8+r[0],0]
                        return .3+3.5*mass+1.7/(1+r[0]**2+r[1]**2)+(.58 if r[1]==0 else 0)
                    p,q=q,self.rng.choices(options,[preference(r) for r in options])[0]
                    t-=1
                else:
                    t=1
            group[0:3]=p,q,t
            target=((p[0]+(q[0]-p[0])*t)*BLOCK,(p[1]+(q[1]-p[1])*t)*BLOCK,
                    (384 if i<3 else 112)+17*math.sin(offset+self.time*.69)+5*(i%3))
            last=self.wake[i,self.head-1]
            if last[2]==0:
                self.wake[i,self.head]=target
            else:
                velocity=self.air_velocity[i]
                omega=8.5 if i<3 else 13.
                velocity+=(omega**2*(target-last)-2*omega*velocity)*dt
                self.wake[i,self.head]=last+velocity*dt

    def _cloud(self,energy):
        phase=self.phase+self.noise[:,:,1]*math.tau
        radial=self.noise[:,:,2]**.62*(4.7+energy*7+9.5*self.scatter)*(1+.21*np.sin(self.time*2+self.noise[:,:,0]*11))
        points=self.wake[np.arange(len(self.flocks))[:,None],(self.head-self.order)%100]
        self.swarm[:]=points
        self.swarm[:,:,0]+=radial*np.cos(phase*1.17)
        self.swarm[:,:,1]+=radial*np.sin(phase*.86)
        self.swarm[:,:,2]+=radial*np.sin(phase+self.noise[:,:,0]*8)*.61
        halves=np.where(np.arange(self.swarm.shape[1])%2,1,-1)
        split=halves*min(1,1.55*self.scatter**2)
        self.swarm[:3,:,2]+=split*15
        self.swarm[:3,:,0]+=split*8

    def advance(self,dt,c):
        self.rest+=dt
        resonance=c.get("resonance",.61)
        energy=c.get("energy",.3)
        while self.rest+1e-10>=STEP:
            self.rest-=STEP
            self.ticks+=1
            self.time=self.ticks*STEP
            speed=.34+1.41*c.get("traffic",.47)
            age=self.time-self.trip_at
            if self.train and age<11.:
                remaining=self.traffic.time+(11.-age)*speed
                self.train.departure_at=max(self.train.departure_at,remaining)
            self.traffic.advance(STEP*speed)
            self.flock_boost*=math.exp(-STEP*1.41)
            self.flash+=(self.flock_boost-self.flash)*.32
            self.traction*=math.exp(-STEP*1.7)
            self.drive+=(self.traction-self.drive)*.39
            self.heat+=(self.drive-self.heat)*(1-math.exp(-STEP/1.15))
            self.feed*=np.exp(-STEP*np.array((.72,1.36,2.24),np.float32))
            self.current+=(self.feed-self.current)*.33
            self.shock*=math.exp(-STEP*2.2)
            self.tear*=math.exp(-STEP*.23)
            self.field[:,:,0]*=math.exp(-STEP*2.83)
            self.field[:,:,1]+=(self.floor-self.field[:,:,1])*(1-math.exp(-STEP/(1.6+12*c.get("memory",.64))))
            self.field[:,:,2]*=math.exp(-STEP*.87)
            for event in self.traffic.drain_events():
                kind=event["kind"]
                if (kind=="arrival" and event["payload"]["stop"]==EXCHANGE
                        and event["payload"]["unloaded"] and self.time-self.trip_at>=DURATION):
                    self.train=next(car for car in self.traffic.vehicles if car.id==event["source"])
                    self.trip_at=self.time
                    self.train.departure_at=max(self.train.departure_at,self.traffic.time+11.*speed)
                    event["payload"]["departure_at"]=self.train.departure_at
                self.emit(kind,event["source"],event["location"],**event["payload"])
                if kind=="arrival":
                    stop=self.traffic.stops[event["payload"]["stop"]]
                    self.last_arrival[stop.id]=self.time
                    x,y=node(stop.x,stop.y)
                    self.field[y+8,x+8,1]=min(1,self.field[y+8,x+8,1]+.27)
                    if stop.kind=="transit":
                        self.signal((x,y),.47,"arrival")
            if self.train:
                self.passenger=journey(self.time-self.trip_at)
                phase,position=self.passenger[:2]
                if phase!=self.trip_phase:
                    self.trip_phase=phase
                    self.emit("transfer","passenger:exchange",position,vehicle=self.train.id,phase=phase)
            self.charge+=(min(1,.13+.49*c.get("bass",0)+.37*energy+.22*c.get("level",.5))-self.charge)*(1-math.exp(-STEP*1.84))
            if self.time>=self.next_pulse:
                p=self.rng.choice([(0,0),(1,0),(-1,0),(0,2),(-2,-1),(2,1)])
                self.signal(p,.18+.49*self.charge,"circulation")
                self.next_pulse=self.time+self.rng.uniform(3.2,6.4)/(1+self.charge)
            self._wave(resonance)
            self.scatter+=(self.tear-self.scatter)*.094
            self.phase+=STEP*(1.04+self.charge+self.flash*.61)
            self._flock(STEP,energy+self.flash*.57)
        self.effects=[e for e in self.effects if self.time-e[0]<3.8]
        while self.transfers and self.time-self.transfers[0][2]>.68:self.transfers.popleft()
        self._cloud(self.charge)

    def summary(self,rider=0):
        v=self.traffic.vehicles[rider%len(self.traffic.vehicles)]
        return dict(seed=self.seed,seconds=round(self.time,3),rider=asdict(v) if hasattr(v,"__dataclass_fields__") else
                    {key:getattr(v,key) for key in ("id","kind","x","y","h","heading","speed","origin","destination","load","capacity","route","state","empty_kg","payload_kg","mass_kg","acceleration","bank","jerk")},
                    transfer=dict(phase=self.trip_phase,vehicle=self.train.id,position=self.passenger[1]) if self.passenger else None,
                    target=self.traffic.stops[v.destination].name,vehicles=len(self.traffic.vehicles),stops=len(self.traffic.stops),
                    afterglow=round(float(self.heat[rider%len(self.traffic.vehicles)]),4),
                    charge=round(self.charge,3),lit=int((self.field[:,:,0]>.1).sum()),memory=round(float(self.field[:,:,1].mean()),4),
                    disturbance=round(self.tear,3),closures=len(self.traffic.closed),totals=dict(self.totals))
