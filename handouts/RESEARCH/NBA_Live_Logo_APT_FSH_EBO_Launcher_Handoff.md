# NBA Live frontend logos — BIG, APT/CONST, UI EBO and FSH

**Launcher handoff • 2026-11-21**

This document transfers the logo-loading knowledge implemented in NBA Live Creation Studio to the launcher project. It describes the retained PyQt6 v0.1.10-alpha reader and a newly inspected real NBA Live 06 medium-logo package. It distinguishes verified package facts from renderer limitations and proposed launcher behavior.

## Start here

A frontend logo BIG is a **small authored scene**, often containing four matching members:

| Member | Role |
|---|---|
| `.apt` | Character definitions, sprite timelines, display depths, placements and transforms |
| `.const` | Companion metadata, root APT offset and constants; required even when its constant count is zero |
| `.ebo` | UI geometry, indices, vertex colors, render bindings and texture-coordinate matrices |
| `.fsh` | One or more texture images; may contain padded artwork or atlas regions |

FSH pixels alone do not necessarily represent the final logo's shape, scale, crop or placement. For faithful reproduction, follow the APT display list, select the associated EBO geometry, resolve its texture and apply its texture-coordinate matrix before compositing.

For a standalone launcher logo, the final scene can be rendered once to transparent RGBA and cached. A full ActionScript runtime is not needed for the simple static package inspected here. More complex animated packages may require features beyond the existing preview renderer.

## 1. Which assets to request

### Team identity

Creation Studio builds frontend logo names from **`teams.dbf.TEAMABR2`**, trimmed and lowercased. It uses `TEAMNUM` to associate a roster team ID with the team row. Keep numeric team IDs, the two-letter logo code, the four-letter uniform/stadium-style codes, and display names as separate values.

Example: the supplied package is `logos~medium~go.big`, and its internal members use stem `go`. The rendered artwork is the Warriors logo. This example is evidence for that package, not a universal rule that the same code or artwork must be present in every roster/mod.

### Families requested by Creation Studio

| Purpose | Logical BIG name | Archive family |
|---|---|---|
| Medium | `logos~medium~{code}.big` | `logos.viv` |
| Overlay | `logos~overlays~{code}.big` | `logos.viv` |
| Large portrait | `logos~port_lrg~{code}.big` | `logos.viv` |
| Wordmark | `logos~wordmark~{code}.big` | `logos.viv` |
| Schedule | `schedule~sched_{code}.big` | `schedule.viv` |
| 2005 large left | `logos~large~{code}_l.big` | `logos.viv` |
| 2005 large right | `logos~large~{code}_r.big` | `logos.viv` |
| 06 jersey selection | `logos~large~{code}_jsel.big` | `logos.viv` |
| 06 large | `logos~large~{code}_l.big` | `logos.viv` |
| 06 pause | `logos~pause~{code}.big` | `logos.viv` |
| 06 PDA | `logos~PDA~{code}_pda.big` | `logos.viv` |

The normal base archives are `game\fe\logos.viv` and `game\fe\schedule.viv`. These names are lookup candidates used by Studio. A variant can be absent, particularly in custom installations. Do not imply that every game/team has every variant, or that 07/08 packages were comprehensively verified by the 05/06 work.

The `~` characters belong to EA's logical package names. An outer name such as `logos~medium~go.big` does **not** require internal members named `logos~medium~go.apt`; the inspected package contains `go.apt`, `go.const`, `go.ebo`, `go.fsh`.

## 2. Override-first asset lookup

The Studio resolver's supported order for ordinary logo packages is:

1. Loose logical BIG in `game\sgsm`.
2. Loose logical BIG in `game\nba`.
3. Loose logical BIG in `game\faces`.
4. Matching entry in a replacement `logos.viv` or `schedule.viv` under `sgsm`, then `nba`, then `faces`, then `fe`.

For example, try `sgsm\logos~medium~go.big`, `nba\logos~medium~go.big`, `faces\logos~medium~go.big`, then that logical member in `sgsm\logos.viv`, `nba\logos.viv`, `faces\logos.viv`, `fe\logos.viv`.

This is the **implemented editor resolver**, including the user's requested `faces` and `nba` support. It is not a claim that the original executable's complete search order has been recovered.

Implementation details worth retaining:

- Match filesystem components and archive members case-insensitively.
- Prefer a complete member-name match; basename fallback is allowed only when unique.
- Reject ambiguous duplicates rather than choosing an arbitrary member.
- Preserve a source description, such as `fe/logos.viv → logos~medium~go.big`, for diagnostics.
- Index VIV directories once and read only the requested member. Do not load an entire large VIV for each team.
- Invalidate archive indexes when the source file changes.
- Rendering and lookup should read original assets; they need not rewrite or extract the game's archives to disk.

## 3. BIG / VIV and compression

The current reader supports EA archive signatures **`BIGF`** and **`BIG4`**. VIV and BIG names can both refer to this archive family; inspect the magic rather than trusting the extension.

Supported directory facts:

| Location | Interpretation |
|---|---|
| Header +0x08 | Big-endian uint32 member count |
| Header +0x0C | Big-endian uint32 directory-end offset |
| Directory begins +0x10 | Repeated member records |
| Each record | Big-endian uint32 payload offset, big-endian uint32 payload size, then NUL-terminated name |

Check offsets and lengths against the real file size, bound counts, reject ambiguous names, and validate extraction paths if extraction is implemented. A compressed member's directory size is its stored size, not its expanded size.

### RefPack / QFS

RefPack can wrap an archive member or another asset payload. The decoder recognizes supported headers at offset 0 or offset 4, reads the declared expanded size, and validates literal runs/back-references and final output length. It handles overlapping back-references by copying from the growing output.

Do not pass RefPack data directly to the APT, EBO or FSH parser. Decompress at the layer where compression is detected, then inspect the expanded signature. The retained decoder permits at most 256 MiB expanded output; that is a protective implementation limit, not an NBA Live format constant.

Do not invent a requirement that every BIG member is compressed. The supplied Warriors package members are directly readable.

## 4. APT and CONST: decide what gets drawn

### Supported signatures

The existing reader accepts the observed APT signature families `Apt Data:7`, `Apt Data:6`, `Apt Data:3`, and `Apt Data`, followed by the expected 0x1A marker. Its CONST companion begins with `Apt constant file`.

The inspected Warriors APT uses **`Apt Data:3`**. Do not hardcode only version 6/7.

### Relevant offsets in the supported reader

APT/CONST integer and float fields described here are little-endian.

| Structure | Offset | Meaning used by the reader |
|---|---|---|
| CONST | +20 decimal / +0x14 | uint32 root record offset **inside the APT** |
| CONST | +24 decimal / +0x18 | Constant count |
| CONST | +32 decimal / +0x20 | Constant records, 8 bytes each |
| APT root | +20 decimal / +0x14 | Character count |
| APT root | +24 decimal / +0x18 | Pointer/offset to character-offset table |
| Root or sprite | +8 | Frame count |
| Root or sprite | +12 | Offset to frame table |
| Frame record | +0 | Item count |
| Frame record | +4 | Offset to item-offset table |

These are fields implemented for the supported variants, not a complete specification of every APT version.

### Display-list behavior

Relevant decoded kinds:

| Kind | Meaning in this reader |
|---:|---|
| Character kind 1 | Shape drawable, associated with EBO geometry |
| Character kind 5 | Sprite with its own timeline |
| Character kind 7 | Image reference |
| Timeline item kind 3 | Place/update character at a depth |
| Timeline item kind 4 | Remove character from a depth |

For a place/update item, the supported layout includes depth at +8, character ID at +12, six float transform values at +16, and optional instance-name pointer at +52. Character ID `0xFFFFFFFF` retains the character already at that depth. A frame must be evaluated cumulatively: process earlier frame changes, apply updates/removals, and draw the resulting display state. Drawing just the placements physically stored in the requested frame is insufficient.

Draw depths in order. Walk child sprites recursively, retaining their parent transforms and depth path. Bound recursion and detect cycles.

### Affine transforms

The six-value convention used in Studio is `(a,b,c,d,tx,ty)`:

```text
x' = a*x + b*y + tx
y' = c*x + d*y + ty
```

Nested placement is **parent × child**. For parent P and child Q:

```text
a  = Pa*Qa + Pb*Qc
b  = Pa*Qb + Pb*Qd
c  = Pc*Qa + Pd*Qc
d  = Pc*Qb + Pd*Qd
tx = Pa*Qtx + Pb*Qty + Ptx
ty = Pc*Qtx + Pd*Qty + Pty
```

Do not accidentally transpose `(b,c)` when converting to a Qt/OpenGL/JavaScript matrix API. Test translated, scaled and nested sprites, not just identity matrices.

### Character → geometry / image linkage

The retained reader uses the supported shape/image arrangement and the EBO mesh-name convention `str(shapeCharacterID - 1)`. It checks an image reference at shape+24 and can fall back to the preceding image character; an image record provides an external image ID at +8.

That mapping works for the implemented fixtures and the inspected package. It is a **supported convention with fallback logic**, not proof that arbitrary APT character IDs equal FSH texture names. Preserve both character IDs and external image IDs in diagnostics.

### CONST is required even with zero constants

The supplied `go.const` is only 32 bytes and has constant count zero. It still identifies the APT root at offset 24. Discarding it because there are no constants loses information needed to find the scene.

## 5. UI EBO: geometry and texture mapping

### Distinguish frontend EBO from stadium/player EBO

The loader here targets **UI EBO** with signature `EBO\0` and version uint32 `0x11`. It is not the generic stadium/court/player model loader. Although UI vertices have XYZ coordinates, these assets can represent flat interface artwork. Feeding the package into a 3D player/jersey renderer is unnecessary for a static team logo.

### Relevant header and table facts

| Location | Meaning used by the supported parser |
|---|---|
| +0x18 / +24 decimal | External binding table offset |
| +0x1C / +28 decimal | Mesh table offset |
| +0x20 / +32 decimal | String-table offset |
| +0x28 / +40 decimal | uint16 external binding count |
| +0x2A / +42 decimal | uint16 mesh count |
| Mesh table | 12-byte records |
| External binding table | 24-byte records |

The parser validates `meshTable + meshCount*12 == stringTable`. Some references are relative to their containing record or field; others are absolute file offsets. Do not apply one global pointer-conversion rule to every EBO field.

A mesh-table record contains a type/string reference, name offset, and a signed relative mesh pointer at record+8. Supported mesh type is Geometry. A supported mesh has its batch count at mesh+12 and batch table pointer at mesh+16; the existing reader expects the batch table at mesh+104. Batch records are 48 bytes.

### Stream descriptor

The batch points to a nine-DWORD descriptor used by the reader:

```text
recordKind, positionStream, colorStream, indexStream,
vertexCount, triangleCount, matrixOffset, unused, material
```

Supported descriptor kinds are 3 and 5. These are current parser restrictions, not a claim that all EBOs have only two kinds.

| Stream | Supported interpretation |
|---|---|
| Positions | Float32 XYZ, stride 12 |
| Vertex colors | Four bytes BGRA, converted to RGBA |
| Indices | Little-endian uint16 triangle strip, stride 2 |
| Matrix | 16 float32 values at the descriptor's matrix offset |

Triangle strips alternate winding. Swap the first two indices on alternating triangles, skip degenerate triples, and reject indices outside the vertex array. Do not treat the strip as an independent triangle list.

### UVs are derived from the EBO matrix

For the supported textured UI batches:

```text
local = [x, y, z, 1]
uPixels = dot(local, matrix row 0)
vPixels = dot(local, matrix row 1)
u = uPixels / textureWidth
v = vPixels / textureHeight
```

The current code reads the 16 floats into a 4×4 row-major array and uses its first two rows. It does **not** blindly apply this as a second screen-placement matrix.

Apply the APT affine transform to positions for screen placement. Calculate these UVs from the **original local EBO positions**. Using transformed screen coordinates as UV inputs makes a translated/scaled logo sample the wrong part of its texture.

Do not assume UVs span 0..1, that the mesh fills the texture, or that texture size equals authored display size.

### Texture bindings

External EBO bindings identify runtime render profiles; the real example uses `gTextureScaleApt_RMRuntime`.

The retained implementation attempts texture resolution through:

1. A recovered EBO texture/material name.
2. Exact texture name, then an unambiguous namespace suffix such as `texture0:buni` → `buni`.
3. APT external image ID.
4. APT image character ID.

The EBO parser's material-name recovery also contains a limited heuristic: pair sorted textured material references with discovered asset strings only when counts agree. That is **not a fully decoded general EBO material graph**. If names do not establish a match, keep the binding unresolved instead of selecting the first texture.

For the supplied logo, the APT external image ID `1` resolves FSH image name `1`; the material-name heuristic is not needed.

## 6. FSH: decode the correct container and pixel format

The project encountered **two different PC FSH container layouts**. Select by magic.

### `ShpF`

The supported parser checks the declared byte size at +4 and reads a big-endian texture count at +8. Its directory uses big-endian payload offset and size followed by a NUL-terminated image name.

A supported image record has a minimum 32-byte header, including:

| Image-relative offset | Supported meaning |
|---|---|
| +0 | Little-endian uint16 raw format value |
| +2 | Little-endian uint16 flags |
| +8 | Header length |
| +12 | Pixel payload size |
| +24 | Width, uint32 |
| +28 | Height, uint32 |

The pixel format is selected with `rawFormat & 0x7F`; do not compare the full raw uint16 directly with a single-byte format ID. The sample's raw value is **0x017D**, which selects pixel format **0x7D**.

### `SHPI`

The classic PC layout has little-endian declared size and item count, and a directory of four-byte names plus uint32 offsets. Supported image headers are 16 bytes; width/height are uint16 at image+4/+6. The image code's low seven bits select pixel format. Its high bit can indicate compressed pixel payload, for which the reader validates a RefPack header before decompressing.

Do not interpret SHPI image offsets as ShpF directory entries or impose the ShpF 32-byte image header on SHPI. A previous `Unsupported FSH image header for texture0:buni` issue was addressed by supporting the actual header/layout variants. Such an error can be a parser limitation, not evidence that the game's file is corrupt.

### Pixel formats decoded by the retained reader

| Format ID | Pixel layout |
|---|---|
| 0x60 | DXT1 / BC1 |
| 0x61 | DXT3 / BC2, explicit 4-bit alpha |
| 0x62 | DXT5 / BC3, interpolated alpha |
| 0x7D | 32-bit BGRA → RGBA |
| 0x7F | 24-bit BGR → RGB, opaque alpha |
| 0x7E | ARGB1555 |
| 0x78 | RGB565 |
| 0x6D | ARGB4444 |

Decode DXT in 4×4 blocks and crop the last blocks for non-multiple-of-four dimensions. For DXT1, honor the transparent fourth color when the endpoint ordering selects that mode. The code handles base-image preview; it is not a complete mipmap/palette/console-swizzle authoring library.

Keep alpha. A transparent pixel's RGB is not a reliable signal for background removal. Do not recolor black pixels as transparent or add an opaque background during decode.

Do not add a universal vertical flip: use decoded pixel rows with the recovered UV mapping. Resolve a demonstrated orientation problem at its actual layer instead of flipping all frontend assets because another model/texture workflow needed it.

## 7. Concrete real package: `logos~medium~go.big`

This file was inspected directly for this handoff.

| Property | Value |
|---|---|
| File size | 67,456 bytes |
| SHA-256 | `d419df01806658c8974fc2351c3776b9f8690cd569cf7bbf9185cafb1a954d3a` |
| Artwork | Warriors logo |
| APT signature | `Apt Data:3` |
| CONST size | 32 bytes |
| CONST constant count | 0 |
| Root offset inside APT | 24 / 0x18 |
| APT character count | 3 |
| Root frame count | 1 |

### Archive members

| Member | File offset | Size |
|---|---:|---:|
| `go.apt` | 128 | 212 |
| `go.const` | 384 | 32 |
| `go.ebo` | 512 | 1,268 |
| `go.fsh` | 1,792 | 65,664 |

The archive also includes alignment/padding; sizes should come from the directory, not differences between adjacent offsets.

### Scene linkage

| Layer | Observed value |
|---|---|
| Display depth | 1 |
| Shape character | 2 |
| Image character / external image ID | 1 / 1 |
| EBO mesh name | `1` |
| FSH image name | `1` |
| APT affine transform | Identity `(1,0,0,1,0,0)` |
| EBO profile | `gTextureScaleApt_RMRuntime` |
| EBO material reference | 284 / 0x11C, an in-file reference, not texture ID 284 |
| FSH magic | `ShpF` |
| FSH image header offset | 48 |
| Raw image format / selected format | 0x017D / 0x7D |
| Image header length | 32 |
| Texture dimensions | 128×128 |

EBO vertices:

| Vertex | X | Y | Z |
|---:|---:|---:|---:|
| 0 | 15 | 15 | 0 |
| 1 | 117 | 15 | 0 |
| 2 | 15 | 115 | 0 |
| 3 | 117 | 115 | 0 |

All vertex colors are white with alpha 255. The strip produces `(0,1,2)` and `(2,1,3)`.

The texture-coordinate matrix is:

```text
1  0  0  -15
0  1  0  -15
0  0  1    0
0  0  0    1
```

Therefore:

```text
u = (x - 15) / 128
v = (y - 15) / 128
```

The geometric rectangle spans **102×100 authored coordinate units**, starting at `(15,15)`. Its UV range is `(0,0)` through `(102/128,100/128)`, or `(0.796875,0.78125)` at the far corner. Stretching the entire 128×128 FSH onto that rectangle would sample different pixels.

The current software preview rendered the package successfully at frame 0. Its alpha-bounds thumbnail is **101×100 pixels**, because visible alpha bounds can be narrower than the geometric rectangle. That thumbnail size is an output of the current rasterizer/crop, not a stored package size or guaranteed native-game pixel-perfect result.

This example establishes the geometry/UV relationship. It does **not** establish a universal 128×128 stage size for all logo variants. The fixed 128×128 rule requested earlier applies specifically to player portraits; do not spread it to every frontend screen or logo family.

## 8. Canvas, crop and launcher placement

Separate three coordinate spaces:

| Space | Meaning |
|---|---|
| Texture | FSH pixel coordinates, possibly with unused or atlas content |
| Authored scene | EBO local geometry positioned through APT transforms |
| Launcher UI | The rectangle where the composed result is displayed |

For reusable loading, return an RGBA image **plus origin/bounds metadata**, rather than losing registration information through an unconditional crop.

Two useful output modes:

- **Authored canvas:** preserve the requested canvas and transparent margins. Use for player portraits and assets whose registration must match another authored screen.
- **Tight thumbnail:** crop to visible alpha bounds and retain the removed origin. Useful for standalone logo selection tiles. Fit the finished result into a launcher slot while preserving aspect ratio.

The current `render_big(..., portrait=False)` uses a 640×480 temporary stage and then crops to visible alpha; `portrait=True` uses a fixed 128×128 stage without auto-fitting or recentering. Those are **Studio preview policies**, not dimensions recovered from every APT file. A general launcher renderer should support explicit canvas/bounds and avoid silently clipping logos with negative positions or larger coordinates.

Changing where a logo sits in the launcher should change its final UI transform. It should not change the UV matrix or mutate game assets.

## 9. Compositing and rendering details

The retained software renderer:

1. Builds the requested APT display state.
2. Finds matching EBO batches for each drawable.
3. Transforms local vertices with the composed APT matrix.
4. Resolves the correct FSH texture.
5. Derives UVs from local vertices and the EBO matrix.
6. Rasterizes triangles in display order.
7. Composites with source-over into transparent RGBA.

It uses pixel-center sampling, barycentric interpolation, nearest texture sampling with clamped UVs, and per-batch shared-edge coverage to avoid double-blending a translucent quad's diagonal. Those sampling/coverage choices are implementation details, not a proven recreation of every native rasterization rule.

For straight-alpha RGBA:

```text
Aout = As + Ad*(1-As)
Cout = (Cs*As + Cd*Ad*(1-As)) / Aout    when Aout > 0
```

Qt image storage or GPU blending may use premultiplied alpha. Convert consistently at that boundary; do not treat already-premultiplied RGB as straight alpha or premultiply twice. Halos around transparent edges often come from inconsistent alpha handling or scaling.

Current limitation: solid-color batches interpolate vertex RGBA, but textured batches sample the texture without a complete implementation of texture×vertex tint, APT color transforms or shader-specific effects. The real sample has white vertex colors, so it does not exercise that limitation. Preserve these properties in a new renderer and implement them when a real package requires them.

## 10. Suggested launcher API and cache

This is an implementation recommendation, not an existing launcher interface:

```python
load_team_logo(game_dir, team_code, variant, frame=0) -> LogoResult

LogoResult:
    rgba
    authored_bounds
    crop_origin
    source_description
    package_digest
    frame
    warnings
```

Keep resolution, decoding and UI display separate. A practical path is:

1. Resolve the requested variant through overrides and its VIV family.
2. Read/decompress the logical BIG.
3. Identify the intended APT and same-stem CONST/EBO/FSH companions.
4. Evaluate a supported static frame and render to RGBA.
5. Cache the result and display it in the launcher.

Do not blindly take the first APT if a BIG contains several scenes. The current Studio preview chooses its first matching scene; a reusable launcher service should make scene selection explicit or reject ambiguity.

Cache by package content hash, selected scene/frame, rendering mode/canvas and relevant render parameters. A team code alone is insufficient because a loose override can replace its package. Keep archive indexes keyed to file identity/change information. Decode away from the UI thread, and discard stale results when team/game/variant changes while a job is running.

A missing or unsupported logo should yield a clear placeholder and useful diagnostic; it should not crash roster import or silently show another team's first available image. If the launcher wants a variant fallback policy, define and log it explicitly.

## 11. Existing source to reuse

The implementation is in **NBA Live Creation Studio PyQt6 v0.1.10-alpha**:

| File / function | Responsibility |
|---|---|
| `nba_live_studio/ea.py: decompress` | RefPack decoding |
| `ea.py: archive_directory / archive_entries / unpack_big` | BIG/VIV member directory and payloads |
| `ea.py: display_list / compose` | APT/CONST timeline and parent transforms |
| `ea.py: parse_ebo` | Supported UI EBO geometry and bindings |
| `ea.py: parse_fsh / parse_shpi / decode_pixels` | FSH containers and texture decoding |
| `ea.py: resolve_texture` | EBO/APT-to-FSH lookup |
| `ea.py: rasterize / over / render_big` | RGBA preview composition |
| `nba_live_studio/assets.py: AssetStore / Archive` | Override resolution, VIV indexing and render cache |
| `nba_live_studio/ui.py: team_previews` | Team code and logical logo variant names |
| `nba_live_studio/asset_widgets.py` | Preview jobs/UI integration |

The decoding core depends on NumPy; it does not require PyQt just to decode and render arrays. The desktop UI uses PyQt6. A PNG or RGBA bridge can feed an HTML launcher, or RGBA can be converted into the launcher's image type. These are integration options; this handoff does not change the launcher or prescribe its UI framework.

The supplied Studio source is GPL-3.0-only. Preserve its license and notices when reusing it; this technical handoff does not relicense that code or redistribute the game's artwork.

## 12. Verification and remaining limits

### Verified for this handoff

- Read the released v0.1.10-alpha decoder/resolver source.
- Parsed the real supplied `logos~medium~go.big` and its four members.
- Resolved APT image `1` → EBO mesh `1` → FSH texture `1`.
- Checked geometry, matrix, format and dimensions listed above.
- Rendered frame 0 to transparent RGBA and visually inspected the Warriors output.

Earlier project checks also cover synthetic APT/CONST/EBO/FSH/archive fixtures, parent transforms, frames, alpha, compression, override ordering and stale UI results. Those checks support implementation behavior; they do not mean every original logo package has been tested.

### Supported subset, not complete native APT

The retained preview does not execute general ActionScript, resolve every import/external movie, render dynamic text/fonts, or implement every mask, filter, blend mode, color transform and material shader. Multi-scene selection, sprite-local timing and broader EBO material resolution also need care for more complex packages. A static frame can be empty even when an animated package later becomes visible; report that distinction rather than assuming the FSH is broken.

### Important pitfalls for the launcher chat

- Do not equate FSH dimensions with final logo size.
- Do not ignore EBO UV matrices or parent APT transforms.
- Do not substitute texture ID, material reference and APT character ID for one another.
- Do not discard a zero-constant CONST file.
- Do not force every logo onto the portrait-specific 128×128 canvas.
- Do not stretch wordmarks into square slots without preserving aspect ratio.
- Do not apply stadium/player EBO assumptions to UI EBO.
- Do not lose transparent margins/registration without retaining crop origin.
- Do not assume all FSH files share the same header layout.
- Do not treat Studio's supported subset as a complete specification of the engine.

## 13. Short implementation brief to carry into the launcher chat

Use `TEAMABR2` to request the appropriate `logos~...~{code}.big` or schedule package. Resolve loose overrides in sgsm/nba/faces before the relevant VIV archives. Open BIG/VIV by signature and decode RefPack where present. Pair APT with its same-stem CONST/EBO/FSH. Evaluate the APT display list, compose sprite transforms and draw EBO geometry using the EBO texture-coordinate matrix and resolved FSH image. Preserve RGBA and authored/crop bounds. Cache the rendered static logo outside the UI thread. Start with the verified Warriors medium package and retain explicit diagnostics for unsupported scene features.
