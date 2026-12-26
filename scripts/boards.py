"""Generates the v3 draft KiCad projects (schematic with all parts placed and netted by labels).
Usage: python3 scripts/boards.py [--overwrite] [--force] [BOARD ...]  (--force also regenerates the boards listed in HANDEDITED)
Symbols come from ~/KICAD/kicad_libs/easyeda_library/00_lcsc (downloaded with easyeda2kicad, see docs/v3_parts.md)
and from pcb/config_file/clvhd_stack.* (renumbered DF40 header footprint). Re-running with --overwrite discards manual edits;
COM_MOD_PAK and EMG_DAQ_ADS1292 are hand-edited and are patched by scripts/sch_patch.py instead."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from kicad_gen import *
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBS["clvhd_stack"]=REPO+"/pcb/config_file/clvhd_stack.kicad_sym"; LIBS["clvhd_parts"]=REPO+"/pcb/config_file/clvhd_parts.kicad_sym"
TPRO=REPO+"/pcb/hmi/communication/COM_MOD/COM_MOD.kicad_pro"; TPCB=REPO+"/pcb/hmi/communication/COM_MOD/COM_MOD.kicad_pcb"
P3="P:+3.3V"; G="P:GND"; VB="P:+BATT"; VBUS="P:VBUS"
def g(n): return "G:"+n
LC={"PIC":"C26081950","PCA":"C440032","INV":"C2872975","LED":"C2976072","SW":"C455280","DIO":"C78260","HC32":"C493490","PAK":"C5334557","FPC":"C2856802","HDR":"C51889474","IDC":"C41366809","SH":"C160402","E73":"C356849","CHG":"C424093","GAUGE":"C139621","RS":"C41427589","MIC":"C88419","USBC":"C165948","ESD":"C7519","DAC":"C627341","ESP":"C3013940","XTAL":"C47089401","ANT":"C76585","AP":"C51118","DRV":"C553134"}

# ---- DF40 stack joint (docs/bus/interfaces.md): DS = receptacle on the top face, DP = header on the bottom face.
# Two 20-pin face maps, LCSC sequential pin numbering (row 1 = pins 1..10, row 2 = 11..20, pin k faces pin 21-k).
B20=["GND","3V3","A0","A1","A2","A3","A4","STOP_IN","STOP_OUT","SDA","SCL","SCLK","PICO","POCI","AREF","AUX0","AUX1","AUX2","AUX3","VIN"]
H20=["START","CLK","CSB","PICO","SCLK","POCI","DRDY","GND","3V3","AREF","SDA_L","SCL_L","AUX0","AUX1","AUX2","GND","VIN","AUX3","AUX6","AUX7"]
def _net(name):
    return {"GND":G,"3V3":P3}.get(name, g(name))
def face(names,override=None):
    """pin number -> net for one 20-pin face; override = {line: net} in kicad_gen.part net syntax"""
    o=override or {}
    return {str(i+1):o.get(n,_net(n)) for i,n in enumerate(names)}
DS_FP="00_lcsc:CONN-SMD_DF40C-20DS-0.4V-51"; DP_FP="clvhd_stack:DF40C-20DP-0.4V_MATE"
JPB="Jumper:SolderJumper-2_P1.3mm_Bridged2Bar_RoundedPad1.0x1.5mm"; JPO="Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
WPAD="TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm"
# v2 cable order (18-way FPC pin -> net); STOP handled per connector
CABLE={"1":g("AUX0"),"2":P3,"3":G,"4":g("AUX2"),"5":g("A0"),"6":g("A1"),"7":g("A2"),"8":g("A3"),"9":g("A4"),"10":g("POCI"),"11":g("PICO"),"12":g("SCLK"),"14":g("AUX3"),"15":g("SDA"),"16":g("SCL"),"17":g("AUX1"),"18":g("AREF"),"19":G,"20":G}

def bridge_block(s,x,y,sda_l="SDA_L",scl_l="SCL_L"):
    s.text_box("I2C bridge: shared SDA/SCL <-> node-local segment, enabled while CSB is low",x-26,y-26,104,70)
    s.part("U","00_lcsc","PCA9306DQER",x,y,{"1":G,"2":P3,"3":g("SCL"),"4":g("SDA"),"5":g(sda_l),"6":g(scl_l),"7":"VREF2","8":"BR_EN"},lcsc=LC["PCA"])
    s.part("U","00_lcsc","SN74LVC1G04DPWR",x,y+30,{"5":P3,"3":G,"2":g("CSB"),"4":"BR_EN","1":"NC"},lcsc=LC["INV"])
    s.passive("R","200k",x+40,y,P3,"VREF2"); s.passive("C","100nF",x+50,y,P3,G)
    s.passive("R","10k",x+40,y+30,P3,g(sda_l)); s.passive("R","10k",x+50,y+30,P3,g(scl_l)); s.passive("C","100nF",x+60,y+30,P3,G)
def led_block(s,x,y,din="LED_DI"):
    s.part("D","00_lcsc","WS2812C-2020-V1",x,y,{"4":P3,"2":G,"3":din,"1":"NC"},lcsc=LC["LED"])
    s.passive("C","100nF",x+22,y,P3,G)
def drdy_diode(s,x,y):
    s.text_box("optional wired-OR: node DRDY (H20 pin 7) -> bus AUX0 (anode AUX0, cathode DRDY)",x-20,y-16,58,30)
    s.part("D","00_lcsc","BAT54SWT1G",x,y,{"1":g("AUX0"),"3":g("DRDY"),"2":"NC"},lcsc=LC["DIO"])
def button(s,x,y,net,pullup=True):
    s.part("SW","00_lcsc","TS-1088R-02026",x,y,{"1":net,"2":G},lcsc=LC["SW"])
    if pullup: s.passive("R","10k",x+15,y-10,P3,net)
def tp(s,x,y,net,fp="TestPoint:TestPoint_Pad_1.0x1.0mm"):
    if net.startswith("P:") and not net.startswith("P:GND"): net="G:"+net[2:]   # a supply pad gets a label: an up-arrow would point into the pad
    s.part("TP","Connector","TestPoint",x,y,{"1":net},value=net.replace("G:","").replace("P:",""),footprint=fp,stub=1.27)
def _passive_pins(s,key):
    """the EasyEDA symbols type every pin 'unspecified'; connector pins are passive (keeps ERC meaningful)"""
    s.libsyms[key]=s.libsyms[key].replace("(pin unspecified","(pin passive")
def df40_ds(s,x,y,nets,dnp=False,ref=None):
    r=s.part("CN","00_lcsc","DF40C",x,y,nets,value="DF40C(2.0)-20DS-0.4V",footprint=DS_FP,lcsc="C597932",dnp=dnp,ref=ref,
             desc="Hirose DF40 receptacle, 2.0 mm stacking height, top face (mates the header of the board above)")
    _passive_pins(s,"00_lcsc:DF40C"); return r
def df40_dp(s,x,y,nets,ref=None):
    """project symbol + footprint pair DF40C-20DP-0.4V_MATE: pins 1-10 / 11-20 laid out like the footprint rows"""
    n=dict(nets); n.update({"21":"NC","22":"NC","23":"NC","24":"NC"})
    return s.part("CN","clvhd_stack","DF40C-20DP-0.4V_MATE",x,y,n,value="DF40C-20DP-0.4V",footprint=DP_FP,lcsc="C424637",ref=ref,
                  desc="Hirose DF40 header, bottom face; clvhd_stack symbol/footprint with pads renumbered to mate pin n with DS pin n")
def stack_master(s,x,y,note="",refs=(None,None),h20_override=None):
    """COM module: H20 CLK is not driven by the COM MCU; solder jumper JP (open) copies the chain clock from bus AUX3"""
    s.text_box("DF40 stack joint, master: top DS = B20 (bus face), bottom DP = H20 (HMI face), same X-Y, pin-1 corners aligned. "
               "H20 CLK = chain ADC clock: bridge the AUX3-CLK jumper to take it from bus AUX3 (driven by the head). "+note,x-33,y-52,66,104)
    o={}; o.update(h20_override or {})
    df40_ds(s,x,y-22,face(B20),ref=refs[0]); df40_dp(s,x,y+22,face(H20,o),ref=refs[1])
    s.part("JP","Jumper","SolderJumper_2_Open",x+22,y+44,{"1":g("AUX3"),"2":g("CLK")},footprint=JPO,value="AUX3-CLK",
           desc="open by default; bridge to feed H20 CLK from the chain clock on bus AUX3")
def stack_bus(s,x,y,note=""):
    s.text_box("DF40 stack joint, bus board: bottom DP only = B20, mates the master's top DS. "+note,x-33,y-28,66,50)
    df40_dp(s,x,y,face(B20,{"VIN":g("VIN")}))
def stack_hmi(s,x,y,override=None,note="",last=False,used=None,brief=False):
    """HMI board: DS and DP both carry H20 with identical labels (pass-through). last=True: DS only, lines not in `used` left NC.
    brief=True: short note in small type under the pair (crowded hand-drawn sheets)."""
    txt=("DF40 stack joint (H20): DS top, DP bottom. "+note) if brief else (("DF40 stack joint, HMI: top DS and bottom DP both = H20, every pin passed through; the board taps the lines it uses. " if not last else
            "DF40 stack joint, last board: top DS = H20 only, unused lines left open. ")+note)
    s.text_box(txt,x-29 if brief else x-33,y-52,58 if brief else 66,52 if last else 96)
    n=face(H20,override)
    if last and used is not None: n={k:(v if H20[int(k)-1] in used else "NC") for k,v in n.items()}
    df40_ds(s,x,y-22,n)
    if not last: df40_dp(s,x,y+22,n)
def bus_bypass(s,x,y,idc=False):
    s.text_box("Power bypass: JP1 = cable IN->OUT 3V3 link, JP2 = cable->DF40 3V3 tap (bridged by default). Long chain: cut and feed a thick wire on W1/W2 (3V3), W3/W4 (GND). VIN has no cable conductor: W5/W6 = VIN wire pads only (no strap onto an AUX line, AUX0..3 stay 3.3 V logic)."
           if not idc else "Power bypass: the ribbon conductor is continuous through the IDC, so only JP2 (cable->DF40 3V3 tap, bridged) and the wire pads W1/W2 (3V3), W3/W4 (GND) exist. VIN has no cable conductor: W5/W6 = VIN wire pads only.",x-14,y-22,90,58)
    if not idc: s.part("JP","Jumper","SolderJumper_2_Bridged",x,y,{"1":"3V3_IN","2":"3V3_OUT"},footprint=JPB,value="IN-OUT 3V3",ref="JP1")
    s.part("JP","Jumper","SolderJumper_2_Bridged",x+25,y,{"1":"3V3_IN","2":P3},footprint=JPB,value="3V3 tap",ref="JP2")   # same name on FPC and IDC (interfaces §8)
    s.passive("R","100k",x+50,y,"3V3_IN",g("STOP_IN"),size="0402")   # bus 3V3 sense: at the head STOP_IN is unused and reads the cable 3V3 (interfaces §8)
    for i,(net,lab) in enumerate([("3V3_IN","W 3V3"),("3V3_IN","W 3V3"),(G,"W GND"),(G,"W GND"),(g("VIN"),"W VIN"),(g("VIN"),"W VIN")]):
        s.part("W","Connector","TestPoint",x+i*12,y+25,{"1":net},value=lab,footprint=WPAD,stub=1.27)
def pwr_flags(s,x,y):
    pass

# ============ COM_MOD_PIC ============
def com_mod_pic():
    s=Sheet("COM_MOD_PIC","COM_MOD_PIC - v3 communication module A (PIC16F13145 CLB)")
    s.text("PIC16F13145: CLB compares A0..A4 with CLBSWIN -> CSB (RC5). STOP chain on RB4/RB5. MSSP I2C client on RB6/RB7. LED on RA2. ICSP on RA0/RA1/MCLR. node-local DRDY/START/AUX6/AUX7 on RC7/RA4/RA5/RC6.",20,20,1.8)
    s.part("U","00_lcsc","PIC16F13145T-I_REB",90,90,{
        "1":"MCLR","2":g("CSB"),"3":g("A4"),"4":g("A3"),"5":g("AUX7"),"6":g("DRDY"),"7":g("SDA"),"8":g("SCL"),"9":g("STOP_OUT"),"10":g("STOP_IN"),
        "11":g("A2"),"12":g("A1"),"13":g("A0"),"14":"LED_DI","15":"ICSPCLK","16":"ICSPDAT","17":G,"18":P3,"19":g("AUX6"),"20":g("START"),"21":G},lcsc=LC["PIC"])
    s.passive("C","100nF",150,80,P3,G); s.passive("C","1uF",160,80,P3,G)
    s.passive("R","10k",150,110,P3,"MCLR"); s.passive("R","10k",160,110,P3,g("CSB")); s.passive("R","10k",170,110,P3,g("AUX6"))
    s.passive("R","100k",180,110,g("START"),G,size="0402")   # START low until the firmware drives it (bus README §5.5)
    tp(s,190,80,"ICSPDAT"); tp(s,200,80,"ICSPCLK"); tp(s,210,80,"MCLR")
    button(s,150,140,"MCLR",False)
    bridge_block(s,90,180)
    led_block(s,200,180); drdy_diode(s,250,180)
    stack_master(s,320,110)
    s.flag("+3.3V",20,250); s.flag("GND",30,250); s.text("power flags: 3V3 and GND come from the bus",15,245,1.3)
    return s
# ============ COM_MOD_PAK ============
def com_mod_pak():
    s=Sheet("COM_MOD_PAK","COM_MOD_PAK - v3 communication module B (HC32L110 + SLG46826)")
    s.text("HC32L110C6UA QFN-20 (CSP-16 rejected: inner balls not routable with JLC rules). v2 pinout kept: SDA P35, SCL P36, STOP_IN P31 (=SWCLK), STOP_OUT P02, LED P01. Freed ADD pins: P34/P33 = private I2C to the GreenPAK, P03/P15/P14/P32 = DRDY/START/AUX6/AUX7 (node-local), P23 user button.",20,20,1.8)
    s.part("U","00_lcsc","HC32L110C6UA-SFN20TR",90,100,{
        "1":"RESETB","2":"LED_DI","3":g("STOP_OUT"),"4":G,"5":"VCAP","6":P3,"7":g("DRDY"),"8":g("START"),"9":g("AUX6"),"10":"BTN",
        "11":"NC","12":"NC","13":"NC","14":"SWDIO","15":g("STOP_IN"),"16":g("AUX7"),"17":"PAK_SDA","18":"PAK_SCL","19":g("SDA"),"20":g("SCL"),"21":G},lcsc=LC["HC32"])
    s.passive("C","100nF",150,70,P3,G); s.passive("C","1uF",160,70,P3,G); s.passive("C","1uF",170,70,"VCAP",G)
    s.passive("R","10k",150,100,P3,"RESETB"); s.passive("R","10k",160,100,P3,g("CSB")); s.passive("R","10k",170,100,P3,g("AUX6"))
    s.passive("R","100k",180,100,g("START"),G,size="0402")   # START low until the firmware drives it (bus README §5.5)
    s.passive("R","4.7k",150,130,P3,"PAK_SDA"); s.passive("R","4.7k",160,130,P3,"PAK_SCL")
    tp(s,190,70,"SWDIO"); tp(s,200,70,"G:STOP_IN"); tp(s,210,70,"RESETB")
    s.text("SWCLK is shared with STOP_IN as in v2",185,62,1.3)
    button(s,150,160,"RESETB",False); button(s,190,160,"BTN")
    s.text("SLG46826: IO0..IO4 = A0..A4, IO5 = CSB (LUT compare written over PAK_SDA/PAK_SCL at enumeration)",20,215,1.8)
    s.part("U","00_lcsc","SLG46826V_C5334557",70,250,{"1":P3,"14":P3,"11":G,"8":"PAK_SCL","9":"PAK_SDA","2":g("A0"),"3":g("A1"),"4":g("A2"),"5":g("A3"),"6":g("A4"),"7":g("CSB"),
        "10":"NC","12":"NC","13":"NC","15":"NC","16":"NC","17":"NC","18":"NC","19":"NC","20":"NC"},lcsc=LC["PAK"])
    s.passive("C","100nF",110,240,P3,G)
    bridge_block(s,180,250)
    led_block(s,300,200); drdy_diode(s,340,200)
    stack_master(s,330,110)
    s.flag("+3.3V",20,300); s.flag("GND",30,300); s.text("power flags: 3V3 and GND come from the bus",15,295,1.3)
    return s
# ============ BUS_FPC ============
def bus_fpc():
    s=Sheet("BUS_FPC","BUS_FPC - passive bus board, two 18-way FPC (v2 cable pinout)")
    s.text("IN connector: pin k = v2 cable pin k. OUT connector is pin-reversed (pin k = cable pin 19-k). STOP: IN -> STOP_IN, OUT <- STOP_OUT.",20,20,1.8)
    nin=dict(CABLE); nin["13"]=g("STOP_IN"); nin["2"]="3V3_IN"
    s.part("J","00_lcsc","FPC-05F-18PH20",60,110,nin,lcsc=LC["FPC"],value="FPC IN")
    nout={}
    for k in range(1,19):
        src=str(19-k); nout[str(k)]=g("STOP_OUT") if src=="13" else ("3V3_OUT" if src=="2" else CABLE[src])
    nout["19"]=G; nout["20"]=G
    s.part("J","00_lcsc","FPC-05F-18PH20",140,110,nout,lcsc=LC["FPC"],value="FPC OUT")
    stack_bus(s,250,110)
    tp(s,90,180,"G:STOP_IN"); tp(s,105,180,"G:STOP_OUT")
    s.passive("C","100nF",140,180,P3,G)
    bus_bypass(s,60,230)
    s.flag("+3.3V",20,200); s.flag("GND",30,200)
    return s
# ============ BUS_IDC ============
def bus_idc():
    s=Sheet("BUS_IDC","BUS_IDC - passive bus board, one mid-ribbon 2x9 IDC tap + STOP neighbour link")
    s.text("Ribbon conductor k = v2 cable pin k (2x9 IDC: pin k = conductor k). Conductor 13 (STOP) is not used on the ribbon; STOP goes through J2 to the neighbours.",20,20,1.8)
    s.text("J1 placeholder: generic 2x09 1.27 mm header footprint; replace by the shrouded part (BXCONN / XUNPU 2x9 1.27 mm) once chosen.",20,26,1.5)
    nid={str(k):CABLE[str(k)] for k in range(1,19) if k!=13}; nid["13"]="NC"; nid["2"]="3V3_IN"
    s.part("J","Connector_Generic","Conn_02x09_Odd_Even",70,110,nid,value="IDC 2x9 1.27",footprint="Connector_PinHeader_1.27mm:PinHeader_2x09_P1.27mm_Vertical_SMD")
    s.part("J","00_lcsc","SM02B-SRSS-TB(LF)(SN)",150,110,{"1":g("STOP_IN"),"2":g("STOP_OUT"),"3":G,"4":G},lcsc=LC["SH"],value="STOP link")
    s.text("STOP link: pin1 = STOP_IN (from previous node), pin2 = STOP_OUT (to next node); crossed 2-wire cable",120,125,1.3)
    stack_bus(s,250,110)
    s.passive("C","100nF",140,180,P3,G)
    bus_bypass(s,60,230,idc=True)
    s.flag("+3.3V",20,200); s.flag("GND",30,200)
    return s
# ============ common controller blocks (power from lyeons/device V6, ESP RF from axonctrl SA_S3_RHD2132) ============
# Sheet style follows the two reference sheets: one dashed, titled frame per function (Sheet.block), the power chain down the
# left column with power-flow arrows, the MCU in the middle, connectors and bus parts on the right. Every block takes the
# top-left corner of its frame. Passives are drawn as on the references: decoupling caps hang off a rail wired to the supply
# pin (past the label column), tied pins share a short wire, series parts sit inline and horizontal, pull-ups and RC parts are
# wired to the pin rather than joined by labels.
SYS="SYS"   # charger power-path output: LDO input and stack VIN (battery, or USB when plugged)
def hang(s,x,y,kind,val,size="0201",lcsc=None,to=G,junction=True,dnp=False):
    """vertical passive hanging from the wire point (x, y): pin 1 on the point, pin 2 to `to` (power symbol or label)"""
    r=s.passive(kind,val,x,y+3.81,"~",to,size,lcsc,dnp=dnp)
    if junction: s.j(x,y)
    return r
def inline(s,x,y,kind,val,n1="~",n2="~",size="0201",lcsc=None,dnp=False,compact=False):
    """horizontal passive: pin 1 at (x, y), pin 2 at (x + 7.62, y)"""
    return s.passive(kind,val,x+3.81,y,n1,n2,size,lcsc,rot=90,dnp=dnp,compact=compact)
def rail(s,ref,pin,dx):
    """wire from a pin straight out by dx (negative = to the left); returns the far end"""
    x,y=s.P(ref,pin); s.w((x,y),(x+dx,y)); return (x+dx,y)
def tie(s,ref,pa,pb,dx):
    """join two pins of the same side with a short wire dx out from their tips; returns the joint on pin pa's row"""
    (xa,ya),(xb,yb)=s.P(ref,pa),s.P(ref,pb)
    s.w((xa,ya),(xa+dx,ya),(xb+dx,yb),(xb,yb)); return (xa+dx,ya)
def usbc_block(s,fx,fy,data):
    s.block("USB-C - "+("USB 2.0 device" if data else "charge only"),fx,fy,110,62,"conn",
            ("Native USB on GPIO19/20 through 22R (as SA_S3). " if data else "The nRF54L15 has no USB: D+/D- open, firmware over SWD. ")+
            "CC1/CC2 5.1k on the CC pins = sink (SA_S3 had them on SBU: not copied). 1 uF on VBUS = charger input cap. TVS on VBUS.")
    n={"1":G,"12":G,"13":G,"14":G,"2":VBUS,"11":"~","4":"~","10":"~","3":"NC","9":"NC"}
    n.update({"6":"USB_DP","8":"USB_DP","5":"USB_DN","7":"USB_DN"} if data else {"5":"NC","6":"NC","7":"NC","8":"NC"})
    J=s.part("J","00_lcsc","TYPE-C16PIN2MD",fx+48,fy+35,n,lcsc="C2765186")
    for pin in ("4","10"):                       # CC pull-downs inline, straight to GND (SA_S3 style)
        x,y=s.P(J,pin); inline(s,x-10.16,y,"R","5.1k",compact=True); s.w((x-2.54,y),(x,y)); s.power("GND",x-10.16,y,270)
    x,y=rail(s,J,"11",-20.32); s.power("VBUS",x,y,0); hang(s,x+2.54,y,"C","1uF","0402")
    s.part("D","00_lcsc","PGB1010402KR",fx+92,fy+54,{"2":VBUS,"1":G},lcsc="C10676",value="TVS VBUS")
    if data: inline(s,fx+80,fy+30,"R","22","USB_DP","D+"); inline(s,fx+80,fy+40,"R","22","USB_DN","D-")
def charger_block(s,fx,fy):
    s.block("Battery charger - BQ25180",fx,fy,110,52,"power",
            "Linear charger + power path: IN = VBUS, SYS = LDO input and stack VIN, BAT = cell. I2C-programmed (100 mA default). "
            "TS: 10k to GND = 25 C (the pouch has no NTC; TS can also be disabled over I2C).")
    U=s.part("U","00_lcsc","BQ25180YBGR",fx+50,fy+28,{"A2":g("VBUS"),"C2":"~","B2":"~","A1":"CHG_INT_N","B1":g("SCL_L"),"C1":g("SDA_L"),"D1":"~","D2":G},lcsc="C3682423")
    x,y=rail(s,U,"B2",-17.78); s.label(SYS,x,y,180); hang(s,x+2.54,y,"C","10uF","0402")
    x,y=rail(s,U,"C2",22.86); s.power("+BATT",x,y,0); hang(s,x,y,"C","1uF","0402")
    x,y=s.P(U,"D1"); inline(s,x,y,"R","10k",compact=True); s.power("GND",x+7.62,y,0)
def gauge_block(s,fx,fy):
    s.block("Battery fuel gauge - MAX17048",fx,fy,110,38,"power","ModelGauge on the cell, no sense resistor. VDD and CELL on BAT, CTG and QSTRT to GND. ALRT open drain (MCU pull-up).")
    U=s.part("U","00_lcsc","MAX17048G+T10",fx+52,fy+21,{"2":"~","3":"~","1":"~","4":G,"6":G,"9":G,"5":"GG_ALRT_N","7":g("SCL_L"),"8":g("SDA_L")},lcsc="C2682616")
    x,y=tie(s,U,"2","3",-2.54); s.j(x,y); s.w((x,y),(x-12.7,y)); s.power("+BATT",x-12.7,y,0); hang(s,x-10.16,y,"C","1uF","0402")
    x,y=rail(s,U,"1",-2.54); s.power("GND",x,y,270)
def battery_block(s,fx,fy):
    s.block("Battery connector",fx,fy,56,26,"power","LiPo pouch on a lead, Molex Pico-EZmate (1.55 mm high).")
    s.part("J","Connector","Conn_01x02_Pin",fx+14,fy+16,{"1":VB,"2":G},value="BATTERY",footprint="clvhd_parts:CONN-SMD_2P-P1.20_781710002",lcsc="C505023",
           desc="Molex Pico-EZmate 78171-0002 (1.2 mm pitch, 1.55 mm high); pin 1 = +BATT")
def ldo_block(s,fx,fy,ldo):
    s.block("Voltage reg. 3V3 - "+("TPS7A0233 (200 mA)" if ldo=="TPS7A02" else "TPS74633 (1 A)"),fx,fy,110,38,"reg",
            "From SYS, EN tied to IN. "+("Enough for the nRF54L15 and one node." if ldo=="TPS7A02" else "Wi-Fi TX peaks ~350 mA (as SA_S3)."))
    if ldo=="TPS7A02":
        U=s.part("U","00_lcsc","TPS7A0233PDQNR",fx+56,fy+22,{"4":"~","3":"~","1":"~","2":"~","5":"~"},lcsc="C2860046"); cin,cout,size,ip,ep,en,gp="1uF","1uF","0402","4","5","3","2"
    else:
        U=s.part("U","00_lcsc","TPS74633PQWDRVRQ1",fx+56,fy+24,{"6":"~","4":"~","1":"~","3":"~","7":"~","2":"NC","5":"NC"},lcsc="C2876216"); cin,cout,size,ip,ep,en,gp="10uF","10uF","0402","6","7","4","3"
    x,y=rail(s,U,ip,15.24); s.label(SYS,x,y,0); hang(s,x-5.08,y,"C",cin,size)
    jx,jy=tie(s,U,ip,en,2.54); s.j(jx,jy)
    x,y=rail(s,U,ep,2.54); s.power("GND",x,y,90)
    x,y=rail(s,U,gp,-2.54); s.power("GND",x,y,0)
    x,y=rail(s,U,"1",-15.24); s.power("+3.3V",x,y,0); hang(s,x,y,"C",cout,size)
def dac_block(s,fx,fy):
    s.block("AREF DAC - MCP4728 (optional)",fx,fy,110,40,"periph","VOUTA -> 0R (not fitted) -> AREF. Fit the 0R only when the setup uses AREF as a DC reference, never with the RLD bus (bus README 3.5).")
    U=s.part("U","00_lcsc","MCP4728A0T-E_UN",fx+50,fy+25,{"1":"~","10":G,"2":g("SCL_L"),"3":g("SDA_L"),"4":G,"5":"NC","6":"~","7":"NC","8":"NC","9":"NC"},lcsc=LC["DAC"])
    x,y=rail(s,U,"1",-22.86); s.power("+3.3V",x,y,0); hang(s,x+2.54,y,"C","100nF")
    x,y=s.P(U,"6"); inline(s,x,y,"R","0R AREF","~",g("AREF"),"0402",dnp=True)
def stack_block(s,fx,fy,note):
    s.block("DF40 stack joint",fx,fy,118,120,"conn",
            "Top DS = B20 (bus face): chain head only, not fitted on a mono node; 3V3 sourced, STOP_IN = bus 3V3 sense. "
            "Bottom DP = H20 (HMI face): SDA_L/SCL_L on the private I2C bus, VIN = charger SYS. "+note)
    df40_ds(s,fx+40,fy+38,face(B20,{"VIN":SYS}),dnp=True); df40_dp(s,fx+40,fy+92,face(H20,{"VIN":SYS}))
def aux_block(s,fx,fy):
    s.block("AUX series resistors",fx,fy,58,52,"periph","The head drives cable lines shared by every node: 330R limits a conflict to ~8 mA; AUX3 (chain clock) 100R.")
    for i,(n,v) in enumerate((("AUX0","330"),("AUX1","330"),("AUX2","330"),("AUX3","100"))):
        inline(s,fx+22,fy+20+i*7.62,"R",v,n+"_MCU",g(n),"0201",lcsc={"330":"C516485","100":"C270366"}[v])   # conflict 21/33 mW < 50 mW
def pull_block(s,fx,fy):
    s.block("Private I2C pull-ups, bus sense",fx,fy,58,52,"periph","10k on SDA_L/SCL_L (charger, gauge, DAC, H20). STOP_IN 1M pull-down = bus 3V3 sense. START 100k low until driven.")
    s.passive("R","10k",fx+10,fy+34,P3,g("SDA_L")); s.passive("R","10k",fx+22,fy+34,P3,g("SCL_L"))
    s.passive("R","1M",fx+34,fy+34,g("STOP_IN"),G); s.passive("R","100k",fx+46,fy+34,g("START"),G)
def led_block13(s,fx,fy):
    s.block("RGB LED",fx,fy,56,26,"periph","WS2812E-1313 on 3V3 (data at 3.3 V, as SA_S3).")
    D=s.part("D","00_lcsc","WS2812E-1313",fx+18,fy+16,{"4":"~","2":G,"3":"LED_DI","1":"NC"},lcsc="C5446700")
    x,y=rail(s,D,"4",15.24); s.power("+3.3V",x,y,0); hang(s,x,y,"C","100nF")
def power_arrows(s):
    s.arrow([(62,76),(62,82)]); s.arrow([(122,108),(126,108),(126,33),(130,33)])
# ============ CTRL_NRF54L15 ============
def ctrl_nrf():
    """Shared blocks (charger, gauge, battery, DAC with its test pins, LED, AUX series R, pull-ups, stack joint, power flags,
    arrows, USB-C without its data parts) are copied from the hand-edited CTRL_ESP32S3 sheet, the style master since
    2026-12-04 (scripts/sch_transplant.py). The nRF-only blocks (regulator, MCU, debug pads) are drawn in the same style and
    frames."""
    import sch_transplant as tp_
    src=os.path.join(REPO,"pcb/controller/node/CTRL_ESP32S3/CTRL_ESP32S3.kicad_sch")
    s=Sheet("CTRL_NRF54L15","CTRL_NRF54L15 - nRF54L15 controller node (Raytac AN54LV-15)"); s.glob_all=True
    F=tp_.frames(src)
    shared=[t for t in F if t.startswith(("USB-C","Battery charger","Battery fuel gauge","Battery connector","AREF DAC","RGB LED",
                                          "AUX series","Private I2C","DF40 stack"))]
    flags=(140,24,46,16)                                                    # power-flag cluster above the stack joint
    def keep(kind,x,y,blk):
        if kind=="polyline" and "(color 132 0 0 1)" in blk: return True     # power-flow arrows
        return any(tp_.in_rect(F[t],x,y) for t in shared) or tp_.in_rect(flags,x,y)
    usb=F[[t for t in shared if t.startswith("USB-C")][0]]
    tp_.transplant(s,src,keep,drop={"R3","R4"},drop_labels={"D+","D-"},rename={
        "USB-C - USB 2.0 device":"USB-C - USB-UART bridge",
        "Native USB on GPIO19/20 through 22R. \\n":"D+/D- straight to the CH343P bridge (no series R).\\n"})
    J=(52.07,43.18)                                                         # receptacle in the copied USB block: rejoin DN1/DP2 (pins 7, 8)
    for k in (2,3): s.w((33.02,J[1]-3.81+2.54*k),(J[0]-11.43,J[1]-3.81+2.54*k))   # with the USB_DN/USB_DP labels the 22R used to sit on
    # ---- regulator, in the ESP frame: TPS7A0233 (200 mA)
    fx,fy,fw,fh=F[[t for t in F if t.startswith("Voltage reg")][0]]
    s.block("Voltage reg. 3V3 - TPS7A0233 (200 mA)",fx,fy,fw,fh,"reg","From SYS, EN tied to IN.\nEnough for the nRF54L15 and one node.")
    U=s.part("U","00_lcsc","TPS7A0233PDQNR",100.33,30.48,{"4":"~","3":"~","1":"~","2":"~","5":"~"},lcsc="C2860046")
    x,y=rail(s,U,"4",3.81); hang(s,x,y,"C","1uF","0402",to="~"); s.power("GND",x,y+7.62,0); s.w((x,y),(x+3.81,y)); s.label(SYS,x+3.81,y,0)
    jx,jy=tie(s,U,"4","3",2.54); s.j(jx,jy)
    x,y=rail(s,U,"5",2.54); s.power("GND",x,y,90)
    s.power("GND",*s.P(U,"2"),0)
    x,y=rail(s,U,"1",-7.62); s.power("+3.3V",x,y,0); hang(s,x,y,"C","1uF","0402",to="~"); s.power("GND",x,y+7.62,0)   # GND right at the cap pins (ESP style)
    # ---- MCU, in the ESP MCU frame
    fx,fy,fw,fh=F[[t for t in F if t.startswith("MCU")][0]]
    s.block("MCU - Raytac AN54LV-15 (nRF54L15 BLE module)",fx,fy,fw,fh,"mcu",
            "Pre-certified module (consigned, not stocked by JLC), as lyeons/device V6. 4.7 uH between DCC and DECD = DC/DC.\n"
            "SPIM00 on P2.01/02/04/05. TWIM and PWM on port 1, clock lines on clock pins (CLK P1.03, SCL_L P1.04, SCL P1.08).\n"
            "Port 2 has no interrupts: only outputs there (A0..A4, STOP_OUT, START). P1.09-P1.12 next to the radio: unused.\n"
            "LFCLK from the internal RC (P1.00/P1.01 used as GPIO).",chars=150)
    U=s.part("U","clvhd_parts","AN54LV-15",140.97,110.49,{
        "20":"~",**{str(k):G for k in (1,15,31,40,42,*range(44,56))},"28":"~","30":"~","9":"SWDIO","11":"SWDCLK","43":"NRESET",
        "5":g("AUX6"),"4":g("AUX7"),"7":"BTN","3":"CHG_INT_N","2":"GG_ALRT_N",
        "33":g("DRDY"),"32":g("STOP_IN"),"29":"AUX2_MCU","27":g("CLK"),"25":g("SCL_L"),"23":g("SDA_L"),"22":g("SDA"),"21":"AUX0_MCU","19":g("SCL"),
        "35":"AUX3_MCU","36":"LED_DI","34":"AUX1_MCU","38":"NC","41":g("UART_TX"),"39":g("UART_RX"),"37":"NC",
        "12":g("A0"),"17":g("SCLK"),"24":g("PICO"),"26":g("A1"),"14":g("POCI"),"10":g("CSB"),"16":g("A2"),"18":g("A3"),"8":g("A4"),"13":g("STOP_OUT"),"6":g("START")},
        footprint="clvhd_parts:Raytac_AN54LV-15",value="AN54LV-15",desc="Raytac AN54LV-15 nRF54L15 module, consigned part")
    x,y=rail(s,U,"20",-27.94); s.power("+3.3V",x,y,0)                 # VDD caps close together, past the label column (ESP style)
    hang(s,x+12.7,y,"C","4.7uF","0402",lcsc="C23733"); hang(s,x+6.35,y,"C","1uF"); hang(s,x,y,"C","100nF",junction=True)
    (xa,ya),(xb,yb)=s.P(U,"28"),s.P(U,"30")                            # DC/DC inductor hanging from DCC, back into DECD (lyeons)
    xl=xa-7.62; s.w((xa,ya),(xl,ya)); hang(s,xl,ya,"L","4.7uH","0603",lcsc="C114862",to="~",junction=False)
    s.w((xl,ya+7.62),(xa-2.54,ya+7.62),(xa-2.54,yb),(xb,yb))
    # ---- debug pads and button, in the ESP frame, same pad positions and labels as there
    fx,fy,fw,fh=F[[t for t in F if t.startswith("Reset, button")][0]]
    s.block("Reset, button, debug pads",fx,fy,fw,fh,"conn","One button, five pads (same order as CTRL_ESP32S3). BTN on P0.02 (internal pull-up).\n"
            "Pads: SWDIO, SWDCLK, NRESET, 3V3, GND (SWD; console on RTT).",chars=110)
    SW=s.part("SW","00_lcsc","TS-1088R-02026",158.75,203.2,{"1":"~","2":"~"},value="USER",lcsc=LC["SW"])
    x,y=rail(s,SW,"2",1.27); s.power("GND",x,y,0)
    s.w((153.67,203.2),(151.13,203.2)); s.label("BTN",151.13,203.2,180)
    for i,n in enumerate(("SWDIO","SWDCLK","NRESET",P3,G)): tp(s,171.45+i*7.62,195.58,n)
    # ---- USB-UART bridge (flashing through MCUboot serial recovery / mcumgr, console over USB)
    s.block("USB-UART bridge - CH343P",262,14,112,64,"periph",
            "USB console and flashing (MCUboot serial recovery / mcumgr; MCUboot itself goes in once over SWD).\n"
            "Datasheet scheme 7.4: VDD5 = USB VBUS, V3 0.1 uF, VIO = board 3V3 (2 uA, no back-feed when USB is absent).\n"
            "UD+/UD- straight to the connector, VBUS pin to VBUS. UART on P1.10 (TX) / P1.11 (RX) through 330R: those pins sit\n"
            "next to the radio (lyeons V6 notes: < 1 MHz with 330R).\n"
            "DTR/RTS unused: updates through mcumgr from the app; MCUboot recovery = hold USER at reset (or SWD).",chars=150)
    CH=s.part("U","00_lcsc","CH343P",312.42,50.8,{"1":P3,"2":G,"3":VBUS,"4":"~","5":"~","6":"~","7":"L:USB_DP","8":"L:USB_DN",
        "9":VBUS,"10":"NC","11":"NC","12":"NC","13":"NC","14":"NC","15":"NC","16":"NC","17":G},lcsc="C2846043")
    x,y=s.P(CH,"4"); inline(s,x-7.62,y,"R","330",g("UART_RX"),"~","0402",compact=True)   # CH343 TXD -> nRF RX
    x,y=s.P(CH,"5"); inline(s,x-7.62,y,"R","330",g("UART_TX"),"~","0402",compact=True)   # nRF TX -> CH343 RXD
    s.passive("C","100nF",340,66,VBUS,G)                              # VDD5 only: VIO (uA) shares the board 3V3 decoupling
    x,y=rail(s,CH,"6",-22.86); hang(s,x,y,"C","100nF",junction=False)   # V3: regulator output, 0.1 uF (rail past the label column)
    s.flag("+3.3V",189.23,29.21)                                      # the TPS7A0233 pins are untyped: flag the 3V3 rail
    s.annotate()
    return s
# ============ CTRL_ESP32S3 ============
def ctrl_esp():
    s=Sheet("CTRL_ESP32S3","CTRL_ESP32S3 - ESP32-S3FH4R2 controller node (chip-down)"); s.glob_all=True
    usbc_block(s,12,14,data=True); charger_block(s,12,82); gauge_block(s,12,140); battery_block(s,12,184); dac_block(s,12,216)
    ldo_block(s,130,14,"TPS746")
    s.block("MCU - ESP32-S3FH4R2 (chip-down) and RF",130,58,154,170,"mcu",
            "Core copied from axonctrl SA_S3_RHD2132 (Wi-Fi validated 2026-01). RF: LNA_IN - 3.3 pF shunt - 2.2 nH series - 3.3 pF shunt - TI SWRA117D PCB antenna; "
            "u.FL option: fit the 0R (not fitted) and cut the antenna feed. VDD3P3 (pins 2-3) through 2.2 nH + 100 nF. VDD_SPI is a supply output (in-package flash): "
            "decoupled only. 40 MHz 2016 crystal with 10 pF load caps, no series L. GPIO33-37 free with the quad PSRAM; GPIO45/46 straps left open.",chars=150)
    U=s.part("U","00_lcsc","ESP32-S3FH4R2",200,160,{
        "2":"~","3":"~","20":"~","46":"~","55":"~","56":"~","29":"~","57":G,"4":"CHIP_PU","5":"BTN","1":"~","53":"~","54":"~","25":"D-","26":"D+","49":"U0TXD","50":"U0RXD",
        "17":g("SCLK"),"16":g("PICO"),"18":g("POCI"),"15":g("CSB"),"14":g("AUX7"),"9":"AUX0_MCU","10":"AUX1_MCU","11":"AUX2_MCU","12":g("A3"),"13":g("A4"),"19":g("STOP_OUT"),
        "6":g("SDA"),"7":g("SCL"),"8":g("DRDY"),"23":g("SCL_L"),"24":g("START"),"27":g("AUX6"),"43":"LED_DI","38":"NC","39":g("A0"),"40":g("A1"),"41":g("A2"),"42":g("CLK"),"44":"CHG_INT_N","45":"AUX3_MCU",
        "47":"GG_ALRT_N","21":g("STOP_IN"),"22":g("SDA_L"),"28":"NC","30":"NC","31":"NC","32":"NC","33":"NC","34":"NC","35":"NC","36":"NC","37":"NC","48":"NC","51":"NC","52":"NC"},lcsc=LC["ESP"])
    _passive_pins(s,"00_lcsc:ESP32-S3FH4R2")   # EasyEDA types every pin unspecified
    # RF: LNA_IN up and left into the pi-match, antenna above it, 0R to the u.FL
    x1,y1=s.P(U,"1"); yr=y1-27.94; A=(x1-10.16,yr); B=(x1-30.48,yr)
    s.w((x1,y1),(x1-1.27,y1),(x1-1.27,yr),A); hang(s,*A,"C","3.3pF",lcsc="C76906")
    s.w(A,(A[0]-5.08,yr)); inline(s,A[0]-12.7,yr,"L","2.2nH",size="0402",lcsc="C91240"); s.w((A[0]-12.7,yr),B); hang(s,*B,"C","3.3pF",lcsc="C76906")
    s.w(B,(B[0],yr-10.16)); s.part("AE","Device","Antenna_Shield",B[0],yr-15.24,{"1":"~","2":G},value="SWRA117D",footprint="RF_Antenna:Texas_SWRA117D_2.4GHz_Left",stub=1.27,
                                  desc="TI SWRA117D 2.4 GHz inverted-F PCB trace antenna (copper only), left feed")
    s.w(B,(B[0]-2.54,yr)); inline(s,B[0]-10.16,yr,"R","0R u.FL","UFL","~",dnp=True)
    s.part("RF","00_lcsc","BWIPX-1-001E",x1-3.81,yr-16.51,{"1":"UFL","2":G,"3":G},lcsc="C496552",dnp=True)
    # VDD3P3 (pins 2-3): tied, 2.2 nH from 3V3, 100 nF on the pin side
    jx,jy=tie(s,U,"2","3",-2.54); s.j(jx,jy); s.w((jx,jy),(x1-27.94,jy)); hang(s,x1-22.86,jy,"C","100nF")
    inline(s,x1-35.56,jy,"L","2.2nH",size="0402",lcsc="C91240"); s.power("+3.3V",x1-35.56,jy,0)
    # VDD3P3_RTC (pin 20), VDD3P3_CPU (pin 46), VDDA (55-56): rails past the label columns, caps hanging off them
    x,y=rail(s,U,"20",-27.94); s.power("+3.3V",x,y,0); hang(s,x+2.54,y,"C","100nF")
    x,y=rail(s,U,"46",22.86); s.power("+3.3V",x,y,0); hang(s,x,y,"C","100nF",junction=True)
    jx,jy=tie(s,U,"56","55",2.54); s.j(jx,jy); yv=jy-33.02; s.w((jx,jy),(jx,yv),(jx+30.48,yv)); s.power("+3.3V",jx,yv,0); s.j(jx,yv)
    hang(s,jx+10.16,yv,"C","10uF","0402"); hang(s,jx+20.32,yv,"C","1uF"); hang(s,jx+30.48,yv,"C","100nF",junction=False)
    # crystal under its pins: XTAL_N (lower row) to the nearer pin, XTAL_P to the farther one, so the wires never cross
    # crystal above its pins: XTAL_P (upper row) to the near pin, XTAL_N to the far one, so the wires never cross
    # (the two crystal terminals are interchangeable: pin 1 takes XTAL_P here)
    (xp,yp),(xn,yn)=s.P(U,"54"),s.P(U,"53"); yx=s.P(U,"56")[1]-12.7; xa=xp+17.78; xb=xa+7.62
    s.w((xp,yp),(xa,yp),(xa,yx)); s.w((xn,yn),(xb,yn),(xb,yx))
    s.part("Y","Device","Crystal_GND24",xa+3.81,yx,{"1":"~","3":"~","2":G,"4":G},value="40MHz",footprint="00_lcsc:CRYSTAL-SMD_4P-L2.0-W1.6-BL",lcsc="C37635335")
    s.w((xa,yx),(xa-7.62,yx)); hang(s,xa-7.62,yx,"C","10pF",junction=False); s.j(xa,yx)
    s.w((xb,yx),(xb+7.62,yx)); hang(s,xb+7.62,yx,"C","10pF",junction=False); s.j(xb,yx)
    x,y=rail(s,U,"29",20.32); hang(s,x-10.16,y,"C","100nF"); hang(s,x,y,"C","1uF",junction=False)
    s.block("Reset, button, debug pads",130,232,154,46,"conn",
            "Same set as CTRL_NRF54L15: one button, five pads. BTN = GPIO0: boot strap at reset (hold to force USB download), user button afterwards (SA_S3 has only this one). "
            "CHIP_PU: 10k + 1 uF RC power-on reset, reset by the RST pad or a USB reset. Pads: TX, RX, RST, 3V3, GND.")
    n=(118*1.27,201*1.27)                                  # CHIP_PU: pull-up from above, label to the left, cap below, reset pad to the right
    s.passive("R","10k",n[0],n[1]-3.81,P3,"~"); s.w(n,(n[0]-2.54,n[1])); s.label("CHIP_PU",n[0]-2.54,n[1],180); s.j(*n)
    s.w(n,(n[0]+5.08,n[1])); hang(s,n[0]+5.08,n[1],"C","1uF",junction=False)
    n=(154*1.27,201*1.27)                                  # BTN on GPIO0: pull-up, button to GND
    s.passive("R","10k",n[0],n[1]-3.81,P3,"~"); s.w(n,(n[0]-2.54,n[1])); s.label("BTN",n[0]-2.54,n[1],180); s.j(*n)
    s.w(n,(n[0]+12.7,n[1])); s.part("SW","00_lcsc","TS-1088R-02026",n[0]+17.78,n[1],{"1":"~","2":G},value="BOOT/USER",lcsc=LC["SW"])
    for i,net in enumerate(("U0TXD","U0RXD","CHIP_PU",P3,G)): tp(s,(190+i*6)*1.27,248,net)
    stack_block(s,290,14,"AUX0..3 through series R; DRDY, START, AUX6, AUX7 on GPIO.")
    aux_block(s,290,140); pull_block(s,350,140); led_block13(s,290,198)
    power_arrows(s); s.arrow([(185,52),(185,58)])
    s.flag("VBUS",352,205); s.flag("+BATT",368,205); s.flag("GND",384,205)   # +3.3V is driven by the TPS74633 power-output pin
    s.part("#FLG","power","PWR_FLAG",400,205,{"1":SYS},value="PWR_FLAG",footprint="")
    return s
# ============ CTRL_XIAO ============
def ctrl_xiao():
    """mono-node shield for any 14-pin Seeed XIAO (docs/img/xiao_options.svg, option A): the XIAO brings USB-C, charger, LDO,
    LED and button; the shield is the H20 stack joint, the bus passives of the CTRL boards and the battery plug"""
    s=Sheet("CTRL_XIAO","CTRL_XIAO - shield for a Seeed XIAO module (mono node)"); s.glob_all=True
    s.block("XIAO module (any 14-pin XIAO, castellated SMD)",12,14,150,96,"mcu",
            "11 GPIO for 11 H20 lines: SPI on the XIAO SPI pins (D8 SCK, D9 MISO, D10 MOSI), I2C on its I2C pins (D4 SDA, D5 SCL) = node-local bus, "
            "D0 DRDY (interrupt), D1 CSB, D2 CLK (PWM), D3 START, D6/D7 AUX6/AUX7. AUX0..AUX3 not driven: no FLEX_ADS12 decoder, no chain head (no B20 face). "
            "3V3 from the XIAO's LDO feeds the stack. BAT+/BAT- = the XIAO's underside battery pads (nRF52840, ESP32-S3, ESP32-C3 share the position; "
            "BAT- on the USB side per Seeed's ESP32-S3 wiki: check on the module before plugging a battery).",chars=160)
    U=s.part("U","clvhd_parts","XIAO",70,66,{"1":g("DRDY"),"2":g("CSB"),"3":g("CLK"),"4":g("START"),"5":g("SDA_L"),"6":g("SCL_L"),"7":g("AUX6"),
        "8":g("AUX7"),"9":g("SCLK"),"10":g("POCI"),"11":g("PICO"),"12":"~","13":"~","14":"NC","15":VB,"16":G},
        footprint="clvhd_parts:XIAO-SMD-BAT",value="XIAO",desc="Seeed Studio XIAO (nRF52840, ESP32-S3, ESP32-C3 ...), soldered by its castellations")
    x,y=rail(s,U,"13",2.54); s.power("GND",x,y,90)
    x,y=rail(s,U,"12",35.56); s.power("+3.3V",x,y,0)                # past the label column, caps hanging off it
    hang(s,x-10.16,y,"C","10uF","0402"); hang(s,x,y,"C","100nF",junction=True)
    s.block("Bus passives (as on the CTRL boards)",168,14,110,46,"periph","10k pull-ups on the node-local I2C (SDA_L/SCL_L, H20). START 100k low until the XIAO drives it (bus README 5.5).")
    s.passive("R","10k",182,40,P3,g("SDA_L")); s.passive("R","10k",194,40,P3,g("SCL_L")); s.passive("R","100k",206,40,g("START"),G)
    s.block("VIN select",168,66,110,44,"power","Stack VIN (haptic drivers): battery by default (bridged 1-2, like SYS on the CTRL boards), or 3V3 (cut 1-2, bridge 2-3). "
            "The XIAO's 5V pin is USB only: not connected.")
    s.part("JP","Jumper","SolderJumper_3_Bridged12",200,92,{"1":VB,"2":g("VIN"),"3":P3},value="VIN BATT|3V3",
           footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm_NumberLabels",desc="VIN source: 1-2 battery (default), 2-3 3V3")
    battery_block(s,12,116)
    s.block("DF40 stack joint (H20 only)",168,116,110,80,"conn",
            "Bottom DP = H20 (HMI face): mono node only, no top DS. AUX0..AUX3 and AREF open (no XIAO pin, no DAC: a module keeps its own RLD). Same H20 map as CTRL_NRF54L15 / CTRL_ESP32S3.")
    df40_dp(s,210,160,face(H20,{"VIN":g("VIN"),"AUX0":"NC","AUX1":"NC","AUX2":"NC","AUX3":"NC","AREF":"NC"}))
    s.flag("+BATT",30,180); s.flag("GND",48,180)   # +3.3V is driven by the XIAO's 3V3 power-output pin
    return s
# ============ VIB_DRV2625 ============
def vib_drv():
    s=Sheet("VIB_DRV2625","VIB_DRV2625 - haptic submodule (H-i2c profile)")
    s.text("DRV2625 on the node-local I2C (SDA_L/SCL_L, addr 0x5A). NRST on AUX6 (EN by convention), TRIG/INTZ on AUX7. Driver supply DRV_VDD from VIN through a 0R (or from 3V3 through the DNP 0R on a chain node without a VIN wire).",20,20,1.8)
    s.part("U","00_lcsc","DRV2625YFFR",80,90,{"C2":g("DRV_VDD"),"B3":G,"A2":"REG","C3":"OUT-","A3":"OUT+","B1":g("SDA_L"),"C1":g("SCL_L"),"A1":g("AUX7"),"B2":g("AUX6")},lcsc=LC["DRV"])
    s.passive("C","1uF",130,80,"REG",G); s.passive("C","1uF",140,80,g("DRV_VDD"),G); s.passive("C","10uF",150,80,g("DRV_VDD"),G,size="0402")
    s.part("R","Device","R",120,135,{"1":g("VIN"),"2":g("DRV_VDD")},value="0R VIN",footprint="Resistor_SMD:R_0402_1005Metric",stub=1.27)
    s.part("R","Device","R",135,135,{"1":P3,"2":g("DRV_VDD")},value="0R 3V3",footprint="Resistor_SMD:R_0402_1005Metric",stub=1.27,dnp=True)   # actuator on VIN (interfaces §5 Power)
    s.part("J","00_lcsc","SM02B-SRSS-TB(LF)(SN)",80,140,{"1":"OUT+","2":"OUT-","3":G,"4":G},lcsc=LC["SH"],value="MOTOR")
    stack_hmi(s,250,110,note="H-i2c: uses 3V3, VIN, GND, SDA_L, SCL_L, AUX6, AUX7.")
    s.flag("+3.3V",20,200); s.flag("GND",30,200)
    return s

# ============ ADPT_V2 ============
def adpt_v2():
    s=Sheet("ADPT_V2","ADPT_V2 - adapter: DF40 H20 receptacle to the v2 single-row submodule pins")
    s.text("Sits under a v3 master (COM or CTRL). Top DS = H20; the v2 submodule solders on the 1x8 1.27 mm row on the bottom face (v2 row order: 3V3 GND CLK POCI PICO SCLK CSB AREF). No DP: the v2 board is the last board of the stack.",20,20,1.8)
    stack_hmi(s,120,110,last=True,used=("3V3","GND","CLK","POCI","PICO","SCLK","CSB","AREF"))
    s.part("JP","Jumper","SolderJumper_2_Bridged",190,140,{"1":g("AREF"),"2":"V2_AREF"},footprint=JPB,value="AREF",
           desc="bridged by default (v2 behaviour); cut when the setup uses AREF as the RLD bus (bus README §3.5)")
    s.part("J","Connector_Generic","Conn_01x08",220,110,{"1":P3,"2":G,"3":g("CLK"),"4":g("POCI"),"5":g("PICO"),"6":g("SCLK"),"7":g("CSB"),"8":"V2_AREF"},
           value="V2 ROW",footprint="Connector_PinHeader_1.27mm:PinHeader_1x08_P1.27mm_Vertical",desc="v2 submodule row, 1x8 1.27 mm PTH, bottom face")
    s.flag("+3.3V",20,200); s.flag("GND",30,200)
    return s

# ============ FLEX_ADS12 (A9) ============
FLEX_N=12
def flex_ads12():
    """flex carrier: one CTRL (DS on top, at one end) + up to 12 sensing modules (DP headers underneath, one per module).
    The carrier replaces the bus: chip selects from two 74HC138, one oscillator for every CLK, START to all, DRDY from module 1,
    AREF = shared RLD bus between the modules. docs/v3_iteration.md A9, docs/bus/interfaces.md."""
    s=Sheet("FLEX_ADS12","FLEX_ADS12 - flex carrier, 12 sensing modules + 1 MCU module (draft)")
    s.text("Flex carrier (A9): the CTRL plugs on top at one end (DS, H20), every sensing module plugs underneath (DP _MATE, H20). No bus board, no COM.",20,14,1.6)
    s.text("CS1..CS12 from two 74HC138 (A,B,C = AUX0..AUX2, AUX3 picks the decoder, enable = CSB); one oscillator drives every CLK; START to all; DRDY from module 1 only;",20,19,1.6)
    s.text("AREF_RLD joins the modules' RLDINV (R23 fitted on all, R10 on module 1 only).",20,24,1.6)
    # CTRL receptacle (top face): the CTRL drives CSB, AUX0..3 (decoder), START, SPI; reads DRDY1
    ctrl={"CSB":g("CSB"),"AUX0":g("DEC_A"),"AUX1":g("DEC_B"),"AUX2":g("DEC_C"),"AUX3":g("DEC_SEL"),"CLK":"CTRL_CLK","AREF":"CTRL_AREF",
          "DRDY":g("DRDY1"),"START":g("START"),"SDA_L":"NC","SCL_L":"NC","AUX6":"NC","AUX7":"NC","VIN":"NC"}
    s.text_box("CTRL (MCU module) plugs here, top face, at the end of the carrier",22,38,46,8)
    df40_ds(s,45,75,face(H20,ctrl),ref="CN1")
    s.passive("C","10uF",22,108,P3,G,size="0402"); s.passive("C","100nF",32,108,P3,G,size="0402")
    s.passive("R","10k",42,108,P3,g("CSB"),size="0402")          # all CS high until the CTRL drives CSB
    # clock: oscillator on the carrier (default) or the CTRL timer (DNP); AREF of the CTRL kept off the RLD bus (DNP)
    s.text_box("Clock: oscillator (fitted) or CTRL timer (DNP), never both. 2 MHz part for the draft: pick a 2.048 MHz CMOS oscillator (ADS1292 CLK_DIV = 1).",20,120,62,16)
    s.part("Y","00_lcsc","ECS-2520MVLC-020-BN-TR",40,150,{"1":P3,"2":G,"3":"OSC_OUT","4":P3},lcsc="C2599577",value="2.048 MHz CMOS osc (TBD)")
    s.passive("C","100nF",72,150,P3,G,size="0402")
    s.part("R","Device","R",30,172,{"1":"OSC_OUT","2":g("CLK")},value="0R OSC",footprint="Resistor_SMD:R_0402_1005Metric",stub=1.27)
    s.part("R","Device","R",45,172,{"1":"CTRL_CLK","2":g("CLK")},value="0R CTRL CLK",footprint="Resistor_SMD:R_0402_1005Metric",stub=1.27,dnp=True)
    s.part("R","Device","R",60,172,{"1":"CTRL_AREF","2":g("AREF_RLD")},value="0R CTRL AREF",footprint="Resistor_SMD:R_0402_1005Metric",stub=1.27,dnp=True)
    # decoders: AUX3 = 0 -> U1 (CS1..CS8), AUX3 = 1 -> U2 (CS9..CS12); CSB low enables both
    s.text_box("CS decode: code AUX2..AUX0 = k-1 with AUX3 = 0 selects CS1..CS8 (U1); AUX3 = 1 selects CS9..CS12 (U2). CSB high: every CS high.",20,190,62,14)
    d1={"1":g("DEC_A"),"2":g("DEC_B"),"3":g("DEC_C"),"4":g("CSB"),"5":g("DEC_SEL"),"6":P3,"8":G,"16":P3}
    d2={"1":g("DEC_A"),"2":g("DEC_B"),"3":g("DEC_C"),"4":g("CSB"),"5":G,"6":g("DEC_SEL"),"8":G,"16":P3}
    ys={"15":0,"14":1,"13":2,"12":3,"11":4,"10":5,"9":6,"7":7}          # Yk pin -> k
    for pin,k in ys.items():
        d1[pin]=g(f"CS{k+1}")
        d2[pin]=g(f"CS{k+9}") if k<4 else "NC"
    s.part("U","00_lcsc","SN74HC138PWR",40,225,d1,lcsc="C157527")
    s.part("U","00_lcsc","SN74HC138PWR",40,262,d2,lcsc="C157527")
    s.passive("C","100nF",62,225,P3,G,size="0402"); s.passive("C","100nF",62,262,P3,G,size="0402")
    # sensing modules: DP headers on the bottom face
    for i in range(FLEX_N):
        n=i+1
        o={"CSB":g(f"CS{n}"),"CLK":g("CLK"),"START":g("START"),"DRDY":g("DRDY1") if n==1 else "NC","AREF":g("AREF_RLD"),
           "SDA_L":"NC","SCL_L":"NC","AUX0":"NC","AUX1":"NC","AUX2":"NC","AUX3":"NC","AUX6":"NC","AUX7":"NC","VIN":"NC"}
        x=130+(i%4)*72; y=60+(i//4)*78
        s.text(f"module {n}"+(" (RLD leader, DRDY)" if n==1 else ""),x-14,y-26,1.5)
        df40_dp(s,x,y,face(H20,o),ref=f"CN{n+1}")
    s.flag("+3.3V",20,285); s.flag("GND",30,285)
    return s

# ============ DBG_DF40 ============
def dbg_df40():
    """debug breakout: DS on top + DP underneath (pass-through, H20 on both, as an HMI board) and every pin on two 1x10 2.54 mm rows
    (J1 = H20 pins 1..10, J2 = pins 11..20). Sits in-line between a master and an HMI board, or carries only one of them."""
    s=Sheet("DBG_DF40","DBG_DF40 - DF40 debug breakout: H20 pass-through to two 1x10 2.54 mm rows")
    s.text("Debug breakout: top DS and bottom DP both = H20, every pin passed through; every pin also on J1 (H20 1..10) and J2 (H20 11..20), 2.54 mm, rows 15.24 mm apart (breadboard).",20,20,1.8)
    s.text("Under a bus board the same pins carry B20: the back silkscreen gives the B20 names. Passive: nothing is driven by this board. Headers are hand-soldered (not in the BOM / CPL).",20,26,1.8)
    stack_hmi(s,110,110,note="Passive breakout: no line is tapped or driven.")
    n=face(H20)
    s.part("J","Connector_Generic","Conn_01x10",200,95,{str(k):n[str(k)] for k in range(1,11)},value="H20 1-10",
           footprint="Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical",ref="J1",desc="2.54 mm row, H20 pins 1..10, hand-soldered")
    s.part("J","Connector_Generic","Conn_01x10",240,95,{str(k-10):n[str(k)] for k in range(11,21)},value="H20 11-20",
           footprint="Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical",ref="J2",desc="2.54 mm row, H20 pins 11..20, hand-soldered")
    s.flag("+3.3V",20,200); s.flag("GND",30,200)
    return s

# Boards edited by hand in KiCad since generation: never regenerated (that would discard the edits), unless --force is given.
HANDEDITED={"CTRL_ESP32S3":"schematic and layout edited in KiCad (2026-12-04: DAC test pins J3-J6, own 20 x 20 mm placement)",
            "CTRL_NRF54L15":"schematic and layout edited in KiCad (2026-12-05: own bridge layout; auto-reset and VIO cap then removed in the file)",
            "DBG_DF40":"layout silkscreen edited by hand in KiCad (2026-12-22): scripts/dbg_layout.py would discard it",
            "FLEX_ADS12":"hierarchical schematic (module sub-sheet x12: DF40, ribbon IDC, LED, inserts) and comb layout edited since 2026-12-07"}
BOARDS=[("pcb/hmi/communication/COM_MOD_PIC",com_mod_pic,"../../../config_file"),
        ("pcb/hmi/communication/COM_MOD_PAK",com_mod_pak,"../../../config_file"),
        ("pcb/hmi/communication/BUS_FPC",bus_fpc,"../../../config_file"),
        ("pcb/hmi/communication/BUS_IDC",bus_idc,"../../../config_file"),
        ("pcb/controller/node/CTRL_NRF54L15",ctrl_nrf,"../../../config_file"),
        ("pcb/controller/node/CTRL_ESP32S3",ctrl_esp,"../../../config_file"),
        ("pcb/controller/node/CTRL_XIAO",ctrl_xiao,"../../../config_file"),
        ("pcb/hmi/submodule/feedback/VIB_DRV2625",vib_drv,"../../../../config_file"),
        ("pcb/tool/adapter/ADPT_V2",adpt_v2,"../../../config_file"),
        ("pcb/tool/carrier/FLEX_ADS12",flex_ads12,"../../../config_file"),
        ("pcb/tool/adapter/DBG_DF40",dbg_df40,"../../../config_file")]
if __name__=="__main__":
    only=[a for a in sys.argv[1:] if not a.startswith("--")]
    for d,fn,rel in BOARDS:
        name=os.path.basename(d)
        if only and name not in only: continue
        full=os.path.join(REPO,d)
        if os.path.exists(os.path.join(full,name+".kicad_sch")) and "--overwrite" not in sys.argv:
            print("exists, skip",name); continue
        if name in HANDEDITED and "--force" not in sys.argv:
            print("hand-edited, skip",name,"-",HANDEDITED[name],"(--force to regenerate anyway)"); continue
        sh=fn()
        write_project(full,name,sh,TPRO,TPCB,libtables=rel)
        sh.write(os.path.join(full,name+".kicad_sch"))
        print("generated",name,"symbols:",len(sh.libsyms))
