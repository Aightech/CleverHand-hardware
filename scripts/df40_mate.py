"""Writes pcb/config_file/clvhd_stack.pretty/DF40C-20DP-0.4V_MATE.kicad_mod and the symbol DF40C-20DP-0.4V_MATE in
pcb/config_file/clvhd_stack.kicad_sym (pins laid out like the footprint rows: 1-10 left, 11-20 right, passive): the LCSC/EasyEDA
DF40C-20DP header footprint with its pads renumbered as the mirror of the LCSC DF40C(2.0)-20DS
receptacle (CONN-SMD_DF40C-20DS-0.4V-51), so that a DP on the bottom face mates pin n with DS pin n
when both sit at the same X-Y with their pin-1 marks at the same corner (see docs/bus/interfaces.md).
LCSC DS numbering (top view): row +Y right->left = 1..10, row -Y left->right = 11..20.
LCSC DP numbering (own face): row +Y left->right = 1..10, row -Y left->right = 11..20, mech 21..24.
Mirror about X => new DP: row -Y left->right = 10..1, row +Y left->right = 11..20."""
import re, os
SRC=os.path.expanduser("~/KICAD/kicad_libs/easyeda_library/00_lcsc.pretty/CONN-SMD_20P-P0.40_HRS_DF40TC-20DP-0.4V.kicad_mod")
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST=os.path.join(REPO,"pcb/config_file/clvhd_stack.pretty/DF40C-20DP-0.4V_MATE.kicad_mod")
NAME="DF40C-20DP-0.4V_MATE"
t=open(SRC).read()
def renum(m):
    n=int(m.group(1)); x=float(m.group(2)); y=float(m.group(3))
    if n>20: return m.group(0)
    col=round((x+1.8)/0.4)+1          # 1..10 left->right
    new=10+col if y>0 else 11-col
    return m.group(0).replace(f"(pad {n} ",f"(pad {new} ",1)
t=re.sub(r'\(pad (\d+) smd rect \(at (-?[\d.]+) (-?[\d.]+) [\d.]+\)[^\n]*',renum,t)
t=t.replace("(module easyeda2kicad:CONN-SMD_20P-P0.40_HRS_DF40TC-20DP-0.4V",f"(module clvhd_stack:{NAME}")
t=t.replace("(fp_text value CONN-SMD_20P-P0.40_HRS_DF40TC-20DP-0.4V",f"(fp_text value {NAME}")
t=t.replace("(fp_circle (center -1.80 1.90) (end -1.75 1.90)","(fp_circle (center 1.80 -1.90) (end 1.85 -1.90)")  # pin-1 dot follows new pad 1
t=t.replace('\t(property "LCSC Part" "C424637")','\t(property "LCSC Part" "C424637")\n\t(descr "Hirose DF40C-20DP-0.4V(51) header, LCSC land pattern, pads renumbered as the mirror of the LCSC DF40C(2.0)-20DS receptacle so that pin n mates pin n (CleverHand stack, bottom face)")\n\t(tags "DF40 mezzanine header cleverhand stack")')
open(DST,"w").write(t)
print("wrote",DST)

# ---- symbol: LCSC DF40C-20DP-0.4V with the pins rearranged as the footprint rows (1..10 left, 11..20 right, DIP style) ----
import sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kicad_gen import symbol_text
SYM=os.path.join(REPO,"pcb/config_file/clvhd_stack.kicad_sym"); SNAME="DF40C-20DP-0.4V_MATE"
s=symbol_text("00_lcsc","DF40C-20DP-0.4V").replace('(symbol "00_lcsc:DF40C-20DP-0.4V"','(symbol "DF40C-20DP-0.4V"',1)
s=s.replace('"DF40C-20DP-0.4V','"'+SNAME)                                   # symbol and sub-unit names
s=re.sub(r'\(property\s*"Value"\s*"[^"]*"',' (property\n      "Value"\n      "DF40C-20DP-0.4V"',s,1)
s=re.sub(r'\(property\s*"Footprint"\s*"[^"]*"',' (property\n      "Footprint"\n      "clvhd_stack:'+NAME+'"',s,1)
def pin_at(m):
    n=int(m.group(3))
    if n<=10: at=f"(at -8.89 {11.43-2.54*(n-1):.2f} 0)"
    elif n<=20: at=f"(at 8.89 {-11.43+2.54*(n-11):.2f} 180)"
    else: at=m.group(2)
    return f"(pin passive line\n        {at}\n        (length 2.54)\n        (name \"{n}\""
s=re.sub(r'\(pin unspecified line\s*(\(at [^)]*\))\s*\(length 2.54\)\s*\(name "(\d+)"',lambda m: pin_at(re.match(r'(.*)',m.group(0)) and type("M",(),{"group":lambda self,i:{2:m.group(1),3:m.group(2)}[i]})()),s)
s=s.replace("\n","\n\t")
lib=open(SYM).read()
i=lib.find(f'(symbol "{SNAME}"')
if i>=0:                                    # replace an older copy
    i=lib.rfind("\n",0,i); depth=0; j=lib.index(f'(symbol "{SNAME}"'); k=j
    while True:
        c=lib[k]
        if c=="(": depth+=1
        elif c==")":
            depth-=1
            if depth==0: break
        k+=1
    lib=lib[:i]+lib[k+1:]
end=lib.rstrip().rfind(")")
lib=lib[:end].rstrip("\n")+"\n\t"+s+"\n)\n"
open(SYM,"w").write(lib); print("wrote symbol",SNAME,"into",SYM)
