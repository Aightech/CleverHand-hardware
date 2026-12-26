"""Copy drawn blocks from a KiCad schematic into a kicad_gen.Sheet, verbatim (symbols, wires, junctions, labels, no-connects,
texts, frames, arrows), so two boards that share a block share its drawing.

Used by boards.py: CTRL_NRF54L15 takes its shared blocks (charger, gauge, battery, DAC, LED, AUX series R, pull-ups, stack
joint, power flags, arrows) from the hand-edited CTRL_ESP32S3 sheet, which is the style master since 2026-12-04.

transplant(sheet, src, keep, drop=..., rename=...) copies every top-level item of `src` for which keep(kind, x, y, text) is
true, minus the symbols whose reference is in `drop` and the labels named in `drop_labels` (and the wires, labels and power
symbols left hanging by them), with the texts in
`rename` replaced. References are renamed later by Sheet.annotate(); symbol UUIDs follow (stable, kicad_gen.stable_uuid)."""
import re
from kicad_gen import U


def _items(text, indent="\t"):
    """top-level items of an S-expression body at the given indent: [(kind, block_text)]"""
    out, i, key = [], 0, "\n" + indent + "("
    while True:
        j = text.find(key, i)
        if j < 0: return out
        d, k, instr = 0, j + 1, False
        while True:
            c = text[k]
            if instr:
                if c == "\\": k += 1
                elif c == '"': instr = False
            elif c == '"': instr = True
            elif c == "(": d += 1
            elif c == ")":
                d -= 1
                if d == 0: break
            k += 1
        blk = text[j + 1:k + 1]
        out.append((re.match(r"\s*\((\w+)", blk).group(1), blk)); i = k + 1


def _pos(kind, blk):
    m = re.search(r"\(xy ([-\d.]+) ([-\d.]+)\)", blk) if kind in ("wire", "polyline", "bus") else re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)", blk)
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)


def frames(src):
    """{title: (x, y, w, h)} of the text-box frames of a schematic"""
    out = {}
    for kind, blk in _items(open(src).read()):
        if kind == "text_box":
            t = re.match(r'\s*\(text_box "((?:[^"\\]|\\.)*)"', blk).group(1)
            at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", blk); sz = re.search(r"\(size ([-\d.]+) ([-\d.]+)\)", blk)
            out[t] = (float(at.group(1)), float(at.group(2)), float(sz.group(1)), float(sz.group(2)))
    return out


def in_rect(r, x, y, pad=0.01):
    return r[0] - pad <= x <= r[0] + r[2] + pad and r[1] - pad <= y <= r[1] + r[3] + pad


def _pins_of(blk, libpins):
    """absolute pin positions of a placed symbol (rotation and mirror applied)"""
    lib = re.search(r'\(lib_id "([^"]+)"\)', blk).group(1)
    at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)", blk)
    x, y, r = float(at.group(1)), float(at.group(2)), int(float(at.group(3)))
    mir = re.search(r"\n\t\t\(mirror (\w)\)", blk)
    out = []
    for px, py in libpins.get(lib, []):
        if mir and mir.group(1) == "x": py = -py
        if mir and mir.group(1) == "y": px = -px
        c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[r % 360]
        qx, qy = px * c - py * s, px * s + py * c
        out.append((round(x + qx, 2), round(y - qy, 2)))
    return out


def transplant(sheet, src, keep, drop=(), drop_labels=(), rename=None):
    text = open(src).read()
    libsec = re.search(r"\n\t\(lib_symbols\n(.*?)\n\t\)\n", text, re.S).group(1)
    libdefs, libpins = {}, {}
    for kind, blk in _items("\n" + libsec, "\t\t"):
        name = re.match(r'\s*\(symbol "([^"]+)"', blk).group(1)
        libdefs[name] = blk.strip()
        libpins[name] = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(r"\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)", blk)]
    src_root = re.search(r'\(kicad_sch.*?\n\t\(uuid "([^"]+)"\)', text, re.S).group(1)
    kept, dropped_labels = [], []
    for kind, blk in _items(text):
        if kind in ("lib_symbols", "sheet_instances", "embedded_fonts", "title_block", "paper", "uuid", "version",
                    "generator", "generator_version"):
            continue
        x, y = _pos(kind, blk)
        if x is None or not keep(kind, x, y, blk): continue
        if kind == "symbol":
            ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
            if ref in drop: continue
        if kind in ("label", "global_label") and re.match(r'\s*\(\w+ "([^"]*)"', blk).group(1) in drop_labels:
            dropped_labels.append((round(x, 2), round(y, 2))); continue
        kept.append((kind, blk))
    # wires and labels left hanging by the dropped symbols: drop them, following wire chains, up to a kept pin
    dead = set()
    for kind, blk in _items(text):
        if kind == "symbol" and re.search(r'\(property "Reference" "([^"]+)"', blk).group(1) in drop:
            dead.update(_pins_of(blk, libpins))
    alive = set()
    for kind, blk in kept:
        if kind == "symbol": alive.update(_pins_of(blk, libpins))
    dead.update(dropped_labels)
    dead -= alive
    changed = True
    while changed:
        changed = False
        nxt = []
        for kind, blk in kept:
            if kind == "wire":
                pts = [(round(float(a), 2), round(float(b), 2)) for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", blk)]
                if any(p in dead for p in pts):
                    dead.update(p for p in pts if p not in alive); changed = True; continue
            if kind in ("label", "global_label", "junction") or (kind == "symbol" and '(property "Reference" "#PWR' in blk):
                if (round(_pos(kind, blk)[0], 2), round(_pos(kind, blk)[1], 2)) in dead: changed = True; continue
            nxt.append((kind, blk))
        kept = nxt
    # copy into the sheet
    for kind, blk in kept:
        b = blk
        for old, new in (rename or {}).items():
            b = b.replace(old, new)
        b = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{U()}")', b)          # fresh UUIDs (symbols: stable ones in annotate)
        if kind == "symbol":
            lib = re.search(r'\(lib_id "([^"]+)"\)', b).group(1)
            if lib not in sheet.libsyms: sheet.libsyms[lib] = libdefs[lib]
            b = re.sub(r'\(path "/[^"]*"', f'(path "/{sheet.uuid}"', b)   # instance path: this sheet (a source file may still carry an older root UUID there)
            b = re.sub(r'\(project "[^"]+"', f'(project "{sheet.project}"', b)
        sheet.items.append("\t" + b.strip("\n").lstrip("\t") + "\n")
    return kept


def no_connect_at(sheet, pts):
    for x, y in pts: sheet.noconnect(x, y)
