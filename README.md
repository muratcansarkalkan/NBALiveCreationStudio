# NBA Live Creation Studio

A PyQt6 desktop editor for **NBA Live 2005, 06, 07 and 08 on PC**. Edit roster DBFs, manage lineups, calculate player ratings, inspect game assets and build team logos. The Python application runs independently of the game. A game installation supplies previews, localized names and game-specific tuning.

**[User guide](USER_GUIDE.md)** · [Documentation index](docs/README.md) · [Player attributes](#player-attributes) · [Technical design](#technical-design) · [Tests](#tests) · [Contributing](docs/development/CONTRIBUTING.md)

## Run from source

Use Python 3.10 or later and a writable project folder. On Windows, run `install_dependencies.bat` once, then `run_studio.bat`. Both use the Python interpreter on your PATH. For an isolated installation, run these PowerShell commands from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nba_live_studio
```

Alternatively, install the package with `python -m pip install .` and run `nba-live-studio`. Runtime dependencies are PyQt6, NumPy, Pillow and pandas. See [requirements](requirements.txt), the [tested environment](requirements-tested.txt) and [package metadata](pyproject.toml). C++ is only needed for the optional reference comparison.

Select the game, choose **Open Roster** and select a folder containing `players.dbf`. Run **Validate** and use **Save As** to make a working copy. Set **Game Folder** to the installation root for that edition. **Asset installation and the Live 06 WORKETHC repair write immediately**, independently of roster saves.

## Game support

Features depend on the fields present in the loaded DBFs. The toolbar selects a game profile. It does not convert a save between editions.

| Feature | 2005 | 06 | 07 | 08 |
|---|---|---|---|---|
| Player, appearance, team, coach, jersey and raw DBF editors | Yes | Yes | Yes | Yes |
| Roster Manager, bulk edits, same-game player JSON | Yes | Yes | Yes | Yes |
| Overall, shooting fields and dunk calculations | Yes | Yes | Yes | Yes |
| Freestyle Superstar (FSS) | — | Guided | Guided | Guided fields |
| Manual dunk package chooser | — | — | Yes | Yes |
| Hot Spots / Moves | — | — | — | Yes |
| Salary and contract diagnostics | Yes | Yes | Yes | Yes |
| Negotiation field | `MIN_TARGET` | `CASHRESIGN` | `CASHRESIGN` | `CASHRESIGN` |
| Custom body type | 9 | 3 | 3 | 3 |
| Team logo templates | 8 | 8 | 7 | 8 |
| NBA 2K14 conversion target | Yes | Yes | — | — |

Trade / Salary is read-only. The 2005 trade calculation uses its own logic. The separate `tradeval.bin` loader applies to 06–08. The 08 editor exposes stored FSS data without guaranteeing that every selection affects gameplay. Headshape Wizard, Jersey Editor and Audio Studio are placeholders. The **Jerseys** roster page works independently of the planned Jersey Editor.

## Player attributes

These names follow **Players → Ratings** and [fields.json](nba_live_studio/fields.json). Ratings are game inputs, not real-world percentages. For example, setting 3 Point to 85 does not predict 85% shooting. Use the 0–99 range for ordinary ratings. Package IDs, style codes and bit fields have their own meanings.

| Studio label | DBF field | Meaning |
|---|---|---|
| Overall | `OVERALLRTG` | Stored summary calculated from primary position and rating weights. |
| Field Goal | `FGPBASE` | Base field-goal shooting ability. |
| 3 Point | `THREEPTBAS` | Three-point shooting ability. |
| Free Throw | `FTPBASE` | Free-throw shooting ability. |
| Inside Scoring | `INSIDESC` | Finishing and scoring close to the basket. |
| Dunk | `DNKABILITY` | Dunk ability, one input to package eligibility. |
| Steal / Block | `STLABILITY`, `BLKABILITY` | Taking the ball and blocking shots. |
| Off. / Def. Rebound | `OREABILITY`, `DREABILITY` | Rebounding at the offensive and defensive ends. |
| Ball Ability / Dribble | `BALABILITY`, `DRIBBLE` | Separate ball-skill and dribbling ratings. |
| Offense / Defense | `OFFABILITY`, `DEFABILITY` | General offensive and defensive ability. |
| Speed / Quickness | `SPEED`, `QUICK` | Movement speed and quickness are separate inputs. |
| Jump / Strength | `JUMP`, `DSTRENGTH` | Leaping ability and physical strength. |
| Durability / Fatigue | `DHARDY`, `FATIGUE` | Durability and fatigue-related ratings. |
| Primacy | `PRIMACY` | Offensive priority. Studio excludes it from the 06–08 overall formula. |
| Shoot Range / 3PT Tendency | `DSHOOTRANG`, `THREEPTATT` | Shooting range and inclination to attempt threes. Recalculation can replace manual values. |
| Dunk Package | `DUNKPACK` | Regular animation package ID. A higher ID does not imply greater ability. |
| 3PT Style / Score Area | `THREEPTSTY`, `SCOREAREA` | Shooting style and scoring-area codes used by the game. |

**Calculate Overall** changes the summary. **Calculate Derived Fields / Overall** also updates applicable shooting, package and FSS values. Run the broader calculation before setting intentional manual overrides. Studio uses the 06 overall weights for 07 and 08. See [calculation data](nba_live_studio/calculation_data.json), [derived values](docs/research/DERIVED_FINDINGS.md), [shooting](docs/research/SHOOTING_FSS_FINDINGS.md), [FSS](docs/features/FSS_0708.md) and [dunks](docs/features/DUNK_PACKAGES.md) for details and evidence limits.

### Record relationships

| Key | Relationship and editing consequence |
|---|---|
| `players.PLAYERID` | Links to `appearance.APPEARID` and player history. Keep paired records aligned. In 2005, speech also uses the player ID. Later editions have `SPEECHID`. |
| `TEAM` | References `teams.TEAMNUM`. `CASH_TEAM` records contract ownership and `ORIGTEAM` records origin. Moving a player does not rewrite those fields. |
| `POSITION`, `POSITION2` | Primary and secondary roles. Codes 0–4 are C, PF, SF, SG, PG. |
| `ROSTERPOS` | Lineup slot. Ordered teams use starters 0–4, bench 5–11 and IR 12–14. |
| `PLAYERPKG` | Asset identifier used by portraits and model references. It can be shared independently of player identity. |
| `TEAMCODE` | Team classification. Asset lookups use `TEAMABR2` or `TEAMABR4`. Jersey lookups also use `SHPNAME`. |
| `DELETED` | Logical removal where supported. A physical DBF deletion marker is separate. |

## Technical design

The [application package](nba_live_studio) separates Qt widgets from record editing and calculation code.

| Module | Responsibility |
|---|---|
| [ui.py](nba_live_studio/ui.py), [field_controls.py](nba_live_studio/field_controls.py), [lookups.py](nba_live_studio/lookups.py) | Main window, guided fields, filter models, localization and saved game paths. |
| [dbf.py](nba_live_studio/dbf.py), [roster.py](nba_live_studio/roster.py) | Schema-aware parsing, record serialization, linked rows and staged saves. |
| [player_ops.py](nba_live_studio/player_ops.py), [operations.py](nba_live_studio/operations.py), [validation.py](nba_live_studio/validation.py) | Player packages, previewable operations and consistency checks. |
| [calculations.py](nba_live_studio/calculations.py), [fss_later.py](nba_live_studio/fss_later.py), [dunk_packages.py](nba_live_studio/dunk_packages.py) | Ratings, ability eligibility and package constraints. |
| [tuning.py](nba_live_studio/tuning.py), [diagnostics.py](nba_live_studio/diagnostics.py) | BIN readers and player valuation diagnostics. |
| [assets.py](nba_live_studio/assets.py), [ea.py](nba_live_studio/ea.py) | Asset lookup, archive parsing, decompression, texture decoding and static rendering. |
| [logo_creation.py](nba_live_studio/logo_creation.py), [logo07.py](nba_live_studio/logo07.py) | Fixed-size texture replacement, template export and paired portrait installation. |
| [converter/](nba_live_studio/converter) | NBA 2K14 input readers, team mapping, rating conversion, target tables and reports. |

### DBF and save behavior

Studio loads root-level DBFs by case-insensitive name. It requires `players.dbf` and rejects duplicate table names. The combination of `GOTOMOVE`, `SIGSHT1`, `GTMHOTSPOT`, `HOTSPOT_0` and `HOTSPOT_13` triggers 08 detection. Choose the correct profile manually for partial schemas.

The writer retains unedited bytes, physical deletion markers, field descriptors, padding and trailers. It appends records before the trailer. Text uses Latin-1. Unsupported characters and values that exceed field widths can fail validation or serialization. Raw edits do not update foreign keys automatically.

**Save** stages changed DBFs in `.studio-save-*`, backs up existing targets under `StudioBackup-<timestamp>` and replaces files individually. If replacement fails, Studio attempts to roll back already replaced DBFs. **Save As** writes all loaded tables, copies missing root-level companion files and switches the active folder. This is not a recursive backup. Existing companions remain untouched.

### Assets and packaging

The game root is stored per profile via Qt settings. Loose files take priority in `sgsm`, `nba`, then `faces`. The resolver also checks archives and applicable uniform subfolders. Supported static formats include BIGF/BIG4, RefPack, APT 3/5/6/7/8, CONST, UI EBO, ShpF and SHPI. The renderer does not run the game’s ActionScript or reproduce every dynamic effect.

Keep the converter DBFs, lookup CSV/JSON files, logo bases and [Photoshop templates](PhotoshopTemplates) with the source. The [ignore rules](.gitignore) exclude local saves, ROS inputs, generated conversion folders, scratch files and backup directories. Use `local/` for private test data and exported player JSON. Check staged files before publishing.

## Tests

Run from the repository root with the application dependencies installed.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
python -m unittest discover -s tests -v
```

For a focused logo check, use `python -m unittest discover -s tests -p "test_logo*.py" -v`. See [test notes](tests/README.md) for synthetic fixtures and the optional C++ comparison. File round trips and offscreen UI tests do not establish native gameplay behavior.

## Further reading

- [User guide](USER_GUIDE.md) and [logo dimensions and file names](docs/features/LOGO_CREATOR.md)
- [2005 bodies](docs/features/BODYTYPE_2005.md), [2005 trade valuation](docs/technical/TRADE_2005.md), [contract expectations](docs/features/CONTRACT_EXPECTATIONS.md) and [re-sign calculations](docs/features/CASHRESIGN.md)
- [Common BIN files](docs/technical/COMMON_BIN.md), [07/08 tuning](docs/technical/TUNING_0708.md) and [08 schema findings](docs/research/NBA_Live_08_Findings.md)
- [Converter ratings](nba_live_studio/converter/RATINGS.md) and [conversion workflow](handouts/Roster_Conversion_2026-12-24.md)

Application source is licensed under [GPL-3.0-only](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for dependencies and supplied data. Game art and reference assets retain their owners’ rights.
