aF4 PoE Trigger Hat - rev F
Fabrication and assembly notes for PCBWay

BOARD
  Size              57.00 x 50.00 mm (rectangular)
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
                      PTH   0.45 mm  x 11
                      PTH   0.70 mm  x  5
                      PTH   0.80 mm  x  3
                      PTH   1.00 mm  x 20
                      NPTH  1.20 mm  x  5
                      NPTH  2.13 mm  x  1
                      NPTH  3.20 mm  x  2
  Slots             ALL slots are PLATED and are to be machined AS DRAWN.
                    They are the blade terminals of J1 and J2, and they come
                    in more than one width on purpose:
                      0.70 x 1.40 mm   J2
                      0.70 x 2.20 mm   J1
                      0.80 x 2.00 mm   J1
                    The narrowest is 0.70 mm. That is deliberate (widened from
                    the 0.40 mm the library footprint specifies); annular ring
                    is 0.25 mm at the worst pad. No file change is needed.
  Castellations     none
  Panelisation      not required

ASSEMBLY
  Quantity          5
  SMD               top face only, 17 placements
  Through-hole      4 parts / 28 joints, hand-soldered:
                      J1   5 joints
                      J2   3 joints
                      J3  10 joints
                      J4  10 joints
                    J1 and J2 are fitted from the TOP face.
                    J3 and J4 are fitted from the BOTTOM face  <-- see note 1
  Unique part nos.  20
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
