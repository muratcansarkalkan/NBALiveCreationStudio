# NBA Live 06 PC — Creation Studio / roster and contract findings for IDA

Prepared 2026-11-18. Scope: executable research retained by the **2K13/14 to 05–06 roster conversion / NBA Live Creation Studio** project: player fields, FSS, contracts, trade valuation and external tuning. Launcher/audio/rendering findings from other projects are outside this reference.

## 1. Target, address conventions and evidence

| Item | Value |
|---|---|
| Executable | `nbalive06.exe`, 32-bit PC PE |
| Image base | `0x00400000` |
| SHA-256 | `4ea37d103ee80cd43d26f5680d6e345dd7be92bfa1d3fa6d31cfa8857161e9dc` |
| Address convention | All eight-digit addresses below are image virtual addresses, not file offsets |
| Rebase | `RVA = VA - 0x00400000`; add the IDB's actual image base to that RVA |
| Names | Suggested descriptive IDA names; not recovered original PC symbols |
| Current verification | Retained executable SHA-256 matched; selected functions, instruction sites, globals, resource strings and embedded field records rechecked on 2026-11-18 |

Evidence labels:

- **E:** isolated routine behavior checked against original instructions by the previously delivered x86 emulation harness. This does not prove every lifecycle/caller.
- **S:** statically checked against the matching retained executable for this reference.
- **D:** documented in the retained executable research/validation package; details are described in its notes, with no claim of new in-game verification.
- **Unresolved:** insufficient evidence for a complete semantic name, formula or address. No address is invented to fill a gap.

Function-entry tables can be used for function names. Instruction-site tables are for labels/comments inside an existing function. Internal player field IDs, object offsets, vtable slot offsets and BIN file offsets are **different namespaces**; do not enter them as standalone executable addresses. Artificial `0x01000000`/`0x01800000` emulator fixture pointers are deliberately excluded.

## 2. Function-entry index

Names with `Partial`, `Slot` or `Consumer` intentionally describe the limited recovered behavior. Class ownership is descriptive unless the layout is independently established.

| VA | Suggested IDA name | Evidence | Behavior |
|---|---|---|---|
| `0x004D2BF0` | `PlayerContracts__GenerateCashResign` | E | Generate CASHRESIGN from overall, current annual salary, preferred term, total floor and Rand(3). |
| `0x004D6E20` | `PlayerEvolution__ScoreFssCategory` | S | Three rating minima and five position weights; 11-byte category record at this+0x265+11*category. |
| `0x004D70C0` | `PlayerEvolution__FssIndexToMask` | S | Convert native category index 0–7 into its SUPERSTAR bit; jump table at 0x004D7114. |
| `0x004D7140` | `PlayerEvolution__SplitFssMask` | S | Decode mask into offensive and defensive category indices; missing side starts at -1. |
| `0x004D7190` | `PlayerEvolution__ApplyFssDunkPackageChange` | S | For changed offensive category, write FSS-specific DUNKPACK (field 0x39). |
| `0x004F5E90` | `PlayerContracts__GenerateExpectationForPlayer` | D | Caller of 0x00654350; writes total expectation to CASH_TOTAL and output term to PREF_LEN. |
| `0x004F9810` | `PlayerEvolutionData__CtorLoadPlyrevol` | S | Request plyrevol resource; copy tuning data and initialize selector-to-player-field map. |
| `0x004F9910` | `PlayerEvolutionData__ScalarDeletingDtor` | S | Destructor/free wrapper using the same 0x00BA82B4 vtable. |
| `0x004F9B60` | `PlayerEvolution__EvaluateFss` | S | Score offense indices 0–5 and defense 6–7; retain eligible selections, choose best alternatives, write VALIDSSTAR, return recommended active mask. |
| `0x004F9D10` | `PlayerEvolution__UpdateFssPackageForMask` | S | Read current SUPERSTAR; decode old/new masks and update package when category changes. |
| `0x0051CB30` | `ContractUI__GetExpectedContractLength` | S | Resolve selected player and return field 0x50 (PREF_LEN). |
| `0x0051CB50` | `ContractUI__GetExpectedTotalSalary` | S | Get CASH_TOTAL; when requested years differ, signed integer divide by PREF_LEN before multiplying requested years. |
| `0x006347C0` | `GameRandom__RandLimit` | D | Update 32-bit state; extract 16 bits, multiply by limit, shift right 16. Validated consumers use 0..limit-1. |
| `0x0064DC30` | `DynastyContext__SetSlot08DC` | S | Store supplied pointer at this+0x8DC; semantic owner type is provisional. |
| `0x0064DC40` | `DynastyContext__SetCashData` | S | Store supplied pointer at this+0x8E0. |
| `0x0064DC50` | `CashData__RoundFloatX87` | S | FLD/FISTP float-to-integer helper; depends on x87 rounding mode. |
| `0x0064DC60` | `CashData__CtorLoadCashdata` | S | Request cashdata; copy 674 bytes into this+8; publish at context+0x8E0. |
| `0x0064DCD0` | `CashData__Dtor` | S | Restore vtable and clear context+0x8E0. |
| `0x0064DE30` | `CashData__CalculateAdjustedPercentage` | E | Rating bucket/remainder, position and age factors; subordinate to annual salary function. |
| `0x0064DEC0` | `CashData__CalculateAnnualExpectation` | E | Clamp age/experience/overall; interpolate annual amount between minimum and maximum. |
| `0x0064DF40` | `CashData__UpdateIsMinimumFromRating` | D | ISMINIMUM uses whether raw rating-matrix entry is zero, independently of final computed salary. |
| `0x0064DFE0` | `CashData__IsSalaryAtExperienceMinimum` | D | Compare supplied salary with experience-indexed minimum. |
| `0x0064E170` | `CashData__BuildSalarySchedule` | D | Arithmetic salary progression from total/term/signed raise; x87 rounding, shortfall correction, negative reversal. |
| `0x00650FE0` | `PlayerContracts__GetCashTotal` | S | Direct player field 0x4B getter; extra context argument does not change this wrapper into CASHRESIGN getter. |
| `0x00650FF0` | `PlayerContracts__GetCashTotalByIdentity` | S | Construct player-query object from identity; read CASH_TOTAL and destroy temporary. |
| `0x00651030` | `PlayerContracts__QualifiesForBirdRightsWithContext` | S | Require context argument zero, BIRDRIGHTS>=3 and matching TEAM. |
| `0x00651080` | `PlayerContracts__QualifiesForBirdRights` | S | BIRDRIGHTS>=3 and TEAM matches evaluated team. |
| `0x006510D0` | `PlayerContracts__QualifiesForBirdRightsByIdentity` | S | Temporary player-query variant of BIRDRIGHTS>=3 and TEAM match. |
| `0x00651120` | `PlayerContracts__SetBirdRights` | S | Field setter wrapper for 0x9F. |
| `0x00651140` | `PlayerContracts__SetCashRaise` | S | Field setter wrapper for 0x4C. |
| `0x00651160` | `PlayerContracts__SetCashResign` | E | Field setter wrapper for 0xA0; reached by emulated generator. |
| `0x00651180` | `PlayerContracts__SetCashTeam` | S | Field setter wrapper for 0x4F. |
| `0x006511A0` | `PlayerContracts__SetCashTotal` | S | Field setter wrapper for 0x4B. |
| `0x006511C0` | `PlayerContracts__SetCashYear` | S | Field setter wrapper for 0x4A. |
| `0x006511E0` | `PlayerContracts__SetLowballed` | S | Field setter wrapper for 0x52. |
| `0x00651200` | `PlayerContracts__SetMinTarget` | S | Field setter wrapper for 0x51. |
| `0x00651220` | `PlayerContracts__SetPreferredLength` | S | Field setter wrapper for 0x50. |
| `0x00651240` | `PlayerContracts__SetYearsLeft` | S | Field setter wrapper for 0x4E. |
| `0x00651260` | `PlayerContracts__SetYearsLong` | S | Field setter wrapper for 0x4D. |
| `0x00651940` | `TradeValueData__CtorLoadTradeval` | D | Copy 316 bytes into this+4, replace field-selector map and publish pointer at 0x00CB8BE4. |
| `0x00651A70` | `TradeValueData__CalculateOffDefTiers` | E | Position-selected rating sums; descending boundaries; output OFFVALUE and DEFVALUE tiers 0–17. |
| `0x00651B50` | `TradeValueData__InputToDecile` | S | Signed truncation of first input / 10; semantic units still unknown. |
| `0x00651B70` | `TradeValueData__GetDecileVectorValue` | S | Read this+0x11A+trunc(input/10), corresponding to BIN+0x116. |
| `0x00651B90` | `TradeValueData__GetDecisionThreshold` | D | 11x10 matrix, or separate special column when second index is 10. |
| `0x00651BD0` | `TradeValueData__GetDecisionColumn7` | D | Matrix column 7 for trunc(input/10). |
| `0x00654350` | `CashData__GenerateContractExpectation` | E | Generate preferred term and total expectation, including one-year minimum fast path. |
| `0x006559F0` | `PlayerContracts__AddCashTotal` | S | Read field 0x4B, add supplied delta, write it back. |
| `0x00655A10` | `PlayerContracts__AddCashYear` | S | Read field 0x4A, add supplied delta, write it back. |
| `0x00655A30` | `PlayerContracts__AddLowballed` | S | Read field 0x52, add supplied delta, write it back; distinct from lowball-status helper. |
| `0x00655A50` | `PlayerContracts__AddPreferredLength` | S | Read field 0x50, add supplied delta, write it back. |
| `0x00655A70` | `PlayerContracts__AddYearsLeft` | S | Read field 0x4E, add supplied delta, write it back. |
| `0x00655AB0` | `PlayerTrade__RecalculateAndStoreOffDef` | D | Use embedded TradeValueData at this+0x3E8; store output fields 0x57 and 0x58. |
| `0x00657670` | `TradeAI__DecisionConsumer` | D | Recovered trade decision consumer; includes inlined/random comparisons using decision matrix values. Full semantics unresolved. |
| `0x00658660` | `SigningAI__RecordLowballAndGetStatus` | S | If enabled, increment LOWBALLED; return 7 when counter>=3, otherwise 6. No increment when disabled. |
| `0x00660070` | `SigningAI__EvaluateOffer_Partial` | S | Offer evaluation containing MIN_TARGET, term mismatch, -10/-30 bands and lowball helper; full equation unresolved. |

### Calling-convention notes

The emulation harness calls `0x0064DEC0` with `ECX=CashData` and stack arguments `(position, age, experience, overall)`. It calls `0x00651A70` with `ECX=TradeValueData` and `(playerQuery, position, outOffTier, outDefTier)`. It calls `0x00654350` with `ECX=CashData` and `(position, age, experience, overall, outYears)`, returning total expectation in EAX. These are useful initial `__thiscall` models, not complete original class declarations.

The CASHRESIGN generator at `0x004D2BF0` receives the player-query pointer on the stack; it is not a method on the player object just because it reads player fields. The compact setters at `0x00651120`–`0x00651260` take a player-query pointer and value on the stack, replace the player argument with the field ID, then tail-jump through that query object's vtable `+0x30`.

## 3. Important instruction sites

| VA | Kind | Comment / use |
|---|---|---|
| `0x004D2C1B` | Call | `Rand(3)` inside CASHRESIGN generator |
| `0x004D2C85` | Call | Direct call to CASHRESIGN setter `0x00651160` |
| `0x004D6E36` | Address calculation | FSS category record: `this+0x265+11*category` |
| `0x004D6E4E` | Lookup | FSS rating selector translated through map at `this+0x339` |
| `0x004F9C67` | Indirect write | Power DUNKPACK override 18 |
| `0x004F9C80` | Indirect write | Highflyer DUNKPACK override 19 |
| `0x004F9C9A` | Indirect write | Outside Scorer DUNKPACK override 20 |
| `0x004F9CB4` | Indirect write | Inside Scorer DUNKPACK override 21 |
| `0x004F9CF6` | Indirect write | Store calculated eligibility in VALIDSSTAR, field 0xA5 |
| `0x0051CB4D` | Tail call | Read PREF_LEN in expected-length wrapper |
| `0x0051CB93` | Arithmetic | Signed divide CASH_TOTAL by PREF_LEN before requested-term multiplication |
| `0x0064DC7B` | Resource-name push | `cashdata` string |
| `0x0064DC99` | Copy setup | 0xA8 DWORD count |
| `0x0064DC9E` | Copy | 672-byte DWORD copy into object+8 |
| `0x0064DCA0` | Copy | Additional WORD: total 674 bytes |
| `0x0064DCBE` | Publication | Store CashData pointer at context+0x8E0 |
| `0x0065195C` | Resource-name push | `tradeval` string |
| `0x0065197E` | Copy setup | 0x4F DWORD count |
| `0x00651983` | Copy | 316-byte copy into TradeValueData+4 |
| `0x00651994` | Mapping block | Begin constructor-installed selector map; block ends before 0x00651A35 |
| `0x00651A37` | Global write | Publish TradeValueData pointer at 0x00CB8BE4 |
| `0x00651AF3` | Tier setup | Initialize offensive tier to 17 |
| `0x00651B19` | Tier setup | Initialize defensive tier to 17 |
| `0x00655602` | Field read setup | CASHRESIGN used in re-sign expectation context |
| `0x00655622` | Field read setup | PREF_LEN used to annualize expectation |
| `0x00655632` | Arithmetic | Signed total-expectation / preferred-term division |
| `0x00655ADB` | Indirect write | Store OFFVALUE (field 0x57) |
| `0x00655AE7` | Indirect write | Store DEFVALUE (field 0x58) |
| `0x0065867E` | Arithmetic | LOWBALLED increment |
| `0x00658690` | Comparison | LOWBALLED >= 3 changes result to status 7 |
| `0x0065D9AF` | Indirect write | One generation path stores MIN_TARGET=100; not a universal initialization rule |
| `0x0065E748` | Indirect read | MIN_TARGET |
| `0x0065E756` | Arithmetic | `100 - MIN_TARGET` |
| `0x0065FC73` | Indirect read | MIN_TARGET in another salary/offer construction path |
| `0x006601C1` | Indirect read | MIN_TARGET inside offer evaluation |
| `0x006603F6` | Comparison | Offer-quality band -10 |
| `0x006603FF` | Comparison | Offer-quality band -30 |
| `0x00660410` | Call | Offer evaluation calls lowball/status helper 0x00658660 |

## 4. Globals, vtables, strings and object layout

### Image addresses

| VA | Suggested name | Kind | Established meaning |
|---|---|---|---|
| `0x00CB2B08` | `g_DynastyContextPtr_ProjectName` | Pointer global | Context pointer used by CASHRESIGN/contract paths; original class name not established here |
| `0x00CB8BE4` | `g_TradeValueData` | Pointer global | Assigned by TradeValueData constructor |
| `0x00CB86B8` | `g_GameRandomState` | DWORD | RNG state updated by 0x006347C0 |
| `0x00CB86BC` | `g_GameRandomInitFlags` | Flags storage | Lazy initialization flag read/updated by RNG helper |
| `0x00CAF54C` | `g_ResourceAllocationOwner_ProjectName` | Pointer global | Loader/free paths use its +8 object and virtual free slot; full owner type unresolved |
| `0x00BCBD38` | `vtbl_CashData_ProjectName` | Vtable start | Constructor writes this address; first entry 0x00654310 |
| `0x00BCBFBC` | `vtbl_TradeValueData_ProjectName` | Vtable start | Constructor writes this address; first entry 0x00655B80 |
| `0x00BA82B4` | `vtbl_PlayerEvolutionData_ProjectName` | Vtable start | plyrevol constructor writes this address; first entry 0x004F9910 |
| `0x00BCBD2C` | `aCashdata` | ASCII string | `cashdata` |
| `0x00BCBFB0` | `aTradeval` | ASCII string | `tradeval` |
| `0x00BAD7CC` | `aPlyrevol` | ASCII string | `plyrevol` |
| `0x004D7114` | `jt_FssIndexToMask` | Jump table | Eight DWORD targets used by 0x004D70C0 |
| `0x00C3E198` | `PlayerFieldDesc_PLAYERID` | Field record | First record used in the retained player-schema scan, ID 4; full structure meaning beyond ID/name not assigned |

Vtable **starts** are established, but full table extents and complete method sets are not. In particular, the bytes after the first CashData vtable entry include ASCII data; do not turn adjacent text into function pointers.

### Relative offsets, not global addresses

| Owner | Offset | Meaning |
|---|---|---|
| Dynasty context | `+0x8DC` | Pointer used by contract code; exact class not established |
| Dynasty context | `+0x8E0` | CashData pointer |
| CashData | `+0x0` | Vtable pointer |
| CashData | `+0x4` | Constructor initializes to -1; full semantic meaning unresolved |
| CashData | `+0x8` | Start of copied cashdata payload |
| TradeValueData | `+0x0` | Vtable pointer |
| TradeValueData | `+0x4` | Start of copied tradeval payload |
| TradeValueData | `+0x4 / +0x28` | Offense / defense int16 threshold arrays |
| TradeValueData | `+0x4C / +0x7E` | Offense / defense selector profiles |
| TradeValueData | `+0xA1` | 11x10 decision matrix |
| TradeValueData | `+0x10F` | Special second-index-10 vector |
| TradeValueData | `+0x11A` | Additional first-input-decile vector |
| TradeValueData | `+0x128..+0x13E` | Constructor-written mapping region; BIN-relative +0x124..+0x13A |
| Player trade owner | `+0x3E8` | Embedded TradeValueData passed by 0x00655AB0 |
| Player evolution data | `+0x265` | Eight 11-byte FSS category records |
| FSS category record | `+0..+2` | Signed rating selectors, -1 sentinel |
| FSS category record | `+3..+5` | Three minimum rating bytes |
| FSS category record | `+6..+10` | Position weights C/PF/SF/SG/PG |
| Player evolution data | `+0x339` | Selector-to-player-field map |
| Player-query interface used by harness | vtable `+0x10` | Integer field getter in these call paths |
| Player-query interface used by harness | vtable `+0x30` | Integer field setter in these call paths |

Vtable slots are interface-specific. Another query/record interface can use different offsets for similar field operations.

## 5. Internal player field IDs and descriptor addresses

The matching EXE stores 24-byte descriptor records: a DWORD field ID, a 16-byte inline field name, then four additional bytes whose general meaning is not assigned here. In this table **record VA** points at the ID DWORD; the string address is record VA+4. IDs are not struct-member offsets and are not necessarily DBF physical column numbers.

| Record VA | Internal ID | Field |
|---|---|---|
| `0x00C3E198` | `0x04` (4) | `PLAYERID` |
| `0x00C3E1C8` | `0x06` (6) | `POSITION` |
| `0x00C3E1F8` | `0x08` (8) | `YEARSEXP` |
| `0x00C3E288` | `0x0E` (14) | `OVERALLRTG` |
| `0x00C3E2A0` | `0x0F` (15) | `PLAYRVALUE` |
| `0x00C3E2B8` | `0x10` (16) | `FGPBASE` |
| `0x00C3E2D0` | `0x11` (17) | `THREEPTBAS` |
| `0x00C3E2E8` | `0x12` (18) | `FTPBASE` |
| `0x00C3E300` | `0x13` (19) | `DNKABILITY` |
| `0x00C3E318` | `0x14` (20) | `STLABILITY` |
| `0x00C3E330` | `0x15` (21) | `BLKABILITY` |
| `0x00C3E348` | `0x16` (22) | `OREABILITY` |
| `0x00C3E360` | `0x17` (23) | `DREABILITY` |
| `0x00C3E378` | `0x18` (24) | `BALABILITY` |
| `0x00C3E390` | `0x19` (25) | `OFFABILITY` |
| `0x00C3E3A8` | `0x1A` (26) | `DEFABILITY` |
| `0x00C3E3C0` | `0x1B` (27) | `SPEED` |
| `0x00C3E3D8` | `0x1C` (28) | `QUICK` |
| `0x00C3E3F0` | `0x1D` (29) | `JUMP` |
| `0x00C3E408` | `0x1E` (30) | `DRIBBLE` |
| `0x00C3E420` | `0x1F` (31) | `DSTRENGTH` |
| `0x00C3E438` | `0x20` (32) | `DHARDY` |
| `0x00C3E450` | `0x21` (33) | `DSHOOTRANG` |
| `0x00C3E468` | `0x22` (34) | `FATIGUE` |
| `0x00C3E480` | `0x23` (35) | `INSIDESC` |
| `0x00C3E498` | `0x24` (36) | `THREEPTATT` |
| `0x00C3E4C8` | `0x26` (38) | `SCOREAREA` |
| `0x00C3E540` | `0x2B` (43) | `THREEPTSTY` |
| `0x00C3E570` | `0x2D` (45) | `TEAM` |
| `0x00C3E690` | `0x39` (57) | `DUNKPACK` |
| `0x00C3E7E0` | `0x47` (71) | `ROOKVALUE` |
| `0x00C3E7F8` | `0x48` (72) | `ROOKIERANK` |
| `0x00C3E810` | `0x49` (73) | `ROOKIERNK2` |
| `0x00C3E828` | `0x4A` (74) | `CASH_YEAR` |
| `0x00C3E840` | `0x4B` (75) | `CASH_TOTAL` |
| `0x00C3E858` | `0x4C` (76) | `CASH_RAISE` |
| `0x00C3E870` | `0x4D` (77) | `YEARS_LONG` |
| `0x00C3E888` | `0x4E` (78) | `YEARS_LEFT` |
| `0x00C3E8A0` | `0x4F` (79) | `CASH_TEAM` |
| `0x00C3E8B8` | `0x50` (80) | `PREF_LEN` |
| `0x00C3E8D0` | `0x51` (81) | `MIN_TARGET` |
| `0x00C3E8E8` | `0x52` (82) | `LOWBALLED` |
| `0x00C3E900` | `0x53` (83) | `ISMINIMUM` |
| `0x00C3E948` | `0x56` (86) | `SUPERSTAR` |
| `0x00C3F020` | `0x9F` (159) | `BIRDRIGHTS` |
| `0x00C3F038` | `0xA0` (160) | `CASHRESIGN` |
| `0x00C3F098` | `0xA4` (164) | `ISORIGSS` |
| `0x00C3F0B0` | `0xA5` (165) | `VALIDSSTAR` |
| `0x00C3F0C8` | `0xA6` (166) | `DFLTTEAM` |

## 6. Freestyle Superstar behavior

`SUPERSTAR` (0x56) stores active categories. `VALIDSSTAR` (0xA5) stores eligibility. `ISORIGSS` (0xA4) is original designation metadata; it is not the calculated eligibility mask.

Native category order is **not bit order**:

| Category index | Ability | Bit | Requirements | Position weights C/PF/SF/SG/PG |
|---|---|---|---|---|
| 0 | Highflyer | 0x04 | DNKABILITY>=85, JUMP>=85, SPEED>=75 | 50,90,100,100,59 |
| 1 | Playmaker | 0x01 | BALABILITY>=80, OFFABILITY>=81, DRIBBLE>=85 | 50,70,90,95,100 |
| 2 | Power | 0x20 | DNKABILITY>=85, DSTRENGTH>=85, DHARDY>=80 | 100,100,88,72,50 |
| 3 | Outside Scorer | 0x02 | FGPBASE>=80, OFFABILITY>=87, DRIBBLE>=80 | 50,75,100,100,100 |
| 4 | Inside Scorer | 0x40 | FGPBASE>=75, OFFABILITY>=85, INSIDESC>=80 | 100,95,95,85,65 |
| 5 | 3 Point Shooter | 0x08 | THREEPTBAS>=80, FGPBASE>=80, FTPBASE>=85 | 50,75,100,100,100 |
| 6 | Outside Stopper | 0x10 | STLABILITY>=80, QUICK>=85, DEFABILITY>=80 | 50,70,100,100,100 |
| 7 | Inside Stopper | 0x80 | BLKABILITY>=80, DEFABILITY>=80, DREABILITY>=80 | 100,100,88,70,55 |

For the retained tuning, a category failing any minimum has score zero. Otherwise:

```text
score = trunc(sum(rating[j] - minimum[j] + 1) * positionWeight / 100)
```

Evaluation chooses offense among indices 0–5 and defense among 6–7; strict score improvements determine replacement, so tie order matters. Positive-score categories contribute their bit to VALIDSSTAR. This evaluator returns the recommended active mask; the VALIDSSTAR write is directly visible inside it. Do not rename that write as SUPERSTAR.

DUNKPACK is a combined dunk/layup package. FSS overrides are Power=18, Highflyer=19, Outside Scorer=20 and Inside Scorer=21. Studio's choice to preserve an intentional disabled mask is an editor policy; it is not proof that every native engine path preserves it. Restoration of the pre-FSS DUNKPACK on disable remains unresolved.

## 7. Salary data and generated expectation

### cashdata.bin layout

Supplied file: **673 bytes**. Native constructor copies **674** bytes to object+8. The source buffer's extra padding byte is not characterized; the decoder reads the 673 supplied bytes.

| BIN offset | Length | Structure |
|---|---:|---|
| 0x000 | 44 | 11 pairs: uint16 minimum, uint16 maximum |
| 0x02C | 2 | Raw 49500; semantic consumer unresolved |
| 0x02E | 2 | Raw 500; semantic consumer unresolved |
| 0x030 | 5 | Position percentages; supplied values all 100 |
| 0x035 | 220 | 11 experience rows x 20 overall buckets |
| 0x111 | 220 | 11 experience rows x 20 age factors |
| 0x1ED | 180 | 20 age rows x 3 rating groups x 3 term-bucket weights |

### Minimum / maximum table

| Clamped YEARSEXP | Minimum | Maximum |
|---:|---:|---:|
| 0 | 385 | 5000 |
| 1 | 620 | 5000 |
| 2 | 695 | 10960 |
| 3 | 720 | 10960 |
| 4 | 745 | 10960 |
| 5 | 807 | 10960 |
| 6 | 870 | 10960 |
| 7 | 932 | 13152 |
| 8 | 995 | 13152 |
| 9 | 1000 | 13152 |
| 10 | 1100 | 15132 |

These are integer game salary units; thousands-of-dollars interpretation belongs to display convention. **The confirmed initializer is the raw BIN copy at 0x0064DC9E/0x0064DCA0.** No separate hardcoded/default table initializer or authoring pipeline has been found.

### Annual baseline: 0x0064DEC0 → 0x0064DE30

1. Clamp age to 18–37 and YEARSEXP to 0–10.
2. Clamp overall to 0–99. Bucket is overall//5; remainder is overall%5.
3. Read rating matrix[experience][bucket]. Add remainder only when `0 < rawPercentage < 95`.
4. Apply position percentage with integer division by 100.
5. Apply age factor with integer division by 100.
6. `annual = minimum + trunc((maximum-minimum)*adjustedPercentage/100)`.

Preserve truncation at every stage. The supplied position percentages happen to be neutral; this is data, not a reason to remove that stage. The ISMINIMUM path checks **raw rating-table entry == 0**, not whether the computed salary happens to equal minimum.

### Preferred term and total: 0x00654350

A zero raw rating entry returns a one-year minimum without RNG draws. Otherwise:

- Overall below 51 uses group 0; 51–75 group 1; 76+ group 2.
- Three weights correspond to 1–2, 3–4 and 5–6 years.
- First draw is Rand(100). Advance while `draw > currentWeight`, subtracting the weight. Equality stays in the current bucket.
- Second Rand(100) chooses one of the two lengths: `floor(draw/50) + [1,3,5][bucket]`.
- Each year contributes `floor(annualBaseline*(95+Rand(5))/100)` to the generated total.

The caller writes the returned total to CASH_TOTAL and the term to PREF_LEN. These are generated expectations, not proof of acceptance of a real offer. The supplied age-29 / overall-51–75 term weights are `[35,45,25]`, totaling 105. Do not normalize them to 100 or replace the native comparison with a generic weighted-choice routine.

### CASH_RAISE schedule: 0x0064E170

Ignoring x87 conversion details:

```text
r = abs(CASH_RAISE) / 100
native 11% float input is specially substituted with 10.5%
firstYear = total / (years + r*years*(years-1)/2)
increment = firstYear*r
year[i] = rounded(firstYear + i*increment)
```

This is arithmetic progression, not annual compounding. The visible shortfall loop adds units from the first year, cycling across the schedule. Negative CASH_RAISE reverses the schedule and negates the increment. A symmetric overshoot-subtraction loop was not found, so the older handout's unconditional claim that every schedule sums exactly to CASH_TOTAL is too strong. Historical league-rule rationale for the 11→10.5 substitution remains unresolved. This x87 schedule routine was statically inspected, not included in the integer emulation case counts.

## 8. CASHRESIGN: recovered generation and distinct consumers

At `0x004D2BF0`, with `r=Rand(3)` (0,1,2):

| OVERALLRTG | Percentage |
|---|---|
| 91–99 | 108+r |
| 81–90 | 105+r |
| 71–80 | 102+r |
| 40–70 | 99+r |
| 0–39 | 90-r |

For ordinary nonnegative salary inputs:

```text
adjustedAnnual = floor(CASH_YEAR * percentage / 100)
candidateTotal = adjustedAnnual * PREF_LEN
CASHRESIGN = max(CASH_TOTAL, candidateTotal)
```

Truncation occurs before multiplying by PREF_LEN. CASHRESIGN in this path is a **total**, not an annual salary. The floor at CASH_TOTAL can collapse all three outcomes to one value.

The direct call at `0x004D2C85` reaches setter `0x00651160`. The retained scan found this one direct relative-call site for that setter; this does not rule out indirect, inlined or alternative writes. Lifecycle and regeneration triggers remain incomplete.

The re-sign consumer around `0x00655602` can select CASHRESIGN, then divides by PREF_LEN at `0x00655632`. The generic getter `0x00650FE0`, however, reads CASH_TOTAL. Keep these paths distinct when naming functions.

## 9. MIN_TARGET, LOWBALLED and Bird rights

- MIN_TARGET is not a dollar amount. Signing AI uses `100-MIN_TARGET`, explicitly visible at `0x0065E756`.
- MIN_TARGET is also read in other offer/salary paths, including `0x0065FC73` and `0x006601C1`. A universal single-equation interpretation is still unverified.
- `SigningAI__RecordLowballAndGetStatus` at `0x00658660` increments LOWBALLED when its flag is true. It returns status 7 once the count reaches 3; otherwise status 6. Exact localized status names are not assigned here.
- `PlayerContracts__AddLowballed` at `0x00655A30` is a separate generic add-delta operation. LOWBALLED is a counter, not a Boolean.
- Offer evaluator `0x00660070` contains term mismatch and negative quality comparisons -10/-30, then calls the status helper at `0x00660410`. Inputs, penalties and all state gates have not been fully reconciled into an exact offer/acceptance equation.
- Bird-right checks require BIRDRIGHTS>=3 and current TEAM matching the evaluated team. `0x00651030` also requires its extra context argument to be zero. BIRDRIGHTS behaves as a service counter, not a Boolean. Increment/reset lifecycle paths are not exhaustively mapped here.

## 10. tradeval.bin and OFFVALUE / DEFVALUE

### Corrected layout

Supplied file is **395 bytes**. Constructor copies only **316 bytes** into object+4.

| BIN offset | Length | Structure |
|---|---:|---|
| 0x000 | 36 | 18 signed int16 offensive thresholds |
| 0x024 | 36 | 18 signed int16 defensive thresholds |
| 0x048 | 50 | 5 x 10 signed offensive selector bytes |
| 0x07A | 35 | 5 x 7 signed defensive selector bytes |
| 0x09D | 110 | 11 x 10 decision matrix |
| 0x10B | 11 | Separate vector for second input == 10 |
| 0x116 | 11 | Additional first-input-decile vector |
| 0x121 | 27 | Remaining copied region, including overwritten selector map |
| 0x13C | 79 | Not copied by this constructor; other possible consumers not excluded |

Constructor replaces BIN-relative bytes 0x124..0x13A in memory, without editing the file. Do not treat those original file bytes as active tuning in this path.

Actual thresholds in the supplied Live 06 BIN:

```text
Offense: 795 760 725 690 655 620 585 550 515 480 445 410 375 340 305 270 235 200
Defense: 450 434 418 403 387 372 356 341 325 310 294 279 263 248 232 217 201 186
```

The older handout's ascending offense 500..1400 / defense 300..750 table is **not the supplied tradeval.bin**. It must not be used to annotate this native BIN path.

### Rating selection and tiers

Positions: C=0, PF=1, SF=2, SG=3, PG=4. Every offensive profile uses FGPBASE, THREEPTBAS, FTPBASE, INSIDESC, BALABILITY, DRIBBLE, OFFABILITY and DNKABILITY, plus:

| Positions | Other offense ratings | Defense ratings |
|---|---|---|
| C/PF | DSTRENGTH, DREABILITY | DSTRENGTH, DREABILITY, STLABILITY, BLKABILITY, DEFABILITY, SPEED |
| SF/SG/PG | QUICK, SPEED | QUICK, DREABILITY, STLABILITY, BLKABILITY, DEFABILITY, SPEED |

The seventh defensive slot is -1 / 0xFF and skipped. The big-man offensive profile really uses **defensive rebound**; do not substitute OREABILITY based on basketball expectations.

`0x00651A70` sums selected ratings directly. Tier starts at 17 and decreases while the sum is below each descending threshold. Only the first **17** entries are tested; the 18th is loaded but not tested as a boundary. Equality meets the boundary. `0x00655AB0` writes the resulting OFFVALUE/DEFVALUE fields.

### Constructor selector map

This table describes selector numbers in the BIN, not internal field IDs:

| Selector | Rating field |
|---:|---|
| 7 | FGPBASE |
| 8 | THREEPTBAS |
| 9 | FTPBASE |
| 10 | INSIDESC |
| 11 | DNKABILITY |
| 12 | STLABILITY |
| 13 | BLKABILITY |
| 14 | DEFABILITY |
| 15 | DREABILITY |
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

The duplicate DREABILITY mapping at selectors 15/16 is retained from the code. Do not silently change selector 15 into OREABILITY.

### Decision matrix

`0x00651B90` computes `matrix[trunc(firstInput/10)][secondInput]`. When secondInput==10, it uses the separate vector. `0x00651BD0` reads column 7; `0x00651B70` reads the additional decile vector. Recovered consumer `0x00657670` includes random threshold comparisons.

The exact first-input units, team-state semantics and every decision outcome remain unresolved. “Trade acceptance”, “draft pick value” and “position scarcity” should not be assigned to individual arrays without further evidence. Earlier research also recovered elite-tier emphasis 14→16, 15→19, 16→23 and 17→37; a securely retained entry address for that helper is not supplied here.

### Relationship to offdefinit / offdeflist

The inspected **2005** executable directly consumes offdefinit/offdeflist with weighted sums and ascending thresholds. The verified **06** path consumes tradeval.bin with selector sums and descending thresholds. This establishes different native calculation paths, not that the 06 BIN was generated from those DBFs, not that a runtime exporter exists, and not that every 06 DBF consumer is absent.

The following addresses are **2005-only comparison evidence**, deliberately excluded from the Live 06 function index:

| 2005 VA | Meaning |
|---|---|
| 0x00646980 | DBF-backed valuation loader |
| 0x00646AE0 | Weighted rating loop |
| 0x00BE26B8 | 20-rating field-ID array |
| 0x00646B7A / 0x00646B84 | RAWOFFVAL / RAWDEFVAL writes |
| 0x00646BD9 / 0x00646BE5 | OFFVALUE / DEFVALUE writes |
| 0x0063F1EB..0x0063F210 | cashdata loading/copy sites |

Do not apply these 2005 addresses, or 2005 field IDs RAWOFFVAL=0x5A/RAWDEFVAL=0x5B/OFFVALUE=0x5C/DEFVALUE=0x5D, to a Live 06 IDB.

## 11. Derived fields / Create Player: known behavior and remaining address gaps

Retained project notes name the CreatePlayerContainer operations `CalculateShootingRange`, `Calculate3ptStyle`, `Calculate3ptAttemptFrequency`, `CalculateDunkPackage`, `CalculateScoringArea` and `SetTemplate`, with synchronized player/appearance/face working records and save/revert behavior. Those class/method names were useful architectural references, including symbol/type material from another platform. **A verified PC06 entry-address map for those named methods was not retained in the recovered sources.** They are not assigned speculative addresses here.

The Studio implementation contains derived calculations for DSHOOTRANG, THREEPTATT, THREEPTSTY, DUNKPACK, SCOREAREA and OVERALLRTG/PLAYRVALUE. Implementation names are not original PC symbols. Their internal field IDs and descriptor addresses are indexed in section 5. Known UI/default behavior should not be confused with a newly identified callable engine method.

Other confirmed field meanings useful as comments:

- AUDIONICK: nickname-related PA/audio behavior.
- THREEPTSTY: three-point shootout animation/style, not a shooting rating.
- ROOKVALUE: generated-rookie value/development field.
- ROOKIERANK/ROOKIERNK2: paired rookie-rank values; distinction between both remains unresolved.
- DFLTTEAM: separate from current TEAM and ORIGTEAM; exact Dynasty consumer remains unresolved.
- FACEID: created-player face identifier; originals use -1. It belongs to appearance schema, not the player field-ID table above.
- Live 06 appearance AGE is a created-player appearance field; salary age diagnostics use calendar age from BIRTHDATE and a valuation date, not appearance.AGE.

## 12. Other external tuning found in this project

| File | Supplied size | Retained interpretation |
|---|---:|---|
| primacy.bin | 174 | Primacy tuning / serialized PrimacyData; full consumer address map not retained here |
| lineups.bin | 1920 | 120 x 16-byte lineup preference records; all semantic fields not decoded |
| offseasn.bin | 2232 | Offseason/generation/aging/retirement tuning; incomplete |
| plyrevol.bin | 824 | Player evolution including recovered FSS rules; loader 0x004F9810 |
| nbastaff.bin | 1352 | Staff/coach Dynasty tuning; incomplete |

No verified simulation/3D injury-generation entry points were recovered by this pass. These remain research targets rather than completed findings.

## 13. Validation, corrections and research limits

Previously delivered instruction-level validation results:

| Isolated native behavior | Cases matched |
|---|---:|
| Annual salary 0x0064DEC0 → 0x0064DE30 | 2310 |
| Trade tiers 0x00651A70 | 1000 |
| Contract expectation 0x00654350 | 3600 |
| CASHRESIGN 0x004D2BF0 and setter 0x00651160 | 1080 |

These are historical harness results retained in the packages; the full emulation suite was not rerun merely to generate this Markdown. Current checking used the matching executable and static instruction/data inspection. No in-game Dynasty acceptance test is claimed.

Corrections carried forward over the older v0.0.32+ handout:

1. Use actual descending tradeval thresholds; do not substitute its ascending DBF table.
2. 06 selector sums differ from the 2005 weighted DBF calculation; generation relationship remains unknown.
3. tradeval constructor consumes 316 bytes, not all 395.
4. CASHRESIGN generation is decoded, while its complete lifecycle is still incomplete.
5. Salary min/max rows are initialized by a BIN copy; a distinct hardcoded initializer was not found.
6. Salary schedule shortfall correction does not establish exact totals for every possible input.
7. Generic expected-total UI getter uses CASH_TOTAL; re-sign annualization can use CASHRESIGN elsewhere.
8. PC field IDs, BIN selectors, native FSS indices and FSS masks must remain separate.

Remaining priorities: exact MIN_TARGET/offer acceptance equation; all CASHRESIGN triggers; trade matrix semantics and remaining BIN consumers; authoring relationship to offdef DBFs; verified PC entries for Create Player derived calculators; injury generation/healing and broader offseason progression.

## 14. Source provenance

- `NBALiveCreationStudio_v0.0.32plus_Findings_Handout_REISSUED(1).docx`: earlier project consolidation. Superseded where corrections are explicit above.
- `Live06_Post032_Tuning_Research_v01.zip`: `RESEARCH_CONTINUATION.md`, decoder, decoded tuning and instruction-emulation validation harness/results.
- `NBALiveCreationStudio_v0.0.36.zip`: `RESEARCH_v033.md`, `src/Live06Tuning.cpp`, `src/AutoCalc.cpp`, and validation scripts/results. Includes later CASHRESIGN recovery and separate 2005 comparison.
- Retained matching `nbalive06.exe`: SHA-256 verified and selected code/data directly rechecked for this reference. No executable bytes are redistributed in the deliverable.

| Research input | SHA-256 |
|---|---|
| Live 06 tradeval.bin | `c9142198a635f1ab88f4169e9504f1422fad3a524f7979c921cdc36391734cb2` |
| Live 06 cashdata.bin | `9fbb6ab9a28209c796a399860ff26ee335a463194bec213a5cd6fe597b979221` |
| Comparison-only Live 2005 EXE | `af79f88ec7c18ef18d60bbc1965f64a0237ab11385b7d1fb2cfa1abb369ea74b` |

For manual IDA entry, start with the function-entry index, then add data names and instruction comments. Retain existing trustworthy symbols where they already identify the same function more precisely. This reference makes no changes to an IDB or game file.
