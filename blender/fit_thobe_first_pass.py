import bpy, numpy as np, sys, json, math
sys.path.insert(0,"/tmp/claude-0/av"); import avatar_lib as lib
from mathutils.kdtree import KDTree
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/av/with_thobe.blend")
body=bpy.data.objects["mannequin_body"]; co=lib.basis(body)
KEYS=["height","shoulders","bust","waist","hips"]
BD={k:lib.key_co(body,k)-co for k in KEYS}
gar=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in("mannequin_body","head_egg","body")]
for o in gar: o.hide_render=("large" in o.name)
# world-space garment points (objects have identity transforms? bake to be safe)
for o in gar:
    if o.matrix_world!=o.matrix_world.Identity(4):
        o.data.transform(o.matrix_world); o.matrix_world.identity()
P={o.name:np.array([tuple(v.co) for v in o.data.vertices]) for o in gar}
# 1) nearest-surface transfer, gaussian over k nearest body verts
kd=KDTree(len(co))
for i,p in enumerate(co): kd.insert(p,i)
kd.balance()
def transfer(pts,sig=0.025,k=24):
    out={kk:np.zeros_like(pts) for kk in KEYS}
    for j,p in enumerate(pts):
        hits=kd.find_n(p,k); idx=np.array([h[1] for h in hits]); d=np.array([h[2] for h in hits])
        w=np.exp(-((d-d.min())/sig)**2); w/=w.sum()
        for kk in KEYS: out[kk][j]=(BD[kk][idx]*w[:,None]).sum(0)
    return out
D={n:transfer(p) for n,p in P.items()}
# 2) skirt: below the hips the torso panels hang straight from the hip line
TORSO=[n for n in P if "shoulder" not in n]
allp=np.concatenate([P[n] for n in TORSO]); alld={k:np.concatenate([D[n][k] for n in TORSO]) for k in KEYS}
CY=0.03; HIP=0.97
ang=lambda p: np.arctan2(p[:,0],-(p[:,1]-CY))
ring=np.abs(allp[:,2]-HIP)<0.015; ra=ang(allp[ring])
for n in TORSO:
    p=P[n]; a=ang(p); w=1-lib.smoothstep(p[:,2],HIP-0.12,HIP)  # 1 below, 0 above
    if not w.any(): continue
    dif=np.abs((a[:,None]-ra[None,:]+np.pi)%(2*np.pi)-np.pi)
    nn=np.argsort(dif,axis=1)[:,:6]; wt=1/(np.take_along_axis(dif,nn,1)+1e-3); wt/=wt.sum(1,keepdims=True)
    for k in KEYS:
        rd=alld[k][ring]; skirt=(rd[nn]*wt[:,:,None]).sum(1)
        D[n][k][:,:2]=D[n][k][:,:2]*(1-w[:,None])+skirt[:,:2]*w[:,None]
# 3) spatial smoothing over all garment pieces together (keeps seams closed)
names=list(P); allp=np.concatenate([P[n] for n in names]); off=np.cumsum([0]+[len(P[n]) for n in names])
gk=KDTree(len(allp))
for i,p in enumerate(allp): gk.insert(p,i)
gk.balance()
nb=[]
for p in allp:
    h=gk.find_range(p,0.03); idx=np.array([x[1] for x in h]); d=np.array([x[2] for x in h]); w=np.exp(-(d/0.015)**2); nb.append((idx,w/w.sum()))
for k in KEYS:
    a=np.concatenate([D[n][k] for n in names])
    for _ in range(2): a=np.array([(a[i]*w[:,None]).sum(0) for i,w in nb])
    for j,n in enumerate(names): D[n][k]=a[off[j]:off[j+1]]
for o in gar:
    for k in KEYS:
        lo,hi=body.data.shape_keys.key_blocks[k].slider_min,body.data.shape_keys.key_blocks[k].slider_max
        lib.set_key(o,k,D[o.name][k],lo,hi)
# 4) clearance check over presets (weights from the app solver)
cal=json.load(open("/tmp/claude-0/av/cal.json"))
def solve(v):
    A=np.array([[cal["J"][k][m] for k in KEYS] for m in KEYS]); b=np.array([v[m]-cal["base"][m] for m in KEYS])
    x=np.linalg.solve(A,b); return dict(zip(KEYS,x))
PRE={"Petite":dict(height=158,shoulders=40,bust=82,waist=66,hips=92),"Medium":dict(height=165,shoulders=42,bust=92,waist=76,hips=102),
     "Large":dict(height=168,shoulders=44,bust=106,waist=92,hips=118),"Tall":dict(height=185,shoulders=46,bust=86,waist=66,hips=98),
     "XL":dict(height=165,shoulders=46,bust=114,waist=104,hips=132)}
nrm=np.empty(len(co)*3); body.data.vertices.foreach_get("normal",nrm); nrm=nrm.reshape(-1,3)
rep={}
for pn,v in PRE.items():
    w=solve(v); bc=co+sum(BD[k]*w[k] for k in KEYS)
    bk=KDTree(len(bc))
    for i,p in enumerate(bc): bk.insert(p,i)
    bk.balance(); worst=0; cnt=0; tot=0
    for o in gar:
        if "large" in o.name: continue
        gc=P[o.name]+sum(D[o.name][k]*w[k] for k in KEYS)
        for p in gc:
            q,i,d=bk.find(p); s=np.dot(p-bc[i],nrm[i]); tot+=1
            if s<-0.003: cnt+=1; worst=min(worst,s)
    rep[pn]={"w":{k:round(x,2) for k,x in w.items()},"inside_pct":round(100*cnt/tot,2),"worst_cm":round(worst*100,1)}
print(json.dumps(rep))
json.dump(PRE,open("/tmp/claude-0/av/presets.json","w"))
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/av/with_thobe_fit.blend")
