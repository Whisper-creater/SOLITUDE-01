"""Read-only B09 collision diagnostics. Run in background after opening B09_Meteor.blend."""
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from collections import defaultdict
import time, bpy, hashlib, json, numpy as np

s = bpy.context.scene
src = Path(bpy.data.filepath)
assert bpy.app.background and src.name == 'B09_Meteor.blend'
t0 = time.monotonic()
out = Path(__file__).resolve().parents[2] / 'renders/B09/clearance.json'
data = {'file':src.name, 'sha256':hashlib.sha256(src.read_bytes()).hexdigest(), 'units':'m',
        'sampling':'Whole frames. Evaluated viewport geometry, all render-visible solids. No shutter, halo, sky, nocturne or optical echo.',
        'camera_method':'Bounding spheres then nearest triangle on evaluated meshes, curves and type. Distance to lens centre, at frame sample.',
        'shard_method':'BVH triangle intersections. Gap estimate by sampling evaluated incoming vertices against target surface, an upper bound where disjoint. station = rotating assembly without plate. Other parts use a conservative sphere screen then BVH.',
        'separation_method':'Test main pressure shells of all ten bays and released strut against other shells and station solids. Exclude decorative seam debris. Projection bound is the smallest common interval along body axes; distinct from exact penetration.'}
R = s.objects['CTRL · Annulus']
target = s.objects['01  /  Present • lock 41']
incoming = s.objects['M09 • incoming']
strut = s.objects['Strut 07 / separation']
pivots = [o for o in R.children if o.name.startswith('Break  /')]
solid = lambda o:o.type in ('MESH','CURVE','FONT','SURFACE')
attached = {o for o in s.objects['CTRL · Station'].children_recursive if solid(o)}
fixed = {o for o in target.children_recursive if solid(o)}
moving = {incoming}
walls = {o for o in attached - fixed if not o.name.startswith('Fracture')}
unit = {o:p.name.split(' /  ')[-1] for p in pivots+[strut] for o in p.children_recursive if o in walls}
chambers = [o for o in unit if o.name.startswith('Pressure cell')]
assert len(chambers) == 10, len(chambers)
def coll(tag):
    return {o for c in s.collection.children if c.name.startswith(tag+' ') for o in c.all_objects if solid(o)}
rocks = coll('08') | {o for o in coll('11') if o.name.startswith('Talus')} | {o for o in coll('14') if o.name.startswith('Infall')}
spray = {o for o in coll('15') - attached if not o.name.startswith('Ionisation')}
spray.update(o for o in coll('14') if o.name.startswith('Luminous scale'))
groups = dict(station=walls, plate=fixed, shard=moving, fracture=attached-fixed-walls, rocks=rocks, ejecta=spray | {o for o in coll("14") if o.name.startswith("M09 • spall")})
data['objects'] = {k:len(v) for k,v in groups.items()}
data['bays'] = {o.name:unit[o] for o in chambers}
print(data['objects'],data['bays'],flush=True)
geom = {}
def shapes(o):
    if o not in geom:
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        if mesh:
            mesh.calc_loop_triangles()
            geom[o] = [v.co.copy() for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles]
            ev.to_mesh_clear()
        else:
            geom[o] = ([],[])
    return geom[o]
def world(o):
    if o not in current:
        v,tri = shapes(o)
        m = o.matrix_world.copy()
        verts = [m@p for p in v]
        current[o] = verts, BVHTree.FromPolygons(verts,tri,all_triangles=True) if tri else None
    return current[o]
def bounds(o):
    if o not in centers:
        a = o.bound_box
        centers[o] = (V(a[0])+V(a[6]))*.5
    return o.matrix_world @ centers[o],o.dimensions.length*.5
def camera(near,p):
    best = 1e30
    hit = None
    for low,ob in sorted(near,key=lambda t:t[0]):
        if low > best:
            break
        tree = world(ob)[1]
        if tree is not None:
            d = tree.find_nearest(p)[3]
            if d is not None and d < best:
                best,hit = d,ob.name
    if hit:
        return [round(best,4),hit]
def basis(o):
    if o not in axes:
        # For each pressure arc, longitudinal, radial and circumferential axes.
        m=o.matrix_world.to_3x3()
        if o.name.startswith(('Pressure cell','Outer cladding','Insulated deck')):
            v=centers[o].copy()
            v.x=0
            x=V((1,0,0))
            rows=[m@a for a in [x,v,x.cross(v)]]
        else:
            rows=[v.copy() for v in m.col]
        axes[o]=np.array([tuple(v.normalized()) for v in rows])
    return axes[o]
def depth(a,b):
    u,v=basis(a),basis(b)
    cross=np.cross(u[:,None],v[None,:]).reshape(-1,3)
    cross=cross[np.linalg.norm(cross,axis=1)>.001]
    cross=cross/np.linalg.norm(cross,axis=1)[:,None]
    axis=np.concatenate((u,v,cross)).T
    x,y=[np.asarray(world(o)[0])@axis for o in (a,b)]
    return round(float(np.min(np.minimum(x.max(0),y.max(0))-np.maximum(x.min(0),y.min(0)))),4)
def check_split():
    found=[]
    for a in chambers+[o for o in unit if o.name.startswith('Lift.')]:
        c,d=box[a]
        for ob,(q,r) in box.items():
            if unit[a]==unit.get(ob) or (c-q).length>d+r:
                continue
            if ob in chambers and a in chambers and a.name<ob.name:
                continue
            tree=world(ob)[1]
            if tree and world(a)[1].overlap(tree):
                span=depth(a,ob)
                if span>.01:
                    found.append([span,unit[a],a.name,unit.get(ob,'fixed'),ob.name])
    return sorted(found,reverse=True)
def merge(obs):
    verts=[];tri=[];label=[]
    for ob in obs:
        vs=world(ob)[0]
        n=len(verts)
        for t in shapes(ob)[1]:
            tri.append(tuple(i+n for i in t))
            label.append(ob.name)
        verts.extend(vs)
    return BVHTree.FromPolygons(verts,tri,all_triangles=True),label
def panel_fast(f,ref):
    # Ring geometry remains rigid from F250 to F385, before the first split.
    loc,found=ref
    mat=loc @ R.matrix_world.inverted()
    pts=[]
    tri=[]
    for ob in sorted(moving,key=lambda a:a.name):
        n=len(pts)
        tri.extend(tuple(i+n for i in t) for t in shapes(ob)[1])
        pts.extend(mat@v for v in world(ob)[0])
    tree=BVHTree.FromPolygons(pts,tri,all_triangles=True)
    results={'centers':round((target.matrix_world.translation-incoming.matrix_world.translation).length,4)}
    for k,(dest,labels) in found.items():
        hits=sorted({labels[j] for i,j in tree.overlap(dest)})
        d,name=min((p[3],labels[p[2]]) for v in (pts if f>=383 else pts[::200]) for p in [dest.find_nearest(v)])
        results[k]=dict(gap=0 if hits else round(d,4),nearest=name,intersections=hits)
    # Station parts outside the rotating assembly can move independently.
    # Reject distant parts by conservative bounds, testing any possible contacts.
    wc=incoming.matrix_world.translation
    wpt=[v for ob in sorted(moving,key=lambda a:a.name) for v in world(ob)[0]]
    radius=max((v-wc).length for v in wpt)
    worldtree=None
    hits=[]
    low=1e20
    for ob in remainder:
        c,r=bounds(ob)
        d=(c-wc).length-r-radius
        low=min(low,d)
        if d>0:
            continue
        if worldtree is None:
            worldtree=BVHTree.FromPolygons(wpt,tri,all_triangles=True)
        bvh=world(ob)[1]
        if bvh and worldtree.overlap(bvh):
            hits.append(ob.name)
    results['non_rotating']={'sphere_lower_bound':round(low,4),'intersections':sorted(hits)}
    return results

s.frame_set(385)
centers={}; current={}; axes={}
ring = {o for o in R.children_recursive if o in walls}
remainder=walls-ring
ref=R.matrix_world.copy(),dict(plate=merge(fixed),station=merge(ring))
print('rig',len(ring),time.monotonic()-t0,flush=True)
shot=defaultdict(dict)
panel={};split={};per_frame={}
for f in list(range(250,433))+list(range(1,250)):
    s.frame_set(f)
    cam=s.camera
    pos=cam.matrix_world.translation
    current={}; axes={}
    if 250<=f<=385:
        panel[f]=panel_fast(f,ref)
        if f>=383 or panel[f]['station']['intersections'] or panel[f]['plate']['intersections']:
            print('PANEL',f,panel[f],flush=True)
    if 385<=f<=420:
        box={o:bounds(o) for o in walls}
        split[f]=check_split()
        if f%4==0 or f==385:
            print('SPLIT',f,len(split[f]),split[f][:4],flush=True)
    by_category={}
    for k,obs in groups.items():
        near=[((c-pos).length-r,o) for o in obs if not o.hide_render for c,r in [bounds(o)] if r>1e-6]
        n=camera(near,pos)
        if n:
            by_category[k]=n
            entry=[*n,f]
            shot[cam.name][k]=min(shot[cam.name].get(k,entry),entry)
    per_frame[f]=dict(cam=cam.name,near=by_category)
    if f%48==0:print(f,round(time.monotonic()-t0,2),flush=True)
data['summary']={
    'camera_min_m_object_frame':min(entry for v in shot.values() for entry in v.values()),
    'camera_frames':len(per_frame),
    'first_contact':{k:next((f for f,row in panel.items() if row[k]['intersections']),None) for k in ('plate','station','non_rotating')},
    'pressure_cell_pairs':[f for f,rows in split.items() if any(a.startswith('Pressure cell') and b.startswith('Pressure cell') for v,u,a,w,b in rows)],
    'last_structural_contact_frame':max((f for f,rows in split.items() if rows),default=None),
    'fracture_columns':['projection_overlap_m','source_group','source','target_group','target'],
}
print(data['summary'],flush=True)
data.update(shot_minima_m_object_frame=shot,shard=panel,fracture=split,
            camera=dict(sorted(per_frame.items())),runtime_s=round(time.monotonic()-t0,2))
assert data['sha256']==hashlib.sha256(src.read_bytes()).hexdigest(), 'Master changed while checking. Run again.'
out.write_text(json.dumps(data,indent=1,ensure_ascii=False),encoding='utf8')
for k,v in shot.items():print(k,v,flush=True)
print('Completed',data['runtime_s'],flush=True)
