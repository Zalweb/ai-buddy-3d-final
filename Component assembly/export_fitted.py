"""Export and illustrate the FreeCAD fit study using FreeCAD's bundled Python."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import FreeCAD as App
import Mesh
import MeshPart
import Part

PRINTABLE = {'Front': -90, 'Rear': 90, 'CamTray': -90, 'CamLid': -90, 'SpeakerKeeper': 90}
TITLE = 'AI Buddy - fitted assembly'


def inspection_sheet(objects, destination):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image, ImageDraw, ImageFont

    ren = vtk.vtkRenderer()
    ren.SetBackground(.965,.969,.97)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(True)
    win.SetSize(740, 530)
    win.AddRenderer(ren)
    actors = {}
    for obj in objects:
        vertices, triangles = obj.Shape.tessellate(.08)
        pts, cells = vtk.vtkPoints(), vtk.vtkCellArray()
        for v in vertices:
            pts.InsertNextPoint(v.x,v.y,v.z)
        for triangle in triangles:
            cells.InsertNextCell(3, triangle)
        mesh = vtk.vtkPolyData()
        mesh.SetPoints(pts)
        mesh.SetPolys(cells)
        clean = vtk.vtkCleanPolyData()
        clean.SetInputData(mesh)
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputConnection(clean.GetOutputPort())
        normals.SetFeatureAngle(38)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        color = tuple(int(obj.Finish[i:i+2],16)/255 for i in (0,2,4))
        actor.GetProperty().SetColor(*color)
        actor.GetProperty().SetAmbient(.22)
        ren.AddActor(actor)
        actors[obj.Name] = actor
    sheet = Image.new('RGB',(1480,1180),'#f6f7f7')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',24)
    views = [
        ('Fitted enclosure',(.62,-1.6,.35),(0,0,69),79),
        ('Front shell and camera mount',(.32,1.7,.35),(0,0,69),79),
        ('Electronics placement',(-.55,-1.3,.42),(0,0,69),79),
        ('Camera cartridge and programmer',(1.45,-.78,.49),(0,0,117),46),
    ]
    camera = ren.GetActiveCamera()
    camera.ParallelProjectionOn()
    for i,(label,eye,target,scale) in enumerate(views):
        for obj in objects:
            key = obj.Name
            actor = actors[key]
            show = True
            dy = 0
            if i==1:
                show = key in ('Front','CamTray','CamLid','SpeakerKeeper') or obj.Module in (
                    'EK1794 speaker','Camera tray','Camera lid','Cartridge lid fixings',
                    'Cartridge head fixings','Display fixings','0.96 inch OLED','Speaker fixings')
            if i==2:
                show = key not in PRINTABLE and not any(k in obj.Module.lower() for k in ('screw','fixings'))
            if i==3:
                offsets = {'Camera tray':-24,'Camera lid':31,'Camera PCB':0,
                           'Camera pin headers':0,'Sensor flex':0,'OV2640 sensor':0,
                           'Programmer':16,'Cartridge lid fixings':35}
                show = obj.Module in offsets
                dy = offsets.get(obj.Module,0)
            actor.SetVisibility(show)
            actor.SetPosition(0,dy,0)
        camera.SetFocalPoint(*target)
        camera.SetPosition(*(target[j]+eye[j]*240 for j in range(3)))
        camera.SetViewUp(0,0,1)
        camera.SetParallelScale(scale)
        ren.ResetCameraClippingRange()
        win.Render()
        capture = vtk.vtkWindowToImageFilter()
        capture.SetInput(win)
        capture.Update()
        pixels = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(530,740,-1)
        x, y = (i%2)*740, (i//2)*590
        sheet.paste(Image.fromarray(pixels[::-1].copy()).convert('RGB'),(x,y))
        draw.text((x+25,y+542),label,font=font,fill='#25363a')
    sheet.save(destination)
    win.Finalize()


def export(doc, directory):
    objects = [obj for obj in doc.Objects if obj.isDerivedFrom('Part::Feature')]
    with TemporaryDirectory(dir=directory) as tmp:
        stage = Path(tmp)
        native = stage / (TITLE+'.FCStd')
        for obj in objects:
            if obj.ViewObject:
                rgb=tuple(int(obj.Finish[i:i+2],16)/255 for i in (0,2,4))
                obj.ViewObject.ShapeColor=rgb
                obj.ViewObject.DisplayMode='Flat Lines'
        doc.recompute()
        if objects[0].ViewObject:
            import FreeCADGui as Gui
            from pivy import coin
            App.setActiveDocument(doc.Name)
            Gui.updateGui()
            view = Gui.getDocument(doc.Name).activeView()
            orientation = App.Rotation(App.Vector(), App.Vector(0, 0, 1),
                                       App.Vector(.62, -1.6, .35), 'ZYX')
            # Assign the Coin camera directly so saveCopy captures the final pose
            # even when FreeCAD enables animated view transitions.
            view.getCameraNode().orientation.setValue(coin.SbRotation(*orientation.Q))
            view.fitAll()
        doc.saveCopy(str(native))
        for name,rotation in PRINTABLE.items():
            shape=doc.getObject(name).Shape.copy()
            assert len(shape.Solids)==1 and shape.isValid(),name
            shape.rotate(App.Vector(),App.Vector(1,0,0),rotation)
            bounds=shape.optimalBoundingBox(False)
            shape.translate(App.Vector(-bounds.Center.x,-bounds.Center.y,-bounds.ZMin))
            mesh=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.055,AngularDeflection=.14,Relative=False)
            path=stage/(name+'.stl')
            mesh.write(str(path))
            check=Mesh.Mesh(str(path))
            assert check.isSolid() and check.countComponents()==1, name
        step=stage/(TITLE+'.step')
        Part.export(objects,str(step))
        loaded=Part.read(str(step))
        assert len(loaded.Solids)==sum(len(o.Shape.Solids) for o in objects)
        inspection_sheet(objects,stage/'Assembly inspection.png')
        copy=App.openDocument(str(native))
        if objects[0].ViewObject:
            saved_view = Gui.getDocument(copy.Name).activeView()
            shell_height = doc.getObject('Front').Shape.BoundBox.ZLength
            camera = saved_view.getCameraOrientation()
            assert camera.isSame(orientation, .001), "Opening view orientation"
            height = saved_view.getCameraNode().height.getValue()
            assert height >= shell_height, "Opening view clips the enclosure"
        for obj in objects:
            reopened=copy.getObject(obj.Name)
            assert reopened.Module==obj.Module and abs(reopened.Shape.Volume-obj.Shape.Volume)<.001,obj.Name
        App.closeDocument(copy.Name)
        for path in stage.iterdir():
            shutil.copyfile(path,directory/path.name)

if __name__=='__main__':
    import sys
    import FreeCADGui as Gui
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    document=App.openDocument(sys.argv[1])
    export(document,Path(__file__).resolve().parent)

