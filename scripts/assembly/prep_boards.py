#!/usr/bin/env python3
"""Prepare board copies for the BRACELET_FLEX12 setup STEP (system python with pcbnew).

usage: prep_boards.py OUTDIR [CTRL]     CTRL = CTRL_ESP32S3 (default) or CTRL_NRF54L15

Writes into OUTDIR:
  * text-level copies of FLEX_ADS12, EMG_DAQ_ADS1292 and the CTRL board, with absolute 3D model
    paths (resolved through the fp-lib-tables), DNP models hidden, the mated-module model of the
    CTRL's CN2 hidden, and the DF40C-20DP plug model added to the flex's _MATE footprints;
  * pads.json: position, side and pad centres of every DF40 joint used to mate the boards.
The project files are never modified.
"""
import os,re,sys,json
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
ENV={'KICAD10_3DMODEL_DIR':'/usr/share/kicad/3dmodels','KICAD9_3DMODEL_DIR':'/usr/share/kicad/3dmodels','KICAD8_3DMODEL_DIR':'/usr/share/kicad/3dmodels'}
def libtable(path):
    d={}
    if os.path.exists(path):
        for m in re.finditer(r'\(lib \(name "([^"]+)"\)\(type "[^"]+"\)\(uri "([^"]+)"\)',open(path).read()): d[m.group(1)]=m.group(2)
    return d
def blocks(text):
    """yield (start,end) of top-level (footprint ...) blocks"""
    i=0
    while True:
        i=text.find('\n\t(footprint "',i)
        if i<0: return
        d=0;j=i+1
        while True:
            c=text[j]
            if c=='"':
                j+=1
                while text[j]!='"':
                    j+= 2 if text[j]=='\\' else 1
            elif c=='(': d+=1
            elif c==')':
                d-=1
                if d==0: break
            j+=1
        yield i+2,j+1; i=j
def prep(src,dst,hide_pred=None,add_model=None):
    prj=os.path.dirname(src)
    libs=libtable(os.path.expanduser('~/.config/kicad/10.0/fp-lib-table')); libs.update(libtable(prj+'/fp-lib-table'))
    def exp(s):
        s=s.replace('${KIPRJMOD}',prj)
        for k,v in ENV.items(): s=s.replace('${'+k+'}',v)
        return s
    t=open(src).read(); out=[]; last=0; unres=[]; nh=0; na=0
    for a,b in blocks(t):
        fp=t[a:b]
        nick=re.match(r'\(footprint "([^":]*):?([^"]*)"',fp)
        lib,name=(nick.group(1),nick.group(2)) if nick.group(2) else ('',nick.group(1))
        ref=re.search(r'\(property "Reference" "([^"]*)"',fp).group(1)
        dnp=bool(re.search(r'\n\t\t\(attr[^\n]*\bdnp\b',fp)) or '(dnp yes)' in fp
        def fix(m):
            nonlocal nh
            p=exp(m.group(1)); cands=[p] if os.path.isabs(p) else ([os.path.normpath(os.path.join(exp(libs[lib]),p))] if lib in libs else [])+[os.path.normpath(os.path.join(prj,p))]
            res=None
            for c in cands:
                for e in ('.step','.stp',''):
                    cc=os.path.splitext(c)[0]+e if e else c
                    if os.path.exists(cc): res=cc; break
                if res: break
            hide=dnp or (hide_pred and hide_pred(ref,m.group(1)))
            body=m.group(2)
            if not res and '(hide yes)' not in body: unres.append((ref,m.group(1)))
            if hide and '(hide yes)' not in body: body='\n\t\t\t(hide yes)'+body; nh+=1
            return '(model "%s"%s'%(res or m.group(1),body)
        fp2=re.sub(r'\(model "([^"]*)"((?:\n\t\t\t\(hide yes\))?)',fix,fp)
        if add_model and add_model(name) and '(model ' not in fp2:
            fp2=fp2[:-1].rstrip()+'\n\t\t(model "%s"\n\t\t\t(offset\n\t\t\t\t(xyz 0 0 0)\n\t\t\t)\n\t\t\t(scale\n\t\t\t\t(xyz 1 1 1)\n\t\t\t)\n\t\t\t(rotate\n\t\t\t\t(xyz 0 0 0)\n\t\t\t)\n\t\t)\n\t)'%add_model(name); na+=1
        out.append(t[last:a]); out.append(fp2); last=b
    out.append(t[last:]); open(dst,'w').write(''.join(out))
    print(os.path.basename(dst),'hidden',nh,'added',na,'unresolved',unres)

def pads(pcb,refs):
    import pcbnew
    b=pcbnew.LoadBoard(pcb); mm=pcbnew.ToMM; d={}
    if 'FLEX' in pcb: d['thickness']=mm(b.GetDesignSettings().GetBoardThickness())
    for f in b.GetFootprints():
        r=f.GetReference()
        if r in refs:
            p=f.GetPosition()
            d[r]={'pos':[mm(p.x),mm(p.y)],'rot':f.GetOrientationDegrees(),'side':'B' if f.IsFlipped() else 'F',
                  'pads':{pd.GetNumber():[mm(pd.GetPosition().x),mm(pd.GetPosition().y)] for pd in f.Pads() if pd.GetNumber().isdigit() and int(pd.GetNumber())<=20}}
    return d
if __name__=='__main__':
    O=sys.argv[1]; CTRL=sys.argv[2] if len(sys.argv)>2 else 'CTRL_ESP32S3'; os.makedirs(O,exist_ok=True)
    B={'flex':ROOT+'/pcb/tool/carrier/FLEX_ADS12/FLEX_ADS12',
       'ads':ROOT+'/pcb/hmi/submodule/sensor/EMG_DAQ_ADS1292/EMG_DAQ_ADS1292',
       'ctrl':ROOT+'/pcb/controller/node/%s/%s'%(CTRL,CTRL)}
    prep(B['flex']+'.kicad_pcb',O+'/FLEX_ADS12.kicad_pcb',
         add_model=lambda n: ROOT+'/pcb/config_file/clvhd_stack.3dshapes/DF40C-20DP-0.4V.step' if n=='DF40C-20DP-0.4V_MATE' else None)
    prep(B['ads']+'.kicad_pcb',O+'/EMG_DAQ_ADS1292.kicad_pcb')
    prep(B['ctrl']+'.kicad_pcb',O+'/%s.kicad_pcb'%CTRL,hide_pred=lambda r,p:'mated' in p)
    json.dump({'flex':pads(B['flex']+'.kicad_pcb',['CN%d'%k for k in range(1,14)]),
               'ads':pads(B['ads']+'.kicad_pcb',['CN1']),'ctrl':pads(B['ctrl']+'.kicad_pcb',['CN2'])},open(O+'/pads.json','w'),indent=1)
    import shutil
    for k,n in (('flex','FLEX_ADS12'),('ads','EMG_DAQ_ADS1292'),('ctrl',CTRL)): shutil.copy(B[k]+'.kicad_pro',O+'/%s.kicad_pro'%n)
    json.dump({'flex':'FLEX_ADS12','ads':'EMG_DAQ_ADS1292','ctrl':CTRL},open(O+'/boards.json','w'))
    print('pads.json, boards.json written')
