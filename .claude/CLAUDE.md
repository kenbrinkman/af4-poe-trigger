# aF4 PoE Trigger — session priming

**Durable facts only.** If a statement would stop being true next month, it belongs in
`STATUS.md`, not here.

## 0. How to read this project

Read **this file**, then **`STATUS.md`**. That is the whole default read path — about
6,000 tokens, and it is enough to answer most questions or to know where to look.

🚫 **Do not read the folder.** 🚫 **Do not read `aF4-MASTER-REFERENCE.md` whole** — it is
~95 KB and reading it costs ~24,000 tokens. Use its section index, then `grep -n` the
heading, then `sed -n` the line range:

```
grep -n "^### 2.4" aF4-MASTER-REFERENCE.md      → 402
sed -n '402,444p' aF4-MASTER-REFERENCE.md
```

🚫 **Do not read anything in `archive/`** on entry. `grep -rn` it only, and only to check
whether something was ever written down. See `archive/README.md`.

## 1. What this is

The [inD aquatics aF4](https://www.indaquatics.com/products/af4) is a refrigerated
frozen-food aquarium feeder. Its OEM WiFi accessory ("inD connect") taps the feeder's 12 V
supply and switches a voltage onto its 3.5 mm 0-10 V trigger port. This project replaces
that dongle with an Olimex ESP32-POE-ISO running ESPHome, scheduled from Home Assistant:

```
GPIO32 → 220 Ω → AQY212GS PhotoMOS → ~10.4 V (LM1117-ADJ off the feeder's own 12 V) → trigger jack
```

Safety guardrails — 20 s pulse, 5 min lockout, restore-off, flash-persisted boot lockout —
live **on the device**, in the ESPHome config. Home Assistant is a scheduler and nothing
more.

The trigger circuit is a 57 × 50 mm PCB "hat" that plugs onto the ESP32's EXT1/EXT2 headers
and carries both panel connectors, assembled turn-key by PCBWay. **Two revisions matter, and
they must not be confused:**

- **Rev E is the installed unit** — five boards fabricated 2026-09, one commissioned and live.
  J1 is dead and 12 V comes in on a panel jack (lesson 15). Its fab data is frozen in
  `pcb/af4-trigger-hat-rev-E-*.zip`.
- **Rev F is the design in the repo** — what `pcb/gen_pcb.py` generates and what anyone ordering
  a board gets: J1 facing outward, J3/J4 on the back face in the fab data. **Never fabricated.**
  → §15

The rev C hand-wired protoboard is retired and must not be built from.

## 2. Sources of truth

| Thing | Source of truth | Not the source |
|---|---|---|
| The board (rev F) | `pcb/gen_pcb.py` — edit the script, then `pcb/post.py`, `pcb/check_jacks.py`, `pcb/make_package.py`, in that order (§15.3) | `pcb/af4-trigger-hat.kicad_pcb` (generated) |
| The enclosure | `hardware/enclosure/af4_enclosure_ocp.py`, with built-in interference assertions. `AF4_BOARD_REV=E` for the installed case, default F | the `.step` / `.stl` exports |
| The firmware | `firmware/af4-feeder.yaml` | the ESPHome Device Builder copy (see §4.3) |
| The deep record | `aF4-MASTER-REFERENCE.md`, grepped by `§N.N` | any review document |
| Current state | `STATUS.md` — the only live-status doc | everything else |

**Paths in every document are relative to the project root**, whatever folder the document
itself is in.

## 3. Where things live

```
README.md                     folder map, human entry point
STATUS.md                     the only live-status doc — rewritten, never appended
aF4-MASTER-REFERENCE.md       the record; §N.N numbered, grepped, never read whole
.claude/CLAUDE.md             this file
.claude/settings.json         Claude Code settings: no attribution, secrets unreadable, push allowed, force asks, hooks
docs/                         subsystem references + git-rules.md
tools/                        section_index.py — keeps the reference's section index honest
firmware/                     af4-feeder.yaml (source of truth) + secrets.yaml (gitignored)
hardware/enclosure/           OCP sources and their STEP/STL exports
pcb/                          KiCad project, generators, PCBWay package and order record
reference/diagrams/           wiring and system SVGs
reference/vendor/             vendor CAD and PDFs — gitignored, not redistributed
archive/                      🚫 not in the read path
```

## 4. The expensive lessons

Every one of these has actually cost time here.

1. **The trigger pin is GPIO32, not GPIO13.** The Olimex board has a factory 2.2 kΩ pull-up
   on GPIO13 that can partially turn the PhotoMOS on during boot. The audit proved the move
   mandatory, not precautionary: AQY212 guaranteed-off current is 0.3 mA against 0.72–0.85 mA
   of boot leakage. → §2.4
2. **Connecting the link port overrides the aF4's internal 24 h schedule.** An offline ESP32
   therefore means *no feeding at all*, not "falls back to the feeder's own timer". This was
   assumed the other way round for a long time. → §1.4
3. **The ESPHome Device Builder copy of the YAML is a separate copy, hand-synced.**
   Divergence has bitten this project twice. The Device Builder also has its **own** secrets
   store — a third copy that no diff of the YAML will ever catch. The one case where
   the deployed copy was *ahead*: the ethernet clock key must be the nested block, never the
   legacy `clk_mode: GPIO17_OUT`. Getting ethernet wrong on a PoE-only board with no `wifi:`
   fallback means the device never comes back and recovery is USB with the case open.
4. **Design to ≥ 9 V held ≥ 15 s.** inD's own documentation publishes 6 s, 10 s and 15 s in
   three different guides. The 20 s pulse clears the longest. Never design to the 6 s figure
   because one doc says so. → §1.3
5. **Do not feed the port raw 12 V.** Measured OEM dongle output is 10.37 V open-circuit; the
   board regulates to ~10.4 V. The ≥ 9 V threshold is a *window*, not a setpoint.
6. **Once fab data leaves the building, the revision letter is spent** — whether or not copper
   was etched. That is why rev E exists. Renaming just the zip is the worst option: the
   revision string is baked into the silkscreen and the KiCad title block.
7. **A boot-recovery lockout is verified by state, not by log.** The relevant log line is
   invisible by design. Check the lockout entity and the device uptime before calling a test
   failed.
8. **Verify an open item against reality before acting on it.** Item 17 was opened as the last
   safety gap and closed the same day: the work had existed in Home Assistant since 08-27 and
   had simply never been written back. Item 11 sat "open" for a day after the firmware was
   already flashed. **A ledger built by reading the repo invents open items as readily as it
   misses closed ones.** Check for the *function*, not the name. → §7.1
9. **Before calling a zero a fault, verify the system is supposed to be non-zero.** A 31-day run
   of 0 W on the return pump was once written up as a go-live blocker; the reef simply was not
   plumbed yet. ⚠️ **It is plumbed and running as of 2026-09-18** — return pump 142 W — so the
   rule now bites the other way: **a reef sensor reading zero is suspect, not expected.** → §12.3
10. **A fixed-output permanent install gets an IC and fixed resistors, never a trimpot module.**
    Three MP1584EN buck modules failed in sequence in rev C before this was accepted.
11. **Answer the question you were asked *and* the next most likely one, in the same reply.**
    PCBWay recalculates lead time from the end of each engineer question, so every EQ restarts
    the fab clock. Four pre-emptive lines in the 2026-09-02 reply prevented a second EQ.
12. **Docs convention:** the topic docs in `docs/` are *living* — they describe the current
    board. When bumping a revision, change a mention **only where leaving it would misstate the
    current design**; leave historical and comparative statements alone. The enclosure keeps its
    own rev D identity on purpose.
13. **A clearance check is only as good as the number it checks against.** The enclosure
    script tested the hat against a hand-typed 4.40 mm UEXT height for three weeks; the real
    part is ~9.6 mm and an Olimex capacitor beside DCDC1 sat 0.78 mm *into* the hat. Caught by
    Kenny dry-fitting headers, not by any check. **Check against the part or its own model,
    never a transcribed dimension.** → §6.3
14. **A check whose result is fixed by its own inputs is not a check.** Rev E's J1 barrel jack
    came back rotated 180° — bore facing into the middle of the hat — past three checks that
    looked like they covered it. One did arithmetic on a hand-typed coordinate for the wrong
    face; one evaluated `9.5 >= 9.5`; one intersected the plug with the case but never with the
    jack. **Before trusting a check, ask what state of the world would make it fail.** If there
    is none, it is a comment. → §A4
15. **On the rev E boards — the installed unit and its four spares — the 12 V input is a
    panel-mount jack, not J1.** J1 stays fitted and dead on all five and the feed is tapped from
    its pad tails on the hat's underside. Do not remove it, do not plug into it, and do not raise
    it with PCBWay — the error was ours. Rev F corrects it for boards not yet made; it changes
    nothing about these five. → §A4 · §15.5
16. **Agreement at the endpoints is not agreement in the representation.** Rev F's back-side
    sockets passed a pad-position comparison against pcbnew while their stored orientation was
    180° out — every pad was in the right hole. The 3D render caught it. **Look at the render
    before trusting a placement check**, and compare the thing a machine will read. → §15.2

## 5. What is not in this folder

- **The Home Assistant configuration.** Automations, helpers, counters and the dashboard live
  in the HA instance. The pieces that matter: `automation.reef_tank_af4_scheduled_feed`,
  `automation.reef_tank_feeder_health_watchdog`, `counter.reef_af4_feeds_today`, and
  `input_boolean.reef_af4_schedule_enabled` — the go-live switch. **Six feed slots**, `input_datetime.reef_af4_feed_time_1`…`_6`, gated by `input_number.reef_af4_feeds_per_day` — slot N only fires while the count is ≥ N, so raising or lowering it on the Feeding tab adds or removes feeds with no config change. Read as **4** on 2026-10-09 (2 at go-live) — check HA, not this line. Count and times live only in HA, deliberately. → §5.7
- **The ESPHome Device Builder copy of the YAML**, and its own secrets store. See §4.3 above.
- **The PCBWay order page** — the only reliable signal for fabrication progress. PCBWay does
  not reliably announce an engineer question *or* its closure by email; the EQ counter
  returning to 0 is the signal.
- **Network placement.** The board sits on PoE in the reef sump area with a DHCP reservation
  against its Ethernet MAC. The address and MAC are kept out of this public repo; they are in
  the private reef project (`systems/feeding.md` there).

## 6. Working rules

- **Git:** read `docs/git-rules.md` before any git work. The short version: commit directly —
  no delete grant is needed under Claude Code. The session pushes too: `git remote -v`
  first, `git push` or `git push origin main` only, output reported word for word; force and
  delete pushes stay on the ask list. Never write a `commit-*.sh`. Never put assistant attribution in a commit message
  (`.claude/settings.json` turns it off; a `commit-msg` hook is the backstop).
- **Finishing work:** **rewrite `STATUS.md`, do not append to it.** The durable record goes to
  `aF4-MASTER-REFERENCE.md` as a new numbered section. Do not renumber existing sections. The
  section index is regenerated by `tools/section_index.py`, which a Stop hook runs every turn;
  a pre-commit hook blocks `git commit` while it is stale (`docs/git-rules.md` §6).
- **Never renumber `§N.N`.** Docs, commits and conversations cite them. Add; do not renumber.
- **Tools run here, so verify rather than trust the record** (§9.2): enclosure scripts in
  `~/.venvs/cad`, `pcbnew` via KiCad 9's bundled Python, `esphome config` locally (stdout to
  `/dev/null` — it may print secrets), and live Home Assistant state through its MCP server.
  **Read-only against Home Assistant unless Kenny asks** — `input_boolean.reef_af4_schedule_enabled`
  is the go-live switch, and a scheduled-feed automation drives real hardware.

## 7. Routing table — where to look, without loading the world

| Question | Go to |
|---|---|
| What is left to do, and what can I trust | `STATUS.md` |
| Flash / deploy the firmware | `docs/aF4-assembly-guide.md` §4 · §5 |
| The safety architecture, lockouts, timing | §5.1 · §5.2 |
| Home Assistant automations, as they actually are | §5.7 |
| Why GPIO32 | §2.4 |
| Regulator maths, the 10.4 V rail, load budget | §2.1 · §2.2 |
| Trigger port spec and measured facts | §1.2 · §1.3 · `docs/aF4-reference.md` |
| Wiring | `reference/diagrams/` · §2 · §2.5 |
| Bill of materials, sourcing traps | §3 · §3.1 · `docs/aF4-esp32-trigger-BOM.md` |
| Board geometry, isolation, DRC | §4.1 · §4.2 · §4.3 |
| Order a board; rev E vs rev F; what rev F has not proven | §15 · `docs/aF4-pcb-notes.md` |
| Commissioning checks 6.1–6.8 | §8.1 for the gate · **§12.2 for the measured results** |
| Enclosure, the vertical stack | §6.1 · §6.3 · `docs/aF4-enclosure-notes.md` (rev F case: §15.1) |
| Regenerate or verify the enclosure meshes | §6.3 · `docs/aF4-enclosure-notes.md` Files. Both run in `~/.venvs/cad` (§9.2) |
| Validate the firmware YAML locally | §9.2 — `esphome config`, stdout to `/dev/null`. Says nothing about the Device Builder copy |
| Check HA automations / helpers against reality | §5.7, then the Home Assistant MCP tools — read-only |
| The PCBWay order, the engineer question | `pcb/pcbway-order-YB1800644.md` |
| Bench tests, what is measured vs asserted | `docs/aF4-meter-test-battery.md` · §10.2 |
| What the audit did and did not confirm | §10 · §10.1 |
| Build blockers, and how U1 was fixed | §A1 · §A1.1 · §A1.2 |
| "Was this always true?" / "did we get this wrong once?" | §7 · §7.1, then `grep -rn archive/` |
| Toolchain: what is installed, where, what runs (`pcbnew`, `kicad-cli`, OCP, ESPHome) | §9.2, then §9.1 for history. Board scripts need KiCad 9 (§15.4) |

Unqualified `§N.N` always means a section of `aF4-MASTER-REFERENCE.md`.
