"""One indexed ground shell in Planet coordinates, including the poles."""
import numpy as np

from .fabric import RADIUS

GRADE=-.65


def skin(resolution=128):
    t=np.arange(-resolution,resolution+1,2,dtype=np.int32)
    a,b=np.meshgrid(t,t)
    base=np.stack((a,b,np.full_like(a,resolution)),axis=-1).reshape(-1,3)
    faces=[]
    for axis in range(3):
        front=np.roll(base,axis,axis=1)
        faces.extend((front,-front.reshape(len(t),len(t),3)[:,::-1].reshape(-1,3)))
    indexed,remap=np.unique(np.vstack(faces),axis=0,return_inverse=True)
    p=indexed.astype(np.float64)/resolution
    u=p**2
    i,j=np.roll(u,1,axis=1),np.roll(u,2,axis=1)
    point=p*np.sqrt(1-(i+j)*.5+i*j/3)
    vertices=point*(RADIUS+GRADE)
    vertices[:,2]-=RADIUS
    index=remap.reshape(6,len(t),len(t))
    quads=np.stack((index[:,:-1,:-1],index[:,:-1,1:],index[:,1:,1:],index[:,1:,:-1]),axis=-1)
    quads=quads.reshape(-1,4).astype(np.int32)
    uv=np.stack((a,b),axis=-1).astype(np.float32)*(RADIUS*np.pi/(4*resolution))
    uv=np.stack((uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]),axis=2)
    uv=np.tile(uv.reshape(-1,4,2),(6,1,1))
    return vertices.astype(np.float32),quads,uv


def service_map(seed=1979,size=1536):
    """Service channels, plates and individual lights on a seamless 192 metre tile."""
    a=(np.arange(size,dtype=np.float32)+.5)*192/size
    x,y=a[None,:],a[:,None]
    rng=np.random.default_rng(seed+509)
    def line(q,w):
        return np.clip(1-np.abs(q)/w,0,1)
    def angle(q):
        return q*(2*np.pi/192)
    u=x+8*np.sin(angle(y))+1.7*np.sin(angle(y)*3)
    v=y+17*np.sin(angle(u)*2+.47)+3.4*np.sin(angle(u)*5)
    i=(np.floor(u/16).astype(np.int32))%12
    j=(np.floor(v/24).astype(np.int32))%8
    blocks=rng.random((8,12,3),dtype=np.float32)[j,i]
    ux,vy=u%16-8,v%24-12
    edge=np.minimum(7.96-np.abs(ux),11.92-np.abs(vy))
    frame=line(edge-1.93,.21)
    duct=line(edge-1.41,.27)*.65+line(edge-1.02,.12)*.48
    grates=line(ux-3.6,1.6)*line(vy,7.6)
    rails=grates*np.where(vy%.88<.48,1.,.08)
    slots=np.minimum(6-np.abs(ux),8-np.abs(vy))
    panel=(slots>0)*blocks[:,:,0]
    dark=line(edge-.18,.24)
    body=.45+.2*panel-.24*dark+.18*frame+.26*duct-.32*rails+.022*rng.normal(size=edge.shape)
    cable=line((v+4)%96-48,.43)+line(u%64-32,.21)
    rivets=np.maximum(line(ux%4-2,.28),line(vy%3-1.5,.21))
    points=line(edge-1.89,.22)*rivets
    white=(.04+.67*blocks[:,:,1]**3)*points
    beacon=line(ux+3,.59)*line(vy+5,.24)*blocks[:,:,0]**2
    warm=blocks[:,:,2]<.56
    result=np.ones((size,size,4),np.float32)
    result[:,:,0]=white*warm+beacon*.77
    result[:,:,1]=white*~warm+cable*rivets*blocks[:,:,2]**3*.38
    result[:,:,2]=body-.31*cable
    return np.clip(result,0,1,out=result)


def night_blocks(seed=1979,size=1024):
    """Aggregated courtyards, roof lights and service roads for a distant observer."""
    rng=np.random.default_rng(seed+717)
    w=(np.arange(size,dtype=np.float32)+.5)/size
    x,y=w[None,:],w[:,None]
    u=(x+.016*np.sin(2*np.pi*(2*y+x))+.004*np.sin(2*np.pi*(7*y-3*x)))*34
    v=(y+.019*np.sin(2*np.pi*(2*x+y))+.003*np.sin(2*np.pi*(9*x+2*y)))*46
    row=np.floor(v)
    u+=.26*np.sin(row*np.pi*8/46)
    cell=rng.random((46,34,4),dtype=np.float32)[row.astype(int)%46,np.floor(u).astype(int)%34]
    a=np.abs(u%1-.5)
    b=np.abs(v%1-.5)
    setback=np.minimum(.436-a,.4-b)
    road=np.maximum(0,1-np.abs(setback+.016)*24)
    ledge=np.maximum(0,1-np.abs(setback-.034)*33)
    upper=np.maximum(0,np.minimum(.21-a,.27-b)*7.)
    seams=(u*9%1<.34)|(v*7%1<.18)
    lamps=np.maximum(0,rng.random(u.shape,dtype=np.float32)-.52)*2
    height=.18+.18*(setback>0)+.17*ledge+.25*upper*cell[:,:,2]+.1*lamps
    result=np.ones((*u.shape,4),np.float32)
    result[:,:,0]=road*(.16+.84*lamps)*(.29+.71*cell[:,:,0])
    result[:,:,1]=ledge*seams*cell[:,:,1]+upper*lamps**5*cell[:,:,3]
    result[:,:,2]=height
    return np.clip(result,0,1,out=result)
