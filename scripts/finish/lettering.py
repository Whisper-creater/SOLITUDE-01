"""Original vector title built as small sets of strokes, in film-plane coordinates."""
from math import pi,cos,sin
def bend(x,y,r,a,b,steps=12):
    return [(x+r*cos((a+(b-a)*j/steps)*pi/180),y+r*sin((a+(b-a)*j/steps)*pi/180)) for j in range(steps+1)]
def track(w):
    return bend(w-.36,.64,.36,90,0)+bend(w-.36,.36,.36,0,-90)+bend(.36,.36,.36,-90,-180)+bend(.36,.64,.36,180,90)+[(w-.36,1)]
glyph={
'S':(.74,[[(.718,.92),(.62,.984),(.49,1)]+bend(.286,.756,.244,90,256)+[(.51,.473)]+bend(.456,.24,.24,77,-90)+[(.224,0),(.103,.034),(.017,.092)]]),
'O':(.91,[track(.91)]),
'L':(.645,[[(0,1),(0,0),(.645,0)]]),
'I':(.012,[[(0,1),(0,0)]]),
'T':(.82,[[(0,1),(.82,1)],[(.41,1),(.41,0)]]),
'U':(.816,[[(0,1)]+bend(.36,.36,.36,180,270)+bend(.456,.36,.36,-90,0)+[(.816,1)]]),
'D':(.85,[[(0,0),(0,1)]+bend(.44,.59,.41,90,0)+bend(.44,.41,.41,0,-90)+[(0,0)]]),
'E':(.692,[[(.692,1),(0,1),(0,0),(.692,0)],[(.006,.512),(.566,.512)]]),
'-':(.43,[[(.01,.46),(.421,.46)]]),
'0':(.72,[track(.72),[(.096,.142),(.624,.858)]]),
'1':(.277,[[(0,.804),(.277,1),(.277,0)]]),
'B':(.752,[[(0,0),(0,1)]+bend(.428,.758,.242,90,-90)+[(0,.516)],[(0,.516)]+bend(.494,.258,.258,90,-90)+[(0,0)]]),
'Y':(.842,[[(0,1),(.421,.49),(.842,1)],[(.421,.49),(.421,0)]]),
'N':(.84,[[(0,0),(0,1),(.84,0),(.84,1)]]),
'H':(.82,[[(0,1),(0,0)],[(.82,1),(.82,0)],[(0,.515),(.82,.515)]]),
'C':(.764,[bend(.45,.55,.45,44,180)+bend(.45,.45,.45,180,316)]),
' ':(.47,[])}
def inscribe(text,width,baseline,tracking,weight,material,cam,coll,h=0):
    import bpy
    dx=cam.data.shift_x;dy=cam.data.shift_y
    depth=3.5
    scale=depth*cam.data.sensor_width/cam.data.lens
    total=sum(glyph[g][0] for g in text)+tracking*(len(text)-1)
    H=width/total;start=-width*.5
    v=[];f=[]
    def face(pts):
        f.append(tuple(range(len(v),len(v)+len(pts))))
        for x,y in pts:v.append((scale*(h+dx+start+x*H),scale*(dy+baseline+y*H),-depth))
    for g in text:
        advance,lines=glyph[g]
        for seg in lines:
            r=weight/2
            for j,((x,y),(u,w)) in enumerate(zip(seg,seg[1:])):
                a,b=u-x,w-y;L=(a*a+b*b)**.5
                if L<.00001:continue
                tx,ty=a/L*r,b/L*r
                face([(x-ty,y+tx),(x+ty,y-tx),(u+ty,w-tx),(u-ty,w+tx)])
            for x,y in seg[1:-1]:face(bend(x,y,r,0,330,11))
        start+=H*(advance+tracking)
    me=bpy.data.meshes.new('Letterforms · '+text);me.from_pydata(v,[],f);me.materials.append(material)
    o=bpy.data.objects.new(text,me);coll.objects.link(o);o.parent=cam
    o.visible_shadow=False;o.visible_glossy=False;o.visible_diffuse=False
    return o
