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
