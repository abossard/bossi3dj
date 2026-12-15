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

def surface(directions):
    """Return the upper street elevation, distance field of the cuts and crown prominence."""
    x,y,z=np.moveaxis(np.asarray(directions,dtype=float),-1,0)
    ridge=np.cos(6*x+9*y+3*(z-1))*.56+np.sin(11*y-5*x+7*(z-1))*.44
    shelf=np.cos(12*y-18*x+11*(z-1)+.41*np.sin(25*x+3*y))
    relief=2240.+344*ridge+127*shelf+43*np.sin(34*x+18*y+19*(z-1))
    grain=.52*np.sin(12*x-8*z+14*y)+.48*np.sin(34*x-38*y+39*z)
    valley=np.sin(24*y+7*x+8*(z-1)+.52*np.sin(41*x+24*z-24))
    branch=np.sin(26*x-13*y+24*(z-1)+.63*np.sin(44*y+3*x))
    trench=np.minimum(np.abs(valley)-.142,np.abs(branch)-.076+.087*grain)
    prominence=np.clip(.48+.3*grain+.19*shelf+.23*ridge,0.,1.)
    return relief,trench,prominence
