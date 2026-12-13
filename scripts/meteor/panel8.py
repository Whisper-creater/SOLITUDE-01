"""Solitude 01 / annulus access hatch and its returned counterpart.
Local +Z faces the reader. All details share panel coordinates and an empty pivot.
"""
import bpy
import random
from math import sin, cos, pi, exp, hypot



def make_panel(collection, damaged=False):
    db = bpy.data
    tag = '01 | Returned · ' if damaged else '01 | Aboard · '
    rng = random.Random(7823 if damaged else 1621)
    root = db.objects.new(tag + 'hatch', None)
    collection.objects.link(root)
    root.empty_display_size = 1.25

    def finish(name, rgb, metal, rough, glow=0, paint=False):
        m = db.materials.new(tag + name)
        m.use_nodes = True
        m.diffuse_color = (*rgb,1)
        t = m.node_tree
        link = t.links.new
        b = next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*rgb,1)
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        b.inputs['Emission Color'].default_value = (*rgb,1)
        b.inputs['Emission Strength'].default_value = glow
        if hasattr(m.cycles,'emission_sampling'):
            m.cycles.emission_sampling = 'NONE'
        if paint and metal < .3:
            b.inputs['Specular IOR Level'].default_value=.145
        if not paint:
            return m
        def node(typ,x,y):
            n=t.nodes.new('ShaderNode'+typ)
            n.location=(x,y)
            return n
        def op(kind,a,c,x,y):
            n=node('Math',x,y); n.operation=kind
            for i,v in enumerate([a,c]):
                if isinstance(v,(int,float)): n.inputs[i].default_value=v
                else: link(v,n.inputs[i])
            return n.outputs[0]
        def noise(coord,scale,x,y,depth=4):
            n=node('TexNoise',x,y); link(coord,n.inputs['Vector'])
            n.inputs['Scale'].default_value=scale
            n.inputs['Detail'].default_value=depth
            n.inputs['Roughness'].default_value=.74
            return n.outputs[0]
        def ramp(source, stops,x,y):
            n=node('ValToRGB',x,y); link(source,n.inputs['Fac'])
            e=n.color_ramp.elements; e.remove(e[1])
            for i,(p,color) in enumerate(stops):
                q=e.new(p) if i else e[0]; q.position=p; q.color=(*color,1)
            return n.outputs[0]
        co=node('TexCoord',-1650,245).outputs['Object']
        fleck=noise(co,17,-1360,350)
        grain=noise(co,65,-1340,-300,2)
        col=ramp(fleck,[(.15,(.32,.33,.34)),(.295,(.062,.046,.031)),
                        (.324,tuple(v*.47 for v in rgb)),(.5,rgb),
                        (.638,tuple(v*1.17 for v in rgb)),(.692,(.39,.365,.33)),
                        (.75,(.79,.76,.72))],-1070,355)
        bump=node('Bump',-330,-340)
        bump.inputs['Strength'].default_value=.29
        bump.inputs['Distance'].default_value=.0045
        link(grain,bump.inputs['Height']); link(bump.outputs[0],b.inputs['Normal'])
        if damaged:
            # Soot creeps from the fractured shell toward an intact middle.
            a=node('VectorMath',-1410,1020); a.operation='ABSOLUTE'; link(co,a.inputs[0])
            sep=node('SeparateXYZ',-1170,1000); link(a.outputs[0],sep.inputs[0])
            xs=op('MULTIPLY',sep.outputs[0],.165,-970,1040)
            ys=op('MULTIPLY',sep.outputs[1],.18,-970,863)
            d=op('MAXIMUM',xs,ys,-760,1040)
            f=noise(co,2.5,-1430,689,7)
            v=op('MULTIPLY',f,.57,-1000,650)
            ash=op('ADD',d,v,-547,985)
            hue=ramp(ash,[(.43,(.94,.88,.86)),(.78,(.83,.78,.71)),(.91,(.36,.32,.29)),
                          (.995,(.013,.02,.025))],-309,1020)
            mix=node('MixRGB',-369,285);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
            link(col,mix.inputs[1]);link(hue,mix.inputs[2]);col=mix.outputs[0]
        link(col,b.inputs['Base Color']);link(col,b.inputs['Emission Color'])
        return m

    orange=finish('Rescue enamel',(.66,.089,.002),.19,.51,.19,True)
    ink=finish('Carbon stencil',(.007,.008,.009),.049,.55,.05,True)
    seal=finish('Graphite gasket',(.015,.019,.022),.33,.64)
    lead=finish('Blasted alloy',(.112,.136,.159),.72,.39,.08,True)
    silver=finish('Brushed edge',(.46,.52,.59),.76,.33,.077)
    bright=finish('Nickel fracture',(.86,.91,.98),.65,.26,.76)
    rust=finish('Primer',(.264,.062,.011),.47,.5,.1)
    dark=finish('Kerf',(.038,.012,.004),.13,.77)
    if damaged:
        coal=finish('Heat oxide',(.035,.029,.022),.67,.52,.018,True)
        ember=finish('Live seam',(1,.115,.003),.19,.49,4.1)
    verts=[]; faces=[]; groups=[]; mats=[]
    def points(seq):
        ids=[]
        for point in seq:
            ids.append(len(verts)); verts.append(tuple(point))
        return ids
    def face(ids,mat):
        if mat not in mats: mats.append(mat)
        groups.append(mats.index(mat));faces.append(tuple(ids))
    def flush(label):
        me=db.meshes.new(tag+label)
        me.from_pydata(verts,[],faces)
        for ma in mats: me.materials.append(ma)
        me.polygons.foreach_set('material_index',groups)
        me.update()
        obj=db.objects.new(me.name,me)
        collection.objects.link(obj);obj.parent=root
        verts.clear(); faces.clear(); groups.clear(); mats.clear()
    def patch(xy,z,mat):
        area=sum(x*y1-y*x1 for (x,y),(x1,y1) in zip(xy,xy[1:]+xy[:1]))
        face(points((x,y,z) for x,y in (xy if area>=0 else xy[::-1])),mat)
    def box(x,y,w,h,c=.01):
        a,b=w*.5,h*.5
        return [(x+u,y+v) for u,v in ((-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),
                                          (a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c))]
    def circle(x,y,r,n=28,phase=0):
        return [(x+r*cos(phase+2*pi*i/n),y+r*sin(phase+2*pi*i/n)) for i in range(n)]
    def loft(profiles,cap,base=None):
        prev=None
        for xy,z,mat in profiles:
            ring=points((x,y,z) for x,y in xy)
            if prev is None:
                if base: face(ring[::-1],base)
            else:
                for i in range(len(ring)):
                    face((prev[i-1],prev[i],ring[i],ring[i-1]),mat)
            prev=ring
        if cap: face(prev,cap)
    def bolt(x,y,r):
        a=rng.uniform(-.4,.4)
        h=.46
        def lev(k,z,mat,n=28):
            return circle(x,y,r*k,n,a),h+r*z,mat
        loft([lev(1.22,-.02,seal),lev(1.22,.035,seal),lev(1.12,.078,lead),
              lev(.98,.09,silver),lev(.79,.09,lead),lev(.74,.01,seal)],seal)
        loft([lev(.78,.05,lead,6),lev(.78,.314,lead,6),lev(.695,.388,silver,6),
                  lev(.32,.388,lead,6),lev(.27,.335,silver,6),lev(.27,.18,seal,6)],seal)
    # Layered chassis. The torn profile is shared by the back and front cuts.
    def outline(w,h):
        return box(0,0,w,h,.55)
    if not damaged:
        loft([(outline(9.77,8.77),0,lead),(outline(10,9),.081,lead),
              (outline(10,9),.176,silver),(outline(9.93,8.93),.226,seal),
              (outline(9.93,8.93),.283,seal),(outline(10,9),.302,silver),
              (outline(10,9),.369,lead),(outline(9.88,8.88),.407,silver),
              (outline(9.73,8.73),.407,seal),(outline(9.69,8.69),.432,rust),
              (outline(9.56,8.56),.46,orange)],orange,lead)
        loft([(outline(9.29,8.29),.461,dark),(outline(9.245,8.245),.461,dark)],None)
        loft([(outline(9.215,8.215),.462,silver),(outline(9.195,8.195),.462,silver)],None)
    else:
        bounds=outline(9.72,8.72)
        edge=[]; radii=[]; rip=0
        for j,(x,y) in enumerate(bounds):
            dx=bounds[(j+1)%8][0]-x; dy=bounds[(j+1)%8][1]-y
            n=int(hypot(dx,dy)/.154)
            for i in range(n):
                u=x+dx*i/n; v=y+dy*i/n
                tear=sum(w*exp(-((u-a)**2+(v-b)**2)/s) for a,b,w,s in
                         [(4.58,-.94,1.24,.83),(-4.64,.06,1.33,1.47),
                          (-3.51,4.22,1.21,.82),(2.3,4.26,.65,.41),(-2.72,-4.3,.75,.8),
                          (4.25,3.8,.45,.39),(-4.5,-3.98,1.23,.76)])
                rip=.57*rip+rng.uniform(-.064,.095)
                r=1-(tear+rip+rng.random()**6*.206)/4.89
                radii.append(r);edge.append((u*r,v*r))
        loft([(edge,.023,coal), (edge,.46,coal)],orange,lead)
        # Folded back insulation around exposed strands of metal.
        rings=[]
        for k,rad,z in [(0,.959,.468),(1,1.015,.512),(2,1.04,.282),(3,1.065,.042),(4,.96,.018)]:
            ring=[]
            for i,(x,y) in enumerate(edge):
                var=1.14-radii[i]
                wave=sin(i*.51)+.5*sin(i*.193)+.34*cos(i*.094)
                q=rad + (rng.uniform(-.011,.021)+var*wave*.074 if k in (1,2,3) else 0)
                zz=z+(rng.uniform(-.027,.025)+wave*var*.28 if k in (1,2,3) else 0)
                if k==1:zz=max(.48,zz)
                ring.append((x*q,y*q,zz))
            rings.append(points(ring))
        for k,(a,b) in enumerate(zip(rings,rings[1:])):
            for i in range(len(a)):
                ma=rng.choices([coal,lead,seal,rust,silver,ember],[13,4,6,2,.9,.39])[0]
                if k==0 and i in (1,8,9,10,32,37,65,66,67,90,91,103,121,122,123,153,178,179,186,203,204,205):
                    hl=[]
                    for h,f in [(i-1,.103),(i,.187),(i,.267+rng.uniform(.02,.23)),(i-1,.139)]:
                        v1=verts[a[h]];v2=verts[b[h]]
                        hl.append(tuple((1-f)*aa+f*bb+(.009 if j==2 else 0) for j,(aa,bb) in enumerate(zip(v1,v2))))
                    face(points(hl),ember)
                face((a[i-1],b[i-1],b[i]),ma)
                face((a[i-1],b[i],a[i]),ma if rng.random()<.54 else coal)
        for j in range(35):
            i=rng.randrange(len(edge))
            a,b=edge[i-1],edge[i];scale=rng.uniform(1.01,1.108)
            folded=rng.uniform(-.49,.88)
            ids=points([(a[0],a[1],.164),(b[0],b[1],.24),
                        (b[0]*scale+rng.uniform(-.17,.17),b[1]*scale,folded),
                        (a[0]*scale,a[1]*scale,folded+.09)])
            face(ids,rng.choice([lead,coal,seal,lead,silver]))
        # Delaminated titanium foil with shorter seams of trapped heat.
        for start,n,lean in [(11,18,.48),(57,20,-.42),(110,19,.38),(154,13,.25),(198,16,-.48)]:
            rows=[]
            for q in range(n):
                i=(start+q)%len(edge)
                tr=sin(pi*q/(n-1))
                x,y=edge[i]
                t=(1-.09*tr)
                z=.462+(.055+.022*cos(i*1.3))*tr
                rows.append(points([(x*t,y*t,z),(x*(t+.013),y*(t+.013),z+.019),
                                    (x*(t+.05),y*(t+.05),z+lean*tr)]))
            for j,(p,q) in enumerate(zip(rows,rows[1:])):
                face((p[0],p[1],q[1],q[0]),ember if j%7 in (1,2) else rust)
                face((p[1],p[2],q[1]),lead if j%3 else coal)
                face((q[1],p[2],q[2]),coal)
    flush('Pressure shell')
    # Shared identity. Paint and groove sit proud of the enamel by millimetres.
    for i in range(4):
        x=-4.28+2.105*i
        top=3.59 if not damaged else (3.08 if i==0 else 3.31)
        slope=.84
        y=1.34
        span=top-y
        start=x if i!=0 else (-3.45 if damaged else -3.91)
        stop=x+1.069
        poly=[(start,y),(stop,y),(min(3.47,stop+span*slope),top),(x+span*slope,top)]
        if i==0:
            poly.append((start,y+(start-x)/slope))
        if i==3:
            poly=[(start,y),(3.36,y),(3.36,y+(3.36-start)/slope)]
        patch(poly,.467,ink)
    # Stencilled zero and flag-cut one, in a bespoke industrial face.
    def zero_half(sgn):
        poly=[(.048,1.415),(.624,1.415),(.991,1.028),(.991,-1.031),(.63,-1.415),
              (.048,-1.415),(.048,-.891),(.36,-.891),(.444,-.793),(.444,.795),
              (.35,.891),(.048,.891)]
        patch([(.154+sgn*x,-2.008+y) for x,y in poly],.468,ink)
    zero_half(1);zero_half(-1)
    patch([(1.561,-1.55),(1.561,-.985),(2.097,-.593),(2.683,-.593),
           (2.683,-2.884),(3.164,-2.884),(3.164,-3.423),(1.531,-3.423),
           (1.531,-2.884),(2.083,-2.884),(2.083,-1.18)],.468,ink)
    # The gouge forks halfway across the hatch. Both copies share the same cuts.
    def groove(x1,y1,x2,y2,width,seed):
        r=random.Random(seed)
        n=85
        yy=[r.uniform(-.136,.136)*width for i in range(n+1)]
        ww=[(max(0,sin(i*pi/n))**.61)*r.uniform(.68,1.19)*width for i in range(n+1)]
        for offset,k,z,ma in [(.0,1.17,.472,dark),(.14,.7,.476,silver),
                              (.29,.337,.479,bright),(-.56,.11,.48,bright)]:
            seq=[]
            for i in range(n+1):
                x=x1+(x2-x1)*i/n;y=y1+(y2-y1)*i/n+yy[i]
                seq.append((x,y+(offset-k)*ww[i],z))
                seq.append((x,y+(offset+k)*ww[i],z))
            p=points(seq)
            for i in range(0,2*n,2):face([p[i],p[i+2],p[i+3],p[i+1]],ma)
    groove(-3.77,-2.495,3.836,2.069,.11,4821)
    groove(-1.841,-1.36,-.316,-.217,.047,1228)
    groove(.52,.025,2.42,.923,.04,3381)
    flush('01 · stencils and split score')
    for sx in (-1,1):
        for sy in (-1,1):
            if damaged and (sx<0 or sy>0):continue
            bolt(sx*(3.91 if damaged else 4.042),sy*(3.44 if damaged else 3.553),.436)
    for side in [-1,1]:
        for y in (-2.594,-1.61,-.62,.36,1.34,2.32):
            if not damaged:
                bolt(side*4.522,y,.084)
        for x in [-3.01,-1.71,-.62,.62,1.71,3.01]:
            if not damaged:bolt(x,side*3.921,.073)
        if not damaged:
            x=2.46*side
            loft([(box(x,-4.152,.907,.638,.076),.371,lead),
                  (box(x,-4.152,.907,.638,.076),.501,lead),
                  (box(x,-4.152,.839,.592,.047),.552,silver)],lead)
            for i in range(-2,3):
                patch(box(x+i*.129,-4.162,.069,.331),.553,seal)
    flush('Restraints')
    # Minute enamel loss and short impact scars. Keep a bare patch along the cut.
    for j in range(950 if damaged else 612):
        x=rng.uniform(-4.634,4.634);y=rng.uniform(-4.091,4.091)
        if damaged and (abs(x)>3.39 or abs(y)>3.3):continue
        if abs(x)+abs(y)>8.32:continue
        delta=abs(y-.618*x+.30)
        w=.008+.048*rng.random()**3
        h=w*(1+rng.random()**5*5)
        if delta<.135:continue
        if delta<.4:w*=1.81
        patch([(x-w,y-h*.14),(x+w*.24,y-h),(x+w,y),(x+w*.12,y+h*.33)],
              .471,rng.choice([dark,rust,silver,lead,seal]))
    # Hairline abrasions follow the service direction.
    dust=random.Random(3317)
    for i in range(155):
        x=dust.uniform(-3.268,3.142);y=dust.uniform(-2.982,2.93)
        dx=dust.uniform(.082,.79)
        dy=dx*dust.uniform(.16,.93)
        r=dust.uniform(.003,.015)
        if i%3==1: dx,dy=dy*.11,dx
        patch([(x,y),(x+dx*.23+r,y+dy*.23-r),(x+dx,y+dy)],.470,
              dust.choice([lead,seal,silver,rust]))
    flush('Patina')
    return root
