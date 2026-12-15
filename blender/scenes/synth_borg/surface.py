"""Material data for the unlit shell, windows and sky."""
import numpy as np


SHELL = {
    "black":      ((.014,.017,.021),.06,.57),
    "hull":       ((.048,.083,.116),.52,.32),
    "metal":      ((.337,.368,.388),.94,.27),
    "edge":       ((.365,.423,.462),.96,.24),
    "glass":      ((.008,.029,.046),.28,.125),
    "cloth":      ((.021,.045,.066),.015,.76),
    "umber":      ((.182,.072,.026),.04,.69),
    "panel":      ((.124,.169,.192),.76,.38),
    "roof":       ((.089,.111,.126),.69,.46),
    "brass":      ((.57,.292,.092),.93,.29),
    "ivory":      ((.402,.377,.314),.22,.41),
    "iron":       ((.122,.141,.162),.81,.43),
    "industrial": ((.074,.088,.112),.46,.52),
    "tower":      ((.037,.058,.082),.39,.42),
    "pavement":   ((.124,.127,.133),.05,.68),
    "street":     ((.071,.076,.083),.02,.77),
    "express":    ((.047,.055,.061),.074,.61),
    "deck":       ((.166,.189,.203),.7,.39),
}


WINDOW_SIZE=(64*2.68,64*3.58,1.)


def windows(seed=1979):
    """One mask cuts each opening and locates the glass, seals, sill and light."""
    rng=np.random.default_rng(seed)
    rows=cols=64
    unit=32
    coord=np.arange(unit*cols,dtype=np.int16)
    i,j=coord[None,:]//unit,coord[:,None]//unit
    u,v=coord[None,:]%unit,coord[:,None]%unit
    def random(w,h):
        return rng.random((rows//h,cols//w),dtype=np.float32)[j//h,i//w]
    sheet=np.ones((unit*rows,unit*cols,4),np.float32)
    wall=random(8,8)
    frame=random(4,4)
    pier=random(1,16)<.12
    top=np.where(frame<.21,19,26)
    bottom=np.where(frame>.71,11,6)
    side=np.where(random(2,8)>.48,5,8)
    border=np.minimum(np.minimum(u-side,31-side-u),np.minimum(v-bottom,top-v))
    inside=(border>=0)&~pier
    mullion=inside&(u==16)&(frame>.38)
    glass=inside&~mullion
    recess=(border==-1)&~pier
    rim=(border==-2)&~pier
    sill=(v==bottom-3)&(border>=-3)&~pier
    panels=(u==0)|(v==0)|((u==2)&(i%3==0))
    slats=(u>=8)&(u<24)&(v>5)&(v<25)&pier
    face=.60+.028*random(1,1)+.03*wall-.12*panels
    face=np.where(rim,.81,face)
    face=np.where(recess,.32,face)
    face=np.where(sill,.97,face)
    face=np.where(slats,np.where(v%3==0,.74,.21),face)
    face=np.where(inside,np.where(mullion,.69,.057),face)
    sheet[:,:,2]=face
    use=(.68*random(2,1)+.32*random(1,1))<(.115+.31*wall)
    lit=glass&use
    shade=(v>top-3)&(random(1,1)<.48)
    light=lit*(.22+.81*random(1,1)**2)*np.where(shade,.24,1)*np.where(border==0,.48,1)
    warm=(random(4,4)<.34)|(random(1,1)<.17)
    sheet[:,:,0]=light*warm
    sheet[:,:,1]=light*~warm
    return np.minimum(sheet,1.,out=sheet)


def lens(size=512):
    """Common sealed rim, inset diffuser and fluted glass for a luminous face."""
    q=(np.arange(size,dtype=np.float32)+.5)/size
    x,y=q[None,:],q[:,None]
    dx,dy=np.abs(x-.5)-.403,np.abs(y-.5)-.403
    edge=.055-(np.hypot(np.maximum(dx,0),np.maximum(dy,0))+np.minimum(0,np.maximum(dx,dy)))
    pane=np.clip(1+edge*105,0,1)
    gasket=np.clip(1-np.abs(edge+.017)*83,0,1)
    lip=np.clip(1-np.abs(edge+.032)*95,0,1)
    ridge=(.5+.5*np.cos(2*np.pi*x*29))**2
    cell=(.5+.5*np.cos(2*np.pi*y*13))**3
    profile=np.clip(edge*12,0,1)
    bowl=np.exp(-((y-.52)**2/.046+(x-.5)**2/.36))
    core=(.28+.64*bowl)*(.67+.32*ridge+.17*cell)
    energy=pane*core*(.55+.45*profile)
    relief=.48+.41*lip-.24*gasket+pane*(-.32+.16*profile+.043*ridge+.024*cell+.13*bowl)
    return np.stack((energy,pane,relief,np.ones_like(pane)),axis=-1).astype(np.float32)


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
    stones=grain(91)*.62+grain(175)*.38
    ridges=grain(25,127)*.76+grain(46,313)*.24
    patch=np.clip(.58+grain(4,9)*3,0,1)
    rough=stones*.59+ridges*.41
    relief=.48+.24*coarse+.31*grit+.18*chips-.22*salt-.42*cracks+.38*rough
    yield "Paving",pack(.43+.49*coarse+.34*grit+.23*chips-.23*salt-.38*cracks+.49*rough+.16*(patch-.5),
                         .56+.41*coarse-.32*chips+.26*fine+.27*salt+.37*stones,relief)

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


def rooms(seed=1979,size=256):
    """Eight interiors. The rows contain the far wall, side wall, floor and ceiling."""
    rng=np.random.default_rng(seed+107)
    u=(np.arange(size,dtype=np.float32)+.5)/size
    x,y=u[None,:],u[:,None]
    atlas=np.ones((4*size,8*size,4),np.float32)
    for style in range(8):
        for face in range(4):
            def rect(left,bottom,right,top,light,shadow=False):
                if shadow:
                    edge=np.maximum(np.maximum(left-.027-x,x-right+.027),np.maximum(bottom-.042-y,y-top+.042))
                    panel[:]*=.34+.66*np.clip(14*edge+.4,0,1)
                panel[round(bottom*size):round(top*size),round(left*size):round(right*size)]=light
            source=.22+.52*rng.random()
            pool=np.exp(-((x-source)**2/.09+(y-.81)**2/.29))
            panel=.14+.98*pool+.29*y
            if face<2:
                layout=(style+3*face)%8
                panel*=np.where(x*6%1<.014,.52,1)
                rect(.005,.012,.996,.055,.09)
                rect(.01,.92,.99,.94,.09)
                if layout in (0,2,5):
                    left=.06 if layout!=2 else .61
                    rect(left,.044,left+.278,.78,.083,True)
                    rect(left+.018,.06,left+.261,.758,.33)
                    rect(left+.024,.48,left+.252,.738,.12)
                    rect(left+.03,.73,left+.23,.743,1.84)
                    rect(left+.22,.32,left+.246,.336,.88)
                if layout in (0,1,6):
                    shelf=.43 if layout==0 else .07 if layout==1 else .22
                    rect(shelf,.087,shelf+.512,.706,.064,True)
                    for i in range(4):
                        base=.098+i*.147
                        rect(shelf,base,shelf+.516,base+.022,.39)
                        for j in range(9):
                            p=shelf+.025+j*.052
                            if rng.random()<.16:continue
                            width=rng.uniform(.016,.047)
                            rect(p,base+.022,p+width,base+rng.uniform(.057,.141),rng.uniform(.12,.65))
                    rect(shelf-.01,.681,shelf+.51,.696,.9)
                if layout in (2,4,7):
                    left=.1 if layout!=7 else .37
                    rect(left,.44,left+.45,.76,.084,True)
                    rect(left+.012,.455,left+.438,.739,1.22 if layout==4 else .59)
                    for i in range(9):
                        px=left+.043*i+.03
                        rect(px,.46,px+.039,rng.uniform(.48,.66),.18)
                if layout in (3,5):
                    for i in range(4 if layout==3 else 2):
                        a=.073+i*.218 if layout==3 else .45+i*.2
                        rect(a,.08,a+.194,.86,.042,True)
                        for shelf in range(11):
                            h=.12+shelf*.062
                            rect(a+.012,h,a+.169,h+.045,.176)
                            rect(a+.03,h+.031,a+.14,h+.042,.077)
                            for j in range(4):
                                p=a+.024+.02*j
                                rect(p,h+.012,p+.011,h+.021,.25+1.7*rng.random())
                if layout in (1,4,6,7):
                    a=.21 if layout in (4,6) else .42
                    b=a+.53
                    rect(a,.271,b,.314,.134,True)
                    rect(a,.304,b,.314,.96)
                    for p in (a+.035,b-.068):rect(p,.01,p+.025,.272,.076,True)
                    if layout in (1,6):
                        rect(a+.044,.308,a+.131,.355,.079)
                        rect(a+.09,.35,a+.101,.545,.086)
                        rect(a+.056,.535,a+.21,.554,.066,True)
                        rect(a+.062,.521,a+.2,.535,2.13)
                        panel+=.97*np.exp(-(((x-a-.125)/.086)**2+((y-.324)/.041)**2))
                    if layout in (4,7):
                        rect(b-.13,.306,b-.104,.485,.077)
                        rect(b-.225,.389,b-.04,.54,.061,True)
                        rect(b-.215,.402,b-.051,.526,1.41)
                        for i in range(6):
                            h=.412+.017*i
                            rect(b-.202,h,b-rng.uniform(.058,.185),h+.005,.67)
                if layout==7:
                    for i in range(8):
                        h=.86-i*.028
                        rect(.012,h,.988,h+.018,.128+.021*i)
                rect(source-.119,.881,source+.119,.898,1.64)
            elif face==2:
                panel=(.062+.22*pool)*np.where(x*9%1<.032,.43,1)
                rect(.13,.19,.83,.75,.092)
            else:
                panel*=.65
                rect(.06,.12,.94,.154,.098)
                rect(.15,.42,.85,.62,.17)
                rect(.19,.45,.81,.59,2.19)
                rect(.22,.46,.78,.58,3.56)
            vignette=np.minimum(1,np.minimum(x,1-x)*5+.19)*np.minimum(1,np.minimum(y,1-y)*6+.26)
            panel*=vignette*(.93+.14*rng.random((size,size),dtype=np.float32))
            tint=(1,.88,.72) if style%3==0 else (.79,.91,1) if style%3==1 else (1,.99,.96)
            tile=atlas[face*size:(face+1)*size,style*size:(style+1)*size,:3]
            tile[:]=np.minimum(1,panel[:,:,None]*np.array(tint)*.5)
    return atlas
