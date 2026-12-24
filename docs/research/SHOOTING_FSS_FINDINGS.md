# NBA Live 2005/07/08 shooting and dunk research

The executable hashes and version-specific address convention are recorded in [COMMON_BIN.md](../technical/COMMON_BIN.md). These are static observations from the installed PC builds.

## Shooting fields

The 2005 editing routine at 0x53BE78 reads player field 0x11 (THREEPTBAS). The corresponding 07 and 08 reads are 0x54783A and 0x56896A. The three implementations use the same strict thresholds.

| THREEPTBAS | DSHOOTRANG |
|---|---:|
| 0 or below | 12 |
| 1â€“9 | 13 |
| 10â€“19 | 15 |
| 20â€“29 | 18 |
| 30â€“49 | 20 |
| 50â€“59 | 23 |
| 60 and above | 25 |

THREEPTATT is 0 through rating 20, 10 at 21â€“40, 15 at 41â€“60, 20 at 61â€“80 and 40 above 80. THREEPTSTY additionally depends on appearance height. Verified helper entry points are 0x4C8E30, 0x4EECF0 and 0x4F3360. Calls on the observed editing paths are conditional on internal game state. Studio exposes explicit user-triggered recalculation. It does not claim to reproduce all those state transitions. Studio calculates range and attempt tendency without an appearance row. Height-dependent fields require that row.

## Dunk and FSS in 07 and 08

The normal dunk helper bodies at 0x4EEDF0 and 0x4F3460 match the 06-style branch structure. An exact scan of this image found no direct call or embedded absolute address reference to either function. This does not rule out computed calls or other indirect mechanisms. It is insufficient to establish that the create-player or evolution workflow uses the helper, or how FSS changes its output.

The 07 edit path at 0x547BAAâ€“0x547BD5 reads field 0x56 (SUPERSTAR), calls 0x5D6F10 and writes the returned value. The 08 path at 0x568D2Câ€“0x568D5E does the analogous operation through 0x5F1EC0. Their subsequent behavior does not establish a 06-style DUNKPACK override. Specifically, 08 calls 0x4F6C40 after the FSS write. That routine checks fields 0x3F/0x40 and writes fields 0xBCâ€“0xC8, not DUNKPACK (0x39).

Other observed DUNKPACK writes include 07 0x4CEA88, 0x4FB13E and 0x4FB458 and 08 0x4D6BAD, 0x50016E and 0x500488. These copy values from records or structures. Their presence does not show an automatic FSS-to-package rule.

Studio keeps valid 07/08 package IDs and repairs invalid unlocked IDs during derived recalculation. FSS masks remain unchanged. The separate AI package selector and FSS gates are now documented in [Dunk packages](../features/DUNK_PACKAGES.md). In-game playback remains untested.
