"""Checks the DF40 stack pins of a board against the B20/H20 face maps (docs/bus/interfaces.md).
Usage: python3 scripts/check_stack.py <path/to/BOARD.kicad_sch> ... ; exports a netlist with kicad-cli to /tmp."""
import sys, os, subprocess, re, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from boards import B20, H20
def nets_of(sch):
    out="/tmp/"+os.path.basename(sch).replace(".kicad_sch",".xml")
    subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o",out,sch],check=True,capture_output=True)
    r=ET.parse(out).getroot()
    comps={c.get("ref"):(c.findtext("value"),c.findtext("footprint")) for c in r.iter("comp")}
    pin2net={}
    for net in r.iter("net"):
        for n in net.iter("node"): pin2net[(n.get("ref"),n.get("pin"))]=net.get("name")
    return comps,pin2net
def canon(n):
    n=n or ""; n=n.split("/")[-1]
    return {"+3.3V":"3V3","+BATT":"VIN"}.get(n,n)
def check(sch):
    comps,p2n=nets_of(sch); bad=[]
    cns=[r for r,(v,fp) in comps.items() if v and v.startswith("DF40C")]
    for ref in sorted(cns):
        v,fp=comps[ref]; ds="20DS" in v
        # guess the face from the nets
        got=[canon(p2n.get((ref,str(i+1)),"")) for i in range(20)]
        scoreB=sum(a==b for a,b in zip(got,B20)); scoreH=sum(a==b for a,b in zip(got,H20))
        face,exp=("B20",B20) if scoreB>=scoreH else ("H20",H20)
        diffs=[(i+1,exp[i],got[i]) for i in range(20) if got[i]!=exp[i]]
        print(f"{os.path.basename(sch)}: {ref} {'DS' if ds else 'DP'} {v} fp={fp} -> {face}, {20-len(diffs)}/20 match; deviations: {diffs}")
        if not ds:
            for m in ("21","22","23","24"):
                n=p2n.get((ref,m),"")
                if n and not n.startswith("unconnected-"): bad.append(f"{ref} mech pad {m} on net {n}")
    if bad: print("  PROBLEMS:",bad)
    return bad
if __name__=="__main__":
    problems=[]
    for sch in sys.argv[1:]: problems+=check(sch)
    sys.exit(1 if problems else 0)
