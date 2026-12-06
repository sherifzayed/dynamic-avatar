import bpy, sys, json, numpy as np
sys.path.insert(0,"/tmp/claude-0/av"); import avatar_lib as lib
bpy.ops.wm.open_mainfile(filepath="/tmp/claude-0/av/mannequin_parametric.blend")
body=bpy.data.objects["mannequin_body"]; egg=bpy.data.objects["head_egg"]
co=lib.basis(body)
old_h=lib.key_co(body,"height")-co
# 1. new height key: segment lengthening
lib.set_key(body,"height",lib.height_delta(body),-1.6,2.2)
lib.set_key(egg,"height",lib.height_delta(egg),-1.6,2.2)
# 2. protect joints in the girth shapes
jm=lib.joint_mask(co)
for k in("bust","waist","hips"):
    d=lib.key_co(body,k)-co; lo,hi=body.data.shape_keys.key_blocks[k].slider_min,body.data.shape_keys.key_blocks[k].slider_max
    lib.set_key(body,k,d*jm[:,None],lo,hi)
# 3. calibrate
m=lib.Meter(body)
etop=lib.basis(egg)[:,2].max(); edz=(lib.key_co(egg,"height")-lib.basis(egg))[:,2].max()
ht=lambda v: etop+edz*v.get("height",0)
base=m.measure({},ht); K=["height","shoulders","bust","waist","hips"]
J={k:{q:m.measure({k:1.0},ht)[q]-base[q] for q in K} for k in K}
lin={k:(m.measure({k:2.0},ht)[k]-base[k], base[k]-m.measure({k:-1.0},ht)[k]) for k in K}
print(json.dumps({"base":{k:round(v,2) for k,v in base.items()},"J":{k:{q:round(x,3) for q,x in r.items() if abs(x)>0.01} for k,r in J.items()},"lin":{k:[round(a,2),round(b,2)] for k,(a,b) in lin.items()}}))
json.dump({"base":base,"J":J},open("/tmp/claude-0/av/cal.json","w"))
# drivers (own-key linear, Blender-side)
root=bpy.data.objects["Avatar"]
for ob in (body,egg):
    for fc in ob.data.shape_keys.animation_data.drivers:
        n=fc.data_path.split('"')[1]; b=base[n]; j=J[n][n]; fc.modifiers[0].coefficients=(-b/j,1.0/j)
root["height_cm"]=round(base["height"],1)
# 4. renders: before/after height at +1.8 and -1.4
lib.setup_render(None)
for ob in (body,egg):
    for fc in ob.data.shape_keys.animation_data.drivers: fc.mute=True
def setv(v):
    for ob in(body,egg):
        for kb in ob.data.shape_keys.key_blocks[1:]: kb.value=v.get(kb.name,0)
R="/tmp/claude-0/av/r"
import os; os.makedirs(R,exist_ok=True)
setv({}); lib.shot(R+"/h_base.png",0)
setv({"height":1.8}); lib.shot(R+"/h_tall.png",0); lib.shot(R+"/h_tall_side.png",90)
setv({"height":-1.4}); lib.shot(R+"/h_short.png",0)
# old tall for comparison
kb=body.data.shape_keys.key_blocks["height"]; new=lib.key_co(body,"height")
kb.data.foreach_set("co",(co+old_h).ravel()); body.data.update()
egg.data.shape_keys.key_blocks["height"].value=0
ed=lib.key_co(egg,"height").copy()
setv({"height":1.8}); egg.data.shape_keys.key_blocks["height"].value=0
eb=lib.basis(egg); ek=egg.data.shape_keys.key_blocks["height"]; ek.data.foreach_set("co",(eb+np.array([0,0,(1.585-0.15)*0.10])).ravel()); egg.data.update(); ek.value=1.8
lib.shot(R+"/h_tall_old.png",0)
kb.data.foreach_set("co",new.ravel()); ek.data.foreach_set("co",ed.ravel()); body.data.update(); egg.data.update()
setv({})
for ob in (body,egg):
    for fc in ob.data.shape_keys.animation_data.drivers: fc.mute=False
bpy.ops.wm.save_as_mainfile(filepath="/tmp/claude-0/av/mannequin_v4.blend")
