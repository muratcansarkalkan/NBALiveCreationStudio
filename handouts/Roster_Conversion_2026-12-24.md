# NBA 2K14 roster conversion in Creation Studio

**24 December 2026 · Operator guide and developer handoff**

Studio exports NBA Live 2005 and 06 rosters. For the supplied 2002–03 files, enter **2003** as the season ending year. Choose **SeasonSOS** for the earlier lineups or **Season** for the later lineups. Gary Payton starts in Seattle in SOS and appears in Milwaukee in Season. Ray Allen moves the other way.

## Convert a roster

1. Launch `run_studio.bat` in `C:\CodingReturn\NBALiveRemastered\NBALiveCreationStudio_qt`. Select the target game on the toolbar and open **Tools → NBA 2K14 Roster Converter**.
2. Choose a native NBA 2K14 PC `.ROS` file or a RED MC folder containing `Players.csv` and `Teams.csv`. Both supplied ROS files sit beside the launcher. Choose an existing output folder.
3. Enter the ending year, click **Review teams** and check each destination. For these files expect 29 NBA teams, including Seattle and New Jersey. Leave the dummy franchise out. Use **Save mapping** to reuse the assignments for the same game and year.
4. Click **Convert roster**. Each run creates a new `Live<target>_<year>_<suffix>` subfolder. Keep separate outputs when comparing versions.
5. Open **Player report** while the export is selected. Resolve failed or skipped players first, then filter **Generic face** and **Missing speech**. For 06 also check the speech status column for `generic_number`. Those rows do not appear under Missing speech.
6. Finish manual edits before using **Open in Studio**. If you already opened the output, reload it after editing to avoid saving stale data. Verify rosters, positions, free agents, appearances and IDs.

The export contains `players.dbf`, `appearance.dbf` and reports. It preserves special template records for teams 32–49, so DBF record counts can exceed the inserted count. For in-game testing use a copy of a compatible save, replace the two DBFs together and validate linked records. The converter does not generate companion tables, `save.dat`, artwork or speech recordings.

## Manual matches

Select an inserted player and click **Edit selected match**. Search for a package code or enter one manually. Search the speech list by name or number. Save writes directly to that export. The editor creates first-edit DBF backups with the `.bak` suffix. Keep a copy of the entire output if you need the reports restored too.

| Change | NBA Live 2005 | NBA Live 06 |
|---|---|---|
| Face | Writes players.PLAYERPKG and appearance.ID7 | Writes players.PLAYERPKG |
| Speech | Changes players.PLAYERID and linked appearance.APPEARID together | Updates players.SPEECHID independently |
| Occupied speech ID | Blocked if already used by another player or appearance | Multiple players may share speech |
| Example | Speech 363 requires PLAYERID and APPEARID 363 | SPEECHID 363 can be assigned to a different PLAYERID |

The 2005 speech rule was supplied by Murat. The editor's DBF behavior was tested. In-game audio was not independently verified. Changing the 2005 ID can affect history and other tables outside the export. A manual package change clears ISGENERATE when present. Check skin tone, eyewear and actual asset availability separately.

**Which files change?** The editor updates `conversion_players.csv`. The original `conversion_warnings.csv` and `conversion_summary.txt` retain their conversion-time results. Editing the report does not teach the next conversion a new match.

## Make future automatic matches reusable

Back up the relevant CSV under `nba_live_studio/converter/` first. Keep the headers and the original CSV format.

- **compare_v02.csv** controls identity matching. Check USE = TRUE, NAME, FNAME and BIRTHDATE (YYYYMMDD). The converter trims names, tries exact matching and a swapped order, and uses birth date to disambiguate duplicate matches. For a mononym with no first name it checks NAME.
- For a face, supply a valid ID7 and nonnegative SKINTONE. Check EYEWEAR. For speech, check PLAYERID and the SPEECH05 flag for confirmed 2005 candidates. A CSV entry cannot supply missing game assets.
- **genericfaces05_v01.csv** and **genericfaces06_v01.csv** supply fallback packages by game. For an actual player match, correct compare_v02.csv. **teamIDmatch.csv**, **colleges_v01.csv** and **nicknames_v01.csv** cover separate mappings.
- Run a fresh export and check the player report. Changes to a lookup file apply to future conversions.

## Reference results for the supplied files

The installed converter ran on 24 December 2026 with ending year 2003. Each run matched 29 distinct teams, inserted 464 players and had zero failures or skips. The output was temporary. All four runs flagged 27 players for review.

| Source | NBA team players | Free agents | Generic faces per target | Missing speech 2005 / 06 |
|---|---:|---:|---:|---:|
| 2002-03 NBA Season.ROS | 407 | 57 | 27 | 14 / 0 |
| 2002-03 NBA SeasonSOS.ROS | 419 | 45 | 27 | 14 / 0 |

The earlier test with 2002 reported 26 generic faces and 13 missing 2005 speech IDs. Use the table above for regression checks. Zero missing 06 speech IDs includes jersey-number fallbacks. The earlier source comparison found the same 464 names and matching 42 skills and 58 tendencies. Among them, 23 changed teams, 17 moved to free agency and 5 joined teams. Compare by identity because 440 players changed source row IDs.

## Developer entry points and the 07/08 extension

- `dialog.py` handles review, mappings, export and manual edits. `converter_core.py` handles source selection, matching, ID allocation, schema validation and reports. `dbf_utils.py` handles template DBFs. See `ratings.py`, `RATINGS.md`, `appearance.py` and `generaldata.py` for conversion rules.
- `ros_reader.py` supports packed strings and these UTF-16BE files. Their teams start at 0xDA57C, versus 0xDA4C8 in the packed layout. Markers 0x012F and 0x0130 select different string tables. Handle zero can be valid. Preserve both layouts and test with `tests/test_ros_layout.py`. The two sample files cover one UTF-16BE layout. Do not assume every edited ROS uses it.
- The 2005/06 workflow uses templates in `2005save` and `2006save`. For 07/08 first compare target DBF fields, widths, defaults, team IDs and special records with each installed Origdb. Add target-specific templates and mappings. Review every two-way game branch before enabling new targets.
- Reuse Studio's verified calculations after mapping the ratings. Calculate FSS eligibility before validating dunk packages. Check target-specific animation fields, 08 hot spots and signature moves, preserving unknowns where possible. Verify speech, package and team mapping separately for each game.
- Require unique PLAYERID and APPEARID sets that match each other. Reopen generated DBFs and exercise the manual editor, cancellation, occupied IDs, free agents and preserved special rows. Test both ROS samples and an available RED MC sample. Record live-game verification separately.

See [the project handoff](Creation_Studio_New_Chat_2026-12-24.md) for local paths, priorities and evidence.
