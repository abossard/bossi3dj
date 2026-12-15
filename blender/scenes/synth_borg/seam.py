"""Close the upper streets at the boundary between the historic survey and the sphere."""
from collections import defaultdict
from functools import lru_cache

import numpy as np

from . import globe, relief, terraces
from .fabric import BLOCK, CENTRE, RADIUS, project


def _loop(edges):
    following=defaultdict(list)
    points={}
    for a,b in edges:
        u,v=(tuple(np.round(point,6)) for point in (a,b))
        following[u].append(v)
        points[u]=a
    start=max(following,key=lambda key:key[0])
    path=[start]
    while len(path)<=len(following):
        choices=following[path[-1]]
        if len(choices)!=1:raise ValueError(f"Street boundary branches at {path[-1]}")
        if choices[0]==start:break
        path.append(choices[0])
    else:raise ValueError("Street boundary is open")
    if len(path)!=len(following):raise ValueError("More than one street boundary")
    return np.array([points[k] for k in path])


def _inner():
    exposed=[]
    city=relief.sites()
    grade=relief.corners()
    xmin,ymin=np.min(list(city),axis=0)-1
    xmax,ymax=np.max(list(city),axis=0)+1
    outside=set()
    todo=[(xmin,ymin)]
    while todo:
        i,j=todo.pop()
        if (i,j) in outside or (i,j) in city:continue
        if xmin<=i<=xmax and ymin<=j<=ymax:
            outside.add((i,j))
            todo.extend(((i-1,j),(i+1,j),(i,j-1),(i,j+1)))
    for i,j in city:
        row=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
        for a,b,neighbour in zip(row,row[1:]+row[:1],((i,j-1),(i+1,j),(i,j+1),(i-1,j))):
            if neighbour not in outside:continue
            points=[project(BLOCK*(a[0]+t*(b[0]-a[0])),BLOCK*(a[1]+t*(b[1]-a[1])),
                            grade[a]*(1-t)+grade[b]*t) for t in (0,.25,.5,.75,1)]
            exposed.extend(zip(points,points[1:]))
    return _loop(exposed)


def _outer():
    grid,grade,_,_,local,land=terraces._roof_field(0)
    rim=[]
    for j,i in np.argwhere((np.minimum.reduce((local[:-1,:-1],local[1:,:-1],local[:-1,1:],local[1:,1:]))<0)&
                           (np.maximum.reduce((local[:-1,:-1],local[1:,:-1],local[:-1,1:],local[1:,1:]))>0)):
        ix=(j+globe.CORNERS[:,1],i+globe.CORNERS[:,0])
        for rows in terraces._polygons(grid[ix],grade[ix],land[ix],local[ix]):
            for a,b in zip(rows,rows[1:]+rows[:1]):
                if not (a[2] and b[2]):continue
                u,v=[p*(RADIUS+h)+CENTRE for p,h,_,_ in (b,a)]
                if len(rows)==4:rim.append((u,v))
                else:rim.extend(((u,(u+v)/2),((u+v)/2,v)))
    return _loop(rim)


def _chart(world):
    offset=world-CENTRE
    return offset[...,:2]*(RADIUS/offset[...,2:])

def _triangles(inner,outer):
    """Choose the shortest non-folding connections between the two street boundaries."""
    a,b=_chart(inner),_chart(outer)
    separation=np.linalg.norm(a[:,None]-b,axis=2)
    i,j=np.unravel_index(separation.argmin(),separation.shape)
    n,m=len(a),len(b)
    left=(np.arange(n+1)+i)%n
    right=(np.arange(m+1)+j)%m
    edge=b[right][None]-a[left][:,None]

    def penalty(span,side):
        area=span[...,0]*side[...,1]-span[...,1]*side[...,0]
        score=np.sum(span*span+side*side+(span-side)**2,axis=-1)
        return np.where(area>1e-5,score/np.maximum(area,1e-5),np.inf)

    horizontal=penalty(edge[:-1],np.diff(a[left],axis=0)[:,None])
    vertical=penalty(edge[:,:-1],np.diff(b[right],axis=0)[None])
    best=np.full((n+1,m+1),np.inf)
    from_inner=np.zeros_like(best,dtype=bool)
    best[0,0]=0
    for k in range(1,n+m+1):
        x=np.arange(max(0,k-m),min(k,n)+1)
        y=k-x
        h=np.where(x>0,best[x-1,y]+horizontal[x-1,y],np.inf)
        v=np.where(y>0,best[x,y-1]+vertical[x,y-1],np.inf)
        best[x,y]=np.minimum(h,v)
        from_inner[x,y]=h<v
    if not np.isfinite(best[-1,-1]):
        reachable=np.argwhere(np.isfinite(best))
        u,v=reachable[reachable.sum(1).argmax()]
        raise ValueError(f"No continuous join beyond {left[u]}, {right[v]}")
    triangles=[]
    u,v=n,m
    while u+v:
        if from_inner[u,v]:
            triangles.append((left[u-1],right[v]+n,left[u]))
            u-=1
        else:
            triangles.append((left[u],right[v-1]+n,right[v]+n))
            v-=1
    return np.array(triangles,dtype=np.int32)

@lru_cache(maxsize=1)
def shores():
    inner,outer=_inner(),_outer()
    return np.vstack((inner,outer)),_triangles(inner,outer),len(inner)


def _plots(seed):
    world,faces,n=shores()
    chart=_chart(world)
    triangles=chart[faces]
    a,b,c=triangles.transpose(1,0,2)
    area=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    rng=np.random.default_rng(seed+61521)
    indices=rng.choice(len(area),8000,p=area/area.sum())
    uv=rng.dirichlet(np.ones(3),len(indices))
    samples=np.einsum("nki,nk->ni",triangles[indices],uv)
    next_vertex=np.r_[np.roll(np.arange(n),-1),np.roll(np.arange(n,len(chart)),-1)]
    edges=chart[next_vertex]-chart
    span=np.sum(edges*edges,axis=1)
    radius=rng.uniform(43,133,len(samples))
    for group in np.array_split(np.arange(len(samples)),40):
        delta=samples[group,None]-chart[None]
        t=np.clip((edges[None]*delta).sum(2)/span,0.,1.)
        edge_error=np.linalg.norm(delta-edges[None]*t[...,None],axis=2)
        radius[group]=np.minimum(radius[group],edge_error.min(1)-8)
    chosen=[]
    for i in np.argsort(-radius):
        if radius[i]<20:break
        if chosen:
            delta=samples[chosen]-samples[i]
            space=np.sqrt(np.sum(delta*delta,axis=1))-radius[chosen]-2.
            radius[i]=min(space.min(),radius[i])
            if radius[i]<20:continue
        chosen.append(i)
    return samples[chosen],radius[chosen]


def _floor(points):
    world,faces,_=shores()
    tri=world[faces]-CENTRE
    a,b,c=_chart(world)[faces].transpose(1,0,2)
    h=np.empty(len(points))
    ab,ac=b-a,c-a
    area=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
    for group in np.array_split(np.arange(len(points)),max(1,len(points)//100)):
        dx,dy=np.moveaxis(points[group,None]-a,-1,0)
        u=(dx*ac[:,1]-dy*ac[:,0])/area
        v=(dy*ab[:,0]-dx*ab[:,1])/area
        hit=np.minimum(np.minimum(u,v),1-u-v)
        face=hit.argmax(1)
        if hit.max(1).min() < -1e-5:raise ValueError("Building outside the joined street")
        row=np.arange(len(group))
        p,q=u[row,face],v[row,face]
        h[group]=1./((1-p-q)/tri[face,0,2]+p/tri[face,1,2]+q/tri[face,2,2])
    return h/RADIUS*np.sqrt(np.sum(points**2,axis=1)+RADIUS**2)-RADIUS


def _aprons(centres,radius,axis):
    """Extend each plinth to the weighted bisectors of nearby plots and to the street boundary."""
    world,_,n=shores()
    edge=_chart(world)
    step=edge[np.r_[np.roll(np.arange(n),-1),np.roll(np.arange(n,len(world)),-1)]]-edge
    norm=np.sum(step*step,axis=1)
    angle=np.arange(12)*np.pi/6+np.pi/12
    rays=np.column_stack((np.cos(angle),np.sin(angle)))
    lots=[]
    for i,origin in enumerate(centres):
        delta=centres-origin
        distance=np.linalg.norm(delta,axis=1)
        limit=np.maximum(.5*(distance**2+radius[i]**2-radius**2)-2.3*distance,0.)
        t=np.clip(np.sum(step*(origin-edge),axis=1)/norm,0.,1.)
        margin=edge+step*t[:,None]-origin
        squared=np.sum(margin**2,axis=1)
        planes=np.vstack((delta,margin))
        offset=np.r_[limit,squared-3.5*np.sqrt(squared)]
        projection=(rays@axis[i])@planes.T
        scales=np.full_like(projection,np.inf)
        np.divide(offset,projection,out=scales,where=projection>1e-6)
        length=np.minimum(radius[i]+30,scales.min(1))
        lots.append(rays*length[:,None])
    return np.stack(lots)


def build(seed):
    from .architecture import Batch
    from .roofline import build as compound
    from .section import Volume
    from .strata import history

    world,faces,n=shores()
    count=len(world)
    normals=globe._unit(world-CENTRE)
    depth=np.minimum(178.,np.linalg.norm(world-CENTRE,axis=1)-RADIUS-1590)
    bottom=world-normals*depth[:,None]
    boundary=[]
    for start,end,reverse in ((0,n,True),(n,count,False)):
        for i in range(start,end):
            j=start if i+1==end else i+1
            ring=(i,i+count,j+count,j)
            boundary.append(ring[::-1] if reverse else ring)
    band=Batch()
    band.mesh(np.vstack((world,bottom)),[*(map(tuple,faces)),*map(tuple,faces[:,::-1]+count),*boundary],
              ["deck"]*len(faces)+["iron"]*len(faces)+["industrial"]*len(boundary))
    band.districts={}
    points,radius=_plots(seed)
    normal=globe._unit(np.column_stack((points,np.full(len(points),RADIUS))))
    _,uses,age=history(normal)
    theta=np.arctan2(points[:,1],points[:,0])+.72*np.sin(points[:,0]/270+points[:,1]/417)
    along=np.column_stack((np.cos(theta),np.sin(theta)))
    across=np.column_stack((-along[:,1],along[:,0]))
    axis=np.stack((along,across),axis=1)
    aprons=_aprons(points,radius,axis)
    thresholds=_floor((points[:,None,:]+aprons@axis).reshape(-1,2)).reshape(len(points),-1)
    offsets=np.array([(x,y) for x in (-1.,0.,1.) for y in (-1.,0.,1.)])
    support=points[:,None,:]+radius[:,None,None]*.68*(offsets@axis)
    elevation=_floor(support.reshape(-1,2)).reshape(-1,len(offsets))
    for i,(centre,size,use,level) in enumerate(zip(points,radius,uses,elevation)):
        batch=Batch()
        top=max(level)+2.1
        base=min(min(level),min(thresholds[i]))-8.
        batch.box("industrial",0,0,base,170,170,top-base,cut=.21,roof="deck")
        shoulder=max(min(top-1.3,np.median(thresholds[i])+8),base+4.)
        batch.prism("tower",aprons[i]*125/size,base,shoulder-base,.995,roof="panel")
        batch.prism("metal",aprons[i]*124/size,shoulder-.42,1.19,roof="deck")
        lot=Volume(f"customs:{i}",0,0,top,157,157,top+(77+age[i]*112)*size/100)
        compound(batch,lot,int(use),seed+i,0 if size<56 else 1)
        for j in range(1+i%3):
            dx,dy=((1,0),(0,-1),(-1,0),(0,1))[(j+i)%4]
            shift=(age[i]-.5)*26
            x,y=dx*93+dy*shift,dy*93-dx*shift
            length=49.+19*((i+3*j)%3)
            height=top+(lot.top-top)*(.18+.21*((i+j)%3))
            batch.box("tower" if use else "industrial",x,y,base,30 if dx else length,
                      length if dx else 30,height-base,cut=.61,taper=.78,roof="panel")
            batch.box("hull",x,y,height-1.8,24 if dx else length*.79,
                      length*.79 if dx else 24,3.36,cut=.57,roof="roof")
            batch.box(("amber","service","cyan")[use],x+dx*11.65,y+dy*11.65,height,
                      1.8 if dx else length*.44,length*.44 if dx else 1.8,.58)
        p=np.asarray(batch.v)
        local=centre+(p[:,:2]@axis[i])*size/125.
        directions=globe._unit(np.column_stack((local,np.full(len(local),RADIUS))))
        band.districts[lot.id]=(len(band.v),len(band.v)+len(p))
        band.mesh(directions*(RADIUS+p[:,2,None])+CENTRE,batch.f,batch.m)
    return band
