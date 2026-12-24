# Native PC derived calculations

Executable addresses are virtual addresses for the builds identified in [COMMON_BIN.md](../technical/COMMON_BIN.md).

- NBA Live 2005 player edit routine at 0x53BEC2 through 0x53BF6E writes shooting range, three-point style, attempt tendency, dunk package and scoring area. Its create-player path includes matching writes at 0x54BBA5 through 0x54BC56. The dunk routine is 0x4C8F30. The previous Studio 2005 calculation used the 06 dunk mapping, which differs, so existing saved package values are not rewritten until the user calculates them.
- Live 07 edit routine at 0x54788A through 0x54794D writes the same shooting range, style, attempt and scoring fields. The corresponding 08 routine is at 0x5689AE through 0x568A7D. Live 08's scoring routine at 0x4F3590 jumps to 0xE4318F in this executable.
- The matching 07 and 08 dunk calculation bodies start at 0x4EEDF0 and 0x4F3460. No direct call or absolute pointer reference was found in these executables. Their execution context and interaction with the later FSS fields remain unverified. Studio preserves DUNKPACK and FSS fields for those games.
- The 2005/07/08 shooting and scoring formulas match the existing 06 derived calculation on the examined paths. Live 2005 also uses the same attempt-tendency thresholds in its player editing path.
- User-triggered calculations operate on available DBF fields. Changes must still be saved through the roster workflow. Existing user-authored fields can be replaced when these calculations are explicitly requested.

The routines were inspected statically. No in-game Create Player or Dynasty test has yet validated the resulting values.
