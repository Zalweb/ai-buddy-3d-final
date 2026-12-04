"""Build the two printable AI Buddy shells with FreeCAD's bundled Python.
All dimensions are mm. +Y is rearward. Both clamping faces are at Y=0.
"""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

import FreeCAD as App
import Part
import Mesh
import MeshPart

ROOT = Path(__file__).resolve().parent
V = App.Vector
X, Y, Z = V(1,0,0), V(0,1,0), V(0,0,1)
doc = App.newDocument("SideAssembly")
doc.Label = "AI Buddy - side assembly"

def cylinder(r, h, start, axis=Z):
    return Part.makeCylinder(r, h, V(*start), axis)

def box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x,y,z))

def ellipsoid(rx, ry, rz, cz):
    m = App.Matrix()
    m.A11, m.A22, m.A33, m.A34 = rx, ry, rz, cz
    return Part.makeSphere(1).transformGeometry(m)

def band(z1, z2):
    return box(-65,-65,z1,130,130,z2-z1)

def rounded_prism(width,height,r,depth):
    # Rounded rectangle in XY, extruded in +Z.
    a,b=width/2,height/2
    p=[V(-a+r,-b),V(a-r,-b),V(a,-b+r),V(a,b-r),V(a-r,b),V(-a+r,b),V(-a,b-r),V(-a,-b+r)]
    s=r/math.sqrt(2)
    mids=[V(a-r+s,-b+r-s),V(a-r+s,b-r+s),V(-a+r-s,b-r+s),V(-a+r-s,-b+r-s)]
    edges=[]
    for i in range(4):
        j=i*2
        if (p[j]-p[j+1]).Length>1e-7:
            edges.append(Part.makeLine(p[j],p[j+1]))
        edges.append(Part.Arc(p[j+1],mids[i],p[(j+2)%8]).toShape())
    return Part.Face(Part.Wire(edges)).extrude(V(0,0,depth))

def port(w,h,r,d,x,y,z,side=False):
    s=rounded_prism(w,h,r,d)
    s.rotate(V(),X,90)
    if side:
        s.rotate(V(),Z,90)
    s.translate(V(x,y,z))
    return s

def rim(profile,axis=Z):
    pts=[V(r,0,z) for r,z in profile]
    return Part.Face(Part.makePolygon(pts+[pts[0]])).revolve(V(),axis,360)

def bosses(shape, locations, z, height, radius=3.2):
    for x,y in locations:
        post=cylinder(radius,height,(x,y,z)).cut(cylinder(1,height,(x,y,z)))
        shape=shape.fuse(post)
    return shape

def ellipse_slab(rx, ry, z, height):
    wire = Part.Wire([Part.Ellipse(V(0,0,z),rx,ry).toShape()])
    return Part.Face(wire).extrude(V(0,0,height))


def enclosure_body():
    outer = ellipsoid(55,45,36,27)
    inner = ellipsoid(52.5,42.5,33.5,27)
    body = outer.common(band(2,60)).cut(inner.common(band(2,57.5)))
    scale = math.sqrt(1 - (25/36)**2)
    floor = ellipse_slab(55*scale-.3,45*scale-.3,0,3)
    floor = bosses(floor,[(x,y) for x in (-18,18) for y in (-10,10)],2.7,8,2.7)
    for y in (-9,-3,3,9,15):
        width = 29 if abs(y)==9 else 38
        floor = floor.cut(rounded_prism(width,2,1,6).translated(V(0,y,-1)))
    body = body.fuse(floor)

    # Each slot ends in a semicircle. Leave 3.2 mm of uninterrupted wall
    # on EACH side of the joint and retain the reference's 3 mm vertical webs.
    for z in (15,20,25,30,35):
        for start,end in ((-20,-3.2),(3.2,30)):
            body = body.cut(port(end-start,2,1,120,-60,(start+end)/2,z,True))
    body = body.cut(port(12,4.5,2.2,34,0,55,12))
    surround = port(15.5,8,3.95,34,0,55,12).cut(ellipsoid(54.35,44.35,35.35,27))
    body = body.cut(surround).cut(cylinder(13,10,(0,0,54)))

    # Perforate the front shell directly so the grille cannot fall out.
    for row in range(-2,3):
        for col in range(max(-2,-2-row),min(2,2-row)+1):
            x = (col + row*.5)*7.1
            z = 27 + row*7.1*math.sqrt(3)/2
            body = body.cut(cylinder(1.25,32,(x,-58,z),Y))
    groove = cylinder(18,32,(0,-58,27),Y).cut(cylinder(17.5,32,(0,-58,27),Y))
    body = body.cut(groove.cut(ellipsoid(54.55,44.55,35.55,27)))
    return screw_stations(body,outer,31,12)


def screw_stations(shell, outer, offset, z):
    # A flat-backed rear well takes an M2 x 6 plastic thread-former. The
    # front pilot is blind. Lateral ribs carry clamp load into the sidewall.
    for sign in (-1,1):
        x = sign*offset
        tube = cylinder(4,60,(x,-8,z),Y)
        x0 = x if sign>0 else -58
        rib = box(x0,-8,z-1.25,58-offset,16,2.5)
        shell = shell.fuse(tube.fuse(rib).common(outer))
        shell = shell.cut(cylinder(.85,6,(x,0,z),-Y))
        shell = shell.cut(cylinder(1.2,2.3,(x,0,z),Y))
        shell = shell.cut(cylinder(2.5,55,(x,2.3,z),Y))
    return shell


def collar():
    profile = [(12.4,59.6),(24,59.6),(24,61.4),(23.4,61.8),
               (15,61.8),(15,61.9),(14.6,62)]
    for i in range(4):
        z = 62+i*1.05
        if i:
            profile.append((14.6,z))
        profile.extend([(15,z+.25),(15,z+.52),(14.6,z+.78)])
    profile.extend([(14.6,66.14),(15,66.29),(15,66.4),(22.4,66.4),
                    (22.4,68.4),(12.4,68.4)])
    return rim(profile)


def enclosure_head():
    outer = ellipsoid(46,42.5,40,101.8)
    inner = ellipsoid(43.5,40,37.5,101.8)
    head = outer.common(band(68,134.5)).cut(inner.common(band(70.5,134.5)))
    head = head.cut(cylinder(12.5,6,(0,0,66)))
    scale = math.sqrt(1-((134.5-101.8)/40)**2)
    rx = 46*scale
    crown = rim([(0,134.3),(rx,134.3),(rx+.12,135.05),(rx-.8,136.5),
                 (rx-2.1,137.85),(rx-2.7,138),(rx-5,138),(rx-5.6,137.7),
                 (rx-6.4,136.7),(0,136.7)])
    matrix = App.Matrix()
    matrix.A22 = 42.5/46
    head = head.fuse(crown.transformGeometry(matrix))
    ear_profile = [(0,32),(22.92,32),(23.08,36),(24.45,40.6),
                   (24.7,41.2),(24.7,46.1),(24.25,46.65),(20.9,46.65),
                   (20.6,47.1),(20.6,48.55),(20.2,48.95),(13.4,48.95),
                   (13.1,49.15),(13.1,49.75),(12.8,50),(0,50)]
    for sign in (-1,1):
        ear = rim(ear_profile)
        ear.rotate(V(),Y,sign*90)
        ear.translate(V(0,0,100))
        # Hollow the stepped moulding, leaving a continuous skin across its root.
        pocket = rim([(0,24),(20.8,24),(20.8,43.9),(18,43.9),
                      (18,46.1),(10.5,46.1),(10.5,47.3),(0,47.3)])
        pocket.rotate(V(),Y,sign*90)
        pocket.translate(V(0,0,100))
        head = head.fuse(ear.cut(inner)).cut(pocket)
    for i,z in enumerate((90,96.2,102.4,108.6,114.8,121,126)):
        w = 9 if i==6 else 21.05
        for sign in (-1,1):
            head = head.cut(port(w,2.2,1.08,48,sign*(.95+w/2),52,z))
    head = head.fuse(cylinder(6.2,11,(0,-42.5,119),Y).cut(inner))
    head = head.cut(cylinder(4.5,25,(0,-50,119),Y))
    head = head.cut(port(28,17,.7,28,0,-28,92))
    for x,z in ((-14,107),(14,107),(-16,82),(16,82)):
        post = cylinder(2.4,26,(x,-51,z),Y).common(outer)
        head = head.fuse(post.cut(cylinder(.95,23,(x,-46,z),Y)))
    return screw_stations(head,outer,23,76)


def one_solid(shape, name):
    refined = shape.removeSplitter()
    if len(refined.Solids)!=1 or not refined.isValid():
        raise ValueError(f"{name}: invalid shape or {len(refined.Solids)} solids")
    return refined.Solids[0]


def build():
    print("Building body",flush=True)
    body = enclosure_body()
    print("Building head",flush=True)
    head = enclosure_head()
    print("Joining shells",flush=True)
    whole = one_solid(body.fuse(collar()).fuse(head),"assembled skin")
    objects = []
    with TemporaryDirectory() as temp:
        stage = Path(temp)
        for name,start,rotation in (("Front",-65,-90),("Rear",0,90)):
            shape = one_solid(whole.common(box(-65,start,-1,130,65,141)),name)
            obj = doc.addObject("Part::Feature",name)
            obj.Label, obj.Shape = name+" shell",shape
            objects.append(obj)
            # Rotate about X so both mating faces touch the print bed at Z=0.
            posed = shape.copy()
            posed.rotate(V(),X,rotation)
            mesh = MeshPart.meshFromShape(Shape=posed,LinearDeflection=.065,
                                          AngularDeflection=.14,Relative=False)
            mesh.write(str(stage/(name+" - seam down.stl")))
            print(name,len(shape.Faces),mesh.CountFacets,flush=True)
        doc.recompute()
        doc.saveAs(str(stage/"AI Buddy - side assembly.FCStd"))
        Part.export(objects,str(stage/"AI Buddy - side assembly.step"))
        for obj in objects:
            mesh = Mesh.Mesh(str(stage/(obj.Name+" - seam down.stl")))
            assert mesh.isSolid() and mesh.countComponents()==1, obj.Name
        for f in stage.iterdir():
            shutil.copyfile(f,ROOT/f.name)


if __name__=="__main__":
    build()

