
import bpy, numpy as np, math
from mathutils.kdtree import KDTree
ns={}; exec(bpy.data.texts["avatar_tools.py"].as_string(), ns)
LV=dict(bust=1.377, waist=1.225, hips=0.945, ankle=0.15, neck=1.585)
def bump(z,c,up,dn):
    d=np.where(z>=c,(z-c)/up,(c-z)/dn); d=np.clip(d,0,1); return 0.5*(1+np.cos(np.pi*d))
def normals(o):
    me=o.data; n=np.empty(len(me.vertices)*3); me.vertices.foreach_get("normal",n); return n.reshape(-1,3)
def spatial_smooth(co,disp,mask,radius=0.035,iters=3):
    idx=np.nonzero(mask)[0]
    kd=KDTree(len(idx))
    for i in idx: kd.insert(co[i],int(i))
    kd.balance()
    nb=[]
    for i in idx:
        hits=kd.find_range(co[i],radius)
        js=np.array([h[1] for h in hits]); ds=np.array([h[2] for h in hits])
        w=np.exp(-(ds/(radius*0.5))**2); nb.append((js,w/w.sum()))
    d=disp.copy()
    for _ in range(iters):
        nd=d.copy()
        for k,i in enumerate(idx):
            js,w=nb[k]; nd[i]=(d[js]*w[:,None]).sum(0)
        d=nd
    return d
def dir_weights(co,cy,front,side,back):
    ang=np.arctan2(co[:,0], -(co[:,1]-cy))  # 0 = front (-Y), pi = back
    a=np.abs(ang)/np.pi  # 0 front .. 1 back
    return np.where(a<0.5, front+(side-front)*(a/0.5), side+(back-side)*((a-0.5)/0.5))
ARMAMP=0.010
NECKAMP=0.004
AMP=dict(waist=0.030,hips=0.030,bust=0.025)
def build_soft(set_key):
    o=ns["body"](); co=ns["basis_co"](o); ns["_cache"].clear(); ns["torso_edges"](o); aw=ns["_cache"]["aw"]
    nrm=normals(o); tw=(1-aw)
    def cy_at(z):
        m=(np.abs(co[:,2]-z)<0.01)&(aw<0.5); return float(co[m,1].mean())
    out={}
    # waist: belly + flanks, little on the back; zero at the bust and hip levels
    cyw=cy_at(LV["waist"])
    pw=bump(co[:,2],1.19,0.17,0.23)*dir_weights(co,cyw,1.0,0.75,0.30)
    # hips: buttocks + outer hips, tapering down the thighs
    cyh=cy_at(LV["hips"])
    ph=bump(co[:,2],0.95,0.26,0.30)*dir_weights(co,cyh,0.45,1.0,1.0)
    # bust: breasts mostly, some under-arm/back
    cyb=cy_at(LV["bust"])
    pb=bump(co[:,2],1.37,0.17,0.14)*dir_weights(co,cyb,0.85,0.75,0.5)
    for name,p,amp in (("waist",pw,AMP["waist"]),("hips",ph,AMP["hips"]),("bust",pb,AMP["bust"])):
        d=nrm*(amp*p*tw)[:,None]
        d=spatial_smooth(co,d,tw>0.02)
        d*=tw[:,None]
        if name=="waist":
            gn={g.index:g.name for g in o.vertex_groups}
            up=np.zeros(len(co))
            for v in o.data.vertices:
                for gg in v.groups:
                    n=gn[gg.group]
                    if n.endswith("_Arm") or n.endswith("_Arm_middle"): up[v.index]+=gg.weight
                    elif n.endswith("_ForeArm"): up[v.index]+=0.4*gg.weight
            neck=bump(co[:,2],1.60,0.06,0.08)*(np.linalg.norm(co[:,:2]-np.array([0,0.028]),axis=1)<0.09)*tw
            extra=nrm*(ARMAMP*np.clip(up,0,1)+NECKAMP*neck)[:,None]
            extra=spatial_smooth(co,extra,(up>0.01)|(neck>0.01),radius=0.03,iters=2)
            d=d+extra
        set_key(o,name,d); out[name]=float(np.linalg.norm(d,axis=1).max())
    return out
