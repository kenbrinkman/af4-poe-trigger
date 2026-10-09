#!/usr/bin/env python3
"""check_jacks.py - prove both board jacks can actually be plugged into.

WHY THIS EXISTS
    The rev E boards came back with J1, the 12 V barrel jack, rotated 180 deg:
    its bore opened onto the middle of the board. Three checks had looked as
    though they covered that, and none of them could fail (master reference
    §A4). This one can. It takes nothing about the jacks from this project:

      * where each jack sits      <- read from af4-trigger-hat.kicad_pcb
      * what each jack is shaped  <- the manufacturer's STEP model, as shipped
                                     in KiCad's 3D library and named by the
                                     footprint itself

    and then does the physical thing: it pushes a plug in from outside the
    board's right-hand edge and measures how much jack it hits. The same plug
    pushed in from the opposite side is the positive control - it must collide,
    or the test is not seeing the jack at all.

        python check_jacks.py                    # the current board
        python check_jacks.py --board af4-trigger-hat-backups/af4-trigger-hat-rev-E-as-fabricated.kicad_pcb
                                                 # the fabricated rev E: J1 FAILS

    Needs cadquery-ocp (the enclosure venv: ~/.venvs/cad/bin/python).
    af4_enclosure_ocp.py imports placed_jacks() from here, so the case is cut
    and checked against these same solids.
"""
import argparse, math, os, re, sys

from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Ax1, gp_Ax2, gp_Trsf
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_ShapeEnum
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_SurfaceType
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "af4-trigger-hat.kicad_pcb")

# The plugs. These are the mating parts' own nominal sizes, not jack geometry:
# a 5.5 x 2.5 mm DC barrel plug and a 3.5 mm audio plug. `reach` is how far
# past the jack's mouth the plug is pushed for the test.
PLUGS = {
    "J1": dict(name="5.5 x 2.5 mm barrel plug", od=5.5, bore=2.5, reach=9.0),
    "J2": dict(name="3.5 mm audio plug",        od=3.5, bore=0.0, reach=8.0),
}
SLACK = 0.10          # radial clearance given to the test plug, mm
MOUTH_INBOARD_MAX = 1.0   # a mouth further inside the board edge than this
                          # cannot be reached through an enclosure wall


def _static(cls, name):                  # OCP 7.x / 8.x spell static methods differently
    f = getattr(cls, name + "_s", None)
    return f if f is not None else getattr(cls, name)


def _span(text, start):
    d, k = 0, start
    while True:
        if text[k] == "(":
            d += 1
        elif text[k] == ")":
            d -= 1
            if d == 0:
                return start, k + 1
        k += 1


def model_dir():
    for d in (os.environ.get("KICAD9_3DMODEL_DIR"), os.environ.get("KICAD_3DMODEL_DIR"),
              "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels",
              "/usr/share/kicad/3dmodels"):
        if d and os.path.isdir(d):
            return d
    raise SystemExit("KiCad 3D model library not found - set KICAD9_3DMODEL_DIR")


def read_board(path):
    """-> (right-hand board edge x, {ref: placement}) straight from the board file."""
    t = open(path, encoding="utf-8").read()
    edge_x = []
    for m in re.finditer(r'\(gr_line', t):
        a, b = _span(t, m.start())
        blk = t[a:b]
        if "Edge.Cuts" in blk:
            edge_x += [float(v) for v in re.findall(r'\((?:start|end) ([-\d.]+)', blk)]
    out = {}
    for m in re.finditer(r'\(footprint ', t):
        a, b = _span(t, m.start())
        blk = t[a:b]
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk) or \
              re.search(r'\(fp_text reference "?([^"\s)]+)', blk)
        if not ref or ref.group(1) not in PLUGS:
            continue
        at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
        mdl = re.search(r'\(model "?([^"\s)]+)"?', blk)
        ma, mb = _span(blk, mdl.start())
        xyz = re.findall(r'\((offset|scale|rotate)\s*\(xyz ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', blk[ma:mb])
        xyz = {k: (float(x), float(y), float(z)) for k, x, y, z in xyz}
        assert xyz.get("offset") == (0, 0, 0) and xyz.get("rotate") == (0, 0, 0) \
            and xyz.get("scale") == (1, 1, 1), "%s: 3D model is offset/rotated/scaled: %s" % (ref.group(1), xyz)
        assert '(layer "F.Cu")' in blk, "%s is not on the front of the board" % ref.group(1)
        out[ref.group(1)] = dict(x=float(at.group(1)), y=float(at.group(2)),
                                 rot=float(at.group(3) or 0),
                                 # KiCad 7 footprints name the .wrl twin of the same model
                                 model=re.sub(r'\.wrl$', '.step',
                                              re.sub(r'\$\{KICAD\d*_3DMODEL_DIR\}', model_dir(),
                                                     mdl.group(1))))
    return max(edge_x), out


def placed_jacks(board=BOARD):
    """Each jack's vendor solid, placed where the board file puts it.

    Frame: x = KiCad x, y = MINUS KiCad y (so the frame is right-handed and is
    the enclosure's own), z = height above the board's top face.
    Returns (edge_x, {ref: dict(solid, axis_y, axis_z, mouth_x, into, ...)}).
    """
    edge_x, place = read_board(board)
    jacks = {}
    for ref, p in sorted(place.items()):
        rd = STEPControl_Reader()
        if rd.ReadFile(p["model"]) != 1:
            raise SystemExit("cannot read %s" % p["model"])
        rd.TransferRoots()
        # KiCad: model frame -> board is a rotation by the footprint angle about
        # +z, then a translation to the footprint's position.
        tr = gp_Trsf(); tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), math.radians(p["rot"]))
        tt = gp_Trsf(); tt.SetTranslation(gp_Vec(p["x"], -p["y"], 0))
        solid = BRepBuilderAPI_Transform(rd.OneShape(), tt.Multiplied(tr), True).Shape()

        # the bore: the cylindrical face of the model whose diameter is the plug's
        want_r, axis = PLUGS[ref]["od"] / 2, None
        ex = TopExp_Explorer(solid, TopAbs_ShapeEnum.TopAbs_FACE)
        while ex.More():
            s = BRepAdaptor_Surface(_static(TopoDS, "Face")(ex.Current()))
            if s.GetType() == GeomAbs_SurfaceType.GeomAbs_Cylinder and abs(s.Cylinder().Radius() - want_r) < 0.06:
                axis = s.Cylinder().Axis()
                break
            ex.Next()
        if axis is None:
            raise SystemExit("%s: no %.2f mm bore found in %s" % (ref, 2 * want_r, p["model"]))
        d, o = axis.Direction(), axis.Location()
        bb = Bnd_Box(); _static(BRepBndLib, "Add")(solid, bb)
        lo, hi = bb.CornerMin(), bb.CornerMax()
        jacks[ref] = dict(solid=solid, model=p["model"], rot=p["rot"],
                          dir=(d.X(), d.Y(), d.Z()), axis_y=o.Y(), axis_z=o.Z(),
                          x0=lo.X(), x1=hi.X(), y0=lo.Y(), y1=hi.Y(), z1=hi.Z())
    return edge_x, jacks


def plug_solid(ref, y, z, x_tip, x_tail):
    """The test plug: a tube (J1) or pin (J2) lying along x from tip to tail."""
    pl = PLUGS[ref]
    x0, ln = min(x_tip, x_tail), abs(x_tail - x_tip)
    ax = gp_Ax2(gp_Pnt(x0, y, z), gp_Dir(1, 0, 0))
    s = BRepPrimAPI_MakeCylinder(ax, pl["od"] / 2 - SLACK, ln).Shape()
    if pl["bore"]:
        s = BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeCylinder(ax, pl["bore"] / 2 + SLACK, ln).Shape()).Shape()
    return s


def volume(s):
    g = GProp_GProps(); _static(BRepGProp, "VolumeProperties")(s, g)
    return g.Mass()


def collide(a, b):
    return volume(BRepAlgoAPI_Common(a, b).Shape())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", default=BOARD)
    args = ap.parse_args()
    edge_x, jacks = placed_jacks(args.board)
    fails = []

    def chk(name, good, detail):
        print("  [%s] %-50s %s" % ("OK " if good else "FAIL", name, detail))
        if not good:
            fails.append(name)

    print("check_jacks - %s" % os.path.relpath(args.board, HERE))
    print("  board right-hand edge at x %.2f" % edge_x)
    chk("both jacks found on the board", sorted(jacks) == sorted(PLUGS), ", ".join(sorted(jacks)))
    for ref, j in jacks.items():
        pl = PLUGS[ref]
        print("  %s  %s, footprint rotation %g" % (ref, os.path.basename(j["model"]), j["rot"]))
        chk("%s bore axis is square to the right-hand edge" % ref,
            abs(abs(j["dir"][0]) - 1) < 1e-6, "direction (%.2f, %.2f, %.2f)" % j["dir"])
        # from outside the right-hand edge, pushed in to `reach` past the jack's
        # right-hand face ...
        right = plug_solid(ref, j["axis_y"], j["axis_z"], j["x1"] - pl["reach"], j["x1"] + 12)
        # ... and the control: the same plug from the other side.
        left = plug_solid(ref, j["axis_y"], j["axis_z"], j["x0"] + pl["reach"], j["x0"] - 12)
        v_r, v_l = collide(right, j["solid"]), collide(left, j["solid"])
        chk("%s takes a %s from the RIGHT" % (ref, pl["name"]), v_r < 0.05,
            "%.2f mm3 of jack in the way (want 0)" % v_r)
        chk("%s control: the same plug from the LEFT collides" % ref, v_l > 5.0,
            "%.2f mm3 of jack in the way (want > 5)" % v_l)
        chk("%s mouth is at or past the board edge (-%.1f mm)" % (ref, MOUTH_INBOARD_MAX),
            j["x1"] >= edge_x - MOUTH_INBOARD_MAX,
            "mouth x %.2f, edge %.2f (%+.2f)" % (j["x1"], edge_x, j["x1"] - edge_x))
        print("       axis: KiCad y %.2f, %.2f mm above the board top;  mouth x %.2f"
              % (-j["axis_y"], j["axis_z"], j["x1"]))
    print("\nALL CHECKS PASSED" if not fails else "\n*** %d CHECK(S) FAILED ***" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
