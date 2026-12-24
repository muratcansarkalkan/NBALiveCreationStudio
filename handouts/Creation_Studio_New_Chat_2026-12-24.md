# Creation Studio · New chat handoff

**24 December 2026 · NBA Live 2005, 06, 07 and 08 for PC**

## Paste this into a new chat

> Resume work on my NBA Live Creation Studio PyQt6 project at `C:\CodingReturn\NBALiveRemastered\NBALiveCreationStudio_qt`. Read `handouts/Creation_Studio_New_Chat_2026-12-24.md` and the relevant current source before editing. Team logo creation is implemented for all four games. See [LOGO_CREATOR.md](../docs/features/LOGO_CREATOR.md). Leave NBA 2K14 roster conversion for later unless I change priorities. Use the installed games to verify each format, preserve existing 2005/06 behavior, test in a workspace or copied roster, install verified changes directly in Studio, and provide a changed-files ZIP. Keep game directories configurable.

## Where to work

The editable project is `C:\CodingReturn\NBALiveRemastered\NBALiveCreationStudio_qt`. Run `run_studio.bat` or `python -m nba_live_studio` from there. README identifies 0.1.15-alpha. Subsequent work is installed in the source tree. The older 23 December handoff and resume ZIP predate changes described here. Avoid restoring them over current files.

| Toolbar game | Studio key | Murat's game directory | Tuning BIN location |
|---|---|---|---|
| 2005 | 05 | C:\Games\NBA LIVE 2005 | root |
| 06 | 06 | C:\Games\NBA LIVE 06 | root |
| 07 | 07 | C:\Games\NBA Live 07 | tuning |
| 08 | 08 | C:\Games\NBA Live 08 | tuning |

These locations are personal defaults for investigation. Studio remembers each installation via **Game Folder**. Other users can install anywhere. Inspect stock DBFs under `database/Origdb`. Use copies for write tests. Keep game and save files intact during research.

## Current parity

The original checklist covers 21 categories. Twenty have implementations across applicable games. This count describes that checklist only. Game-specific mechanics and diagnostic previews matter when comparing results.

| Capability group | Coverage |
|---|---|
| Overall, dunk/layup, shooting range, three-point tendency and style, scoring area, bulk derived calculations | All four games |
| FSS eligibility, recommendation, guided selection, dunk interaction and bulk FSS | 06, 07 and 08. No FSS in 2005 |
| Trade valuation, annual salary, contract term diagnostics, contract generation | All four games. Trade / Salary is a read-only preview |
| CASHRESIGN | 06, 07 and 08. 2005 uses a separate MIN_TARGET percentage |
| Custom body identification | All four games |
| WORKETHC repair | 06 only. Optional repair with backup |
| **Team logo creation** | All four games. Native-game validation pending |
| **NBA 2K14 conversion** | 2005 and 06 complete for DBF export. **07 and 08 pending** |

## Team logo update

The final seven 07 and eight 08 PSDs supersede the earlier EBO variants and team-specific manifest. See [LOGO_CREATOR.md](../docs/features/LOGO_CREATOR.md). No suffixes are needed. Score is supported in both, Jsel in 08 only, and Portrait Large saves two packages. All 17 reference packages matched the stock bytes when rebuilt with their own pixels. Offscreen UI testing covered both games. Gameplay verification remains open.

## Later job · roster conversion

Read [Roster conversion](Roster_Conversion_2026-12-24.md). Both 2002–03 ROS samples are in the project root. Use ending year **2003**. Four fresh conversions inserted 464 players each. The installed manual match editor supports package and speech changes. Murat confirmed that 2005 uses PLAYERID for speech. Keep APPEARID linked and reject occupied IDs. Live 06 has separate SPEECHID. The player report updates after manual edits, while summary and warning files describe the original export.

## Evidence and implementation map

| Topic | Start here |
|---|---|
| Calculations, Create Player and bulk | [DERIVED_FINDINGS.md](../docs/research/DERIVED_FINDINGS.md), [SHOOTING_FSS_FINDINGS.md](../docs/research/SHOOTING_FSS_FINDINGS.md), [DUNK_PACKAGES.md](../docs/features/DUNK_PACKAGES.md). Follow `calculations.py` through `roster.py` and `operations.py` inside nba_live_studio |
| FSS | First section of [FSS_0708.md](../docs/features/FSS_0708.md) supersedes older open questions. See `fss_later.py` and `guided_fss.py` |
| Tuning and economics | [COMMON_BIN.md](../docs/technical/COMMON_BIN.md), [TUNING_0708.md](../docs/technical/TUNING_0708.md), [TRADE_2005.md](../docs/technical/TRADE_2005.md), [CONTRACT_EXPECTATIONS.md](../docs/features/CONTRACT_EXPECTATIONS.md), [CASHRESIGN.md](../docs/features/CASHRESIGN.md) |
| Player bodies | [BODYTYPE_2005.md](../docs/features/BODYTYPE_2005.md) and `body05.py`. Type 9 selects custom in 2005, type 3 in later games |
| Earlier context | `handouts/Creation_Studio_Comprehensive_Technical_Handoff_2026-12-23.md` and `handouts/RESEARCH/` |

**Preserve these distinctions.** In 07/08 valid user-selected dunk packages survive recalculation. Repair only invalid unlocked choices. For FSS, a VALIDSSTAR bit grants Superstar. Otherwise a positive score grants base Star. SUPERSTAR records selection. The 08 original defensive scores can be reproduced with higher minima, but native edit rules govern recalculation. The historical authoring process remains unverified.

## Verification and delivery

Use `python -m unittest discover -s tests -v` from the root for the suite, or target the affected tests. Set QT_QPA_PLATFORM to offscreen for headless Qt checks. Dependencies are listed in requirements.txt. The previous session kept test dependencies, intermediate exports and patches under `C:\Users\Murat1\Documents\Codex\2026-12-23\cr` in work and outputs. Those folders are optional. The live source tree is authoritative.

Keep changes scoped, retain existing local edits, and distinguish executable analysis, emulation, file comparisons and live gameplay tests in results. Deliver the installed changes and a ZIP with project-relative paths. Update the handouts as parity work progresses.
