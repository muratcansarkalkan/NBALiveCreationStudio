# NBA Live Creation Studio — Comprehensive Technical Handoff

**Prepared:** 2026-12-23  
**Project:** NBA Live Creation Studio / 2K13–14 → NBA Live 2005/06 roster conversion  
**Primary current implementation:** PyQt6 `0.1.15-alpha` (`0.1.15a1`)  
**Purpose:** allow another AI assistant or developer to resume Creation Studio development without this conversation or its transient working environment.

---

## 0. Read this first

This document intentionally separates evidence levels.

- **CONFIRMED — user/game test:** behavior was directly verified by the project owner in NBA Live, on Windows, or against a real roster/archive.
- **CONFIRMED — executable:** behavior/address was checked against the specified PC executable build.
- **CONFIRMED — file/structure:** layout or behavior was checked against the supplied DBF/BIN/BIG/VIV/FSH/EBO/APT data or current source.
- **IMPLEMENTED:** behavior exists in the current Creation Studio source. Implementation is not automatically proof that the original game behaves identically.
- **INFERRED / PROVISIONAL:** evidence is strong but the exact native semantic name or full lifecycle is not proven.
- **UNRESOLVED:** do not silently turn this into a mapping, formula, enum, or UI label.

Addresses in the executable sections are **virtual addresses (VA)** for one exact binary unless otherwise stated. NBA Live 06/07/08 builds in this research use preferred image base `0x00400000`; use `RVA = VA - 0x00400000` before porting to another rebased image. Never copy an address to another executable build without checking signatures/xrefs.

The current source was reconstructed from the retained **full PyQt6 v0.1.13-alpha release**, then overlaid with the official **v0.1.13→v0.1.14-alpha** and **v0.1.14→v0.1.15-alpha** patch ZIPs. The reconstructed tree identifies itself as:

```text
nba_live_studio.__version__ = 0.1.15-alpha
pyproject.toml version      = 0.1.15a1
```

`python -m compileall nba_live_studio tests` succeeds in the handoff environment. The full pytest suite could **not** be executed here because PyQt6 is not installed in this container; collection stops with `ModuleNotFoundError: PyQt6`. Do not report that as an application regression. Historical release verification is preserved later in this document and in `tests/verification.json`.

---

# 1. Current product state

## 1.1 What Creation Studio is

Creation Studio is an open-source Python/PyQt6 roster and asset editor for the PC versions of:

- NBA Live 2005
- NBA Live 06
- NBA Live 07 (v1 support)
- NBA Live 08 (v1 support)

It edits DBF roster folders directly or via Save As, supports game-aware field controls and validation, previews EA frontend assets, manages rosters/lineups, and integrates an NBA 2K14 → Live 2005/06 converter. The application does **not** require the game executable for ordinary DBF editing. A game installation is optional and is used for asset previews/localization/override installation.

The current implementation is **PyQt6**, not WinForms and not the earlier C++/Qt proof-of-concept branch. Preserve the open-source Python direction.

## 1.2 Current support matrix

| Capability | 2005 | 06 | 07 v1 | 08 v1 |
|---|---|---|---|---|
| Players / appearance / teams / coaches / teamgear / raw DBFs | Yes | Yes | Yes | Yes |
| Create / duplicate / remove / restore / same-game JSON player transfer | Yes | Yes | Yes | Yes |
| Roster Manager / starting five / drag-and-drop | Yes | Yes | Yes | Yes |
| Automatic overall / derived player values | Overall + dunk pack | Overall + range/style/tendencies/dunk pack/FSS | Manual/native formulas unresolved | Manual/native formulas unresolved |
| FSS page | No | Full eligibility/recommendation/selection | Raw status + eight field pairs | Raw status + eight field pairs |
| 08 Hot Spots / go-to / signature shot | — | — | — | Yes |
| Trade tier diagnostics | — | Read-only | Read-only | Read-only |
| Salary diagnostics | — | Read-only | Read-only | Read-only |
| CASHRESIGN diagnostic | — | Read-only | — | — |
| NBA 2K14 converter | Yes | Yes | No | No |
| `BODYTYPE=3` custom-body label/path | Not proven | Yes | Yes | Yes |
| Static frontend asset previews | Yes | Yes | Yes | Yes |
| Create Team Logo | Verified bases for 05 | Verified bases for 06 | Disabled | Disabled |

### Documents/save roots

- 2005: `Documents\NBA LIVE 2005\saves`
- 06: `Documents\NBA LIVE 06\saves`
- 07: `Documents\NBA LIVE 07\saves`
- 08: `Documents\NBA LIVE 08\saves`

Creation Studio supports redirected Windows Documents folders and remembers a separate game installation path for each title.

## 1.3 Version-line milestones relevant to resuming work

### Legacy v0.0.32 milestone

The older Creation Studio branch established much of the field research that remains valid:

- full 06 FSS eligibility/recommendation logic;
- creation of synchronized `players.dbf` + `appearance.dbf` player records;
- safe template-based player creation while resetting stateful fields;
- explicit accessory/dropdown semantics and packed RGB colors;
- shoe/sock/headband/goggle lookup research;
- contract/trade-field naming cleanup;
- derived calculations for 05/06;
- game-aware asset previews.

It is a research milestone, **not** the source tree to continue from.

### PyQt6 v0.1.13-alpha

- NBA Live 08 v1 schema support.
- 14 hot spots, `GTMHOTSPOT` zone mask, `GOTOMOVE`, `SIGSHT1`.
- ordered FIBA and Team adidas lineup handling.
- fresh career-row IDs on transfers and stronger grouped validation.
- 07/08 research documents included in source.

### PyQt6 v0.1.14-alpha

- NBA 2K14 converter integrated as an Other Tool for 2005/06.
- APT 8 preview support and extra logo variants.
- read-only BIN tuning browser.
- 07/08 trade tiers and annual salary estimates.
- additional diagnostics and converter/template files.

### PyQt6 v0.1.15-alpha — current

- APT 5 portrait support.
- Confirmed against supplied `plyrprts~ALIVERS.big` and `plyrprts~BOJACKS.big` on the 128×128 portrait canvas.
- Verified in the editor as loose packages in `nba` and `faces`, and inside a test `fe/plyrprts.viv`.
- No new dependency over 0.1.14.

---

# 2. Current source architecture

The application entry point is `python -m nba_live_studio`.

| File | Primary responsibility |
|---|---|
| `nba_live_studio/ui.py` | MainWindow, table models, player/team/coach/jersey forms, menus, game selection, main orchestration. |
| `roster.py` | Roster aggregate over DBF tables; combines player operations and generic operations. |
| `dbf.py` | Schema-preserving DBF parser/writer; raw-record retention is important. |
| `player_ops.py` | Player create/duplicate/import/remove/restore plans, ID handling, linked appearance/history operations and rollback. |
| `operations.py` | Generic bulk/record operations and review plans. |
| `operation_dialogs.py` | Review/confirmation UI for operations. |
| `roster_manager.py` | Roster/starting-five UI and drag/drop behavior. |
| `field_controls.py` | Game-aware controls: colors, accessories, height, dates, etc. |
| `calculations.py` | 05/06 overall, derived values and FSS calculations used by the editor. |
| `diagnostics.py` | Read-only trade/salary/CASHRESIGN descriptions. |
| `tuning.py` | Decoder/diagnostic algorithms for `tradeval.bin` and `cashdata.bin` across 06/07/08. |
| `tuning_browser.py` | Read-only BIN viewer. Never writes tuning files. |
| `shooting.py` | NBA Live 08 hot spots, go-to-zone mask, go-to move and signature shot editor. |
| `lookups.py` | EA localization parsing and special lookup-name families. |
| `assets.py` | Game asset override resolution, archive access, caching, safe writes/backups. |
| `asset_widgets.py` | Asynchronous preview jobs and preview UI. |
| `ea.py` | RefPack, BIG/VIV, APT/CONST display list, UI EBO, FSH/SHPI decode, RGBA rasterization. |
| `logo_creation.py` | Logo-base selection, exact PNG/texture replacement, package build/install, PSD template generation. |
| `logo_dialog.py` | Logo creation UI. |
| `validation.py` | Read-only structural/foreign-key validation. |
| `nba_live_studio/converter/*` | NBA 2K14 ROS/RED MC reader, rating conversion, team mapping, DBF generation and reports. |
| `fields.json` | Field grouping/metadata used by UI. |
| `calculation_data.json` | Calculation/reference data. |
| `shoe_names_05.json` | 2005 shoe-name mapping support. |
| `tests/*` | Unit/UI/regression coverage and historical verification record. |

### Dependencies

Current README requires:

- Python 3.10+
- PyQt6
- NumPy
- Pillow
- pandas

Use `requirements.txt` / `requirements-tested.txt` from the source package rather than guessing versions.

---

# 3. Approved UI and workflow decisions

These are project-owner preferences and should be treated as requirements unless explicitly changed.

1. **PyQt6 / Python is the current direction.** Do not return to WinForms. External Python tools should eventually be embedded as Python tabs, not ported to C++ without a new request.
2. **Do not switch tabs when editing a player/team/record.** Editing controls must not steal navigation focus.
3. **Form-style keyboard workflow matters.** Repeated dropdown edits (for example shoe selection) must remain keyboard-friendly; changing a value must not force the left navigation selection or jump the scroll position to the top.
4. **Portrait belongs in Player → General**, not as a separate left navigation page.
5. **Creation Studio previews/installs assets; full arbitrary UI art editing belongs in specialized tools.** Do not turn the editor into a general-purpose APT/FSH/EBO authoring suite by accident.
6. **Other Tools** should host external tools such as Headshape Wizard, Jersey Editor, Audio Studio; keep disabled entries until the actual Python tools are supplied/integrated.
7. **Team creation/duplication is intentionally deferred.** Do not implement it just because coach/player/jersey creation exists.
8. **Preserve unknown values and opaque bytes.** Do not normalize custom DBFs into a stock schema.
9. **Validation is diagnostic, not auto-repair.** Missing team/town/school references may be intentional in custom rosters.
10. **Asset installation is immediate** and independent of DBF Save/Discard; keep backups/atomic replacement.
11. **Patch delivery preference:** when delivering incremental source updates, package only changed/new files in patch ZIPs. A full source ZIP is appropriate for a deliberate handoff/release such as this one.
12. For conversions and destructive roster work, prefer a new output folder and explicit review over silent in-place modification.

---

# 4. DBF editing model and safety decisions

## 4.1 Schema preservation

Creation Studio reads each DBF's own field descriptors and fixed record widths. This is essential for 07/08 and custom rosters where types/widths differ from stock assumptions.

Examples from the supplied 08 roster:

- `AUDIONICK` and appearance `AGE` are `C(2)` rather than the numeric form seen in the 07 reference.
- `CITYNAME` / `TEAMNAME` widths differ.
- several career fields are wider.

Therefore:

- never substitute a hard-coded table layout if the DBF header is available;
- preserve blanks distinctly from numeric zero where field type permits;
- preserve opaque raw bytes/fields during same-game transfer;
- keep physical tombstone/record ordering behavior separate from logical active rows.

## 4.2 Soft removal / restoration

Current operations use logical deletion/restore behavior and maintain linked `appearance` rows; other linked/history rows can optionally be restored. Physical DBF tombstones are **not** repacked/recovered. Older soft removals may lack provenance, so optional restoration can encounter rows deleted before the associated player operation.

## 4.3 IDs and atomic operations

- New player IDs are allocated from free IDs while respecting IDs in physical tombstones.
- 08 career rows receive fresh row IDs and are relinked to destination `PLAYERID` during transfer.
- Multi-table player operations are planned/reviewed and use rollback on failure.
- Team roster slot operations reject full-team overflow atomically.
- Same-game JSON transfer preserves unknown fields/raw record data where possible; editable JSON values override the corresponding raw values.

---

# 5. Core player-field research

## 5.1 Ratings and gameplay fields (05/06 research)

Confirmed project semantics:

- `FGPBASE` — field-goal rating.
- `THREEPTBAS` — three-point rating.
- `FTPBASE` — free-throw rating.
- `DNKABILITY` — dunk ability/difficulty.
- `STLABILITY` — steal.
- `BLKABILITY` — block.
- `OREABILITY` / `DREABILITY` — offensive/defensive rebound.
- `BALABILITY` — passing/ballhandling-oriented rating used by native formulas.
- `OFFABILITY` / `DEFABILITY` — offensive/defensive awareness.
- `SPEED`, `QUICK`, `JUMP`, `DRIBBLE`, `DSTRENGTH`, `DHARDY`, `FATIGUE` — corresponding physical/skill ratings.
- `DSHOOTRANG` — shooting range (8–25 ft domain in project research).
- `INSIDESC` — inside scoring.
- `THREEPTATT` — proportion/tendency of attempts that are threes.
- `PRIMACY` — CPU usage / simulation-stat distribution input.

`SCOREAREA` categories observed/researched for 06:

- 2 — guards, mostly perimeter.
- 4 — C/F midrange profile.
- 5 — G/F midrange + three.
- 6 — guard slasher/outside profile.
- 7 — multi-talented wing.
- 9 — post big.
- 10 — long-range big.

Other confirmed labels:

- `FTRITUAL` — free-throw line standback/ritual; 0 default.
- `FACIALCTRL`: 0 laid back, 1 balanced, 2 hyped.
- `AUDIONICK` — nickname audio association when a nickname is used.
- `THREEPTSTY` — three-point shootout animation/style field.
- `DUNKPACK` — **combined dunk and layup package**, not dunk-only.
- `ROOKIEPKG` potential: 0 Excellent, 1 Good, 2 Average, 3 Limited, 4 Very Limited.
- `DESTINY`: 0 best development trajectory through 8 worst.

## 5.2 Identity / appearance fields

- `FACEID` is the Created Player face ID. Original players should use `-1`.
- NBA Live 2005 `ID7` is the cyberface/speech-file ID: first two letters of first name + first five of surname, e.g. `ALHENDE`.
- NBA Live 06 appearance `AGE` is used for created-player appearance age.
- `BODYTYPE=3` is a distinct player-specific custom-body path in 06/07/08. Do not treat it as another generic physique.

## 5.3 Team-assignment fields

- `TEAM` — current team/roster assignment.
- `ORIGTEAM` — original/base NBA team.
- `DFLTTEAM` — Dynasty/default-team state. In stock 06 it equals `ORIGTEAM`, but do **not** alias the fields; exact Dynasty consumer/lifecycle is still not completely mapped.

07 default-database rules add important exceptions:

- `ORIGTEAM=-1` is valid.
- `TEAMCODE=0` ordinary NBA teams use unique roster slots 0–14.
- nonzero special-team classes may reuse slots.
- coach IDs may be shared by a regular team and special team.

---

# 6. NBA Live 06 Freestyle Superstar (FSS)

FSS is an additional animation/action layer triggered by the game’s superstar modifier plus an action; it is not simply a rating badge.

## 6.1 Masks

`VALIDSSTAR` = eligibility bitmask.  
`SUPERSTAR` = active selection bitmask.  
`ISORIGSS` = original EA superstar designation metadata; **do not recalculate it**.

Bit mapping:

| Bit | Ability | Side |
|---:|---|---|
| `0x01` | Playmaker | Offense |
| `0x02` | Outside Scorer | Offense |
| `0x04` | Highflyer | Offense |
| `0x08` | 3 Point Shooter | Offense |
| `0x10` | Outside Stopper | Defense |
| `0x20` | Power | Offense |
| `0x40` | Inside Scorer | Offense |
| `0x80` | Inside Stopper | Defense |

At most one offense category and one defense category should be active. Eligibility may contain multiple categories. The user can intentionally disable FSS even when the player remains eligible; editor logic should preserve that intentional disabled state unless the user explicitly asks to enable/recommend.

## 6.2 Native category order and thresholds

Native evaluator order is not bit order:

| Native index | Ability | Requirements | Position weight C/PF/SF/SG/PG |
|---:|---|---|---|
| 0 | Highflyer | DNKABILITY≥85, JUMP≥85, SPEED≥75 | 50, 90, 100, 100, 59 |
| 1 | Playmaker | BALABILITY≥80, OFFABILITY≥81, DRIBBLE≥85 | 50, 70, 90, 95, 100 |
| 2 | Power | DNKABILITY≥85, DSTRENGTH≥85, DHARDY≥80 | 100, 100, 88, 72, 50 |
| 3 | Outside Scorer | FGPBASE≥80, OFFABILITY≥87, DRIBBLE≥80 | 50, 75, 100, 100, 100 |
| 4 | Inside Scorer | FGPBASE≥75, OFFABILITY≥85, INSIDESC≥80 | 100, 95, 95, 85, 65 |
| 5 | 3 Point Shooter | THREEPTBAS≥80, FGPBASE≥80, FTPBASE≥85 | 50, 75, 100, 100, 100 |
| 6 | Outside Stopper | STLABILITY≥80, QUICK≥85, DEFABILITY≥80 | 50, 70, 100, 100, 100 |
| 7 | Inside Stopper | BLKABILITY≥80, DEFABILITY≥80, DREABILITY≥80 | 100, 100, 88, 70, 55 |

If any minimum fails, category score is zero. Otherwise retained native behavior is equivalent to:

```text
score = trunc(sum(rating[j] - minimum[j] + 1) * positionWeight / 100)
```

The evaluator chooses the best offense among indices 0–5 and defense among 6–7; strict `>` replacement means tie order matters. Positive-score categories contribute their bit to `VALIDSSTAR`.

## 6.3 FSS-specific DUNKPACK overrides

- Highflyer → 19
- Power → 18
- Outside Scorer → 20
- Inside Scorer → 21

Whether disabling FSS should restore a prior non-FSS package is still unresolved. Do not silently invent restoration behavior.

---

# 7. Contract and Dynasty fields

## 7.1 Confirmed field IDs in NBA Live 06

Internal IDs are field-registry IDs, **not C++ member offsets**:

```text
0x4A CASH_YEAR
0x4B CASH_TOTAL
0x4C CASH_RAISE
0x4D YEARS_LONG
0x4E YEARS_LEFT
0x4F CASH_TEAM
0x50 PREF_LEN
0x51 MIN_TARGET
0x52 LOWBALLED
0x53 ISMINIMUM
0x57 OFFVALUE
0x58 DEFVALUE
0x9F BIRDRIGHTS
0xA0 CASHRESIGN
0xA4 ISORIGSS
0xA5 VALIDSSTAR
0xA6 DFLTTEAM
```

Full descriptor addresses and executable functions are preserved in Appendix B.

## 7.2 Semantics

- `CASH_YEAR` — current first/current-year salary in game salary units (display convention is thousands of dollars).
- `CASH_TOTAL` — normal/free-agent expected total-contract value in the expectation path; also stored contract total in accepted-contract paths.
- `CASH_RAISE` — signed annual escalation/de-escalation percentage used by the native arithmetic-progression schedule builder.
- `YEARS_LONG` — contract length.
- `YEARS_LEFT` — remaining years.
- `CASH_TEAM` — team/cap-accounting association; exact lifecycle should still be treated cautiously.
- `PREF_LEN` — preferred/expected contract term.
- `MIN_TARGET` — percentage-like negotiation target/tolerance; **not a dollar amount**. Native signing AI visibly computes `100 - MIN_TARGET`.
- `LOWBALLED` — accumulated negotiation lowball counter, not Boolean. Native code changes status once count reaches 3.
- `ISMINIMUM` — minimum-contract eligibility/state.
- `BIRDRIGHTS` — service counter; native qualification path requires `BIRDRIGHTS >= 3` and current `TEAM` matching the evaluated team.
- `CASHRESIGN` — re-sign expectation total, generated separately from `CASH_TOTAL`; a re-sign consumer annualizes it by `PREF_LEN`.

## 7.3 Native 06 CASHRESIGN generation

For `r = Rand(3)` (0, 1, 2):

| OVERALLRTG | percentage |
|---|---|
| 91–99 | `108 + r` |
| 81–90 | `105 + r` |
| 71–80 | `102 + r` |
| 40–70 | `99 + r` |
| 0–39 | `90 - r` |

For normal nonnegative inputs:

```text
adjustedAnnual = floor(CASH_YEAR * percentage / 100)
candidateTotal = adjustedAnnual * PREF_LEN
CASHRESIGN     = max(CASH_TOTAL, candidateTotal)
```

## 7.4 Native CASH_RAISE schedule

Retained static decode:

```text
r = abs(CASH_RAISE) / 100
native 11% input is specially substituted with 10.5%
firstYear = total / (years + r*years*(years-1)/2)
increment = firstYear*r
year[i] = rounded(firstYear + i*increment)
```

This is an arithmetic progression, not compound interest. Negative raise reverses the schedule. The native routine visibly corrects positive shortfall by adding units across the schedule; do not overstate exact-total behavior for every possible overshoot input because a symmetric overshoot subtraction loop has not been proven.

---

# 8. Trade valuation

## 8.1 NBA Live 06

06 uses external `tradeval.bin` data for the verified native path.

`OFFVALUE` / `DEFVALUE` are **0–17 tiers**, not dollar values.

At runtime the engine:

1. loads position-dependent offensive and defensive rating-selector profiles;
2. sums selected player ratings directly;
3. compares each sum against descending threshold arrays;
4. writes the resulting 0–17 tiers into `OFFVALUE` and `DEFVALUE`.

The native high-end trade weighting additionally emphasizes elite stored tiers:

```text
14 -> 16
15 -> 19
16 -> 23
17 -> 37
```

The verified 06 path and BIN layout are detailed in Appendices B/C.

## 8.2 NBA Live 2005 difference

The inspected 2005 executable uses a **different native path** based on `offdefinit.dbf` / `offdeflist.dbf`, weighted rating sums and ascending thresholds. Comparison-only addresses:

- `0x00646980` — DBF-backed valuation loader.
- `0x00646AE0` — weighted rating loop.
- `0x00646B7A` / `0x00646B84` — `RAWOFFVAL` / `RAWDEFVAL` writes.
- `0x00646BD9` / `0x00646BE5` — `OFFVALUE` / `DEFVALUE` writes.

2005 field IDs in this comparison are `RAWOFFVAL=0x5A`, `RAWDEFVAL=0x5B`, `OFFVALUE=0x5C`, `DEFVALUE=0x5D`. **Do not apply these IDs or addresses to 06.**

The relationship between the 2005 DBF tables and the 06 `tradeval.bin` authoring pipeline is unproven.

---

# 9. External BIN tuning layer

This is a major post-v0.0.32 finding. NBA Live 06 and later games use substantial external tuning data; do not reimplement Dynasty behavior as hardcoded guesses when a BIN-driven native path is known.

## 9.1 Live 06 files decoded/researched

- `cashdata.bin` — salary limits and contract expectation generation.
- `tradeval.bin` — trade thresholds, selector profiles and decision data.
- `primacy.bin` — serialized `PrimacyData`.
- `lineups.bin` — lineup preference records.
- `offseasn.bin` — generated-player/offseason rating, attribute, age, retirement/growth and DB-column tuning.
- `plyrevol.bin` — player evolution/progression data; FSS tables are fully recovered within this file.
- `nbastaff.bin` — Dynasty staff scoring/selection/budget tuning; several table meanings remain only structurally named.

The standalone decoder/report/JSON are included in the resume ZIP and Appendix C summarizes the decoded layouts.

## 9.2 Important platform/layout caution

The PS2 type information is extremely useful for names and conceptual structures, but it is **not automatically byte-identical to the PC BIN**. Example: PS2 `OffSeasonStruct` is 0x8A8; the supplied PC `offseasn.bin` is 0x8B8. Use PC consumer offsets where the layouts diverge.

## 9.3 07/08 tuning differences

07/08 `tradeval.bin` files supplied to this project are byte-identical to each other, but `cashdata.bin` differs and is shifted relative to 06. In 07/08 the position factors begin at file offset 52, not 48. Reading later files with the 06 cash layout misaligns the later tables.

The current Studio tuning viewer is **read-only**. Do not save modified tuning data until the format/consumer behavior is explicitly verified and a write workflow is requested.

---

# 10. Accessories, appearance and lookup tables

## 10.1 Authoritative accessory tables

For Create Player lookup, the dedicated `*acc.dbf` tables are authoritative. `accessory.dbf` is only supplementary; changing its `ITEM` was tested and did not change the game UI name.

06 relationships:

```text
appearance.EYEWEAR                  -> eyeacc.dbf
appearance.HEADWEAR                 -> headacc.dbf
appearance.HOMESHOE / AWAYSHOE      -> shoesacc.dbf
appearance.SOCKS                    -> sockacc.dbf
LFINGER / RFINGER                   -> fingeracc.dbf
LWRISTBAND / RWRISTBAND             -> wristacc.dbf
LFARMBAND / RFARMBAND               -> forearmacc.dbf
LELBOWBAND / RELBOWBAND             -> elbowacc.dbf
LBICEPBAND / RBICEPBAND             -> bicepacc.dbf
COMPSHORT                           -> compshortacc.dbf
LKNEEPAD / RKNEEPAD                 -> kneeacc.dbf
LLOWLEG                             -> llegacc.dbf
RLOWLEG                             -> RLEGACC.dbf
```

Typical accessory schema: `DELETED, ID, LOCID, COLOURTYPE, TEXNAME` with occasional lock fields.

## 10.2 Appearance enums verified for 06

- skin `COLOR`: 0 Pale White, 1 White, 2 Brown/Light Black, 3 Black, 4 Dark Black.
- `MUSCLETEXT`: 0 Not muscular, 1 Muscular, 2 Cut.
- `HAIRTYPE`: 0 none/regular, 1 Long Hair, 2 Braids.
- `LOGO`: 0 false, 1 true for NBA headband logo.
- `HAND`: 0 Right, 1 Left.
- `SHOELIMIT`: 0 none, 1 Nike/Jordan, 2 Adidas, 3 Reebok.

### Bicep
0 None; 1 Team Band; 2 custom-color Band; 3 Team Sleeve; 4 custom Sleeve.

### Elbow
0 None; 1 Team Band; 2 custom Band; 3 Team Pad; 4 custom Pad.

### Forearm
0 None; 1 Team Band; 2 custom Band.

### Wrist
0 None; 1 Team Wristband; 2 custom Wristband; 3 Team Rubberband; 4 custom Rubberband; 5 Team Long Wristband; 6 custom Long Wristband; 7 custom Double Rubberbands/two colors; 8 Team Double Rubberbands.

### Finger
0 None; 1 Team Strap; 2 custom Strap.

### Compression shorts
0 None; 1 Team Shorts; 2 custom Shorts.

### Knee
0 None; 1 Team Pad; 2 custom Pad; 3 Team Sleeve; 4 custom Sleeve; 5 Team Strap; 6 custom Strap; 7 custom two-color Pad; 8 Team two-color Pad.

### Calf/lower leg
0 None; 1 Team Band; 2 custom Band; 3 Team Short Sleeve; 4 custom Short Sleeve; 5 Team Long Sleeve; 6 custom Long Sleeve; 7 custom multicolor Sleeve; 8 Team multicolor Sleeve.

Color fields are packed decimal RGB and should be enabled/disabled according to the accessory color type **without discarding the stored value** when disabled.

## 10.3 Sock / headband / goggle naming

### 06 socks

- 1–5: NBA Low / Medium Low / Medium / High / Double High.
- 6–15: Retro Socks 1–10 via hashed `TXT_CP_SOCK_ACC_RETRO_<n>` family.
- 16–20: Black NBA Low / Medium Low / Medium / High / Double High.
- 21–25: Team Low / Medium Low / Medium / High / Double High.
- 26–35: Team Retro Socks 1–10.

### 06 goggles

Two 16-entry families plus Clear Glasses. Color order for each family:
Black, White, Royal Blue, Navy Blue, Light Green, Dark Green, Light Red, Dark Red, Light Purple, Dark Purple, Teal, Turquoise, Light Yellow, Dark Yellow, Orange, Gray.

- IDs 1–16: Old School (`go32`..`go17`, with the verified 9/10 `go23/go24` shuffle).
- IDs 17–32: New School (`go16`..`go01`, with the verified 25/26 `go07/go08` shuffle).
- ID 33: Clear Glasses (`go33`).

Special shoe/sock/headband names can be localization hashes rather than direct LOCID text. Keep `EaLocalization` hash support and do not replace it with a static-name-only implementation.

---

# 11. Jerseys / teamgear

Confirmed teamgear semantics used by the editor:

- `JERSEYTYPE`: 0 Home, 1 Away, 2 Alternate, 3 Classic Home, 4 Classic Away, 5 Classic Alternate, 6 Practice Away, 7 Practice Home. 07 adds value 8 = Europe Live.
- `SHORTTYPE` — old-school shorts flag.
- `SHORTNUM` — jersey number on shorts.
- `YEAR` — descriptive year.
- `AUTOCOLOR`, `AUTOCOLOR2`, `AUTOCOLOR3` — packed decimal RGB accessory colors.
- `SHOE` — default shoe.
- `SOCKCOLOR` — sock color.
- 05/06 `NECKTYPE`: 0 Round, 1 V, 2 T, 3 V/wide shoulders, 4 triangle/V variant. 07 adds 5 = Round Neck / Wide Shoulders.
- `NAMETYPE`: 0 arched, 1 horizontal.
- `ISUNLOCKED`: 0/1.
- `ISPERF`: unresolved.

Displayed classic jersey names intentionally omit the word “Classic”; e.g. a classic alternate type may be displayed as `1994-95 Alternate`.

Global Unlock All Jerseys sets `ISUNLOCKED=1`.

---

# 12. Asset system and frontend rendering

## 12.1 Override policy implemented by Studio

For ordinary frontend logo packages the editor resolver searches loose/replacement assets roughly in this supported order:

1. `sgsm`
2. `nba`
3. `faces`
4. matching member in replacement archives under those roots, then base `fe` archive

This is the **editor’s implemented resolver**, not a complete proof of the original game executable’s universal path order.

## 12.2 Logical package names

Team identity is based on `teams.dbf.TEAMABR2`, while numeric team ID, uniform/stadium codes and display names remain separate concepts.

Important logical package families include:

- `logos~medium~{code}.big`
- `logos~overlays~{code}.big`
- `logos~port_lrg~{code}.big`
- `logos~wordmark~{code}.big`
- `schedule~sched_{code}.big`
- 2005 `logos~large~{code}_l.big`, `_r.big`
- 06 `logos~large~{code}_jsel.big`, `logos~large~{code}_l.big`, `logos~pause~{code}.big`, `logos~PDA~{code}_pda.big`
- 07/08 additional variants implemented in current UI.

## 12.3 BIG/APT/CONST/EBO/FSH renderer

A frontend BIG may be a scene rather than “an FSH with a wrapper”:

- `.apt` — sprite/timeline/display-list definitions.
- `.const` — companion constants/root metadata.
- `.ebo` — UI geometry, indices, colors, material/texture bindings and texture matrices.
- `.fsh` — textures/atlases.

Rendering only the first FSH can produce the wrong shape, crop, transform or an apparently blank image. The current decoder follows the supported APT display list and renders supported EBO geometry to RGBA.

Current renderer supports the subset needed by tested static assets; it is **not** a general ActionScript player. General script execution, dynamic fonts/text, masks, filters, every blend/material mode and every animated scene remain outside scope.

### Current APT fixes

- APT 8 support was added in 0.1.14 for 07/08-style logo packages that previously produced `Unsupported APT signature` in the editor.
- APT 5 portrait support was added in 0.1.15 and verified with `plyrprts~ALIVERS.big` and `plyrprts~BOJACKS.big`.

## 12.4 Portraits / logos / jerseys

Portrait lookup uses `plyrprts~PLAYERPKG.big`, preferring loose overrides before `fe\plyrprts.viv` fallback.

05/06 logo base archives include `fe\logos.viv` and `fe\schedule.viv`. Jersey portraits use `fe\jerseys.viv`; uniform texture VIVs are resolved through game override locations. Frontend shoe/sock/headband/goggle previews use `fe\misc.viv` logical BIG packages.

Asset decoding should be asynchronous; cache keys must incorporate package/file identity and rendering parameters, not just team code. Stale results must be discarded when the user changes team/game/variant during a background preview job.

---

# 13. NBA 2K14 converter

Current converter is a separate Other Tools path for **2005 and 06 only**. 07/08 remain disabled pending field mapping.

Supported sources:

- native NBA 2K14 `.ROS` using the integrated binary reader;
- RED MC folder containing `Players.csv` and `Teams.csv`.

Outputs are created in a unique subfolder and include:

- `players.dbf`
- `appearance.dbf`
- `conversion_summary.txt`
- `conversion_players.csv`
- `conversion_warnings.csv`

The converter uses game-specific destination templates and preserves special template records. It does **not** generate the complete save ecosystem, art, audio or `save.dat`.

Ratings code calibrates source ratings and calculates target Live overall/derived fields with 05/06 formulas. Do not force source overall into a naive one-to-one mapping; prior research specifically targeted cases where converted attribute profiles produced implausible Live overall while preserving the source-style profile.

Important current source:

- `nba_live_studio/converter/ros_reader.py`
- `converter_core.py`
- `ratings.py`
- `appearance.py`
- `generaldata.py`
- `RATINGS.md`
- bundled 2005/2006 DBF templates and mapping CSVs

---

# 14. NBA Live 07 v1 specifics

Confirmed against the researched 07 build:

- executable SHA-256: `2f2fcbfb1fe6ee513cddbe2c0d50e0a1ee6aa3a30db8bad4ed58e3bce1597216`
- image base: `0x00400000`
- entry point: `0x0040109F`
- `BODYTYPE=3` custom body path confirmed at `0x006830E0`, using `player_%sB.ebo` and `player_%sD.ebo`.
- FSS/player field registry addresses and frontend functions are documented in Appendix D.
- 07 adds explicit SSTAR qualification fields and matching animation-selector fields; do not apply the 06 FSS score formula automatically.
- `RIV` is treated as rivalry-team bitmask based on supplied documentation.
- `NECKTYPE=5` = Round Neck / Wide Shoulders.
- `JERSEYTYPE=8` = Europe Live.
- automatic 05/06 derived/FSS routines are intentionally blocked for 07.

The default 07 package used in research had 75 DBFs, 742 player rows, matching appearance rows and 47 teams; the retained test report states 179 automated tests passed in that release context and a read-only open/rebuild/close kept every source DBF byte-identical.

---

# 15. NBA Live 08 v1 specifics

Confirmed/researched build:

- `nbalive08.exe` size 10,248,192 bytes, PE32 x86.
- image base `0x00400000`.
- SHA-256 `54e5a6b1f41b0e45783e7ffdf97bdf9a43daa4aaef1310efa89f1bae981f3161`.

08 shooting fields in the supplied NLSC0708 roster:

- `HOTSPOT_0..13`: registry IDs `0xBC..0xC9`.
- `GOTOMOVE`: `0xCA`.
- `GTMHOTSPOT`: `0xCB`.
- `SIGSHT1`: `0xCC`.

`GTMHOTSPOT` is a 14-bit zone mask. Native `GetPlayerGotoMoveZones` iterates bits 0–13. For example `15360 == 0x3C00` selects zones 10–13; setting zone 0 gives 15361 without altering the 14 independent HOTSPOT values.

Exact court geometry/orientation, move names and shot-animation catalogs are still unresolved; the UI deliberately exposes numeric IDs and roster examples instead of inventing names.

08 custom body name path is confirmed at VA `0x006A6FC0`; body type is read at player+`0xC1C`, package at player+`0x6D8`, with `player_%sB.ebo` / `player_%sD.ebo` formatting.

Full addresses/record offsets and NLSC0708 validation baseline are in Appendix E.

---

# 16. Successful experiments and failed/abandoned approaches

## Successful / retained

- Schema-preserving DBF editing across 05/06/07/08.
- Safe same-game player copy/import with raw/unknown-field preservation.
- Atomic linked player/appearance creation/removal and career-row remapping.
- Roster drag/drop design with full-team rejection and swaps.
- 06 FSS reverse engineering and editor implementation.
- 06 contract/trade/BIN reverse engineering with isolated-instruction validation harnesses retained in prior research packages.
- `tradeval.bin`/`cashdata.bin` decoders and 07/08 shifted-layout support.
- Static APT/CONST/EBO/FSH rendering, including real jersey/logo checks.
- APT 8 logo support and APT 5 portrait support.
- logo authoring using supplied 05/06 package bases, exact-size PNG import and atomic install/backups.
- NBA 2K14 native ROS + RED MC conversion to 05/06.

## Failed / rejected / superseded

- **WinForms** was rejected; current UI is PyQt6.
- Earlier C++ Creation Studio branch is superseded by the Python line for ongoing development.
- Treating frontend BIG preview as “extract first FSH and display it” is insufficient for APT/EBO-authored UI assets.
- Using `accessory.dbf.ITEM` as the authoritative Create Player accessory name was disproven by in-game testing.
- Assuming the 06 trade path is the same `offdefinit/offdeflist` calculation as 2005 is incorrect; verified 06 uses `tradeval.bin` in the researched path.
- Applying the PS2 `OffSeasonStruct` byte-for-byte to PC `offseasn.bin` is incorrect where the layouts diverge.
- The old claim that native CASH_RAISE schedule correction always guarantees an exact total for every possible input is too strong; the visible shortfall loop is proven, symmetric overshoot correction is not.
- Generic/random numeric edits for unknown 07/08 formula fields are not acceptable. Preserve raw values until semantics are understood.

---

# 17. Current known bugs / limitations

These are not all “bugs”; several are explicit research gaps.

1. Coach `SUIT` and `BEHAVIOR` descriptive mappings remain unresolved.
2. The reported exact Live 06 generic-shoe-name mismatch still needs the matching user `shoesacc.dbf` + `locale.eng`/`gameloc.eng`; available retained samples were not enough to prove every 06 label.
3. Team creation/duplication remains intentionally deferred.
4. Dedicated cascading ID reassignment/automatic repair tool is not implemented.
5. Some lookup selectors need rebuild/reload after upstream names change.
6. Physical tombstone compaction/recovery is not implemented.
7. Arbitrary archive rebuilding/cyberface management is outside current source.
8. Renderer does not implement general ActionScript/dynamic text/masks/filters/all texture/material variants.
9. 07/08 overall/derived/FSS/chemistry/trade-acceptance/contract/lowball formulas remain incomplete.
10. 08 court-zone physical coordinates, go-to/signature names and FIBA runtime limits require in-game research.
11. Native Windows drag-and-drop and very large-roster bulk workflows deserve more user testing.
12. Newly created logo packages have not been comprehensively verified in the native games.
13. External Headshape Wizard, Jersey Editor and Audio Studio are not embedded yet.
14. Current handoff environment lacks PyQt6, so the reconstructed 0.1.15 full pytest run could not be repeated here. Syntax compilation succeeded.

---

# 18. Outstanding reverse-engineering questions

## 18.1 NBA Live 06

- Exact complete `MIN_TARGET` / offer-acceptance equation and all state gates.
- All `CASHRESIGN` regeneration triggers/lifecycle writes.
- Exact high-level semantics of `tradeval.bin` 11×10 decision matrix and vectors.
- Remaining `offseasn.bin`, `plyrevol.bin`, `nbastaff.bin` semantic labels where only structure/consumers are known.
- Exact `DFLTTEAM` Dynasty lifecycle consumer.
- Semantic distinction of `ROOKIERANK` vs `ROOKIERNK2` beyond the confirmed paired rank storage.
- Injury generation in simulation and gameplay and full healing/progression path.
- Whether disabling FSS restores a previous ordinary DUNKPACK.
- Verified PC entry addresses for Create Player derived calculators not yet recovered as original-named methods.

## 18.2 2005

- Finish RAWOFFVAL/RAWDEFVAL analysis and compare the weighted DBF valuation model more completely with 06.
- Verify BODYTYPE/custom body behavior if 2005-specific support is desired; current support matrix intentionally does not claim it.

## 18.3 07

- Native overall/derived calculations.
- Exact eight-category SSTAR eligibility/animation semantics.
- Chemistry formulas and runtime effects.
- trade and contract decision logic beyond read-only diagnostics.
- game-specific logo authoring bases.

## 18.4 08

- Stock-vs-NLSC0708 schema comparison.
- isolate physical meaning of all 14 hot-spot zones in-game.
- resolve go-to move / signature shot animation IDs to names.
- verify FIBA roster limits and Team adidas behavior in-game.
- inspect broader frontend/logo packages and validate APT 8 coverage.

---

# 19. Recommended next development sequence

1. **Stabilize current 0.1.15-alpha release** on a Windows/PyQt6 environment and run the full test suite. Update `tests/verification.json` for 0.1.15 rather than relying on the older 0.1.11 record.
2. **Do not modify tuning BINs yet.** Expand the current read-only tuning diagnostics first, with exact labels only where native consumers prove them.
3. Add an **Advanced Trade Value** diagnostic page showing selected ratings, sum, threshold placement and resulting tier for 06/07/08.
4. Improve the **Contract** page grouping: Current Contract, Player Expectations, Dynasty State and Trade AI. Keep calculation outputs read-only until exact write semantics are established.
5. Continue 07/08 native formula research before enabling automatic overall/FSS/chemistry/contract generation.
6. Validate APT 5/8 on a broader sample, especially the previously problematic 08 team-logo families.
7. Integrate external Python Headshape Wizard / Jersey Editor / Audio Studio only when their current source is supplied; keep modules decoupled.
8. For the NBA 2K converter, next major scope is either NBA 2K13 input or 07/08 destination mapping; do not enable them prematurely.

---

# 20. Exact files needed to resume

## 20.1 Source / release lineage

The resume ZIP created with this handoff contains a reconstructed full tree, so these historical ZIPs are not strictly required if that package is preserved. They are included as provenance when available:

```text
NBALiveCreationStudio_PyQt6_v0.1.13-alpha.zip
CreationStudio_v0.1.13_to_v0.1.14-alpha_PATCH.zip
CreationStudio_v0.1.14_to_v0.1.15-alpha_PATCH.zip
```

Canonical reconstructed full source delivered by this handoff:

```text
NBALiveCreationStudio_PyQt6_v0.1.15-alpha_FULL.zip
```

## 20.2 Essential research artifacts packaged here

```text
Creation_Studio_Comprehensive_Technical_Handoff_2026-12-23.md
NBA_Live_06_Creation_Studio_Roster_Contracts_IDA_Findings_2026-11-18.md
Live06_BIN_Decode_Report.md
Live06_BIN_Decoded.json
decode_live06_bins.py
Live06_BIN_Decode_Package.zip
NBA_Live_07_Executable_and_Creation_Studio_Findings.md
NBA_Live_08_Findings.md
TUNING_0708.md
NBA_Live_Logo_APT_FSH_EBO_Launcher_Handoff.md
MISSING_FEATURES.md
README_0.1.15-alpha.md
SOURCE_PROVENANCE.md
```

## 20.3 External research inputs that may need re-uploading in a future environment

Raw bytes for these were used in prior research but are **not all available for redistribution/materialization in this handoff session**. Keep the filenames in future prompts and re-upload when deeper verification is needed:

```text
nbalive06.exe
nbalive07.exe
nbalive08.exe
originaldb(1).zip
bin_files.zip
tuning_07.zip
tuning_08.zip
logos_07.zip
logos_08.zip
plyrprts~ALIVERS.big
plyrprts~BOJACKS.big
NLSC0708 roster/save package (exact original filename as retained by the owner)
Fields & Values Tutorial - NBA 2K14.docx
2002-03.zip
```

Known executable identities:

```text
NBA Live 06 SHA-256 4ea37d103ee80cd43d26f5680d6e345dd7be92bfa1d3fa6d31cfa8857161e9dc
NBA Live 07 SHA-256 2f2fcbfb1fe6ee513cddbe2c0d50e0a1ee6aa3a30db8bad4ed58e3bce1597216
NBA Live 08 SHA-256 54e5a6b1f41b0e45783e7ffdf97bdf9a43daa4aaef1310efa89f1bae981f3161
```

Do not substitute another executable build silently. If the expected EXE is missing or cannot be opened, state that immediately and ask for a re-upload rather than continuing as though the binary were available.

---

# 21. Package layout delivered with this handoff

```text
CreationStudio_Resume_Package_2026-12-23.zip
├─ HANDOFF/
│  ├─ Creation_Studio_Comprehensive_Technical_Handoff_2026-12-23.md
│  └─ SOURCE_PROVENANCE.md
├─ SOURCE/
│  └─ NBALiveCreationStudio_PyQt6_v0.1.15-alpha/   # full reconstructed source tree
├─ RESEARCH/
│  ├─ NBA_Live_06_Creation_Studio_Roster_Contracts_IDA_Findings_2026-11-18.md
│  ├─ Live06_BIN_Decode_Report.md
│  ├─ Live06_BIN_Decoded.json
│  ├─ decode_live06_bins.py
│  ├─ Live06_BIN_Decode_Package.zip
│  ├─ NBA_Live_07_Executable_and_Creation_Studio_Findings.md
│  ├─ NBA_Live_08_Findings.md
│  ├─ TUNING_0708.md
│  ├─ NBA_Live_Logo_APT_FSH_EBO_Launcher_Handoff.md
│  ├─ MISSING_FEATURES.md
│  └─ README_0.1.15-alpha.md
└─ PROVENANCE/
   ├─ NBALiveCreationStudio_PyQt6_v0.1.13-alpha.zip
   ├─ CreationStudio_v0.1.13_to_v0.1.14-alpha_PATCH.zip
   └─ CreationStudio_v0.1.14_to_v0.1.15-alpha_PATCH.zip
```

---

# Appendix A — Current 0.1.15-alpha README

The following is retained verbatim from the reconstructed current source because it is the authoritative current-user/developer feature description.

# NBA Live Creation Studio • PyQt6 0.1.15-alpha

Creation Studio is an open-source roster and asset editor for the PC editions of NBA Live 2005, 06, 07 and 08. It reads the DBF layout in the selected folder and edits records in place or in a separate copy. The Python application runs without a C++ build, a running game or a game executable.

**New in 0.1.15** — Studio now reads APT 5 portraits. The supplied `plyrprts~ALIVERS.big` and `plyrprts~BOJACKS.big` were verified on the 128×128 canvas as loose files in `nba` and `faces` and inside a test `fe/plyrprts.viv`. Close Studio, extract the patch over the 0.1.14 folder containing `run_studio.bat` and restart. No new dependencies are required.

[Quick start](#quick-start) · [Game support](#game-support) · [NBA Live 08](#nba-live-08) · [Editing rosters](#editing-rosters) · [Calculations](#calculations) · [Assets](#assets) · [Verification](#verification)

## Quick start

Use Python 3.10 or newer. On Windows, extract the entire release to a writable folder. Run `install_dependencies.bat` once and launch `run_studio.bat`. From a terminal in the directory containing `pyproject.toml`, run

```bash
python -m pip install -r requirements.txt
python -m nba_live_studio
```

Alternatively, run `python -m pip install .` and launch `nba-live-studio`. The dependencies are PyQt6, NumPy, Pillow and pandas. The tested environment is recorded in `requirements-tested.txt`.

1. Extract the roster ZIP. For the supplied 08 package the folder is `NLSC0708`, containing `players.dbf`, `appearance.dbf`, other tables and `save.dat`.
2. Choose the game in the toolbar. **Open Roster** (Ctrl+O) starts under the Windows Documents location, including redirected Documents. Select the roster folder. If a parent folder has multiple rosters, choose one from the list.
3. For previews and localized names, use **Game Folder** to select the game installation root containing folders such as `fe`, `sgsm`, `nba`, `faces` and `loc`. Studio remembers a separate installation per game. DBF editing works without one.
4. Run **Validate** before editing to establish the starting warnings. Check **Changes** and validate again before saving.
5. Use **Save As** (Ctrl+Shift+S) into a new empty folder for your first test. Studio switches to that copy. **Save** (Ctrl+S) writes changes to the current folder. Back up your saves before testing a mod in the game.

**Asset installs are immediate.** Discarding roster edits leaves installed files in place. See [Assets](#assets) for override priority and backups.

## Game support

| Feature | 2005 | 06 | 07 v1 | 08 v1 |
|---|---|---|---|---|
| Documents subfolder | `NBA LIVE 2005/saves` | `NBA LIVE 06/saves` | `NBA LIVE 07/saves` | `NBA LIVE 08/saves` |
| Players, teams, coaches, jerseys, raw DBFs | Yes | Yes | Yes | Yes |
| Create, duplicate, remove, restore, same-game JSON | Yes | Yes | Yes | Yes |
| Roster Manager, rating adjustments, jersey unlock | Yes | Yes | Yes | Yes |
| Automatic overall and derived values | Overall, dunk pack | Overall, style, range, tendencies, dunk pack | Manual | Manual |
| Freestyle Superstar (FSS) | No FSS page | Eligibility and selection | Raw status and 8 field pairs | Raw status and 8 field pairs |
| Hot Spots / Moves | — | — | — | 14 values, 14 zone bits, 2 IDs |
| Trade tiers and annual salary estimates | — | Read-only | Read-only | Read-only |
| Re-sign range | — | Read-only | — | — |
| NBA 2K14 converter | Yes | Yes | — | — |
| Custom body label for type 3 | — | Yes | Yes | Yes |
| Asset browser and compatible static previews | Yes | Yes | Yes | Yes |
| Create Team Logo | 8 layouts | 8 layouts | — | — |

Features depend on the available tables and fields. Automatic rating changes use the 2005/06 reference implementation. The trade and salary panel never writes its results into DBFs.

## NBA 2K14 roster converter

1. Select **NBA Live 2005** or **NBA Live 06** on the toolbar and choose **Other Tools → NBA 2K14 Roster Converter**. No open roster is required. The selected Live game determines the output schema. Conversion to 07 and 08 stays disabled pending field mapping.
2. Select a native NBA 2K14 `.ROS` file or a RED MC folder containing `Players.csv` and `Teams.csv`. The two CSV files can use different delimiters. Enter the season ending year, such as 2003 for 2002–03. Some custom ROS files may lack the expected string pool signature.
3. Choose an output folder and click **Review teams**. Check each active team against the destination template. Resolve unmatched teams using the dropdowns. **Save mapping** and **Load mapping** reuse JSON profiles. The reader accepts older profiles without a game identifier, so check their assignments before export.
4. Click **Convert roster**. Studio creates a unique subfolder with `players.dbf`, `appearance.dbf`, `conversion_summary.txt`, `conversion_players.csv` and `conversion_warnings.csv`. Existing saves stay untouched. The converter checks player and appearance links and preserves special template records, so DBF row totals may exceed inserted player counts.
5. Use **Player report** to search by name or ID and filter failed or skipped players, generic face assignments and missing speech. **Open in Studio** loads the generated pair for review and editing. The report describes the original conversion. Subsequent DBF edits do not update it.

For in-game testing, back up a compatible roster of the same Live year, copy it to a new save slot and replace the two DBFs in that copy. Verify team IDs, roster positions, faces, speech and any linked history records. The converter does not generate companion tables, art, audio or `save.dat`. Use **Validate** on the assembled copy before testing it.

The integration uses the supplied v1.9.5 core and ratings modules with the v1.9.3 reader, helpers, lookups and templates. The Studio interface uses PyQt6. The converter calibrates the underlying Live ratings and calculates overall with the target game's formula. See [Ratings conversion](../nba_live_studio/converter/RATINGS.md).

## NBA Live 08

Studio selects 08 automatically when the player schema contains `GOTOMOVE`, `GTMHOTSPOT`, `SIGSHT1`, `HOTSPOT_0` and `HOTSPOT_13` together. Choose 08 manually for a partial custom schema. Changing the selector to or from 08 closes the current roster after resolving unsaved edits. Open the next roster under its own profile. Game selection does not convert files.

### Editing a shot profile

Open **Players → Hot Spots / Moves**. Enter an ID directly or use **Copy ID from roster…**. Names beside each number are examples of players using that ID in the current save. Picking an example changes only that ID. It leaves the rest of the player and the zone mask alone.

| Field | What you can edit | Storage in NLSC0708 |
|---|---|---|
| `HOTSPOT_0` through `HOTSPOT_13` | Each zone’s independent value | 14 numeric fields, 2 bytes each |
| `GOTOMOVE` | Go-to move ID | 3 bytes |
| `GTMHOTSPOT` | Decimal mask or individual zone checkboxes | 5 bytes |
| `SIGSHT1` | Signature shot ID | 3 bytes |

The guided page accepts blank or nonnegative whole values within the field width. A blank remains distinct from a stored zero. Missing fields appear as unavailable. The editor uses the game's zone indices because the physical court coordinates, animation names and gameplay thresholds remain unverified.

Bit *i* controls go-to zone *i*. For example, Allen Iverson has `GOTOMOVE=117` and `GTMHOTSPOT=15360` in this save. Zones 10–13 are checked. Checking zone 0 adds one and gives `15361`. Checkbox changes preserve higher bits that fit in the DBF field. The 14 hot spot values stay unchanged when the mask changes.

### Other 08 differences

- **Game Specific** includes learning, work ethic, Bird rights, re-sign and contract fields, speech, specular map, edited status, default team, clutch and chemistry. **FSS Fields** exposes retained status and animation data. Gameplay effects in 08 remain unverified.
- The supplied 08 save stores `AUDIONICK` and appearance `AGE` as two-character fields. Both were numeric in the 07 reference. Existing blanks are preserved. For newly created players the editor uses October 1, 2007 as the age reference, following the previous season convention.
- **Roster Manager** allows ordered slots for NBA teams, Team adidas (13) and FIBA (14). Country selectors turn repeated tokens such as `$TXT_SCHOOL_FRANCE` into France for display. The original text stays in the DBF. The sample has twelve players per FIBA team. Studio applies its existing 15-slot editing limit. The in-game FIBA limit remains unverified.
- Players and Jerseys include **Missing team record** filters for referenced team numbers absent from `teams.dbf`. They stay out of transfer destinations. Studio leaves the references intact.
- When importing or duplicating 08 players with history, Studio gives each appended career row a fresh `ID` and links it to the destination `PLAYERID`. Player creation and copy operations reserve IDs found in physical tombstones.
- [08 executable and schema findings](RESEARCH/NBA_Live_08_Findings.md) includes exact build identification, field offsets, IDA addresses, mask logic and the sample validation breakdown. [07 executable findings](RESEARCH/NBA_Live_07_Executable_and_Creation_Studio_Findings.md) covers the earlier profile.

## Editing rosters

### Players

Search by name, ID or package, filter by team and sort numeric columns such as PLAYERID numerically. Sorting leaves physical row order intact. The player editor groups General, Ratings, Contract, Draft / Injury, Style, Flags, Appearance, Game Specific and Player Tools. Additional tabs depend on the game.

- **General and biography** — Search birth towns with state names and colleges by name. Studio stores numeric IDs and retains unknown values. The bundled college catalog filters 2005-compatible entries for that game. Position and hand selectors store the game's numeric values. Calendar controls store birth, injury and recovery dates as YYYYMMDD. Unset dates remain untouched until edited. Heights accept feet and inches such as `6'3"` and store inches.
- **Contract** — Current contract, player expectations, dynasty state and trade AI group salary, term, minimum status, re-sign, lowball, Bird rights and valuation fields. Treat stored negotiation values as raw data wherever engine behavior remains unresolved.
- **Appearance** — Skin tone, muscle texture, hair, eyes, face, eyewear, headwear, shoes, socks, shorts, arm and leg gear use guided controls where mappings exist. Custom colors expose swatches, hex entry and a picker. Numeric RGB values range from 0 to 16777215. Skin tone is indexed. Accessory style governs which custom colors are enabled. Goggle LOCIDs 55–70 are New School and 71–86 are Old School, with the color list reversed in each family.
- **Player assets** — `PLAYERPKG` identifies the player package. In 06, 07 and 08, `BODYTYPE=3` selects custom bodies such as `player_SHONEALB.ebo` and `player_SHONEALD.ebo`. The editor displays expected names. Supply the EBO assets separately. Original players use `FACEID=-1`. The 2005 creation path derives `ID7` from up to two first-name letters and five surname letters.
- **Game Specific** — 07 and 08 share `WORKETHC`, `LEARNING`, `CASHYR_EXP`, `SPEECHID`, `SPECMAP`, `CLUTCH`, `CHEMTYPE`, `CHEMWANT`, `CHEMHAVE` and `CHEMHAPPY` where present. Preserve speech and player IDs independently.

### Creating and moving players

| Action | Result |
|---|---|
| New Player → From scratch | Appends independent player and appearance records together. Starting rating defaults to 50 and accepts 0–99. For 07/08 the starting rating is written directly to overall. Unspecified numeric values start at zero. |
| New Player → Use selected player as template | Copies the template and appearance, replaces the new identity and creation inputs, resets contract, injury and statistics fields and retains other template settings. Review inherited 08 shot values. |
| Duplicate Player | Copies the selected player and appearance with a new identity. Review destination, player package and optional career records before applying. |
| Export / Import Player Package | Transfers same-game JSON with player, appearance and optional career data. Imports append and handle ID collisions. Compatible schemas retain raw records. No asset files travel with the JSON. |
| Remove Player | Marks linked active rows logically deleted when their schemas support it. Frees the lineup slot and retains DBF rows and external assets. |
| Restore Removed Player | Reactivates the player and matching appearance. Optional linked-history recovery may include older removals with the same ID. Physical tombstones stay untouched. |

Choose a valid destination team. A full ordered lineup rejects transfers. Moving a player changes team and roster slot. Review contract ownership separately. Package imports accept the original Studio JSON format and reject mismatched game identifiers. Use the separate converter for NBA 2K14 sources.

### Roster Manager

Select a team to view its roster, starting five and searchable pool of players on other teams. The court shows portraits above the name, jersey number and overall. Slots 0–4 are C, PF, SF, SG and PG. Slots 5–11 are bench and 12–14 are IR.

Use **Assign / Swap**, **Up / Down**, a court card or drag-and-drop to change `ROSTERPOS`. The player's `POSITION` stays unchanged. A drop onto an occupied slot swaps teammates. A transfer onto an occupied card moves its previous occupant to a free slot. Duplicate slots require correction before a swap. Use the destination selector to move a player out. Special pools such as Free Agents accept additions without normal court ordering.

### Teams, coaches and jerseys

- **Teams** opens on General. Ratings, Playbook, Venue / Flags, GUI and All Fields separate the other controls. Team selectors use TEAMNUM. TEAMCODE classifies the team, TEAMABR2 and TEAMABR4 identify assets. Edit conference, division, searchable location and the rivalry value `RIV` where present. Logos are under GUI. Team creation and duplication remain deferred.
- **Coaches** has General, Appearance and All Fields. Use **New Coach** from zero or a template, or **Duplicate Coach**. Studio assigns a new COACHID. Team, height, skin, body, eye color and eyewear are guided. It recognizes both FNAME/NAME and FIRSTNAME/LASTNAME. SUIT and BEHAVIOR remain numeric.
- **Jerseys** combines team and text filters. Edit the selected row, uniform colors, neck, name style, type and default shoe. **Add Jersey** copies an active template, allocates a fresh ID and lets you set team and SHPNAME. Supply the corresponding art separately. Supported RGB cells in Jerseys and DBF Tables open the picker with double-click or F2.

| Selector | Stored values |
|---|---|
| TEAMCODE | 0 NBA, 1 West All-Stars, 2 East All-Stars, 3 Free Agents, 4 Rookies/Sophomores, 5 Retired, 6 Decade All-Stars, 7 Spain (legacy), 8 Referee, 9 Rookie Pool, 10 Legends Pool, 11 International All-Stars, 12 European All-Stars, 13 Team adidas, 14 FIBA |
| Conference | 0 West, 1 East, 2 All-Stars/international/rookies and sophomores, 3 Referee, 4 decade/retired/rookie/free agent groups |
| Division | 0 Pacific, 1 Northwest, 2 Midwest, 3 Atlantic, 4 Central, 5 Southeast, 6 selections, 7 Free Agents |
| Coach COLOR / BODYTYPE | Skin 0 pale, 1 white, 2 brown, 3 black, 4 dark black. Build 0 normal/average, 1 normal/athletic, 2 portly. |
| Coach EYECOLOR / EYEWEAR | Eyes 0 brown, 1 blue/grey, 2 dark brown, 3 green. Eyewear 0 none, 1 glasses. |
| NECKTYPE | 0 round, 1 V, 2 T, 3 wide V, 4 V with triangle detail, 5 wide round (07/08) |
| NAMETYPE | 0 arched, 1 horizontal above the number |
| JERSEYTYPE | 0 home, 1 away, 2 alternate, 3–5 classic home/away/alternate, 6 practice away, 7 practice home, 8 Europe Live (confirmed in 07) |

### DBF Tables, validation and backups

**DBF Tables** exposes searchable tables and supported raw fields, including fields outside the guided panels. Use care with IDs. Direct edits do not cascade across tables. Unknown values and unsupported field types survive untouched. An unsupported type may require a template to create a row.

**Validate** checks player/appearance identities and row order, removal consistency, team and contract references, ordered slots, career links, coach and jersey IDs, locations, towns, states, schools, injuries and accessory IDs where tables exist. It recognizes `ORIGTEAM=-1` and shared special-team coaching assignments. For 08 it also checks career row IDs. Summary groups repeated findings and All rows retains the individual details. Validation is read-only. Custom saves may intentionally reference external or missing tables.

The DBF writer preserves headers, descriptors, physical deleted records, padding and trailing bytes. Appends precede the existing trailer. Text uses Latin-1. Unsupported new characters are rejected. Save stages changed DBFs, backs up existing targets under `StudioBackup-<timestamp>` and attempts rollback if replacement fails. Save As writes all loaded DBFs and copies missing root-level companions such as `save.dat`. It does not rename the save internally or overwrite existing companions. Prefer a fresh destination.

File, Edit and Tools share the toolbar actions. Unsaved edits prompt for Save, Discard or Cancel on open and close. A failed save leaves the roster open.

## Calculations

**Bulk Tools** previews changes for a selected player, one team or all active records. Choose rating fields to adjust or clamp to 0–99. Jersey unlocking applies to a team or all active jerseys. Removed records are excluded. Changing options invalidates the preview. Apply changes in memory, then Save. Automatic recalculation is optional for 2005/06 and unavailable for 07/08.

- **2005** calculates overall from positional rating weights and derives the dunk package from height, dunk ability and weight.
- **06** calculates overall, shooting range, three-point tendency and style, scoring area and dunk package. The FSS tab displays eight eligibility scores, valid abilities, and active offense and defense. Guided edits to ratings or position update eligibility and preserve opt-outs. Bulk tools can recommend FSS or clear active abilities while retaining eligibility.
- **07 and 08** expose separate `ISORIGSS`, `VALIDSSTAR`, `SUPERSTAR`, `SSTAR_*` and `SS_*_ANI` values. HF, PM, PW, SCO, SCI, SH, STO and STI correspond to High Flyer, Playmaker, Power, Outside Scorer, Inside Scorer, Shooter, Outside Stopper and Inside Stopper. In 07 the game supports Star and Superstar variants. The exact thresholds, switching rules and 08 gameplay semantics remain open. Studio leaves automatic overall, derived, FSS and chemistry calculations disabled.

**Trade / Salary** supports 06, 07 and 08. Open a roster, select a player, then choose **Load tuning folder** and point it at the extracted folder for that game. You can also load `tradeval.bin` and `cashdata.bin` individually. Switch games to clear loaded data. The 07 and 08 files share the same layout, so select the correct year yourself.

- **Player** shows offense and defense rating contributions, calculated tiers, annual salary estimates, position and age factors, term weights and 11 experience bands. Set the valuation date to the date of the roster. Only 06 estimates a CASHRESIGN range. Exact negotiation and lowball behavior remain open.
- **Tuning files** shows file details, SHA-256 and raw bytes for the loaded folder. Structured views cover tradeval, cashdata, primacy and lineups. Other files, including 08 simengin, stay in hex. No BIN files are modified.
- The supplied 07 and 08 sets have 12 byte-identical files. Cashdata, ditties, nbasched and rdraft differ. Only the supplied 08 folder includes simengin. Tradeval has 303 bytes and cashdata has 680 bytes in both later games. The salary factors and tables start four bytes later than in 06. See [tuning notes](RESEARCH/TUNING_0708.md).

For a JSON report, run `python -m nba_live_studio.tuning BIN_DIRECTORY --game 08` with both files in that folder. Choose 06 (default), 07 or 08. Optional `--player player.json` accepts a flat numeric player object with POSITION, AGE, YEARSEXP, OVERALLRTG and rating fields. This command leaves the source files unchanged.

## Assets

**Game Folder** supplies the installation root. Studio checks loose files in `sgsm`, `nba` and `faces` in that order, then named archives in those folders and `fe`. Uniform searches include their `uniforms` subfolders. Lookup is case-insensitive.

| Panel | Source and behavior |
|---|---|
| Players → General | `plyrprts~<PLAYERPKG>.big` in `plyrprts.viv` or a loose override. The transparent 128×128 canvas preserves offsets, parent transforms, clipping and margins at native scale. |
| Teams → GUI | TEAMABR2 selects logo variants from `logos.viv` and schedule graphics from `schedule.viv`. 07 and 08 include the alternate large portrait, road trip and score graphics. 08 also includes the teamlogos package. |
| Jerseys | TEAMABR2 and SHPNAME select the frontend BIG. TEAMABR4 and SHPNAME locate the uniform VIV and BUNI texture. The highest active overall supplies the number, with lowest PLAYERID breaking ties. One digit, two digits and 00 use authored digit sprites and placement containers when available. |
| Appearance | Eyewear, headwear, shoes and socks use accessory lookup tables. Sock icons use `so01`, `so02` and so on from ID, even when TEXNAME contains `r001`. |
| Assets | Open individual BIG/FSH files, browse or filter VIV/BIG entries, preview frames, extract archives and export original assets or composed PNGs. Extraction rejects path traversal and existing target files. |

The preview menu can reload, import or replace BIG/FSH files and create loose overrides. Import updates the active loose override or creates a new file under `nba`. Backups go to `StudioAssetBackups/<timestamp>`. Original VIV archives remain intact. Background workers cache renders and ignore stale preview results.

**Reload Names** refreshes localized shoe and accessory labels from `loc/locale.eng` and then `loc/gameloc.eng`. The reader handles the 0x00010100 layout, optional RefPack, absolute string offsets and UTF-8 or Latin-1. Generic SHOEBRAND 4 ordinals exclude sentinel IDs and count retained positive IDs even when deleted. Retro and black socks, headbands and goggles have additional lookup rules. Unresolved labels show source IDs. The bundled shoe fallback is for 2005. The reported 06 generic shoe mismatch still needs matching game data.

The static renderer supports BIGF/BIG4, RefPack, APT 3/5/6/7/8, CONST, UI EBO 0x11, frontend ShpF and classic SHPI. Supported textures include BGRA32, BGR24, RGB565, ARGB1555, ARGB4444 and DXT1/3/5. Unsupported textures, missing sprites and incompatible package layouts may prevent a preview. ActionScript, dynamic text, masks and filters remain outside the renderer.

### Create Team Logo

For 2005 and 06, open **Tools → Create Team Logo** or **Teams → GUI → Create Team Logo**. Export layered Photoshop templates or use `PhotoshopTemplates`. Export a single-frame PNG at the exact indicated dimensions, choose the logo type and team, build a preview and save to the game’s `nba` directory. The creator preserves base geometry and texture layout, updates internal references and backs up replacements. A loose `sgsm` file can take priority. See [LOGO_CREATOR.md](../docs/features/LOGO_CREATOR.md) for all 16 game/layout combinations and dimensions. 07/08 generation is disabled pending verified bases.

## Verification

Run from the project root after installing the dependencies.

```bash
python -m unittest discover -s tests -v
```

- 198 automated tests passed with offscreen Qt on Linux. The suite covers DBF preservation, rollback, assets, roster switching, the 08 editor, converter safeguards and tuning layouts. Earlier C++ reference comparisons covered 100 DBF and 2,000 calculation cases for 2005/06. See [tests/README.md](../tests/README.md).
- Real sample checks rendered all 10 supplied 07 Milwaukee and 11 supplied 08 Atlanta packages through the team asset lookup. The tuning browser opened 16 files for 07 and 17 for 08.
- The 2002–03 ROS sample inserted 403 players per game. The 1984–85 RED MC sample inserted 343 per game. All four DBF pairs reopened in Studio with no failed inserts. Generic faces were used for 7 and 247 players respectively. Missing speech matches varied by target. In-game behavior is unverified.
- The 07 reference loaded 75 DBFs and 742 linked player/appearance rows. The 08 NLSC0708 save loaded 48 DBFs and 1,076 linked rows. Opening the 08 UI and saving an unedited copy preserved all DBFs and `save.dat`. The 569 pre-existing 08 findings remained unchanged after the tested edits.
- Windows startup, redirected Documents and frontend jersey numbers were previously confirmed by the user. The 08 save still needs a Windows in-game load, gameplay and asset check.

**Other Tools** reserves Headshape Wizard, Jersey Editor and Audio Studio for future integration. Team creation, cross-game conversion, universal archive rebuilding and automated ID repair remain open. See [MISSING_FEATURES.md](RESEARCH/MISSING_FEATURES.md) and [CONTRIBUTING.md](../docs/development/CONTRIBUTING.md).

Application source is GPL-3.0-only. See [LICENSE](../LICENSE) and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). The converter includes DBF templates and lookup data. Supplied art and reference data retain their owners’ rights. Game executables, test saves and source ROS files are excluded.


---

# Appendix B — NBA Live 06 PC roster/contracts/IDA research

# NBA Live 06 PC — Creation Studio / roster and contract findings for IDA

Prepared 2026-11-18. Scope: executable research retained by the **2K13/14 to 05–06 roster conversion / NBA Live Creation Studio** project: player fields, FSS, contracts, trade valuation and external tuning. Launcher/audio/rendering findings from other projects are outside this reference.

## 1. Target, address conventions and evidence

| Item | Value |
|---|---|
| Executable | `nbalive06.exe`, 32-bit PC PE |
| Image base | `0x00400000` |
| SHA-256 | `4ea37d103ee80cd43d26f5680d6e345dd7be92bfa1d3fa6d31cfa8857161e9dc` |
| Address convention | All eight-digit addresses below are image virtual addresses, not file offsets |
| Rebase | `RVA = VA - 0x00400000`; add the IDB's actual image base to that RVA |
| Names | Suggested descriptive IDA names; not recovered original PC symbols |
| Current verification | Retained executable SHA-256 matched; selected functions, instruction sites, globals, resource strings and embedded field records rechecked on 2026-11-18 |

Evidence labels:

- **E:** isolated routine behavior checked against original instructions by the previously delivered x86 emulation harness. This does not prove every lifecycle/caller.
- **S:** statically checked against the matching retained executable for this reference.
- **D:** documented in the retained executable research/validation package; details are described in its notes, with no claim of new in-game verification.
- **Unresolved:** insufficient evidence for a complete semantic name, formula or address. No address is invented to fill a gap.

Function-entry tables can be used for function names. Instruction-site tables are for labels/comments inside an existing function. Internal player field IDs, object offsets, vtable slot offsets and BIN file offsets are **different namespaces**; do not enter them as standalone executable addresses. Artificial `0x01000000`/`0x01800000` emulator fixture pointers are deliberately excluded.

## 2. Function-entry index

Names with `Partial`, `Slot` or `Consumer` intentionally describe the limited recovered behavior. Class ownership is descriptive unless the layout is independently established.

| VA | Suggested IDA name | Evidence | Behavior |
|---|---|---|---|
| `0x004D2BF0` | `PlayerContracts__GenerateCashResign` | E | Generate CASHRESIGN from overall, current annual salary, preferred term, total floor and Rand(3). |
| `0x004D6E20` | `PlayerEvolution__ScoreFssCategory` | S | Three rating minima and five position weights; 11-byte category record at this+0x265+11*category. |
| `0x004D70C0` | `PlayerEvolution__FssIndexToMask` | S | Convert native category index 0–7 into its SUPERSTAR bit; jump table at 0x004D7114. |
| `0x004D7140` | `PlayerEvolution__SplitFssMask` | S | Decode mask into offensive and defensive category indices; missing side starts at -1. |
| `0x004D7190` | `PlayerEvolution__ApplyFssDunkPackageChange` | S | For changed offensive category, write FSS-specific DUNKPACK (field 0x39). |
| `0x004F5E90` | `PlayerContracts__GenerateExpectationForPlayer` | D | Caller of 0x00654350; writes total expectation to CASH_TOTAL and output term to PREF_LEN. |
| `0x004F9810` | `PlayerEvolutionData__CtorLoadPlyrevol` | S | Request plyrevol resource; copy tuning data and initialize selector-to-player-field map. |
| `0x004F9910` | `PlayerEvolutionData__ScalarDeletingDtor` | S | Destructor/free wrapper using the same 0x00BA82B4 vtable. |
| `0x004F9B60` | `PlayerEvolution__EvaluateFss` | S | Score offense indices 0–5 and defense 6–7; retain eligible selections, choose best alternatives, write VALIDSSTAR, return recommended active mask. |
| `0x004F9D10` | `PlayerEvolution__UpdateFssPackageForMask` | S | Read current SUPERSTAR; decode old/new masks and update package when category changes. |
| `0x0051CB30` | `ContractUI__GetExpectedContractLength` | S | Resolve selected player and return field 0x50 (PREF_LEN). |
| `0x0051CB50` | `ContractUI__GetExpectedTotalSalary` | S | Get CASH_TOTAL; when requested years differ, signed integer divide by PREF_LEN before multiplying requested years. |
| `0x006347C0` | `GameRandom__RandLimit` | D | Update 32-bit state; extract 16 bits, multiply by limit, shift right 16. Validated consumers use 0..limit-1. |
| `0x0064DC30` | `DynastyContext__SetSlot08DC` | S | Store supplied pointer at this+0x8DC; semantic owner type is provisional. |
| `0x0064DC40` | `DynastyContext__SetCashData` | S | Store supplied pointer at this+0x8E0. |
| `0x0064DC50` | `CashData__RoundFloatX87` | S | FLD/FISTP float-to-integer helper; depends on x87 rounding mode. |
| `0x0064DC60` | `CashData__CtorLoadCashdata` | S | Request cashdata; copy 674 bytes into this+8; publish at context+0x8E0. |
| `0x0064DCD0` | `CashData__Dtor` | S | Restore vtable and clear context+0x8E0. |
| `0x0064DE30` | `CashData__CalculateAdjustedPercentage` | E | Rating bucket/remainder, position and age factors; subordinate to annual salary function. |
| `0x0064DEC0` | `CashData__CalculateAnnualExpectation` | E | Clamp age/experience/overall; interpolate annual amount between minimum and maximum. |
| `0x0064DF40` | `CashData__UpdateIsMinimumFromRating` | D | ISMINIMUM uses whether raw rating-matrix entry is zero, independently of final computed salary. |
| `0x0064DFE0` | `CashData__IsSalaryAtExperienceMinimum` | D | Compare supplied salary with experience-indexed minimum. |
| `0x0064E170` | `CashData__BuildSalarySchedule` | D | Arithmetic salary progression from total/term/signed raise; x87 rounding, shortfall correction, negative reversal. |
| `0x00650FE0` | `PlayerContracts__GetCashTotal` | S | Direct player field 0x4B getter; extra context argument does not change this wrapper into CASHRESIGN getter. |
| `0x00650FF0` | `PlayerContracts__GetCashTotalByIdentity` | S | Construct player-query object from identity; read CASH_TOTAL and destroy temporary. |
| `0x00651030` | `PlayerContracts__QualifiesForBirdRightsWithContext` | S | Require context argument zero, BIRDRIGHTS>=3 and matching TEAM. |
| `0x00651080` | `PlayerContracts__QualifiesForBirdRights` | S | BIRDRIGHTS>=3 and TEAM matches evaluated team. |
| `0x006510D0` | `PlayerContracts__QualifiesForBirdRightsByIdentity` | S | Temporary player-query variant of BIRDRIGHTS>=3 and TEAM match. |
| `0x00651120` | `PlayerContracts__SetBirdRights` | S | Field setter wrapper for 0x9F. |
| `0x00651140` | `PlayerContracts__SetCashRaise` | S | Field setter wrapper for 0x4C. |
| `0x00651160` | `PlayerContracts__SetCashResign` | E | Field setter wrapper for 0xA0; reached by emulated generator. |
| `0x00651180` | `PlayerContracts__SetCashTeam` | S | Field setter wrapper for 0x4F. |
| `0x006511A0` | `PlayerContracts__SetCashTotal` | S | Field setter wrapper for 0x4B. |
| `0x006511C0` | `PlayerContracts__SetCashYear` | S | Field setter wrapper for 0x4A. |
| `0x006511E0` | `PlayerContracts__SetLowballed` | S | Field setter wrapper for 0x52. |
| `0x00651200` | `PlayerContracts__SetMinTarget` | S | Field setter wrapper for 0x51. |
| `0x00651220` | `PlayerContracts__SetPreferredLength` | S | Field setter wrapper for 0x50. |
| `0x00651240` | `PlayerContracts__SetYearsLeft` | S | Field setter wrapper for 0x4E. |
| `0x00651260` | `PlayerContracts__SetYearsLong` | S | Field setter wrapper for 0x4D. |
| `0x00651940` | `TradeValueData__CtorLoadTradeval` | D | Copy 316 bytes into this+4, replace field-selector map and publish pointer at 0x00CB8BE4. |
| `0x00651A70` | `TradeValueData__CalculateOffDefTiers` | E | Position-selected rating sums; descending boundaries; output OFFVALUE and DEFVALUE tiers 0–17. |
| `0x00651B50` | `TradeValueData__InputToDecile` | S | Signed truncation of first input / 10; semantic units still unknown. |
| `0x00651B70` | `TradeValueData__GetDecileVectorValue` | S | Read this+0x11A+trunc(input/10), corresponding to BIN+0x116. |
| `0x00651B90` | `TradeValueData__GetDecisionThreshold` | D | 11x10 matrix, or separate special column when second index is 10. |
| `0x00651BD0` | `TradeValueData__GetDecisionColumn7` | D | Matrix column 7 for trunc(input/10). |
| `0x00654350` | `CashData__GenerateContractExpectation` | E | Generate preferred term and total expectation, including one-year minimum fast path. |
| `0x006559F0` | `PlayerContracts__AddCashTotal` | S | Read field 0x4B, add supplied delta, write it back. |
| `0x00655A10` | `PlayerContracts__AddCashYear` | S | Read field 0x4A, add supplied delta, write it back. |
| `0x00655A30` | `PlayerContracts__AddLowballed` | S | Read field 0x52, add supplied delta, write it back; distinct from lowball-status helper. |
| `0x00655A50` | `PlayerContracts__AddPreferredLength` | S | Read field 0x50, add supplied delta, write it back. |
| `0x00655A70` | `PlayerContracts__AddYearsLeft` | S | Read field 0x4E, add supplied delta, write it back. |
| `0x00655AB0` | `PlayerTrade__RecalculateAndStoreOffDef` | D | Use embedded TradeValueData at this+0x3E8; store output fields 0x57 and 0x58. |
| `0x00657670` | `TradeAI__DecisionConsumer` | D | Recovered trade decision consumer; includes inlined/random comparisons using decision matrix values. Full semantics unresolved. |
| `0x00658660` | `SigningAI__RecordLowballAndGetStatus` | S | If enabled, increment LOWBALLED; return 7 when counter>=3, otherwise 6. No increment when disabled. |
| `0x00660070` | `SigningAI__EvaluateOffer_Partial` | S | Offer evaluation containing MIN_TARGET, term mismatch, -10/-30 bands and lowball helper; full equation unresolved. |

### Calling-convention notes

The emulation harness calls `0x0064DEC0` with `ECX=CashData` and stack arguments `(position, age, experience, overall)`. It calls `0x00651A70` with `ECX=TradeValueData` and `(playerQuery, position, outOffTier, outDefTier)`. It calls `0x00654350` with `ECX=CashData` and `(position, age, experience, overall, outYears)`, returning total expectation in EAX. These are useful initial `__thiscall` models, not complete original class declarations.

The CASHRESIGN generator at `0x004D2BF0` receives the player-query pointer on the stack; it is not a method on the player object just because it reads player fields. The compact setters at `0x00651120`–`0x00651260` take a player-query pointer and value on the stack, replace the player argument with the field ID, then tail-jump through that query object's vtable `+0x30`.

## 3. Important instruction sites

| VA | Kind | Comment / use |
|---|---|---|
| `0x004D2C1B` | Call | `Rand(3)` inside CASHRESIGN generator |
| `0x004D2C85` | Call | Direct call to CASHRESIGN setter `0x00651160` |
| `0x004D6E36` | Address calculation | FSS category record: `this+0x265+11*category` |
| `0x004D6E4E` | Lookup | FSS rating selector translated through map at `this+0x339` |
| `0x004F9C67` | Indirect write | Power DUNKPACK override 18 |
| `0x004F9C80` | Indirect write | Highflyer DUNKPACK override 19 |
| `0x004F9C9A` | Indirect write | Outside Scorer DUNKPACK override 20 |
| `0x004F9CB4` | Indirect write | Inside Scorer DUNKPACK override 21 |
| `0x004F9CF6` | Indirect write | Store calculated eligibility in VALIDSSTAR, field 0xA5 |
| `0x0051CB4D` | Tail call | Read PREF_LEN in expected-length wrapper |
| `0x0051CB93` | Arithmetic | Signed divide CASH_TOTAL by PREF_LEN before requested-term multiplication |
| `0x0064DC7B` | Resource-name push | `cashdata` string |
| `0x0064DC99` | Copy setup | 0xA8 DWORD count |
| `0x0064DC9E` | Copy | 672-byte DWORD copy into object+8 |
| `0x0064DCA0` | Copy | Additional WORD: total 674 bytes |
| `0x0064DCBE` | Publication | Store CashData pointer at context+0x8E0 |
| `0x0065195C` | Resource-name push | `tradeval` string |
| `0x0065197E` | Copy setup | 0x4F DWORD count |
| `0x00651983` | Copy | 316-byte copy into TradeValueData+4 |
| `0x00651994` | Mapping block | Begin constructor-installed selector map; block ends before 0x00651A35 |
| `0x00651A37` | Global write | Publish TradeValueData pointer at 0x00CB8BE4 |
| `0x00651AF3` | Tier setup | Initialize offensive tier to 17 |
| `0x00651B19` | Tier setup | Initialize defensive tier to 17 |
| `0x00655602` | Field read setup | CASHRESIGN used in re-sign expectation context |
| `0x00655622` | Field read setup | PREF_LEN used to annualize expectation |
| `0x00655632` | Arithmetic | Signed total-expectation / preferred-term division |
| `0x00655ADB` | Indirect write | Store OFFVALUE (field 0x57) |
| `0x00655AE7` | Indirect write | Store DEFVALUE (field 0x58) |
| `0x0065867E` | Arithmetic | LOWBALLED increment |
| `0x00658690` | Comparison | LOWBALLED >= 3 changes result to status 7 |
| `0x0065D9AF` | Indirect write | One generation path stores MIN_TARGET=100; not a universal initialization rule |
| `0x0065E748` | Indirect read | MIN_TARGET |
| `0x0065E756` | Arithmetic | `100 - MIN_TARGET` |
| `0x0065FC73` | Indirect read | MIN_TARGET in another salary/offer construction path |
| `0x006601C1` | Indirect read | MIN_TARGET inside offer evaluation |
| `0x006603F6` | Comparison | Offer-quality band -10 |
| `0x006603FF` | Comparison | Offer-quality band -30 |
| `0x00660410` | Call | Offer evaluation calls lowball/status helper 0x00658660 |

## 4. Globals, vtables, strings and object layout

### Image addresses

| VA | Suggested name | Kind | Established meaning |
|---|---|---|---|
| `0x00CB2B08` | `g_DynastyContextPtr_ProjectName` | Pointer global | Context pointer used by CASHRESIGN/contract paths; original class name not established here |
| `0x00CB8BE4` | `g_TradeValueData` | Pointer global | Assigned by TradeValueData constructor |
| `0x00CB86B8` | `g_GameRandomState` | DWORD | RNG state updated by 0x006347C0 |
| `0x00CB86BC` | `g_GameRandomInitFlags` | Flags storage | Lazy initialization flag read/updated by RNG helper |
| `0x00CAF54C` | `g_ResourceAllocationOwner_ProjectName` | Pointer global | Loader/free paths use its +8 object and virtual free slot; full owner type unresolved |
| `0x00BCBD38` | `vtbl_CashData_ProjectName` | Vtable start | Constructor writes this address; first entry 0x00654310 |
| `0x00BCBFBC` | `vtbl_TradeValueData_ProjectName` | Vtable start | Constructor writes this address; first entry 0x00655B80 |
| `0x00BA82B4` | `vtbl_PlayerEvolutionData_ProjectName` | Vtable start | plyrevol constructor writes this address; first entry 0x004F9910 |
| `0x00BCBD2C` | `aCashdata` | ASCII string | `cashdata` |
| `0x00BCBFB0` | `aTradeval` | ASCII string | `tradeval` |
| `0x00BAD7CC` | `aPlyrevol` | ASCII string | `plyrevol` |
| `0x004D7114` | `jt_FssIndexToMask` | Jump table | Eight DWORD targets used by 0x004D70C0 |
| `0x00C3E198` | `PlayerFieldDesc_PLAYERID` | Field record | First record used in the retained player-schema scan, ID 4; full structure meaning beyond ID/name not assigned |

Vtable **starts** are established, but full table extents and complete method sets are not. In particular, the bytes after the first CashData vtable entry include ASCII data; do not turn adjacent text into function pointers.

### Relative offsets, not global addresses

| Owner | Offset | Meaning |
|---|---|---|
| Dynasty context | `+0x8DC` | Pointer used by contract code; exact class not established |
| Dynasty context | `+0x8E0` | CashData pointer |
| CashData | `+0x0` | Vtable pointer |
| CashData | `+0x4` | Constructor initializes to -1; full semantic meaning unresolved |
| CashData | `+0x8` | Start of copied cashdata payload |
| TradeValueData | `+0x0` | Vtable pointer |
| TradeValueData | `+0x4` | Start of copied tradeval payload |
| TradeValueData | `+0x4 / +0x28` | Offense / defense int16 threshold arrays |
| TradeValueData | `+0x4C / +0x7E` | Offense / defense selector profiles |
| TradeValueData | `+0xA1` | 11x10 decision matrix |
| TradeValueData | `+0x10F` | Special second-index-10 vector |
| TradeValueData | `+0x11A` | Additional first-input-decile vector |
| TradeValueData | `+0x128..+0x13E` | Constructor-written mapping region; BIN-relative +0x124..+0x13A |
| Player trade owner | `+0x3E8` | Embedded TradeValueData passed by 0x00655AB0 |
| Player evolution data | `+0x265` | Eight 11-byte FSS category records |
| FSS category record | `+0..+2` | Signed rating selectors, -1 sentinel |
| FSS category record | `+3..+5` | Three minimum rating bytes |
| FSS category record | `+6..+10` | Position weights C/PF/SF/SG/PG |
| Player evolution data | `+0x339` | Selector-to-player-field map |
| Player-query interface used by harness | vtable `+0x10` | Integer field getter in these call paths |
| Player-query interface used by harness | vtable `+0x30` | Integer field setter in these call paths |

Vtable slots are interface-specific. Another query/record interface can use different offsets for similar field operations.

## 5. Internal player field IDs and descriptor addresses

The matching EXE stores 24-byte descriptor records: a DWORD field ID, a 16-byte inline field name, then four additional bytes whose general meaning is not assigned here. In this table **record VA** points at the ID DWORD; the string address is record VA+4. IDs are not struct-member offsets and are not necessarily DBF physical column numbers.

| Record VA | Internal ID | Field |
|---|---|---|
| `0x00C3E198` | `0x04` (4) | `PLAYERID` |
| `0x00C3E1C8` | `0x06` (6) | `POSITION` |
| `0x00C3E1F8` | `0x08` (8) | `YEARSEXP` |
| `0x00C3E288` | `0x0E` (14) | `OVERALLRTG` |
| `0x00C3E2A0` | `0x0F` (15) | `PLAYRVALUE` |
| `0x00C3E2B8` | `0x10` (16) | `FGPBASE` |
| `0x00C3E2D0` | `0x11` (17) | `THREEPTBAS` |
| `0x00C3E2E8` | `0x12` (18) | `FTPBASE` |
| `0x00C3E300` | `0x13` (19) | `DNKABILITY` |
| `0x00C3E318` | `0x14` (20) | `STLABILITY` |
| `0x00C3E330` | `0x15` (21) | `BLKABILITY` |
| `0x00C3E348` | `0x16` (22) | `OREABILITY` |
| `0x00C3E360` | `0x17` (23) | `DREABILITY` |
| `0x00C3E378` | `0x18` (24) | `BALABILITY` |
| `0x00C3E390` | `0x19` (25) | `OFFABILITY` |
| `0x00C3E3A8` | `0x1A` (26) | `DEFABILITY` |
| `0x00C3E3C0` | `0x1B` (27) | `SPEED` |
| `0x00C3E3D8` | `0x1C` (28) | `QUICK` |
| `0x00C3E3F0` | `0x1D` (29) | `JUMP` |
| `0x00C3E408` | `0x1E` (30) | `DRIBBLE` |
| `0x00C3E420` | `0x1F` (31) | `DSTRENGTH` |
| `0x00C3E438` | `0x20` (32) | `DHARDY` |
| `0x00C3E450` | `0x21` (33) | `DSHOOTRANG` |
| `0x00C3E468` | `0x22` (34) | `FATIGUE` |
| `0x00C3E480` | `0x23` (35) | `INSIDESC` |
| `0x00C3E498` | `0x24` (36) | `THREEPTATT` |
| `0x00C3E4C8` | `0x26` (38) | `SCOREAREA` |
| `0x00C3E540` | `0x2B` (43) | `THREEPTSTY` |
| `0x00C3E570` | `0x2D` (45) | `TEAM` |
| `0x00C3E690` | `0x39` (57) | `DUNKPACK` |
| `0x00C3E7E0` | `0x47` (71) | `ROOKVALUE` |
| `0x00C3E7F8` | `0x48` (72) | `ROOKIERANK` |
| `0x00C3E810` | `0x49` (73) | `ROOKIERNK2` |
| `0x00C3E828` | `0x4A` (74) | `CASH_YEAR` |
| `0x00C3E840` | `0x4B` (75) | `CASH_TOTAL` |
| `0x00C3E858` | `0x4C` (76) | `CASH_RAISE` |
| `0x00C3E870` | `0x4D` (77) | `YEARS_LONG` |
| `0x00C3E888` | `0x4E` (78) | `YEARS_LEFT` |
| `0x00C3E8A0` | `0x4F` (79) | `CASH_TEAM` |
| `0x00C3E8B8` | `0x50` (80) | `PREF_LEN` |
| `0x00C3E8D0` | `0x51` (81) | `MIN_TARGET` |
| `0x00C3E8E8` | `0x52` (82) | `LOWBALLED` |
| `0x00C3E900` | `0x53` (83) | `ISMINIMUM` |
| `0x00C3E948` | `0x56` (86) | `SUPERSTAR` |
| `0x00C3F020` | `0x9F` (159) | `BIRDRIGHTS` |
| `0x00C3F038` | `0xA0` (160) | `CASHRESIGN` |
| `0x00C3F098` | `0xA4` (164) | `ISORIGSS` |
| `0x00C3F0B0` | `0xA5` (165) | `VALIDSSTAR` |
| `0x00C3F0C8` | `0xA6` (166) | `DFLTTEAM` |

## 6. Freestyle Superstar behavior

`SUPERSTAR` (0x56) stores active categories. `VALIDSSTAR` (0xA5) stores eligibility. `ISORIGSS` (0xA4) is original designation metadata; it is not the calculated eligibility mask.

Native category order is **not bit order**:

| Category index | Ability | Bit | Requirements | Position weights C/PF/SF/SG/PG |
|---|---|---|---|---|
| 0 | Highflyer | 0x04 | DNKABILITY>=85, JUMP>=85, SPEED>=75 | 50,90,100,100,59 |
| 1 | Playmaker | 0x01 | BALABILITY>=80, OFFABILITY>=81, DRIBBLE>=85 | 50,70,90,95,100 |
| 2 | Power | 0x20 | DNKABILITY>=85, DSTRENGTH>=85, DHARDY>=80 | 100,100,88,72,50 |
| 3 | Outside Scorer | 0x02 | FGPBASE>=80, OFFABILITY>=87, DRIBBLE>=80 | 50,75,100,100,100 |
| 4 | Inside Scorer | 0x40 | FGPBASE>=75, OFFABILITY>=85, INSIDESC>=80 | 100,95,95,85,65 |
| 5 | 3 Point Shooter | 0x08 | THREEPTBAS>=80, FGPBASE>=80, FTPBASE>=85 | 50,75,100,100,100 |
| 6 | Outside Stopper | 0x10 | STLABILITY>=80, QUICK>=85, DEFABILITY>=80 | 50,70,100,100,100 |
| 7 | Inside Stopper | 0x80 | BLKABILITY>=80, DEFABILITY>=80, DREABILITY>=80 | 100,100,88,70,55 |

For the retained tuning, a category failing any minimum has score zero. Otherwise:

```text
score = trunc(sum(rating[j] - minimum[j] + 1) * positionWeight / 100)
```

Evaluation chooses offense among indices 0–5 and defense among 6–7; strict score improvements determine replacement, so tie order matters. Positive-score categories contribute their bit to VALIDSSTAR. This evaluator returns the recommended active mask; the VALIDSSTAR write is directly visible inside it. Do not rename that write as SUPERSTAR.

DUNKPACK is a combined dunk/layup package. FSS overrides are Power=18, Highflyer=19, Outside Scorer=20 and Inside Scorer=21. Studio's choice to preserve an intentional disabled mask is an editor policy; it is not proof that every native engine path preserves it. Restoration of the pre-FSS DUNKPACK on disable remains unresolved.

## 7. Salary data and generated expectation

### cashdata.bin layout

Supplied file: **673 bytes**. Native constructor copies **674** bytes to object+8. The source buffer's extra padding byte is not characterized; the decoder reads the 673 supplied bytes.

| BIN offset | Length | Structure |
|---|---:|---|
| 0x000 | 44 | 11 pairs: uint16 minimum, uint16 maximum |
| 0x02C | 2 | Raw 49500; semantic consumer unresolved |
| 0x02E | 2 | Raw 500; semantic consumer unresolved |
| 0x030 | 5 | Position percentages; supplied values all 100 |
| 0x035 | 220 | 11 experience rows x 20 overall buckets |
| 0x111 | 220 | 11 experience rows x 20 age factors |
| 0x1ED | 180 | 20 age rows x 3 rating groups x 3 term-bucket weights |

### Minimum / maximum table

| Clamped YEARSEXP | Minimum | Maximum |
|---:|---:|---:|
| 0 | 385 | 5000 |
| 1 | 620 | 5000 |
| 2 | 695 | 10960 |
| 3 | 720 | 10960 |
| 4 | 745 | 10960 |
| 5 | 807 | 10960 |
| 6 | 870 | 10960 |
| 7 | 932 | 13152 |
| 8 | 995 | 13152 |
| 9 | 1000 | 13152 |
| 10 | 1100 | 15132 |

These are integer game salary units; thousands-of-dollars interpretation belongs to display convention. **The confirmed initializer is the raw BIN copy at 0x0064DC9E/0x0064DCA0.** No separate hardcoded/default table initializer or authoring pipeline has been found.

### Annual baseline: 0x0064DEC0 → 0x0064DE30

1. Clamp age to 18–37 and YEARSEXP to 0–10.
2. Clamp overall to 0–99. Bucket is overall//5; remainder is overall%5.
3. Read rating matrix[experience][bucket]. Add remainder only when `0 < rawPercentage < 95`.
4. Apply position percentage with integer division by 100.
5. Apply age factor with integer division by 100.
6. `annual = minimum + trunc((maximum-minimum)*adjustedPercentage/100)`.

Preserve truncation at every stage. The supplied position percentages happen to be neutral; this is data, not a reason to remove that stage. The ISMINIMUM path checks **raw rating-table entry == 0**, not whether the computed salary happens to equal minimum.

### Preferred term and total: 0x00654350

A zero raw rating entry returns a one-year minimum without RNG draws. Otherwise:

- Overall below 51 uses group 0; 51–75 group 1; 76+ group 2.
- Three weights correspond to 1–2, 3–4 and 5–6 years.
- First draw is Rand(100). Advance while `draw > currentWeight`, subtracting the weight. Equality stays in the current bucket.
- Second Rand(100) chooses one of the two lengths: `floor(draw/50) + [1,3,5][bucket]`.
- Each year contributes `floor(annualBaseline*(95+Rand(5))/100)` to the generated total.

The caller writes the returned total to CASH_TOTAL and the term to PREF_LEN. These are generated expectations, not proof of acceptance of a real offer. The supplied age-29 / overall-51–75 term weights are `[35,45,25]`, totaling 105. Do not normalize them to 100 or replace the native comparison with a generic weighted-choice routine.

### CASH_RAISE schedule: 0x0064E170

Ignoring x87 conversion details:

```text
r = abs(CASH_RAISE) / 100
native 11% float input is specially substituted with 10.5%
firstYear = total / (years + r*years*(years-1)/2)
increment = firstYear*r
year[i] = rounded(firstYear + i*increment)
```

This is arithmetic progression, not annual compounding. The visible shortfall loop adds units from the first year, cycling across the schedule. Negative CASH_RAISE reverses the schedule and negates the increment. A symmetric overshoot-subtraction loop was not found, so the older handout's unconditional claim that every schedule sums exactly to CASH_TOTAL is too strong. Historical league-rule rationale for the 11→10.5 substitution remains unresolved. This x87 schedule routine was statically inspected, not included in the integer emulation case counts.

## 8. CASHRESIGN: recovered generation and distinct consumers

At `0x004D2BF0`, with `r=Rand(3)` (0,1,2):

| OVERALLRTG | Percentage |
|---|---|
| 91–99 | 108+r |
| 81–90 | 105+r |
| 71–80 | 102+r |
| 40–70 | 99+r |
| 0–39 | 90-r |

For ordinary nonnegative salary inputs:

```text
adjustedAnnual = floor(CASH_YEAR * percentage / 100)
candidateTotal = adjustedAnnual * PREF_LEN
CASHRESIGN = max(CASH_TOTAL, candidateTotal)
```

Truncation occurs before multiplying by PREF_LEN. CASHRESIGN in this path is a **total**, not an annual salary. The floor at CASH_TOTAL can collapse all three outcomes to one value.

The direct call at `0x004D2C85` reaches setter `0x00651160`. The retained scan found this one direct relative-call site for that setter; this does not rule out indirect, inlined or alternative writes. Lifecycle and regeneration triggers remain incomplete.

The re-sign consumer around `0x00655602` can select CASHRESIGN, then divides by PREF_LEN at `0x00655632`. The generic getter `0x00650FE0`, however, reads CASH_TOTAL. Keep these paths distinct when naming functions.

## 9. MIN_TARGET, LOWBALLED and Bird rights

- MIN_TARGET is not a dollar amount. Signing AI uses `100-MIN_TARGET`, explicitly visible at `0x0065E756`.
- MIN_TARGET is also read in other offer/salary paths, including `0x0065FC73` and `0x006601C1`. A universal single-equation interpretation is still unverified.
- `SigningAI__RecordLowballAndGetStatus` at `0x00658660` increments LOWBALLED when its flag is true. It returns status 7 once the count reaches 3; otherwise status 6. Exact localized status names are not assigned here.
- `PlayerContracts__AddLowballed` at `0x00655A30` is a separate generic add-delta operation. LOWBALLED is a counter, not a Boolean.
- Offer evaluator `0x00660070` contains term mismatch and negative quality comparisons -10/-30, then calls the status helper at `0x00660410`. Inputs, penalties and all state gates have not been fully reconciled into an exact offer/acceptance equation.
- Bird-right checks require BIRDRIGHTS>=3 and current TEAM matching the evaluated team. `0x00651030` also requires its extra context argument to be zero. BIRDRIGHTS behaves as a service counter, not a Boolean. Increment/reset lifecycle paths are not exhaustively mapped here.

## 10. tradeval.bin and OFFVALUE / DEFVALUE

### Corrected layout

Supplied file is **395 bytes**. Constructor copies only **316 bytes** into object+4.

| BIN offset | Length | Structure |
|---|---:|---|
| 0x000 | 36 | 18 signed int16 offensive thresholds |
| 0x024 | 36 | 18 signed int16 defensive thresholds |
| 0x048 | 50 | 5 x 10 signed offensive selector bytes |
| 0x07A | 35 | 5 x 7 signed defensive selector bytes |
| 0x09D | 110 | 11 x 10 decision matrix |
| 0x10B | 11 | Separate vector for second input == 10 |
| 0x116 | 11 | Additional first-input-decile vector |
| 0x121 | 27 | Remaining copied region, including overwritten selector map |
| 0x13C | 79 | Not copied by this constructor; other possible consumers not excluded |

Constructor replaces BIN-relative bytes 0x124..0x13A in memory, without editing the file. Do not treat those original file bytes as active tuning in this path.

Actual thresholds in the supplied Live 06 BIN:

```text
Offense: 795 760 725 690 655 620 585 550 515 480 445 410 375 340 305 270 235 200
Defense: 450 434 418 403 387 372 356 341 325 310 294 279 263 248 232 217 201 186
```

The older handout's ascending offense 500..1400 / defense 300..750 table is **not the supplied tradeval.bin**. It must not be used to annotate this native BIN path.

### Rating selection and tiers

Positions: C=0, PF=1, SF=2, SG=3, PG=4. Every offensive profile uses FGPBASE, THREEPTBAS, FTPBASE, INSIDESC, BALABILITY, DRIBBLE, OFFABILITY and DNKABILITY, plus:

| Positions | Other offense ratings | Defense ratings |
|---|---|---|
| C/PF | DSTRENGTH, DREABILITY | DSTRENGTH, DREABILITY, STLABILITY, BLKABILITY, DEFABILITY, SPEED |
| SF/SG/PG | QUICK, SPEED | QUICK, DREABILITY, STLABILITY, BLKABILITY, DEFABILITY, SPEED |

The seventh defensive slot is -1 / 0xFF and skipped. The big-man offensive profile really uses **defensive rebound**; do not substitute OREABILITY based on basketball expectations.

`0x00651A70` sums selected ratings directly. Tier starts at 17 and decreases while the sum is below each descending threshold. Only the first **17** entries are tested; the 18th is loaded but not tested as a boundary. Equality meets the boundary. `0x00655AB0` writes the resulting OFFVALUE/DEFVALUE fields.

### Constructor selector map

This table describes selector numbers in the BIN, not internal field IDs:

| Selector | Rating field |
|---:|---|
| 7 | FGPBASE |
| 8 | THREEPTBAS |
| 9 | FTPBASE |
| 10 | INSIDESC |
| 11 | DNKABILITY |
| 12 | STLABILITY |
| 13 | BLKABILITY |
| 14 | DEFABILITY |
| 15 | DREABILITY |
| 16 | DREABILITY |
| 17 | BALABILITY |
| 18 | OFFABILITY |
| 19 | DRIBBLE |
| 20 | QUICK |
| 21 | JUMP |
| 22 | DSTRENGTH |
| 23 | SPEED |
| 24 | FATIGUE |
| 25 | DHARDY |

The duplicate DREABILITY mapping at selectors 15/16 is retained from the code. Do not silently change selector 15 into OREABILITY.

### Decision matrix

`0x00651B90` computes `matrix[trunc(firstInput/10)][secondInput]`. When secondInput==10, it uses the separate vector. `0x00651BD0` reads column 7; `0x00651B70` reads the additional decile vector. Recovered consumer `0x00657670` includes random threshold comparisons.

The exact first-input units, team-state semantics and every decision outcome remain unresolved. “Trade acceptance”, “draft pick value” and “position scarcity” should not be assigned to individual arrays without further evidence. Earlier research also recovered elite-tier emphasis 14→16, 15→19, 16→23 and 17→37; a securely retained entry address for that helper is not supplied here.

### Relationship to offdefinit / offdeflist

The inspected **2005** executable directly consumes offdefinit/offdeflist with weighted sums and ascending thresholds. The verified **06** path consumes tradeval.bin with selector sums and descending thresholds. This establishes different native calculation paths, not that the 06 BIN was generated from those DBFs, not that a runtime exporter exists, and not that every 06 DBF consumer is absent.

The following addresses are **2005-only comparison evidence**, deliberately excluded from the Live 06 function index:

| 2005 VA | Meaning |
|---|---|
| 0x00646980 | DBF-backed valuation loader |
| 0x00646AE0 | Weighted rating loop |
| 0x00BE26B8 | 20-rating field-ID array |
| 0x00646B7A / 0x00646B84 | RAWOFFVAL / RAWDEFVAL writes |
| 0x00646BD9 / 0x00646BE5 | OFFVALUE / DEFVALUE writes |
| 0x0063F1EB..0x0063F210 | cashdata loading/copy sites |

Do not apply these 2005 addresses, or 2005 field IDs RAWOFFVAL=0x5A/RAWDEFVAL=0x5B/OFFVALUE=0x5C/DEFVALUE=0x5D, to a Live 06 IDB.

## 11. Derived fields / Create Player: known behavior and remaining address gaps

Retained project notes name the CreatePlayerContainer operations `CalculateShootingRange`, `Calculate3ptStyle`, `Calculate3ptAttemptFrequency`, `CalculateDunkPackage`, `CalculateScoringArea` and `SetTemplate`, with synchronized player/appearance/face working records and save/revert behavior. Those class/method names were useful architectural references, including symbol/type material from another platform. **A verified PC06 entry-address map for those named methods was not retained in the recovered sources.** They are not assigned speculative addresses here.

The Studio implementation contains derived calculations for DSHOOTRANG, THREEPTATT, THREEPTSTY, DUNKPACK, SCOREAREA and OVERALLRTG/PLAYRVALUE. Implementation names are not original PC symbols. Their internal field IDs and descriptor addresses are indexed in section 5. Known UI/default behavior should not be confused with a newly identified callable engine method.

Other confirmed field meanings useful as comments:

- AUDIONICK: nickname-related PA/audio behavior.
- THREEPTSTY: three-point shootout animation/style, not a shooting rating.
- ROOKVALUE: generated-rookie value/development field.
- ROOKIERANK/ROOKIERNK2: paired rookie-rank values; distinction between both remains unresolved.
- DFLTTEAM: separate from current TEAM and ORIGTEAM; exact Dynasty consumer remains unresolved.
- FACEID: created-player face identifier; originals use -1. It belongs to appearance schema, not the player field-ID table above.
- Live 06 appearance AGE is a created-player appearance field; salary age diagnostics use calendar age from BIRTHDATE and a valuation date, not appearance.AGE.

## 12. Other external tuning found in this project

| File | Supplied size | Retained interpretation |
|---|---:|---|
| primacy.bin | 174 | Primacy tuning / serialized PrimacyData; full consumer address map not retained here |
| lineups.bin | 1920 | 120 x 16-byte lineup preference records; all semantic fields not decoded |
| offseasn.bin | 2232 | Offseason/generation/aging/retirement tuning; incomplete |
| plyrevol.bin | 824 | Player evolution including recovered FSS rules; loader 0x004F9810 |
| nbastaff.bin | 1352 | Staff/coach Dynasty tuning; incomplete |

No verified simulation/3D injury-generation entry points were recovered by this pass. These remain research targets rather than completed findings.

## 13. Validation, corrections and research limits

Previously delivered instruction-level validation results:

| Isolated native behavior | Cases matched |
|---|---:|
| Annual salary 0x0064DEC0 → 0x0064DE30 | 2310 |
| Trade tiers 0x00651A70 | 1000 |
| Contract expectation 0x00654350 | 3600 |
| CASHRESIGN 0x004D2BF0 and setter 0x00651160 | 1080 |

These are historical harness results retained in the packages; the full emulation suite was not rerun merely to generate this Markdown. Current checking used the matching executable and static instruction/data inspection. No in-game Dynasty acceptance test is claimed.

Corrections carried forward over the older v0.0.32+ handout:

1. Use actual descending tradeval thresholds; do not substitute its ascending DBF table.
2. 06 selector sums differ from the 2005 weighted DBF calculation; generation relationship remains unknown.
3. tradeval constructor consumes 316 bytes, not all 395.
4. CASHRESIGN generation is decoded, while its complete lifecycle is still incomplete.
5. Salary min/max rows are initialized by a BIN copy; a distinct hardcoded initializer was not found.
6. Salary schedule shortfall correction does not establish exact totals for every possible input.
7. Generic expected-total UI getter uses CASH_TOTAL; re-sign annualization can use CASHRESIGN elsewhere.
8. PC field IDs, BIN selectors, native FSS indices and FSS masks must remain separate.

Remaining priorities: exact MIN_TARGET/offer acceptance equation; all CASHRESIGN triggers; trade matrix semantics and remaining BIN consumers; authoring relationship to offdef DBFs; verified PC entries for Create Player derived calculators; injury generation/healing and broader offseason progression.

## 14. Source provenance

- `NBALiveCreationStudio_v0.0.32plus_Findings_Handout_REISSUED(1).docx`: earlier project consolidation. Superseded where corrections are explicit above.
- `Live06_Post032_Tuning_Research_v01.zip`: `RESEARCH_CONTINUATION.md`, decoder, decoded tuning and instruction-emulation validation harness/results.
- `NBALiveCreationStudio_v0.0.36.zip`: `RESEARCH_v033.md`, `src/Live06Tuning.cpp`, `src/AutoCalc.cpp`, and validation scripts/results. Includes later CASHRESIGN recovery and separate 2005 comparison.
- Retained matching `nbalive06.exe`: SHA-256 verified and selected code/data directly rechecked for this reference. No executable bytes are redistributed in the deliverable.

| Research input | SHA-256 |
|---|---|
| Live 06 tradeval.bin | `c9142198a635f1ab88f4169e9504f1422fad3a524f7979c921cdc36391734cb2` |
| Live 06 cashdata.bin | `9fbb6ab9a28209c796a399860ff26ee335a463194bec213a5cd6fe597b979221` |
| Comparison-only Live 2005 EXE | `af79f88ec7c18ef18d60bbc1965f64a0237ab11385b7d1fb2cfa1abb369ea74b` |

For manual IDA entry, start with the function-entry index, then add data names and instruction comments. Retain existing trustworthy symbols where they already identify the same function more precisely. This reference makes no changes to an IDB or game file.


---

# Appendix C — Live 06 external BIN decode report

# NBA Live 06 External BIN Decode Report

**Scope:** `cashdata.bin`, `tradeval.bin`, `primacy.bin`, `lineups.bin`, `offseasn.bin`, `plyrevol.bin`, `nbastaff.bin` supplied in `bin_files.zip`.

**PC executable used for verification:** `nbalive06.exe` 9,113,600 bytes, SHA-256 `4ea37d103ee80cd43d26f5680d6e345dd7be92bfa1d3fa6d31cfa8857161e9dc`.

This report distinguishes three levels:

- **Native-confirmed:** exact PC loader/consumer behavior is visible in `nbalive06.exe`.
- **Structurally decoded:** record boundaries/types are recovered and values can be edited safely, but one or more original EA semantic labels are unavailable.
- **Inferred:** behavior is strongly indicated by values/call context but is deliberately not presented as an official EA field name.

## 1. Status summary

| File | Size | Structural decode | Semantic decode | Main use |
|---|---:|---|---|---|
| `cashdata.bin` | 673 | High | High, with 2 unlabeled u16s | Dynasty salary / contract expectations |
| `tradeval.bin` | 395 | High for primary 316-byte consumer | High for tiering/selectors; matrix axes partly unresolved | Trade valuation / CPU trade AI |
| `primacy.bin` | 174 | **Complete** | **Complete enough for editor** | Primacy distribution and rating weights |
| `lineups.bin` | 1920 | **Complete** | Seven official orders + one PC-only defensive group inferred | CPU roster ordering / lineup preferences |
| `offseasn.bin` | 2232 | High | High for generation/age blocks; final 15 bytes unlabeled | Rookie/offseason generation, aging, profile envelopes |
| `plyrevol.bin` | 824 | High for active consumers | FSS complete; several evolution probability blocks structurally decoded but unlabeled | Player evolution + FSS eligibility |
| `nbastaff.bin` | 1352 | High for active scoring regions | Three staff-category branches confirmed; numeric category-to-name assignment still unresolved | Coach/trainer/scout Dynasty scoring/budget logic |

The important distinction is that **all seven files now have executable-backed structure/consumer maps**. A few internal arrays still lack their original EA authoring names; those are marked explicitly rather than guessed.

---

## 2. `primacy.bin` — 174 bytes — complete

PC loader: `0x004E9A50` (resource name `primacy`). It copies exactly `0xAE` bytes. The file is a direct serialization of `PrimacyData`:

```cpp
struct PrimacyData { // 0xAE
    uint16_t primacyTotals[8];       // 0x00
    uint16_t starterPercents[8];     // 0x10
    uint8_t  benchPercents[8][10];   // 0x20
    uint8_t  ratingIds[5][4];        // 0x70
    uint16_t ratingMods[5][4];       // 0x84
    uint8_t  oneRatingPerHit;        // 0xAC
    uint8_t  starterSpreadByFive;    // 0xAD
};
```

### Values

`primacyTotals`:

`525, 470, 440, 400, 360, 320, 280, 260`

`starterPercents`: eight copies of `50`.

`benchPercents`:

```text
0: 6 5 4 3 3 2 2 2 2 1
1: 5 5 4 4 3 3 3 2 1 0
2: 5 5 5 4 4 4 4 3 0 0
3: 5 5 5 4 4 4 4 0 0 0
4: 5 5 5 5 5 5 0 0 0 0
5: 5 5 5 5 5 0 0 0 0 0
6: 5 4 3 2 0 0 0 0 0 0
7: 5 4 3 0 0 0 0 0 0 0
```

Position rating weighting (C/PF/SF/SG/PG):

| Pos | Ratings | Modifiers |
|---|---|---|
| C | Inside Scoring, FG, Strength, Off. Awareness | 150, 50, 50, 125 |
| PF | Inside Scoring, FG, 3PT, FT | 150, 75, 50, 100 |
| SF | FG, Inside Scoring, 3PT, FT | 125, 75, 75, 100 |
| SG | 3PT, FG, Inside Scoring, FT | 100, 100, 75, 100 |
| PG | 3PT, FG, Ball/Passing, Dribble | 75, 125, 100, 75 |

Flags: `oneRatingPerHit=0`, `starterSpreadByFive=0`.

This file is safe to expose as a structured editor.

---

## 3. `lineups.bin` — 1920 bytes — complete structure

PC loader: `0x004EA0A0`. Exact copy: 1920 bytes = **120 records × 16 bytes**.

```cpp
struct ratingCheck {
    int8_t ratingId;
    int8_t ratingPct;
};

struct LineupPref { // 0x10
    int8_t benchIndex;
    int8_t prefPos;
    int8_t secondPos;
    int8_t secondPenalty;
    ratingCheck ratingMods[3];
    int8_t padding[6];
};
```

There are **8 groups × 15 roster slots** on PC.

Known official order enum names:

0. `ORDER_OPTIMAL`
1. `ORDER_3_POINT`
2. `ORDER_FAST_MAN`
3. `ORDER_BIG_MAN`
4. `ORDER_FREE_THROW`
5. `ORDER_12TH_MAN`
6. `ORDER_RELATIVE`
7. PC-only eighth group; no matching official string found. Its weights are unambiguously defense-oriented, so the decoder calls it `PC_EXTRA_DEFENSE_INFERRED` rather than inventing an EA enum.

### Rating selector namespace, confirmed from PC function `0x004C3FB0`

| ID | Meaning |
|---:|---|
| 4 | Height |
| 5 | Weight |
| 6 | Overall |
| 7 | FGPBASE |
| 8 | THREEPTBAS |
| 9 | FTPBASE |
| 10 | INSIDESC |
| 11 | DNKABILITY |
| 12 | STLABILITY |
| 13 | BLKABILITY |
| 14 | DEFABILITY |
| 15 | OREABILITY |
| 16 | DREABILITY |
| 17 | BALABILITY |
| 18 | OFFABILITY |
| 19 | DRIBBLE |
| 20 | QUICK |
| 21 | JUMP |
| 22 | DSTRENGTH |
| 23 | SPEED |
| 24 | FATIGUE |
| 25 | DHARDY |

The included JSON decoder emits all 120 records with resolved rating names.

---

## 4. `offseasn.bin` — 2232 bytes — PC layout recovered

PC loader: `0x004F5960`, resource `offseasn`.

The loader copies **2235 bytes** from the padded resource buffer into the runtime object even though the supplied file is 2232 bytes. It then overwrites the runtime field-map region starting at object `+0x8A7` (file-equivalent `0x8A3`). Therefore the supplied ASCII-looking tail from file `0x8A3` onward is an authoring placeholder in this constructor path.

### PC layout

| File offset | Size | Decode |
|---:|---:|---|
| `0x000` | 25 | `consecTable[5][5]` |
| `0x019` | 10 | `varianceTable[5][2]` |
| `0x023` | 35 | `zonePosTable[7][5]` |
| `0x046` | 7 | `zonePickTable[7]` |
| `0x04D` | 35 | `skinToneTable[7][5]` |
| `0x070` | 1428 | **21 × RatingProfile (0x44)** |
| `0x604` | 170 | **5 × PC AttribProfile (0x22)** |
| `0x6AE` | 6 | `initialAgePct[6]` |
| `0x6B4` | 480 | **20 × AgeProfile (0x18)** |
| `0x894` | 15 | active final probability table, exact EA label unresolved |
| `0x8A3` | 21 | supplied placeholder bytes overwritten by constructor map |

This is an important PC-vs-PS2 correction. The PS2 type data describes 20 RatingProfiles and 33-byte AttribProfiles. The PC file proves **21 RatingProfiles** and **34-byte AttribProfiles**.

### Common generation tables

`consecTable`:

```text
10 25 50 75 100
15 30 50 75 100
20 40 60 80 100
20 45 70 85 100
15 40 70 90 100
```

`varianceTable`:

```text
60 100
55 100
50 100
45 100
40 100
```

`zonePickTable`: `17,34,51,68,83,91,100`.

`initialAgePct`: `0,15,35,63,96,100`.

### RatingProfile — exact shared concept

```cpp
struct RatingProfile { // 0x44
    uint8_t posMaxMin[5][2];
    uint8_t initRanges[5][3];
    int8_t  envelopeMods[25];
    uint8_t envelopeRanges[9][2];
};
```

PC contains 21 of these.

### PC AttribProfile — recovered from exact boundaries/consumer

Each position has a 34-byte record. The first 13 bytes retain the recognizable physical-generation layout and the PC record has 21 value-mod bytes:

```text
+0 maxHeight
+1 minHeight
+2 maxWeight
+3 minWeight
+4..+6 heightPct[3]
+7..+12 weightPct[3][2]
+13..+33 valueMods[21]
```

Physical bounds by position:

| Pos | Height max/min | Weight max/min |
|---|---|---|
| C | 89 / 80 | 215 / 115 |
| PF | 86 / 77 | 190 / 90 |
| SF | 85 / 76 | 175 / 75 |
| SG | 79 / 70 | 150 / 70 |
| PG | 78 / 66 | 140 / 55 |

### AgeProfile

PC consumer `0x004F5AA0` proves 24-byte stride at runtime offset `+0x6B8`, i.e. file `0x6B4`:

```cpp
struct AgeProfile { // 0x18
    uint8_t initialEnvPct[9];
    uint8_t envModPct[3][5];
};
```

Twenty records are present.

### Runtime DB field map

The constructor replaces the supplied tail with these field IDs:

`10 11 12 23 13 14 15 1A 16 17 18 19 1E 1C 1D 1F 1B 22 20 24 9D 59 6E 83`

The first 21 include the core player ratings plus `LEARNING (0x9D)`; the final IDs are additional offseason-state/stat fields. The decoder preserves them by numeric ID when a public DBF name is not yet assigned.

### Remaining unresolved item

Only the **15 active bytes at `0x894..0x8A2`** lack an exact PC authoring label. Their values are:

`12,15,20,25,28,20,20,20,20,20,30,25,20,20,5`

They are probability-like and sit where the PS2 structure has retirement/growth tables, but the PC layout is materially different, so the report does not call them retirement/growth without a direct PC consumer proof.

---

## 5. `plyrevol.bin` — 824 bytes — FSS complete, evolution blocks mapped

PC loader: `0x004F9810`, resource `plyrevol`.

The constructor copies 848 bytes from the padded resource buffer even though the supplied file is 824 bytes, then writes a runtime selector map at object `+0x33C`. The decoder never fabricates the missing padding bytes.

### FSS block — fully decoded

File `0x261`, 8 records × 11 bytes:

```text
3 selector IDs
3 minimum ratings
5 position weights (C/PF/SF/SG/PG)
```

| Category | Bit | Requirements | Weights C/PF/SF/SG/PG |
|---|---:|---|---|
| Highflyer | 4 | Dunk 85, Jump 85, Speed 75 | 50/90/100/100/59 |
| Playmaker | 1 | BAL 80, OFF 81, Dribble 85 | 50/70/90/95/100 |
| Power | 32 | Dunk 85, Strength 85, Hardiness 80 | 100/100/88/72/50 |
| Outside Scorer | 2 | FG 80, OFF 87, Dribble 80 | 50/75/100/100/100 |
| Inside Scorer | 64 | FG 75, OFF 85, Inside 80 | 100/95/95/85/65 |
| 3 Point Shooter | 8 | 3PT 80, FG 80, FT 85 | 50/75/100/100/100 |
| Outside Stopper | 16 | Steal 80, Quick 85, DEF 80 | 50/70/100/100/100 |
| Inside Stopper | 128 | Block 80, DEF 80, DREB 80 | 100/100/88/70/55 |

Native score routine: if all minima pass, sum `(rating-min+1)*positionWeight/100` with native integer truncation.

### Other active evolution blocks

The following offsets are directly consumed by PC functions:

| File offset | Data | Consumer behavior |
|---:|---|---|
| `0x0BE` | 6 thresholds: `71,75,78,80,82,84` | maps an input into 0..6 category (`0x004F99A0`) |
| `0x0C4` | 5 thresholds: `80,100,125,150,180` | categorizes a value after subtracting 100 / capping at 255 (`0x004F99D0`) |
| `0x192` area | probability matrix | age 34..40 probability test (`0x004F9AA0`) |
| `0x20F..0x214` | thresholds `76,78,80,82,84,86` | 1..6 category used by young-player probability logic |
| `0x215` | 5×7 probability matrix | age 18..22 × category (`0x004F9B00`) |
| `0x238` | thresholds `58,68,78,90` | 4-way value category (`0x004F9940`) |
| `0x25F` | hard threshold `43` | immediate acceptance path in `0x004F9AA0` |
| `0x2D7` region | age/value distributions | used by `0x004F9A10` |
| `0x2F5` | signed age modifiers | ages 18..40 in 2-year buckets |
| `0x307..` | comparison coefficients | player-difference scoring in `0x004FA020` |

The signed age modifiers at `0x2F5` are:

`+8,+6,+4,+2,0,0,0,0,-2,-4,-6,-10`

### WORKETHC evolution proved

`WORKETHC` is PC player field `0x9E`. A caller at `0x0057F1D6` reads `WORKETHC`, passes player age plus that state into `0x004F9A10`, and writes the result back to field `0x9E` when it changes.

Thus `plyrevol.bin` is not merely FSS data: it directly drives **age-dependent work-ethic/player-evolution state**.

### Player-comparison/evolution coefficients

`0x004FA020` compares two players across rating fields plus `SPEED`, `WORKETHC`, and `SUPERSTAR`, weighting differences by coefficients in the `0x30B..0x30E` region. This is a native-confirmed consumer, although the high-level EA name of the resulting metric has not been recovered.

---

## 6. `nbastaff.bin` — 1352 bytes — staff scoring system mapped

PC loader: `0x004F7B20`, resource `nbastaff`.

The constructor copies **1396 bytes** from the padded resource buffer, then creates two runtime lookup maps after the supplied file.

The executable exposes the staff concepts:

- `STAFFCAT_COACH`
- `STAFFCAT_TRAINER`
- `STAFFCAT_SCOUT`
- `STAFF_TRAINING`
- `STAFF_RATING_ID`
- `STAFF_RATING_LAYER`
- `STAFF_CASH_VALS`
- staff expected salary/contract and team staff budget fields

### Three category scoring branches

PC function `0x004F7CC0` branches on a category value `0/1/2` and evaluates different BIN regions through common interpolation helper `0x004D5650`.

The branch regions are:

**Category 0**
- base coefficients at object `+0x54,+0x55,+0x56` (file `0x50..0x52`)
- curve tables at object `+0x57,+0x61,+0x6B`
- optional 13-byte-stride table at object `+0xC2` (file `0xBE`)

**Category 1**
- base coefficient at object `+0x221` (file `0x21D`)
- curve at object `+0x222`
- optional extras at object `+0x25E,+0x25F,+0x260`

**Category 2**
- base coefficients at object `+0x331,+0x332,+0x333` (file `0x32D..0x32F`)
- curves at object `+0x334,+0x33E,+0x348`
- optional table at object `+0x3FB` (file `0x3F7`)

All three ultimately contribute to a normalized staff score.

The executable's category names are known, but a direct proof that numeric branch `0/1/2` equals a particular Coach/Trainer/Scout ordering has not yet been found. The decoder therefore keeps neutral names `category0/1/2` instead of risking a swapped label.

### Staff cash/allocation routine

`0x004F7E90`:

1. calls `Rand(10)`;
2. indexes a three-value percentage row around object `+0x49D` (file near `0x499`);
3. applies those percentages to an input cash/budget total;
4. clamps each generated amount against existing minima;
5. distributes any shortfall until the three outputs add up to the requested total.

This is strongly tied to the staff cash/budget system exposed by the nearby `STAFF_CASH_VALS`/team-staff-budget services.

### Constructor-generated field maps

Map 1 (20 entries) maps staff scoring to player rating fields and ends with `FF` sentinel:

`10 11 12 23 13 19 1E 18 14 15 17 16 1A 1C 1D 1F 1B 22 20 FF`

Map 2 is a separate 19-entry lookup namespace:

`09 0A 0B 18 0C 12 17 11 0D 0E 10 0F 13 15 16 00 14 00 00`

These are constructed by the EXE, not read from the supplied file.

---

## 7. `cashdata.bin` — corrected retained decode

The existing post-v0.32 research remains valid with these boundaries:

- `0x000`: 11 × `(minSalary,maxSalary)` uint16 pairs
- `0x02C`: unlabeled u16 `49500`
- `0x02E`: unlabeled u16 `500`
- `0x030`: five position percentages
- `0x035`: 11×20 experience/overall matrix
- `0x111`: 11×20 experience/age factor matrix
- `0x1ED`: 20 age rows × 3 overall groups × 3 preferred-term weights

Native salary and preferred-contract consumers have already been instruction-level validated. The only structurally small unknowns are the two u16 fields at `0x02C/0x02E`.

---

## 8. `tradeval.bin` — corrected retained decode

Primary constructor copies **316 bytes (`0x13C`)**, not the entire 395-byte file.

- `0x000`: 18 signed OFF thresholds
- `0x024`: 18 signed DEF thresholds
- `0x048`: 5×10 offense selectors
- `0x07A`: 5×7 defense selectors
- `0x09D`: 11×10 decision matrix
- `0x10B`: special 11-byte vector
- `0x116`: additional 11-byte vector
- `0x121..0x13B`: copied region with partially resolved consumers
- `0x13C..end`: not copied by this primary constructor

`0x00651A70` proves the 06 algorithm: select position-specific ratings, sum, compare against descending thresholds, write `OFFVALUE/DEFVALUE` tiers 0..17.

The remaining uncertainty is **matrix-axis semantics**, not binary layout.

---

## 9. What can safely be exposed in Creation Studio now

Recommended editor support:

1. **Primacy editor:** full structured editing.
2. **Lineup preference editor:** all 8 PC groups × 15 slots, with named rating selectors; mark group 7 as “Defense (PC inferred)” until official enum name is recovered.
3. **Offseason generation viewer/editor:** generation probability tables, 21 rating profiles, five physical attribute profiles, initial-age distribution, 20 age envelope profiles. Keep the final 15-byte table under an “Advanced / unresolved label” section.
4. **Player evolution editor:** FSS rules as fully named controls; expose the other probability/age tables with offset/function annotations until their high-level labels are proven.
5. **NBA staff tuning viewer:** category 0/1/2 scoring blocks, curve arrays, and staff cash allocation; do not name branch numbers Coach/Trainer/Scout yet.
6. **Cash/contract editor:** min/max salary table and known expectation matrices, with the two unknown u16s read-only.
7. **Trade tuning editor:** thresholds/selectors and known vectors; preserve the unused primary-constructor tail and warn against treating `offdeflist.dbf` as the native 06 threshold table.

## 10. Remaining research targets

Only a handful of semantic labels remain, rather than whole-file formats:

- `offseasn.bin` final 15 active bytes (`0x894..0x8A2`): exact PC name/consumer.
- `plyrevol.bin`: official names for several probability matrices around `0x192`, `0x215`, `0x23C`, `0x2D7`, and comparison coefficients near `0x30B`.
- `nbastaff.bin`: prove numeric category order 0/1/2 against Coach/Trainer/Scout; name individual curve dimensions.
- `cashdata.bin`: name the two u16 values at `0x02C/0x02E`.
- `tradeval.bin`: name the 11×10 matrix axes and any consumers of the 79-byte tail beyond the primary constructor.

These should remain explicit research flags. Everything else above is now represented in the decoder without silently guessing labels.


---

# Appendix D — NBA Live 07 executable and Creation Studio findings

# NBA Live 07 executable and Creation Studio findings

## Examined build

- File: `nbalive07.exe`
- Size: 9,277,440 bytes
- SHA-256: `2f2fcbfb1fe6ee513cddbe2c0d50e0a1ee6aa3a30db8bad4ed58e3bce1597216`
- Format: 32-bit x86 PE, preferred image base `0x00400000`
- Entry point: `0x0040109F`

Addresses below are absolute virtual addresses for this exact executable. They should not be transferred to another build without signature/xref verification.

## Confirmed custom-body path

The routine at `0x006830E0` builds the player body-model names. Its relevant runtime-player fields are:

- `[player + 0xC08]`: body type
- `[player + 0x6D8]`: seven-character player package string

At `0x006830F6`, the routine compares body type with `3`. The equal branch starts at `0x006830FD` and formats two player-specific names:

- format string `0x00BEF260`: `player_%sB.ebo`
- format string `0x00BEF250`: `player_%sD.ebo`

Equivalent pseudocode:

```cpp
if (player->bodyType == 3) {
    bodyB = format("player_%sB.ebo", player->playerPackage);
    bodyD = format("player_%sD.ebo", player->playerPackage);
}
```

This confirms that NBA Live 07 retains the same important rule established for 06: `appearance.dbf.BODYTYPE = 3` means a player-specific/custom body model, not another generic physique.

The supplied default 07 database contains 11 such rows. Packages observed include `BEWALLA`, `SHONEAL`, `BADAVIS`, `KAMALON`, and `YAMING_`.

## Confirmed 07 Freestyle Superstar DB field registry

The player-field registry is in `.data`; each entry begins with a numeric field ID followed by its DBF name. Relevant entries are:

| ID | Registry address | DBF field | Meaning used in Creation Studio |
|---:|---:|---|---|
| `0x56` | `0x00C57AD0` | `SUPERSTAR` | Selected/active ability value (raw) |
| `0xA4` | `0x00C58220` | `ISORIGSS` | Original superstar designation |
| `0xA5` | `0x00C58238` | `VALIDSSTAR` | Valid-ability value/mask (raw) |
| `0xA7` | `0x00C58268` | `CLUTCH` | Clutch value |
| `0xA8` | `0x00C58280` | `SSTAR_HF` | High Flyer qualification value |
| `0xA9` | `0x00C58298` | `SSTAR_PM` | Playmaker qualification value |
| `0xAA` | `0x00C582B0` | `SSTAR_PW` | Power qualification value |
| `0xAB` | `0x00C582C8` | `SSTAR_SCO` | Outside Scorer qualification value |
| `0xAC` | `0x00C582E0` | `SSTAR_SCI` | Inside Scorer qualification value |
| `0xAD` | `0x00C582F8` | `SSTAR_SH` | Shooter qualification value |
| `0xAE` | `0x00C58310` | `SSTAR_STO` | Outside Stopper qualification value |
| `0xAF` | `0x00C58328` | `SSTAR_STI` | Inside Stopper qualification value |
| `0xB0`–`0xB7` | `0x00C58340`–`0x00C583E8` | `SS_*_ANI` | Corresponding ability/animation selectors |
| `0xB8`–`0xBB` | `0x00C58400`–`0x00C58448` | `CHEMTYPE`, `CHEMWANT`, `CHEMHAVE`, `CHEMHAPPY` | Chemistry fields |

The eight `SSTAR_*` values and eight `SS_*_ANI` values are separate fields. This matches the 8 categories × Star/Superstar design, but the executable work so far does **not** prove the score equations, thresholds, or the exact encoding of every animation-selector value.

## Useful registered frontend functions

The executable registers the following names and implementations:

| Registered name | Function | Current finding |
|---|---:|---|
| `SetPlayerSuperstarStatus` | `0x00516B00` | Writes player-field ID `0x56` (`SUPERSTAR`) at `0x00516B2E` |
| `GetPlayerAnimationPackage` | `0x005A3A60` | Wrapper; calls internal routine `0x004F5580` |
| `GetSuperstarTypeFromInt` | `0x005B2810` | Frontend conversion wrapper; clamps inputs at 6 before `0x005AFA80` |
| `GetPlayerChemWants` | `0x0059A740` | Registered chemistry accessor |
| `GetPlayerChemHas` | `0x0059A770` | Registered chemistry accessor |
| `GetPlayerChemDesc` | `0x0059A7A0` | Registered chemistry description accessor |

The clamp in `GetSuperstarTypeFromInt` must not be interpreted as proof that the game has only six FSS categories. The DB registry and default DBF schema independently contain eight categories; this function is a frontend conversion path whose enum/return behavior still needs tracing.

## Default 07 database rules confirmed by structural testing

The supplied default package loads as 75 DBFs, 742 player rows, 742 matching appearance rows and 47 teams.

- `ORIGTEAM = -1` is a valid sentinel.
- `TEAMCODE = 0` identifies ordinary NBA teams subject to unique 0–14 roster slots.
- Nonzero team classifications are special pools/selections and may reuse roster slots. The default International All-Stars (`TEAMCODE = 11`) do so.
- A coach ID may legitimately be shared between a regular NBA team and a special team. The default database uses this for All-Star and rookie/sophomore coaching assignments.
- `RIV` is treated as the rivalry-team bitmask, following the supplied game documentation.
- `NECKTYPE = 5` is Round Neck / Wide Shoulders.
- `JERSEYTYPE = 8` is the Europe Live jersey type.

## Creation Studio 0.1.12 scope

Implemented:

- NBA Live 07 selector and redirected `Documents/NBA LIVE 07/saves` start folder.
- Schema-preserving editing for player, appearance, team, coach, teamgear and raw DBFs.
- 07-only player fields and a dedicated eight-category FSS page.
- Custom-body label and expected B/D EBO names for `BODYTYPE = 3`.
- 07 jersey neck/type values and team rivalry field.
- Player creation, duplication and same-game JSON transfer without forcing a 05/06 schema.
- Default-07-aware validation rules described above.

Deliberately not inferred:

- Exact NBA Live 07 overall, derived-value, FSS, chemistry, trade or salary formulas.
- Automatic conversion from 05/06 player packages to 07.
- NBA Live 07 team-logo package creation; only the verified 2005/06 bases are enabled.

Automatic 05/06 overall/derived/FSS routines are blocked for a 07 roster. From-scratch 07 creation stores the requested initial overall directly and leaves unknown 07 values at schema defaults rather than manufacturing results.

## Verification

- 179 automated tests pass.
- The supplied default 07 database opens, builds every editor page including Freestyle Superstar, and reports zero structural validation issues.
- A read-only open/rebuild/close cycle leaves every source DBF byte-identical.


---

# Appendix E — NBA Live 08 executable and Creation Studio findings

# NBA Live 08 • Creation Studio v1 research notes

These notes apply to Creation Studio 0.1.13-alpha, the supplied PC executable and the NLSC0708 custom roster. Static inspection establishes the code paths below. The executable was never run or changed.

## Build identification

| Input | Identity |
|---|---|
| nbalive08.exe | 10,248,192 bytes, PE32 x86, preferred base `0x00400000` |
| Executable SHA-256 | `54e5a6b1f41b0e45783e7ffdf97bdf9a43daa4aaef1310efa89f1bae981f3161` |
| NLSC0708/players.dbf SHA-256 | `fd61c04d2ac44e05a3eb8c6437f0591f155e2c1c790fbfeadc339c2964472e4c` |

Addresses are VAs at this image base. Subtract `0x00400000` for RVAs. Confirm strings and references before using these labels with another build. The internal function names below describe observed behavior. Only GetPlayerGotoMoveZones is a registered frontend name.

## Confirmed shooting fields

The 07 reference has 188 player fields. NLSC0708 has 205 and retains all 188 field names. The executable registry uses a 24-byte stride with a little-endian field ID followed by the name. The DBF values themselves are fixed-width decimal text.

| Field | Registry ID | Registry VA | Offset in 08 DBF record | Width |
|---|---|---|---|---|
| HOTSPOT_0 … HOTSPOT_13 | 0xBC … 0xC9 | 0x00D154C8 + 0x18 × i | 729 + 2 × i | 2 each |
| GOTOMOVE | 0xCA | 0x00D15618 | 757 | 3 |
| GTMHOTSPOT | 0xCB | 0x00D15630 | 760 | 5 |
| SIGSHT1 | 0xCC | 0x00D15648 | 765 | 3 |

For this `players.dbf`, physical row *r* starts at `6593 + 768*r`. The record offsets include the deletion marker at byte 0. Header descriptors govern editing in the application. Do not reuse these fixed offsets across arbitrary saves.

### GetPlayerGotoMoveZones

| VA | RVA | Evidence |
|---|---|---|
| 0x00C61250 | 0x861250 | GetPlayerGotoMoveZones string |
| 0x005CDF45 | 0x1CDF45 | Registration pushes the name and the wrapper at 0x005CDF4F |
| 0x005AB070 | 0x1AB070 | Wrapper calls 0x00561EF0 at 0x005AB0A0 |
| 0x00561EF0 | 0x161EF0 | Builds the zone list. A flag at [esi+8] gates the read. |
| 0x00561F46 | 0x161F46 | Reads field 0xCB through the player interface |
| 0x00561F54 … 0x00561F97 | 0x161F54 … 0x161F97 | Tests bit 0, appends the current index if set, shifts right and repeats for 14 indices |

Equivalent decoding for an enabled read is `[i for i in range(14) if mask & (1 << i)]`. Studio updates only the selected bit. The observed 15360 value is 0x3C00 and selects indices 10–13. The stored HOTSPOT values are independent. The gate's precise runtime meaning, court orientation, value thresholds, and shot and move animation catalogs remain open.

### Custom bodies

The body name routine at VA `0x006A6FC0` (RVA `0x2A6FC0`) reads a 32-bit value at player + 0xC1C, compares it with 3 at 0x006A6FD6 and uses the package string at player + 0x6D8 for the equal branch. The corresponding 07 body offset was 0xC08.

| VA | Format |
|---|---|
| 0x00C72180 | `player_%sB.ebo` |
| 0x00C72170 | `player_%sD.ebo` |

Ten matching rows in NLSC0708 use BODYTYPE 3, across BEWALLA, SHONEAL, BADAVIS, SHONEA0, KAMALON and YAMING_. Preserve the exact package including trailing underscores and digits. The filename construction is confirmed. A roster by itself cannot verify the installed EBOs.

## Supplied save observations

- 48 DBFs and save.dat. All 1,076 PLAYERID values match APPEARID in row order. The save also contains 55 teams, 54 coaches, 359 jerseys, 310 shoe rows and 5,769 career rows with distinct record IDs.
- Compared with the default 07 reference, appearance AGE and player AUDIONICK changed from N(2) to C(2). Both columns are blank throughout this save. CITYNAME and TEAMNAME are 21 characters, SHOEBRAND has width 2, and several tmcareer fields are wider. These are sample observations. The editor reads each file's own layout.
- Ten TEAMCODE 14 teams have unique slots 0–11 and the TEAMCODE 13 team has slots 0–14. Enabling regular lineup editing for those classes is an editor decision. Check in-game before depending on a larger FIBA roster.
- The roster retains all eight SSTAR fields and matching SS animation fields. Their presence alone cannot establish how the 08 engine uses them. The editor keeps them available as raw fields.

### Validation baseline

| Existing finding | Count |
|---|---:|
| Player TEAM references absent from teams.dbf | 155 |
| Player ORIGTEAM references | 121 |
| Player DFLTTEAM references | 121 |
| Player CASH_TEAM references | 156 |
| Coach TEAM references | 3 |
| Jersey TEAM references | 8 |
| Missing BTOWNID 1048–1051 | 4 |
| SCHOOLNUM 660 absent from bundled fallback | 1 |
| **Total** | **569** |

The unresolved team numbers are 41, 43, 46 and 60–69. The save lacks schools.dbf. The college warning reflects the coverage of Studio's fallback list. None of these findings alone proves a corrupt save. Studio reports them without assigning replacement values.

## Verification and next research

An offscreen open, navigation across the nine main pages, player tab inspection and unedited Save As preserved every original file. Toggling zone 0 on PLAYERID 8 changed one byte of players.dbf and reopened with mask 15361. A separate test on the copy included a FIBA slot swap, rating adjustment, coach and jersey creation, player duplication, player import with career history and creation from scratch. The reopened copy retained the original validation findings.

Next, compare a stock 08 database with NLSC0708, identify the 14 court positions using isolated single-bit tests, verify move and signature IDs against installed animations, and inspect representative frontend archives. Test edited saves inside the game before advertising runtime compatibility.


---

# Appendix F — NBA Live 07/08 tuning notes

# NBA Live 07 and 08 tuning notes

Creation Studio 0.1.14 reads extracted files. It never patches the game or saves changes to tuning data. The executable addresses below are virtual addresses in the supplied PC builds. File offsets are decimal and start at zero. The algorithms were checked by static inspection. Runtime comparisons against an active Dynasty remain open.

## Reference addresses

| Routine or instruction | 07 VA | 08 VA |
|---|---|---|
| Trade data load path | 0x006B1738 | 0x006D9A58 |
| Offense and defense sums and tiers | 0x006B1850 | 0x006D9B70 |
| Cash data load path | 0x006AD268 | 0x006D5A08 |
| Annual baseline and rating lookup | 0x006AD450 | 0x006D5BB0 |
| Apply position, age and experience limits | 0x006AD380 | 0x006D5B20 |
| Term weight row address calculation | 0x006AD60A | 0x006D5D5A |

## tradeval.bin

The two supplied files are identical. SHA-256 is `c3b87d1f3c0ada63b462bcc93c3f8d5bbfd3885aa61274c8fc84e8ce48ea970b`.

| Offset | Layout | Interpretation |
|---:|---|---|
| 0, 36 | 18 little-endian signed 16-bit values each | Descending offense and defense thresholds |
| 72, 122 | 5 × 10 and 5 × 7 signed bytes | Position profiles in C, PF, SF, SG, PG order |
| 157 | 11 × 10 bytes | Decision lookup |
| 267, 278 | 11 bytes each | Separate column 10 and secondary lookup |
| 289 | 11 bytes | Additional vector, meaning unresolved |
| 300 | 3 bytes | ASCII BRK |

The in-memory trade payload starts at object offset 4. Each nonnegative profile selector indexes a runtime field map. Skip −1. Selectors 15 and 16 share the same field ID in the supplied builds. The decoder maps both to DREABILITY. Sum each side independently. Start at tier 17 and decrement for each initial threshold strictly above the sum. Stop on equality or after 17 comparisons. Stored DBF values can differ from this calculation. Studio leaves them intact.

The renderer and editor do not use the decision matrix to accept or reject a trade. Its higher-level inputs still need confirmation.

## cashdata.bin

| Offset | Layout | Interpretation |
|---:|---|---|
| 0 | 11 pairs of unsigned little-endian 16-bit values | Minimum and maximum salary per experience band |
| 44 | Four unsigned little-endian 16-bit values | 07 has 53135, 1000, 5215, 8. 08 has 55630, 1000, 5356, 8. Field names remain open. |
| 52 | 5 bytes | Position factors |
| 57 | 11 × 20 bytes | Rating percentages by experience |
| 277 | 11 × 20 bytes | Age factors by experience |
| 497 | 20 × 9 bytes | Three term weights per rating group and age |
| 677 | 3 bytes | ASCII BRK |

The cash payload begins at object offset 8. The 06 file starts position factors at file offset 48. Reading either later file with that layout misaligns all four tables.

1. Clamp experience to 0–10, age to 18–37 and overall to 0–99. Index age from 18.
2. Take the percentage for the experience row and integer quotient of overall divided by 5. Add the remainder only when the percentage is between 1 and 94 inclusive.
3. Multiply by the position percentage and divide by 100, dropping the fraction. Repeat with the age percentage.
4. Multiply the salary range by the resulting percentage, divide by 100, drop the fraction and add the minimum. The experience-zero limits are 412–12750 in 07 and 427–12750 in 08.
5. The term display reads the age row and selects the triplet for overall below 51, 51–75 or 76 and above. Exact random term selection, offer acceptance and CASHRESIGN generation are outside these diagnostics.

## Other files

The supplied primacy and lineup files have identical SHA-256 hashes to their respective 06 references. Studio uses the 06 file layouts for both. Primacy contains eight totals, eight starter percentages, an 8 × 10 bench table, five rating ID and modifier groups and two flags. Lineups contains eight groups of fifteen 16-byte records. The final six bytes of each record remain raw.

The 07 and 08 folders share 16 names. Cashdata, ditties, nbasched and rdraft differ. The other 12 match exactly. The supplied 08 folder also contains simengin.bin. For files without a structured decoder, use **Trade / Salary → Tuning files → Raw bytes**. The viewer reports size and SHA-256 alongside the hex view.


---

# Appendix G — Current deferred/missing feature list

# Creation Studio PyQt6 • remaining work after 0.1.14

## Implemented through this release

- NBA 2K14 conversion to 2005 and 06 with ROS and RED MC input, mapping profiles, filtered player diagnostics and DBF export.
- APT 8 preview support, extra logo variants, a read-only BIN browser, and 07/08 player trade tiers and salary estimates.

- NBA Live 08 v1 includes schema detection, 14 hot spots, go-to zone mask editing, signature and move ID examples, ordered national team and adidas lineups, fresh career row IDs on transfer, and grouped validation results.

- Bulk calculations, recommended/disabled FSS, rating adjustments/clamping and jersey unlocking, with selected player/team/all-active scopes and field-level previews.
- Coaches created independently from zero, or duplicated from a selected template with fresh IDs. Team creation/duplication remains deferred by request.
- Jersey records cloned from an active structural template with a fresh ID; no asset generation is implied.
- Roster drag-and-drop between the player pool, roster rows and starting-five cards; atomic full-team rejection and occupied-slot swaps.
- Logical player restoration, with appearance restored together and other linked/history rows optional.
- File/Edit/Tools menus, shared Save/Save As/Open shortcuts, and Save/Discard/Cancel before leaving a dirty roster.
- Generic shoe ordinals exclude None/Default IDs and retain deleted shoes' ordinal positions. The reported Live 06 mismatch is still unconfirmed; available real samples are 2005 DBFs and 2005/08 localization.

## Deferred or pending

| Area | Remaining work |
|---|---|
| Teams | Creation/duplication, including linked jersey records; explicitly deferred. |
| Field mappings | Remaining SUIT/BEHAVIOR and descriptive player body/eye/face/playbook/animation meanings; review deferred. |
| External tools | Embed the user's existing Python Headshape Wizard, Jersey Editor and Audio Studio in separate tabs when supplied. Entries stay disabled. No C++ wizard port is planned. |
| Generic shoes | Verify exact labels against the user's shoesacc.dbf, loc/locale.eng and loc/gameloc.eng. Database ID order cannot establish every custom mapping. |
| Restoration | Physical tombstones are not recovered/repacked. Older soft removals have no provenance log; optional restoration of other linked rows can include rows deleted before the player was removed. |
| ID tools | Dedicated ID reassignment with cascading references and automatic repair. Validation remains read-only. |
| Lookup synchronization | Some team-name selectors need a rebuild after renaming a team. Accessory names can be refreshed with Reload Names. |
| Conversion | Live-to-Live conversion, NBA 2K13, NBA 2K14 to Live 07/08, complete save generation and asset bundling. |
| Asset authoring | General archive rebuilding and a full cyberface manager. Logo authoring from supplied bases now exists; arbitrary archive editing remains deferred. |
| UI runtime | General ActionScript, dynamic text, masks, filters and unsupported texture variants remain outside the renderer. |
| 07 and 08 | FSS, chemistry, overall/derived values, trade acceptance, contract generation and lowball decisions need research. Verify 08 court coordinates, shot and move names, FIBA limits, stock database differences and game-specific logo bases. |
| Desktop usability | Further user review, especially native Windows drag behavior and large-roster bulk workflow performance. |

## Verification status

User-confirmed previously: Windows runtime and redirected Documents folders; real frontend jersey BIG number rendering across packages.

Checked in this environment: automated operation/UI tests, native subprocess tab-switch regression, MIME/ID-based drop handling, deferred drag-source refresh, review dialog layout, real 2005/08 ENG parsing and generic labels 1–18, and earlier Atlanta VIV decoding.

Still to verify: native OS drag-and-drop interaction on Windows, the specific generic shoe mismatch with real source files, additional ENG variants, broader assets and in-game edited-roster behavior.

Logo authoring: PSD export, all supplied 2005/06 bases, exact-size PNG import, internal name updates, preview and atomic nba installation are implemented. Native-game visual verification of new outputs remains pending.


---

# Appendix H — Frontend logo/APT/FSH/EBO asset handoff

# NBA Live frontend logos — BIG, APT/CONST, UI EBO and FSH

**Launcher handoff • 2026-11-21**

This document transfers the logo-loading knowledge implemented in NBA Live Creation Studio to the launcher project. It describes the retained PyQt6 v0.1.10-alpha reader and a newly inspected real NBA Live 06 medium-logo package. It distinguishes verified package facts from renderer limitations and proposed launcher behavior.

## Start here

A frontend logo BIG is a **small authored scene**, often containing four matching members:

| Member | Role |
|---|---|
| `.apt` | Character definitions, sprite timelines, display depths, placements and transforms |
| `.const` | Companion metadata, root APT offset and constants; required even when its constant count is zero |
| `.ebo` | UI geometry, indices, vertex colors, render bindings and texture-coordinate matrices |
| `.fsh` | One or more texture images; may contain padded artwork or atlas regions |

FSH pixels alone do not necessarily represent the final logo's shape, scale, crop or placement. For faithful reproduction, follow the APT display list, select the associated EBO geometry, resolve its texture and apply its texture-coordinate matrix before compositing.

For a standalone launcher logo, the final scene can be rendered once to transparent RGBA and cached. A full ActionScript runtime is not needed for the simple static package inspected here. More complex animated packages may require features beyond the existing preview renderer.

## 1. Which assets to request

### Team identity

Creation Studio builds frontend logo names from **`teams.dbf.TEAMABR2`**, trimmed and lowercased. It uses `TEAMNUM` to associate a roster team ID with the team row. Keep numeric team IDs, the two-letter logo code, the four-letter uniform/stadium-style codes, and display names as separate values.

Example: the supplied package is `logos~medium~go.big`, and its internal members use stem `go`. The rendered artwork is the Warriors logo. This example is evidence for that package, not a universal rule that the same code or artwork must be present in every roster/mod.

### Families requested by Creation Studio

| Purpose | Logical BIG name | Archive family |
|---|---|---|
| Medium | `logos~medium~{code}.big` | `logos.viv` |
| Overlay | `logos~overlays~{code}.big` | `logos.viv` |
| Large portrait | `logos~port_lrg~{code}.big` | `logos.viv` |
| Wordmark | `logos~wordmark~{code}.big` | `logos.viv` |
| Schedule | `schedule~sched_{code}.big` | `schedule.viv` |
| 2005 large left | `logos~large~{code}_l.big` | `logos.viv` |
| 2005 large right | `logos~large~{code}_r.big` | `logos.viv` |
| 06 jersey selection | `logos~large~{code}_jsel.big` | `logos.viv` |
| 06 large | `logos~large~{code}_l.big` | `logos.viv` |
| 06 pause | `logos~pause~{code}.big` | `logos.viv` |
| 06 PDA | `logos~PDA~{code}_pda.big` | `logos.viv` |

The normal base archives are `game\fe\logos.viv` and `game\fe\schedule.viv`. These names are lookup candidates used by Studio. A variant can be absent, particularly in custom installations. Do not imply that every game/team has every variant, or that 07/08 packages were comprehensively verified by the 05/06 work.

The `~` characters belong to EA's logical package names. An outer name such as `logos~medium~go.big` does **not** require internal members named `logos~medium~go.apt`; the inspected package contains `go.apt`, `go.const`, `go.ebo`, `go.fsh`.

## 2. Override-first asset lookup

The Studio resolver's supported order for ordinary logo packages is:

1. Loose logical BIG in `game\sgsm`.
2. Loose logical BIG in `game\nba`.
3. Loose logical BIG in `game\faces`.
4. Matching entry in a replacement `logos.viv` or `schedule.viv` under `sgsm`, then `nba`, then `faces`, then `fe`.

For example, try `sgsm\logos~medium~go.big`, `nba\logos~medium~go.big`, `faces\logos~medium~go.big`, then that logical member in `sgsm\logos.viv`, `nba\logos.viv`, `faces\logos.viv`, `fe\logos.viv`.

This is the **implemented editor resolver**, including the user's requested `faces` and `nba` support. It is not a claim that the original executable's complete search order has been recovered.

Implementation details worth retaining:

- Match filesystem components and archive members case-insensitively.
- Prefer a complete member-name match; basename fallback is allowed only when unique.
- Reject ambiguous duplicates rather than choosing an arbitrary member.
- Preserve a source description, such as `fe/logos.viv → logos~medium~go.big`, for diagnostics.
- Index VIV directories once and read only the requested member. Do not load an entire large VIV for each team.
- Invalidate archive indexes when the source file changes.
- Rendering and lookup should read original assets; they need not rewrite or extract the game's archives to disk.

## 3. BIG / VIV and compression

The current reader supports EA archive signatures **`BIGF`** and **`BIG4`**. VIV and BIG names can both refer to this archive family; inspect the magic rather than trusting the extension.

Supported directory facts:

| Location | Interpretation |
|---|---|
| Header +0x08 | Big-endian uint32 member count |
| Header +0x0C | Big-endian uint32 directory-end offset |
| Directory begins +0x10 | Repeated member records |
| Each record | Big-endian uint32 payload offset, big-endian uint32 payload size, then NUL-terminated name |

Check offsets and lengths against the real file size, bound counts, reject ambiguous names, and validate extraction paths if extraction is implemented. A compressed member's directory size is its stored size, not its expanded size.

### RefPack / QFS

RefPack can wrap an archive member or another asset payload. The decoder recognizes supported headers at offset 0 or offset 4, reads the declared expanded size, and validates literal runs/back-references and final output length. It handles overlapping back-references by copying from the growing output.

Do not pass RefPack data directly to the APT, EBO or FSH parser. Decompress at the layer where compression is detected, then inspect the expanded signature. The retained decoder permits at most 256 MiB expanded output; that is a protective implementation limit, not an NBA Live format constant.

Do not invent a requirement that every BIG member is compressed. The supplied Warriors package members are directly readable.

## 4. APT and CONST: decide what gets drawn

### Supported signatures

The existing reader accepts the observed APT signature families `Apt Data:7`, `Apt Data:6`, `Apt Data:3`, and `Apt Data`, followed by the expected 0x1A marker. Its CONST companion begins with `Apt constant file`.

The inspected Warriors APT uses **`Apt Data:3`**. Do not hardcode only version 6/7.

### Relevant offsets in the supported reader

APT/CONST integer and float fields described here are little-endian.

| Structure | Offset | Meaning used by the reader |
|---|---|---|
| CONST | +20 decimal / +0x14 | uint32 root record offset **inside the APT** |
| CONST | +24 decimal / +0x18 | Constant count |
| CONST | +32 decimal / +0x20 | Constant records, 8 bytes each |
| APT root | +20 decimal / +0x14 | Character count |
| APT root | +24 decimal / +0x18 | Pointer/offset to character-offset table |
| Root or sprite | +8 | Frame count |
| Root or sprite | +12 | Offset to frame table |
| Frame record | +0 | Item count |
| Frame record | +4 | Offset to item-offset table |

These are fields implemented for the supported variants, not a complete specification of every APT version.

### Display-list behavior

Relevant decoded kinds:

| Kind | Meaning in this reader |
|---:|---|
| Character kind 1 | Shape drawable, associated with EBO geometry |
| Character kind 5 | Sprite with its own timeline |
| Character kind 7 | Image reference |
| Timeline item kind 3 | Place/update character at a depth |
| Timeline item kind 4 | Remove character from a depth |

For a place/update item, the supported layout includes depth at +8, character ID at +12, six float transform values at +16, and optional instance-name pointer at +52. Character ID `0xFFFFFFFF` retains the character already at that depth. A frame must be evaluated cumulatively: process earlier frame changes, apply updates/removals, and draw the resulting display state. Drawing just the placements physically stored in the requested frame is insufficient.

Draw depths in order. Walk child sprites recursively, retaining their parent transforms and depth path. Bound recursion and detect cycles.

### Affine transforms

The six-value convention used in Studio is `(a,b,c,d,tx,ty)`:

```text
x' = a*x + b*y + tx
y' = c*x + d*y + ty
```

Nested placement is **parent × child**. For parent P and child Q:

```text
a  = Pa*Qa + Pb*Qc
b  = Pa*Qb + Pb*Qd
c  = Pc*Qa + Pd*Qc
d  = Pc*Qb + Pd*Qd
tx = Pa*Qtx + Pb*Qty + Ptx
ty = Pc*Qtx + Pd*Qty + Pty
```

Do not accidentally transpose `(b,c)` when converting to a Qt/OpenGL/JavaScript matrix API. Test translated, scaled and nested sprites, not just identity matrices.

### Character → geometry / image linkage

The retained reader uses the supported shape/image arrangement and the EBO mesh-name convention `str(shapeCharacterID - 1)`. It checks an image reference at shape+24 and can fall back to the preceding image character; an image record provides an external image ID at +8.

That mapping works for the implemented fixtures and the inspected package. It is a **supported convention with fallback logic**, not proof that arbitrary APT character IDs equal FSH texture names. Preserve both character IDs and external image IDs in diagnostics.

### CONST is required even with zero constants

The supplied `go.const` is only 32 bytes and has constant count zero. It still identifies the APT root at offset 24. Discarding it because there are no constants loses information needed to find the scene.

## 5. UI EBO: geometry and texture mapping

### Distinguish frontend EBO from stadium/player EBO

The loader here targets **UI EBO** with signature `EBO\0` and version uint32 `0x11`. It is not the generic stadium/court/player model loader. Although UI vertices have XYZ coordinates, these assets can represent flat interface artwork. Feeding the package into a 3D player/jersey renderer is unnecessary for a static team logo.

### Relevant header and table facts

| Location | Meaning used by the supported parser |
|---|---|
| +0x18 / +24 decimal | External binding table offset |
| +0x1C / +28 decimal | Mesh table offset |
| +0x20 / +32 decimal | String-table offset |
| +0x28 / +40 decimal | uint16 external binding count |
| +0x2A / +42 decimal | uint16 mesh count |
| Mesh table | 12-byte records |
| External binding table | 24-byte records |

The parser validates `meshTable + meshCount*12 == stringTable`. Some references are relative to their containing record or field; others are absolute file offsets. Do not apply one global pointer-conversion rule to every EBO field.

A mesh-table record contains a type/string reference, name offset, and a signed relative mesh pointer at record+8. Supported mesh type is Geometry. A supported mesh has its batch count at mesh+12 and batch table pointer at mesh+16; the existing reader expects the batch table at mesh+104. Batch records are 48 bytes.

### Stream descriptor

The batch points to a nine-DWORD descriptor used by the reader:

```text
recordKind, positionStream, colorStream, indexStream,
vertexCount, triangleCount, matrixOffset, unused, material
```

Supported descriptor kinds are 3 and 5. These are current parser restrictions, not a claim that all EBOs have only two kinds.

| Stream | Supported interpretation |
|---|---|
| Positions | Float32 XYZ, stride 12 |
| Vertex colors | Four bytes BGRA, converted to RGBA |
| Indices | Little-endian uint16 triangle strip, stride 2 |
| Matrix | 16 float32 values at the descriptor's matrix offset |

Triangle strips alternate winding. Swap the first two indices on alternating triangles, skip degenerate triples, and reject indices outside the vertex array. Do not treat the strip as an independent triangle list.

### UVs are derived from the EBO matrix

For the supported textured UI batches:

```text
local = [x, y, z, 1]
uPixels = dot(local, matrix row 0)
vPixels = dot(local, matrix row 1)
u = uPixels / textureWidth
v = vPixels / textureHeight
```

The current code reads the 16 floats into a 4×4 row-major array and uses its first two rows. It does **not** blindly apply this as a second screen-placement matrix.

Apply the APT affine transform to positions for screen placement. Calculate these UVs from the **original local EBO positions**. Using transformed screen coordinates as UV inputs makes a translated/scaled logo sample the wrong part of its texture.

Do not assume UVs span 0..1, that the mesh fills the texture, or that texture size equals authored display size.

### Texture bindings

External EBO bindings identify runtime render profiles; the real example uses `gTextureScaleApt_RMRuntime`.

The retained implementation attempts texture resolution through:

1. A recovered EBO texture/material name.
2. Exact texture name, then an unambiguous namespace suffix such as `texture0:buni` → `buni`.
3. APT external image ID.
4. APT image character ID.

The EBO parser's material-name recovery also contains a limited heuristic: pair sorted textured material references with discovered asset strings only when counts agree. That is **not a fully decoded general EBO material graph**. If names do not establish a match, keep the binding unresolved instead of selecting the first texture.

For the supplied logo, the APT external image ID `1` resolves FSH image name `1`; the material-name heuristic is not needed.

## 6. FSH: decode the correct container and pixel format

The project encountered **two different PC FSH container layouts**. Select by magic.

### `ShpF`

The supported parser checks the declared byte size at +4 and reads a big-endian texture count at +8. Its directory uses big-endian payload offset and size followed by a NUL-terminated image name.

A supported image record has a minimum 32-byte header, including:

| Image-relative offset | Supported meaning |
|---|---|
| +0 | Little-endian uint16 raw format value |
| +2 | Little-endian uint16 flags |
| +8 | Header length |
| +12 | Pixel payload size |
| +24 | Width, uint32 |
| +28 | Height, uint32 |

The pixel format is selected with `rawFormat & 0x7F`; do not compare the full raw uint16 directly with a single-byte format ID. The sample's raw value is **0x017D**, which selects pixel format **0x7D**.

### `SHPI`

The classic PC layout has little-endian declared size and item count, and a directory of four-byte names plus uint32 offsets. Supported image headers are 16 bytes; width/height are uint16 at image+4/+6. The image code's low seven bits select pixel format. Its high bit can indicate compressed pixel payload, for which the reader validates a RefPack header before decompressing.

Do not interpret SHPI image offsets as ShpF directory entries or impose the ShpF 32-byte image header on SHPI. A previous `Unsupported FSH image header for texture0:buni` issue was addressed by supporting the actual header/layout variants. Such an error can be a parser limitation, not evidence that the game's file is corrupt.

### Pixel formats decoded by the retained reader

| Format ID | Pixel layout |
|---|---|
| 0x60 | DXT1 / BC1 |
| 0x61 | DXT3 / BC2, explicit 4-bit alpha |
| 0x62 | DXT5 / BC3, interpolated alpha |
| 0x7D | 32-bit BGRA → RGBA |
| 0x7F | 24-bit BGR → RGB, opaque alpha |
| 0x7E | ARGB1555 |
| 0x78 | RGB565 |
| 0x6D | ARGB4444 |

Decode DXT in 4×4 blocks and crop the last blocks for non-multiple-of-four dimensions. For DXT1, honor the transparent fourth color when the endpoint ordering selects that mode. The code handles base-image preview; it is not a complete mipmap/palette/console-swizzle authoring library.

Keep alpha. A transparent pixel's RGB is not a reliable signal for background removal. Do not recolor black pixels as transparent or add an opaque background during decode.

Do not add a universal vertical flip: use decoded pixel rows with the recovered UV mapping. Resolve a demonstrated orientation problem at its actual layer instead of flipping all frontend assets because another model/texture workflow needed it.

## 7. Concrete real package: `logos~medium~go.big`

This file was inspected directly for this handoff.

| Property | Value |
|---|---|
| File size | 67,456 bytes |
| SHA-256 | `d419df01806658c8974fc2351c3776b9f8690cd569cf7bbf9185cafb1a954d3a` |
| Artwork | Warriors logo |
| APT signature | `Apt Data:3` |
| CONST size | 32 bytes |
| CONST constant count | 0 |
| Root offset inside APT | 24 / 0x18 |
| APT character count | 3 |
| Root frame count | 1 |

### Archive members

| Member | File offset | Size |
|---|---:|---:|
| `go.apt` | 128 | 212 |
| `go.const` | 384 | 32 |
| `go.ebo` | 512 | 1,268 |
| `go.fsh` | 1,792 | 65,664 |

The archive also includes alignment/padding; sizes should come from the directory, not differences between adjacent offsets.

### Scene linkage

| Layer | Observed value |
|---|---|
| Display depth | 1 |
| Shape character | 2 |
| Image character / external image ID | 1 / 1 |
| EBO mesh name | `1` |
| FSH image name | `1` |
| APT affine transform | Identity `(1,0,0,1,0,0)` |
| EBO profile | `gTextureScaleApt_RMRuntime` |
| EBO material reference | 284 / 0x11C, an in-file reference, not texture ID 284 |
| FSH magic | `ShpF` |
| FSH image header offset | 48 |
| Raw image format / selected format | 0x017D / 0x7D |
| Image header length | 32 |
| Texture dimensions | 128×128 |

EBO vertices:

| Vertex | X | Y | Z |
|---:|---:|---:|---:|
| 0 | 15 | 15 | 0 |
| 1 | 117 | 15 | 0 |
| 2 | 15 | 115 | 0 |
| 3 | 117 | 115 | 0 |

All vertex colors are white with alpha 255. The strip produces `(0,1,2)` and `(2,1,3)`.

The texture-coordinate matrix is:

```text
1  0  0  -15
0  1  0  -15
0  0  1    0
0  0  0    1
```

Therefore:

```text
u = (x - 15) / 128
v = (y - 15) / 128
```

The geometric rectangle spans **102×100 authored coordinate units**, starting at `(15,15)`. Its UV range is `(0,0)` through `(102/128,100/128)`, or `(0.796875,0.78125)` at the far corner. Stretching the entire 128×128 FSH onto that rectangle would sample different pixels.

The current software preview rendered the package successfully at frame 0. Its alpha-bounds thumbnail is **101×100 pixels**, because visible alpha bounds can be narrower than the geometric rectangle. That thumbnail size is an output of the current rasterizer/crop, not a stored package size or guaranteed native-game pixel-perfect result.

This example establishes the geometry/UV relationship. It does **not** establish a universal 128×128 stage size for all logo variants. The fixed 128×128 rule requested earlier applies specifically to player portraits; do not spread it to every frontend screen or logo family.

## 8. Canvas, crop and launcher placement

Separate three coordinate spaces:

| Space | Meaning |
|---|---|
| Texture | FSH pixel coordinates, possibly with unused or atlas content |
| Authored scene | EBO local geometry positioned through APT transforms |
| Launcher UI | The rectangle where the composed result is displayed |

For reusable loading, return an RGBA image **plus origin/bounds metadata**, rather than losing registration information through an unconditional crop.

Two useful output modes:

- **Authored canvas:** preserve the requested canvas and transparent margins. Use for player portraits and assets whose registration must match another authored screen.
- **Tight thumbnail:** crop to visible alpha bounds and retain the removed origin. Useful for standalone logo selection tiles. Fit the finished result into a launcher slot while preserving aspect ratio.

The current `render_big(..., portrait=False)` uses a 640×480 temporary stage and then crops to visible alpha; `portrait=True` uses a fixed 128×128 stage without auto-fitting or recentering. Those are **Studio preview policies**, not dimensions recovered from every APT file. A general launcher renderer should support explicit canvas/bounds and avoid silently clipping logos with negative positions or larger coordinates.

Changing where a logo sits in the launcher should change its final UI transform. It should not change the UV matrix or mutate game assets.

## 9. Compositing and rendering details

The retained software renderer:

1. Builds the requested APT display state.
2. Finds matching EBO batches for each drawable.
3. Transforms local vertices with the composed APT matrix.
4. Resolves the correct FSH texture.
5. Derives UVs from local vertices and the EBO matrix.
6. Rasterizes triangles in display order.
7. Composites with source-over into transparent RGBA.

It uses pixel-center sampling, barycentric interpolation, nearest texture sampling with clamped UVs, and per-batch shared-edge coverage to avoid double-blending a translucent quad's diagonal. Those sampling/coverage choices are implementation details, not a proven recreation of every native rasterization rule.

For straight-alpha RGBA:

```text
Aout = As + Ad*(1-As)
Cout = (Cs*As + Cd*Ad*(1-As)) / Aout    when Aout > 0
```

Qt image storage or GPU blending may use premultiplied alpha. Convert consistently at that boundary; do not treat already-premultiplied RGB as straight alpha or premultiply twice. Halos around transparent edges often come from inconsistent alpha handling or scaling.

Current limitation: solid-color batches interpolate vertex RGBA, but textured batches sample the texture without a complete implementation of texture×vertex tint, APT color transforms or shader-specific effects. The real sample has white vertex colors, so it does not exercise that limitation. Preserve these properties in a new renderer and implement them when a real package requires them.

## 10. Suggested launcher API and cache

This is an implementation recommendation, not an existing launcher interface:

```python
load_team_logo(game_dir, team_code, variant, frame=0) -> LogoResult

LogoResult:
    rgba
    authored_bounds
    crop_origin
    source_description
    package_digest
    frame
    warnings
```

Keep resolution, decoding and UI display separate. A practical path is:

1. Resolve the requested variant through overrides and its VIV family.
2. Read/decompress the logical BIG.
3. Identify the intended APT and same-stem CONST/EBO/FSH companions.
4. Evaluate a supported static frame and render to RGBA.
5. Cache the result and display it in the launcher.

Do not blindly take the first APT if a BIG contains several scenes. The current Studio preview chooses its first matching scene; a reusable launcher service should make scene selection explicit or reject ambiguity.

Cache by package content hash, selected scene/frame, rendering mode/canvas and relevant render parameters. A team code alone is insufficient because a loose override can replace its package. Keep archive indexes keyed to file identity/change information. Decode away from the UI thread, and discard stale results when team/game/variant changes while a job is running.

A missing or unsupported logo should yield a clear placeholder and useful diagnostic; it should not crash roster import or silently show another team's first available image. If the launcher wants a variant fallback policy, define and log it explicitly.

## 11. Existing source to reuse

The implementation is in **NBA Live Creation Studio PyQt6 v0.1.10-alpha**:

| File / function | Responsibility |
|---|---|
| `nba_live_studio/ea.py: decompress` | RefPack decoding |
| `ea.py: archive_directory / archive_entries / unpack_big` | BIG/VIV member directory and payloads |
| `ea.py: display_list / compose` | APT/CONST timeline and parent transforms |
| `ea.py: parse_ebo` | Supported UI EBO geometry and bindings |
| `ea.py: parse_fsh / parse_shpi / decode_pixels` | FSH containers and texture decoding |
| `ea.py: resolve_texture` | EBO/APT-to-FSH lookup |
| `ea.py: rasterize / over / render_big` | RGBA preview composition |
| `nba_live_studio/assets.py: AssetStore / Archive` | Override resolution, VIV indexing and render cache |
| `nba_live_studio/ui.py: team_previews` | Team code and logical logo variant names |
| `nba_live_studio/asset_widgets.py` | Preview jobs/UI integration |

The decoding core depends on NumPy; it does not require PyQt just to decode and render arrays. The desktop UI uses PyQt6. A PNG or RGBA bridge can feed an HTML launcher, or RGBA can be converted into the launcher's image type. These are integration options; this handoff does not change the launcher or prescribe its UI framework.

The supplied Studio source is GPL-3.0-only. Preserve its license and notices when reusing it; this technical handoff does not relicense that code or redistribute the game's artwork.

## 12. Verification and remaining limits

### Verified for this handoff

- Read the released v0.1.10-alpha decoder/resolver source.
- Parsed the real supplied `logos~medium~go.big` and its four members.
- Resolved APT image `1` → EBO mesh `1` → FSH texture `1`.
- Checked geometry, matrix, format and dimensions listed above.
- Rendered frame 0 to transparent RGBA and visually inspected the Warriors output.

Earlier project checks also cover synthetic APT/CONST/EBO/FSH/archive fixtures, parent transforms, frames, alpha, compression, override ordering and stale UI results. Those checks support implementation behavior; they do not mean every original logo package has been tested.

### Supported subset, not complete native APT

The retained preview does not execute general ActionScript, resolve every import/external movie, render dynamic text/fonts, or implement every mask, filter, blend mode, color transform and material shader. Multi-scene selection, sprite-local timing and broader EBO material resolution also need care for more complex packages. A static frame can be empty even when an animated package later becomes visible; report that distinction rather than assuming the FSH is broken.

### Important pitfalls for the launcher chat

- Do not equate FSH dimensions with final logo size.
- Do not ignore EBO UV matrices or parent APT transforms.
- Do not substitute texture ID, material reference and APT character ID for one another.
- Do not discard a zero-constant CONST file.
- Do not force every logo onto the portrait-specific 128×128 canvas.
- Do not stretch wordmarks into square slots without preserving aspect ratio.
- Do not apply stadium/player EBO assumptions to UI EBO.
- Do not lose transparent margins/registration without retaining crop origin.
- Do not assume all FSH files share the same header layout.
- Do not treat Studio's supported subset as a complete specification of the engine.

## 13. Short implementation brief to carry into the launcher chat

Use `TEAMABR2` to request the appropriate `logos~...~{code}.big` or schedule package. Resolve loose overrides in sgsm/nba/faces before the relevant VIV archives. Open BIG/VIV by signature and decode RefPack where present. Pair APT with its same-stem CONST/EBO/FSH. Evaluate the APT display list, compose sprite transforms and draw EBO geometry using the EBO texture-coordinate matrix and resolved FSH image. Preserve RGBA and authored/crop bounds. Cache the rendered static logo outside the UI thread. Start with the verified Warriors medium package and retain explicit diagnostics for unsupported scene features.


---

# End of handoff
