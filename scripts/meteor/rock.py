from mathutils import noise
rng=random.Random(901)
stone=material('Breccia • iron inclusions',(.18,.145,.12),.18,.76)
nt=stone.node_tree
bsr=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
def node(typ,x,y):
 n=nt.nodes.new('ShaderNode'+typ);n.location=x,y;return n
tex=node('TexNoise',-680,0)
tex.inputs['Scale'].default_value=6
tex.inputs['Detail'].default_value=10
tex.inputs['Roughness'].default_value=.71
ramp=node('ValToRGB',-420,180)
for v,col in [(.27,(.015,.013,.016)),(.45,(.064,.053,.05)),(.545,(.23,.183,.14)),(.59,(.42,.39,.33)),(.635,(.12,.095,.08)),(.75,(.61,.56,.49))]:
 e=ramp.color_ramp.elements.new(v);e.color=(*col,1)
bump=node('Bump',-230,-180);bump.inputs['Distance'].default_value=.18
for u,v in [(tex.outputs[0],ramp.inputs[0]),(tex.outputs[0],bump.inputs['Height']),(bump.outputs[0],bsr.inputs['Normal']),(ramp.outputs[0],bsr.inputs['Base Color'])]:nt.links.new(u,v)
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=7,radius=1)
bm.verts.index_update()
verts=[]
for vv in bm.verts:
 d=vv.co.copy()
 r=1+sum(noise.noise(d*k+V((3,2,4)),noise_basis='PERLIN_NEW')*amp for k,amp in [(1.6,.39),(4,.132),(11,.051),(29,.024),(73,.011)])
 verts.append(V((d.x*8.3+d.z*1.7,d.y*6.3,d.z*5.95))*r)
faces=[tuple(v.index for v in face.verts) for face in bm.faces];bm.free()
body=obj('M09 • incoming',mesh('Chondrite',verts,faces,stone),rift)
tip=max(verts,key=lambda v:v.x)
print('TIP',tip,hit,flush=True)
def incoming(f):return hit-tip-X*.46+V((2.5,1.13,-.34))*(f-385)
def tumble(f):return Q(V((.34,.85,.4)).normalized(),rad((f-385)*1.85))
for f in range(249,387):pose(body,incoming(f),tumble(f),f)
linear(body);gate(body,250,385)
light('Cold scatter',rift,(-10,-10,9),(.71,.83,1),6,[(249,0),(250,2200),(384,2200),(385,0)]).parent=body
seeds=[V((rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1))).normalized() for i in range(24)]
groups=[[] for d in seeds]
for fac in faces:
 mid=sum((verts[i] for i in fac),V())
 groups[max(range(len(seeds)),key=lambda i:mid.dot(seeds[i]))].append(fac)
for d,fs in zip(seeds,groups):
 ids={i for fac in fs for i in fac};idx={v:i for i,v in enumerate(ids)}
 cp=sum((verts[i] for i in ids),V())*.72/len(ids)
 edges=set()
 for a,b,c in fs:
  for i,j in ((a,b),(b,c),(c,a)):
   if (j,i) in edges:edges.remove((j,i))
   else:edges.add((i,j))
 ff=[tuple(idx[i] for i in fac) for fac in fs]+[(idx[j],idx[i],len(ids)) for i,j in edges]
 piece=obj('M09 • spall',mesh('Breccia', [verts[i]-cp for i in ids]+[-cp],ff,stone),rift)
 vel=V((-abs(d.x)*1.95-.18,d.y*2+.6,d.z*2-.3))
 for f in (385,386,421):pose(piece,incoming(385)+cp+vel*(f-385),Q(d.cross(X).normalized(),(f-385)*.14),f)
 linear(piece);gate(piece,386)
