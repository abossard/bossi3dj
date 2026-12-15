"""Settlement along old transport corridors, indexed by Planet direction."""
import numpy as np

HEIGHTS=(270.,612.,1092.)


def history(directions):
    x,y,z=np.moveaxis(np.asarray(directions),-1,0)
    coast=np.sin(19*x-28*y+9*z)+.49*np.cos(36*z+11*y+23*x)
    belt=np.sin(51*x+28*y-43*z+.79*np.cos(74*y+13*z))+np.sin(17*y+23*z-37*x)
    trade=np.exp(-2.3*belt*belt)
    rift=np.sin(44*y-26*x+33*z+.6*np.sin(72*x+40*z))+.51*np.sin(22*y+31*x)
    cuts=np.exp(-17.*rift*rift)
    grain=np.sin(132*x-41*z+79*y)*np.cos(112*y+71*z-20*x)
    age=np.clip(.42+.18*coast+.32*trade+.17*grain-.38*cuts,0.,1.)
    count=np.searchsorted((.225,.465,.715),age)
    use=np.where((trade>.54)&(age>.4),2,np.where(coast+.42*grain<-.36,0,1))
    return count,use,age
