import bpy, numpy as np, sys, json, time
sys.path.insert(0,"/tmp/claude-0/av"); import avatar_lib as lib
from mathutils.kdtree import KDTree
t0=time.time()
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/av/with_thobe_fit2.blend")
body=bpy.data.objects["mannequin_body"]; co=lib.basis(body)
KEYS=["height","shoulders","bust","waist","hips"]
RANGE=dict(height=(-3.0,2.5),shoulders=(-2,2),bust=(-1.2,2.2),waist=(-0.8,3.0),hips=(-1.1,2.1))
BD={k:lib.key_co(body,k)-co for k in KEYS}
gar=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in("mannequin_body","head_egg","body")]
P={o.name:lib.basis(o) for o in gar}
def kdt(pts):
    t=KDTree(len(pts))
    for i,p in enumerate(pts): t.insert(p,i)
    t.balance(); return t
# proxy points: voxel-subsample all garment vertices, remember torso vs sleeve
allp=np.concatenate([P[n] for n in P]); istorso=np.concatenate([np.full(len(P[n]),"shoulder" not in n) for n in P])
vox={}
for p,t in zip(allp,istorso):
    key=tuple((p/0.012).astype(int)); vox.setdefault(key,[]).append((p,t))
Q=np.array([np.mean([x[0] for x in v],0) for v in vox.values()]); QT=np.array([np.mean([x[1] for x in v])>0.5 for v in vox.values()])
print("proxy",len(Q))
bk=kdt(co)
def transfer(pts,sig=0.03,k=32):
    out={kk:np.zeros_like(pts) for kk in KEYS}
    for j,p in enumerate(pts):
        h=bk.find_n(p,k); idx=np.array([x[1] for x in h]); d=np.array([x[2] for x in h]); w=np.exp(-((d-d.min())/sig)**2); w/=w.sum()
        for kk in KEYS: out[kk][j]=(BD[kk][idx]*w[:,None]).sum(0)
    return out
DQ=transfer(Q)
# skirt hangs straight from the hip line
CY=0.03; HIP=0.97; ang=lambda p: np.arctan2(p[:,0],-(p[:,1]-CY))
ring=QT&(np.abs(Q[:,2]-HIP)<0.015); ra=ang(Q[ring]); a=ang(Q); w=(1-lib.smoothstep(Q[:,2],HIP-0.12,HIP))*QT
dif=np.abs((a[:,None]-ra[None,:]+np.pi)%(2*np.pi)-np.pi); nn=np.argsort(dif,1)[:,:6]; wt=1/(np.take_along_axis(dif,nn,1)+1e-3); wt/=wt.sum(1,keepdims=True)
for k in KEYS:
    sk=(DQ[k][ring][nn]*wt[:,:,None]).sum(1); DQ[k][:,:2]=DQ[k][:,:2]*(1-w[:,None])+sk[:,:2]*w[:,None]
# wide smoothing on the proxy: cloth stays smooth
qk=kdt(Q); NB=[]
for p in Q:
    h=qk.find_range(p,0.10); idx=np.array([x[1] for x in h]); d=np.array([x[2] for x in h]); ww=np.exp(-(d/0.045)**2); NB.append((idx,ww/ww.sum()))
def smooth(a,n=3):
    for _ in range(n): a=np.array([(a[i]*ww[:,None]).sum(0) for i,ww in NB])
    return a
for k in KEYS: DQ[k]=smooth(DQ[k])
print("smoothed",round(time.time()-t0))
# collision relaxation on the proxy
nrm=np.empty(len(co)*3); body.data.vertices.foreach_get("normal",nrm); nrm=nrm.reshape(-1,3)
cal=json.load(open("/tmp/claude-0/av/cal.json")); PRE=json.load(open("/tmp/claude-0/av/presets.json"))
def solve(v):
    A=np.array([[cal["J"][k][m] for k in KEYS] for m in KEYS]); b=np.array([v[m]-cal["base"][m] for m in KEYS])
    return dict(zip(KEYS,np.linalg.solve(A,b)))
tests=[solve(v) for v in PRE.values()]+[{kk:(RANGE[k][1] if kk==k else 0) for kk in KEYS} for k in KEYS]+[{k:RANGE[k][1] for k in KEYS},{"height":-3,"shoulders":-2,"bust":2.2,"waist":3,"hips":2.1}]
M=0.008
def check(w,fix):
    bc=co+sum(BD[k]*w.get(k,0) for k in KEYS); t=kdt(bc)
    G=Q+sum(DQ[k]*w.get(k,0) for k in KEYS); corr=np.zeros_like(G); s_all=[]
    for j,p in enumerate(G):
        q,i,d=t.find(p); s=np.dot(p-bc[i],nrm[i]); s_all.append(s)
        if s<M: corr[j]=nrm[i]*(M-s)
    s_all=np.array(s_all)
    if fix and corr.any():
        corr=smooth(corr,1)
        (k,v),=[(k,v) for k,v in w.items() if v!=0]
        DQ[k]+=corr/v
    return round(100*(s_all<-0.003).mean(),2), round(s_all.min()*100,1)
singles=[{k:RANGE[k][j]} for k in KEYS for j in (0,1)]
for it in range(3):
    print(it,[check(w,True) for w in singles])
print("final",[check(w,False) for w in tests])
# back to full garment vertices
for o in gar:
    p=P[o.name]; D={k:np.zeros_like(p) for k in KEYS}
    for j,x in enumerate(p):
        h=qk.find_n(x,8); idx=np.array([y[1] for y in h]); d=np.array([y[2] for y in h]); ww=np.exp(-(d/0.012)**2)+1e-9; ww/=ww.sum()
        for k in KEYS: D[k][j]=(DQ[k][idx]*ww[:,None]).sum(0)
    for k in KEYS: lib.set_key(o,k,D[k],*RANGE[k])
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/av/with_thobe_fit3.blend")
print("done",round(time.time()-t0))
