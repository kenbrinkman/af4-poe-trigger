#!/usr/bin/env python3
"""Generate the aF4 PoE Trigger Hat (rev F) KiCad PCB.

rev F is rev E with the three things the fabricated rev E boards got wrong
put right in the fab data itself, so a board ordered from this script works
as delivered:

  1. J1, the 12 V barrel jack, faces OUTWARD. rev E placed it at rotation 270,
     which aimed its bore at the middle of the board; nothing could be plugged
     in. It is now at rotation 90 - the same handedness as J2 - with its mouth
     at the board's right-hand edge. check_jacks.py proves this against the
     manufacturer's own 3D model, not against a number typed here.
  2. J3/J4, the two 1x10 sockets, are on the BACK of the board (B.Cu), where
     they have to be to plug down onto the Olimex headers. rev E carried them
     on F.Cu and the assembler, correctly, built what the data said.
  3. The silkscreen says 20 s, which is what the firmware does.

Nothing else moved: same outline, same mounting holes, same nets, same BOM.
rev E is the board that was fabricated on PCBWay order YB1800644 and is the
one installed; its fab data is frozen in af4-trigger-hat-rev-E-*.zip.

Runs against the KiCad 9 footprint library. Run post.py next (zone fill, DRC,
placement checks), then check_jacks.py, then make_package.py.

Coordinates are expressed in the Olimex ESP32-POE-ISO Rev N board frame, so the
socket positions come straight from the vendor CAD:
  ESP32 outline  x 90.15..118.15   y 90.00..188.15
  EXT1 pin1      (91.44, 123.22)   pin3 = GND    (91.44, 128.30)
  EXT2 pin1      (116.84, 123.22)  pin6 = GPIO32 (116.84, 135.92)
"""
import re, os, math

# Stock KiCad footprint library. Set KICAD_FOOTPRINT_DIR to override; otherwise
# the first of these that exists is used (macOS app bundle, then Linux).
FPDIR = next((d for d in (os.environ.get("KICAD_FOOTPRINT_DIR"),
                          "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints",
                          "/usr/share/kicad/footprints")
              if d and os.path.isdir(d)), None)
if FPDIR is None:
    raise SystemExit("KiCad footprint library not found - set KICAD_FOOTPRINT_DIR")
# project-local footprints take precedence over the stock KiCad libraries.
# aF4.pretty holds parts whose stock footprint is wrong for the part we buy -
# see AQY212GS_SOP4_Panasonic.kicad_mod.
LOCALFP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "footprints")

MIN_SLOT = 0.70   # PCBWay will not route a slot narrower than this; some library
                  # footprints (SJ1-3523N) specify 0.40 mm blade slots, which would
                  # trigger an engineering query. Widened here, annular ring checked.

BX0, BX1 = 89.15, 146.15      # 57.0 mm
BY0, BY1 = 110.00, 160.00     # 50.0 mm
GAP_L, GAP_R = 121.65, 126.35  # isolation frontier (logic | power)

nets = {}
def net(name):
    if name not in nets:
        nets[name] = len(nets) + 1
    return nets[name]
net("")

# ------------------------------------------------------------------- helpers
def load(lib, name):
    for root in (LOCALFP, FPDIR):
        path = os.path.join(root, lib + ".pretty", name + ".kicad_mod")
        if os.path.exists(path):
            return open(path).read()
    raise FileNotFoundError("%s:%s not found in %s or %s" % (lib, name, LOCALFP, FPDIR))

def sexp_span(text, start):
    i = text.index("(", start)
    d, k = 0, text.index("(", start)
    while k < len(text):
        if text[k] == "(":
            d += 1
        elif text[k] == ")":
            d -= 1
            if d == 0:
                return i, k + 1
        k += 1
    raise ValueError("unbalanced s-expression")

def xf(fx, fy, px, py, rot):
    """KiCad footprint-local -> board coordinates."""
    a = math.radians(rot)
    return (fx + px * math.cos(a) + py * math.sin(a),
            fy - px * math.sin(a) + py * math.cos(a))

PADS = {}   # (ref, padnum) -> (x, y)
WIDENED = []
FPS = []

def flip_to_back(body):
    """Rewrite a footprint body for the back of the board, the way KiCad stores it.

    Every F.* layer becomes its B.* twin, local Y changes sign, and text is
    mirrored so it reads from the back. KiCad's stored form of a back-side
    footprint is a top-to-bottom mirror; the left-to-right flip wanted here
    (pin 1 stays in its hole) is that plus 180 degrees of footprint rotation,
    which place() adds. post.py checks the result against pcbnew's own Flip
    rather than trusting this function.
    """
    body = re.sub(r'"([FB])\.(Cu|SilkS|Fab|CrtYd|Mask|Paste|Adhes)"',
                  lambda m: '"%s.%s"' % ("B" if m.group(1) == "F" else "F", m.group(2)),
                  body)
    def neg(m):
        return "(%s %s %g" % (m.group(1), m.group(2), -float(m.group(3)) + 0.0)
    body = re.sub(r'\((at|start|end|center|mid|xy) (-?[\d.]+) (-?[\d.]+)', neg, body)
    def mirror(m):
        blk = m.group(0)
        if "(justify" in blk:
            return re.sub(r'\(justify ([^)]*)\)', r'(justify \1 mirror)', blk, count=1)
        return blk[:-1] + " (justify mirror))"
    out, i = [], 0
    while True:
        j = body.find("(effects", i)
        if j < 0:
            out.append(body[i:]); break
        a, b = sexp_span(body, j)
        out.append(body[i:a]); out.append(mirror(re.match(r'(?s).*', body[a:b])))
        i = b
    return "".join(out)

def place(lib, fpname, ref, value, x, y, rot=0, netmap=None, side="F"):
    t = load(lib, fpname)
    netmap = netmap or {}

    # header: handle both quoted (KiCad 6+) and bare (legacy) footprint names
    m = re.match(r'\(footprint\s+("?)([^"\s)]+)\1', t)
    name, t = m.group(2), t[m.end():]
    # drop the footprint's own version/layer tokens that now duplicate ours
    t = re.sub(r'\(version \d+\)\s*', '', t, count=1)
    t = re.sub(r'\(generator [^)]*\)\s*', '', t, count=1)
    t = re.sub(r'\(generator_version [^)]*\)\s*', '', t, count=1)
    t = re.sub(r'\(layer "?F\.Cu"?\)\s*', '', t, count=1)
    t = re.sub(r'\(tedit [^)]*\)\s*', '', t, count=1)
    # A placed part is a placed part. Some library footprints (SJ1-3523N) carry
    # "exclude from BOM / position files" flags that would silently drop the
    # part from any tool-generated BOM or centroid; keep only the mount type.
    t = re.sub(r'\(attr (through_hole|smd)(?: [a-z_ ]+)?\)', r'(attr \1)', t, count=1)

    # reference and value: KiCad 8+ stores them as properties, 6/7 as fp_text
    for kind, new in (("Reference", ref), ("Value", value)):
        t, n = re.subn(r'\(property "%s" "[^"]*"' % kind,
                       '(property "%s" "%s"' % (kind, new), t, count=1)
        if not n:
            t = re.sub(r'\(fp_text %s ("?)[^"\s)]*\1' % kind.lower(),
                       '(fp_text %s "%s"' % (kind.lower(), new), t, count=1)
    s = t.find('(property "Value"')
    if s < 0:
        s = t.find('(fp_text value')
    if s >= 0:
        a, b = sexp_span(t, s)
        blk = t[a:b]
        if "hide" not in blk:
            blk = re.sub(r'\(layer "?F\.Fab"?\)', lambda mm: mm.group(0) + " (hide yes)",
                         blk, count=1)
        t = t[:a] + blk + t[b:]

    if side == "B":
        t = flip_to_back(t)
        rot = (180 - rot) % 360      # stored orientation of a left-right flip
    t = ('(footprint "%s" (layer "%s.Cu")\n  (at %.4f %.4f%s)'
         % (name, side, x, y, "" if rot == 0 else " %g" % rot)) + t

    # strip any Edge.Cuts geometry the footprint carries (jack nose notches):
    # our board outline is a plain rectangle and the noses simply overhang it.
    for tag in ("(fp_line", "(fp_arc", "(fp_circle", "(fp_poly", "(fp_rect"):
        out, i = [], 0
        while True:
            j = t.find(tag, i)
            if j < 0:
                out.append(t[i:]); break
            a, b = sexp_span(t, j)
            blk = t[a:b]
            out.append(t[i:a])
            if 'Edge.Cuts' not in blk:
                out.append(blk)
            i = b
        t = "".join(out)

    # pads: rotate pad angles with the footprint, attach nets, record positions
    out, i = [], 0
    while True:
        j = t.find("(pad ", i)
        if j < 0:
            out.append(t[i:]); break
        out.append(t[i:j])
        a, b = sexp_span(t, j)
        pad = t[a:b]
        num = re.match(r'\(pad "?([^"\s]*)"?', pad).group(1)
        at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', pad)
        px, py = float(at.group(1)), float(at.group(2))
        if num:
            PADS[(ref, num)] = xf(x, y, px, py, rot)
        if rot:
            ang = float(at.group(3)) if at.group(3) else 0.0
            pad = (pad[:at.start()] + "(at %g %g %g)" % (px, py, (ang + rot) % 360)
                   + pad[at.end():])
        # manufacturability: widen any slot narrower than MIN_SLOT
        def widen(mm):
            a, bb = float(mm.group(1)), float(mm.group(2))
            na, nb = max(a, MIN_SLOT), max(bb, MIN_SLOT)
            if (na, nb) != (a, bb):
                WIDENED.append((ref, num, a, bb, na, nb))
            return "(drill oval %g %g)" % (na, nb)
        pad = re.sub(r'\(drill oval ([\d.]+) ([\d.]+)\)', widen, pad)
        if num in netmap:
            n = netmap[num]
            pad = pad[:-1] + ' (net %d "%s"))' % (net(n), n)
        out.append(pad)
        i = b
    FPS.append("".join(out))

def PP(ref, pad):
    return PADS[(ref, str(pad))]

segs, vias, gfx = [], [], []
def seg(p1, p2, netname, layer="F.Cu", w=0.35):
    segs.append('  (segment (start %.4f %.4f) (end %.4f %.4f) (width %.2f) '
                '(layer "%s") (net %d))' % (p1[0], p1[1], p2[0], p2[1], w, layer, net(netname)))

def route(pts, netname, w=0.35, layer="F.Cu"):
    for p1, p2 in zip(pts, pts[1:]):
        if p1 != p2:
            seg(p1, p2, netname, layer, w)

def via(x, y, netname):
    vias.append('  (via (at %.4f %.4f) (size 0.9) (drill 0.45) '
                '(layers "F.Cu" "B.Cu") (net %d))' % (x, y, net(netname)))

def line(x1, y1, x2, y2, layer, w=0.15):
    gfx.append('  (gr_line (start %.4f %.4f) (end %.4f %.4f) (stroke (width %.2f) '
               '(type solid)) (layer "%s"))' % (x1, y1, x2, y2, w, layer))

def text(s, x, y, layer="F.SilkS", size=1.0, thick=0.15, rot=0, just=None):
    j = ' (justify %s)' % just if just else ''
    gfx.append('  (gr_text "%s" (at %.4f %.4f%s) (layer "%s") (effects (font '
               '(size %.2f %.2f) (thickness %.2f))%s))'
               % (s, x, y, "" if rot == 0 else " %g" % rot, layer, size, size, thick, j))

# ================================================================ PLACEMENT
# ---- logic domain ----------------------------------------------------------
# Both sockets are on the BACK of the board: bodies hang below it and plug down
# onto the Olimex headers, solder joints on the top face. A 1xN in-line part
# does not mirror when it changes face, so pin 1 stays in the hole it was in.
place("Connector_PinSocket_2.54mm", "PinSocket_1x10_P2.54mm_Vertical",
      "J3", "EXT1", 91.44, 123.22, 0, {"3": "GNDL"}, side="B")
place("Connector_PinSocket_2.54mm", "PinSocket_1x10_P2.54mm_Vertical",
      "J4", "EXT2", 116.84, 123.22, 0, {"6": "GPIO32"}, side="B")

# The PhotoMOS bridges the isolation frontier: pins 1/2 (LED) in the logic
# domain, pins 3/4 (a symmetric MOSFET pair) in the feeder-power domain.
# U1 land pattern. Taken from the RECOMMENDED MOUNTING PAD drawing in Panasonic's
# semi_eng_gu_sop4_1a.pdf, NOT from a stock library part - see
# footprints/aF4.pretty/AQY212GS_SOP4_Panasonic.kicad_mod.
#   Panasonic: pad 0.8 wide (pitch axis) x 1.2 long (lead axis),
#              centres 2.54 apart on the pitch axis, 6.0 apart across the span.
# History: rev D originally shipped SO-4_4.4x2.3mm_P1.27mm (1.27 mm pitch, an
# OPTEK OPIA403 pattern) - every pin missed its pad. The interim fix used KiCad's
# SO-4_4.4x4.3mm_P2.54mm, which has the right pad CENTRES but its pads are rotated
# 90 deg: 0.8 along the lead axis where Panasonic asks for 1.2, i.e. no toe fillet.
place("aF4", "AQY212GS_SOP4_Panasonic", "U1", "AQY212GS", 124.00, 137.00, 0,
      {"1": "LED_A", "2": "GNDL", "3": "TIP", "4": "+10V4"})
place("Resistor_SMD", "R_0805_2012Metric", "R1", "220R", 120.50, 132.00, 0,
      {"1": "GPIO32", "2": "LED_A"})
place("Resistor_SMD", "R_0805_2012Metric", "R2", "10k", 112.00, 132.11, 0,
      {"1": "GNDL", "2": "GPIO32"})

# ---- power domain: connectors ----------------------------------------------
# Both jacks mate through the enclosure's +X wall, so both bores must open
# toward the board's right-hand edge (BX1). Both footprints have the bore on
# footprint-local +Y, and rotation 90 is what turns local +Y to board +X.
# J1 at rotation 270 was the rev E error. Per CUI's STEP model the PJ-079BH's
# mouth is at local y +10.32 and its axis at local x -3.19, which puts the
# mouth at x 146.12 (0.03 mm inside the edge) and the axis at y 115.19.
# Those four numbers are a comment; check_jacks.py is the check.
place("Connector_BarrelJack", "BarrelJack_CUI_PJ-079BH_Horizontal",
      "J1", "PJ-079BH", 135.80, 112.00, 90, {"1": "+12V_RAW", "2": "GNDP"})
place("Connector_Audio", "Jack_3.5mm_CUI_SJ1-3523N_Horizontal",
      "J2", "SJ1-3523N", 141.65, 148.50, 90, {"T": "TIP", "S": "GNDP", "R": "GNDP"})

# ---- power domain: input chain ---------------------------------------------
place("Resistor_SMD", "R_1206_3216Metric", "F1", "010", 129.50, 112.00, 180,
      {"1": "+12V_RAW", "2": "+12V_F"})     # rot 180 puts pad 1 on the right
place("Diode_SMD", "D_SMA", "D1", "SS14", 128.20, 117.50, 90,
      {"1": "+12V", "2": "+12V_F"})         # pad1 = cathode, lower
place("Diode_SMD", "D_SMA", "D2", "SMAJ13A", 128.20, 126.50, 270,
      {"1": "+12V", "2": "GNDP"})           # pad1 = cathode, upper

# ---- power domain: regulator ------------------------------------------------
place("Capacitor_SMD", "C_1206_3216Metric", "C1", "10uF/50V", 132.60, 124.50, 180,
      {"1": "+12V", "2": "GNDP"})           # pad1 right
place("Package_TO_SOT_SMD", "SOT-223-3_TabPin2", "U2", "LM1117MPX-ADJ",
      141.00, 127.50, 180, {"1": "ADJ", "2": "+10V4", "3": "+12V"})
place("Capacitor_Tantalum_SMD", "CP_EIA-3528-21_Kemet-B", "C2", "10uF/25V",
      138.50, 134.00, 180, {"1": "+10V4", "2": "GNDP"})
place("Resistor_SMD", "R_0805_2012Metric", "R4", "121R", 143.00, 133.00, 180,
      {"1": "+10V4", "2": "ADJ"})
place("Resistor_SMD", "R_0805_2012Metric", "R5", "887R", 143.00, 136.00, 0,
      {"1": "ADJ", "2": "GNDP"})

# ---- power domain: indicators and trigger output ---------------------------
place("Resistor_SMD", "R_0805_2012Metric", "R6", "1k0", 136.00, 139.00, 0,
      {"1": "+10V4", "2": "PWRLED"})
place("LED_SMD", "LED_0805_2012Metric", "D3", "GRN", 139.50, 139.00, 180,
      {"1": "GNDP", "2": "PWRLED"})
place("Resistor_SMD", "R_0805_2012Metric", "R3", "100k", 128.20, 143.30, 90,
      {"1": "TIP", "2": "GNDP"})
place("Resistor_SMD", "R_0805_2012Metric", "R7", "6k8", 128.20, 147.20, 270,
      {"1": "TIP", "2": "FEEDLED"})
place("LED_SMD", "LED_0805_2012Metric", "D5", "YEL", 128.20, 150.80, 90,
      {"1": "GNDP", "2": "FEEDLED"})
place("Diode_SMD", "D_SMB", "D4", "SMBJ13CA", 129.90, 156.00, 0,
      {"1": "TIP", "2": "GNDP"})

# ---- test points -----------------------------------------------------------
for ref, val, x, y, n in [("TP1", "12V", 131.50, 120.00, "+12V"),
                          ("TP2", "10V4", 134.00, 131.00, "+10V4"),
                          ("TP4", "GND", 132.00, 145.00, "GNDP"),
                          ("TP3", "TIP", 131.50, 150.00, "TIP"),
                          ("TP5", "GNDL", 105.00, 143.00, "GNDL")]:
    place("TestPoint", "TestPoint_Pad_D1.5mm", ref, val, x, y, 0, {"1": n})

# ---- mounting holes --------------------------------------------------------
# Both sit in the isolation band, at the only X where a floor standoff in the
# enclosure clears the ESP32's right edge (118.15 in the Olimex frame) while the
# screw head still clears the parts column.
for ref, x, y in [("H1", 123.00, 118.00), ("H2", 123.50, 147.00)]:
    place("MountingHole", "MountingHole_3.2mm_M3_ISO7380", ref, "M3", x, y, 0)

# ================================================================== ROUTING
# Grounds ride the two pours; only signal and power nets are routed.
route([PP("J4", "6"), (118.60, 135.92), (118.60, 132.00), PP("R1", "1")], "GPIO32")
route([(118.60, 132.11), PP("R2", "2")], "GPIO32")
route([PP("R1", "2"), (121.60, 132.00), (121.60, PP("U1", "1")[1]),
       PP("U1", "1")], "LED_A")

# 12 V in -> polyfuse -> reverse-polarity Schottky -> TVS -> bulk cap -> LDO
route([PP("J1", "1"), PP("F1", "1")], "+12V_RAW", w=0.60)   # same y, one segment
route([PP("F1", "2"), (128.20, PP("F1", "2")[1]), PP("D1", "2")],
      "+12V_F", w=0.60)
route([PP("D1", "1"), PP("D2", "1")], "+12V", w=0.60)
route([PP("D2", "1"), (128.20, 122.60), (131.50, 122.60), PP("TP1", "1")],
      "+12V", w=0.60)
route([(131.50, 122.60), (134.075, 122.60), PP("C1", "1")], "+12V", w=0.60)
route([(134.075, 123.20), (145.00, 123.20), (145.00, 125.20), PP("U2", "3")],
      "+12V", w=0.60)

# LDO out: tab -> C2, divider, indicator, PhotoMOS
route([(137.85, 127.50), (144.15, 127.50)], "+10V4", w=0.60)   # tab <-> pin 2
route([PP("U2", "2"), (137.85, 131.60), (134.00, 131.60), PP("TP2", "1")],
      "+10V4", w=0.60)
route([(137.85, 131.60), (140.25, 131.60), (140.25, 134.00), PP("C2", "1")],
      "+10V4", w=0.60)
route([(140.25, 131.60), (143.9125, 131.60), PP("R4", "1")], "+10V4", w=0.60)
route([PP("TP2", "1"), (134.00, 134.00), (129.50, 134.00),
       (129.50, PP("U1", "4")[1]), PP("U1", "4")], "+10V4", w=0.60)
route([(134.00, 134.00), (134.00, 139.00), PP("R6", "1")], "+10V4", w=0.50)
route([PP("R6", "2"), PP("D3", "2")], "PWRLED")

# adjust divider
route([PP("U2", "1"), (145.00, 129.80), (145.00, 134.50), (142.0875, 134.50),
       PP("R4", "2")], "ADJ")
route([(142.0875, 134.50), PP("R5", "1")], "ADJ")

# trigger output
route([PP("U1", "3"), (130.00, PP("U1", "3")[1]), (130.00, 144.2125),
       PP("R3", "1")],
      "TIP", w=0.50)
route([PP("R3", "1"), PP("R7", "1")], "TIP", w=0.50)
route([PP("R7", "2"), PP("D5", "2")], "FEEDLED")
route([(130.00, 143.50), (136.65, 143.50)], "TIP", w=0.50)
route([(130.00, 144.2125), (130.00, 154.00), (127.60, 154.00), PP("D4", "1")],
      "TIP", w=0.50)
route([(130.00, 150.00), PP("TP3", "1")], "TIP", w=0.50)

for vx, vy in [(96.00, 120.00), (96.00, 150.00), (108.00, 145.00),
               (112.00, 120.00)]:
    via(vx, vy, "GNDL")
for vx, vy in [(127.50, 132.00), (134.00, 118.00), (145.00, 140.00),
               (133.00, 158.00), (127.00, 158.00),
               (126.90, 141.00), (126.90, 152.80)]:
    via(vx, vy, "GNDP")

# ==================================================================== ZONES
def zone(netname, pts, layers, prio=0):
    poly = " ".join("(xy %.4f %.4f)" % (x, y) for x, y in pts)
    lay = " ".join('"%s"' % l for l in layers)
    return """  (zone (net %d) (net_name "%s") (layers %s) (hatch edge 0.5)
    (priority %d) (connect_pads (clearance 0.25))
    (min_thickness 0.20) (filled_areas_thickness no)
    (fill yes (thermal_gap 0.35) (thermal_bridge_width 0.5))
    (polygon (pts %s)))""" % (net(netname), netname, lay, prio, poly)

M = 0.4
logic_poly = [(BX0 + M, BY0 + M), (GAP_L, BY0 + M), (GAP_L, BY1 - M), (BX0 + M, BY1 - M)]
power_poly = [(GAP_R, BY0 + M), (BX1 - M, BY0 + M), (BX1 - M, BY1 - M), (GAP_R, BY1 - M)]
ZONES = [zone("GNDL", logic_poly, ["F.Cu", "B.Cu"]),
         zone("GNDP", power_poly, ["F.Cu", "B.Cu"])]

# =============================================================== BOARD EDGE
line(BX0, BY0, BX1, BY0, "Edge.Cuts")
line(BX1, BY0, BX1, BY1, "Edge.Cuts")
line(BX1, BY1, BX0, BY1, "Edge.Cuts")
line(BX0, BY1, BX0, BY0, "Edge.Cuts")

# isolation frontier markers, broken where U1 bridges them
for lay in ("F.SilkS", "B.SilkS"):
    for x in (GAP_L + 0.5, GAP_R - 0.5):
        line(x, BY0 + 3.5, x, 134.0, lay, 0.2)
        line(x, 140.0, x, BY1 - 3.5, lay, 0.2)

# =============================================================== SILKSCREEN
text("aF4 PoE TRIGGER HAT", 107.00, 114.20, size=1.3, thick=0.24)
text("rev F    inD aF4 frozen feeder", 107.00, 116.60, size=0.85)
text("ISOLATION BARRIER", 124.00, 125.50, size=0.8, thick=0.15, rot=90)
text("EXT1", 95.60, 124.60, size=1.0)
text("EXT2", 112.40, 124.60, size=1.0)
text("PIN 1", 95.60, 121.60, size=0.75)
text("PIN 1", 112.40, 121.60, size=0.75)
text("GND = EXT1 pin 3", 105.00, 129.00, size=0.85)
text("GPIO32 = EXT2 pin 6", 105.00, 131.50, size=0.85)
text("J1 = 12V IN 5.5x2.5 CENTRE +", 105.00, 149.50, size=0.8)
text("J2 = TRIGGER OUT 3.5mm TIP", 105.00, 152.00, size=0.8)
# The five fabricated rev E boards read "10.4V 10s pulse": the firmware moved to
# a 20 s pulse on 2026-09-01, after those Gerbers had shipped.
text("10.4V 20s pulse, >=5 min apart", 105.00, 154.50, size=0.8)
text("K. Brinkman 2026", 105.00, 157.00, size=0.8)
# Which face the sockets go on, said on the board itself, on both faces. The
# mounting side of a through-hole part is in no Gerber; rev E proved it.
text("J3 J4: SOCKET BODIES ON", 104.14, 136.60, size=0.8)
text("THE OTHER (BOTTOM) FACE", 104.14, 138.00, size=0.8)
text("J3 J4 SOCKET BODIES THIS FACE", 104.14, 137.30, layer="B.SilkS", size=0.8,
     just="mirror")

# ==================================================================== EMIT
netdecl = "\n".join('  (net %d "%s")' % (i, n)
                    for n, i in sorted(nets.items(), key=lambda kv: kv[1]))

doc = """(kicad_pcb (version 20241229) (generator "pcbnew") (generator_version "9.0")

  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A4")
  (title_block
    (title "aF4 PoE Trigger Hat")
    (date "2026-10-09")
    (rev "F")
    (company "inD aF4 frozen feeder")
  )

  (layers
    (0 "F.Cu" signal) (2 "B.Cu" signal)
    (9 "F.Adhes" user "F.Adhesive") (11 "B.Adhes" user "B.Adhesive")
    (13 "F.Paste" user) (15 "B.Paste" user)
    (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen")
    (1 "F.Mask" user) (3 "B.Mask" user)
    (17 "Dwgs.User" user "User.Drawings") (19 "Cmts.User" user "User.Comments")
    (21 "Eco1.User" user "User.Eco1") (23 "Eco2.User" user "User.Eco2")
    (25 "Edge.Cuts" user) (27 "Margin" user)
    (31 "F.CrtYd" user "F.Courtyard") (29 "B.CrtYd" user "B.Courtyard")
    (35 "F.Fab" user) (33 "B.Fab" user)
  )

  (setup
    (pad_to_mask_clearance 0)
    (allow_soldermask_bridges_in_footprints no)
    (tenting front back)
  )

%s

%s

%s

%s

%s
)
""" % (netdecl, "\n".join(FPS), "\n".join(gfx), "\n".join(segs + vias), "\n".join(ZONES))

open("af4-trigger-hat.kicad_pcb", "w").write(doc)
for ref, num, a, b, na, nb in WIDENED:
    print("  widened slot %s pad %s: %.2fx%.2f -> %.2fx%.2f mm" % (ref, num, a, b, na, nb))
print("nets %d | footprints %d | segments %d | board %.1f x %.1f mm"
      % (len(nets) - 1, len(FPS), len(segs), BX1 - BX0, BY1 - BY0))
