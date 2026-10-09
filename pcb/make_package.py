#!/usr/bin/env python3
"""Build the PCBWay upload package: Gerbers, drill, BOM, centroid, fab notes, zips.

Run with KiCad's own Python, from pcb/, after gen_pcb.py, post.py and
check_jacks.py have all passed:
  macOS  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 make_package.py
Needs kicad-cli (KiCad 9) for the Gerber, drill and render exports.
"""
import csv, os, math, zipfile, shutil, subprocess, sys
from xml.sax.saxutils import escape
import pcbnew

BRD = "af4-trigger-hat.kicad_pcb"
b = pcbnew.LoadBoard(BRD)
REV = b.GetTitleBlock().GetRevision()
STEM = "af4-trigger-hat-rev-%s" % REV

KICAD_CLI = next((c for c in (os.environ.get("KICAD_CLI"), shutil.which("kicad-cli"),
                              "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
                  if c and os.path.exists(c)), None)
if KICAD_CLI is None:
    raise SystemExit("kicad-cli not found - set KICAD_CLI")

def cli(*args):
    r = subprocess.run([KICAD_CLI] + list(args), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("kicad-cli %s failed:\n%s%s" % (" ".join(args[:3]), r.stdout, r.stderr))

# ------------------------------------------------------------ Gerbers, drill
# Always re-plotted from the board file, into an emptied directory, so the
# package can never carry the previous revision's copper.
shutil.rmtree("gerbers", ignore_errors=True)
os.makedirs("gerbers")
cli("pcb", "export", "gerbers", "-o", "gerbers/", "--subtract-soldermask",
    "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
    BRD)
# Plated and non-plated holes go in SEPARATE files. rev E shipped one mixed
# file whose PTH/NPTH split lived only in comments a CAM tool may ignore.
cli("pcb", "export", "drill", "-o", "gerbers/", "--format", "excellon",
    "--excellon-units", "mm", "--excellon-separate-th", "--generate-map",
    "--map-format", "gerberx2", BRD)
print("plotted:", ", ".join(sorted(os.listdir("gerbers"))))

# board origin: lower-left corner, Y up (unambiguous for the assembler)
bbox = b.GetBoardEdgesBoundingBox()
X0 = pcbnew.ToMM(bbox.GetLeft())
Y1 = pcbnew.ToMM(bbox.GetBottom())
W = pcbnew.ToMM(bbox.GetWidth()) - 0.15   # edge line is 0.15 mm wide
H = pcbnew.ToMM(bbox.GetHeight()) - 0.15
X0 += 0.075
Y1 -= 0.075
print("board %.2f x %.2f mm, origin at (%.3f, %.3f)" % (W, H, X0, Y1))

# --------------------------------------------------------------------- BOM
# Manufacturer part numbers. PCBWay sources turn-key orders by MPN.
PARTS = [
    # refs, qty, description, package, type, manufacturer, mpn, notes
    (["U1"], "PhotoMOS solid-state relay, 1 Form A, 60 V / 1 A, 1500 Vrms isolation",
     "SOP-4", "SMD", "Panasonic", "AQY212GS",
     "Isolates ESP32 logic from the feeder supply. Pins 3/4 are a symmetric "
     "MOSFET pair - no polarity."),
    (["U2"], "LDO regulator, adjustable, 800 mA", "SOT-223", "SMD",
     "Texas Instruments", "LM1117MPX-ADJ/NOPB",
     "Tab is VOUT. Set to 10.4 V by R4/R5."),
    (["D1"], "Schottky rectifier, 40 V / 1 A", "SMA (DO-214AC)", "SMD",
     "Vishay", "SS14-E3/61T", "Reverse-polarity protection, in series with the 12 V input."),
    (["D2"], "TVS diode, unidirectional, 13 V standoff, 400 W", "SMA (DO-214AC)",
     "SMD", "Littelfuse", "SMAJ13A",
     "Input clamp. Standoff sits above the 12 V rail; cathode to +12 V."),
    (["D4"], "TVS diode, bidirectional, 13 V standoff, 600 W", "SMB (DO-214AA)",
     "SMD", "Littelfuse", "SMBJ13CA",
     "Across the trigger pair at the jack. Bidirectional - no orientation."),
    (["D3"], "LED, green, 2.2 V typ", "0805", "SMD", "Kingbright", "APT2012SGC",
     "10.4 V rail live indicator."),
    (["D5"], "LED, yellow, 2.0 V typ", "0805", "SMD", "Kingbright", "APT2012SYCK",
     "Lights while the trigger output is asserted."),
    (["F1"], "PPTC resettable fuse, 0.10 A hold / 0.25 A trip, 60 V", "1206", "SMD",
     "Littelfuse", "1206L010/60WR",
     "On the 12 V tap. Feeder supply can source 12.5 A."),
    (["C1"], "Capacitor, 10 uF, 50 V, X5R", "1206", "SMD", "Murata",
     "GRM31CR61H106KA12L", "Regulator input bulk."),
    (["C2"], "Capacitor, tantalum, 10 uF, 25 V", "EIA-3528 (case B)", "SMD",
     "Kemet", "T491B106K025AT",
     "Regulator output. Tantalum is required - the LM1117 needs output-cap ESR. "
     "POLARISED: + to the 10.4 V rail."),
    (["R1"], "Resistor, 220 R, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-07220RL", "PhotoMOS LED current set, ~9 mA from GPIO32."),
    (["R2"], "Resistor, 10 k, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-0710KL", "GPIO32 pulldown - holds the PhotoMOS off at boot."),
    (["R3"], "Resistor, 100 k, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-07100KL", "Trigger-line bleed, guarantees the 0 V re-arm."),
    (["R4"], "Resistor, 121 R, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-07121RL", "LM1117 divider, VOUT to ADJ."),
    (["R5"], "Resistor, 887 R, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-07887RL",
     "LM1117 divider, ADJ to GND. Vout = 1.25*(1+887/121) + Iadj*887 = 10.47 V."),
    (["R6"], "Resistor, 1.0 k, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-071KL",
     "D3 green LED series resistor. 8.2 mA - APT2012SGC is only 12 mcd at 20 mA, "
     "so it needs the current to be readable through the lid sight hole."),
    (["R7"], "Resistor, 6.8 k, 1%, 1/8 W", "0805", "SMD", "Yageo",
     "RC0805FR-076K8L",
     "D5 yellow LED series resistor. 1.2 mA - APT2012SYCK is 150 mcd at 20 mA, "
     "so it needs far less current than D3 to match it."),
    (["J1"], "DC power jack, 5.5 x 2.5 mm, 2.5 mm centre pin, 24 V / 5 A",
     "Right-angle THT", "THT", "Same Sky (CUI)", "PJ-079BH",
     "MUST be the 2.5 mm centre-pin part. Terminal 3 (switch) is unconnected. "
     "TOP face; the plug opening faces OUTWARD, flush with the nearest board edge."),
    (["J2"], "Audio jack, 3.5 mm, 3-conductor, right angle", "THT", "THT",
     "Same Sky (CUI)", "SJ1-3523N",
     "Tip = trigger signal. Ring is tied to sleeve on the board. "
     "TOP face; the nose overhangs the nearest board edge by 2.3 mm."),
    (["J3", "J4"], "Socket header, 1x10, 2.54 mm, vertical", "THT", "THT",
     "Sullins", "PPTC101LFBN-RC",
     "FIT FROM THE BOTTOM FACE: plastic bodies under the board, openings facing "
     "down, solder joints on the TOP face. Mates the Olimex ESP32-POE-ISO "
     "EXT1/EXT2 headers, which enter from below."),
]

rows = []
for i, (refs, desc, pkg, typ, mfr, mpn, note) in enumerate(PARTS, 1):
    rows.append({
        "Line#": i,
        "Quantity Per Part Number": len(refs),
        "Reference Designator": ",".join(refs),
        "Part Number": mpn,
        "Part Description": desc,
        "Package": pkg,
        "Type": typ,
        "Manufacturers Name": mfr,
        "Manufacturers Part Number": mpn,
        "Distributors Part Number": "",
        "Notes": note,
    })

with open("af4-trigger-hat-BOM.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("BOM lines:", len(rows), " total placements:",
      sum(r["Quantity Per Part Number"] for r in rows))

# cross-check the BOM against the board
board_refs = {f.GetReference() for f in b.GetFootprints()
              if not f.GetReference().startswith(("H", "TP"))}
bom_refs = {r for p in PARTS for r in p[0]}
assert board_refs == bom_refs, ("BOM/board mismatch:",
                                board_refs ^ bom_refs)
print("BOM cross-check against board: OK (%d parts)" % len(bom_refs))

# ---------------------------------------------------------------- centroid
# Every populated part, with the face it is fitted to. rev E listed SMD parts
# only, so the mounting face of the through-hole parts was in no machine-readable
# file at all - and J3/J4 were built on the wrong one. Coordinates are as seen
# from the TOP for every row, bottom-face parts included.
cent = []
for fp in sorted(b.GetFootprints(), key=lambda x: (not (x.GetAttributes() & pcbnew.FP_SMD),
                                                    x.GetReference())):
    ref = fp.GetReference()
    if ref.startswith(("H", "TP")):
        continue
    p = fp.GetPosition()
    cent.append([ref, "%.3f" % (pcbnew.ToMM(p.x) - X0), "%.3f" % (Y1 - pcbnew.ToMM(p.y)),
                 "top" if fp.GetLayer() == pcbnew.F_Cu else "bottom",
                 "%.1f" % (fp.GetOrientationDegrees() % 360),
                 "SMD" if fp.GetAttributes() & pcbnew.FP_SMD else "THT"])
CENT_HDR = ["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation", "Type"]
for fn in ("af4-trigger-hat-centroid.csv", "af4-trigger-hat-pick-and-place.csv"):
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(CENT_HDR)
        w.writerows(cent)
n = sum(1 for r in cent if r[5] == "SMD")
assert all(r[3] == "top" for r in cent if r[5] == "SMD"), "an SMD part is on the bottom"
bottom = [r[0] for r in cent if r[3] == "bottom"]
assert bottom == ["J3", "J4"], ("parts on the bottom face:", bottom)
print("centroid rows: %d SMD (all top) + %d THT; bottom face: %s"
      % (n, len(cent) - n, ", ".join(bottom)))

# through-hole joint count, computed from the board - never hand-written.
# (An earlier hand-written "4 parts / 44 joints" survived here for revisions while
# the itemised list directly beneath it summed to 28. PCBWay prices hand-soldered
# joints, so that fiction had a price attached to it.)
tht = []
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.GetReference()
    if ref.startswith(("H", "TP")):
        continue
    pth = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    if pth:
        tht.append((ref, len(pth)))
tht_parts = len(tht)
tht_joints = sum(c for _, c in tht)
tht_lines = "\n".join("                      %-3s %2d joints" % (r, c) for r, c in tht)
print("THT: %d parts / %d joints" % (tht_parts, tht_joints))

# drill table, read back from the files just written - never hand-written
def drill_tools(path):
    tools, hits, cur = {}, {}, None
    for ln in open(path):
        ln = ln.strip()
        m = __import__("re").match(r"T(\d+)C([\d.]+)", ln)
        if m:
            tools[m.group(1)] = float(m.group(2)); hits[m.group(1)] = 0
        elif __import__("re").match(r"T\d+$", ln):
            cur = ln[1:]
        elif ln.startswith(("X", "G85")) or "G85" in ln:
            hits[cur] += 1
    return [(tools[t], hits[t]) for t in sorted(tools, key=int) if hits[t]]
pth = drill_tools("gerbers/af4-trigger-hat-PTH.drl")
npth = drill_tools("gerbers/af4-trigger-hat-NPTH.drl")
slots = sorted({(min(p.GetDrillSize().x, p.GetDrillSize().y) / 1e6,
                 max(p.GetDrillSize().x, p.GetDrillSize().y) / 1e6, fp.GetReference())
                for fp in b.GetFootprints() for p in fp.Pads()
                if p.GetDrillSize().x != p.GetDrillSize().y})
slot_lines = "\n".join("                      %.2f x %.2f mm   %s" % sl for sl in slots)
assert min(sl[0] for sl in slots) >= 0.70 - 1e-9, "a slot is narrower than 0.70 mm"
drill_lines = "\n".join(
    ["                      %-4s %5.2f mm  x %2d" % ("PTH", d, c) for d, c in pth] +
    ["                      %-4s %5.2f mm  x %2d" % ("NPTH", d, c) for d, c in npth])

# ------------------------------------------------------------- fab README
open("PCBWay-README.txt", "w").write("""aF4 PoE Trigger Hat - rev %s
Fabrication and assembly notes for PCBWay

BOARD
  Size              %.2f x %.2f mm (rectangular)
  Layers            2
  Thickness         1.6 mm
  Copper            1 oz
  Surface finish    ENIG preferred (lead-free HASL acceptable)
  Soldermask        any colour
  Silkscreen        white, both faces
  Min trace/space   0.35 mm / 0.20 mm  (well inside standard capability)
  Min drill         0.45 mm (stitching vias)
  Drill files       af4-trigger-hat-PTH.drl   plated holes and plated slots
                    af4-trigger-hat-NPTH.drl  non-plated holes
%s
  Slots             ALL slots are PLATED and are to be machined AS DRAWN.
                    They are the blade terminals of J1 and J2, and they come
                    in more than one width on purpose:
%s
                    The narrowest is 0.70 mm. That is deliberate (widened from
                    the 0.40 mm the library footprint specifies); annular ring
                    is 0.25 mm at the worst pad. No file change is needed.
  Castellations     none
  Panelisation      not required

ASSEMBLY
  Quantity          5
  SMD               top face only, %d placements
  Through-hole      %d parts / %d joints, hand-soldered:
%s
                    J1 and J2 are fitted from the TOP face.
                    J3 and J4 are fitted from the BOTTOM face  <-- see note 1
  Unique part nos.  %d
  Sourcing          full turn-key, by manufacturer part number (see BOM).
                    No substitutions without confirmation.

COORDINATE SYSTEM
  The centroid file uses the board's lower-left corner as (0,0) with Y
  increasing upward, VIEWED FROM THE TOP for every row including the two
  bottom-face parts. Rotations are counter-clockwise in degrees. The file
  lists every populated part; the "Type" column says SMD or THT and the
  "Layer" column says which face the part body is on.

CRITICAL NOTES
  1. J3 and J4 (the two 1x10 sockets) go on the BOTTOM face. Their plastic
     bodies hang BELOW the board with the openings facing DOWN, and their
     pins are soldered on the TOP face. The footprints are on the bottom
     copper layer and the bottom silkscreen says so. They plug down onto pin
     headers on another board, so they must also be seated flush and square.
     Every other part on this board is on the TOP face.
  2. J1 (DC barrel jack) and J2 (3.5 mm jack) are both at the same long edge
     of the board, and BOTH plug openings face OUTWARD, off that edge:
     J1's opening is flush with the board edge, J2's nose overhangs it by
     2.3 mm. If a plug could not be pushed straight into either jack from
     outside the board, it is fitted the wrong way round. (Both parts have
     asymmetric pins and only fit their holes one way.)
  3. J1 must be the 2.5 mm centre-pin variant (PJ-079BH). The visually
     similar PJ-002AH / PJ-102AH are 2.0-2.1 mm and will not fit the
     supplied power plug.
  4. C2 is a POLARISED tantalum. The + terminal goes to the 10.4 V rail
     (pad 1, marked on silkscreen and fab layer).
  5. D1, D2, D3, D5 are polarised. D4 is bidirectional - orientation
     does not matter.
  6. U1 straddles a deliberate copper-free isolation band running the
     height of the board. Do not add copper, vias or stitching in that
     band; it is the barrier between the logic side and the feeder-power
     side of the circuit.
""" % (REV, W, H, drill_lines, slot_lines, n, tht_parts, tht_joints, tht_lines, len(rows)))

# ------------------------------------------------------- xlsx (PCBWay upload)
# PCBWay's assembly line item takes the BOM and centroid as spreadsheets.
def write_xlsx(path, table):
    def col(i):
        s_ = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s_ = chr(65 + r) + s_
        return s_
    body = "".join(
        '<row r="%d">%s</row>' % (ri + 1, "".join(
            '<c r="%s%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
            % (col(ci), ri + 1, escape(str(v))) for ci, v in enumerate(row)))
        for ri, row in enumerate(table))
    ns = "http://schemas.openxmlformats.org/"
    files = {
        "[Content_Types].xml":
            '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="%spackage/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>' % ns,
        "_rels/.rels":
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="%spackage/2006/relationships">'
            '<Relationship Id="rId1" Type="%sofficeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>' % (ns, ns),
        "xl/workbook.xml":
            '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="%sspreadsheetml/2006/main" '
            'xmlns:r="%sofficeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/>'
            '</sheets></workbook>' % (ns, ns),
        "xl/_rels/workbook.xml.rels":
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="%spackage/2006/relationships">'
            '<Relationship Id="rId1" Type="%sofficeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>' % (ns, ns),
        "xl/worksheets/sheet1.xml":
            '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="%sspreadsheetml/2006/main">'
            '<sheetData>%s</sheetData></worksheet>' % (ns, body),
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
write_xlsx("af4-trigger-hat-BOM.xlsx", [list(rows[0].keys())] + [list(r.values()) for r in rows])
write_xlsx("af4-trigger-hat-centroid.xlsx", [CENT_HDR] + cent)

# ------------------------------------------------------------------ renders
# What the assembled board should look like, from both faces. The top view is
# where a backwards jack shows; the bottom view is where the sockets belong.
for side in ("top", "bottom"):
    cli("pcb", "render", "--side", side, "--quality", "basic", "--width", "1600",
        "--height", "1400", "-o", "%s-%s.png" % (STEM, side), BRD)

# ------------------------------------------------------------------- zips
# Two packages, because PCBWay's cart splits the order into a fabrication item
# and an assembly item with separate uploads:
#   <stem>-GERBERS.zip  -> the PCB fabrication item
#   BOM.xlsx + centroid.xlsx -> the assembly item
#   <stem>-PCBWay.zip   -> everything in one file, for any other route
def zip_fixed(path, members):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in members:
            z.write(src, arc)
gerbers = sorted(os.listdir("gerbers"))
zip_fixed(STEM + "-GERBERS.zip",
          [(os.path.join("gerbers", fn), fn) for fn in gerbers] + [("PCBWay-README.txt",) * 2])
zip_fixed(STEM + "-PCBWay.zip",
          [(os.path.join("gerbers", fn), "gerbers/" + fn) for fn in gerbers] +
          [(fn, fn) for fn in ("af4-trigger-hat-BOM.csv", "af4-trigger-hat-centroid.csv",
                               "PCBWay-README.txt", STEM + "-top.png", STEM + "-bottom.png")])
print("wrote %s-GERBERS.zip and %s-PCBWay.zip" % (STEM, STEM))
