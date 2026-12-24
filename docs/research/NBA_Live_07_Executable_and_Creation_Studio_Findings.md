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
