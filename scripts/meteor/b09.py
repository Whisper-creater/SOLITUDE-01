"""SOLITUDE-01 • Meteor. Build only from the archived B07 camera master."""
from pathlib import Path
import bpy,bmesh,math,sys,random,os,time
import numpy as np
from mathutils import Vector as V, Quaternion as Q, Matrix as M
from math import pi,cos,sin,atan2,sqrt,radians as rad
here=Path(__file__).resolve().parent
root=here.parents[1]
dst=root/'concepts/B09'
out=root/'renders/B09'
D=bpy.data
s=bpy.context.scene
assert bpy.app.background and Path(D.filepath).name=='B07_Motion.blend'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
sys.path.insert(0,str(here))
bpy.context.preferences.filepaths.save_version=0
s.frame_set(1)
s.name='SOLITUDE-01  |  B09 • Meteor'
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
R=s.objects['CTRL · Annulus']; O=R.location.copy()
sky=s.objects['CTRL · Horizon parallax']; debris=s.objects['CTRL · Fragment parallax']
base=s.objects['Distant sky  |  dust lane'].rotation_euler.to_quaternion()
s.timeline_markers.clear()
for ob in (sky,debris):ob.animation_data_clear()
def run(mod):
 path=here/(mod+'.py')
 exec(compile(path.read_text(encoding='utf8'),str(path),'exec'),globals())
def group(name,p=None):
 c=D.collections.new(name);(p or s.collection).children.link(c);return c
def obj(name,data,coll,par=None,pos=(0,0,0)):
 o=D.objects.new(name,data);coll.objects.link(o);o.parent=par;o.location=pos
 if not data:o.empty_display_size=2
 return o
def mesh(name,v,f,m=None):
 a=D.meshes.new(name);a.from_pydata(v,[],f);a.update()
 if m:a.materials.append(m)
 return a
def material(name,rgb,metal=.4,rough=.38,emit=0):
 m=D.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
 t=m.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 for key,val in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*rgb,1)),('Emission Strength',emit)]:b.inputs[key].default_value=val
 m.cycles.emission_sampling='NONE'
 return m
def silent(o):
 o.visible_diffuse=o.visible_glossy=o.visible_shadow=o.visible_transmission=False
def unitbox(m):
 if m.name in cubes:return cubes[m.name]
 bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
 me=D.meshes.new('Machined • '+m.name);bm.to_mesh(me);bm.free()
 me.materials.append(m);cubes[m.name]=me
 return me
cubes={}
def box(n,pos,dim,m,coll,parent=None,rot=None):
 a=obj(n,unitbox(m),coll,parent,pos);a.scale=dim
 if rot:a.rotation_mode='QUATERNION';a.rotation_quaternion=rot
 return a
def key(o,f,*attrs):
 for k in attrs:o.keyframe_insert(data_path=k,frame=f)
def linear(o):
 if not o.animation_data:return
 for layer in o.animation_data.action.layers:
  for st in layer.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
def gate(o,start,end=433):
 for f,hide in [(start-1,True),(start,False),(end,False),(end+1,True)]:
  o.hide_render=o.hide_viewport=hide;key(o,f,'hide_render','hide_viewport')
def spin(f):return Q(X,rad((f-1)*.5))
def polar(a):return Y*cos(a)+Z*sin(a)
def smooth(u):
 t=max(0,min(1,u));return t*t*(3-2*t)
def lerp(a,b,u):return V(a).lerp(V(b),u)
def pose(o,pos,q,f):
 o.rotation_mode='QUATERNION';o.location=pos;o.rotation_quaternion=q
 key(o,f,'location','rotation_quaternion')
def aim(p,t,r=0):return (t-p).to_track_quat('-Z','Y')@Q(Z,rad(r))
def light(n,coll,loc,col,sz,curve):
 d=D.lights.new(n,'POINT');d.shadow_soft_size=sz;d.color=col
 o=obj(n,d,coll,pos=loc)
 for f,k in curve:d.energy=k;key(d,f,'energy')
 linear(d);return o
def curve3(n,co,m,width,col,parent=None):
 d=D.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=width;d.bevel_resolution=1;d.resolution_u=1
 sp=d.splines.new('POLY');sp.points.add(len(co)-1)
 for p,c in zip(sp.points,co):p.co=(*c,1)
 d.materials.append(m);return obj(n,d,col,parent)
metal=material('08  /  Nickel',(.42,.48,.53),.79,.31)
ash=material('08  /  Burnt edge',(.024,.023,.029),.68,.51)
ochre=material('08  /  Ochre alloy',(.71,.31,.072),.73,.32)
ice=material('08  /  Corona',(.14,.55,1),.1,.28,4.4)
hot=material('08  /  Molten', (1,.26,.022),.36,.29,16)
flare=material('08  /  Plasma',(1,.58,.18),.04,.25,58)
dull=material('08  /  Ember',(1,.09,.004),.55,.42,3)
rail=material('08  /  Titanium',(.19,.24,.31),.81,.31)
port=group('13  |  The relay   •   01')
rift=group('14  |  Chondrite')
burst=group('15  |  Contact   •   sheared bays')
cams=group('16  |  Meteor   •   cinematography')
controls=group('17  |  Annulus   •   bearings')
for i,col in enumerate((port,rift,burst,cams,controls)):col.color_tag='COLOR_0'+str([2,5,1,4,3][i])
alpha=rad(-48.75)
plateCenter=polar(alpha)*97.25-X*15.11
# The inspection face is fixed to a single moving bay. Local axes right=-Y, up=Z.
frontQ=M((-Y,Z,-X)).transposed().to_quaternion()
plateQ=Q(X,alpha)@frontQ
def platePos(f):return O+spin(f)@plateCenter
def foil(damage):
 if (here/'panel8.py').exists() and 'stub' not in args:
  from panel8 import make_panel
  return make_panel(port,damage)
 ob=obj('BLOCKOUT • Plate',None,port)
 box('BLOCKOUT',(0,0,.25),(10,9,.5),ochre,port,ob)
 return ob
plate=foil(False);plate.name='01  /  Present • lock 41';plate.parent=R;plate.location=plateCenter
plate.rotation_mode='QUATERNION';plate.rotation_quaternion=plateQ
box('Pressure gasket',(0,0,-.59),(10.38,9.5,1.22),ash,port,plate)
box('Service doubler',(0,0,-.25),(10.64,9.72,.36),metal,port,plate)
for a in plate.children_recursive:gate(a,1,385)
# Mechanical details on the reverse face of the ring.
for k in range(48):
 a=rad(7.5*(k+.5));q=Q(X,a)
 for x,r,depth,w,h,mat in [(14.2,100.2,.6,4,8.4,rail),(14.56,100.2,.18,2.7,7.2,ash),(13.62,91,.7,1,10.6,ochre)]:
  box('Backing • lock',X*x+polar(a)*r,(depth,w,h),mat,controls,R,q)
 for off in (-2.45,0,2.45):
  box('Backing • sensor',X*14.69+polar(a)*100.2+q@Z*off,(.21,2.3,.41),metal,controls,R,q)
 if k%3==0:box('Backing • approach',X*14.09+polar(a)*91,(.34,.96,3.1),ice,controls,R,q)
for k in range(8):
 a=k*pi/4;q=Q(X,a)
 for dz in (-1,1):
  w=1 if k%2==0 else .39
  box('Stator • supply',X*3.61*w+polar(a)*52+q@Z*(dz*1.6*w),(.55*w,60,.55*w),ochre,controls,R,q)
for j in range(48):
 a=2*pi*j/48
 box('Bearing • pawl',X*18.58+polar(a)*16,(.85,3.3,1.35),rail if j%4 else ochre,controls,R,Q(X,a))
 if j%4==0:box('Bearing • latch',X*19.05+polar(a)*16,(.26,1.47,.64),hot,controls,R,Q(X,a))
run('break8')
run("rock")
run('camera8')

run('output8')
