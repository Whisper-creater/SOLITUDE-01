"""Disconnect ten bays, retain primary rotor and send the fracture along the tangent."""
rng=random.Random(86418)
def center(o):
 return o.matrix_local@(sum((V(v) for v in o.bound_box),V())*.125)
bpy.context.view_layer.update()
hit=platePos(385)
outward=polar(alpha+rad(192))
along=X.cross(outward)
sectors={}
members=list(R.children)
# Local origin and rigid basis are kept separate so each bay tumbles around its mass.
layout=[(37,38),(39,),(40,),(41,),(42,),(43,44,45,46)]
motion=[(-21,-15,39,-22),(21,-3,22,-57),(54,-3,73,-85),(82,12,35,166),(45,30,50,130),(13,84,92,-58)]
for i,(inds,(dx,dt,dr,tw)) in enumerate(zip(layout,motion)):
 name='Break  /  '+','.join(str(n) for n in inds)
 cp=polar(rad(7.5*(sum(inds)/len(inds)+.5)))*95
 piv=obj(name,None,burst,R,cp)
 ref=obj(name+' • seat',None,burst,piv,-cp)
 for idx in inds:sectors[idx]=ref
 ax=V([(1,.17,-.2),(.8,-.5,.4),(.43,.66,.8),(-.7,.54,.7),(.84,.24,-.3),(.77,-.48,.26)][i]).normalized()
 launch=385
 vel=(X*dx+along*dt+outward*dr)/(420-launch)
 for f in (385,386,389,393,397,420,433):
  u=max(0,(f-393)/27)
  offset=spin(f).inverted()@(vel*(f-launch))
  pose(piv,cp+offset,Q(ax,rad(tw)*u),f)
 linear(piv)
for o in members:
 if o==plate:continue
 if o.name=='Spoke 07':
  # The strut tears off by its root.
  p=obj('Strut 07 / separation',None,burst,R,polar(-pi/4)*52)
  ref=obj('Strut 07 / local',None,burst,p,-polar(-pi/4)*52);o.parent=ref
  for f in (386,387,390,393,398,420,433):
   v=(f-386)/34;pose(p,polar(-pi/4)*52+spin(f).inverted()@(X*(-82)+outward*38+along*18)*v,Q(V((1,-.8,0)).normalized(),rad(76)*max(0,(f-393)/27)),f)
  linear(p);continue
 if o.type!='MESH':continue
 coord=center(o)
 if coord.y**2+coord.z**2<73**2:
  continue
 sector=int((atan2(coord.z,coord.y)%(2*pi))/(pi/24))%48
 if sector in sectors:o.parent=sectors[sector]
for ob in members:
 if ob.name.startswith('Stator') and abs(atan2(ob.location.z,ob.location.y)+pi/4)<.1:ob.parent=D.objects['Strut 07 / local']
# Splintered ends of conduit and truss. Start hidden inside the seam.
for idx,sign in [(36,1),(37,-1),(38,1),(39,-1),(40,1),(41,-1),(42,1),(43,-1),(46,1),(47,-1)]:
 a=rad((idx+(sign==1))*7.5)
 holder=sectors.get(idx,R)
 basept=polar(a)*95; tangent=X.cross(polar(a))*sign
 for k in range(12):
  p0=basept+X*rng.uniform(-12.5,12.5)+polar(a)*rng.uniform(-8,8)
  v=tangent*rng.uniform(3,14)+X*rng.uniform(-4,4)+polar(a)*rng.uniform(-6,6)
  ob=curve3('Fracture • live conduit',[p0-tangent*1.2,p0+v*.23,p0+v*.7+X*rng.uniform(-2,2),p0+v],rng.choice([ash,metal,rail,hot,dull]),rng.uniform(.09,.51),burst,holder)
  gate(ob,388)
 for k in range(14):
  loc=basept+X*rng.uniform(-13,13)+polar(a)*rng.uniform(-8,8)
  ob=box('Fracture • torn membrane',loc,(rng.uniform(.66,5),rng.uniform(.35,3),rng.uniform(.75,6)),rng.choice([ash,rail,ochre,metal,hot]),burst,holder,Q(X,a+rng.uniform(-.8,.8))@Q(Y,rng.random()))
  gate(ob,387)
# Reusable slivers, incandescent drops and torn hull sheets. All follow ballistic paths.
def chipmesh(mat,k):
 vs=[(-.62,-.4,-.35),(.24,-.48,-.5),(.5,.37,-.26),(-.48,.5,-.39),(-.44,-.44,.28),(.52,-.35,.38),(.5,.5,.55),(-.36,.26,.3)]
 return mesh('Slag | '+str(k),vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
chip=[chipmesh(m,i) for i,m in enumerate((ash,metal,rail,ochre,dull,hot,flare))]
def tear(m):
 bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.5)
 for v in bm.verts:
  v.co.y*=.78+v.co.x*.7;v.co.z*=.78+v.co.x*.7
 me=D.meshes.new('Droplet');bm.to_mesh(me);bm.free();me.materials.append(m);return me
drops=[tear(k) for k in (dull,hot,flare)]
def randunit():
 return V([rng.gauss(0,1) for _ in range(3)]).normalized()
spray=group('15a  |  Molten ejecta',burst)
for i in range(660):
 start=385+int(rng.random()**2*9)
 origin=hit+randunit()*rng.uniform(.4,6)
 # Strong tangential forward cone, weaker counterjet and a scattering of large plates.
 sign=1 if rng.random()<.77 else -1
 length=rng.uniform(1.1,8.8)
 v=(along*sign+outward*rng.gauss(.49,.37)+X*rng.gauss(.21,.39))*length
 if i<190:
  sc=rng.uniform(.6,4.6)*(1.45 if i%11==0 else .7)
  dim=V((sc,sc*rng.uniform(.3,1),sc*rng.uniform(.04,.46)))
  v=v*.64+randunit()*1.62
  me=rng.choice(chip[:5]);orient=Q(randunit(),rng.random()*6)
  axis=randunit();ang=rng.uniform(-.29,.29)
 else:
  radx=.13+1.19*rng.random()**4
  if i%6==0:radx*=1.45
  dim=V((max(1.2*radx,length*rng.uniform(.36,1.36)),radx,radx))
  me=rng.choice([drops[0],drops[1],drops[1],drops[2]])
  orient=v.to_track_quat('X','Z');axis=Z;ang=0
 o=obj('Spall' if i<190 else 'Luminous melt',me,spray)
 if i>=190:silent(o)
 gate(o,start)
 for f in (start,start+2,start+19,start+39,start+49):
  u=f-start
  pose(o,origin+v*u,Q(axis,ang*u)@orient,f)
  o.scale=dim*(1 if i<190 else max(.04,1-u/48));key(o,f,'scale')
 linear(o)
# Curled filaments caught in the same jet, each with a bright leading droplet.
for i in range(28):
 sign=1 if i%5 else -1
 vel=along*rng.uniform(2.4,6.2)*sign+outward*rng.uniform(.1,3.2)+X*rng.uniform(-1,1.5)
 axis=randunit()
 co=[vel*(j/16)+axis*sin(j*.29)*.115 for j in range(17)]
 a=curve3('Capillary thread',co,rng.choice([hot,hot,dull]),.012+rng.random()*.014,spray)
 f0=rng.randint(385,390);gate(a,f0)
 head=obj('Coalesced melt',drops[1],spray);gate(head,f0);silent(head)
 for f in (f0,f0+4,f0+13,f0+24,f0+45):
  u=f-f0;fac=min(7.8,u*.53)+.02
  a.location=hit+vel*(u-fac);a.scale=(fac,)*3;key(a,f,'location','scale')
  head.location=hit+vel*u;head.scale=(1.4,1.1,1.1);key(head,f,'location')
 linear(a);linear(head)
light('Rise / 32 ms',burst,hit-X*7,(1,.52,.164),6,[(384,0),(385,66000),(386,250000),(388,66000),(390,20000),(392,40000),(397,7200),(409,1160),(421,0)])
light('Shear / afterglow',burst,hit+X*17+along*14,(1,.26,.042),9,[(384,0),(387,63000),(393,168000),(398,51000),(408,24900),(425,3000)])
# A compact flash core with an additive, soft radial halo in camera space.
def halo(name,par,coll,color,keyframes,loc):
 m=material(name,color)
 t=m.node_tree;ln=t.links.new
 def node(k,x,y):
  n=t.nodes.new('ShaderNode'+k);n.location=x,y;return n
 out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
 c=node('TexCoord',-1100,0);r=node('VectorMath',-880,0);r.operation='DISTANCE';ln(c.outputs['Generated'],r.inputs[0]);r.inputs[1].default_value=(.5,.5,.5)
 fall=node('ValToRGB',-610,0);ln(r.outputs[1],fall.inputs[0]);e=fall.color_ramp.elements;e.remove(e[1])
 for j,(p,y) in enumerate([(0,1),(.026,.8),(.064,.21),(.126,.046),(.28,.006),(.49,0)]):
  a=e.new(p) if j else e[0];a.position=p;a.color=(y,y,y,1)
 em=node('Emission',-130,0);em.inputs[0].default_value=(*color,1)
 k=node('Math',-335,0);k.operation='MULTIPLY';ln(fall.outputs[0],k.inputs[0]);ln(k.outputs[0],em.inputs[1])
 for f,v in keyframes:k.inputs[1].default_value=v;key(k.inputs[1],f,'default_value')
 tr=node('BsdfTransparent',-115,-200);add=node('AddShader',120,0);ln(em.outputs[0],add.inputs[0]);ln(tr.outputs[0],add.inputs[1]);ln(add.outputs[0],out.inputs[0])
 o=obj(name,mesh(name,[(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[(0,1,2,3)],m),coll,par,loc);silent(o);return o
blast=halo('Ionisation',None,burst,(1,.41,.078),[(384,0),(385,26),(386,81),(387,46),(389,9),(393,16),(402,2.6),(419,.1)],hit-X*12)
gate(blast,385,420)
for f,k in [(385,58),(387,163),(391,104),(394,236),(406,187),(420,95)]:blast.scale=(k,k*.74,1);key(blast,f,'scale')

