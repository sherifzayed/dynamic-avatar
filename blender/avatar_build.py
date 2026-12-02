
import bpy, numpy as np
ns={}; exec(bpy.data.texts["avatar_tools.py"].as_string(), ns)
LV=dict(bust=1.377, waist=1.225, hips=0.945, ankle=0.15, neck=1.585)
def bump(z,c,hw):
    up,dn=(hw if isinstance(hw,tuple) else (hw,hw))
    d=np.where(z>=c,(z-c)/up,(c-z)/dn); d=np.clip(d,0,1); return 0.5*(1+np.cos(np.pi*d))
def height_delta(co,s=0.10):
    z=co[:,2]; d=np.zeros_like(co)
    mid=(z>LV["ankle"])&(z<=LV["neck"]); top=z>LV["neck"]
    d[mid,2]=(z[mid]-LV["ankle"])*s; d[top,2]=(LV["neck"]-LV["ankle"])*s
    return d
def ensure_key(o,name):
    if not o.data.shape_keys: o.shape_key_add(name="Basis",from_mix=False)
    kb=o.data.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name,from_mix=False)
    return kb
def set_key(o,name,delta,lo=-2.0,hi=2.0):
    base=ns["basis_co"](o); kb=ensure_key(o,name)
    kb.data.foreach_set("co",(base+delta).ravel()); kb.slider_min=lo; kb.slider_max=hi; kb.value=0
    o.data.update()
def build():
    o=ns["body"](); co=ns["basis_co"](o); ns["torso_edges"](o); aw=ns["_cache"]["aw"]
    tw=1-aw
    gn={g.index:g.name for g in o.vertex_groups}
    shw=np.zeros(len(co))
    for v in o.data.vertices:
        for g in v.groups:
            if gn[g.group].endswith("_Shoulder"): shw[v.index]+=g.weight
    def cy_at(z):
        m=(np.abs(co[:,2]-z)<0.01)&(aw<0.5); return float(co[m,1].mean())
    out={}
    for name,c,hw,k,front in (("bust",LV["bust"],(0.10,0.15),0.5,True),("waist",LV["waist"],(0.15,0.27),0.25,False),("hips",LV["hips"],(0.27,0.22),0.25,False)):
        cy=cy_at(c); ctr=np.zeros((len(co),2)); ctr[:,1]=cy
        if name=="hips":
            lr=np.clip((0.93-co[:,2])/0.10,0,1); lr=lr*lr*(3-2*lr)
            ctr[:,0]=np.tanh(co[:,0]/0.03)*0.085*lr
        r=co[:,:2]-ctr
        w=bump(co[:,2],c,hw)*tw
        if front:
            rn=np.linalg.norm(r,axis=1)+1e-9; fr=np.clip(-r[:,1]/rn,0,1)
            w=w*(0.35+0.65*fr)
        d=np.zeros_like(co); d[:,:2]=r*(k*w)[:,None]
        set_key(o,name,d); out[name]=cy
    s=np.clip(aw+0.6*shw,0,1)*(co[:,2]>1.30)  # arms + shoulder girdle
    ramp=np.clip((co[:,2]-1.40)/0.06,0,1)
    s=np.clip(aw+0.6*shw*ramp,0,1)
    d=np.zeros_like(co); d[:,0]=np.sign(co[:,0])*0.04*s
    set_key(o,"shoulders",d)
    for ob in bpy.data.objects:
        if ob.type=="MESH" and ob.parent and ob.parent.name=="FV2_Mia_01":
            set_key(ob,"height",height_delta(ns["basis_co"](ob)),lo=-1.5,hi=2.0)
    return out
