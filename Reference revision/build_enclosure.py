"""Build the monochrome AI Buddy enclosure from the four enclosure references.
Run with FreeCAD/bin/python.exe build_enclosure.py or execute in FreeCAD.
Dimensions are in mm. X is lateral, +Y is rearward and +Z is upward.
"""
from pathlib import Path
import math
import FreeCAD as App
import Part

V = App.Vector
ROOT = Path(__file__).resolve().parent
doc = App.newDocument("AI_Buddy_Reference")
doc.Label = "AI Buddy Enclosure - Reference revision"
parts = []
X, Y, Z = V(1,0,0), V(0,1,0), V(0,0,1)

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

def add(label, shape):
    refined = shape.removeSplitter()
    if refined.isValid():
        shape = refined
    if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError((label, len(shape.Solids)))
    obj = doc.addObject("Part::Feature","ShellPart")
    obj.Label, obj.Shape = label, shape
    parts.append(obj)
    print(label, round(shape.Volume), flush=True)
    return shape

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

def ring(ro,ri,z,h):
    return cylinder(ro,h,(0,0,z)).cut(cylinder(ri,h,(0,0,z)))

def rim(profile,axis=Z):
    pts=[V(r,0,z) for r,z in profile]
    return Part.Face(Part.makePolygon(pts+[pts[0]])).revolve(V(),axis,360)

def bosses(shape, locations, z, height, radius=3.2):
    for x,y in locations:
        post=cylinder(radius,height,(x,y,z)).cut(cylinder(1,height,(x,y,z)))
        shape=shape.fuse(post)
    return shape

body_out=ellipsoid(55,45,36,27)
body_in=ellipsoid(52.5,42.5,33.5,27)
body=body_out.common(band(2,60)).cut(body_in.common(band(2,57.5)))
scale=math.sqrt(1-((2-27)/36)**2)
def ellipse_slab(rx,ry,z,h):
    wire=Part.Wire([Part.Ellipse(V(0,0,z),rx,ry).toShape()])
    return Part.Face(wire).extrude(V(0,0,h))
foot=ellipse_slab(55*scale-.3,45*scale-.3,0,2)
foot=foot.fuse(ellipse_slab(55*scale-1,45*scale-1,2,1).common(body_in))
foot=bosses(foot,[(-18,-10),(18,-10),(-18,10),(18,10)],2.7,8,2.7)
fixings=[(-25,-16),(25,-16),(-25,16),(25,16)]
for x,y in fixings:
    foot=foot.cut(cylinder(1.15,5,(x,y,0))).cut(cylinder(2.2,1,(x,y,0)))
    # Tabs join the inner surface above the split.
    sx=1 if x>0 else -1
    tab=box(x-2.8 if sx>0 else x-17,y-3,3.1,19.8,6,4)
    tab=tab.common(body_out).cut(cylinder(.9,5,(x,y,3)))
    body=body.fuse(tab)
for y in [-12,-6,0,6,12]:
    foot=foot.cut(rounded_prism(38,2,1,5).translated(V(0,y,-1)))
add("Base | vented service plate",foot)
# Retain the five rows shown in the side close-up. Keep their forward
# endpoints aligned with the earlier model, ahead of the rear extension.
for z in (15,20,25,30,35):
    body=body.cut(port(50,2,.55,120,-60,5,z,True))
# Blend the shallow, 8 mm high surround into the original curvature.
# The opening tool extends into the cavity across the entire profile.
usb_opening=port(12,4.5,2.2,34,0,55,12)
surround=port(15.5,8,3.95,34,0,55,12).cut(ellipsoid(54.35,44.35,35.35,27))
body=body.cut(surround).cut(usb_opening)
for x in [-31,31]:
    body=body.cut(cylinder(1.05,25,(x,50,12),-Y))
body=body.cut(cylinder(13,10,(0,0,54)))
# Curved removable grille follows the front wall, with a fine perimeter reveal.
speaker_axis=(0,-56,27)
grille=body.common(cylinder(17.78,28,speaker_axis,Y))
body=body.cut(cylinder(18,28,speaker_axis,Y))
# The dimension drawing specifies nineteen Ø2.5 holes in the main grille.
pitch=7.1
for row in range(-2,3):
    for col in range(max(-2,-2-row),min(2,2-row)+1):
        x=(col+row*.5)*pitch
        dz=row*pitch*math.sqrt(3)/2
        grille=grille.cut(cylinder(1.25,32,(x,-58,27+dz),Y))
# A perforated shoulder panel is visible ahead of the vents in the side view.
# Make the grille in shell coordinates so its face shares the compound curvature.
def flank(tool, angle):
    tool.rotate(V(), Z, angle)
    return tool

shoulder_angle=53
def shoulder_outline(w,h):
    return flank(port(w,h,3.8,29,0,-32,28),shoulder_angle)
shoulder=body.common(shoulder_outline(20.5,28.5))
body=body.cut(shoulder_outline(21,29))
for row in range(-3,4):
    for col in range(-2,3):
        x=(col+(row%2)*.5)*3.6
        z=row*3.5
        if (x/9)**2+(z/13)**2<1:
            drill=cylinder(1.13,32,(x,-62,28+z),Y)
            shoulder=shoulder.cut(flank(drill,shoulder_angle))
add("Body | curved shoulder grille",shoulder)
# Lower control port and a recessed power-symbol pad on the opposite shoulder.
body=body.cut(flank(cylinder(2.5,30,(0,-60,17),Y),-58))
pad=flank(port(13,16,5,30,0,-33,35),-58)
control=body.common(pad)
body=body.cut(flank(port(13.5,16.5,5.25,30,0,-33,35),-58))
symbol=cylinder(3.5,35,(0,-64,35),Y).cut(cylinder(2.7,35,(0,-64,35),Y))
symbol=symbol.cut(box(-1.6,-65,35,3.2,40,6))
symbol=symbol.fuse(port(.85,4,.4,35,0,-30,37.3))
mark=control.common(flank(symbol,-58))
mark.translate(V(.45*math.sin(math.radians(58)),.45*math.cos(math.radians(58)),0))
control=control.cut(symbol).fuse(mark)
add("Body | power symbol insert",control)
# Shallow internal ledges support the removable curved inserts at their perimeters.
inner_liner=body_in.cut(ellipsoid(51.1,41.1,32.1,27))
def backing_lip(outer, pocket):
    return inner_liner.common(outer).cut(pocket)
body=body.fuse(backing_lip(cylinder(19.2,29,speaker_axis,Y),
                           cylinder(16.4,30,speaker_axis,Y)))
body=body.fuse(backing_lip(shoulder_outline(23,31),shoulder_outline(18,26)))
body=body.fuse(backing_lip(flank(port(16,19,5,30,0,-33,35),-58),
                           flank(port(11,14,4,30,0,-33,35),-58)))
add("Body | vented housing",body)
add("Speaker | perforated grille",grille)

neck_profile=[(12.4,60),(24,60),(24,61.4),(23.4,61.8),
              (15,61.8),(15,61.9),(14.6,62)]
for i in range(4):
    z=62+i*1.05
    if i:
        neck_profile.append((14.6,z))
    neck_profile.extend([(15,z+.25),(15,z+.52),(14.6,z+.78)])
neck_profile.extend([(14.6,66.14),(15,66.29),(15,66.4),
                     (22.4,66.4),(22.4,68),(12.4,68)])
add("Neck | flanged bellows collar",rim(neck_profile))

head_out=ellipsoid(46,42.5,40,101.8)
head_in=ellipsoid(43.5,40,37.5,101.8)
head=head_out.common(band(68,134.5)).cut(head_in.common(band(70.5,134.5)))
head=head.cut(cylinder(12.5,6,(0,0,66)))
# The crown has a locating skirt and a shallow dished top, as seen from the rear.
k=math.sqrt(1-((134.5-101.8)/40)**2)
rx,ry=46*k,42.5*k
def elliptical_rim(profile,ratio):
    m=App.Matrix()
    m.A22=ratio
    return rim(profile).transformGeometry(m)
crown=elliptical_rim([(.01,134.56),(rx,134.56),(rx+.12,135.05),(rx-.8,136.5),
                      (rx-2.1,137.85),(rx-2.7,138),(rx-5,138),(rx-5.6,137.7),
                      (rx-6.4,136.7),(.01,136.7)],ry/rx)
crown=crown.fuse(cylinder(.03,2.14,(0,0,134.56)))
# Locating skirt enters the head opening with radial clearance.
top_inner_scale=math.sqrt(1-((134.5-101.8)/37.5)**2)
skirt_rx=43.5*top_inner_scale-.30
skirt_ry=40*top_inner_scale-.30
skirt=ellipse_slab(skirt_rx,skirt_ry,132.3,2.45).cut(
    ellipse_slab(skirt_rx-1.3,skirt_ry-1.3,132.2,2.7))
add("Head | recessed crown lid",crown.fuse(skirt))
for i,z in enumerate([90,96.2,102.4,108.6,114.8,121,126]):
    # Pair the slots around a 1.90 mm web, with a shorter crown pair.
    w=9 if i==6 else 21.05
    for sign in [-1,1]:
        head=head.cut(port(w,2.2,1.08,48,sign*(.95+w/2),52,z))
# Split the head along the curved intersection with an inclined face plane.
def front_half(y):
    clip=box(-65,-120,-80,130,120,160)
    clip.rotate(V(),X,8)
    clip.translate(V(0,y,102))
    return clip
face=head.common(front_half(-26.1))
back=head.cut(front_half(-25.86))
# Conforming raised camera bezel; its rear is buried in the face shell.
# The camera axis at Z119 is 18.5 mm above the OLED opening's upper edge.
face=face.fuse(cylinder(6.2,11,(0,-42.5,119),Y).cut(head_in))
face=face.cut(cylinder(4.5,25,(0,-50,119),Y))
face=face.cut(port(28,17,.7,28,0,-28,92))
# Interior standoffs run from the inner wall to a common mounting plane.
for x,z in [(-14,107),(14,107),(-16,82),(16,82)]:
    post=cylinder(2.4,26,(x,-51,z),Y).common(head_out)
    post=post.cut(cylinder(.95,23,(x,-46,z),Y))
    face=face.fuse(post)
add("Head | camera and display faceplate",face)
for sign in [-1,1]:
    # Cut a circular seat and add concentric, gently bevelled side covers.
    axis=V(sign,0,0)
    back=back.cut(cylinder(23.1,34,(sign*25,0,100),axis))
    profile=[(22.92,25),(23.08,36),(24.45,40.6),(24.7,41.2),(24.7,46.1),
             (24.25,46.65),(20.9,46.65),(20.6,47.1),(20.6,48.55),
             (20.2,48.95),(13.4,48.95),(13.1,49.15),(13.1,49.75),
             (12.8,50),(.01,50),(.01,47.3),(18.2,47.3),(18.2,44.3),
             (21.4,44.3),(21.4,25)]
    cap=rim(profile).fuse(cylinder(.04,2.7,(0,0,47.3)))
    cap.rotate(V(),Y,sign*90)
    cap.translate(V(0,0,100))
    back=back.cut(cylinder(24.8,20,(sign*36,0,100),axis))
    cap=cap.cut(head_in)
    add("Head | "+("right" if sign==1 else "left")+" stepped cover",cap)
add("Head | rear vent shell",back)
doc.recompute()
compound=Part.makeCompound([p.Shape for p in parts])
bb=compound.optimalBoundingBox(False)
assert all(abs(a-b)<.05 for a,b in zip((bb.XLength,bb.YLength,bb.ZLength),(110,90,138))),bb
from tempfile import TemporaryDirectory
import shutil
with TemporaryDirectory() as scratch:
    fcstd=Path(scratch)/"AI Buddy Enclosure - Reference revision.FCStd"
    doc.saveAs(str(fcstd))
    shutil.copyfile(fcstd, ROOT/fcstd.name)
Part.export(parts,str(ROOT/"AI Buddy Enclosure - Reference revision.step"))
print(bb,flush=True)


