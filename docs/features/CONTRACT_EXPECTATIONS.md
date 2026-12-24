# Contract expectations

In Trade / Salary, load cashdata.bin or the tuning folder, select a player and set the valuation date. The preview lists each possible preferred term, its share of the 10,000 term draw pairs and the minimum and maximum total in game salary units. Generate contract sample uses Studio draws. Changing inputs reuses those draws until the next sample or page rebuild. Results are read-only. This models a generated request. Re-sign expectations and offer acceptance use separate logic.

To replay, include contract_draws in the player JSON for the tuning command alongside AGE, POSITION, YEARSEXP and OVERALLRTG. For example, [4, 50, 4, 2] selects the bucket, then length, then two annual variations for a two-year term. Supply another variation for each additional year. The CLI reports years and total_salary_units. Include trade rating fields if loading tradeval.bin too.

## Calculation

Clamp age to 18 through 37, experience to 0 through 10 and rating to 0 through 99. Select a rating percentage by experience and integer rating divided by five. Zero returns one year at the experience minimum without draws. In 2005 the generator uses the unadjusted table percentage, even when the separate annual salary preview interpolates. In 07 and 08 add the rating remainder modulo five for nonzero percentages below 95. Apply position and age percentages in turn, then the salary range percentage, dropping the fraction at every step. Add the experience minimum.

Age and overall (below 51, 51 through 75, or at least 76) select three term weights. Draw 0 through 99 and subtract each skipped weight. In 2005 advance only on greater than. In 07 and 08 advance on equality too. With second draw d from 0 through 99 the three outcomes are:

| Game | First | Second | Remaining |
|---|---|---|---|
| 2005 | 1 + d//50 | 3 + d//33 | 6 + d//50 |
| 06 | 1 + d//50 | 3 + d//50 | 5 + d//50 |
| 07, 08 | 1 + d//50 | 3 + d//50 | 5 |

The installed 07 and 08 age-29 middle group totals 105. The age-32 high group totals 95. All indices beyond the first two produce five years, so the preview uses the remaining draws without rescaling. Each year independently contributes floor(base times (95 + draw) divided by 100), with draw from 0 through 4.

## Native validation

| PC game | Caller | Generator | Salary helper |
|---|---|---|---|
| 2005 | 0x4DE8AA | 0x63F840 | 0x63F3A0 |
| 07 | 0x5C4F66 | 0x6AD550 | 0x6AD380 |
| 08 | 0x5DDC56 | 0x6D5CA0 | 0x6D5B20 |

Emulated each generator with the installed cashdata payload at object offset 8. Substituted controlled bounded random draws and compared the returned total and output term with Studio. All 2,400 cases per edition matched, including every supported length. The experiment does not reproduce a running game's random sequence.
