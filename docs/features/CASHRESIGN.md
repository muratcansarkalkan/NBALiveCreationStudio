# Re-sign expectations in Trade / Salary

Load the matching cashdata.bin. The 07 and 08 panel shows both salary sources independently for stored contracts. The sample uses the freshly generated expected annual amount. Results are read only, in game salary units. The game chooses one draw. Offer acceptance and the live RNG sequence are outside this calculation.

## 07 and 08

The routines at 0x5C50D0 and 0x5DDDC0 write players field 0xA0 through 0x6B0F10 and 0x6D91B0. Flag 0 selects CASHYR_EXP (calls 0x5C54B5 and 0x5DE1C5). Flag 1 selects CASH_YEAR (0x5DD3EC and 0x5DD87A in 07, 0x5F82BC and 0x5F87BA in 08). The expectation generators store CASH_TOTAL divided by PREF_LEN in CASHYR_EXP via 0x6B0FB0 and 0x6D9250.

| Overall | Annual percentage for draws 0 / 1 / 2 | Ceiling as percentage of average |
|---|---|---|
| 0-39 | 90 / 89 / 88 | 100 |
| 40-70 | 99 / 100 / 101 | 108 |
| 71-80 | 102 / 103 / 104 | 115 |
| 81-90 | 105 / 106 / 107 | 120 |
| 91-99 | 108 / 109 / 110 | 125 |

1. Divide CASH_TOTAL by PREF_LEN to obtain the average. Truncate every division separately. Studio handles generated terms of 1 to 5 years and treats zero as unset.
2. Apply the draw percentage to the selected annual salary. Clamp this amount between the average and the ceiling percentage of the average.
3. Look up the cashdata.bin limits for YEARSEXP clamped to 0 through 10. Raise amounts below the minimum to the minimum. Otherwise, if above the maximum, take the smaller of the amount and 105% of the selected annual salary. This can still exceed the table maximum.
4. Multiply by PREF_LEN. The discarded remainder means the result can fall slightly below CASH_TOTAL.

## 2005

The original players.dbf has no CASHRESIGN field. The executable contains no CASHRESIGN name. At 0x4DE994 the contract routine reads ISMINIMUM via 0x63F530 and writes MIN_TARGET (0x53), a percentage. Minimum players get 100. Others add a draw from 0 to 4 to 85 for overall below 51, 90 for 51 through 75 or 95 for 76 and above. The panel shows both possibilities if the logical field is blank. This does not establish a separate re-sign total.

## Verification

Emulated the installed x86 routines with controlled player accessors, manager and age helper stubs, and fixed draws. The 07 and 08 salary limit readers and field setters ran against the original cash tables and simulated player records. Each game matched 3,240 results across 10 ratings, 3 experience levels, 3 terms, 6 salary pairs, 2 flags and 3 draws. The 2005 target block matched 600 results across ratings 0 through 99 and both minimum states. No live dynasty was run. The existing 06 routine remains separate.
