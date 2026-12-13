"""Live camera blocking, sky continuity, solar terminator and timed practicals."""
def cam_pose(j,u,f):
 def line(a,b,c,e,l,i=0,k=0):
  p=lerp(a,b,u);return p,aim(p,lerp(c,e,u),i+u*(k-i)),l
 if j==0:return line((-201,-231,15),(-211,-114,26),(-143,-18,0),(-60,0,4),21,-9,2)
 if j==1:
  a=platePos(f);p=a+lerp((-21,-22,4),(-15.9,-8,3.5),u)
  return p,aim(p,a+lerp((0,-7,1),(0,-2,-.6),u),-5+u*7),32
 if j==2:return line((-149,-370,161),(65,-375,83),(5,0,0),(51,0,0),33,8,-7)
 if j==3:return line((295,-53,36),(283,-12,-29),(90,0,7),(87,12,0),22,7,-10)
 if j==4:return line((-351,-709,359),(-725,-719,145),(-14,0,-12),(-28,0,-10),33,-16,3)
 if j==5:
  return line((-192,-497,176),(-115,-371,124),(78,-48,25),(63,-46,27),32,-5,0)
 if j==6:
  a=incoming(f);p=a+lerp((-23,-55,13),(-14,-42,6),u)
  return p,aim(p,a+V((6-4*u,0,-1)),3-6*u),42
 if j==7:
  a=incoming(f);b=platePos(f)
  p=a.lerp(b,.5)+lerp((-40,-185,32),(-19,-65,10),u)
  return p,aim(p,a.lerp(b,.48),-4+5*u),34+4*u
 if j==8:
  p=lerp((130,-120,64),(144,-115,69),u);t=platePos(f)
  if f<385:t=t.lerp(incoming(f),.48)
  else:t+=along*((f-385)*1.18)+V((0,1.12,-1.46))*cos((f-385)*2.49)*math.exp(-(f-385)*.28)
  return p,aim(p,t,2-6*u),40-4*u
 return line((-495,-853,184),(-714,-853,130),(12,0,4),(28,0,5),40,-6,2)
cuts=[1,77,113,181,219,250,293,342,378,392,421]
titles=['Solar skim','The witness','Traverse','Through the rim','Polar crossing','Intersection','Chondrite','Closing','Contact','Angular momentum']
cams8=[];poses={}
for j,name in enumerate(titles):
 a,b=cuts[j],cuts[j+1]-1
 c=obj('%02d  /  '%(j+1)+name,D.cameras.new(name),cams);cams8.append(c)
 c.data.clip_start=.22;c.data.clip_end=5e7
 s.timeline_markers.new(name,frame=a).camera=c
 for f in range(a,b+1):
  u=(f-a)/(b-a)
  p,q,l=cam_pose(j,u,f)
  pose(c,p,q,f);c.data.lens=l;key(c.data,f,'lens')
  poses[f]=(p,q,l,j,u)
  if f>=385:blast.location=hit+(p-hit).normalized()*10;key(blast,f,'location');blast.rotation_mode='QUATERNION';blast.rotation_quaternion=q;key(blast,f,'rotation_quaternion')
 linear(c);linear(c.data)
# Mid-telephoto reverse: at real station scale an optical focus pull is subtle.
s.camera=cams8[0]
for f,n in [(93,'01  /  Relay'),(276,'Drift'),(316,'Tumble'),(366,'01  /  Approach'),(385,'Impact'),(421,'Black'),(426,'Contact opens')]:s.timeline_markers.new(n,frame=f)
for o in list(s.objects):
 if o.name in ['01 Solar skim','02 Traverse','03 Through the rim','04 Orbit']:D.objects.remove(o,do_unlink=True)
# Neutral black photographed with the last camera. Enables F12 at any time.
black=material('08  /  Occlusion',(0,0,0))
t=black.node_tree;em=t.nodes.new('ShaderNodeEmission');em.inputs[1].default_value=0
t.links.new(em.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
cover=box('Shutter  /  17.5 s',(0,0,-1),(3,3,.1),black,cams,cams8[-1]);gate(cover,421);silent(cover)
# Keep the projected system on the same side of the cuts. The sky has its own slow drift.
planet=s.objects['Pelagos | deck and limb'];veil=s.objects['Pelagos | upper haze']
rings=s.objects['E rings  |  plane'];moon=s.objects['Silex  |  terminator']
ns=planet.active_material.node_tree
dot=next(n for n in ns.nodes if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT')
bs=next(n for n in ns.nodes if n.type=='BSDF_PRINCIPLED')
oldE=bs.inputs['Emission Color'].links[0].from_socket
add=ns.nodes.new('ShaderNodeMixRGB');add.blend_type='ADD';add.location=(-80,-470)
ns.links.new(oldE,add.inputs[1]);ns.links.new(bs.inputs['Base Color'].links[0].from_socket,add.inputs[2])
ns.links.new(add.outputs[0],bs.inputs['Emission Color']);add.inputs[0].default_value=.76
bs.inputs['Emission Strength'].default_value=.45
# principal point, centre altitude and radius in fractions of the frame width
sizes=[(.94,.23,.27),(.92,.14,.32),(.88,.29,.275),(.89,.21,.29),(.90,.23,.276),(.94,.16,.31),(.99,.03,.32),(.98,.13,.32),(.96,.13,.32),(.988,.074,.227)]
for f,(p,q,l,j,u) in poses.items():
 x,y,rr=sizes[j]
 w=36/l
 hq=q@Q(Y,rad((u-.5)*[4,3,6,6,4,4,4,3,5,2][j]))
 for o in (sky,debris):
  o.rotation_mode='QUATERNION'
  o.rotation_quaternion=hq@base.inverted()
  o.keyframe_insert('rotation_quaternion',frame=f)
 dist=5300000*sqrt(1+(w*rr)**2)/(w*rr)
 co=base@V(((x-.5)*w,(y-.5)*w*.5625,-1))*dist
 for o in (planet,veil,rings):o.location=co;key(o,f,'location')
 moon.location=base@V((-.34*w,.157*w,-1))*181290/(.056*w);key(moon,f,'location')
 dot.inputs[1].default_value=hq@V((-.70,.661,.285)).normalized();key(dot.inputs[1],f,'default_value')
for o in [sky,debris,planet,veil,rings,moon,ns]:linear(o)
# Cold worklight and a warm solar catch on the diagonal score.
lamp=light('01  /  service bounce',port,(0,0,0),(1,.8,.57),3.1,[(76,0),(77,230),(91,900),(94,1950),(97,950),(112,320),(113,0)])
lamp.parent=plate;lamp.location=(-9,5,8)
# The thin score takes the light twice.
for m in D.materials:
 if not m.name.endswith('Nickel fracture'):continue
 t=m.node_tree;bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 v=bs.inputs['Emission Strength']
 for f,amt in [(84,.41),(91,.74),(93,4.2),(96,.51),(360,.51),(366,3.1),(370,.42)]:
  v.default_value=amt;key(v,f,'default_value')
 linear(t)
