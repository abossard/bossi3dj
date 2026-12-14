"""Survey coordinates for the older streets around Night Exchange."""
from math import atan2,cos,sin,hypot,exp,copysign
import numpy as np


def _bend(v,a,b,scale):
    if np.isscalar(v):
        d=copysign(max(0.,abs(v)-158),v)
        return a*(1-cos(d/scale))*copysign(1.,d)+b*(sin(d/81)-.29*sin(d/23.49))
    d=np.sign(v)*np.maximum(0,np.abs(v)-158)
    return a*(1-np.cos(d/scale))*np.sign(d)+b*(np.sin(d/81)-.29*np.sin(d/23.49))


def _turn(x,y,sign):
    if np.isscalar(x) and np.isscalar(y):
        a=sign*.79*(1-exp(-max(0,hypot(x,y)-201)**2/503**2))
        c,s=cos(a),sin(a)
    else:
        a=sign*.79*(1-np.exp(-np.maximum(0,np.hypot(x,y)-201)**2/503**2))
        c,s=np.cos(a),np.sin(a)
    return c*x-s*y,s*x+c*y


def plane(x,y):
    u,v=x-120,y+26
    u=u+_bend(v,118.,-18.,292.)
    v=v+_bend(u,-157.,22.,244.)
    u=u+_bend(v,-93.,9.,186.)
    a,b=_turn(u,v,1)
    return a+120,b-26


def survey(x,y):
    u,v=_turn(x-120,y+26,-1)
    u=u-_bend(v,-93.,9.,186.)
    v=v-_bend(u,-157.,22.,244.)
    u=u-_bend(v,118.,-18.,292.)
    return u+120,v-26


def heading(x,y,angle):
    dx,dy=cos(angle)*.3,sin(angle)*.3
    a,b=plane(x-dx,y-dy)
    u,v=plane(x+dx,y+dy)
    return atan2(v-b,u-a)
