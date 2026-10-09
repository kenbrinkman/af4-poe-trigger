# aF4 Trigger Enclosure — rev D print & assembly notes

> **Two cases, one lid.** `af4_enclosure_ocp.py` builds the case for either board revision,
> selected by `AF4_BOARD_REV` (default **F**):
>
> | | rev F board | rev E board (the installed unit) |
> |---|---|---|
> | Case file | `aF4-trigger-case-revF.stl` / `.step` | `aF4-trigger-case.stl` / `.step` |
> | 12 V through the +X wall | Ø7.4 hole on J1's own axis, with a Ø13 × 1.8 U-shaped outside recess for the plug body | D-hole for a DC-099 panel jack at (y −172.50, z +6.00), plus a cable tie post on the floor |
> | Build and check | `python af4_enclosure_ocp.py` · `python verify_enclosure.py` | `AF4_BOARD_REV=E python af4_enclosure_ocp.py` · `AF4_BOARD_REV=E python verify_enclosure.py` |
>
> `aF4-trigger-lid.stl` is byte-identical out of either mode. Everything about the envelope, the
> standoffs, the stack and the lid below applies to both. The rev F case has not been printed
> yet. → master reference §15

Case for the ESP32-POE-ISO plus the trigger hat. Modelled against the
measured `reference/vendor/ESP32-PoE-ISO_Rev_N.step` and against the hat's own KiCad geometry;
fit verified digitally (zero interference — the build script asserts it). Regenerated at the
1.5 mm hat lift on Kenny's Mac 2026-09-16 (`cadquery-ocp` 8.0.1): every script check, every solid
test and `verify_enclosure.py` pass.

**External: 65.2 × 117.0 × 39.9 mm** (rev C was 59.7 × 155 × 38.9). 38 mm shorter,
5.5 mm wider, 1 mm taller — 38.4 mm until the hat was raised 1.5 mm on 2026-09-16 to clear
an Olimex capacitor (master reference §6.3). Interior volume drops about 18 %, and everything that
used to be hand-wired inside it is gone.

## Files

- `hardware/enclosure/aF4-trigger-case.stl` / `.step` — case body
- `hardware/enclosure/aF4-trigger-lid.stl` / `.step` — lid, exported print-side down (flat top on bed)
- `hardware/enclosure/af4_enclosure_ocp.py` — parametric source (Python/OpenCascade); every dimension
  is a named constant and the script runs a geometry + solid-interference check
  before it exports. **Needs `cadquery-ocp`, so it runs on Kenny's Mac only** — in the
  `~/.venvs/cad` venv, which Claude Code sessions on the Mac can also use (§9.2).
- `hardware/enclosure/verify_enclosure.py` — **numpy-only check of the exported STLs** against
  the script's parameters, the measured Olimex parts and the vendor ESP32 mesh. Runs anywhere,
  including a session. Regenerate then verify:

  ```
  cd hardware/enclosure
  python3 af4_enclosure_ocp.py
  python3 af4_hat_dummy_ocp.py
  python3 verify_enclosure.py
  ```

  Expect `all geometry checks pass` from the first and `ALL CHECKS PASSED` from the last. The
  lid's print file does not change with `HAT_Z` — only the case needs reprinting after a lift.

## What changed from rev C

| Rev C feature | Rev D |
|---|---|
| Protoboard bay + 4 bosses past the antenna end | **Gone.** The case now stops 1.7 mm past the antenna tip |
| MP1584EN buck pocket on the left wall | **Gone** (it was already vestigial) |
| DC-099 barrel jack in the input wall | **Gone.** The barrel jack is on the hat |
| PG7 gland in the output wall | **Gone.** The 3.5 mm jack is on the hat |
| Both user connectors on opposite short walls | Both on **one long wall**, side by side |
| — | **New:** two tall standoffs carrying the hat |
| — | **New:** four light-pipe LED sight holes in the lid, and an engraved label |

## Layout

- **Input wall (−Y):** RJ45 flush cutout only, jack face in the outer wall plane
  with a 0.5 mm reveal. Inner-face relief pockets clear the latch wings and the
  top shield bump, exactly as in rev C — that fit is proven, so it was left alone.
- **Long wall (+X):** the hat's two jacks. **Rev F case:** barrel jack at y = −115.19,
  axis at z 19.32; 3.5 mm jack at y = −148.50, axis at z 18.22. Both axes are CUI's STEP
  models placed by the board file, and the script checks them every run. The 3.5 mm hole is a
  truncated teardrop so it bridges without support.
  - The barrel hole is Ø7.4 with a **Ø13 × 1.8 mm recess on the outside, open to the top of
    the wall** (a full circle would break through the rim by 0.8 mm at this height).
    That thins the wall to 1.2 mm locally, which is what makes the plug seat: a full
    3 mm of wall would cost a third of the plug's 9.5 mm barrel. The plug engages
    **7.8 mm**. The recess takes a plug body up to Ø11 mm.
  - *(The numbers this bullet carried until 2026-10-09 — y −116.56, 6.9 mm — described the
    pre-§A4 design, whose J1 datum was the jack's body centre and 1.25 mm off its axis.)*
  - The 3.5 mm hole is Ø6.6 for the jack's 6.0 mm nose. The nose ends 1.2 mm inside
    the outer face, so it is protected rather than proud.
- **Output wall (+Y):** blank. Nothing exits that end any more.
- **ESP32 board:** three Ø6 standoffs, tops at z = 0, M2 self-tappers into 1.7 mm
  pilots — unchanged from rev C.
- **Hat:** two Ø7 standoffs rising from the floor to z = 14.12 (the hat's underside),
  M3 self-tappers into 2.5 mm pilots, each with a conical foot so a 24 mm post is
  not a cantilever. They sit at (123.0, −118.0) and (123.5, −147.0) — the only X
  that clears the ESP32's right edge below **and** the hat's parts column above.
  Those two, plus twenty socket pins on the left and two jack noses captured in the
  wall on the right, is what holds the hat.
- **Lid:** 4 × M3 × 12 coarse self-tapping into Ø9 corner bosses (2.5 mm pilots,
  open-bottomed). Registration lips on all four sides. **Four LED sight holes**
  fitted with 3 mm light pipes, and the label `aF4 PoE / Feed Trigger` engraved 0.8 mm
  into the outer face — both detailed in their own section below.
- **Wall-mount tabs:** one per long side, mid-length, flush with the case bottom,
  4.5 mm hole for #8 / M4.

## Lid LED sight holes and light pipes

Four Ø3.5 bores from the lid underside, each stepping down to a **Ø2.6 aperture**
through the last 0.9 mm of the outer face. A 3 mm clear acrylic rod drops in from
the inside, seats on that step — so it cannot migrate down onto the LED — and is
held and sealed with a bead of clear epoxy at the inner face. That also **seals**
four holes that were previously open to a sump room.

| Hole | x, y | Over | Rod |
|---|---|---|---|
| hat D3 | 139.50, −139.00 | rail live, green | 10.1 mm |
| hat D5 | 128.20, −150.80 | feed pulsing, yellow | 10.1 mm |
| PWR1 | 91.567, −171.069 | Olimex 3V3 rail, red | 24.2 mm |
| LNK1 | 91.567, −165.354 | Olimex ethernet link, green | 24.2 mm |

Rods seat at z = 27.10 and stop 0.6 mm short of each LED. **They must never touch
the LED.**

**Why pipes and not plain holes.** The hat's LEDs sit on `HAT_TOP`, 8.5 mm under
the lid, so a plain Ø3.5 hole gave an 11.6° viewing half-angle and worked fine.
The Olimex LEDs are **21.2 mm** down and the same hole gives **4.7°** — visible
only dead-on. Widening does not rescue it (Ø4.5 only reaches 6.1°). The air gap
is the limiter, not the aperture.

**Where the Olimex LED positions came from.** `reference/vendor/ESP32-PoE-ISO_Rev_N.step` is
authored in this same frame, so its component placements are enclosure
coordinates directly — no mapping, and the Rev N Eagle files were not needed.
All four of its LEDs sit in one column at x = 91.567 on a 5.715 mm pitch:
CHRG1 −176.784, PWR1 −171.069, LNK1 −165.354, ACT1 −159.639.

**Two of them deliberately have no hole.**

- **ACT1** sits **0.361 mm inside the hat footprint** (`HAT_Y0` = −160.0) and is
  blindfolded by 1.6 mm of opaque FR4. Nothing in the lid can see it, and no
  amount of hole moving fixes it. The `light pipes intersect hat PCB` solid test
  in `hardware/enclosure/af4_enclosure_ocp.py` is what enforces this — it will fail the build if a
  future hole is placed over anything the hat covers.
- **CHRG1** is the LiPo charge LED and there is no battery in this build. U3
  (SOT-23-5) is also only 2.9 mm away, which a 3 mm pipe would foul.

**Engraved label.** `aF4 PoE` / `Feed Trigger`, DejaVu Sans Bold at **6.5 mm**,
0.8 mm deep, block centred at (117.0, −108.0). **Upright with the box held portrait —
RJ45 end away from you, jacks on the left** (`LID_LABEL_ROT = 180`: reading along −X, top
of the text toward the RJ45 end). Until 2026-09-16 it read along +Y, upright only with the
box landscape and the cable end on the left; changed to match Kenny's mockup. The block is
45.4 × 14.6 mm across the lid, x 94.3–139.7, y −115.3 to −100.7: 9.8 mm to the nearest lid
edge, 11.6 mm to a boss counterbore, 22.0 mm to a sight hole — all asserted by the script.
`verify_enclosure.py` rasterises the engraving out of the exported lid and checks it matches
this orientation and not one of the other seven. 8 mm text was tried in the old landscape
layout and did not fit. The lid exports top-face-down, so the recess lands on the bed and comes out
crisp. Glyph outlines come from `matplotlib`'s TextPath, the same idiom as the
Temp Junction Box scripts, so the build now needs `matplotlib` installed.

## The vertical stack

This is the dimension that governs everything, so it is worth stating plainly:

```
  z = -11.90   case floor, outside
  z =  -9.50   case floor, inside
  z =   0.00   top of the three ESP32 standoffs = ESP32 bottom face
  z =   1.58   ESP32 top face
  z =   4.12   top of the male header plastic on EXT1/EXT2
  z =   5.62   socket bottoms, floating 1.5 mm above the plastic
  z =   9.96   male pin tips  (about 4.3 mm into the sockets)
  z =  11.20   top of UEXT1 box header           measured
  z =  11.50   top of DCDC1 power module          measured
  z =  13.40   top of the cap beside DCDC1        measured  (the tallest thing under the hat)
  z =  14.12   hat underside  (socket body 8.5 + 1.5 lift above the header plastic)
  z =  15.72   hat top face
  z =  18.22   3.5 mm jack axis
  z =  19.32   barrel jack axis
  z =  22.92   barrel jack crown  -> 2.08 mm clear of the lid
  z =  25.00   lid underside
```

**Until 2026-09-16 this table put the UEXT box header at 5.98 as the tallest part.** It is
11.20, and the cap beside DCDC1 is 13.40 — 0.78 mm into the hat as it was then designed. The
three measured heights now live in `TALL_PARTS` in the script. Master reference §6.3.

If you substitute a different 1 × 10 socket, its **body height plus `HAT_LIFT` is what
moves the whole hat** — change `HAT_Z` in `hardware/enclosure/af4_enclosure_ocp.py` and re-run;
the script will tell you if anything now collides.

## Print settings (PETG, P1S)

- Case upright (as exported), lid as exported (top face down). **No supports.**
  Both jack holes have truncated-teardrop roofs, and the RJ45 opening bridges
  16.9 mm at z 16.5 — fine in PETG, proven on the rev C prints.
- 3 walls / 4 top-bottom layers, 15–25 % infill, 0.2 mm layers.
- The two hat standoffs are the tallest unsupported features. They print fine
  upright with their conical feet, but do not drop infill below 15 %.
- If self-tapping feels tight in PETG, run the screws in slowly or pre-thread.

## Hardware

| Item | Qty | Spec |
|---|---|---|
| Lid screws | 4 | M3 × 12 coarse self-tapping (or plastite) |
| ESP32 board screws | 3 | M2 × 6–8 self-tapping |
| Hat screws | 2 | M3 × 8–10 self-tapping |
| Wall-mount screws | 2 | #8 or M4, into the tabs |

⚠️ **For a rev E board this stopped being true on 2026-09-18** (a rev F board is back to
"no wiring at all"). Rev E's J1 came back rotated 180°,
so on those boards the 12 V input is a **DALQUIS DC-099 panel-mount jack** in the +X wall at
(y −172.50, z +6.00), wired back to J1's pad tails on the hat's underside, with a
cable tie post on the floor at (143.00, −161.50). Its barrel carries a **flat**,
so the wall hole is a **D, flat up** — Ø11.90 bored with the wall put back 4.95 mm
above the axis, leaving a 1.00 mm key. Flat up also makes the roof a flat bridge,
so this is the one wall hole that needs no teardrop crown. The old J1 penetration is gone and the wall is solid there. What still holds:
the RJ45 and the 3.5 mm trigger jack pass through walls and are soldered to a
board. → §A4, and items 28 and 29.

## Assembly order

1. Print the case for your board revision (the 09-17 lid fits both). **Rev F:** test-fit a
   5.5 mm barrel plug in its hole and skip to the 3.5 mm plug. **Rev E:** fit the DC-099 **flat up** into
   its D-hole and **tighten the 14 mm nut now, while the box is empty**, and
   test-fit a 3.5 mm plug into the trigger hole — a light chase with a round file
   is normal. ⚠️ The +X wall has **no round barrel hole** any more; if the print
   has one it is the retired 09-17 case (§A4).
2. Fit the ESP32-POE-ISO onto its three standoffs, RJ45 into the wall opening,
   3 × M2. **This has to happen first** — the hat covers two of its screws.
3. Solder two 1 × 10 male headers into EXT1/EXT2, pins up, if not already done.
4. Drop the hat on: sockets onto the headers, the 3.5 mm nose into its wall
   hole, until the hat **rests on its two standoffs** — the sockets stop 1.5 mm short of
   the header plastic by design. Then 2 × M3. **Never press the hat fully home on the
   headers outside the case:** without the standoffs it would bottom on the plastic and
   land on the cap beside DCDC1.
5. Lid on, 4 × M3 × 12.

## The fitment dummy (2026-08-31)

`hardware/enclosure/aF4-trigger-hat-dummy.stl` is a printable stand-in for the rev E hat, so the
enclosure can be proven before the real board comes back from PCBWay. Generated
by `hardware/enclosure/af4_hat_dummy_ocp.py`, which — like the enclosure script — asserts its own
fit before it exports, and does it against the exported case and lid solids
rather than against a bounding box:

```
  board outline 57.0 x 50.0 x 1.6, both M3 holes at 3.30 (real board is 3.20)
  J1 PJ-079BH body 11.5 x 10.1 x 7.2, bored 6.0 x 9.5 INBOARD (corrected §A4)
  J2 SJ1-3523N body 11.0 x 12.0 x 5.0, 9.0 mm shoulder, 6.0 mm nose to x=147.95
  U1, D3 and D5 bumps under the two lid sight holes
  two detachable 8.5 mm socket bars (J3/J4) that peg into the underside
```

Checks, all passing: zero intersection with the case solid and with the lid
solid; an M3 shank passes both mounting holes; **J1 is walled off, its bore
opening inboard where no plug can reach it** (this line read "a 5.5 mm plug pushed
through the wall bore reaches the J1 bore" until 2026-09-18, and that check was
hollow — see the table in §A4); and each socket bar clears the tallest ESP32
feature under it by 1.17 mm, taken from the vertices of
`reference/vendor/ESP32-PoE-ISO_Rev_N.stl` rather than assumed.

Bodies come from the **F.Fab outlines actually placed in the .kicad_pcb**,
transformed into the board frame — not from the datasheets a second time. One
discrepancy surfaced doing that: F.Fab puts the J2 nose tip at x = 147.95, while
`hardware/enclosure/af4_enclosure_ocp.py` carries `J2_NOSE_X = 148.45`. The enclosure constant is
the conservative one (recess 1.20 vs 1.70 mm inside the outer face), so nothing
needs changing — but they should not be allowed to drift further apart.

**What the dummy cannot prove.** The J2 barrel axis at hat top + 2.50 is an
assumed number in `hardware/enclosure/af4_enclosure_ocp.py`, and the dummy is built from the same
assumption, so it cannot catch an error in it. The Ø6.6 wall hole leaves only
0.3 mm per side around a Ø6.0 nose, so a 0.5 mm error in that axis height is an
interference. **Measure the real jack's barrel axis above its seating plane when
the parts arrive.** The same applies, less tightly, to the barrel jack: Ø7.4
hole, axis assumed at hat top + 3.60.

Print: as exported, no supports, 0.2 mm layers, 3 walls, 15 % infill. **Use a
brim** — the board is a thin 57 x 50 plate and the two socket bars are thin
standing walls. Plate is 58.8 x 87.4 x 10.1 mm. The socket bars are optional;
print them only if the ESP32 is going in the case for the same test, and press
their 1.6 mm pegs into the four holes on the board's underside.
