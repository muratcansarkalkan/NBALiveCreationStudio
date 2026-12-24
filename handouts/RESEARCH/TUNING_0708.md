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
