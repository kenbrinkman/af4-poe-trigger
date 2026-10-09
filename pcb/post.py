#!/usr/bin/env python3
"""Fill zones, run DRC, and report on the generated board.

Run with KiCad's own Python, from pcb/, after gen_pcb.py:
  macOS  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 post.py
  Linux  python3 post.py        (with the distribution's pcbnew module)
Exits non-zero if DRC reports an error or an unconnected item, or if a
placement check fails.
"""
import pcbnew, sys, os, re

BRD = "af4-trigger-hat.kicad_pcb"
b = pcbnew.LoadBoard(BRD)

# --- fill copper pours ------------------------------------------------------
filler = pcbnew.ZONE_FILLER(b)
zones = b.Zones()
filler.Fill(zones)
b.BuildConnectivity()
pcbnew.SaveBoard(BRD, b)
print("zones filled:", len(zones))
for z in zones:
    print("   net=%-8s layers=%s  filled=%s"
          % (z.GetNetname(), z.GetLayerSet().FmtHex(), z.IsFilled()))

# --- DRC --------------------------------------------------------------------
MM = getattr(pcbnew, "EDA_UNITS_MM", None)
if MM is None:
    MM = pcbnew.EDA_UNITS_MILLIMETRES
pcbnew.WriteDRCReport(b, "drc.rpt", MM, True)
rpt = open("drc.rpt").read()
print("\n===== DRC =====")
for line in rpt.splitlines():
    if line.startswith("**") or "violation" in line.lower() or "unconnected" in line.lower():
        print(" ", line)
errs = [l for l in rpt.splitlines() if l.strip().startswith("[")]
print("total flagged items:", len(errs))
from collections import Counter
c = Counter(re.match(r"\[([a-z_]+)\]", l.strip()).group(1) for l in errs)
for k, n in c.most_common():
    print("   %-28s %d" % (k, n))
# Silkscreen and library-comparison flags are cosmetic on a generated board.
# Anything else stops the build.
COSMETIC = ("silk_", "lib_footprint", "text_height", "text_thickness")
hard = {k: n for k, n in c.items() if not k.startswith(COSMETIC)}
m = re.search(r"Found (\d+) unconnected", rpt)
unconnected = int(m.group(1)) if m else -1
fails = []
if hard:
    fails.append("DRC: %s" % hard)
if unconnected != 0:
    fails.append("DRC: %d unconnected items" % unconnected)

# --- connectivity -----------------------------------------------------------
print("\n===== nets =====")
for code, name in sorted(b.GetNetsByNetcode().items()):
    if code == 0:
        continue
    pads = [p for p in b.GetPads() if p.GetNetCode() == code]
    print("  %-10s pads=%d" % (name.GetNetname(), len(pads)))

# --- placement checks -------------------------------------------------------
print("\n===== placement =====")
def chk(name, good, detail=""):
    print("  [%s] %-52s %s" % ("OK " if good else "FAIL", name, detail))
    if not good:
        fails.append(name)

fps = {f.GetReference(): f for f in b.GetFootprints()}
mm = pcbnew.ToMM

# The sockets must be on the back, with the two live pins on the Olimex header
# positions (ESP32-PoE-ISO Rev N: EXT1 pin 3 = GND, EXT2 pin 6 = GPIO32).
for ref, pin, netname, want in (("J3", "3", "GNDL", (91.44, 128.30)),
                                ("J4", "6", "GPIO32", (116.84, 135.92))):
    f = fps[ref]
    chk("%s is on the back of the board" % ref, f.GetLayer() == pcbnew.B_Cu and f.IsFlipped())
    pad = [p for p in f.Pads() if p.GetNumber() == pin][0]
    got = (mm(pad.GetPosition().x), mm(pad.GetPosition().y))
    chk("%s pin %s is %s at (%.2f, %.2f)" % (ref, pin, netname, want[0], want[1]),
        pad.GetNetname() == netname and abs(got[0] - want[0]) < 1e-3 and abs(got[1] - want[1]) < 1e-3,
        "got %s at (%.2f, %.2f)" % (pad.GetNetname(), got[0], got[1]))

# gen_pcb.py moves a footprint to the back by rewriting text. Compare what it
# wrote against what pcbnew's own Flip makes of the same library footprint.
def extent(fp, layer):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == layer and g.GetClass() == "PCB_SHAPE":
            bb = g.GetBoundingBox()
            xs += [bb.GetLeft(), bb.GetRight()]
            ys += [bb.GetTop(), bb.GetBottom()]
    if not xs:
        return None
    return tuple(round(mm(v), 3) for v in (min(xs), min(ys), max(xs), max(ys)))
for ref in ("J3", "J4"):
    f = fps[ref]
    libdir = os.path.join(os.environ.get("KICAD_FOOTPRINT_DIR") or next(
        d for d in ("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints",
                    "/usr/share/kicad/footprints") if os.path.isdir(d)),
        "Connector_PinSocket_2.54mm.pretty")
    twin = pcbnew.FootprintLoad(libdir, "PinSocket_1x10_P2.54mm_Vertical")
    b.Add(twin)          # pcbnew cannot flip a footprint that is on no board.
                         # The board was saved above, so this never reaches disk.
    twin.SetPosition(f.GetPosition())
    twin.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    same = all(extent(f, L) == extent(twin, L) and extent(f, L) is not None
               for L in (pcbnew.B_SilkS, pcbnew.B_Fab, pcbnew.B_CrtYd))
    none_front = all(extent(f, L) is None for L in (pcbnew.F_SilkS, pcbnew.F_Fab, pcbnew.F_CrtYd))
    pads_same = (sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y) for p in f.Pads())
                 == sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y) for p in twin.Pads()))
    # orientation too: the 3D body is placed from it, and a wrong one draws
    # (and would have a pick-and-place machine put) the part somewhere else
    turn_same = abs((f.GetOrientationDegrees() - twin.GetOrientationDegrees()) % 360) < 1e-6
    chk("%s matches pcbnew's own flip of the library part" % ref,
        same and none_front and pads_same and turn_same,
        "graphics %s, front-layer leftovers %s, pads %s, orientation %s"
        % ("same" if same else "DIFFER", "none" if none_front else "PRESENT",
           "same" if pads_same else "DIFFER", "same" if turn_same else "DIFFERS"))

# Nothing that is populated may carry an exclude-from-BOM/position flag.
for ref, f in sorted(fps.items()):
    if ref.startswith(("H", "TP")):
        continue
    a = f.GetAttributes()
    chk("%s carries no exclude-from-BOM/pos flag" % ref,
        not (a & (pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)))

rev = b.GetTitleBlock().GetRevision()
silk = [d.GetText() for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT"]
chk("title block and silkscreen agree on the revision",
    any(t.startswith("rev %s " % rev) for t in silk), "rev %s" % rev)

if fails:
    print("\n*** %d CHECK(S) FAILED ***" % len(fails))
    for f_ in fails:
        print("   ", f_)
    sys.exit(1)
print("\nDRC clean (errors 0, unconnected 0) and all placement checks pass")
