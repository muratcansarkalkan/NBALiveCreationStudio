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
