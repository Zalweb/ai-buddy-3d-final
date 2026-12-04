"""Build with FreeCAD 1.1 bundled Python. Dimensions in millimetres. +Y is rear."""
import math
import sys
from pathlib import Path
from itertools import combinations

import FreeCAD as App
import Part
import MeshPart

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT.parent / 'AI Buddy 3D' / 'AI Buddy - Enclosure Rev B fitted.FCStd'
SHELL = ROOT / 'Side assembly' / 'AI Buddy - side assembly.FCStd'
V = App.Vector
X, Y, Z = V(1,0,0), V(0,1,0), V(0,0,1)
if __name__=='__main__':
    import FreeCADGui as Gui
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
old = App.openDocument(str(SRC))
shell_doc = App.openDocument(str(SHELL))
doc = App.newDocument('Fitted')
doc.Label = 'AI Buddy - fitted component assembly'
items = {}
families = {}
colors = {}
printed = {}
shell = {k:shell_doc.getObject(k).Shape.copy() for k in ('Front','Rear')}
palette = {'shell':'e2ded6','plastic':'9da9b1','pcb':'24574f','black':'292e36','metal':'afb6c0',
           'gold':'c79d59','glass':'243d4c','flash':'fff0a5','flex':'bc753f','blue':'375781',
           'rubber':'44464b','red':'a74840','inspect':'77adc3','purple':'67517b'}

def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))

def cyl(r,h,x,y,z,axis=Y):
    return Part.makeCylinder(r,h,V(x,y,z),axis)

def tube(ro,ri,h,x,y,z,axis=Y):
    return cyl(ro,h,x,y,z,axis).cut(cyl(ri,h,x,y,z,axis))

def union(*parts):
    return parts[0].multiFuse(list(parts[1:])).removeSplitter() if len(parts)>1 else parts[0]

def compound(parts):
    return Part.makeCompound(list(parts))

def plate(x,y,z,w,d,h,r=1):
    s=box(x,y,z,w,d,h)
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.YLength>d-.001])

def pose(s,pivot=(0,0,0),target=(0,0,0),axis=Z,angle=0):
    p=s.copy()
    p.translate(-V(*pivot))
    if angle: p.rotate(V(),axis,angle)
    p.translate(V(*target))
    return p

def add(key,label,s,family,color='metal',print_part=False):
    o=doc.addObject('Part::Feature',key)
    o.Label,o.Shape=label,s
    o.addProperty('App::PropertyString','Module','Fit study')
    o.Module=family
    items[key],families[key],colors[key]=o,family,palette[color]
    o.addProperty('App::PropertyString','Finish','Fit study')
    o.Finish=colors[key]
    if print_part: printed[key]=o
    return o

def ref(key,family,color,pivot=(0,0,0),target=(0,0,0),axis=Z,angle=0):
    obj=old.getObject(key)
    return add(key,obj.Label,pose(obj.Shape,pivot,target,axis,angle),family,color)

def screw(key,x,y,z,length,family):
    # M2 pan head, generic unthreaded major-diameter representation.
    s=union(cyl(1,length,x,y-length,z),cyl(1.85,1.35,x,y,z))
    recess=box(x-.28,y+.75,z-1.1,.56,.8,2.2).fuse(box(x-1.1,y+.75,z-.28,2.2,.8,.56))
    return add(key,'M2 x %g | '%length+family,s.cut(recess),family)

def panel_y(x,z,rx,ry,rz,cz):
    return -ry*math.sqrt(max(0,1-(x/rx)**2-((z-cz)/rz)**2))

def face_support(x,z,rad,end,pilot,depth):
    # Anchor projects from the front wall. The outer ellipsoid trims its origin.
    lo=panel_y(x,z,46,42.5,40,101.8)-6
    solid=cyl(rad,end-lo,x,lo,z).common(head_skin)
    return solid.cut(cyl(pilot,depth,x,end-depth,z))

def ell(rx,ry,rz,cz):
    m=App.Matrix()
    m.A11,m.A22,m.A33,m.A34=rx,ry,rz,cz
    return Part.makeSphere(1).transformGeometry(m)

head_skin=ell(46,42.5,40,101.8)
body_skin=ell(55,45,36,27)
diag=V(1,1,1)
for key,color in [('DevKitPCB','pcb'),('DevKitAntenna','metal'),('DevKitHeaders','gold'),('DevKitUSB','metal')]:
    ref(key,'ESP32-S3 controller',color,(-21.5,-2,12.1),(0,23,30.5),diag,-120)
# Horizontal PCB coordinates mapped to an upright board. Components face the front.
for key,color in [('Perfboard','pcb'),('BulkCap','black'),('BulkCapTop','metal'),('ServoCap','black'),
                  ('ServoCapTop','metal'),('LocalCap','black'),('LocalCapTop','metal'),('Ceramic','gold'),('LedSeriesR','blue')]:
    source=old.getObject(key)
    s=pose(source.Shape,(12,6.3,8.65),(0,0,0),diag,-120)
    s.rotate(V(),Z,180)
    s.translate(V(0,11.5,29))
    if key.startswith('ServoCap'):
        s.translate(V(10.16,0,-25.4))
    if key.startswith('BulkCap'):
        s.translate(V(5.08,0,-5.08))
    add(key,source.Label,s,'Power distribution',color)
for key,color in [('AmpPCB','purple'),('AmpTerm','pcb'),('AmpHeader','gold')]:
    ref(key,'MAX98357A amplifier',color,(-26.6,14.1,29.35),(-29.5,-8,28))
for key,color in [('ServoCase','blue'),('ServoEars','blue'),('ServoSpline','metal'),('Horn','black'),('HornHubScrew','metal')]:
    ref(key,'MG90S drive',color,target=(0,0,0))
for key,color in [('UsbInlet','pcb'),('UsbReceptacle','metal')]:
    ref(key,'USB-C inlet',color,target=(0,-8.15,1.55))
for key,color in [('SpeakerRim','metal'),('SpeakerBasket','black'),('SpeakerMagnet','metal')]:
    ref(key,'EK1794 speaker',color,(34.52,-23.39,27),(0,-30.7,27),Z,-53.13010235)
for key,color in [('OledPCB','blue'),('OledGlass','black'),('OledActive','glass'),('OledHeader','gold')]:
    ref(key,'0.96 inch OLED',color,target=(0,-3.4,-4))
for key,color in [('MicPCB','blue'),('MicCan','metal')]:
    ref(key,'INMP441 microphone',color,target=(0,18,.55))
add('MicSeal','Acoustic gasket',tube(3.15,1.25,1.7,0,9,132.6,Z),'INMP441 microphone','rubber')
# LED retained on the internal power carrier, visible during service.
for key,color in [('StatusLed','red'),('LedLeads','metal')]:
    ref(key,'Power distribution',color,(-18,-24.47,81.7),(22.08,9.9,34.92))
for i,(x,y) in enumerate(((-23,-14),(23,-14),(-23,14),(23,14)),1):
    add('Foot'+str(i),'SJ5302 foot '+str(i),cyl(3.95,2.2,x,y,-2.2,Z),'Feet','rubber')

# Camera and USB programmer stack. Camera faces -Y, long PCB dimension along X.
CX,CZ=0,115.8
holes=[(x, CZ+side*11.43) for side in (-1,1) for x in [(i-3.5)*2.54 for i in range(8)]]
def board(w,h,y,d):
    p=plate(-w/2,y,CZ-h/2,w,d,h,1.0)
    return p.cut(compound(cyl(.52,d+1,x,y-.5,z) for x,z in holes))
add('CamBoard','Ai-Thinker ESP32-CAM | 40.5 x 27',board(40.5,27,-18,1.6),'Camera PCB','black')
add('CamShield','ESP32-S shield',plate(-5.8,-16.4,CZ-7,16.5,2.7,14,.65),'Camera PCB','metal')
add('CamSD','microSD socket | stamped cage',box(4.3,-19.55,CZ-5.1,15.3,1.55,12.2).cut(
    box(5.1,-19.28,CZ-4.6,15,.8,11.1)),'Camera PCB','metal')
add('Flash','White flash LED | lens and package',plate(10.15,-19.35,106.75,3.7,1.35,3.3,.24),'Camera PCB','flash')
add('FpcLatch','OV2640 FPC connector and latch',box(-12.4,-20,111.6,3.2,2,9.8),'Camera PCB','black')
add('CamHeaders','Camera header pins',compound(box(x-.25,-18.2,z-.25,.5,9.1,.5) for x,z in holes),'Camera pin headers','gold')
add('CamSpacers','Header insulator strips',compound(box(-10.15,-16.4,CZ+q*11.43-1,20.3,2.2,2).cut(
    compound(box(x-.26,-16.5,z-.26,.52,2.5,.52) for x,z in holes)) for q in (-1,1)),'Camera PCB','black')
add('BaseBoard','ESP32-CAM-MB | plug-in USB programmer',board(40,27,-6.1,1.6),'Programmer','pcb')
sockets=[]
for q in (-1,1):
    s=box(-10.15,-14.1,CZ+q*11.43-1.16,20.3,8,2.32)
    sockets.append(s.cut(compound(box(x-.36,-14.2,z-.36,.72,8.3,.72) for x,z in holes)))
add('MbSockets','CAM-MB | two 8-way sockets',compound(sockets),'Programmer','black')
add('MbUSB','Programmer Micro-USB receptacle',box(14.1,-9.1,CZ-3.8,6.8,3,7.6).cut(
    box(16.3,-8.65,CZ-3.25,5,1.85,6.5)),'Programmer','metal')
add('MbChip','USB-serial bridge and reset switch',compound([box(-5,-8,CZ-2,9.8,1.9,5.1),
    box(-17,-8.7,CZ+4,4,2.6,3)]),'Programmer','black')
for key,color in [('LensSensor','black'),('LensBarrel','black'),('LensGlass','glass')]:
    ref(key,'OV2640 sensor',color,target=(0,0,1))
# Short flex, flat in Z width. The bent neutral line runs from latch to sensor.
path=[(-10.6,-20),(-10.6,-22),(-8.5,-25),(-3.5,-28),(-1.5,-30.4),(-1.5,-32.1)]
def ribbon(path,z,width):
    # 0.18 mm symmetric strip in XY, extruded across the ribbon width.
    wire=Part.makePolygon([V(x,y,z-width/2) for x,y in path])
    offset=wire.makeOffset2D(.09,join=0,fill=True,openResult=False)
    return offset.extrude(V(0,0,width))
add('CamFlex','OV2640 short flex | formed route',ribbon(path,117.2,6.7),'Sensor flex','flex')
flex_length=sum(math.dist(a,b) for a,b in zip(path,path[1:]))

def make_camera_case():
    # Leave 0.4 mm lateral board clearance. Nose stops behind the shell skin.
    front=-20.8
    back=-4.15
    outer=plate(-22.55,front,100.15,45.1,back-front,31.3,2.3)
    tray=outer.cut(plate(-20.65,-18.05,101.95,41.3,18,27.7,.9))
    # Clear the SD cage, lamp, latch and FPC. Leave a bearing land at the PCB edges.
    tray=tray.cut(plate(-19.95,front-1,103,40.1,4.8,25.6,.9))
    # The short formed cable and connector sit inside the nose chamber.
    nose=plate(-14,-35.55,110,22,16.45,16.4,2).cut(plate(-12.95,-33,111,20,15,14.4,1))
    nose=nose.cut(box(-4.72,-36,114.25,9.44,5,9.5))
    nose=nose.cut(cyl(3.95,8,0,-40,119))
    # Annular ledge bears on the sensor package's front corners; barrel projects through.
    bezel=plate(-5.9,-36.5,113.1,11.8,1.3,11.8,1.6).cut(cyl(3.9,2,0,-36.6,119))
    nose=union(nose,bezel)
    flash_channel=tube(3.4,2.15,23.5,12,-43,108.4).common(ell(43,39.5,37,101.8))
    tray=union(tray,nose,flash_channel)
    # Link the frontal shrouds to the rectangular front rim.
    web=plate(-21.5,-21.9,101.2,43,2.05,28.9,2)
    web=web.cut(plate(-13.25,-22.1,110.5,20.7,3,15.5,1))
    web=web.cut(cyl(2.15,4,12,-23,108.4))
    tray=union(tray,web).cut(box(4.05,-19.85,110.45,15.8,2.1,12.7))
    tray=tray.cut(box(18.8,-9.6,111.35,6.5,4.15,8.9))
    # Wires exit the lower edge; USB access is available with the head open.
    tray=tray.cut(box(-5,-11.7,99,10,6.1,4))
    lid=plate(-22.55,back,100.15,45.1,1.85,31.3,2.3)
    # Avoid pressing on tails. Two lid pads limit stack movement at the PCB ends.
    for x in (-18,16):
        lid=union(lid,box(x,-4.5,105,2,.36,20))
    for x in (-23.4,23.4):
        boss=cyl(2.9,11.15,x,-15.3,109.2).cut(cyl(.85,7,x,-11.15,109.2))
        tray=union(tray,boss)
        lid=union(lid,cyl(2.9,1.85,x,back,109.2)).cut(cyl(1.2,3,x,back-.5,109.2))
        screw('LidScrew'+('L' if x<0 else 'R'),x,-2.30,109.2,6,'Cartridge lid fixings')
    # Separate back-access screws clamp flanges against integral front-head bosses.
    for x in (-27,27):
        tab=box(min(x,-21.5) if x<0 else 21.5,-17,112.3,5.5,2.3,5.4)
        tray=union(tray,tab,cyl(2.7,2.3,x,-17,115)).cut(cyl(1.2,4,x,-17.5,115))
        shell['Front']=union(shell['Front'],face_support(x,115,3.3,-17,.85,6.4))
        screw('AnchorScrew'+('L' if x<0 else 'R'),x,-14.7,115,6,'Cartridge head fixings')
    tray=tray.common(ell(43.1,39.6,37.1,101.8)).removeSplitter()
    shell['Front']=shell['Front'].cut(cyl(2.3,35,12,-51,108.4))
    add('CamTray','Camera cartridge | optical tray',tray,'Camera tray','plastic',True)
    add('CamLid','Camera cartridge | screw-on rear lid',lid,'Camera lid','plastic',True)

# Remove obsolete display post ends only inside the original cavity.
inner_head=ell(43.5,40,37.5,101.8)
for x,z in ((-14,107),(14,107),(-16,82),(16,82)):
    shell['Front']=shell['Front'].cut(cyl(2.52,29,x,-51,z).common(inner_head))
make_camera_case()

# OLED pocket and integral reducer. Board screws approach from the open back.
for key in ('OledPCB','OledGlass','OledActive','OledHeader'):
    items[key].Shape=pose(old.getObject(key).Shape,(0,0,96),(0,4,90),Y,180)
oled_face=plate(-15.6,-47,78.1,31.2,16.12,23.8,1.1).common(head_skin)
oled_face=oled_face.cut(plate(-11.5,-48,83.5,23,20,13,1.0))
# Keep the original outside aperture. Add material only inside the original skin,
# overlapping the shell's inside edge at its boundary.
oled_face=oled_face.common(ell(44,40.5,38,101.8))
shell['Front']=union(shell['Front'],oled_face)
for x,z in ((11.85,78.15),(-11.85,101.85)):
    post=cyl(2.05,15.35,x,-43,z).common(ell(44,40.5,38,101.8))
    post=post.cut(box(-13.55,-31.05,80.6,27.1,3.5,19.7))
    post=post.cut(cyl(.66,5,x,-32.65,z))
    shell['Front']=union(shell['Front'],post).cut(cyl(.66,3.0,x,-30.6,z))
    shaft=cyl(.78,4,x,-30.05,z)
    hd=cyl(1.55,1.15,x,-26.05,z)
    add('DisplayScrew'+('L' if x<0 else 'R'),'M1.6 x 4 | display',union(shaft,hd),'Display fixings')
# Shallow pockets clear the lower corners of the upright OLED on the curved inner wall.
shell['Front']=shell['Front'].cut(box(-13.9,-27.9,75.9,27.8,2.05,2.2))
# Relieve the inside face for the square sensor package behind the round barrel.
shell['Front']=shell['Front'].cut(box(-4.72,-35.55,114.25,9.44,4.5,9.5))
# Rear crown rails capture the microphone board on its sides.
shell['Rear']=shell['Rear'].cut(cyl(1.5,9,0,9,132,Z))
for x in (-8.8,6.7):
    rail=box(x,6,130.4,2.1,5.6,4.75)
    rail=rail.cut(cyl(7.64,1.78,0,9,130.9,Z))
    shell['Rear']=union(shell['Rear'],rail)
# Body speaker ring, a separate bolted rear keeper and two rigid frame fixings.
# Seat measured from the CAD rim's forward and rearward planes.
bb=items['SpeakerRim'].Shape.BoundBox
seat,back=bb.YMin,bb.YMax
baffle=tube(22.4,18.3,seat+48,0,-48,27).common(body_skin)
shell['Front']=union(shell['Front'],baffle)
keeper=tube(22.4,20.12,1.85,0,back+.10,27)
for x in (-23.65,23.65):
    shell['Front']=union(shell['Front'],cyl(3,back+.1+45,x,-45,27).common(body_skin)
                         .cut(cyl(.85,7,x,back+.1-7,27)))
    keeper=union(keeper,cyl(3,1.85,x,back+.10,27)).cut(cyl(1.2,3,x,back-.15,27))
    screw('SpkScrew'+('L' if x<0 else 'R'),x,back+1.95,27,6,'Speaker fixings')
add('SpeakerKeeper','Speaker rim clamping ring',keeper,'Speaker keeper','plastic',True)
# Published source geometry gives basket and magnet. Cone, dust cap and terminal lugs
# are appearance references within the documented diameter and depth.
def spin(profile,center):
    pts=[V(r,depth,0) for r,depth in profile]
    return Part.Face(Part.makePolygon(pts+[pts[0]])).revolve(V(),Y,360).translated(V(*center))
add('SpeakerCone','Speaker cone and rolled surround',spin([(0,4.6),(4.5,4.4),(16.3,.6),(17,0),(18,.05),(19,.8),
     (18.9,1.1),(17,.4),(16.4,1),(4.5,4.8),(0,5)],(0,seat,27)),'EK1794 speaker','black')
# The inherited rim and basket are solid keep-out envelopes. Keep their
# measured exterior and open the front and basket around the moving cone.
items['SpeakerRim'].Shape=items['SpeakerRim'].Shape.cut(cyl(18.8,3,0,seat-.5,27))
basket=items['SpeakerBasket'].Shape.cut(Part.makeCone(19.7,11.2,12.6,V(0,-30.3,27),Y))
for angle in range(0,360,60):
    window=box(-4.7,-26.6,37,9.4,6.2,13)
    window.rotate(V(0,0,27),Y,angle)
    basket=basket.cut(window)
items['SpeakerBasket'].Shape=basket
dust_cap=spin([(0,2.5),(1.7,2.85),(3.2,3.7),(4.5,4.45),(4.5,4.7),
               (3.1,3.95),(1.6,3.08),(0,2.75)],(0,seat,27))
items['SpeakerCone'].Shape=union(items['SpeakerCone'].Shape,dust_cap)
add('SpkLugs','Speaker solder terminals',compound(box(x,-22,39,1,4.5,2.1) for x in (12,15)),
    'EK1794 speaker','gold')
for x,z in ((-23,76),(23,76),(-31,12),(31,12)):
    screw('Closure'+str(len(items)),x,2.3,z,6,'Original shell screws')

def check_pairs():
    hits=[]
    # Major diameters intentionally engage the specified thread-forming pilots.
    pilot_owner={'Closure':'Front','InletScrew':'Rear','AmpScrew':'Front','PowerScrew':'Rear',
                 'ServoScrew':'Front','AnchorScrew':'Front','LidScrew':'CamTray',
                 'DisplayScrew':'Front','SpkScrew':'Front'}
    bounds={k:v.Shape.optimalBoundingBox(False) for k,v in items.items()}
    for (na,a),(nb,b) in combinations(items.items(),2):
        if families[na]==families[nb] and families[na]!='Power distribution': continue
        if {na,nb}=={'StatusLed','LedLeads'}: continue
        if any((na.startswith(prefix) and nb==owner) or (nb.startswith(prefix) and na==owner)
               for prefix,owner in pilot_owner.items()): continue
        # The two ribbon ends engage the connector and sensor package.
        if 'CamFlex' in (na,nb) and {na,nb}.intersection(('FpcLatch','LensSensor')): continue
        if not bounds[na].intersect(bounds[nb]):continue
        # Coincident planes have zero intersection volume.
        limits=((bounds[na].XMin,bounds[na].XMax,bounds[nb].XMin,bounds[nb].XMax),
                (bounds[na].YMin,bounds[na].YMax,bounds[nb].YMin,bounds[nb].YMax),
                (bounds[na].ZMin,bounds[na].ZMax,bounds[nb].ZMin,bounds[nb].ZMax))
        if any(min(amax,bmax)-max(amin,bmin)<1e-6 for amin,amax,bmin,bmax in limits): continue
        if (na,nb)==('Front','Rear'):
            # The original shell halves share the Y=0 plane. Only positive-Y additions
            # to the face shell can occupy the rear half, so test that region directly.
            positive=box(-56,.00001,-1,112,46,141)
            common=a.Shape.common(positive).common(b.Shape)
        else:
            common=a.Shape.common(b.Shape)
        v=common.Volume if not common.isNull() else 0
        if v>.015:
            hits.append((na,nb,round(v,3)))
            print('Hit',*hits[-1],flush=True)
    return hits
# Re-use the rear floor to support the vertical power board and edge-mounted controller.
# The power board slides into two bottom sockets and is secured by its lower mounting hole.
shell['Rear']=shell['Rear'].cut(box(-25.65,9.65,7.2,51.3,2.1,4))
for x in (-25.65,21.65):
    ledge=box(x,8.35,2.5,4,4.7,10).cut(box(-25.65,9.65,7.5,51.3,2.1,8))
    shell['Rear']=union(shell['Rear'],ledge)
power_post=box(-3,11.5,2.5,6,6,12).cut(cyl(.85,5,0,11.5,11.22))
shell['Rear']=union(shell['Rear'],power_post)
def reverse_screw(key,x,y,z):
    obj=screw(key,x,y,z,6,'Power board fixings')
    obj.Shape=pose(obj.Shape,(x,y,z),(x,y,z),Z,180)
reverse_screw('PowerScrew',0,9.9,11.22)
# Four narrow rear lands accept thin double-sided insulating pads on bare PCB corners.
for x in (-27,30):
    for z in (18.6,41):
        land=box(x,23.5,z,1.7,30,1.5).common(body_skin)
        if x>0:
            # Move the lands outside the pin rows.
            land=box(32.25,23.5,z,1.5,30,1.5).common(body_skin)
        shell['Rear']=union(shell['Rear'],land)
        px=x if x<0 else 32.25
        add('BoardPad'+str(len(items)), 'Insulating adhesive pad',box(px,23,z,1.5,.5,1.5),'Controller pads','rubber')
# Relief for the reference cable overmold, centered on the fitted receptacle.
shell['Rear']=shell['Rear'].cut(plate(-6.4,37.45,7.4,12.8,16,7.1,.45))
# USB inlet screw pedestals. Upper sections at the curved rear wall are clipped to the skin.
def vertical_screw(key,x,y,z,up=False):
    obj=screw(key,0,0,0,6,key+' fixings')
    obj.Shape=pose(obj.Shape,(0,0,0),(x,y,z),X,-90 if up else 90)
for x in (-8.255,8.255):
    y=29.44306794-5.25
    boss=cyl(2.8,6.25,x,y,2.5,Z).cut(cyl(.85,6,x,y,3,Z))
    shell['Rear']=union(shell['Rear'],boss)
    vertical_screw('InletScrew'+('L' if x<0 else 'R'),x,y,10.35)
# Amplifier on a pair of pillars connected to the inside flank of the front shell.
for x in (-35.85,-23.15):
    y=-4.1
    pillar=cyl(2.3,25.5,x,y,2.5,Z).cut(cyl(.85,5.2,x,y,23,Z))
    shell['Front']=union(shell['Front'],pillar)
    vertical_screw('AmpScrew'+('L' if x<-32 else 'R'),x,y,29.6)
# Servo hangs from its lugs. The screws and pedestals stay on the face half.
for x in (-8.15,19.35):
    hanger=cyl(2.35,4,x,0,44.4,Z)
    arm=box(x-1.75,-8,45.2,3.5,8.2,3.2)
    column=box(x-1.75,-10,45.2,3.5,3.2,13.3)
    shelf=union(hanger,arm,column).cut(cyl(.85,4.1,x,0,44.35,Z))
    shell['Front']=union(shell['Front'],shelf)
    vertical_screw('ServoScrew'+('L' if x<0 else 'R'),x,0,42,True)
for key in ('Front','Rear'):
    assert shell[key].Volume>40000 and shell[key].isValid(),key
    add(key,key+' shell | fitted revision',shell[key].removeSplitter(),key+' shell','shell',True)

def run():
    print('PARTS',len(items),'FLEX',round(flex_length,2),flush=True)
    for n,o in printed.items():
        print('PRINT',n,len(o.Shape.Solids),o.Shape.isValid(),flush=True)
    hits=check_pairs()
    print('INTERFERENCE',hits,flush=True)
    if hits:
        raise ValueError('Unexpected inter-module interference')
    plug=pose(old.UsbPlug.Shape,target=(0,-8.15,1.55))
    assert plug.common(shell['Rear']).Volume<.015
    from export_fitted import export
    export(doc,HERE)

if __name__=='__main__':
    run()


