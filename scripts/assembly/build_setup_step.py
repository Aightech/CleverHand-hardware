#!/usr/bin/env python3
"""BRACELET_FLEX12 setup STEP: folded FLEX_ADS12 + the CTRL on CN1 + 12 x EMG_DAQ_ADS1292 on CN2..CN13.

usage (flexviz venv python, see build_setup.sh): build_setup_step.py WORKDIR OUT.step [--exclude board:prefix ...]
WORKDIR holds the outputs of prep_boards.py and the three STEP exports of build_setup.sh.
The module is stored once and instanced 12 times; identical part models are shared across the boards;
written without pcurves. --exclude drops every part of a board whose model name starts with prefix
(board = flex|ads|ctrl), e.g. --exclude flex:PinHeader_2x --exclude ads:PinHeader_1x01.
"""
import sys,json,math,os,argparse
import numpy as np
PLUG=os.path.join(os.environ.get('FLEXVIZ',os.path.expanduser('~/dev/tools/flexviz')),'plugins','com_github_aightech_flexviz'); sys.path.insert(0,PLUG)
from kicad_parser import KiCadPCB
from geometry import extract_geometry, Model3DGeometry
from markers import detect_fold_markers
from planar_subdivision import split_board_into_regions
from step_export import _compute_component_placement
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.TCollection import TCollection_ExtendedString
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone
ap=argparse.ArgumentParser(); ap.add_argument('work'); ap.add_argument('out'); ap.add_argument('--exclude',action='append',default=[])
ARGS=ap.parse_args(); A,OUT=ARGS.work,ARGS.out
N=json.load(open(A+'/boards.json'))
STACK=2.0   # DF40C(2.0): mated height, face to face
P=json.load(open(A+'/pads.json'))
# --- fold frames on the flex -------------------------------------------------
pcb=KiCadPCB.load(A+'/%s.kicad_pcb'%N['flex']); geom=extract_geometry(pcb)
markers=detect_fold_markers(pcb,layer='User.1')
regions=split_board_into_regions(list(geom.outline.vertices),[list(c.vertices) for c in geom.cutouts],markers,num_bend_subdivisions=1,arc_segments=geom.outline.segments or [])
comps={c.reference:c for c in geom.components}
dummy=Model3DGeometry(path='')
def frame(o,z,x):
    o,z,x=map(np.array,(o,z,x)); y=np.cross(z,x); T=np.eye(4); T[:3,0]=x; T[:3,1]=y; T[:3,2]=z; T[:3,3]=o; return T
M=np.diag([1.,-1.,1.,1.])
def G(ref):      # flat CAD coords of the flex -> folded CAD coords (flexviz output frame)
    c=comps[ref]
    F=frame(*_compute_component_placement(c,dummy,geom.thickness,regions))@np.linalg.inv(frame(*_compute_component_placement(c,dummy,geom.thickness,[])))
    return M@F@M
def kabsch(Ps,Qs):
    Ps,Qs=np.array(Ps),np.array(Qs); cp,cq=Ps.mean(0),Qs.mean(0)
    U,S,Vt=np.linalg.svd((Ps-cp).T@(Qs-cq)); d=np.sign(np.linalg.det(Vt.T@U.T))
    R=Vt.T@np.diag([1,1,d])@U.T; t=cq-R@cp; T=np.eye(4); T[:3,:3]=R; T[:3,3]=t
    res=np.abs((Ps@R.T+t)-Qs).max(); return T,res
# --- STEP documents ---------------------------------------------------------
app=XCAFApp_Application.GetApplication_s(); doc=TDocStd_Document(TCollection_ExtendedString("XDE")); app.InitDocument(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def free():
    s=TDF_LabelSequence(); st.GetFreeShapes(s); return [s.Value(i+1) for i in range(s.Length())]
def load(fn):
    before={l.Tag() for l in free()}
    r=STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True); r.SetLayerMode(True)
    assert r.ReadFile(fn)==IFSelect_RetDone, fn
    r.Transfer(doc); new=[l for l in free() if l.Tag() not in before]; assert len(new)==1,(fn,len(new)); return new[0]
def zrange(lbl):
    b=Bnd_Box(); BRepBndLib.Add_s(st.GetShape_s(lbl),b); return b.Get()
def named(lbl,sub):
    s=TDF_LabelSequence(); st.GetComponents_s(lbl,s,True)
    for i in range(s.Length()):
        l=s.Value(i+1); ref=l
        if st.IsReference_s(l):
            from OCP.TDF import TDF_Label
            rl=TDF_Label(); st.GetReferredShape_s(l,rl); ref=rl
        n=TDataStd_Name()
        if ref.FindAttribute(TDataStd_Name.GetID_s(),n) and sub in n.Get().ToExtString(): return ref
flexL=load(A+'/%s_folded.step'%N['flex']); adsL=load(A+'/%s.step'%N['ads']); ctrlL=load(A+'/%s.step'%N['ctrl'])
# optional: drop parts by model name, EXCLUDE="board:prefix,board:prefix" (board = flex|ads|ctrl)
def strip(lbl,prefix):
    from OCP.TDF import TDF_Label
    s=TDF_LabelSequence(); st.GetComponents_s(lbl,s,False); k=0; dead={}
    for i in range(s.Length()):
        l=s.Value(i+1); rl=TDF_Label(); st.GetReferredShape_s(l,rl); n=TDataStd_Name()
        if rl.FindAttribute(TDataStd_Name.GetID_s(),n) and n.Get().ToExtString().startswith(prefix): st.RemoveComponent(l); k+=1; dead[rl.Tag()]=rl
    for rl in dead.values(): print('drop model',st.RemoveShape(rl,True))
    print('removed',k,prefix); assert k
for e in ARGS.exclude:
    b,pre=e.split(':',1); strip({'flex':flexL,'ads':adsL,'ctrl':ctrlL}[b],pre)
st.UpdateAssemblies()
# board z extents in KiCad's STEP export (PCB body)
def pcbz(lbl,name):
    l=named(lbl,name); b=zrange(l); return b[2],b[5]
az=pcbz(adsL,N['ads']+'_PCB'); cz=pcbz(ctrlL,N['ctrl']+'_PCB')
print('ADS pcb z',az,'CTRL pcb z',cz)
# --- placements -------------------------------------------------------------
def pts(board,ref,origin,z,nz):
    d=P[board][ref]['pads']; X0,Y0=origin
    A_=[(d[k][0]-X0,-(d[k][1]-Y0),z) for k in sorted(d,key=int)]
    return A_+[(x,y,z+nz) for x,y,z in A_]
def host(ref):
    d=P['flex'][ref]['pads']
    q=[(d[k][0],-d[k][1],STACK) for k in sorted(d,key=int)]
    return q+[(x,y,z-1.0) for x,y,z in q]
ads_o=P['ads']['CN1']['pos']; ctrl_o=P['ctrl']['CN2']['pos']
place=[]
Tc,rc=kabsch(pts('ctrl','CN2',ctrl_o,cz[0],-1.0),host('CN1')); place.append((N['ctrl'],ctrlL,G('CN1')@Tc,rc))
for k in range(2,14):
    Ta,ra=kabsch(pts('ads','CN1',ads_o,az[1],+1.0),host('CN%d'%k)); place.append((N['ads']+' #%d'%(k-1),adsL,G('CN%d'%k)@Ta,ra))
for n,_,T,r in place: print('%-22s pad fit max residual %.3f mm  origin %s'%(n,r,np.round(T[:3,3],2)))
# --- assemble -----------------------------------------------------------------
root=st.NewShape(); TDataStd_Name.Set_s(root,TCollection_ExtendedString("BRACELET_FLEX12_"+N['ctrl'].split('_')[-1]))
def loc(T):
    t=gp_Trsf(); t.SetValues(*[float(v) for v in T[:3,:].ravel()]); return TopLoc_Location(t)
st.AddComponent(root,flexL,TopLoc_Location())
for n,l,T,r in place:
    c=st.AddComponent(root,l,loc(T)); TDataStd_Name.Set_s(c,TCollection_ExtendedString(n))
st.UpdateAssemblies()
# drop models left unused by EXCLUDE (they would show up as loose free shapes)
while True:
    orph=[l for l in free() if l.Tag()!=root.Tag()]
    if not orph: break
    for l in orph: print('drop orphan',st.RemoveShape(l,True))
st.UpdateAssemblies()
# --- share identical part models across the three boards ----------------------------
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
def sig(lbl):
    sh=st.GetShape_s(lbl); n=0; e=TopExp_Explorer(sh,TopAbs_FACE)
    while e.More(): n+=1; e.Next()
    g=GProp_GProps(); BRepGProp.VolumeProperties_s(sh,g); b=Bnd_Box(); BRepBndLib.Add_s(sh,b)
    nm=TDataStd_Name(); name=nm.Get().ToExtString() if lbl.FindAttribute(TDataStd_Name.GetID_s(),nm) else ''
    return (name,n,round(g.Mass(),4))+tuple(round(v,4) for v in b.Get())
seqs=TDF_LabelSequence(); st.GetShapes(seqs); canon={}; merged=0
for i in range(seqs.Length()):
    l=seqs.Value(i+1)
    if st.IsAssembly_s(l) or not st.IsSimpleShape_s(l): continue
    k=sig(l)
    if k[1]==0: continue
    if k in canon: st.SetShape(l,st.GetShape_s(canon[k])); merged+=1
    else: canon[k]=l
print('identical part models shared:',merged,'of',merged+len(canon))
st.UpdateAssemblies()
from OCP.Interface import Interface_Static
Interface_Static.SetIVal_s("write.surfacecurve.mode",0)   # no pcurves (as KiCad/flexviz write them)
w=STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True); w.SetLayerMode(True)
w.Transfer(doc,STEPControl_StepModelType.STEPControl_AsIs); assert w.Write(OUT)==IFSelect_RetDone
print('wrote',OUT,os.path.getsize(OUT))
