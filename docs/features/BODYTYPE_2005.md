# NBA Live 2005 player bodies

In Appearance, choose the player body using the numbered dropdown. Studio shows the current selection and checks for custom files using the configured game folder. A complete custom set can exist while the roster uses a standard body. Selecting 9 requires the appropriate assets for the intended result. No files are installed or reassigned automatically.

| BODYTYPE | Model stem |
|---|---|
| 0 | player_skinny |
| 1 | player_lean |
| 2 | player_med |
| 3 | player_cut |
| 4 | player_medcut |
| 5 | player_thick |
| 6 | player_thickcut |
| 7 | dummy (placeholder, no matching standard model found) |
| 8 | player_historic |
| 9 | player_ plus lowercased PLAYERPKG |

The stock bodytype.dbf lists only 0 through 6. The original appearance.dbf also uses 8 and 9. Its numeric BODYTYPE field is one character wide.

## Evidence from the installed nba2005.exe

- 0x4AA072 loads appearance field 7 into byte +0x29. 0x4B1A4C sign-extends it for attribute 0x102.
- 0x4AA5B7 reads players field 0x44 into +0x130. Attribute 0x144 retrieves this package at 0x4B1E98. The caller at 0x60CA30 lowercases it, with a separate czbase_ override when its internal flag is set. The Studio display describes the normal roster path.
- 0x5F99F8 branches on 9 to construct a player_ name. Other values use the pointer table at 0xBDF68C. The bounds check at 0x5F9A60 substitutes 8 for negative values and values above 9. Emulation of the dispatch through the table lookup agreed for all 256 signed-byte inputs, including the separate branch for 9.
- sgsm/common/xplrgeo.viv contains B, C and D models for all eight named generic stems. Custom files use player_<package>B.ebo, C.ebo and D.ebo in sgsm/players/plyrlodb.viv, plyrlodc.viv and plyrlodd.viv respectively. Studio also checks loose overrides. These checks establish filename presence only. Missing-file behavior in a live game was not tested.

## Original roster and archives

17 appearance records select 9 across eight packages (BADAVIS, BEWALLA, GATRENT, KAMALON, ROROGER, SHBRADL, SHONEAL and YAMING_). All have three files. Four additional complete sets are available for LeBron James and Tracy McGrady (both assigned 2), Robert Traylor and Oliver Miller (both assigned 5). These are observations from the installed data, not a hardcoded list.
