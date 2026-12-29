#!/usr/bin/env python3
"""Checks boards against a git revision: KiCad ERC / DRC, DF40 stack pins and description.yaml.

Usage: python3 scripts/verify.py [BOARD ...] [--all] [--base REV] [--out DIR]
  no BOARD    boards whose folder differs from REV (uncommitted and untracked files included)
  --base REV  revision to compare with (default HEAD; use main for a whole branch)
  --out DIR   where the reports and schematic PDFs go (default: a new temporary folder)

Works on copies: kicad-cli rewrites .kicad_prl files, so it never runs in the source tree. Each copy keeps the
pcb/ layout because the library tables point to ../../../config_file.

Exit code: 0 = no new error, 1 = new error, 2 = something could not be checked (never read it as a pass)."""
import argparse, collections, concurrent.futures, json, os, re, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = "pcb/config_file"
SCHEMAS = REPO.parent.parent / "docs/specs"  # only there when checked out inside the umbrella repository
IGNORE = shutil.ignore_patterns("*-backups", "_autosave-*", "*.lck", "fp-info-cache", "jlcpcb", "plots", ".history")


def git(*args, **kw):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True, **kw).stdout


def all_boards():
    """board name -> folder relative to the repository"""
    found = {}
    for d in sorted((REPO / "pcb").rglob("description.yaml")) + sorted((REPO / "pcb").rglob("*.kicad_pro")):
        rel = d.parent.relative_to(REPO)
        if not any(p == ".archived" or p == ".history" or p.endswith("-backups") for p in rel.parts):
            found.setdefault(rel.name, rel)
    return found


def changed_paths(base):
    out = git("diff", "--name-only", "-z", base, "--", "pcb") + git("ls-files", "-o", "--exclude-standard", "-z", "--", "pcb")
    return [Path(p) for p in out.decode().split("\0") if p]


def snapshot_work(rel, dst):
    for r in (Path(CONFIG), rel):
        shutil.copytree(REPO / r, dst / r, ignore=IGNORE, dirs_exist_ok=True)


def snapshot_base(rel, dst, base):
    """False when the board does not exist in the base revision"""
    paths = [p for p in (CONFIG, str(rel)) if git("ls-tree", base, "--", p)]
    if str(rel) not in paths:
        return False
    dst.mkdir(parents=True, exist_ok=True)
    tar = dst / "base.tar"
    git("archive", "-o", str(tar), base, "--", *paths)
    with tarfile.open(tar) as t:
        t.extractall(dst, filter="data")
    tar.unlink()
    return True


def run_kicad(args, report):
    r = subprocess.run(["kicad-cli", *args], capture_output=True, text=True)
    if r.returncode or not report.exists():
        raise RuntimeError(f"kicad-cli {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[-300:] or 'no report'}")


def key(kind, v):
    """identity of a violation that survives re-saving the file (no uuids, no positions)"""
    return (kind, v["type"], " | ".join(sorted(re.sub(r"\s+", " ", i.get("description", "")) for i in v.get("items", []))))


def violations(folder, name):
    """Counter of ERC / DRC errors and schematic / PCB mismatches, and the list of checks that could not run"""
    found, notrun = collections.Counter(), []
    sch, pcb = folder / f"{name}.kicad_sch", folder / f"{name}.kicad_pcb"
    if sch.exists():
        rep = folder / "erc.json"
        try:
            run_kicad(["sch", "erc", "--format", "json", "--severity-error", "-o", str(rep), str(sch)], rep)
            for s in json.loads(rep.read_text())["sheets"]:
                found.update(key("ERC", v) for v in s["violations"])
        except RuntimeError as e:
            notrun.append(str(e))
    else:
        notrun.append(f"ERC: no {name}.kicad_sch")
    if pcb.exists():
        rep = folder / "drc.json"
        try:
            run_kicad(["pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", str(rep), str(pcb)], rep)
            d = json.loads(rep.read_text())
            for kind, field in (("DRC", "violations"), ("unconnected", "unconnected_items"), ("parity", "schematic_parity")):
                # KiCad files a schematic / PCB mismatch as a warning, but it is a wrong board: keep all of those
                found.update(key(kind, v) for v in d.get(field, []) if v["severity"] == "error" or kind == "parity")
        except RuntimeError as e:
            notrun.append(str(e))
    else:
        notrun.append(f"DRC: no {name}.kicad_pcb")
    return found, notrun


def check_metadata(folder, rel):
    """(problems, notrun) for description.yaml, with the rules of tools/gen_catalog.py and docs/specs in the umbrella repository"""
    import yaml
    f = folder / "description.yaml"
    if not f.exists():
        return ["no description.yaml"], []
    try:
        d = yaml.safe_load(f.read_text()) or {}
    except yaml.YAMLError as e:
        return [f"description.yaml does not parse: {e}"], ["SKU, readiness and other fields: description.yaml does not parse"]
    bad = [f"missing field {k}" for k in ("id", "sku", "readiness", "location", "description") if not d.get(k)]
    if d.get("id") and d["id"] != rel.name:
        bad.append(f"id {d['id']} is not the folder name {rel.name}")
    if d.get("location") and str(d["location"]).rstrip("/") != f"CleverHand-hardware/{rel.parent}":
        bad.append(f"location {d['location']} should be CleverHand-hardware/{rel.parent}")
    if not (folder / "README.md").exists():
        bad.append("no README.md")
    if not (SCHEMAS / "sku_schema.yaml").exists():
        return bad, ["SKU / readiness: docs/specs of the umbrella repository not found"]
    schema = yaml.safe_load((SCHEMAS / "sku_schema.yaml").read_text())
    fields, no_family = schema["fields"], schema["sku"].get("without_family", [])
    levels = yaml.safe_load((SCHEMAS / "readiness_schema.yaml").read_text())["levels"]
    sku = str(d.get("sku") or "").split("-")
    if d.get("sku"):
        has_family = len(sku) < 2 or sku[1] not in no_family
        if len(sku) != (4 if has_family else 3) or sku[0] != "CH":
            bad.append(f"SKU {d['sku']} is not CH-CATEGORY-{'FAMILY-' if has_family else ''}MODEL")
        else:
            if sku[1] not in fields["CATEGORY"]["allowed"]:
                bad.append(f"SKU category {sku[1]} not in sku_schema.yaml")
            if has_family and sku[2] not in fields["FAMILY"]["allowed"]:
                bad.append(f"SKU family {sku[2]} not in sku_schema.yaml")
            if sku[-1] != rel.name.upper():
                bad.append(f"SKU model {sku[-1]} is not {rel.name.upper()}")
    if d.get("readiness") and d["readiness"] not in levels:
        bad.append(f"readiness {d['readiness']} not in readiness_schema.yaml")
    elif d.get("readiness") and levels[d["readiness"]].get("qc_required", "NONE") != "NONE":
        missing = [n for n in ("QCprofile.yaml", "QCreport.yaml") if not list(folder.rglob(n))]
        if missing:
            bad.append(f"readiness {d['readiness']} needs a {levels[d['readiness']]['qc_required']} QC, missing {' and '.join(missing)}")
    return bad, []


def check_stack(sch):
    """(lines, failed) of scripts/check_stack.py; no line when the board has no DF40 connector"""
    r = subprocess.run([sys.executable, str(REPO / "scripts/check_stack.py"), str(sch)], capture_output=True, text=True)
    if r.returncode and "PROBLEMS" not in r.stdout:
        raise RuntimeError(f"check_stack.py: {r.stderr.strip()[-300:]}")
    return [l.strip() for l in r.stdout.strip().splitlines()], bool(r.returncode)


def verify(name, rel, base, tmp, out, same):
    """same = the board and the shared libraries are identical in the base, whose result is then the same: not run twice"""
    res = dict(name=name, new=[], old=[], fixed=0, notrun=[], stack=[], first=False, pdf=None)
    work, ref = tmp / name / "work", tmp / name / "base"
    snapshot_work(rel, work)
    has_base = same or snapshot_base(rel, ref, base)
    res["first"] = not has_base
    now, notrun = (violations(work / rel, name) if list((REPO / rel).glob("*.kicad_pro")) else (collections.Counter(), []))
    meta, meta_notrun = check_metadata(work / rel, rel)
    now.update(("metadata", "description", m) for m in meta)
    res["notrun"] += notrun + meta_notrun
    before, base_stack = collections.Counter(), []
    if same:
        before = now
    elif has_base:
        if list((ref / rel).glob("*.kicad_pro")):
            before, base_notrun = violations(ref / rel, name)
            res["notrun"] += [f"base revision: {n}" for n in base_notrun if n not in notrun]
        before.update(("metadata", "description", m) for m in check_metadata(ref / rel, rel)[0])
    res["new"], res["old"] = sorted((now - before).elements()), sorted((now & before).elements())
    res["fixed"] = sum((before - now).values())
    sch = work / rel / f"{name}.kicad_sch"
    if sch.exists():
        try:
            old_sch = ref / rel / sch.name
            if old_sch.exists():
                base_stack = check_stack(old_sch)[0]
            lines, failed = check_stack(sch)
            res["stack"] = [] if same else [l for l in lines if l not in base_stack]
            res["stack_same"] = len(lines) - len(res["stack"])
            if base_stack and any(not l.endswith("deviations: []") for l in res["stack"]):
                res["new"].append(("stack", "pin map", "a DF40 pin changed net and differs from the B20 / H20 face map, see below"))
            if failed and res["stack"]:
                res["new"].append(("stack", "mechanical pad", "a DF40 mechanical pad is on a net, see below"))
        except RuntimeError as e:
            res["notrun"].append(str(e))
        pdf = out / f"{name}_sch.pdf"
        try:
            run_kicad(["sch", "export", "pdf", "-o", str(pdf), str(sch)], pdf)
            res["pdf"] = pdf
        except RuntimeError as e:
            res["notrun"].append(str(e))
    pcb = work / rel / f"{name}.kicad_pcb"
    if pcb.exists():
        res["layout"] = out / f"{name}_pcb.pdf"
        try:
            run_kicad(["pcb", "export", "pdf", "--mode-single", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,Edge.Cuts", "-o", str(res["layout"]), str(pcb)], res["layout"])
        except RuntimeError as e:
            res["layout"] = None
            res["notrun"].append(str(e))
    (out / f"{name}.json").write_text(json.dumps({k: str(v) if isinstance(v, Path) else v for k, v in res.items()}, indent=1))
    return res


def by_kind(items):
    c = collections.Counter(f"{k} {t}" for k, t, _ in items)
    return ", ".join(f"{n} x {k}" for k, n in c.most_common()) or "none"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("boards", nargs="*", metavar="BOARD")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    boards = all_boards()
    unknown = [b for b in a.boards if b not in boards]
    if unknown:
        ap.error(f"unknown board {', '.join(unknown)}; known: {', '.join(boards)}")
    if a.all:
        names = list(boards)
    elif a.boards:
        names = a.boards
    else:
        changed = changed_paths(a.base)
        names = [n for n, rel in boards.items() if any(rel in p.parents for p in changed)]
        if any(Path(CONFIG) in p.parents for p in changed):
            print(f"NOTE: {CONFIG} changed, it is shared by the v3 boards: run with --all")
    if not names:
        print(f"no board differs from {a.base}")
        return 0
    if not shutil.which("kicad-cli"):
        print("NOT RUN: kicad-cli is not installed, no board was checked")
        return 2
    out = (a.out or Path(tempfile.mkdtemp(prefix="clvhd-verify-"))).resolve()
    out.mkdir(parents=True, exist_ok=True)
    code, touched = 0, changed_paths(a.base)
    lib = any(Path(CONFIG) in p.parents for p in touched)
    def job(n):
        same = not lib and not any(boards[n] in p.parents for p in touched)
        return verify(n, boards[n], a.base, Path(t), out, same)
    with tempfile.TemporaryDirectory() as t, concurrent.futures.ThreadPoolExecutor(6) as pool:
        for r in pool.map(job, names):
            verdict = "NEW ERRORS" if r["new"] else "INCOMPLETE" if r["notrun"] else "no new error"
            print(f"\n{r['name']}: {verdict}" + ("  (not in base: every error counts as new)" if r["first"] else ""))
            print(f"  new {len(r['new'])}: {by_kind(r['new'])}")
            for k, t_, d in r["new"][:15]:
                print(f"    + {k} {t_}: {d}")
            if len(r["new"]) > 15:
                print(f"    ... {len(r['new']) - 15} more in {out / (r['name'] + '.json')}")
            print(f"  already there {len(r['old'])}: {by_kind(r['old'])};  gone {r['fixed']}")
            for l in r["stack"]:
                print(f"  stack {l}")
            if r.get("stack_same"):
                print(f"  stack: {r['stack_same']} DF40 connector(s) as in base")
            for n in r["notrun"]:
                print(f"  NOT RUN {n}")
            for f in filter(None, (r["pdf"], r.get("layout"))):
                print(f"  look at {f}")
            code = 1 if r["new"] else max(code, 2) if r["notrun"] and code != 1 else code
    return code


if __name__ == "__main__":
    sys.exit(main())
