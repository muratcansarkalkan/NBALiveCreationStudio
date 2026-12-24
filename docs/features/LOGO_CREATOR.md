# Create Team Logo

Open **Tools → Create Team Logo…**, or **Teams → GUI → Create Team Logo…**. This tool also works without an open roster through the Tools menu; enter an asset code manually.

1. Choose NBA Live 2005, 06, 07 or 08 in the main toolbar before opening the creator.
2. Use **Export Photoshop Templates…**, or open a PSD in the bundled `PhotoshopTemplates` folder. Draw/paste onto the transparent artwork layer. In 2005/06, a hidden base-reference layer helps with placement; leave it hidden when exporting.
3. Export a single-frame PNG at the exact PSD dimensions. Do not trim, crop, resize or flip.
4. Choose the logo type and team. The team selector supplies TEAMABR2; you can also enter a custom two-character asset code. This is not the numeric TEAMCODE classification.
5. Choose the PNG and click **Build Preview**. A wrong-size PNG is rejected with required and actual dimensions; the tool does not rescale it.
6. Choose the game folder and click **Save to Game / nba**. This immediately writes the logo asset; it is separate from roster Save/Save As.

The selected base supplies APT/CONST/EBO, texture size, format and layout. The tool replaces only texture pixels, renames internal BIG members and the complete EBO asset reference, and retains placement, UVs, headers and trailing data. It does not blindly replace every occurrence of the placeholder string inside binary or texture data. The 2005/06 creator uses the bases supplied in `logocreation_base.zip`; it does not rely on big_extract, big_from_dir or gx.

## NBA Live 07 and 08

Studio exports the final layered PSDs directly from the matching PhotoshopTemplates folder. Place artwork inside the masked group where present. Leave the Score fade and 08 Jersey Selection mask enabled. Studio copies PNG alpha exactly once. Use a full-size PNG with a two-character TEAMABR2 code, including custom codes.

| Type | PNG size | Output using code zz |
|---|---|---|
| Large | 256×256 | logos~large~zz_l.big |
| Medium | 128×128 | logos~medium~zz.big |
| Portrait Large | 256×64 | logos~port_lrg~zz.big and logos~port_lrg~zz_p.big |
| Road Trip | 128×128 | logos~roadtrip~zz.big |
| Schedule | 64×64 | schedule~sched_zz.big |
| Score | 256×32 | logos~score~zz_s.big |
| Wordmark | 128×64 | logos~wordmark~zz.big |
| Jersey Selection (08 only) | 256×256 | logos~large~zz_jsel.big |

Each game uses fixed layouts for every code. The portrait rectangle is 139×62 and Score uses 135×19 from the upper left. Jsel uses the full 256×256 canvas. Include the desired pin and line in Road Trip artwork. Studio builds both portraits before saving. If the second write fails, it restores the first file or removes the newly created one.

The 07/08 bases contain blank pixels and retain game-specific placement metadata. The reference codes were BO for most types, CI for Score and DT for 08 Jsel. Native game testing is pending.

## 2005 and 06 dimensions

Width comes first. Non-square templates are intentional.

| Game | Type | PNG width×height |
|---|---|---|
| 2005 | Large — Left | 256×256 |
| 2005 | Large — Right | 256×256 |
| 2005 | Overlay | 128×64 |
| 2005 | Portrait Large | 128×64 |
| 2005 | Transition FSH | 512×512 |
| 2005 | Medium | 128×128 |
| 2005 | Wordmark | 128×64 |
| 2005 | Schedule | 64×64 |
| 06 | Large | 256×256 |
| 06 | Jersey Selection | 256×256 |
| 06 | Overlay | 256×64 |
| 06 | Pause | 256×64 |
| 06 | Portrait Large | 256×64 |
| 06 | Medium | 128×128 |
| 06 | Wordmark | 128×64 |
| 06 | Schedule | 64×64 |

## 2005 and 06 Photoshop files

The PSDs are RGB, 8-bit, with a transparent artwork layer and a hidden reference layer containing the supplied base texture. Their merged image is intentionally transparent until artwork is added. Export PNG with transparency at 100% dimensions. Template exports refuse to overwrite an existing set; choose another destination folder.

PSD headers, dimensions, alpha and layer records were checked programmatically; Photoshop itself was not available for an application-level open/export test. FSH texture dimensions govern input validation, regardless of how the composed logo appears in the preview.

## Output and backups

Normal logo outputs retain names such as `logos~large~bo_l.big` or `schedule~sched_bo.big`. The 2005 transition type is a standalone `{four_character_code}_trans.fsh`; it uses TEAMABR4 when a team is chosen, with a manual asset-code override available. Transition textures retain DXT3, including its 4-bit alpha precision; other supplied bases retain BGRA32.

Outputs always go into the selected game's **nba** folder, including an existing differently cased NBA folder. Existing files are copied to `StudioAssetBackups/<timestamp>/nba/` before atomic replacement. Original FE archives and other override folders are not changed. The dialog warns if a matching loose sgsm override may hide the installed nba logo; resolve that override separately if needed.

## Earlier 2005 and 06 verification

174 automated tests passed. New coverage checks all 16 game/type combinations, decoded texture pixels and alpha, preserved APT/CONST/EBO data, exact image sizes, invalid codes/PNG types, PSD dimensions/layers, unchanged data after failed writes, backups, destination checks, preview invalidation and stale game-folder protection. The dialog was visually inspected with a composed supplied-base logo.

The desktop test environment uses offscreen Qt on Linux. These newly generated assets still need native-game testing in NBA Live 2005/06. The existing preview renderer supports a subset of APT; it does not execute arbitrary ActionScript. This tool supports the supplied bases rather than accepting arbitrary replacement BIG layouts. Added dependency: Pillow>=12,<14 for PNG/PSD handling and DXT3 encoding; tested with Pillow 13.0.0.

The application code remains GPL-3.0-only. The logo-base art/binaries are user-supplied reference assets, not newly authored application source; the application license does not assert ownership or grant new rights to that artwork.
