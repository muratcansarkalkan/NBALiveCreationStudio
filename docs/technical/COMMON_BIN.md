# PC salary and offseason tuning

Open a roster and use **Trade / Salary → Load tuning folder**. Choose the installation root or an extracted folder. For 07 and 08 the browser uses the tuning subfolder when present. The Tuning files tab displays structured data alongside a raw view. Loading and reporting are read-only.

## Live 2005, 07 and 08 PC findings

The installed 07 and 08 work ethic rows are exactly the cumulative sums of the corresponding 06 rows. This supports a data-format explanation for the 06 issue. All three games scan until draw <= threshold. The later files keep every draw in range despite the absence of a five-column stop. A modified row could still fail. The comparison includes equality, so the middle row gives 21 first-column and 19 last-column draw values.

| DESTINY | 07 and 08 thresholds | Counts for WORKETHC 0 to 4 | Draws past row |
|---|---|---|---:|
| 0–2 | 12 27 47 72 100 | 13 15 20 25 27 | 0 |
| 3–5 | 20 40 60 80 100 | 21 20 20 20 19 | 0 |
| 6–8 | 30 55 75 95 100 | 31 25 20 20 4 | 0 |

The 07/08 generators select file offset 2269 + 5 × floor(DESTINY / 3) at 0x5F1361 and 0x60D0EF. Helpers 0x4F3900 and 0x4F8100 call the random function with 100 and compare without subtracting. Field 0x9E receives the index and 0x3A receives DESTINY. The 2005 executable has no matching WORKETHC field in this path.

### Live 2005 age tables

The routine at 0x529BA0 processes in-season players. At 0x500A52 the game derives SCRATCH1 from the elapsed day count divided by 365, truncated, minus 18 and floored at zero. These ages can differ from a calendar birthday. Both tables use draw < threshold for draws 0 through 99.

- Retirement at 0x529A70 uses file 2123–2157. The age test skips ages through 34, leaving row zero unused here. At 35 the player must have zero YEARS_LEFT. Ages 35 through 40 index rows 1 through 6. Age 41 shares row 6. Age 42 and above goes directly to 0x5298B0, which changes team assignments and clears INSEASON and INPLAYOFF. Overall bands start at 0, 58, 68, 78 and 90.
- Height growth at 0x4DE9F0 uses file 2158–2192. Rows cover age 18 or younger through age 22. Seven two-inch bands cover 74–87 inches. Success adds one to appearance HEIGHT. For example, a 19-year-old at 76 inches has threshold 18.

### Salary cap and mid-level contracts

| Game | Cap start | Increase per update | Mid-level base | Fixed raise | Cap load and update VAs |
|---|---:|---:|---:|---:|---|
| 2005 | 43,840 | 500 | — | — | 0x5CCB6C and 0x5CC19E |
| 06 | 49,500 | 500 | — | — | 0x5DA067 and 0x5875C5 |
| 07 | 53,135 | 1,000 | 5,215 | 417 | 0x5BEE45 and 0x62AFD1 |
| 08 | 55,630 | 1,000 | 5,356 | 428 | 0x5D7AC8 and 0x649A11 |

Values use game salary units. In 07 and 08 the CONTRACT_MID_LEVEL registration maps to type 1 at 0x588ED4 and 0x599332. The corresponding schedule branches at 0x6AD7EF and 0x6D5F5F read words 48 and 50, multiply and truncate after dividing by 100. Each subsequent year adds this same amount to the prior salary. Both samples use 8 percent. Eligibility and event timing remain outside these static checks.

The JSON report now uses initial_salary_cap and salary_cap_increment across editions, plus mid_level_first_year_salary and mid_level_raise_percent in 07/08. The formerly unnamed tail tables appear under retirement and height_growth in 2005 and rookie_WORKETHC_by_DESTINY in 07/08. All addresses refer to the inspected PC builds.

| Game | Executable SHA-256 |
|---|---|
| 2005 | af79f88ec7c18ef18d60bbc1965f64a0237ab11385b7d1fb2cfa1abb369ea74b |
| 07 | 2f2fcbfb1fe6ee513cddbe2c0d50e0a1ee6aa3a30db8bad4ed58e3bce1597216 |
| 08 | 54e5a6b1f41b0e45783e7ffdf97bdf9a43daa4aaef1310efa89f1bae981f3161 |

## Live 06 PC findings

These observations apply to nbalive06.exe with SHA-256 4ea37d103ee80cd43d26f5680d6e345dd7be92bfa1d3fa6d31cfa8857161e9dc. Addresses are virtual addresses. This section supersedes earlier unknown labels in the 06 handout.

**Salary cap.** At 0x64DC96 the cash payload starts at object +8. Initialization at 0x5DA067 reads unsigned word +0x34 (file 44, 49,500) and stores it in both the Dynasty and cash objects at +4. At 0x5875C5 the event handler adds unsigned word +0x36 (file 46, 500) to the running cap and synchronizes both copies. The first update from the initial value gives 50,000. Event frequency and the current cap of a saved Dynasty are outside this calculation. At 0x64DCF0 the game totals CASH_YEAR for records matching CASH_TEAM. At 0x6576D7 and 0x65D412 it subtracts that payroll from the running cap.

**Rookie work ethic.** File bytes 2196–2210 are three rows of five. At 0x547242 an age profile supplies the initial envelope index. At 0x547271 the address calculation is object base + 5 × (440 + floor(index / 3)). Subtract four for the file offset. The player field registry identifies the index written at 0x5472F9 as DESTINY (0x3A), and the selected column written at 0x5472BC as WORKETHC (0x9E). A matching lookup appears at 0x4D3150.

| DESTINY | Stored bytes | Counts selecting columns 0 through 4 | Draws past row |
|---|---|---|---:|
| 0–2 | 12 15 20 25 28 | 13 3 5 5 3 | 71 |
| 3–5 | 20 20 20 20 20 | 21 0 0 0 0 | 79 |
| 6–8 | 30 25 20 20 5 | 31 0 0 0 0 | 69 |

The call to 0x6347C0 supplies a draw from 0 through 99. At 0x547292–0x5472AC the code advances while the draw exceeds the current byte, without subtracting weights or checking a five-column limit. For example, draw 16 in the first row selects column 2. Although each row sums to 100, interpreting these as ordinary weights gives different results. The counts enumerate possible draw values, not observed frequencies. Studio stops at the row boundary and reports unmatched draws. The native scan can reach the next row or constructor field IDs, so the ASCII file suffix cannot predict the final stored value. Runtime persistence remains untested.

For 06, JSON keys initial_salary_cap, salary_cap_increment and rookie_WORKETHC_by_DESTINY replace unresolved_u16_at_0x2c, unresolved_u16_at_0x2e and unidentified_active_bytes_0x894 respectively. The raw view retains all original bytes.

## Salary

All file offsets are decimal. The eleven minimum and maximum pairs start at zero as little-endian unsigned 16-bit values. All four games use 44 and 46 for the initial cap and cap increment. Live 07/08 add the mid-level base and raise percentage at 48 and 50. The 2005 and 06 samples share all eleven limit pairs and the entire age table. Their position factors are 105/100/98/100/105 and 100/100/100/100/100 respectively in C through PG order. The 07 and 08 samples differ only in minima and the words at 44 and 48.

| Game | Bytes | Position factors | Rating table | Age table | Term table | Possible years by bucket |
|---|---:|---:|---:|---:|---:|---|
| 2005 | 673 | 48 | 53 | 273 | 493 | 1–2 / 3–6 / 6–7 |
| 06 | 673 | 48 | 53 | 273 | 493 | 1–2 / 3–4 / 5–6 |
| 07 and 08 | 680 | 52 | 57 | 277 | 497 | 1–2 / 3–4 / 5 |

The 2005 baseline at VA 0x63F430 calls 0x63F3A0. As in 06, clamp age to 18–37, experience to 0–10 and overall to 0–99. Use overall divided by five for the column and add the remainder only for entries 1–94. Truncate after applying each percentage for position, age and salary range. Add the minimum last.

The term triplets use overall boundaries 51 and 76. For 2005 at 0x63F905 the first draw advances while strictly greater than the current weight, subtracting that weight. The second draw d is 0–99. The branches compute 1 + d//50, 3 + d//33 and 6 + d//50. Only 99 reaches six in the middle branch. In 07/08 the helpers at 0x519730 and 0x51D6E0 advance on equality too. The last branch writes five at 0x6AD640 and 0x6D5D90. Weights describe a selection path, not guaranteed offers.

## Offseason

| Game | Bytes | Ratings at 112 | Position records | Initial age | Age profiles | Final tables | Overwritten tail |
|---|---:|---:|---|---:|---:|---:|---:|
| 2005 | 2213 | 20 × 68 | 1472, 5 × 33 | 1637 | 1643 | 2123 | 2193 |
| 06 | 2232 | 21 × 68 | 1540, 5 × 34 | 1710 | 1716 | 2196 | 2211 |
| 07 and 08 | 2306 | 22 × 68 | 1608, 5 × 35 | 1783 | 1789 | 2269 | 2284 |

The first 112 bytes and internal profile field names follow the 06 research by structural correspondence. Each position has 13 physical attribute bytes followed by one modifier per rating. Each game has twenty 24-byte age rows. The 2005 trailing 70 bytes show two 35-byte tables with five and seven columns. The final 15 active bytes select rookie work ethic in 06, 07 and 08. The ASCII suffix is replaced by field IDs during construction. The 07/08 files are identical in these installations.

Static PC evidence (virtual addresses specific to the examined builds)

| Game | Constructor field map | Position record access | Age row | Final table access |
|---|---|---|---|---|
| 2005 | 0x500282 | 0x54B815 | 0x500371 | near 0x529B09 and 0x4DEA3E |
| 07 | 0x5153FB | near 0x5F10F1 | 0x5154F1 | near 0x5F1364 |
| 08 | 0x5196FB | near 0x60CF57 | 0x5197F1 | near 0x60D0F2 |

Offseason object offsets include four bytes before the file data. Salary offsets include eight. Matching layouts cannot identify the edition within each pair. Select the correct game. Static checks do not establish runtime Dynasty outcomes.
