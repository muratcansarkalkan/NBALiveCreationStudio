> Historical notes. The final 07/08 implementation in [LOGO_CREATOR.md](../docs/features/LOGO_CREATOR.md) supersedes the template filenames, stock-team restrictions and authoring status below.

# 07 logo creator · December 24 update

Studio now supports Large, Road Trip and Portrait Large for the 30 NBA team codes in Live 07. Select the game folder for preview. Studio uses each original package from fe/logos.viv or the extracted fe/logos directory when the archive is absent. Each portrait save writes both names with the same pixels and their own geometry. The template selector shows the appropriate PSD filename. See PhotoshopTemplates/NBA_Live_07/EBO_07.md for the team mapping.

All 120 packages were checked against the extracted files and rebuilt in a temporary folder. Geometry and non-pixel bytes stayed intact. Masks are based on the two EBO triangles per texture, rounded to pixel boundaries. The inventory lists archive members and matching loose overrides for both games. Archive presence does not establish which screens use each file. Gameplay and Photoshop testing remain open. Other 07 authoring types and 08 authoring remain pending. Score is omitted for custom scoreboards.
