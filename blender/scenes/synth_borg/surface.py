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


def finishes(seed=1979,size=1536):
    """Periodic local maps in metres. Store reflectance, roughness and relief together."""
    rng=np.random.default_rng(seed+39)
    u=(np.arange(size,dtype=np.float32)+.5)/size
    x,y=u[None,:],u[:,None]
    def grain(w,h=None):
        h=h or w
        def axis(n):
            t=u*n
            a=t.astype(int)
            f=t-a.astype(np.float32)
            return a,(a+1)%n,f*f*(3-2*f)
        a,b,f=axis(w)
        c,d,g=axis(h)
        p=rng.random((h,w),dtype=np.float32)-.5
        rows=p[:,a]*(1-f)+p[:,b]*f
        return rows[c]*(1-g[:,None])+rows[d]*g[:,None]
    def pack(r,g,b):
        data=np.stack((r,g,b,np.ones_like(r)),axis=-1)
        return np.clip(data,0,1,out=data)
    def line(distance,width):
        return np.maximum(0,1-np.abs(distance)/width)

    coarse=grain(7)*.54+grain(23)*.31+grain(71)*.15
    fine=grain(183)*.49+grain(511)*.28+grain(size)*.23
    scuff=grain(13,517)*.6+grain(5,1113)*.4
    scores=np.zeros_like(fine)
    for _ in range(830):
        px,py=rng.integers(0,size,2)
        direction=rng.normal(0,.34) if rng.random()<.72 else rng.uniform(0,np.pi)
        length=int(rng.uniform(.005,.085)*size)
        steps=np.linspace(-1,1,length*3,dtype=np.float32)
        ix=(px+np.cos(direction)*steps*length).astype(int)%size
        iy=(py+np.sin(direction)*steps*length).astype(int)%size
        scores[iy,ix]=np.maximum(scores[iy,ix],(1-steps**2)*rng.uniform(.23,1))
    pitting=np.clip((-fine-coarse*.31-.17)*6,0,1)
    satin=.56+.29*coarse+.18*fine+.22*scuff
    yield "Alloy",pack(satin+.49*scores-.33*pitting,.48+.44*coarse+.27*scuff+.35*fine+.28*pitting-.13*scores,
                       .55+.1*scuff+.09*fine-.24*scores-.25*pitting)

    row=np.floor(y*3)
    dx=np.abs(((x*2+row*.37)%1)-.5)
    dy=np.abs(y*3%1-.5)
    gap=np.minimum((.5-dx)*2.4,(.5-dy)*1.6)
    seam=line(gap,.015)
    lip=line(gap-.017,.011)
    bolt=np.hypot((dx-.463)*2.4,(dy-.447)*1.6)
    seat=line(bolt-.027,.009)
    head=np.clip((.026-bolt)*250,0,1)
    slot=head*line(((dx-.463)*2.4+(dy-.447)*1.6),.006)
    dirt=grain(65,9)*.36+coarse*.45+.23*fine
    joint=np.clip(seam+seat+slot,0,1)
    yield "Plates",pack(.55+dirt-.44*joint+.18*lip+.21*head,.45+.36*dirt+.35*joint-.25*head+.12*scuff,
                         .66+.095*dirt-.59*seam-.32*seat+.1*lip-.16*slot+.08*head)

    cracks=np.zeros_like(fine)
    for axis,freq in ((x,2),(y,3)):
        warp=grain(9,7)*.043+grain(37,54)*.018+grain(138)*.005
        split=np.abs((axis*freq+warp)%1-.5)
        cracks+=line(split,.0028)*np.clip(grain(6)*2+.39,0,1)
    grit=grain(522)*.47+grain(size)*.38+grain(223)*.15
    chips=np.clip((grit+.29*coarse-.155)*7.2,0,1)
    salt=np.clip((-grit-.18)*7,0,1)
    yield "Paving",pack(.44+.42*coarse+.29*grit+.38*chips-.27*salt-.31*cracks,
                         .56+.41*coarse-.32*chips+.26*fine+.13*salt,
                         .48+.3*coarse+.45*grit+.18*chips-.22*salt-.42*cracks)

    beads=np.zeros_like(fine)
    for cells,radius in ((29,.16),(79,.13),(169,.18)):
        jitter=rng.random((cells,cells,3),dtype=np.float32)
        a,b,r=np.moveaxis(jitter[(y*cells).astype(int),(x*cells).astype(int)],-1,0)
        d=np.hypot(x*cells%1-.23-.54*a,y*cells%1-.23-.54*b)
        beads+=np.sqrt(np.maximum(0,1-(d/(radius*(.32+.68*r)))**2))*(21/cells)
    cells=9
    drops=rng.random((cells,cells,3),dtype=np.float32)
    a,b,phase=np.moveaxis(drops[(y*cells).astype(int),(x*cells).astype(int)],-1,0)
    wave=np.hypot(x*cells%1-.37-.26*a,y*cells%1-.37-.26*b)
    yield "Water",pack(beads,wave*2.8,phase)
