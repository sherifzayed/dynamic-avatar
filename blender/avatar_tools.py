
import bpy, math, numpy as np
BODY="mannequin_body"
ARMK=("Arm","ForeArm","Hand")
def body(): return bpy.data.objects[BODY]
def basis_co(o):
    me=o.data; a=np.empty(len(me.vertices)*3)
    if me.shape_keys: me.shape_keys.key_blocks[0].data.foreach_get("co",a)
    else: me.vertices.foreach_get("co",a)
    return a.reshape(-1,3)
def arm_weights(o):
    gn={g.index:g.name for g in o.vertex_groups}
    out=np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        a=t=0.0
        for g in v.groups:
            if any(k in gn[g.group] for k in ARMK): a+=g.weight
            else: t+=g.weight
        s=a+t; out[v.index]=a/s if s else 0
    return out
_cache={}
def torso_edges(o):
    if "e" in _cache: return _cache["e"]
    aw=arm_weights(o)
    e=np.empty(len(o.data.edges)*2,dtype=np.int64); o.data.edges.foreach_get("vertices",e); e=e.reshape(-1,2)
    keep=(aw[e[:,0]]<0.5)&(aw[e[:,1]]<0.5)
    _cache["e"]=e[keep]; _cache["aw"]=aw
    return _cache["e"]
def hull_perim(pts):
    pts=sorted(set(map(tuple,np.round(pts,6))))
    if len(pts)<3: return 0.0
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];hi=[]
    for p in pts:
        while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0: hi.pop()
        hi.append(p)
    h=np.array(lo[:-1]+hi[:-1])
    return float(np.sum(np.linalg.norm(h-np.roll(h,-1,0),axis=1)))
def girth(co,z,e):
    za=co[e[:,0],2]; zb=co[e[:,1],2]
    m=((za-z)*(zb-z))<0
    if not m.any(): return 0.0
    a=co[e[m,0]]; b=co[e[m,1]]
    t=((z-a[:,2])/(b[:,2]-a[:,2]))[:,None]
    p=a+(b-a)*t
    return hull_perim(p[:,:2])
