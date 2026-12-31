#!/usr/bin/env python3
"""Three-view PNG of a setup STEP (flexviz venv python, pyvista off-screen): build_setup_step.py output -> render_step.py IN.step OUT.png"""
import sys,numpy as np,pyvista as pv
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TCollection import TCollection_ExtendedString
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
fn,out=sys.argv[1],sys.argv[2]
app=XCAFApp_Application.GetApplication_s(); doc=TDocStd_Document(TCollection_ExtendedString("XDE")); app.InitDocument(doc)
r=STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(fn); r.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); fs=TDF_LabelSequence(); st.GetFreeShapes(fs); root=fs.Value(1)
cs=TDF_LabelSequence(); st.GetComponents_s(root,cs,False)
def mesh(shape):
    BRepMesh_IncrementalMesh(shape,0.08,False,0.5,True)
    P=[];F=[];o=0;e=TopExp_Explorer(shape,TopAbs_FACE)
    while e.More():
        f=TopoDS.Face_s(e.Current()); L=TopLoc_Location(); t=BRep_Tool.Triangulation_s(f,L)
        if t is not None:
            tr=L.Transformation()
            for i in range(1,t.NbNodes()+1):
                p=t.Node(i).Transformed(tr); P.append((p.X(),p.Y(),p.Z()))
            for i in range(1,t.NbTriangles()+1):
                a,b,c=t.Triangle(i).Get(); F.append((3,a-1+o,b-1+o,c-1+o))
            o+=t.NbNodes()
        e.Next()
    return pv.PolyData(np.array(P),np.array(F).ravel()) if P else None
pl=pv.Plotter(off_screen=True,window_size=(2100,800),shape=(1,3))
for v in range(3):
    pl.subplot(0,v)
    for i in range(cs.Length()):
        c=cs.Value(i+1); n=TDataStd_Name(); name=n.Get().ToExtString() if c.FindAttribute(TDataStd_Name.GetID_s(),n) else ''
        sh=st.GetShape_s(c); m=mesh(sh)
        if m is None: continue
        col='gold' if 'CTRL' in name else ('seagreen' if 'ADS' in name else 'peru')
        pl.add_mesh(m,color=col,smooth_shading=False)
    pl.add_axes()
    if v==0: pl.view_isometric(); pl.reset_camera()
    elif v==1: pl.view_vector((0,1,0.0)); pl.reset_camera()
    else:
        pl.view_vector((0.3,-1,0.5)); pl.reset_camera(); pl.camera.focal_point=(208,36,-4); pl.camera.zoom(2.6)
pl.screenshot(out); print('ok',cs.Length())
