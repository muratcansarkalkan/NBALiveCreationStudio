# Creation Studio PyQt6 • remaining work after 0.1.14

## Implemented through this release

- NBA 2K14 conversion to 2005 and 06 with ROS and RED MC input, mapping profiles, filtered player diagnostics and DBF export.
- APT 8 preview support, extra logo variants, a read-only BIN browser, and 07/08 player trade tiers and salary estimates.

- NBA Live 08 v1 includes schema detection, 14 hot spots, go-to zone mask editing, signature and move ID examples, ordered national team and adidas lineups, fresh career row IDs on transfer, and grouped validation results.

- Bulk calculations, recommended/disabled FSS, rating adjustments/clamping and jersey unlocking, with selected player/team/all-active scopes and field-level previews.
- Coaches created independently from zero, or duplicated from a selected template with fresh IDs. Team creation/duplication remains deferred by request.
- Jersey records cloned from an active structural template with a fresh ID; no asset generation is implied.
- Roster drag-and-drop between the player pool, roster rows and starting-five cards; atomic full-team rejection and occupied-slot swaps.
- Logical player restoration, with appearance restored together and other linked/history rows optional.
- File/Edit/Tools menus, shared Save/Save As/Open shortcuts, and Save/Discard/Cancel before leaving a dirty roster.
- Generic shoe ordinals exclude None/Default IDs and retain deleted shoes' ordinal positions. The reported Live 06 mismatch is still unconfirmed; available real samples are 2005 DBFs and 2005/08 localization.

## Deferred or pending

| Area | Remaining work |
|---|---|
| Teams | Creation/duplication, including linked jersey records; explicitly deferred. |
| Field mappings | Remaining SUIT/BEHAVIOR and descriptive player body/eye/face/playbook/animation meanings; review deferred. |
| External tools | Embed the user's existing Python Headshape Wizard, Jersey Editor and Audio Studio in separate tabs when supplied. Entries stay disabled. No C++ wizard port is planned. |
| Generic shoes | Verify exact labels against the user's shoesacc.dbf, loc/locale.eng and loc/gameloc.eng. Database ID order cannot establish every custom mapping. |
| Restoration | Physical tombstones are not recovered/repacked. Older soft removals have no provenance log; optional restoration of other linked rows can include rows deleted before the player was removed. |
| ID tools | Dedicated ID reassignment with cascading references and automatic repair. Validation remains read-only. |
| Lookup synchronization | Some team-name selectors need a rebuild after renaming a team. Accessory names can be refreshed with Reload Names. |
| Conversion | Live-to-Live conversion, NBA 2K13, NBA 2K14 to Live 07/08, complete save generation and asset bundling. |
| Asset authoring | General archive rebuilding and a full cyberface manager. Logo authoring from supplied bases now exists; arbitrary archive editing remains deferred. |
| UI runtime | General ActionScript, dynamic text, masks, filters and unsupported texture variants remain outside the renderer. |
| 07 and 08 | FSS, chemistry, overall/derived values, trade acceptance, contract generation and lowball decisions need research. Verify 08 court coordinates, shot and move names, FIBA limits, stock database differences and game-specific logo bases. |
| Desktop usability | Further user review, especially native Windows drag behavior and large-roster bulk workflow performance. |

## Verification status

User-confirmed previously: Windows runtime and redirected Documents folders; real frontend jersey BIG number rendering across packages.

Checked in this environment: automated operation/UI tests, native subprocess tab-switch regression, MIME/ID-based drop handling, deferred drag-source refresh, review dialog layout, real 2005/08 ENG parsing and generic labels 1–18, and earlier Atlanta VIV decoding.

Still to verify: native OS drag-and-drop interaction on Windows, the specific generic shoe mismatch with real source files, additional ENG variants, broader assets and in-game edited-roster behavior.

Logo authoring: PSD export, the 2005/06 bases and final 07/08 templates, exact-size PNG import, internal name updates, preview and atomic nba installation are implemented. Native-game visual verification of new outputs remains pending.
