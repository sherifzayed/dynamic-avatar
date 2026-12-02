
import bpy, numpy as np
ns={}; exec(bpy.data.texts["avatar_tools.py"].as_string(), ns)
LV=dict(bust=1.377, waist=1.225, hips=0.945, ankle=0.15, neck=1.585)
KEYS=["height","shoulders","bust","waist","hips"]
def zmap(z,h):  # where a basis level ends up with height key = h
    return z if z<=LV["ankle"] else (LV["ankle"]+(min(z,LV["neck"])-LV["ankle"])*(1+0.10*h)+max(0,z-LV["neck"]))
def mix(o,vals):
    kb=o.data.shape_keys.key_blocks; base=ns["basis_co"](o); co=base.copy()
    for k,v in vals.items():
        a=np.empty(len(base)*3); kb[k].data.foreach_get("co",a); co+= (a.reshape(-1,3)-base)*v
    return co
def measure(vals):
    o=ns["body"](); co=mix(o,vals); e=ns["torso_edges"](o); h=vals.get("height",0)
    zs=zmap(1.48,h); band=np.abs(co[:,2]-zs)<0.006
    return {"height":(co[:,2].max()-co[:,2].min())*100,
            "shoulders":(co[band,0].max()-co[band,0].min())*100,
            "bust":ns["girth"](co,zmap(LV["bust"],h),e)*100,
            "waist":ns["girth"](co,zmap(LV["waist"],h),e)*100,
            "hips":ns["girth"](co,zmap(LV["hips"],h),e)*100}
