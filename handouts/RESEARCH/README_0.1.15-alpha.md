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

The integration uses the supplied v1.9.5 core and ratings modules with the v1.9.3 reader, helpers, lookups and templates. The Studio interface uses PyQt6. The converter calibrates the underlying Live ratings and calculates overall with the target game's formula. See [Ratings conversion](../../nba_live_studio/converter/RATINGS.md).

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
- [08 executable and schema findings](NBA_Live_08_Findings.md) includes exact build identification, field offsets, IDA addresses, mask logic and the sample validation breakdown. [07 executable findings](NBA_Live_07_Executable_and_Creation_Studio_Findings.md) covers the earlier profile.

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
- The supplied 07 and 08 sets have 12 byte-identical files. Cashdata, ditties, nbasched and rdraft differ. Only the supplied 08 folder includes simengin. Tradeval has 303 bytes and cashdata has 680 bytes in both later games. The salary factors and tables start four bytes later than in 06. See [tuning notes](TUNING_0708.md).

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

For 2005 and 06, open **Tools → Create Team Logo** or **Teams → GUI → Create Team Logo**. Export layered Photoshop templates or use `PhotoshopTemplates`. Export a single-frame PNG at the exact indicated dimensions, choose the logo type and team, build a preview and save to the game’s `nba` directory. The creator preserves base geometry and texture layout, updates internal references and backs up replacements. A loose `sgsm` file can take priority. See [LOGO_CREATOR.md](../../docs/features/LOGO_CREATOR.md) for all 16 game/layout combinations and dimensions. 07/08 generation is disabled pending verified bases.

## Verification

Run from the project root after installing the dependencies.

```bash
python -m unittest discover -s tests -v
```

- 198 automated tests passed with offscreen Qt on Linux. The suite covers DBF preservation, rollback, assets, roster switching, the 08 editor, converter safeguards and tuning layouts. Earlier C++ reference comparisons covered 100 DBF and 2,000 calculation cases for 2005/06. See [tests/README.md](../../tests/README.md).
- Real sample checks rendered all 10 supplied 07 Milwaukee and 11 supplied 08 Atlanta packages through the team asset lookup. The tuning browser opened 16 files for 07 and 17 for 08.
- The 2002–03 ROS sample inserted 403 players per game. The 1984–85 RED MC sample inserted 343 per game. All four DBF pairs reopened in Studio with no failed inserts. Generic faces were used for 7 and 247 players respectively. Missing speech matches varied by target. In-game behavior is unverified.
- The 07 reference loaded 75 DBFs and 742 linked player/appearance rows. The 08 NLSC0708 save loaded 48 DBFs and 1,076 linked rows. Opening the 08 UI and saving an unedited copy preserved all DBFs and `save.dat`. The 569 pre-existing 08 findings remained unchanged after the tested edits.
- Windows startup, redirected Documents and frontend jersey numbers were previously confirmed by the user. The 08 save still needs a Windows in-game load, gameplay and asset check.

**Other Tools** reserves Headshape Wizard, Jersey Editor and Audio Studio for future integration. Team creation, cross-game conversion, universal archive rebuilding and automated ID repair remain open. See [MISSING_FEATURES.md](MISSING_FEATURES.md) and [CONTRIBUTING.md](../../docs/development/CONTRIBUTING.md).

Application source is GPL-3.0-only. See [LICENSE](../../LICENSE) and [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). The converter includes DBF templates and lookup data. Supplied art and reference data retain their owners’ rights. Game executables, test saves and source ROS files are excluded.
