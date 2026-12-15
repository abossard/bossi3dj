"""EEVEE night surfaces, orbital emission and light transport."""
import bpy
import numpy as np

from .atlas import atlas,guide_distance
from .surface import windows,cloud,finishes,SHELL,WINDOW_SIZE,lens,rooms
from .fabric import WORLD,RADIUS
from .layout import survey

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


def data_textures(width=4096):
    raw=atlas(WORLD,width)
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
    textures={"network":image("Network",raw),"windows":image("Windows",windows()),
              "survey":image("Survey",chart),"noise":image("Cloud",cloud()),"field":image("Field",field,True),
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

    def field(self,pos):
        x,y,z=self.split(pos)
        scale=self.div(RADIUS/6800,self.add(z,RADIUS))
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

    def atmosphere(self,color,pos):
        dist=self.node("CameraData").outputs["View Distance"]
        air,amount,space=self.band(1)
        _,_,z=self.split(pos)
        bank=self.add(.39,self.mul(.61,self.sat(self.add(1,self.mul(-.0019,z)))))
        f=self.mul(self.op("MAXIMUM",0,self.add(dist,-46)),bank,self.add(.00019,self.mul(.00134,air)),self.add(1,self.mul(-1,space)))
        mist=self.sat(self.add(1,self.mul(-1,self.op("EXPONENT",self.mul(-1,f)))))
        dx,dy,dz=self.split(self.node("NewGeometry").outputs["Incoming"])
        across=self.power(self.add(1,self.mul(-1,self.op("ABSOLUTE",dz))),2)
        light=self.sat(self.add(.43,self.mul(dx,-.56),self.mul(dy,.14)))
        tint=self.mix((.026,.095,.204),(.462,.104,.017),amount)
        mist=self.mul(mist,.95,self.add(.14,self.mul(across,.86)))
        return self.mix(color,self.scale(tint,self.add(.28,self.mul(.95,light))),mist)


def interior(g,uv,view,normal):
    u,v,_=g.split(uv)
    x,y=g.mul(u,64/WINDOW_SIZE[0]),g.mul(v,64/WINDOW_SIZE[1])
    qx,qy=g.op("FRACT",x),g.op("FRACT",y)
    salt=g.add(g.mul(29.71,g.op("FLOOR",x)),g.mul(55.17,g.op("FLOOR",y)))
    variation=g.op("FRACT",g.mul(319.77,g.op("SINE",salt)))
    style=g.op("FLOOR",g.mul(8,variation))
    depth=g.add(2.1,g.mul(3.82,variation))
    tangent=g.node("Tangent",direction_type="UV_MAP",uv_map="Metres").outputs[0]
    dx=g.mul(-64/WINDOW_SIZE[0],g.vec("DOT_PRODUCT",view,tangent))
    dy=g.mul(-64/WINDOW_SIZE[1],g.split(view)[2])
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
    road=key in ("street","pavement")
    plates=key in ("deck","panel","industrial","roof","tower")
    glass=key=="glass"
    scale=1/6.7 if road else 1/4.8 if plates else 1/2.4
    uv=g.node("TexCoord").outputs["UV"]
    grain,abrasion,height=g.split(g.tex("paving" if road else "plates" if plates else "alloy",g.scale(uv,scale)))
    stain,low,streak=g.split(g.tex("noise",g.vec("MULTIPLY",uv,(.019,.011,1) if road else (.051,.024,1))))
    up=g.sat(g.split(normal)[2])
    waterline=g.add(.039,g.mul(.69,rain),g.mul(-.63,low),g.mul(-.27,height),g.mul(.15,stain))
    pool=g.mul(g.sat(g.add(.59,g.mul(9.4,waterline))),g.power(up,6),g.sat(g.mul(3.6,rain)))
    damp=g.sat(g.add(g.mul(rain,g.add(.19,g.mul(.54,up),g.mul(.55,streak))),g.mul(.8,pool)))
    dirt=g.sat(g.add(.92,g.mul(-.81,grain),g.mul(.28,stain),g.mul(-.42,height)))
    pigment=g.scale(albedo,g.add(.48,g.mul(1.09,grain),g.mul(.35,low)))
    if road:
        pigment=g.scale(pigment,g.add(1,g.mul(-.57,damp)))
    elif not glass:
        pigment=g.mix(pigment,(.042,.028,.018),g.mul(dirt,.49))
        if key in ("hull","panel","iron","edge","deck","brass"):
            worn=g.sat(g.add(g.mul(4,grain),-2.55))
            pigment=g.mix(pigment,(.31,.345,.363),g.mul(.82,worn))
            metal=g.add(metal,g.mul(1-metal,worn))
    pigment=g.scale(pigment,g.add(1,g.mul(-1,space)),brightness)
    dry=g.add(rough,g.mul(.54,g.add(abrasion,-.5)),g.mul(.2,dirt))
    wet=g.add(.067,g.mul(.141,abrasion),g.mul(.081,streak))
    finish_rough=g.sat(g.add(dry,g.mul(damp,g.add(wet,g.mul(-1,dry)))))
    relief=g.add(g.mul(height,.85),g.mul(stain,.15))
    relief_depth=.043 if road else .018 if plates else .00095 if glass else .003
    relief_mask=g.mul(.72,g.add(1,g.mul(-.86,pool)))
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
    coat=g.sat(g.add(.36 if glass else .17 if key=="hull" else 0.,damp,g.mul(beads,rain)))
    coat_rough=g.add(.028,g.mul(.118,abrasion),g.mul(.088,dirt),g.mul(-.059,pool))
    shader=g.node("BsdfPrincipled")
    shader.label="Wet "+key
    for socket,value in (("Base Color",pigment),("Metallic",metal),("Roughness",finish_rough),("Normal",base),
                         ("IOR",1.52),("Coat Weight",coat),("Coat IOR",1.333),("Coat Normal",film),
                         ("Coat Roughness",coat_rough),("Emission Color",emission),("Emission Strength",1.)):
        g.put(shader.inputs[socket],value)
    g.put(g.node("OutputMaterial").inputs["Surface"],shader.outputs["BSDF"])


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
    if key in ("relay","ember"):
        uv=g.node("TexCoord").outputs["UV"]
        grain=g.split(g.tex("noise",uv))[1]
        r,b,_=g.split(g.tex("network",uv))
        light=g.sat(g.vec("DOT_PRODUCT",normal,(-.17,-.63,.77)))
        rim=g.power(g.sat(g.add(1,g.mul(-1,g.vec("DOT_PRODUCT",normal,view)))),4.5)
        hue=(.091,.227,.493) if key=="relay" else (.64,.188,.053)
        glow=g.scale(hue,g.add(g.mul(rim,.74),g.mul(grain,light,.55)))
        city=g.sum(g.scale((1,.211,.034),r,r,2.5),g.scale((.094,.63,1),b,b,16))
        g.glow(g.sum((.004,.008,.017),glow,city))
        return m
    if key=="planet":
        normal=g.vec("ADD",pos,(0,0,RADIUS))
        normal=g.scale(normal,1/RADIUS)
        x,y,z=g.split(g.node("TexCoord").outputs["UV"])
        rgba=g.tex("network",g.xyz(x,y))
        copper,blue,land=g.split(rgba)
        region=g.mul(g.add(.5,g.mul(.5,g.op("SINE",g.add(g.mul(19,x),g.mul(41,y),g.mul(1.18,time))))),charge)
        dist=g.vec("DISTANCE",pos,(120,-26,0))
        phase=g.add(g.mul(dist,.00099),g.mul(time,-1.62))
        wave=g.power(g.add(.5,g.mul(.5,g.op("COSINE",phase))),18)
        rim=g.power(g.add(1,g.mul(-1,g.sat(g.vec("DOT_PRODUCT",normal,view)))),4)
        side=g.sat(g.add(.37,g.vec("DOT_PRODUCT",normal,(-.63,-.41,.77))))
        fabric,ward,_=g.split(g.tex("noise",g.xyz(g.mul(17,x),g.mul(9,y))))
        tint=g.node("HueSaturation")
        g.put(tint.inputs["Color"],(1,.153,.011))
        g.put(tint.inputs["Hue"],g.op("FRACT",g.add(g.mul(3.76,ward),hue)))
        patches=g.mul(g.sat(g.add(g.mul(11.5,fabric),-5.52)),g.sat(g.add(2.6,g.mul(-5.3,copper))))
        district=g.mix((1,.264,.061),tint.outputs["Color"],patches)
        lights=g.sum(g.scale(district,copper,copper,15,g.add(.64,region)),
                     g.scale((.036,.58,1.1),blue,blue,13,g.add(.45,g.mul(2,charge),g.mul(wave,5,g.add(.35,g.band(6)[0])))))
        body=g.scale((.022,.044,.083),land,g.add(.24,side))
        clouds=g.tex("noise",g.xyz(g.add(g.mul(3,x),g.mul(.00082,time)),g.mul(2,y)))
        opacity=g.sat(g.add(g.mul(3.62,g.split(clouds)[0]),-1.91))
        veil=g.scale((.062,.109,.178),side,opacity)
        result=g.sum(body,g.scale(lights,g.add(.83,g.mul(-.49,opacity)),glow),veil,
                     g.scale((.083,.344,.77),rim,side,1.46))
        g.glow(g.scale(result,brightness))
        return m

    if key in ("atmosphere","aura"):
        m.surface_render_method="BLENDED"
        m.use_transparency_overlap=False
        if key=="atmosphere":
            rim=g.power(g.add(1,g.mul(-1,g.op("ABSOLUTE",g.vec("DOT_PRODUCT",normal,view)))),6)
            side=g.sat(g.add(.23,g.vec("DOT_PRODUCT",normal,(-.63,-.41,.77))))
            g.glow((.068,.284,.86),g.mul(rim,space,.69,side))
        else:
            coord=g.node("TexCoord").outputs["UV"]
            radius=g.vec("DISTANCE",coord,(.5,.5,0))
            g.glow((.29,.64,1.15),g.mul(.23,g.power(g.sat(g.add(1,g.mul(-2,radius))),2)))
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
            vertical=g.add(1,g.mul(-1,g.op("ABSOLUTE",g.split(normal)[2])))
            facade=(depth,vertical)
            room=interior(g,uv,view,normal)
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
    color=g.scale(g.atmosphere(hsv.outputs["Color"],pos),brightness)
    if key in ("street","pavement"):
        uv=g.node("UVMap",uv_map="Metres").outputs[0]
        vector=g.vec("ADD",g.scale(uv,1/4096),(.5,.5,0))
        spine,amber,blue=g.split(g.tex("guide",vector))
        distance=g.node("CameraData").outputs["View Distance"]
        width=g.add(1.28,g.mul(.0028,distance))
        def footprint(d):
            radius=g.div(g.mul(48,d),width)
            return g.op("EXPONENT",g.mul(-.5,radius,radius))
        middle=g.sum(g.scale((1.,.29,.07),footprint(spine),2.8),
                     g.scale((1.,.37,.12),footprint(amber),.56),
                     g.scale((.04,.57,1.),footprint(blue),.79))
        attenuation=g.sat(g.mul(.0031,g.add(distance,-83)))
        color=g.sum(color,g.scale(middle,glow,brightness,attenuation,g.add(.55,street)))
    if key in ("tower","industrial","street","roof","pavement","deck","hull","panel","iron"):
        relative=g.vec("ADD",pos,(0,0,RADIUS))
        radius2=g.vec("DOT_PRODUCT",relative,relative)
        b=g.vec("DOT_PRODUCT",relative,view)
        delta=g.add(radius2,-(RADIUS-7)**2)
        travel=g.div(delta,g.op("MAXIMUM",.1,g.add(b,g.power(g.add(g.mul(b,b),g.mul(-1,delta)),.5))))
        hit=g.vec("SUBTRACT",relative,g.scale(view,travel))
        x,y,z=g.split(hit)
        lon=g.op("ARCTAN2",x,z)
        lat=g.op("ARCSINE",g.div(y,RADIUS-7))
        coord=g.xyz(g.add(.5,g.mul(.15915494,lon)),g.add(.5,g.mul(.31830988,lat)))
        r,b,_=g.split(g.tex("network",coord))
        distant=g.sum(g.scale((1,.264,.061),r,r,15,g.add(.64,g.mul(.5,charge))),
                      g.scale((.036,.58,1.1),b,b,13,g.add(.45,g.mul(2,charge))))
        color=g.mix(color,g.scale(distant,glow,brightness),space)
    if key in ("swarm","gold","spark","transfer"):
        g.glow(color)
    elif key in LAMP:
        fixture(g,key,color,normal,rain)
    else:
        finish(g,key,normal,color,rain,time,space,brightness,facade)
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
