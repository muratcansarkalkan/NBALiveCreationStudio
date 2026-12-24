# NBA Live 2005 trade values

Open Trade / Salary and select a player. Studio reads offdefinit.dbf and offdeflist.dbf from the open roster. If both are absent, choose the 2005 game folder to use database/Origdb. Studio keeps the two tables together. Results are read-only and do not regenerate PRIMACY or predict trade acceptance.

## Evidence and scope

At 0x646980 the game loads ten weight profiles and eighteen limits in query order. The stock order is C, PF, SF, SG, PG on offense, then the same positions on defense. At 0x64A7D1 the caller reads position. The indirect call at 0x64A8AE dispatches through slot 0x28 of the table at 0xB65D98 to 0x646AE0. Twenty rating IDs at 0xBE26B8 select the inputs. Each product is stored as float32 and converted separately by FISTP. Count successive thresholds at or below the total, stopping at the first higher one or at 18. The four outputs are RAWOFFVAL, RAWDEFVAL, OFFVALUE and DEFVALUE.

In isolated x86 emulation, starting at 0x42412A with truncation set, FNINIT and the call to 0x422594 produced control word 0x023F. This is nearest with ties to even. The setter uses mask 0x30000 for precision. It does not force rounding on its own. The test resumed at 0x64A891 with the original virtual table, DBF-derived arrays and emulated player accessors. It stopped at 0x646BEC after all four writes. This verifies the initialized path under controlled conditions. The intervening game session was not executed and the live Dynasty control word remains unobserved.

All four results matched for 678 installed original records and 54 controlled threshold cases. Robinson returned offense 834 (tier 14) and defense 370 (tier 6). The original and saved rosters had 676 zero and two blank raw totals on both sides, so stored values were unsuitable as reference results.
