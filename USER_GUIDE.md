# NBA Live Creation Studio user guide

For the PC editions of NBA Live 2005, 06, 07 and 08. Start with [your first edit](#1-your-first-edit). If you are looking for a particular field, see the [attribute reference](README.md#player-attributes).

| I want to… | Go to |
|---|---|
| Install Studio, open a roster and save a copy | [1. Your first edit](#1-your-first-edit) |
| Know what gets saved and how to undo a change | [2. Saving and recovery](#2-saving-and-recovery) |
| Edit a player, contract, appearance or rating | [3. Players](#3-players) |
| Create, duplicate, transfer or restore a player | [4. Player actions](#4-player-actions) |
| Set a starting five or move players between teams | [5. Roster Manager](#5-roster-manager) |
| Choose abilities, dunk packages and shot zones | [6. Player tools by game](#6-player-tools-by-game) |
| Edit a team, coach or uniform | [7. Teams, coaches and jerseys](#7-teams-coaches-and-jerseys) |
| Change many records or edit a raw field | [8. Bulk Tools and DBF Tables](#8-bulk-tools-and-dbf-tables) |
| Inspect a contract or tuning file | [9. Trade and salary](#9-trade-and-salary) |
| Replace a portrait or build team logos | [10. Assets and logos](#10-assets-and-logos) |
| Convert a 2K14 roster | [11. NBA 2K14 conversion](#11-nba-2k14-conversion) |
| Interpret warnings or fix a problem | [12. Validation and troubleshooting](#12-validation-and-troubleshooting) |

## 1. Your first edit

### Install and choose the two folders

On Windows, extract the complete Studio folder. Install Python 3.10 or later, run **install_dependencies.bat** once, then double-click **run_studio.bat**. For terminal commands, see [Run from source](README.md#run-from-source).

Close the game before changing files it uses. Keep a separate copy of the entire original roster folder, including any subfolders. Extract downloaded roster archives before opening them.

| Button | Select | Example |
|---|---|---|
| **Open Roster** | The individual save folder containing `players.dbf` and the other roster files | `Documents\NBA LIVE 08\saves\MyRoster` |
| **Game Folder** | The installation root containing folders such as `fe`, `sgsm` or `loc` | `D:\Games\NBA Live 08` |

Studio remembers the game folder separately for each edition. Ordinary DBF editing works without a game folder. Set it for asset previews, accessory names, game-specific tuning and installing artwork. Avoid editing the factory data in `database\Origdb` as your working save.

### Walkthrough — change a jersey number

1. Choose your NBA Live edition in the toolbar. Click **Open Roster** (Ctrl+O). The starting location is normally the corresponding `NBA LIVE 2005`, `NBA LIVE 06`, `NBA LIVE 07` or `NBA LIVE 08` folder under Documents, inside `saves`. If you selected a parent folder, pick the intended roster from the list.
2. Confirm the edition after opening. Studio recognizes the full 08 shooting schema. For a partial custom roster, check the profile yourself. Changing the game selector does not convert files.
3. Click **Validate**. Note existing warnings, especially any related to your player or team. You can compare them with the results after editing.
4. Choose **Save As** (Ctrl+Shift+S). Create and select an empty sibling folder such as `MyRoster_Test`. Studio switches to that copy. Its internal save name may still match the original.
5. On **Players**, filter by team and search for a player. Select the row, confirm the name and ID, then open **General** in the editor. Change **Number** to an unused number on that team. Press Tab to finish the edit.
6. Click **Changes**. Check the player, field and new value. Run **Validate** again. A number-only edit does not need a ratings calculation.
7. Press Ctrl+S. Reopen the test folder and check the number. Load the working copy in the game and confirm the correct player changed.

**If you see the wrong player**, stop before saving. Clear the team filter and search by PLAYERID. Sorting the list changes the display order only.

## 2. Saving and recovery

| Action | When files change |
|---|---|
| Edit a field, create a player, swap a starter, apply a bulk preview | In memory until **Save** or **Save As**. |
| **Changes** or **Validate** | Review only. Neither repairs nor saves data. |
| **Save** (Ctrl+S) | Writes changed tables to the active folder. |
| **Save As** (Ctrl+Shift+S) | Writes all loaded tables into the selected folder and makes it current. |
| Export PNG, PSD, asset or player JSON | Creates separate files immediately. |
| **Import / Replace**, **Create Loose Override**, **Save to Game / nba** | Writes game assets immediately. |
| Live 06 WORKETHC repair | Replaces a tuning file once confirmed. |
| **Convert roster** or save a manual match | Writes to the converter output independently of the open roster. |

**Before saving**, finish the active field, click **Changes** and check every table involved. For example, a player creation should include both the player and appearance records. **Changes** is an unsaved change list, not a permanent history.

**To abandon unsaved edits**, open another roster or close Studio, choose **Discard** when prompted, then reopen the last saved copy. **Cancel** keeps the current session open. Discard affects all pending roster edits. To reverse just one value, enter its old value and review Changes again.

**To recover a saved roster**, close the game and Studio. First copy the current folder elsewhere. Locate the matching `StudioBackup-<timestamp>` inside the destination roster. Copy the backed-up DBFs together over their counterparts in a working copy. Reopen it and validate. A backup contains only files that already existed and were about to be replaced. For a complete rollback, use your full folder copy.

**Save As** copies missing companion files such as `save.dat` from the roster root. It leaves existing companions in the destination untouched and does not copy nested folders or change the internal save title. A converted pair of tables alone cannot supply an entire game save.

## 3. Players

Search by name, player ID or player package. The team filter and search work together. Click a column heading to sort. Edit in the tabs beside the player list. Fields depend on the selected game and the tables present.

| Tab | What to do |
|---|---|
| **General** | Check name, jersey number, positions, team, school, hometown, birth date and player package. Use Roster Manager for lineup changes. |
| **Ratings** | Edit basketball skills, athletic ratings and tendencies. See the [field dictionary](README.md#player-attributes). |
| **Contract** | Inspect the current deal, expectations, dynasty state and trade AI values. |
| **Draft / Injury** | Review draft history, injury ID and injury/recovery dates together. |
| **Style** and **Flags** | Review playing style and stored switches. Keep unknown values unless you know their purpose. |
| **Appearance** | Edit the linked appearance row, physical attributes, face, hair, equipment and colors. |
| **Game Specific** | Check fields such as learning, work ethic, speech, clutch or chemistry where available. |
| **Player Tools** | Calculate overall, update derived values, manage player records or move a player. |

### Example — improve outside shooting

1. Write down the current **3 Point**, **3PT Tendency** and **Overall**. A player's accuracy and willingness to attempt threes are distinct.
2. Change **3 Point** from, for example, 72 to 77. Leave the other skills alone.
3. Choose **Player Tools → Calculate Overall** to refresh only the summary. Choose **Calculate Derived Fields / Overall** if you also want Studio to update related fields including shooting and eligible packages.
4. Return to Ratings. If you want to keep a custom tendency, enter it after the broader calculation. Review **Changes** for ability or package changes before saving.

Overall weights depend on **Position**. Changing a center into a point guard can change overall even with identical skills. A direct edit to Overall can be overwritten by the next calculation. Guided rating and position edits can also update FSS fields automatically in 06–08.

### Biography and appearance

- Choose hometown and college by name. Studio stores IDs. An unknown value can be valid in a modded roster. Check the matching lookup table before replacing it.
- Calendar controls store dates as `YYYYMMDD`. Leave an unset date alone to keep it unset. A height of 6 feet 3 inches is stored as 75 inches. Weight is in pounds.
- **PLAYERID** links the player to **APPEARID**. **PLAYERPKG** is the art identifier. Changing a package can point to existing art, but it does not create a portrait, face or body.
- For a custom body use **BODYTYPE 9** in 2005 or **3** in 06–08. Check the expected model names in Studio and supply the matching files. See [2005 body guidance](docs/features/BODYTYPE_2005.md).
- For accessories, select the style first. Some styles disable custom colors. Use the swatch, color picker or hex entry where available. A skin tone is an index, not an RGB color.
- To refresh accessory labels after installing a mod, set **Game Folder** and click **Reload Names**. If a name cannot be resolved, the numeric ID remains useful.

### Contracts

On **Contract → Current Contract**, review annual salary, total salary, raise, original length, years left and contract team. Use the salary units in the roster. Compare with a nearby player on a known deal before entering figures. Check that years left make sense for the original length.

**Player Expectations** holds preferred length and negotiation targets. **Dynasty State** includes minimum-contract status, Bird service and negotiation history. **Trade AI** holds stored valuation fields. A preview in Trade / Salary does not update any of these fields. Moving a player changes the roster assignment separately from contract ownership.

## 4. Player actions

### Create a player

1. Confirm that `players.dbf` and `appearance.dbf` are present and their row counts agree. Select an existing player first if you want a template.
2. Click **New Player**. Choose **From scratch** for independent records or the selected player as a template to inherit ratings and appearance.
3. Replace the default name. Check the player package, destination team, position, number, height, weight, birth date and hand. Verify the destination even if Free Agents is preselected.
4. From scratch, select a **Starting rating** from 0–99. The default 50 seeds individual ratings. Positional calculations can produce a different overall. On supported games, decide whether to enable recommended FSS.
5. Click **Create Player**. Studio assigns a new identity and linked appearance. Check the player in General, Ratings and Appearance, then assign any missing art. Review Contract, Draft / Injury and game-specific values before saving.

A template-based **New Player** resets contract, injury and statistics fields. Check inherited styles, equipment and 08 shot settings. **Duplicate Player** copies much more, including contract and player statistics. Choose the operation that matches the result you want.

### Duplicate or transfer a player by JSON

- **Duplicate in the same roster** — Select the original, choose **Player Actions → Duplicate Player**, review the new ID, name, destination and package, and decide whether to include career history. Click **Duplicate**.
- **Copy to another roster** — Select **Player Actions → Export Player Package** and save the JSON. Open the destination under the same Live edition. Choose **Import Player Package**, check the proposed ID and destination, then click **Import**. Imports append a player. Check the destination first to avoid an unintended duplicate.
- **After either operation** — Confirm the appearance link, number, team, lineup, contract and any history rows. A shared package can make two players display the same portrait. Install separate artwork if needed.

Studio reserves occupied identities, including physical deleted records. Same-game player JSON carries DBF data. Asset files and speech audio stay separate. Use the converter for supported NBA 2K14 sources.

### Remove and restore

**Player Actions → Remove Player** marks supported linked rows as removed and frees a slot. Read the confirmation for the affected records. This is a logical removal and does not delete external art.

To restore, choose **Restore Removed Player**, select the identity and destination, then preview the changes. The optional linked-history checkbox may reactivate older rows with the same ID. Review them before **Apply to roster**. Physical DBF deletion markers are outside this workflow.

## 5. Roster Manager

Select the team you want to edit. The court shows starters, the team list shows slots, and the other-team pool lets you search for incoming players.

| Stored slot | Role |
|---|---|
| 0 / 1 / 2 / 3 / 4 | Center / power forward / small forward / shooting guard / point guard |
| 5–11 | Bench 1–7 |
| 12–14 | IR 1–3 |

**Start a bench player.** Select the player, choose the position and click **Assign / Swap**, or click the corresponding court card. An occupied slot swaps the two teammates. **Up** and **Down** move through adjacent slots. Check the displaced starter. The lineup slot changes independently of the player’s primary position.

**Add a player from another team.** Select the receiving team, search the other-team pool and click **Add selected player to this team**. Alternatively, drag the player to a slot. A displaced teammate needs a free slot. To send someone out, select the player on the team list, choose a destination and click **Move to team**.

**Exchange players between full teams.** On your working copy, move the first player to a temporary pool such as Free Agents. Move the second into the newly available spot, then move the first to the second team. Check both starting fives, bench slots and contract teams before saving. This is a manual roster edit. Studio does not negotiate a trade.

Ordered teams have 15 slots. Special pools can operate without court ordering. In 08, Team adidas and FIBA teams also have ordered slots in Studio. Check the game’s actual competition limits before expanding a selection. Resolve duplicate or invalid slots before swapping.

## 6. Player tools by game

### Freestyle Superstar (FSS)

| Game | Where to look | How to use it |
|---|---|---|
| 2005 | No FSS page | Use Ratings and Player Tools for the available calculations. |
| 06 | **Freestyle Superstar** | Check **Enable FSS**, then select eligible offense and defense options. Review the eligibility and score table. |
| 07 | **Freestyle Superstar** | Check **Enable selection**. Choose one eligible Superstar ability on each side, or None. |
| 08 | **FSS Fields** | Review the retained scores, status, animation fields and guided selection. Gameplay effects can differ from 07. |

**Enable Recommended FSS** under Player Tools recalculates eligibility and chooses recommended abilities. Use it deliberately if the player previously had FSS disabled. For 07/08, enabling selection on the ability page uses the stored scores. Clearing the selection keeps eligibility and animation choices.

In 07/08, `VALIDSSTAR` identifies Superstar eligibility. A positive ability score without the corresponding eligibility bit indicates a Star. Star abilities remain automatic. `SUPERSTAR` stores active selections. If an ability is unavailable, check its eligibility and input ratings before changing raw values. Some 08 defensive scores can change when recalculated because the edit rules differ from the stored roster values.

### Dunk and layup packages in 07 and 08

1. Set **Game Folder**, especially if you use custom AI package files. Check the player’s height, weight, dunk rating and FSS eligibility.
2. Open **Players → Player Tools → Choose Dunk Packages**. Inspect Regular, High Flyer and Power. Review the listed moves and any eligibility restrictions.
3. Select an eligible package, or use **Repair invalid selections**. Repair can choose a random eligible ID and uses 0 if none qualifies. Review the result before **Apply to roster**.
4. Check **Changes**. Recalculation keeps valid existing selections. Do not assume a second repair will pick the same replacement.

The regular field is `DUNKPACK`. High Flyer and Power use `SS_HF_ANI` and `SS_PW_ANI`. See [Dunk packages](docs/features/DUNK_PACKAGES.md) for the selection rules.

### Hot Spots / Moves in 08

Open **Players → Hot Spots / Moves**. The 14 numeric values `HOTSPOT_0` through `HOTSPOT_13` are independent of the go-to zone checkboxes.

- **GOTOMOVE** and **SIGSHT1** are IDs. Enter an ID or use **Copy ID from roster** to choose a player who uses it. Only the selected ID is copied.
- **GTMHOTSPOT** holds the zone selections in one number. Checking zone 0 adds 1 if it was clear. For example, 15360 selects zones 10–13. Adding zone 0 produces 15361. The individual hot spot ratings stay unchanged.
- Keep blanks distinct from zero. The numbered zones are stored indices. Do not infer a specific court location or animation name from the number alone.

## 7. Teams, coaches and jerseys

### Edit a team

Select **Teams** and choose an existing team. Start in **General**. Use **Ratings**, **Playbook**, **Venue / Flags**, **GUI** and **All Fields** for the remaining groups. Review city, team name, conference, division, venue and rivalry settings together.

**TEAMNUM** identifies the team in roster relationships. **TEAMCODE** classifies it. **TEAMABR2** and **TEAMABR4** are art lookup codes. If you only want a new display name, leave the numeric identity and art codes alone. If you change an art code, check every logo and jersey preview. Renaming a field does not rename the files. The editor works with existing teams and has no team-creation wizard.

### Edit or add a coach

Use **Coaches → General**, **Appearance** and **All Fields**. Check the assigned team and the coach's package. For a new record, choose **Edit → New Coach** and start from zero or use a selected coach as a template. **Edit → Duplicate Coach** starts from the selected record. Review the team, name, appearance and fresh COACHID, then **Preview changes → Apply to roster**. Check any team-side coaching references separately.

### Add a uniform

1. On **Jerseys**, filter by team and search for a uniform with a similar structure. Select the row.
2. Choose **Edit → Add Jersey**. Check **Structural template**, **Destination team** and **Shape / asset name**. The last value is `SHPNAME`.
3. Click **Preview changes** and verify the new ID and team. Choose **Apply to roster**.
4. Edit jersey type, neck, name layout, colors and default shoe as needed. Double-click or press F2 in supported RGB cells to open the color control.
5. Check the preview and supply the matching artwork. Adding the DBF row does not generate BIG, FSH or VIV graphics. Use **Bulk Tools → Unlock jerseys** if the relevant uniforms should be available.

| Field | Common stored values |
|---|---|
| `JERSEYTYPE` | 0 home, 1 away, 2 alternate, 3–5 classic home/away/alternate, 6 practice away, 7 practice home, 8 Europe Live in 07 |
| `NAMETYPE` | 0 arched, 1 horizontal above the number |
| `NECKTYPE` | 0 round, 1 V, 2 T, 3 wide V, 4 V with triangle detail, 5 wide round in 07/08 |

Frontend art uses TEAMABR2 and SHPNAME. Uniform lookup uses TEAMABR4 and SHPNAME. The preview can use the number of the highest-rated active player on the team. A different preview number does not change that player’s DBF record.

## 8. Bulk Tools and DBF Tables

### Example — add two points to one team's free throws

**Check the scope first.** The dialog starts with **All active records** and all available rating fields selected.

1. Open **Bulk Tools → Adjust ratings**.
2. Set **Scope** to **Selected team** and select the intended team. For a trial run, choose **Selected player** instead.
3. Click only **FTPBASE** in the field list. Verify that no other field remains highlighted. Set **Adjustment** to 2.
4. Leave recalculation off to change only the selected rating. Turn it on if you also want applicable overall and derived updates.
5. Click **Preview changes**. Read the record count and the **Table**, **Row**, **Field**, **Before** and **After** columns. A 98 becomes 99 because adjustments stay within 0–99.
6. If the preview includes other teams or fields, correct the settings and preview again. Click **Apply to roster** only after checking the result. Inspect **Changes**, validate and save.

Removed records are excluded. **Clamp ratings to 0–99** corrects out-of-range values for the selected fields. **Overall only** limits the calculation to overall. **Derived fields only** updates related values without the overall calculation. **Overall + derived** preserves an FSS opt-out. **Assign recommended FSS** can activate abilities. **Disable FSS** clears active selections and retains eligibility. Jersey unlocking applies to a team or all active jerseys.

### Edit a raw DBF field

Use **DBF Tables** when the guided page does not expose a field. Select the table, filter the rows and verify the record by its ID. Double-click an editable cell, enter a value, finish the edit and inspect **Changes**.

Raw edits can bypass guided calculations and relationship checks. Editing `PLAYERID` alone can separate a player from appearance and career rows. Editing `TEAM` alone can create a duplicate slot. Prefer the player tools and Roster Manager for those tasks. Leave unknown values, special IDs and unsupported field types intact unless you have verified their meaning.

## 9. Trade and salary

Select a player on **Players**, then open **Trade / Salary**. The **Player** view shows calculations. The **Tuning files** view lets you inspect supported data. Both are read-only.

1. Choose **Load tuning folder**. Select the game installation root for 2005/06 or its `tuning` subfolder for 07/08. Use files from the same edition as the roster.
2. Alternatively, load **cashdata.bin** for salary and contract data, or **tradeval.bin** for 06–08 trade values. Studio uses separate 2005 trade logic.
3. Check the **Valuation date**. Review salary limits, trade values and expected terms for the selected player. Missing inputs can leave sections unavailable.
4. With cash data loaded, click **Generate contract sample** to see a possible outcome. Repeating a draw can produce a different result. To change the saved contract, return to **Players → Contract**.

A preferred length of zero can indicate that expectations have not been generated. In 2005, inspect MIN_TARGET. The later games use CASHRESIGN. See [contract calculations](docs/features/CONTRACT_EXPECTATIONS.md) and [re-sign rules](docs/features/CASHRESIGN.md).

### Optional Live 06 rookie work ethic repair

**This changes a game file immediately.** Use it only for Live 06 if you want future rookie generation to use the later work ethic thresholds. Existing players keep their values.

Close the game, choose **Tools → Fix Live 06 WORKETHC** and select `offseasn.bin`. Check the path and before/after thresholds. Confirm only for the intended installation. Studio checks the original pattern and verifies a new backup beside the file. Keep the reported backup path. Restart the game to load the change. To undo it, close the game and restore that verified backup as `offseasn.bin`.

## 10. Assets and logos

### Inspect an asset or replace a portrait

Set **Game Folder** to the correct installation. On **Players → General**, check the player package and portrait. The expected frontend name is `plyrprts~<PLAYERPKG>.big`. Team logos are in **Teams → GUI**. The **Assets** page also provides **Open BIG / FSH**, **Browse VIV / BIG** and **Extract Archive**. Extract to a fresh folder so existing files do not conflict.

| Preview's **Asset** menu | Result |
|---|---|
| **Reload** | Read the asset again after an external change. |
| **Export Asset** | Save a copy of the underlying file for inspection or restoration. |
| **Export PNG** | Save the composed preview. It may have different dimensions from the source texture. |
| **Import / Replace** | Install a compatible asset, updating an active loose override or creating one. |
| **Create Loose Override** | Place an editable copy outside the archive. |

Export the original asset first. Confirm the package and game folder before importing. A portrait PNG alone cannot replace a packaged BIG. If two players share a PLAYERPKG, a replacement may affect both.

### Build a team logo

1. Choose the game on the toolbar. Open **Tools → Create Team Logo** with a manual code, or select **Teams → GUI → Create Team Logo** to start with the team’s code.
2. Use **Export Photoshop Templates** or open the matching PSD in `PhotoshopTemplates`. Use the game-specific filename displayed by the creator. For 07/08 use the final filenames without EBO suffixes.
3. Place artwork inside the masked group where supplied. Keep the mask enabled, leave reference artwork hidden and export one transparent PNG at the full canvas dimensions. Do not trim, resize or flip it.
4. Choose the type and team. Enter the two-character **TEAMABR2** code if needed. The 2005 transition texture uses four-character **TEAMABR4**. Choose the PNG and click **Build Preview**.
5. Check placement, transparency, destination and any override warning. If the file changes on disk, rebuild the preview. Select the correct game folder before building the final preview.
6. Click **Save to Game / nba**. This writes immediately. Check the reported files and backups, then test the appropriate menu in the game.

| Final 07/08 PSD | Canvas | Detail |
|---|---|---|
| Large | 256×256 | Full canvas |
| Medium | 128×128 | Both games |
| Portrait Large | 256×64 | A single PNG creates the regular and `_p` BIG files. The mask exposes 139×62. |
| Road Trip | 128×128 | Include the map pin and line in your art if wanted. |
| Schedule | 64×64 | Uses the schedule package. |
| Score | 256×32 | Menu logo with a 135×19 mask and right-edge fade in both games. |
| Jersey Selection (Jsel) | 256×256 | 08 only among these two games. The gray mask supplies translucency. |
| Wordmark | 128×64 | Both games |

For Score and Jsel, leave artwork opacity at 100% unless you want extra transparency. Studio preserves the PNG alpha. The final PSDs standardize placement across teams, including teams whose original textures differed. For code `bo`, Portrait Large writes `logos~port_lrg~bo.big` and `logos~port_lrg~bo_p.big`. If the second write fails, Studio attempts to restore the first. See [all editions and dimensions](docs/features/LOGO_CREATOR.md).

### Undo or diagnose an asset install

Loose files in `sgsm` can hide a replacement in `nba`. Studio also checks `faces` and archives. Check the exact filename in each location before changing anything. Prefer moving a conflicting loose file to a safe folder outside the game while testing.

To undo an overwrite, close the game and restore the file from `StudioAssetBackups/<timestamp>` to the corresponding location. For a newly created override with no earlier file, move it out of the game folder to expose the original archive entry. For paired portraits restore both filenames. Reload the preview. A roster backup does not restore installed art.

## 11. NBA 2K14 conversion

The converter exports to **NBA Live 2005 or 06**. For 07/08, the converter command is disabled. You do not need an open roster.

1. Select the destination Live game, then **Other Tools → NBA 2K14 Roster Converter**.
2. Select a native NBA 2K14 `.ROS` file or a RED MC folder with `Players.csv` and `Teams.csv`. Enter the season **ending** year, such as **2003** for 2002–03. Select an existing output folder.
3. Click **Review teams**. Assign each active team to its destination. Check older mappings against the selected game before reuse. Use **Save mapping** and **Load mapping** for repeat conversions.
4. Click **Convert roster**. Open the new output folder. Inspect `conversion_summary.txt`, `conversion_players.csv` and `conversion_warnings.csv`.
5. Open **Player report** and search for failed inserts, missing speech and generic faces. Use **Edit selected match** to correct a package or speech assignment. Saving a match writes the output directly. In 2005, speech uses PLAYERID, so Studio updates APPEARID too. In 06, SPEECHID is separate. The player report updates after manual matching. The original summary and warning files stay unchanged.
6. Choose **Open in Studio** to inspect the generated pair. For an in-game test, copy a compatible complete save of the same year into a new slot and replace only `players.dbf` and `appearance.dbf` in that copy. Validate it with the other tables present. Check teams, slots, faces, speech and linked history.

The converter does not create the other save files, artwork or speech audio. See [Ratings conversion](nba_live_studio/converter/RATINGS.md) for details on how player ratings are calculated.

## 12. Validation and troubleshooting

Run **Validate** before and after a group of edits. **Summary** groups repeated issues. **All rows** shows individual findings. Compare the two runs, investigate new findings first and retain your original copy. Validation checks relationships it understands. A clean report alone cannot guarantee an in-game load.

| Symptom | What to check |
|---|---|
| Studio closes on startup | Launch `python -m nba_live_studio` from the project folder to read the error. Use the same interpreter for installation and launch. |
| No roster found | Extract the archive and select the folder containing `players.dbf`. A game installation or a single DBF is the wrong selection. |
| A tab or field is absent | Confirm the edition and required tables. Appearance needs a matching APPEARID. A partial roster can lack related tables. |
| A team or player seems missing | Clear both filters. In 08, **Missing team record** identifies team references with no matching team row. These cannot serve as valid transfer destinations. |
| A name or value will not save | Check the DBF field width, numeric range and supported Latin-1 characters. Try a shorter name or plain punctuation. |
| A transfer fails | Check that the destination is valid, has space and has no duplicate or invalid slots. |
| A player has the wrong face or portrait | Check PLAYERID against APPEARID, then PLAYERPKG, FACEID, installed art and loose overrides. |
| A bulk operation shows too many changes | Cancel or narrow the scope and fields. Check whether recalculation is enabled. Preview again. |
| A preview is blank | Confirm Game Folder, codes and filenames. Check for an override, transparent PNG or unsupported package. Some game effects are dynamic. |
| A logo looks too faint or cropped | Use the correct full-size PSD. Put artwork inside the mask and check whether layer opacity also reduces the fade. |
| Save fails or a file is locked | Keep Studio open. Close other programs using the files, check write access and try Save As into a fresh writable folder. |
| A save opens in Studio but fails in-game | Verify game edition, companion files, player/appearance order, team links and starter slots. Return to a known-good copy and reapply small groups of edits. |

### Before loading your edited save

- Confirm the active game and working folder. Save, reopen and check a few changed records.
- Review new validation findings and confirm player/appearance links, team assignments, starters and contract ownership.
- Test new graphics in the relevant menus. Keep the original roster, asset backups and tuning backups until the game loads and the changes behave as expected.
