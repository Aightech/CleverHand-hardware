import re, uuid, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, find1, prop, pins

LCSC_LIB="/home/adev/KICAD/kicad_libs/easyeda_library/00_lcsc.kicad_sym"
STD="/usr/share/kicad/symbols/"
LIBS={"00_lcsc":LCSC_LIB,"Device":STD+"Device.kicad_sym","power":STD+"power.kicad_sym",
      "Connector_Generic":STD+"Connector_Generic.kicad_sym","Connector":STD+"Connector.kicad_sym","Jumper":STD+"Jumper.kicad_sym"}
_libtext={}; _libparsed={}
def libtext(lib):
    if lib not in _libtext: _libtext[lib]=open(LIBS[lib]).read()
    return _libtext[lib]
def libparsed(lib):
    if lib not in _libparsed:
        root=parse(libtext(lib))[0]; _libparsed[lib]={s[1]:s for s in find(root,"symbol")}
        fb=os.path.join(os.path.dirname(os.path.abspath(__file__)),"lib_fallback",lib+".kicad_sym")
        if os.path.exists(fb):   # repo copies of symbols missing from the system library
            for sym in find(parse(open(fb).read())[0],"symbol"): _libparsed[lib].setdefault(sym[1],sym)
    return _libparsed[lib]
FALLBACK=os.path.join(os.path.dirname(os.path.abspath(__file__)),"lib_fallback")
def symbol_text(lib,name):
    """raw text of a top-level symbol definition, with name prefixed by lib.
    Symbols missing from the system library are taken from scripts/lib_fallback/<lib>.kicad_sym (kept in the repo)."""
    s=libtext(lib); key='(symbol "%s"'%name
    ms=list(re.finditer(r'\n[ \t]+'+re.escape(key)+r'(?=[\s)])',s))
    fb=os.path.join(FALLBACK,lib+".kicad_sym")
    if not ms and os.path.exists(fb):
        s=open(fb).read(); ms=list(re.finditer(r'\n[ \t]+'+re.escape(key)+r'(?=[\s)])',s))
    if not ms: raise KeyError(f"{lib}:{name}")
    m=ms[-1]
    i=m.end()-len(key); depth=0; j=i; instr=False
    while True:
        c=s[j]
        if instr:
            if c=='\\': j+=1
            elif c=='"': instr=False
        else:
            if c=='"': instr=True
            elif c=='(': depth+=1
            elif c==')':
                depth-=1
                if depth==0: break
        j+=1
    txt=s[i:j+1]
    return txt.replace(key,'(symbol "%s:%s"'%(lib,name),1)
def sym_pins(lib,name): return pins(libparsed(lib)[name])
def sym_prop(lib,name,p): return prop(libparsed(lib)[name],p)
def U(): return str(uuid.uuid4())
UUID_NS=uuid.UUID("6f1c6c3e-2a51-4c55-9a43-63c1e0d2b6a1")   # fixed namespace: stable UUIDs for sheets and symbols
def stable_uuid(*key):
    """the same project + reference always gives the same symbol UUID, so regenerating a sheet keeps every PCB footprint
    linked to its symbol (KiCad links a footprint to '/<symbol uuid>'; random UUIDs made Update PCB drop and re-add them all)"""
    return str(uuid.uuid5(UUID_NS,":".join(key)))
def f(v): return ("%.4f"%v).rstrip("0").rstrip(".") if isinstance(v,float) else str(v)
def esc(s): return s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')

class Sheet:
    def __init__(s,project,title,paper="A3",uuid=None):
        s.project=project; s.title=title; s.paper=paper; s.uuid=uuid or stable_uuid("sheet",project)
        s.libsyms={}; s.items=[]; s.refcount={}; s.pins={}
        s.glob_all=False   # True: every net label is a global label (no local labels drawn above the wire next to global-label boxes)
    def nextref(s,prefix):
        s.refcount[prefix]=s.refcount.get(prefix,0)+1; return f"{prefix}{s.refcount[prefix]}"
    def _prop(s,name,val,x,y,hide=False,justify=None,angle=0,size=1.27):
        j=f"\n\t\t\t\t(justify {justify})" if justify else ""
        h="\n\t\t\t(hide yes)" if hide else ""
        return f'\t\t(property "{esc(name)}" "{esc(val)}"\n\t\t\t(at {f(x)} {f(y)} {angle}){h}\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size {size} {size})\n\t\t\t\t){j}\n\t\t\t)\n\t\t)\n'
    def wire(s,x1,y1,x2,y2):
        s.items.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    def w(s,*pts):
        """polyline of wires through the points"""
        for (x1,y1),(x2,y2) in zip(pts,pts[1:]): s.wire(x1,y1,x2,y2)
    def j(s,x,y):
        s.items.append(f'\t(junction\n\t\t(at {f(x)} {f(y)})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)\n')
    def P(s,ref,num):
        """sheet position of a placed pin (its connection point)"""
        return s.pins[(ref,num)]
    def label(s,name,x,y,rot=0,glob=False,shape="passive",local=False):
        glob=(glob or s.glob_all) and not local     # local=True: a local label even on an all-global sheet
        just={0:"left bottom",90:"left bottom",180:"right bottom",270:"right bottom"}[rot]
        if glob:
            s.items.append(f'\t(global_label "{esc(name)}"\n\t\t(shape {shape})\n\t\t(at {f(x)} {f(y)} {rot})\n\t\t(fields_autoplaced yes)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just.split()[0]})\n\t\t)\n\t\t(uuid "{U()}")\n\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}"\n\t\t\t(at {f(x)} {f(y)} 0)\n\t\t\t(hide yes)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(justify left)\n\t\t\t)\n\t\t)\n\t)\n')
        else:
            s.items.append(f'\t(label "{esc(name)}"\n\t\t(at {f(x)} {f(y)} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    def text_box(s,txt,x,y,w,h,size=1.27):
        """framed region of interest: box at (x,y) of size (w,h), text at its top-left (wrapped by KiCad)"""
        s.items.append(f'\t(text_box "{esc(txt)}"\n\t\t(exclude_from_sim no)\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(size {f(w)} {f(h)})\n\t\t(margins 0.9525 0.9525 0.9525 0.9525)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    BLOCK_COLORS={"power":(0,132,132),"reg":(132,0,0),"mcu":(0,72,0),"conn":(0,0,0),"periph":(0,0,194)}
    def block(s,title,x,y,w,h,kind="periph",note=None,chars=None):
        """functional frame in the style of lyeons/device and SA_S3: dashed coloured box, bold title, italic note under it
        (power = teal, regulators = dark red, MCU = green, connectors/programming = black, peripherals = blue)"""
        r,g_,b=s.BLOCK_COLORS[kind]
        s.items.append(f'\t(text_box "{esc(title)}"\n\t\t(exclude_from_sim no)\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(size {f(w)} {f(h)})\n\t\t(margins 0.9525 0.9525 0.9525 0.9525)\n\t\t(stroke\n\t\t\t(width 0.3)\n\t\t\t(type dash)\n\t\t\t(color {r} {g_} {b} 1)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t\t(thickness 0.254)\n\t\t\t\t(bold yes)\n\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
        if note:
            import textwrap
            n="\n".join(l for par in note.split("\n") for l in (textwrap.wrap(par,chars or max(20,int((w-3)/0.9))) or [""]))   # keeps manual line breaks
            s.items.append(f'\t(text "{esc(n)}"\n\t\t(exclude_from_sim no)\n\t\t(at {f(x+1.27)} {f(y+3.81)} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(italic yes)\n\t\t\t\t(color 0 132 132 1)\n\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    def arrow(s,pts,color=(132,0,0)):
        """power-flow arrow (thick polyline + head) between blocks, as on the reference sheets"""
        import math
        def line(p,q):
            s.items.append(f'\t(polyline\n\t\t(pts\n\t\t\t(xy {f(p[0])} {f(p[1])}) (xy {f(q[0])} {f(q[1])})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0.5)\n\t\t\t(type default)\n\t\t\t(color {color[0]} {color[1]} {color[2]} 1)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
        for p,q in zip(pts,pts[1:]): line(p,q)
        (x0,y0),(x1,y1)=pts[-2],pts[-1]; a=math.atan2(y1-y0,x1-x0)
        for da in (2.6,-2.6): line((x1,y1),(x1+2*math.cos(a+da),y1+2*math.sin(a+da)))
    def noconnect(s,x,y):
        s.items.append(f'\t(no_connect\n\t\t(at {f(x)} {f(y)})\n\t\t(uuid "{U()}")\n\t)\n')
    def text(s,txt,x,y,size=1.5):
        s.items.append(f'\t(text "{esc(txt)}"\n\t\t(exclude_from_sim no)\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    def power(s,net,x,y,rot=0,vpos=None):
        x=round(x/1.27)*1.27; y=round(y/1.27)*1.27
        lib,name="power",net
        key=f"{lib}:{name}"
        if key not in s.libsyms: s.libsyms[key]=symbol_text(lib,name)
        ref=s.nextref("#PWR0")
        body=f'\t(symbol\n\t\t(lib_id "{key}")\n\t\t(at {f(x)} {f(y)} {rot})\n\t\t(unit 1)\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp no)\n\t\t(uuid "{U()}")\n'
        gnd=net.upper().startswith("GND")
        if vpos: vx,vy,vj=vpos[0],vpos[1],None
        elif rot in (90,270):        # sideways symbol: name beyond its tip, on the same row (horizontal text)
            d=1 if (rot==90)==gnd else -1
            vx,vy,vj=x+d*5.08,y,("left" if d>0 else "right")
        else: vx,vy,vj=x,(y+3.81 if gnd or rot==180 else y-3.81),None
        body+=s._prop("Reference",ref,x,y+6.35,hide=True)+s._prop("Value",net,vx,vy,hide=gnd and rot in (90,270),justify=vj,angle=90 if rot in (90,270) else 0)   # a sideways ground needs no name+s._prop("Footprint","",x,y,True)+s._prop("Datasheet","",x,y,True)+s._prop("Description","",x,y,True)
        body+=f'\t\t(pin "1"\n\t\t\t(uuid "{U()}")\n\t\t)\n\t\t(instances\n\t\t\t(project "{s.project}"\n\t\t\t\t(path "/{s.uuid}"\n\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n'
        s.items.append(body)
    def part(s,prefix,lib,name,x,y,nets,value=None,footprint=None,lcsc=None,rot=0,stub=2.54,ref=None,glob_nets=(),desc=None,labelall=True,dnp=False,compact=False):
        """compact: horizontal passive in a dense pin column, reference hidden and value written inside the body (as on SA_S3).
        nets: {pin_number: net}; net = 'NAME' | 'G:NAME' (global) | 'L:NAME' (local, even on an all-global sheet) | 'P:+3.3V' (power symbol) | 'NC' ; pins not listed are left open"""
        key=f"{lib}:{name}"
        if key not in s.libsyms: s.libsyms[key]=symbol_text(lib,name)
        ref=ref or s.nextref(prefix)
        value=value or sym_prop(lib,name,"Value") or name
        footprint=footprint if footprint is not None else (sym_prop(lib,name,"Footprint") or "")
        ds=sym_prop(lib,name,"Datasheet") or ""
        assert rot in (0,90,180,270), "rotation must be a multiple of 90"
        x=round(x/1.27)*1.27; y=round(y/1.27)*1.27
        import math
        ca,sa=round(math.cos(math.radians(rot))),round(math.sin(math.radians(rot)))
        ps=[dict(q,x=q['x']*ca-q['y']*sa,y=q['x']*sa+q['y']*ca,rot=(q['rot']+rot)%360) for q in sym_pins(lib,name)]   # rotated counter-clockwise
        xs=[p['x'] for p in ps]; ys=[p['y'] for p in ps]
        w=(max(xs)-min(xs)) if ps else 10; h=(max(ys)-min(ys)) if ps else 5
        body=f'\t(symbol\n\t\t(lib_id "{key}")\n\t\t(at {f(x)} {f(y)} {rot})\n\t\t(unit 1)\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp {"yes" if dnp else "no"})\n\t\t(uuid "{stable_uuid(s.project,ref)}")\n'
        if lib=="Device" and name in ("R","C","L") and rot in (90,270) and compact:   # field angles are relative to the symbol: 90 = horizontal text
            body+=s._prop("Reference",ref,x,y-2.54,True,angle=90)+s._prop("Value",value,x,y,size=0.9,angle=90)+s._prop("Footprint",footprint,x,y,True,"left")+s._prop("Datasheet",ds,x,y,True,"left")
        elif lib=="Device" and name in ("R","C","L") and rot in (90,270):   # horizontal passive: reference above, value below
            body+=s._prop("Reference",ref,x,y-2.54,angle=90)+s._prop("Value",value,x,y+2.54,angle=90)+s._prop("Footprint",footprint,x,y,True,"left")+s._prop("Datasheet",ds,x,y,True,"left")
        elif lib=="Device" and name in ("R","C","L"):
            body+=s._prop("Reference",ref,x+1.6,y-1.4,justify="left")+s._prop("Value",value,x+1.6,y+1.4,justify="left")+s._prop("Footprint",footprint,x,y,True,"left")+s._prop("Datasheet",ds,x,y,True,"left")
        elif prefix in ("TP","#PWR0"):
            body+=s._prop("Reference",ref,x+1.27,y-2.54,justify="left")+s._prop("Value",value,x,y+2.54,hide=prefix=="TP")   # a test pad is named by its net label
            if prefix=="TP": body+=s._prop("Footprint",footprint,x,y,True,"left")
        elif prefix.startswith("#"):   # flags: reference hidden
            body+=s._prop("Reference",ref,x,y-5.08,True)+s._prop("Value",value,x,y-3.81)+s._prop("Footprint",footprint,x,y,True)+s._prop("Datasheet",ds,x,y,True)
        elif w<6 and rot==0 and not any(int(q['rot'])%360==180 for q in ps):   # small symbol, no pins on its right (antenna, test pad...): fields to its right, clear of the graphic
            body+=s._prop("Reference",ref,x+w/2+2.54,y-1.27,justify="left")+s._prop("Value",value,x+w/2+2.54,y+1.27,justify="left")+s._prop("Footprint",footprint,x,y,True,"left")+s._prop("Datasheet",ds,x,y,True,"left")+s._prop("Description",desc or (sym_prop(lib,name,"Description") or ""),x,y,True)
        else:   # fields above the top pin row and below the bottom one (symbols are not always centred on their origin)
            def edge(f,sgn):   # top/bottom pin row; a side pin sits inside the body outline, a top/bottom pin tip outside it
                q=f(ps,key=lambda q:y-q['y']); side=int(q['rot'])%180==0
                return y-q['y']+sgn*(2.54 if side else 0)
            yt=edge(min,-1) if ps else y-h/2; yb=edge(max,1) if ps else y+h/2
            body+=s._prop("Reference",ref,x-w/2,yt-2.5,justify="left")+s._prop("Value",value,x-w/2,yb+2.5,justify="left")+s._prop("Footprint",footprint,x,y,True,"left")+s._prop("Datasheet",ds,x,y,True,"left")+s._prop("Description",desc or (sym_prop(lib,name,"Description") or ""),x,y,True)
        if lcsc: body+=s._prop("LCSC",lcsc,x,y,True)
        for p in ps:
            body+=f'\t\t(pin "{esc(p["num"])}"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
        body+=f'\t\t(instances\n\t\t\t(project "{s.project}"\n\t\t\t\t(path "/{s.uuid}"\n\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n'
        s.items.append(body)
        # nets
        seen=set()
        used=[(x+q['x'],y-q['y'],int(q['rot'])%360) for q in ps if nets.get(q['num']) not in (None,"NC","~")]
        for p in ps:
            if p['num'] in seen: continue
            seen.add(p['num'])
            net=nets.get(p['num'])
            if net is None: continue
            px,py=x+p['x'],y-p['y']
            s.pins[(ref,p['num'])]=(round(px,4),round(py,4))
            if net=="~": continue                 # wired by the caller (Sheet.w), no stub or label
            r=int(p['rot'])%360
            dx,dy={0:(-1,0),180:(1,0),90:(0,1),270:(0,-1)}[r]
            if net=="NC":
                s.noconnect(px,py); continue
            st=stub*2 if net.startswith('P:') else stub
            ex,ey=px+dx*st,py+dy*st
            s.wire(px,py,ex,ey)
            if net.startswith("P:"):
                pw=net[2:]
                crowded=dy==0 and any(abs(ux-px)<0.01 and 0<abs(uy-py)<=2.55 and ur==r for ux,uy,ur in used)
                if crowded:   # neighbour rows carry labels: turn the symbol away from the part (rule 9 exception)
                    down=pw.upper().startswith("GND")
                    rr={(-1,False):90,(-1,True):270,(1,False):270,(1,True):90}[(dx,down)]
                    s.power(pw,ex,ey,rr,vpos=(ex+dx*6.35,ey))
                else: s.power(pw,ex,ey,0)
            else:
                g=net.startswith("G:"); loc=net.startswith("L:"); nm=net[2:] if (g or loc) else net   # L:NAME = local label
                lrot={(-1,0):180,(1,0):0,(0,1):270,(0,-1):90}[(dx,dy)]
                shape="input"
                s.label(nm,ex,ey,lrot,glob=g or (nm in glob_nets),shape=shape,local=loc)
        return ref
    def annotate(s):
        """renumber every symbol per prefix, top to bottom then left to right (as KiCad's annotator), power and flag
        symbols included, then give each symbol its stable UUID; returns {old reference: new reference}"""
        import re as _re
        syms=[]
        for i,it in enumerate(s.items):
            if not it.lstrip().startswith("(symbol"): continue
            ref=_re.search(r'\(property "Reference" "([^"]+)"',it).group(1)
            at=_re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)',it)
            syms.append((i,ref,float(at.group(1)),float(at.group(2))))
        def prefix(r): return _re.match(r"#?[A-Za-z_]+",r).group(0) if not r.startswith("#PWR") else "#PWR0"
        count={}; mapping={}
        for i,ref,x,y in sorted(syms,key=lambda t:(prefix(t[1]),round(t[3],2),round(t[2],2))):
            p=prefix(ref); count[p]=count.get(p,0)+1
            new=f"{p}{count[p]:02d}" if p in ("#PWR0","#FLG0") else f"{p}{count[p]}"
            it=s.items[i]
            it=_re.sub(r'(\(property "Reference" ")[^"]+"',lambda m:m.group(1)+new+'"',it,count=1)
            it=_re.sub(r'(\(reference ")[^"]+"',lambda m:m.group(1)+new+'"',it)
            it=_re.sub(r'(\n\t\t\(uuid ")[^"]+"',lambda m:m.group(1)+stable_uuid(s.project,new)+'"',it,count=1)
            s.items[i]=it; mapping[ref]=new
        return mapping
    def flag(s,net,x,y):
        """power symbol with its PWR_FLAG on a short wire on the other side, so the two names do not overlap"""
        x=round(x/1.27)*1.27; y=round(y/1.27)*1.27
        s.power(net,x,y,0)
        d=-2.54 if net.upper().startswith("GND") else 2.54
        s.wire(x,y,x,y+d); s.power("PWR_FLAG",x,y+d,0 if d<0 else 180)
    def passive(s,kind,value,x,y,net1,net2,size="0201",lcsc=None,rot=0,dnp=False,compact=False):
        """standard passive on Device:*; the LCSC number comes from the user's mapping.csv when not given"""
        lib="Device"; name={"C":"C","R":"R","L":"L"}[kind]
        fp={"C":{"0201":"Capacitor_SMD:C_0201_0603Metric","0402":"Capacitor_SMD:C_0402_1005Metric","0603":"Capacitor_SMD:C_0603_1608Metric"},
            "R":{"0201":"Resistor_SMD:R_0201_0603Metric","0402":"Resistor_SMD:R_0402_1005Metric","0805":"Resistor_SMD:R_0805_2012Metric"},
            "L":{"0201":"Inductor_SMD:L_0201_0603Metric","0402":"Inductor_SMD:L_0402_1005Metric","0603":"Inductor_SMD:L_0603_1608Metric"}}[kind][size]
        lcsc=lcsc or lcsc_mapping().get((fp.split(":")[1],value))
        if not lcsc: MISSING_LCSC.add((fp.split(":")[1],value))
        return s.part(kind,lib,name,x,y,{"1":net1,"2":net2},value=value,footprint=fp,lcsc=lcsc,stub=1.27,rot=rot,dnp=dnp,compact=compact)
    def write(s,path):
        out=f'(kicad_sch\n\t(version 20260306)\n\t(generator "eeschema")\n\t(generator_version "10.0")\n\t(uuid "{s.uuid}")\n\t(paper "{s.paper}")\n\t(title_block\n\t\t(title "{esc(s.title)}")\n\t\t(date "2026-09-05")\n\t\t(rev "0.1")\n\t\t(company "Aightech")\n\t\t(comment 1 "generated draft: parts placed and netted by labels, layout to be tidied")\n\t)\n\t(lib_symbols\n'
        for k,t in s.libsyms.items():
            out+="\t\t"+t.replace("\n","\n\t")+"\n"
        out+="\t)\n"+"".join(s.items)
        out+='\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n'
        open(path,"w").write(out)

MAPPING_CSV="/home/adev/KICAD/kicad_libs/mapping.csv"     # footprint, value -> LCSC (the user's library mapping)
MISSING_LCSC=set()
_mapping=None
def lcsc_mapping():
    global _mapping
    if _mapping is None:
        import csv
        _mapping={}
        if os.path.exists(MAPPING_CSV):
            for r in csv.DictReader(open(MAPPING_CSV)): _mapping[(r["Footprint"],r["Part Value"])]=r["LCSC Part"]
    return _mapping
def write_project(dirpath,name,sheet,template_pro,template_pcb,libtables=None):
    """an existing .kicad_pcb is never overwritten (placement and routing live there), and an existing .kicad_pro keeps its
    board rules and net classes: only its sheet entry is refreshed"""
    os.makedirs(dirpath,exist_ok=True)
    pro=os.path.join(dirpath,f"{name}.kicad_pro")
    j=json.load(open(pro if os.path.exists(pro) else template_pro))
    j["meta"]["filename"]=f"{name}.kicad_pro"
    j["sheets"]=[[sheet.uuid,"Root"]]
    if not os.path.exists(pro): j["boards"]=[]
    json.dump(j,open(pro,"w"),indent=2)
    pcb=os.path.join(dirpath,f"{name}.kicad_pcb")
    if not os.path.exists(pcb): open(pcb,"w").write(pcb_header(template_pcb,name))
    if libtables:
        write_libtables(dirpath,libtables)
def pcb_header(template_pcb,name):
    """an empty board: the template's header items only, copied verbatim (re-serializing would lose string quoting)"""
    s=open(template_pcb).read()
    keep=("version","generator","generator_version","general","paper","layers","setup")
    out="(kicad_pcb\n"
    i=s.index("(kicad_pcb")+len("(kicad_pcb")
    while i<len(s):
        j=s.find("(",i)
        if j<0: break
        # read head token
        m=re.match(r'\(([A-Za-z_]+)',s[j:])
        depth=0; k=j; instr=False
        while True:
            c=s[k]
            if instr:
                if c=='\\': k+=1
                elif c=='"': instr=False
            else:
                if c=='"': instr=True
                elif c=='(': depth+=1
                elif c==')':
                    depth-=1
                    if depth==0: break
            k+=1
        if m and m.group(1) in keep: out+="\t"+s[j:k+1].strip()+"\n"
        i=k+1
        if s[j-1:j]=="" : break
    out+='\t(net 0 "")\n)\n'
    out=out.replace("(version 20241229)","(version 20260206)").replace('(generator_version "9.0")','(generator_version "10.0")')
    out=out.replace('(title "Com. module")',f'(title "{name}")')
    return out
PROJECT_LIBS=(("clvhd_stack","CleverHand stack field"),("clvhd_parts","CleverHand parts not in the LCSC library (copied from proven designs)"))
def write_libtables(dirpath,rel):
    sym="".join(f'  (lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}/{rel}/{n}.kicad_sym")(options "")(descr "{d} symbols"))\n' for n,d in PROJECT_LIBS)
    fp="".join(f'  (lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}/{rel}/{n}.pretty")(options "")(descr "{d} footprints"))\n' for n,d in PROJECT_LIBS)
    open(os.path.join(dirpath,"sym-lib-table"),"w").write("(sym_lib_table\n  (version 7)\n"+sym+")\n")
    open(os.path.join(dirpath,"fp-lib-table"),"w").write("(fp_lib_table\n  (version 7)\n"+fp+")\n")
