# NBA Live 07 and 08 PC dunk packages

Open Player Tools > Choose Dunk Packages. Set the matching game directory when prompted. Each tab lists every row, its inclusive limits and any unmet conditions. Click a row to inspect its moves. Change the dropdown to select an available ID. Repair proposes replacements for invalid selections in unlocked tabs. Review the changes, apply and use Studio's ordinary roster save. Derived calculations keep valid IDs and repair invalid IDs in unlocked categories. Overall only leaves all packages alone.

## Automatic selection

Create Player calculates overall, shooting range, three-point tendency and style, and scoring area. A fresh player draws an eligible regular package. A template retains its regular ID when eligible at the new height and weight. Creation and derived calculations update FSS eligibility before package validation. Locked animation fields are retained.

Player Tools and Bulk Tools run package validation with derived fields. Adjust and Clamp validate after changing ratings when recalculation is checked. Bulk preview includes all package replacements even after the first 500 changes. Applying uses those exact IDs. A new preview can draw different replacements.

Set the matching game folder before working with modified package lists. With no folder configured, automatic calculations use the shared stock 07/08 limits. A configured folder with unreadable or malformed AI data raises an error instead of silently substituting stock limits. The move browser still needs game files. Missing appearance, height, weight or dunk ability leaves package fields untouched.

## What the game checks

| Type | Required VALIDSSTAR bits | Saved field | File under ai | Installed rows |
|---|---|---|---|---|
| Regular | None | DUNKPACK | dpckreg.inf | 0-16 |
| High Flyer | 0x04 | SS_HF_ANI | dpckhf.inf | 0-1 |
| Power | 0x20 | SS_PW_ANI | dpckpow.inf | 0-1 |

Each row starts with three minimum/maximum pairs for appearance HEIGHT (inches), WEIGHT (pounds) and players DNKABILITY. All three must match. The selector saves the zero-based file row, even when earlier rows are unavailable. For example, at 81 inches, 250 pounds and 70 dunk, both regular IDs 7 and 8 pass. At 75 dunk the same player also qualifies for ID 13. ID 16 requires 77-84 inches and at least 80 dunk in the installed tables.

The remaining numbers identify zero-based rows in dpckani.inf. The two installations have the same limits and different move lists (67 animation records in 07, 57 in 08). English labels use the short locale key's additive character weights, verified against stored key/ID pairs. Unresolved labels retain the original token. Regular ID 0 contains four layups. Studio reads the selected installation every time the dialog opens and rejects malformed references.

The eligibility mask is independent of active SUPERSTAR for these checks. Studio reads the existing mask and never changes it here. A valid ID is preserved. The repair routine skips locked types and draws from the matching IDs for invalid choices, using zero for an empty list. Studio uses its own random source and requires explicit application. The selector itself does not recalculate eligibility. Random draws use Studio's own generator.

## Evidence from the installed PC images

| Operation | 07 VA | 08 VA |
|---|---|---|
| Load AI lists | 0x57F060 | 0x59C700 |
| GetValidAnimPackages entry | 0x5A0CD0 | 0x5B3710 |
| Filter limits | 0x563070 | 0x57BD10 |
| IsValidPackageType | 0x514460 | 0x518AA0 |
| Read and write selectors | 0x514500 / 0x514550 | 0x518B30 / 0x518B80 |
| Validate existing selections | 0x57F1D0 | 0x59C8A0 |

The filters compare appearance fields 3 and 4 and player field 0x13 against the first six integers in each 44-byte runtime record. Type checks read player field 0xA5. Selectors write 0x39, 0xB0 and 0xB2 separately. These paths establish package eligibility and persistence. They do not establish which animations the gameplay engine will trigger during a possession or whether every game menu exposes the same controls.
