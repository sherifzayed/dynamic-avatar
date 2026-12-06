import bpy, numpy as np, math
from mathutils import Vector, Euler

def basis(o):
    me=o.data; a=np.empty(len(me.vertices)*3)
    (me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices).foreach_get("co",a)
    return a.reshape(-1,3)

def key_co(o,name):
    a=np.empty(len(o.data.vertices)*3); o.data.shape_keys.key_blocks[name].data.foreach_get("co",a); return a.reshape(-1,3)

def set_key(o,name,delta,lo=-2.0,hi=2.0):
    if not o.data.shape_keys: o.shape_key_add(name="Basis",from_mix=False)
    kb=o.data.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name,from_mix=False)
    kb.data.foreach_set("co",(basis(o)+delta).ravel()); kb.slider_min=lo; kb.slider_max=hi; kb.value=0
    o.data.update()

def group_weights(o):
    """dense (N, G) weights and group names"""
    names=[g.name for g in o.vertex_groups]; W=np.zeros((len(o.data.vertices),len(names)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index,g.group]=g.weight
    s=W.sum(1,keepdims=True); s[s==0]=1
    return W/s, names

def smoothstep(x,a,b):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def descendants(bone):
    out={bone.name}
    for c in bone.children_recursive: out.add(c.name)
    return out

RIG="mannequin_rig"
def segments():
    arm=bpy.data.objects[RIG].data; B=arm.bones; H=lambda n: np.array(B[n].head_local)
    segs=[]
    for S in ("Left","Right"):
        # name, groups, P, D, distal roots, ramp, share of 1 unit (metres)
        segs.append(("thigh"+S,{f"{S}_thigh",f"{S}_thigh1"},H(f"{S}_thigh"),H(f"{S}_shin"),[f"{S}_shin"],(0.25,0.75),0.026))
        segs.append(("shin"+S,{f"{S}_shin"},H(f"{S}_shin"),H(f"{S}_ankle"),[f"{S}_ankle"],(0.2,0.75),0.024))
        segs.append(("upperarm"+S,{f"{S}_Arm",f"{S}_Arm_middle"},H(f"{S}_Arm"),H(f"{S}_ForeArm"),[f"{S}_ForeArm"],(0.25,0.75),0.020))
        segs.append(("forearm"+S,{f"{S}_ForeArm",f"{S}_ForeArm_middie"},H(f"{S}_ForeArm"),H(f"{S}_Hand"),[f"{S}_Hand"],(0.25,0.75),0.018))
    segs.append(("spine",{"Spine1","Spine2","Spine3","Left_Pectoral","Right_Pectoral"},H("Spine1"),H("Neck"),["Neck","Left_Shoulder","Right_Shoulder"],(0.05,0.8),0.036))
    segs.append(("neck",{"Neck","Neck1"},H("Neck"),H("Head"),["Head"],(0.15,0.85),0.006))
    return segs

def height_delta(o, co=None):
    """Lengthen bone segments between joints; joints, head, hands, feet move rigidly."""
    arm=bpy.data.objects[RIG].data
    co=basis(o) if co is None else co
    W,names=group_weights(o)
    d=np.zeros_like(co)
    for name,groups,P,D,roots,(a,b),L in segments():
        axis=D-P; length=np.linalg.norm(axis); u=axis/length
        t=((co-P)@u)/length; r=smoothstep(t,a,b)
        distal=set().union(*[descendants(arm.bones[x]) for x in roots])
        s=np.zeros(len(co))
        for gi,gn in enumerate(names):
            w=W[:,gi]
            if not w.any(): continue
            if gn in distal: s+=w
            elif gn in groups: s+=w*r
        d+=np.outer(s*L,u)
    # keep the soles on the floor: undo the drop of the ankles (z only)
    legdrop=sum(L*((D-P)/np.linalg.norm(D-P))[2] for n,g,P,D,r_,ab,L in segments() if n in("thighLeft","shinLeft"))
    d[:,2]-=legdrop
    return d

JOINTS=None
def joint_mask(co, r0=0.035, r1=0.085):
    B=bpy.data.objects[RIG].data.bones
    pts=[np.array(B[f"{S}_{n}"].head_local) for S in("Left","Right") for n in("shin","ankle","ForeArm","Hand")]
    m=np.ones(len(co))
    for p in pts:
        m=np.minimum(m, smoothstep(np.linalg.norm(co-p,axis=1),r0,r1))
    return m

# ---------- measuring ----------
def hull_perim(p):
    pts=sorted(set(map(tuple,np.round(p,6))))
    if len(pts)<3: return 0.0
    cr=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];hi=[]
    for q in pts:
        while len(lo)>=2 and cr(lo[-2],lo[-1],q)<=0: lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi)>=2 and cr(hi[-2],hi[-1],q)<=0: hi.pop()
        hi.append(q)
    h=np.array(lo[:-1]+hi[:-1]); return float(np.sum(np.linalg.norm(h-np.roll(h,-1,0),axis=1)))

class Meter:
    LEVELS=dict(bust=1.377,waist=1.225,hips=0.945,shoulders=1.48)
    def __init__(self,o):
        self.o=o; co=basis(o); self.co=co
        W,names=group_weights(o)
        ARMK=("Arm","ForeArm","Hand")
        aw=sum(W[:,i] for i,n in enumerate(names) if any(k in n for k in ARMK))
        self.aw=aw
        e=np.empty(len(o.data.edges)*2,dtype=np.int64); o.data.edges.foreach_get("vertices",e); e=e.reshape(-1,2)
        self.e=e[(aw[e[:,0]]<0.5)&(aw[e[:,1]]<0.5)]
        # landmark vertex per level: torso vertex nearest the front centre line at that height
        self.lm={}
        for k,z in self.LEVELS.items():
            m=(aw<0.5)&(np.abs(co[:,0])<0.02)
            i=np.argmin(np.where(m,np.abs(co[:,2]-z)+0.0*co[:,1],9)); self.lm[k]=i
        self.keys=[k.name for k in o.data.shape_keys.key_blocks[1:]]
        self.deltas={k:key_co(o,k)-co for k in self.keys}
    def mix(self,vals):
        c=self.co.copy()
        for k,v in vals.items(): c+=self.deltas[k]*v
        return c
    def girth(self,c,z):
        e=self.e; za=c[e[:,0],2]; zb=c[e[:,1],2]; m=((za-z)*(zb-z))<0
        a=c[e[m,0]]; b=c[e[m,1]]; t=((z-a[:,2])/(b[:,2]-a[:,2]))[:,None]
        return hull_perim((a+(b-a)*t)[:,:2])
    def measure(self,vals,head_top=None):
        c=self.mix(vals); out={}
        dz=lambda k: c[self.lm[k],2]-self.co[self.lm[k],2]
        for k in("bust","waist","hips"): out[k]=self.girth(c,self.LEVELS[k]+dz(k))*100
        zs=self.LEVELS["shoulders"]+dz("shoulders"); band=np.abs(c[:,2]-zs)<0.006
        out["shoulders"]=(c[band,0].max()-c[band,0].min())*100
        out["height"]=((head_top(vals) if head_top else c[:,2].max())-c[:,2].min())*100
        return out

# ---------- rendering ----------
def setup_render(path_png, w=420, h=700):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.device='CPU'
    sc.cycles.use_denoising=False
    sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.film_transparent=False
    world=sc.world or bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
    bg=world.node_tree.nodes.get("Background"); bg.inputs[0].default_value=(0.9,0.88,0.85,1); bg.inputs[1].default_value=1.0
    if "KeyLight" not in bpy.data.objects:
        l=bpy.data.objects.new("KeyLight",bpy.data.lights.new("KeyLight","SUN")); sc.collection.objects.link(l)
        l.data.energy=3.5; l.rotation_euler=Euler((math.radians(50),0,math.radians(30)))
    cam=bpy.data.objects["AvatarCam"]; sc.camera=cam; cam.data.type='ORTHO'
def shot(path,yaw,z=0.95,scale=2.0):
    sc=bpy.context.scene; cam=bpy.data.objects["AvatarCam"]; cam.data.ortho_scale=scale; a=math.radians(yaw)
    cam.location=(6*math.sin(a),-6*math.cos(a),z); cam.rotation_euler=Euler((math.radians(90),0,a))
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
