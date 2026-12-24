# Tests

From the project root:

```bash
python -m unittest discover -s tests -v
```

Dependencies are the normal application requirements. UI checks use the offscreen Qt platform and do not open visible windows. Fixtures are synthesized in temporary folders.

## Optional native reference comparison

`native_reference/DbfTable.*` and `AutoCalc.*` are the v0.0.36 C++ project reference. They are not imported by the Python app. To repeat the differential check with a Qt 6 development SDK, compile the bridge. On a system with GCC and pkg-config:

```bash
c++ -std=c++20 -fPIC tests/native_reference/bridge.cpp tests/native_reference/DbfTable.cpp tests/native_reference/AutoCalc.cpp $(pkg-config --cflags --libs Qt6Core) -o cpp_reference
python tests/compare_cpp.py ./cpp_reference
```

The check compares 100 edited/appended DBFs byte-for-byte, then compares 2,000 calculation cases across both supported games. The fixed random seed is 2006.

These checks establish parity with the retained C++ implementation; they are separate from the prior executable-emulation research. The comparison cannot establish correctness of an unverified engine formula.


## UI asset checks

`asset_fixtures.py` builds minimal APT, CONST, UI EBO, ShpF and BIG/VIV fixtures from scratch. Asset tests cover RefPack, archive boundaries, source-over alpha, parent transforms, fixed 128×128 placement, clipping instead of fitting, thumbnail cropping, frame removal, DXT1/3/5, classic SHPI and loose-override management. UI tests exercise background rendering, stale-result rejection, navigation icons and manual preview/install separation.

These are synthetic file-format fixtures. They do not establish compatibility with every asset variant in an actual game installation.

Version 0.1.3 adds numeric proxy/source mapping, named college selection and 2005 filtering, disabled Other Tools actions, flagged ShpF decoding, authored APT digit attachment and number cache separation, roster swap rollback, full-team transfer rollback, save/reload of lineup edits, and asynchronous five-portrait court painting checks. Real supplied atlac93h VIV was inspected separately; it is not included in the test archive.

0.1.4 adds `roster_switch_probe.py`, run as a subprocess by the test suite to detect native Qt crashes during repeated manager→Players and manager→Teams→Players transitions with live portrait jobs. Directory tests cover faces and nba archive lookup, case-insensitive faces files, uniform archives, loose-file precedence and backup of an active faces override.

0.1.5 adds player operation and UI tests: legacy JSON transfer, empty import, raw-field preservation, rollback of all affected DBFs, reserved IDs, soft removal and slot reuse, review/cancel flows and package file export/import. The native roster-switch probe also exercises duplicate/import page rebuilds.

0.1.6 adds guided-control tests for birth towns with states, feet/inches display and storage, calendar dates and unset preservation, RGB pickers and cancellation, enum/unknown values, style-dependent colors, teamgear color forms and proxy table editing, focused color saves and selected-game Documents paths.

0.1.7 covers restored Teams tabs and lazy GUI loading, form refresh between tabs, preserved tab selection across teams, combined team/text jersey filters, empty selection clearing, neck/name mappings, unknown values and source-row edits after filtering.

0.1.8 adds verified conference/location controls, coach panel/tab refresh, team ID selection, coach name schema aliases, and preservation of unverified field inputs while waiting for the user’s mappings.

0.1.9 adds user-provided enums, ENG hash/collision/offset/encoding fixtures, DBF-driven generic shoe/sock/headband names, localized-label reload and read-only lookup columns, expanded foreign-key/roster validation without byte changes, and Audio Studio disabled-state checks. Windows/Documents and real jersey BIG numbers are user-verified; ENG tests here are synthetic.

0.1.10 covers bulk scopes, previews/cancellation, deleted-row exclusion, FSS rules, independent/template coach creation, jersey cloning/save, restoration/rollback, generic sentinel/tombstone indexing, desktop shortcuts/dirty-save protection, MIME identity drops, full-team rejection and deferred native-source refresh. The subprocess navigation probe includes bulk and drop notifications. Native Windows dragging itself remains a user check.

0.1.11 adds 14 logo backend/UI tests over all 16 supplied game/type combinations, pixels/alpha, unchanged geometry and headers, real PSD export, dimension/code/format rejection, atomic installation, backups, symlink boundaries, review invalidation and folder changes. Full suite: 174 passed.
