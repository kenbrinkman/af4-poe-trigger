# STATUS — aF4 PoE Trigger

**Rewritten 2026-12-06.** The only live-status document in this project. Rewrite it;
never append to it. If it passes ~120 lines, something in it belongs in `aF4-MASTER-REFERENCE.md`.

## Phase

**🟢 LIVE and feeding.** The installed unit — a **rev E** board with the panel-jack repair — has
run since 2026-09-18 and Kenny reports it has worked perfectly. Read from Home Assistant
2026-12-06 12:33: schedule on, four feeds a day (11:30, 14:55, 18:00, 21:00), lockout off, the
11:30 feed confirmed and counted, next 14:55.

**🟡 A firmware change is in the repo and not on the board.** `firmware/af4-feeder.yaml` gained
`preferences: flash_write_interval: 100ms` and `safe_mode:` on 2026-12-06. It validates and
compiles locally on ESPHome 2026.11.1. Until Kenny pastes it into the Device Builder and installs
it, the board runs the old config and the boot-safety gap in §17.1 is open. → §17

**🟡 Rev F exists in the repo and has never been built.** It is the board a stranger can order:
J1 facing outward, J3/J4 on the back face in the fab data, the silkscreen corrected, and a case
with the J1 hole to match. Verified against KiCad 9 DRC and the manufacturer's 3D models —
**not against a fabricated board.** → §15

| | |
|---|---|
| Installed board | **Rev E**, commissioned 6.1–6.8 (§12), case closed and wall-mounted (§14). J1 dead, 12 V on the DC-099 panel jack (§A4) |
| ESP32 / firmware | Online, read 2026-12-06. ESPHome **2026.11.2**, build `2026-12-02 11:44:55`, config hash `0xe88f04a0`. The builds between 2026-10-12 and this one were not recorded here. **Does not yet carry the §17 change** |
| HA | Schedule **on**. `input_number.reef_af4_feeds_per_day` = **4** (it was 2 at go-live). Slots 11:30, 14:55, 18:00, 21:00 |
| **Rev F board** | `pcb/af4-trigger-hat.kicad_pcb`, `pcb/af4-trigger-hat-rev-F-GERBERS.zip`, BOM and centroid `.xlsx`. DRC 0 errors / 0 unconnected; `check_jacks.py` passes — and fails on rev E, as it must |
| **Rev F case** | `hardware/enclosure/aF4-trigger-case-revF.stl`. All script checks and `verify_enclosure.py` pass. **Unprinted.** Lid is the existing lid |
| Rev E record | Frozen: `pcb/af4-trigger-hat-rev-E-*.zip`, `pcb/af4-trigger-hat-backups/af4-trigger-hat-rev-E-as-fabricated.kicad_pcb`, `hardware/enclosure/aF4-trigger-case.stl` |

**Nothing is on order and nothing is waiting.** Rev F is ready to order whenever anyone wants a
board; ordering it is the only test it has not had.

## What you may trust

- **The installed unit, and every number in §12.** The hardware is untouched. It has fed four
  times a day on firmware up to ESPHome 2026.11.2.
- **That the repo YAML before the §17 change is what the board runs**, to the extent of one copy:
  the `af4-feeder.yaml` Kenny supplied on 2026-12-06 was byte-identical to the repo's. → §17.3
- **That the installed case is untouched by the rev F work.** The enclosure script in
  `AF4_BOARD_REV=E` mode reproduces both committed STLs byte for byte. → §15.1
- **That rev F differs from the fabricated board only where intended** — J1, the `+12V_RAW`
  track, the J3/J4 layer, three strings — by a pad-by-pad `pcbnew` diff. The one unasked-for
  difference is KiCad 9's slightly larger C2 pads. → §15.1
- **That rev F's jacks face outward**, to the extent CUI's STEP models are right: a plug solid
  goes into each from outside the board edge with zero interference, and the same test fails on
  the rev E board file. Both jacks' wall-hole datums now come from those models. → §15.2
- **That item 24's cause is fixed in rev F** — the socket face is in the copper layer, the
  centroid, the fab note and the silkscreen.
- **The board scripts run on the Mac under KiCad 9.** `gen_pcb.py` → `post.py` →
  `check_jacks.py` → `make_package.py`. → §15.3

## What you may not trust

- ⚠️ **That rev F works.** No board has been made. Rev E passed everything it was checked
  against too. The first order must have its assembly-sample photographs checked for the two
  known faults before approval. → §15.4
- ⚠️ **That the rev F case fits a real plug.** The J1 hole and its U-recess are unprinted; the
  recess assumes a plug body ≤ Ø11 mm.
- ⚠️ **That the aF4's internal schedule resumes when the link cable comes out.** Still
  unverified. → item 31
- ⚠️ **That the boot-recovery lockout covers a power loss in the first minute of a feed.** It
  does not on the installed firmware: the flag reaches flash up to 60 s late. Fixed in the repo,
  not flashed. → §17.1
- ⚠️ **That the §17 firmware behaves on the board.** Compiled, never run. The first install
  should be made outside a feed window, and the first feed after it read from Home Assistant.
- ⚠️ **That the old credentials in git history are dead.** The record says all three were
  rotated (item 16); it was not re-tested on 2026-12-06.
- ⚠️ **2026-10-03 shows one counted feed**, between days of two and days of three. Not examined:
  the schedule was being changed that week (2/day → 3 → 4), so it may be a setting and not a
  miss. Check the watchdog's 23:45 log for that day before calling it either.
- **Only the build board is proven.** The other four rev E boards are uninspected (item 26).
- **The 0.72 mm cap clearance is still calculated**, not measured. Four `PJ_*` values remain
  uncalipered and gate nothing.
- **The §4.4 clearance and creepage sweeps were not re-run on rev F**; the copper they measured
  is unchanged in the diff.

## Standing corrections — settled, do not re-raise

- 🚫 **The installed unit is rev E and stays rev E.** J1: leave it fitted and dead, plug nothing
  into it, raise nothing with PCBWay. Never route the 12 V leads across the hat's right-hand
  edge. Rev F changes none of this. → §A4 · §15.5
- 🚫 **Once rev F fab data is sent anywhere, the letter F is spent.** A later fix is rev G.
- 🚫 **A check whose result is fixed by its own inputs is not a check** (§A4) — and **agreement at
  the endpoints is not agreement in the representation**: look at the render (§15.2).
- 🚫 **Do not tighten the commissioning bands.** → §8.1 · §12.6
- 🚫 **A reef sensor reading zero is suspect, not expected.** → §12.3
- 🚫 **Never compute the Ethernet MAC for a DHCP reservation — read it from the lease** (§11.1).
  **On a board swap take HA's "Migrate configuration to new device"** (§11.2). **An OTA password
  must be punctuation-free** (§11.4).
- 🚫 **Never mount the ESP32 bottom side up**, and **never press the hat fully home on the headers
  outside the case** (§6.3). 🚫 **Item 17 does not exist and never did** (§7.1).
- 🚫 **Wiping an ESP32 is `erase-flash`, verified by read-back**; `read-mac` resets the board it
  is pointed at. → §13.1
- ⚠️ **Item numbers are `aF4-MASTER-REFERENCE.md` §8 numbers** — the only numbering.

## Open items — by consequence

| # | Item | Blocks |
|---|---|---|
| 32 | **Install the §17 firmware.** Paste `firmware/af4-feeder.yaml` into the Device Builder, install outside a feed window, then read the version sensor, the lockout and the next feed | The boot-safety gap stays open until then |
| 33 | **Choose a licence.** The repo has none, so nobody may legally build from it. Kenny's decision | Reuse by anyone else |
| 34 | **Personal data in the public history**: commit author addresses, a name inside the quoted-BOM `.xls`, and the old network details. Removing them means rewriting history and a force push. Kenny's decision | No |
| — | **Fabricate rev F**, if and when a board is wanted. It is the only thing that proves §15 | Nothing — the installed unit does not need it |
| 31 | **Confirm the feeder's internal schedule resumes once the link cable is pulled.** Bites the next time the board is out of service for more than a day | No |
| 26 | **Inspect the other four rev E hats** — J3/J4 joints ungraded, D3/D5 untested | No |
| 20 | **No dispense confirmation.** A power-monitoring plug on the 12 V supply is the only fix short of opening the unit | No — the last unmonitored failure direction |
| 14 | LED viewing-angle conflict → §2.6 | No — cosmetic |
| 18 | R5 to 0.25 W — not taken into rev F, to keep the proven BOM | No |
| — | Bench leftovers: A4's V_loaded half, A5 under power, B1/B2, B3 | No |

**Closed 2026-10-09, in rev F:** items **24** (socket face in the fab data), **22** (J2 exclude
flags) and **19** (silkscreen, for boards not yet made). → §15
**Out of scope**, decided 2026-09-01: eWeLink → Home Assistant integration.

## Last session — 2026-12-06

An audit of the firmware, this repo and the Home Assistant side. Two firmware gaps were found
and fixed in the YAML (§17.1, §17.2); nothing was flashed. The repo lost its network details and
two KiCad per-user files, and this file was brought up to date after eight weeks. Home Assistant
gained a schedule-change stamp so the 23:45 backstop no longer false-alarms when a feed is added
mid-day (§17.4); §14.1's "do not fix the backstop" is answered there.
