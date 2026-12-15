"""EEVEE night surfaces, orbital emission and light transport."""
import bpy
import numpy as np

from .atlas import guide_distance
from .substrate import service_map
from .surface import windows,cloud,finishes,SHELL,WINDOW_SIZE,lens,rooms
from .fabric import WORLD,RADIUS
from .layout import survey
from .strata import surface

LAMP = {"route":(.073,1.62,3.7),"amber":(4.3,.71,.084),"cyan":(.05,2.1,4.7),
        "magenta":(3.23,.038,.72),"blue":(.12,.44,3.6),"white":(2.2,2.58,2.87),
        "tail":(6.7,.039,.016),"service":(.59,1.04,1.61),"headlamp":(4.8,6.6,8.3),
        "bay":(1.84,.57,.09),"cabin":(2.32,.62,.082),"swarm":(.095,4.18,2.3),
        "gold":(6.28,1.82,.054),"spark":(6.3,2.1,.28),"transfer":(.05,2.1,4.7)}

def image(key,values,dynamic=False):
    h,w=values.shape[:2]
    im=bpy.data.images.new("Borg."+key,width=w,height=h,alpha=True,float_buffer=dynamic)
    im.colorspace_settings.name="Non-Color"
    im.alpha_mode="CHANNEL_PACKED"
    im.pixels.foreach_set(np.ascontiguousarray(values,dtype=np.float32).reshape(-1))
    im.update()
    if not dynamic:
        im.pack()
    return im


def roof_field(width=1024):
    lat=((np.arange(width//2)+.5)*2/width-.5)*np.pi
    lon=((np.arange(width)+.5)/width-.5)*2*np.pi
    co=np.cos(lat[:,None])
    directions=np.stack((co*np.sin(lon),np.broadcast_to(np.sin(lat[:,None]),(width//2,width)),co*np.cos(lon)),axis=-1)
    grade,cut,peak=surface(directions)
    return np.stack((grade/3200,np.clip(cut+.22,0,1),peak,np.ones_like(peak)),axis=-1)


def data_textures(raw):
    raw=raw.copy()
    raw[:,:,0]=np.sqrt(raw[:,:,0]/10)
    raw[:,:,1]=np.sqrt(raw[:,:,1]/4)
    field=np.zeros((18,18,4),np.float32)
    field[:,:,3]=1
    xy=np.linspace(-3400,3400,768,dtype=np.float32)
    x,y=survey(*np.meshgrid(xy,xy))
    chart=np.ones((768,768,4),np.float32)
    chart[:,:,0]=np.clip((x/240+8.5)/18,.03,.916)
    chart[:,:,1]=np.clip((y/240+8.5)/18,.03,.916)
    chart[:,:,2]=.5+.27*np.sin(x*.006+y*.002)+.19*np.sin(y*.012-x*.004)
    orbital=bpy.data.images.new("Borg.Beacons",width=2048,height=1024,alpha=True)
    orbital.colorspace_settings.name="Non-Color"
    textures={"beacons":orbital,"relief":image("Relief",roof_field()),"network":image("Network",raw),"windows":image("Windows",windows()),
              "survey":image("Survey",chart),"noise":image("Cloud",cloud()),"field":image("Field",field,True),
              "service":image("District",service_map(WORLD)),
              "lens":image("Lens",lens()),"rooms":image("Rooms",rooms(WORLD)),"guide":image("Guide",guide_distance())}
    del raw
    for key,data in finishes(WORLD):
        textures[key.lower()]=image(key,data)
    return textures


class Graph:
    def __init__(self,owner,images):
        self.tree=owner.node_tree
        self.tree.nodes.clear()
        self.images=images
        self.bands={}

    def node(self,name,**attrs):
        n=self.tree.nodes.new("ShaderNode"+name)
        for k,v in attrs.items():setattr(n,k,v)
        i=len(self.tree.nodes)-1
        n.location=(220*(i//9),-290*(i%9))
        return n

    def put(self,s,v):
        if hasattr(v,"is_output"):
            self.tree.links.new(v,s)
        elif isinstance(v,tuple) and len(v)==3 and s.type=="RGBA":
            s.default_value=(*v,1)
        else:s.default_value=v

    def op(self,code,*args):
        n=self.node("Math",operation=code)
        for s,v in zip(n.inputs,args):self.put(s,v)
        return n.outputs[0]

    def add(self,*values):
        a=values[0]
        for b in values[1:]:a=self.op("ADD",a,b)
        return a

    def mul(self,*values):
        a=values[0]
        for b in values[1:]:a=self.op("MULTIPLY",a,b)
        return a

    def div(self,a,b):
        return self.op("DIVIDE",a,b)

    def sat(self,f):
        return self.op("MINIMUM",1,self.op("MAXIMUM",f,0))

    def power(self,x,k):
        return self.op("POWER",self.op("MAXIMUM",0,x),k)

    def split(self,v):
        n=self.node("SeparateXYZ")
        self.put(n.inputs[0],v)
        return tuple(n.outputs)

    def xyz(self,x,y,z=0):
        n=self.node("CombineXYZ")
        for s,v in zip(n.inputs,(x,y,z)):self.put(s,v)
        return n.outputs[0]

    def vec(self,code,a,b):
        n=self.node("VectorMath",operation=code)
        self.put(n.inputs[0],a)
        self.put(n.inputs[3 if code=="SCALE" else 1],b)
        return n.outputs[1 if code in ("DOT_PRODUCT","DISTANCE") else 0]

    def scale(self,v,*k):
        return self.vec("SCALE",v,self.mul(*k))

    def sum(self,*v):
        out=v[0]
        for w in v[1:]:out=self.vec("ADD",out,w)
        return out

    def mix(self,a,b,k):
        n=self.node("MixRGB")
        for s,v in zip(n.inputs,(k,a,b)):self.put(s,v)
        return n.outputs[0]

    def tex(self,key,pos,mode="Linear"):
        n=self.node("TexImage",image=self.images[key],interpolation=mode)
        if key=="guide":n.extension="EXTEND"
        self.put(n.inputs[0],pos)
        return n.outputs[0]

    def bump(self,height,depth,strength,normal):
        node=self.node("Bump")
        for name,value in (("Height",height),("Distance",depth),("Strength",strength),("Normal",normal)):
            self.put(node.inputs[name],value)
        return node.outputs["Normal"]

    def band(self,i):
        if i not in self.bands:
            self.bands[i]=self.split(self.tex("field",self.xyz((i+.5)/18,17.5/18),"Closest"))
        return self.bands[i]

    def eye(self):
        if not hasattr(self,"observer"):
            origin=self.node("VectorTransform",vector_type="POINT",convert_from="CAMERA",convert_to="WORLD")
            self.put(origin.inputs["Vector"],(0,0,0))
            vector=self.vec("ADD",origin.outputs[0],(0,0,RADIUS))
            up=self.vec("NORMALIZE",vector,(0,0,0))
            height=self.add(self.vec("DOT_PRODUCT",vector,up),-RADIUS)
            self.observer=(up,height)
        return self.observer

    def skin(self,name,point,span):
        tex=self.node("TexImage",image=self.images[name],projection="BOX",projection_blend=.24)
        self.put(tex.inputs[0],self.scale(point,1/span))
        return self.split(tex.outputs[0])

    def field(self,pos):
        x,y,z=self.split(pos)
        scale=self.div(RADIUS/6800,self.op("MAXIMUM",11000,self.add(z,RADIUS)))
        a,b,self.district=self.split(self.tex("survey",self.xyz(self.add(.5,self.mul(x,scale)),
                                  self.add(.5,self.mul(y,scale)))))
        return self.split(self.tex("field",self.xyz(a,b)))

    def glow(self,rgb,opacity=None):
        out=self.node("OutputMaterial")
        color=self.node("Emission")
        self.put(color.inputs[0],rgb)
        result=color.outputs[0]
        if opacity is not None:
            transparent=self.node("BsdfTransparent")
            mix=self.node("MixShader")
            for s,v in zip(mix.inputs,(opacity,transparent.outputs[0],result)):self.put(s,v)
            result=mix.outputs[0]
        self.put(out.inputs[0],result)

    def longitude(self,direction):
        x,y,z=self.split(self.vec("NORMALIZE",direction,(0.,0.,0.)))
        u=self.add(.5,self.mul(1/(2*np.pi),self.op("ARCTAN2",x,z)))
        v=self.add(.5,self.mul(1/np.pi,self.op("ARCSINE",y)))
        return self.xyz(u,self.op("MINIMUM",.999,self.op("MAXIMUM",.001,v)))

    def atmosphere(self,color,pos):
        dist=self.node("CameraData").outputs["View Distance"]
        air,amount,space=self.band(1)
        z=self.add(self.vec("DISTANCE",pos,(0,0,-RADIUS)),-RADIUS)
        bank=self.add(.39,self.mul(.61,self.sat(self.add(1,self.mul(-.0019,z)))))
        f=self.mul(self.op("MAXIMUM",0,self.add(dist,-46)),bank,self.add(.00019,self.mul(.00134,air)),self.add(1,self.mul(-1,space)))
        mist=self.sat(self.add(1,self.mul(-1,self.op("EXPONENT",self.mul(-1,f)))))
        view=self.node("NewGeometry").outputs["Incoming"]
        dx,dy,_=self.split(view)
        up,_=self.eye()
        dz=self.vec("DOT_PRODUCT",up,view)
        across=self.power(self.add(1,self.mul(-1,self.op("ABSOLUTE",dz))),2)
        light=self.sat(self.add(.43,self.mul(dx,-.56),self.mul(dy,.14)))
        tint=self.mix((.026,.095,.204),(.462,.104,.017),amount)
        mist=self.mul(mist,.95,self.add(.14,self.mul(across,.86)))
        return self.mix(color,self.scale(tint,self.add(.28,self.mul(.95,light))),mist)

    def district_light(self,color,pos,normal):
        radial=self.vec("NORMALIZE",self.vec("ADD",pos,(0,0,RADIUS)),(0.,0.,0.))
        uv=self.longitude(radial)
        beacons=self.tex("beacons",uv)
        _,streets,age=self.split(self.tex("relief",uv))
        _,alt=self.eye()
        reach=self.sat(self.mul(.000128,self.add(alt,-3280)))
        far=self.mul(reach,reach,self.add(3,self.mul(-2,reach)))
        outer=self.sat(self.mul(62.,self.add(.979,self.mul(-1,self.split(radial)[2]))))
        roof=self.sat(self.vec("DOT_PRODUCT",normal,radial))
        side=self.sat(self.add(.48,self.mul(.68,self.vec("DOT_PRODUCT",normal,(-.52,-.11,.85)))))
        grain=self.split(self.tex("noise",self.scale(uv,77.)))[1]
        shade=self.mul(outer,self.add(.24,self.mul(.72,side)),self.add(.41,self.mul(.72,age)),
                       self.add(.41,self.mul(.49,grain),self.mul(.48,streets)))
        fill=self.mix((.004,.012,.026),(.023,.008,.004),self.sat(self.mul(.62,age,grain)))
        indirect=self.scale(self.sum(fill,self.scale(beacons,.048)),shade)
        tint=self.node("HueSaturation")
        hue,charge,_=self.band(4)
        self.put(tint.inputs["Color"],beacons)
        self.put(tint.inputs["Hue"],self.op("FRACT",self.add(.5,hue)))
        self.put(tint.inputs["Saturation"],1.07)
        power=self.add(1.32,self.mul(2.41,age),self.mul(1.1,charge))
        duty=self.add(.078,self.mul(.922,roof))
        return self.sum(color,indirect,self.scale(tint.outputs["Color"],duty,far,power,self.band(3)[1]))


def interior(g,uv,view,normal,radial):
    u,v,_=g.split(uv)
    x,y=g.mul(u,64/WINDOW_SIZE[0]),g.mul(v,64/WINDOW_SIZE[1])
    qx,qy=g.op("FRACT",x),g.op("FRACT",y)
    salt=g.add(g.mul(29.71,g.op("FLOOR",x)),g.mul(55.17,g.op("FLOOR",y)))
    variation=g.op("FRACT",g.mul(319.77,g.op("SINE",salt)))
    style=g.op("FLOOR",g.mul(8,variation))
    depth=g.add(2.1,g.mul(3.82,variation))
    tangent=g.node("Tangent",direction_type="UV_MAP",uv_map="Metres").outputs[0]
    dx=g.mul(-64/WINDOW_SIZE[0],g.vec("DOT_PRODUCT",view,tangent))
    dy=g.mul(-64/WINDOW_SIZE[1],g.vec("DOT_PRODUCT",view,radial))
    dz=g.div(g.op("ABSOLUTE",g.vec("DOT_PRODUCT",normal,view)),depth)
    def exit_time(q,d):
        distance=g.add(g.op("GREATER_THAN",d,0),g.mul(-1,q))
        return g.div(g.op("ABSOLUTE",distance),g.op("MAXIMUM",.00001,g.op("ABSOLUTE",d)))
    tx,ty,tz=exit_time(qx,dx),exit_time(qy,dy),g.div(1,g.op("MAXIMUM",.00001,dz))
    t=g.op("MINIMUM",g.op("MINIMUM",tx,ty),tz)
    side=g.op("LESS_THAN",tx,g.op("MINIMUM",ty,tz))
    level=g.op("LESS_THAN",ty,g.op("MINIMUM",tx,tz))
    face=g.add(side,g.mul(level,g.add(2,g.op("GREATER_THAN",dy,0))))
    z=g.mul(t,dz)
    s=g.add(g.mul(side,z),g.mul(g.add(1,g.mul(-1,side)),g.add(qx,g.mul(t,dx))))
    h=g.add(g.mul(level,z),g.mul(g.add(1,g.mul(-1,level)),g.add(qy,g.mul(t,dy))))
    coords=g.xyz(g.mul(.125,g.add(style,.018,g.mul(.964,s))),g.mul(.25,g.add(face,.018,g.mul(.964,h))))
    room=g.tex("rooms",coords)
    close=g.sat(g.add(1.67,g.mul(-.0064,g.node("CameraData").outputs["View Distance"])))
    return g.mix((1.,1.,1.),g.scale(room,2.78),close)


def fixture(g,key,emission,normal,rain):
    uv=g.node("UVMap",uv_map="Lens").outputs[0]
    light,glass,height=g.split(g.tex("lens",uv))
    lens=g.bump(height,.012 if key in ("headlamp","tail","service") else .032,.92,normal)
    frame=g.mix((.147,.157,.19),(.009,.022,.036),glass)
    rough=g.add(.37,g.mul(-.21,glass),g.mul(-.064,rain))
    shader=g.node("BsdfPrincipled")
    shader.label="Sealed "+key
    for socket,value in (("Base Color",frame),("Metallic",g.add(.87,g.mul(-.74,glass))),
                         ("Roughness",rough),("Normal",lens),("Coat Weight",glass),("Coat Normal",lens),
                         ("Coat Roughness",.115),("Emission Color",emission),("Emission Strength",light)):
        g.put(shader.inputs[socket],value)
    g.put(g.node("OutputMaterial").inputs["Surface"],shader.outputs[0])


def finish(g,key,normal,emission,rain,time,space,brightness,facade):
    albedo,metal,rough=SHELL[key]
    road=key in ("street","pavement","express")
    plates=key in ("deck","panel","industrial","roof","tower")
    glass=key=="glass"
    scale=1/6.7 if road else 1/4.8 if plates else 1/2.4
    uv=g.node("TexCoord").outputs["UV"]
    grain,abrasion,height=g.split(g.tex("paving" if road else "plates" if plates else "alloy",g.scale(uv,scale)))
    stain,low,streak=g.split(g.tex("noise",g.vec("MULTIPLY",uv,(.019,.011,1) if road else (.051,.024,1))))
    point=g.node("NewGeometry").outputs["Position"]
    radial=g.vec("NORMALIZE",g.vec("ADD",point,(0,0,RADIUS)),(0,0,0))
    up=g.sat(g.vec("DOT_PRODUCT",normal,radial))
    waterline=g.add(.154,g.mul(.26,rain),g.mul(-.54,low),g.mul(-.22,height),g.mul(.086,stain))
    if key=="street":
        x,y,_=g.split(uv)
        offset=g.op("MINIMUM",g.op("PINGPONG",x,120),g.op("PINGPONG",y,120))
        def depression(mid,falloff):
            delta=g.add(offset,-mid)
            return g.op("EXPONENT",g.mul(-falloff,delta,delta))
        ruts=g.add(depression(6.47,1.03),depression(9.53,1.03))
        waterline=g.add(waterline,g.mul(.11,ruts),g.mul(.144,depression(27.3,.38)))
    pool=g.mul(g.sat(g.add(.61,g.mul(9.2,waterline))),g.power(up,6),g.sat(g.mul(3.6,rain)))
    if road:
        islands=g.sat(g.add(g.mul(4.1,grain),g.mul(2.8,height),-3.3))
        pool=g.mul(pool,g.add(1.,g.mul(-.94,islands)))
    moisture=g.add(.15,g.mul(.23,up),g.mul(.46,streak))
    damp=g.sat(g.add(g.mul(rain,moisture,.54 if road else .9),g.mul(.86,pool)))
    dirt=g.sat(g.add(.92,g.mul(-.81,grain),g.mul(.28,stain),g.mul(-.42,height)))
    pigment=g.scale(albedo,g.add(.48,g.mul(1.09,grain),g.mul(.35,low)))
    if road:
        stone=g.sat(g.add(g.mul(2.58,grain),-.70))
        pigment=g.mix((.018,.025,.034),(.148,.166,.186),stone)
        pigment=g.scale(pigment,g.add(1,g.mul(-.58,damp)))
    elif not glass:
        pigment=g.mix(pigment,(.042,.028,.018),g.mul(dirt,.49))
        if key in ("hull","panel","iron","edge","deck","brass"):
            worn=g.sat(g.add(g.mul(4,grain),-2.55))
            pigment=g.mix(pigment,(.31,.345,.363),g.mul(.82,worn))
            metal=g.add(metal,g.mul(1-metal,worn))
    pigment=g.scale(pigment,g.add(1,g.mul(-.61,space)),brightness)
    dry=g.add(rough,g.mul(.54,g.add(abrasion,-.5)),g.mul(.2,dirt))
    wet=g.add(.067,g.mul(.141,abrasion),g.mul(.081,streak))
    finish_rough=g.sat(g.add(dry,g.mul(damp,g.add(wet,g.mul(-1,dry)))))
    relief=g.add(g.mul(height,.85),g.mul(stain,.15))
    relief_depth=.068 if road else .024 if plates else .00053 if glass else .0038
    relief_mask=g.mul(.72,g.add(1,g.mul(-.86,pool)))
    if key in ("deck","roof","panel"):
        # Inset service panels take their relief from the same plate field as their rivets.
        detail=g.split(g.tex("service",g.scale(uv,1/192)))
        relief=g.add(relief,g.mul(.65,detail[2]))
        pigment=g.scale(pigment,g.add(.41,g.mul(1.05,detail[2])))
        relief_depth=.063
        finish_rough=g.sat(g.add(finish_rough,g.mul(.11,detail[1])))
    if key=="street":
        along=g.op("MAXIMUM",g.op("PINGPONG",x,120),g.op("PINGPONG",y,120))
        joint=g.op("PINGPONG",g.add(along,g.mul(.17,stain),g.mul(.11,offset)),4.93)
        cut=g.sat(g.add(1,g.mul(-18.,joint)))
        wear=g.op("EXPONENT",g.mul(-28.,g.op("ABSOLUTE",g.add(joint,-.094))))
        pigment=g.scale(pigment,g.add(1.,g.mul(-.91,cut),g.mul(.53,wear)))
        relief=g.add(relief,g.mul(-.47,cut),g.mul(.089,wear))
        relief_mask=g.sat(g.add(relief_mask,g.mul(.7,cut)))
        finish_rough=g.sat(g.add(finish_rough,g.mul(.19,cut)))
    if facade is not None:
        relief_mask=g.mul(relief_mask,g.sat(g.add(g.mul(4.8,facade[0]),-1.79)))
    base=g.bump(relief,relief_depth,relief_mask,normal)
    beads,ring,delay=g.split(g.tex("water",g.scale(uv,.31 if road or plates else 1.81)))
    if road or plates:
        age=g.op("FRACT",g.add(g.mul(time,1.24),delay))
        ripple=g.power(g.sat(g.add(1,g.mul(-8.2,g.op("ABSOLUTE",g.add(age,g.mul(-1,ring)))))),2)
        ripple=g.mul(ripple,pool,g.add(1,g.mul(-1,age)))
        cap=g.add(g.mul(.29,beads),ripple)
    else:cap=beads
    if facade is not None:
        depth,vertical=facade
        pane=g.mul(g.sat(g.add(1.44,g.mul(-4.9,depth))),vertical)
        trim=g.mul(g.sat(g.add(g.mul(6.8,depth),-4.66)),vertical)
        pigment=g.mix(pigment,(.158,.188,.207),trim)
        pigment=g.mix(pigment,(.003,.016,.023),pane)
        metal=g.add(metal,g.mul(.36,trim),g.mul(-.18,pane))
        finish_rough=g.add(finish_rough,g.mul(pane,g.add(.112,g.mul(-1,finish_rough))))
        base=g.bump(depth,.218,vertical,base)
        emission=g.sum(emission,g.scale((.0034,.009,.018),pane,g.add(1,g.mul(-1,space))))
    film=g.bump(cap,.0039 if road or plates else .0017,rain,base)
    coat=g.sat(g.add(.64 if glass else .31 if key=="hull" else 0.,damp,g.mul(beads,rain)))
    coat_rough=g.add(.063,g.mul(.118,abrasion),g.mul(.088,dirt),g.mul(-.073,pool))
    if road:
        coat=g.sat(g.add(g.mul(.13,damp),g.mul(.87,pool)))
        coat_rough=g.add(.114,g.mul(.23,abrasion),g.mul(-.102,pool))
    if key in ("roof","deck"):
        altitude=g.add(g.vec("DISTANCE",point,(0.,0.,-RADIUS)),-RADIUS)
        coverage=g.mul(up,g.sat(g.mul(.0024,g.add(altitude,-950.))))
        weather=g.mul(coverage,g.add(.44,g.mul(.41,stain),g.mul(.38,abrasion)))
        finish_rough=g.sat(g.add(finish_rough,g.mul(.18,weather)))
        coat_rough=g.sat(g.add(coat_rough,g.mul(.26,weather)))
        coat=g.mul(coat,g.add(1.,g.mul(-.42,weather)))
        if key=="deck":
            distance=g.node("CameraData").outputs["View Distance"]
            footprint=g.mul(coverage,g.sat(g.mul(.009,g.add(distance,-64.))))
            rough_floor=g.mul(footprint,g.add(.643,g.mul(.15,abrasion)))
            finish_rough=g.op("MAXIMUM",finish_rough,rough_floor)
            coat_rough=g.op("MAXIMUM",coat_rough,rough_floor)
    if glass:
        coat_rough=g.add(.041,g.mul(.054,dirt),g.mul(.069,beads,rain))
        finish_rough=g.add(.103,g.mul(.047,stain))
    if key in ("cloth","umber"):
        coat=g.mul(.12,damp)
        finish_rough=g.add(.69,g.mul(.27,grain),g.mul(-.16,damp))
    shader=g.node("BsdfPrincipled")
    shader.label="Wet "+key
    if key in ("cloth","umber"):g.put(shader.inputs["Sheen Weight"],.36)
    for socket,value in (("Base Color",pigment),("Metallic",metal),("Roughness",finish_rough),("Normal",base),
                         ("IOR",1.52),("Coat Weight",coat),("Coat IOR",1.333),("Coat Normal",film),
                         ("Coat Roughness",coat_rough),("Emission Color",emission),("Emission Strength",1.)):
        g.put(shader.inputs[socket],value)
    return shader.outputs["BSDF"]


def city_ground(g,pos,normal,glow,brightness,rain):
    copper,cyan,relief=g.skin("service",pos,192.)
    plate,rough,seam=g.skin("plates",pos,4.8)
    marks,low,wear=g.skin("noise",pos,65.)
    drops=g.sat(g.add(g.mul(1.62,rain),g.mul(-1.17,low),.21))
    shade=g.add(.27,g.mul(.55,plate),g.mul(.57,relief),g.mul(-.26,drops))
    steel=g.scale((.069,.087,.109),shade,brightness)
    surface=g.bump(relief,.45,.88,normal)
    surface=g.bump(seam,.024,.66,surface)
    diffuse=g.scale((.009,.015,.023),shade,g.add(.43,marks),brightness)
    light=g.sum(g.scale((1.,.29,.063),copper,.98),g.scale((.061,.54,1.),cyan,1.23))
    lights=g.sum(diffuse,g.scale(light,glow,brightness,g.add(.28,g.mul(1.42,wear))))
    shader=g.node("BsdfPrincipled")
    shader.label="Planet service deck"
    for name,value in (("Base Color",steel),("Metallic",.63),("Normal",surface),("Coat Normal",surface),
                       ("Roughness",g.add(.25,g.mul(.55,rough),g.mul(-.19,drops))),("Coat Weight",drops),
                       ("Coat Roughness",.136),("Coat IOR",1.333),("Emission Color",lights),("Emission Strength",1.)):
        g.put(shader.inputs[name],value)
    return shader.outputs[0]


def surface_blend(g,base,upper,weight):
    mix=g.node("MixShader")
    for socket,value in zip(mix.inputs,(weight,base,upper)):g.put(socket,value)
    return mix.outputs[0]


def orbit_light(g,pos,base):
    _,altitude=g.eye()
    height=g.sat(g.mul(1/14200,g.add(altitude,-8310)))
    optical=g.mul(height,height,g.add(3,g.mul(-2,height)))
    far=g.node("Emission")
    normal=g.vec("NORMALIZE",g.vec("ADD",pos,(0.,0.,RADIUS)),(0.,0.,0.))
    street=g.district_light((.004,.009,.018),pos,normal)
    g.put(far.inputs[0],g.scale(street,g.band(0)[2]))
    return surface_blend(g,base,far.outputs[0],optical)


def material(key,images):
    m=bpy.data.materials.new("Borg."+key)
    m.use_nodes=True
    g=Graph(m,images)
    geometry=g.node("NewGeometry")
    pos,normal,view=(geometry.outputs[k] for k in ("Position","Normal","Incoming"))
    level,bass,brightness=g.band(0)
    fog,front,space=g.band(1)
    time,flash,beat=g.band(2)
    homes,glow,rain=g.band(3)
    hue,charge,arrival=g.band(4)
    if key=="mass":
        radial=g.vec("NORMALIZE",g.vec("ADD",pos,(0.,0.,RADIUS)),(0.,0.,0.))
        vertical=g.add(1.,g.mul(-1.,g.sat(g.vec("DOT_PRODUCT",normal,radial))))
        copper,blue,depth=g.skin("windows",pos,204.)
        deck,vents,plate=g.skin("service",pos,277.)
        lit=g.sum(g.scale((.77,.29,.093),copper,vertical,homes),g.scale((.083,.34,.78),blue,vertical))
        roof=g.sum(g.scale((1.,.46,.17),deck,.12),g.scale((.15,.5,.8),vents,.09))
        color=g.scale((.081,.117,.174),plate,g.add(.26,g.mul(.71,depth)))
        day=g.sat(g.vec("DOT_PRODUCT",normal,(-.56,.69,.58)))
        lit=g.sum(lit,roof,g.scale(color,g.add(.18,g.mul(.7,day))))
        lit=g.district_light(lit,pos,normal)
        g.glow(g.scale(g.atmosphere(lit,pos),brightness,glow))
        return m
    if key in ("relay","ember"):
        uv=g.node("TexCoord").outputs["UV"]
        grain=g.split(g.tex("noise",uv))[1]
        r,b,_=g.split(g.tex("network",uv))
        light=g.sat(g.vec("DOT_PRODUCT",normal,(-.17,-.63,.77)))
        rim=g.power(g.sat(g.add(1,g.mul(-1,g.vec("DOT_PRODUCT",normal,view)))),4.5)
        hue=(.091,.227,.493) if key=="relay" else (.64,.188,.053)
        glow=g.scale(hue,g.add(g.mul(rim,.74),g.mul(grain,light,.55)))
        city=g.sum(g.scale((1,.211,.034),r,r,2.5),g.scale((.094,.63,1),b,b,16))
        up,altitude=g.eye()
        elevation=g.sat(g.mul(-1,g.vec("DOT_PRODUCT",up,view)))
        column=g.op("EXPONENT",g.mul(-.00074,g.op("MAXIMUM",0,altitude)))
        mass=g.div(column,g.power(g.add(.036,g.mul(elevation,elevation)),.5))
        clear=g.op("EXPONENT",g.mul(-1,mass,g.add(.68,g.mul(1.14,fog))))
        m.surface_render_method="BLENDED"
        m.use_transparency_overlap=False
        g.glow(g.sum((.004,.008,.017),glow,g.scale(city,clear,clear)),clear)
        return m
    if key=="planet":
        floor=city_ground(g,pos,normal,glow,brightness,rain)
        g.put(g.node("OutputMaterial").inputs["Surface"],orbit_light(g,pos,floor))
        return m

    if key=="limb":
        m.surface_render_method="BLENDED"
        m.use_transparency_overlap=False
        ray=g.vec("CROSS_PRODUCT",g.vec("ADD",pos,(0,0,RADIUS)),view)
        projection=g.vec("CROSS_PRODUCT",view,ray)
        grade,_,dominance=g.split(g.tex("relief",g.longitude(projection)))
        tangent=g.add(g.power(g.vec("DOT_PRODUCT",ray,ray),.5),-RADIUS-1610,g.mul(-970,grade),
                      g.mul(-119,dominance))
        below=g.op("MAXIMUM",g.mul(-1,tangent),0)
        above=g.op("MAXIMUM",tangent,0)
        density=g.op("EXPONENT",g.add(g.mul(-.00098,below),g.mul(-.00232,above)))
        _,alt=g.eye()
        mass=g.mul(g.sat(g.mul(.00032,g.add(alt,-4230))),density)
        sun=g.sat(g.add(.51,g.vec("DOT_PRODUCT",normal,(-.63,-.41,.77))))
        mist=g.mix((.014,.051,.139),(.067,.259,.577),sun)
        drift=g.vec("ADD",pos,g.xyz(g.mul(17.31,time),g.mul(6.4,time)))
        layers=g.skin("noise",drift,26120.)[0]
        cover=g.mul(g.sat(g.mul(.00018,g.add(alt,-5250))),
                    g.sat(g.add(g.mul(3.41,layers),-1.75)),.46)
        cover=g.mul(cover,g.sat(g.mul(.00077,g.add(300.,g.mul(-1,tangent)))))
        haze=g.mul(mass,g.add(.45,g.mul(.38,fog)))
        total=g.sat(g.add(cover,haze))
        cloud=g.scale((.068,.11,.155),g.add(.17,g.mul(.91,sun)))
        path=g.sat(g.mul(8.,g.op("ABSOLUTE",g.vec("DOT_PRODUCT",normal,view))))
        fade=g.mul(path,path,g.add(3,g.mul(-2,path)))
        g.glow(g.mix(mist,cloud,g.div(cover,g.op("MAXIMUM",total,.001))),g.mul(total,fade))
        return m
    if key in ("rain","dust"):
        m.surface_render_method="BLENDED"
        m.use_transparency_overlap=False
        g.glow((.28,.62,.86),g.mul(.26,rain) if key=="rain" else .24)
        return m

    warm,cool,street=g.field(pos)
    power=street if key in ("route","service","amber","magenta","cyan","transfer","blue") else 0.
    facade=None
    if key in LAMP:
        k=g.add(.48,g.mul(.27,charge))
        if key=="route":k=g.add(.118,g.mul(5.1,street),g.mul(.14,charge))
        if key in ("bay","cabin"):k=g.mul(homes,g.add(.52,g.mul(1.35,arrival)))
        if key in ("swarm","gold"):k=g.add(1.31,g.mul(1.6,flash))
        if key=="spark":k=g.add(.33,g.mul(1.24,flash))
        if key in ("blue","cyan","magenta","amber","service"):
            k=g.mul(k,g.add(.56,g.mul(2.61,street)))
        if key in ("headlamp","tail","cyan","amber","cabin"):
            red,green,_=g.split(g.node("ObjectInfo").outputs["Color"])
            feed=green if key in ("tail","cyan","amber") else red
            k=g.mul(k,g.add(1,g.mul(4.9 if feed is green else 2.8,g.sat(g.add(1,g.mul(-1,feed))))))
        color=g.scale(LAMP[key],k,glow)
    else:
        color=(0.,0.,0.)
        if key in ("tower","industrial"):
            uv=g.node("UVMap",uv_map="Metres").outputs[0]
            coord=g.vec("MULTIPLY",uv,tuple(1/s for s in WINDOW_SIZE))
            r,b,depth=g.split(g.tex("windows",coord))
            lamp=g.sum(g.scale((1.59,.52,.131),r,homes,g.add(.48,g.mul(3.95,warm))),
                       g.scale((.186,.544,1.11),b,g.add(.205,g.mul(2.41,cool))))
            radial=g.vec("NORMALIZE",g.vec("ADD",pos,(0,0,RADIUS)),(0,0,0))
            vertical=g.add(1,g.mul(-1,g.op("ABSOLUTE",g.vec("DOT_PRODUCT",normal,radial))))
            facade=(depth,vertical)
            room=interior(g,uv,view,normal,radial)
            lit=g.scale(lamp,glow,1.16 if key=="tower" else .72,vertical)
            color=g.vec("MULTIPLY",lit,room)
    hsv=g.node("HueSaturation")
    g.put(hsv.inputs["Color"],color)
    shift=.34 if key in ("tower","industrial","glass","route","magenta","cyan","service") else .115
    if key in ("tail","headlamp","bay","cabin","white","gold","swarm"):shift=.017
    region=g.add(g.mul(g.district,2),-1)
    band=g.mul(region,shift)
    if key in ("cyan","service","magenta","blue","route"):
        x,y,z=g.split(pos)
        glass=g.split(g.tex("noise",g.xyz(g.mul(.009,x),g.add(g.mul(.024,z),g.mul(.012,y)))))[1]
        band=g.add(band,g.mul(.87,glass),-.40)
    g.put(hsv.inputs["Hue"],g.op("FRACT",g.add(.5,hue,band,g.mul(.064,power))))
    color=hsv.outputs["Color"]
    if key in ("deck","roof","express","tower","industrial","panel","hull","iron","edge"):
        color=g.district_light(color,pos,normal)
    color=g.scale(g.atmosphere(color,pos),brightness)
    if key=="street":
        uv=g.node("UVMap",uv_map="Metres").outputs[0]
        vector=g.vec("ADD",g.scale(uv,1/4096),(.5,.5,0))
        spine,amber,blue=g.split(g.tex("guide",vector))
        distance=g.node("CameraData").outputs["View Distance"]
        width=g.add(.79,g.mul(.00098,distance))
        def footprint(d):
            radius=g.div(g.mul(48,d),width)
            return g.op("EXPONENT",g.mul(-.5,radius,radius))
        meters_x,meters_y,_=g.split(uv)
        phase=g.mul(2*np.pi/17,g.add(meters_x,meters_y))
        fixtures=g.add(.19,g.mul(1.8,g.power(g.add(.5,g.mul(.5,g.op("COSINE",phase))),5)))
        dust=g.split(g.tex("noise",g.scale(uv,.017)))[1]
        middle=g.sum(g.scale((1.,.29,.07),footprint(spine),1.94),
                     g.scale((1.,.37,.12),footprint(amber),.56),
                     g.scale((.04,.57,1.),footprint(blue),.79))
        attenuation=g.sat(g.mul(.0031,g.add(distance,-83)))
        color=g.sum(color,g.scale(middle,glow,brightness,attenuation,fixtures,g.add(.17,dust),g.add(.52,street)))
    if key in ("swarm","gold","spark","transfer"):
        g.glow(color)
    elif key in LAMP:
        fixture(g,key,color,normal,rain)
    else:
        base=finish(g,key,normal,color,rain,time,space,brightness,facade)
        if key=="street":
            extent=g.op("MAXIMUM",g.op("ABSOLUTE",meters_x),g.op("ABSOLUTE",meters_y))
            edge=g.sat(g.mul(1/390,g.add(extent,-1590)))
            floor=city_ground(g,pos,normal,glow,brightness,rain)
            base=orbit_light(g,pos,surface_blend(g,base,floor,edge))
        g.put(g.node("OutputMaterial").inputs["Surface"],base)
    return m


def sky(scene,images):
    world=bpy.data.worlds.new("Borg.Night")
    scene.world=world
    world.use_nodes=True
    g=Graph(world,images)
    direction=g.node("TexCoord").outputs["Normal"]
    x,y,z=g.split(direction)
    t,flash,_=g.band(2)
    air,front,space=g.band(1)
    base=g.add(1,g.mul(-1,space))
    cloud=g.tex("noise",g.xyz(g.add(g.mul(x,.82),g.mul(.001,t)),g.add(g.mul(y,.45),g.mul(z,.85))))
    layer=g.split(cloud)[1]
    up,_=g.eye()
    z=g.vec("DOT_PRODUCT",up,direction)
    mist=g.mul(base,g.add(.25,g.mul(1.57,layer)),g.op("EXPONENT",g.mul(-3.31,g.op("ABSOLUTE",z))))
    atmosphere=g.scale(g.mix((.048,.155,.295),(.68,.168,.041),front),mist)
    stars=g.node("TexVoronoi",voronoi_dimensions="3D")
    g.put(stars.inputs["Vector"],direction)
    g.put(stars.inputs["Scale"],246)
    near=g.power(g.sat(g.add(1,g.mul(-18,stars.outputs["Distance"]))),1.9)
    point=g.scale((.46,.72,1.36),near,g.band(5)[0],g.add(.34,g.mul(2.35,space)))
    bg=g.node("Background")
    g.put(bg.inputs["Color"],g.sum((.0007,.0019,.0047),point,atmosphere))
    g.put(g.node("OutputWorld").inputs["Surface"],bg.outputs[0])
