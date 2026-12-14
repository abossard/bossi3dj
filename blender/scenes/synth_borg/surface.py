"""Material data for the unlit shell, windows and sky."""
import numpy as np


def windows(seed=1979):
    rng=np.random.default_rng(seed)
    rows,cols=128,128
    unit=16
    y,x=np.indices((rows*unit,cols*unit),dtype=np.int32)
    i,j=x//unit,y//unit
    def random(w,h):
        return rng.random((rows//h,cols//w),dtype=np.float32)[j//h,i//w]
    u,v=x%unit,y%unit
    sheet=np.zeros((*x.shape,4),np.float32)
    plate=random(4,4)
    vertical=random(1,32)
    wall=random(8,16)
    glaze=(u>np.where(plate<.5,1,3))&(u<14)&(v>3)&(v<np.where(plate>.64,9,14))
    fascia=(x%(unit*4)<4)|(y%(unit*8)<8)
    glaze&=~fascia
    mask=random(2,1)*.67+random(1,1)*.33
    on=(mask<(.06+.38*wall))&glaze&(vertical>.13)
    frost=(u==3)|(v==12)
    cap=np.where(frost,.21,1)*np.where(v==5,1.24,1.)
    variation=np.clip(.37+.31*plate-.27*vertical+.29*random(2,2),.02,.9)
    sheet[:,:,2]=variation*np.where(fascia,.47,1)*np.where(glaze,.58,1)
    sheet[:,:,2]+=.18*((v==2)|(u==15))+.3*(y%(unit*8)==8)
    offices=on*(.22+.78*random(1,1)**2)*cap
    warm=(random(4,8)<.3)|(random(1,1)<.16)
    sheet[:,:,0]=offices*warm
    sheet[:,:,1]=offices*~warm
    panel=(random(8,1)<.10)&(v>6)&(v<9)&(u>0)
    sheet[:,:,1]+=panel*(.13+.36*random(2,1))
    sheet[:,:,0]+=(random(1,4)<.027)*(u==8)*(v<14)*.47
    sheet[:,:,3]=1.
    return np.clip(sheet,0.,1.)


def cloud(seed=1979,size=1024):
    rng=np.random.default_rng(seed)
    result=np.zeros((size,size,4),np.float32)
    def soft(a):
        return a*a*(3-2*a)
    for i in range(3):
        for k in range(2,10):
            n=2**k
            coord=np.arange(size,dtype=np.float32)*n/size
            u=soft(coord%1)
            a=coord.astype(np.int32)
            b=(a+1)%n
            knots=rng.random((n,n),dtype=np.float32)
            strip=knots[:,a]*(1-u)+knots[:,b]*u
            result[:,:,i]+=(strip[a,:]*(1-u[:,None])+strip[b,:]*u[:,None])*(.45*.56**(k-2))
    result[:,:,3]=1
    return result
