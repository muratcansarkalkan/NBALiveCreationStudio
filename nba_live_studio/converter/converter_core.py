from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import csv
import json

import pandas as pd

from . import appearance as appearance_map
from . import generaldata, ratings, ros_reader
from .dbf_utils import DBFTable, clone_with_records


@dataclass
class ConversionConfig:
    project_dir: Path
    source_folder: Path
    season: int
    target_game: str  # "2005" or "2006"
    output_dir: Path
    team_overrides: dict[int, int | None] = field(default_factory=dict)
    source_mode: str = "redmc"  # "redmc" or "ros"

    def __post_init__(self):
        if self.target_game not in ("2005","2006"):
            raise ValueError("NBA 2K14 conversion supports NBA Live 2005 and 06 only.")

    @property
    def is2005(self) -> bool:
        return str(self.target_game) == "2005"

    @property
    def game_text(self) -> str:
        return "NBA LIVE 2005" if self.is2005 else "NBA LIVE 06"


@dataclass
class PlayerDiagnostic:
    source_player_id: int
    name: str
    source_team: int | None
    target_team: int | None = None
    target_playerid: int | None = None
    insert_status: str = "pending"
    insert_reason: str = ""
    identity_status: str = ""
    playerpkg_status: str = ""
    playerpkg: str = ""
    speech_status: str = ""
    speechid: str = ""
    team_status: str = ""
    notes: str = ""
    player_record: tuple[Any, ...] | None = None
    appearance_record: tuple[Any, ...] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_player_id": self.source_player_id,
            "name": self.name,
            "source_team": "" if self.source_team is None else self.source_team,
            "target_team": "" if self.target_team is None else self.target_team,
            "target_playerid": "" if self.target_playerid is None else self.target_playerid,
            "insert_status": self.insert_status,
            "insert_reason": self.insert_reason,
            "identity_status": self.identity_status,
            "playerpkg_status": self.playerpkg_status,
            "playerpkg": self.playerpkg,
            "speech_status": self.speech_status,
            "speechid": self.speechid,
            "team_status": self.team_status,
            "notes": self.notes,
        }


@dataclass
class ConversionResult:
    config: ConversionConfig
    players_path: Path
    appearance_path: Path
    diagnostics: list[PlayerDiagnostic]
    warnings: list[str]
    source_players: pd.DataFrame
    source_teams: pd.DataFrame

    def diagnostic_for_playerid(self, playerid: int) -> PlayerDiagnostic | None:
        for d in self.diagnostics:
            if d.target_playerid == playerid:
                return d
        return None


def read_redmc_source(folder: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    folder = Path(folder)
    players_path = folder / "Players.csv"
    teams_path = folder / "Teams.csv"
    if not players_path.exists() or not teams_path.exists():
        raise FileNotFoundError("Source folder must contain Players.csv and Teams.csv")
    def read_table(path):
        with path.open("rb") as stream:
            encoding = "utf-16" if stream.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
        with path.open(encoding=encoding) as stream:
            header = stream.readline()
        separator = max((",", "\t", ";"), key=header.count)
        table = pd.read_csv(path, encoding=encoding, sep=separator)
        if "ID" not in table.columns:
            raise ValueError(f"{path.name} has no ID column")
        return table
    players = read_table(players_path)
    teams = read_table(teams_path)
    return players, teams


def read_native_ros_source(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Decode the native NBA 2K14 ROS directly into the converter's source model."""
    data = Path(path).read_bytes()
    ros_reader.find_string_pool_base(data)
    players = pd.DataFrame([ros_reader.decode_player(data, i) for i in range(ros_reader.PLAYER_COUNT)])
    teams = pd.DataFrame(ros_reader.decode_teams(data))

    # Fields used by the legacy converter but not needed from native 2K data yet.
    # A blank nickname preserves valid conversion while avoiding fabricated text.
    if "NickName" not in players.columns:
        players["NickName"] = ""
    return players, teams


def read_source(config: ConversionConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    if str(config.source_mode).lower() == "ros":
        return read_native_ros_source(config.source_folder)
    return read_redmc_source(config.source_folder)


def _truthy(value: Any) -> bool:
    if pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "y")
    return bool(value)


def _safe_int(value: Any, default: int = 0) -> int:
    if pd.isna(value):
        return default
    return int(float(value))


def _safe_str(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value)


def _nickname_id(nickname_table: pd.DataFrame, nickname: Any) -> int:
    if nickname is None or pd.isna(nickname):
        return -1
    text = str(nickname).strip()[:25]
    if not text:
        return -1
    matches = nickname_table.loc[nickname_table["NICKNAME"] == text, "ID"]
    if not matches.empty:
        return int(matches.iloc[0])
    # Keep the conversion deterministic and avoid mutating the repository during review.
    next_id = int(nickname_table["ID"].max()) + 1 if not nickname_table.empty else 300
    nickname_table.loc[len(nickname_table)] = {"ID": next_id, "NICKNAME": text}
    return next_id


def _match_compare(compare: pd.DataFrame, last: str, first: str, dob: int) -> pd.DataFrame | None:
    """Match an existing Live identity, including mononym players such as Nene."""
    use_mask = compare["USE"] == True  # noqa:E712

    # Normal first-name + surname match.
    if first.strip():
        result = compare.loc[
            (compare["NAME"].fillna("").astype(str).str.strip() == last.strip())
            & (compare["FNAME"].fillna("").astype(str).str.strip() == first.strip())
            & use_mask
        ]
    else:
        # Some players use a mononym: the source First_Name is blank and the
        # full display name is stored in Last_Name/NAME. In that case, match
        # NAME only, then use DOB to disambiguate if necessary.
        result = compare.loc[
            (compare["NAME"].fillna("").astype(str).str.strip() == last.strip())
            & use_mask
        ]

    # Some source rosters store East-Asian names in display order while the
    # compare table stores the Live database fields in the opposite order.
    # If the normal exact match fails, try one exact swapped-name match.
    if result.empty and first.strip() and last.strip():
        result = compare.loc[
            (compare["NAME"].fillna("").astype(str).str.strip() == first.strip())
            & (compare["FNAME"].fillna("").astype(str).str.strip() == last.strip())
            & use_mask
        ]

    if result.empty:
        return None
    if len(result) == 1:
        return result

    by_dob = result.loc[result["BIRTHDATE"] == float(dob)]
    if len(by_dob) == 1:
        return by_dob
    return None


def _team_mapping_table(project_dir: Path) -> pd.DataFrame:
    return pd.read_csv(project_dir / "teamIDmatch.csv")


def _map_team(team_ids: pd.DataFrame, source_id: int, overrides: dict[int, int | None]) -> int | None:
    if source_id in overrides:
        value = overrides[source_id]
        return None if value is None else int(value)
    row = team_ids.loc[team_ids["2KID"] == source_id, "EAID"]
    if row.empty:
        return None
    return int(row.iloc[0])


def source_active_team_ids(source_teams: pd.DataFrame, project_dir: str | Path | None = None, season: int | None = None) -> list[int]:
    """Determine teams that make up the playable NBA roster from source data.

    NBA 2K14/UBR marks real roster teams with TType 0, plus the two All-Star
    teams with TType 3. Placeholder TType-3 rows have PlNum 0 and are excluded.
    The rule exactly reproduces the supplied 1984-85 and 2002-03 season scopes.
    """
    needed = {"ID", "TType", "IsSpecial", "PlNum"}
    if needed.issubset(source_teams.columns):
        mask = (
            source_teams["TType"].astype(int).isin([0, 3])
            & (source_teams["IsSpecial"].astype(int) == 0)
            & (source_teams["PlNum"].astype(int) > 0)
        )
        return source_teams.loc[mask, "ID"].astype(int).tolist()

    # Compatibility fallback for older exports that lack the native team flags.
    if project_dir is not None and season is not None:
        table = _team_mapping_table(Path(project_dir))
        season_col = f"IS{int(season) % 100:02d}"
        if season_col in table.columns:
            return table.loc[table[season_col].astype(str) != "FALSE", "2KID"].astype(int).tolist()
    return source_teams["ID"].astype(int).tolist()


def _normalize_team_text(value: Any) -> str:
    text = _safe_str(value).casefold()
    return "".join(ch for ch in text if ch.isalnum())


def load_live_team_catalog(project_dir: str | Path, target_game: str) -> list[dict[str, Any]]:
    project_dir = Path(project_dir)
    folder = "2005save" if str(target_game) == "2005" else "2006save"
    table = DBFTable(project_dir / folder / "teams.dbf")
    rows: list[dict[str, Any]] = []
    for rec in table.records():
        if rec.get("TEAMNUM") is None:
            continue
        rows.append({
            "TEAMNUM": int(rec["TEAMNUM"]),
            "CITYNAME": _safe_str(rec.get("CITYNAME", "")),
            "TEAMNAME": _safe_str(rec.get("TEAMNAME", "")),
            "ABBREV": _safe_str(rec.get("ABBREV", "")),
        })
    return rows


def _auto_match_one_team(source: dict[str, Any], live_rows: list[dict[str, Any]]) -> tuple[int | None, str]:
    sabbr = _normalize_team_text(source.get("Abbr", ""))
    scity = _normalize_team_text(source.get("City", ""))
    sname = _normalize_team_text(source.get("Name", ""))

    def unique(rows, method):
        if len(rows) == 1:
            return int(rows[0]["TEAMNUM"]), method
        if len(rows) > 1:
            return None, "AMBIGUOUS_" + method
        return None, ""

    if sabbr:
        value, method = unique(
            [r for r in live_rows if _normalize_team_text(r["ABBREV"]) == sabbr],
            "ABBR"
        )
        if value is not None or method:
            return value, method

    if scity and sname:
        value, method = unique(
            [r for r in live_rows
             if _normalize_team_text(r["CITYNAME"]) == scity
             and _normalize_team_text(r["TEAMNAME"]) == sname],
            "CITY_NAME"
        )
        if value is not None or method:
            return value, method

    if sname:
        value, method = unique(
            [r for r in live_rows if _normalize_team_text(r["TEAMNAME"]) == sname],
            "NAME"
        )
        if value is not None or method:
            return value, method

    if scity:
        value, method = unique(
            [r for r in live_rows if _normalize_team_text(r["CITYNAME"]) == scity],
            "CITY"
        )
        if value is not None or method:
            return value, method

    return None, "UNMATCHED"


def build_default_team_mapping(
    project_dir: str | Path,
    source_teams: pd.DataFrame,
    season: int,
    target_game: str = "2006",
) -> list[dict[str, Any]]:
    project_dir = Path(project_dir)
    live_rows = load_live_team_catalog(project_dir, target_game)

    active_ids = set(source_active_team_ids(source_teams, project_dir, season))

    rows: list[dict[str, Any]] = []
    for _, team in source_teams.iterrows():
        source_id = int(team["ID"])
        source = {
            "Abbr": _safe_str(team.get("Abbr", "")),
            "City": _safe_str(team.get("City", "")),
            "Name": _safe_str(team.get("Name", "")),
        }
        target, method = _auto_match_one_team(source, live_rows)
        rows.append({
            "2KID": source_id,
            "City": source["City"],
            "Name": source["Name"],
            "Abbr": source["Abbr"],
            "Active": source_id in active_ids if active_ids else True,
            "EAID": "" if target is None else target,
            "MatchMethod": method,
        })
    return rows


def _draft_data(record, team_ids: pd.DataFrame, draftteam: int) -> list[Any]:
    # Preserve the original converter behavior but avoid crashing the whole conversion
    # if a historical mapping is absent.
    try:
        return generaldata.draftdata(record, team_ids, draftteam)
    except Exception:
        draftyear = _safe_int(record[1].get("DraftYear"), -1)
        return [-1, -1, -1, draftyear, "--"]



def _reserved_player_ids(config: ConversionConfig, compare: pd.DataFrame) -> set[int]:
    """IDs that the allocator must never use for a newly assigned PLAYERID."""
    reserved: set[int] = set()

    # Preserve every known reusable Live identity ID so allocating a duplicate
    # cannot steal an ID needed by a later player.
    if "PLAYERID" in compare.columns:
        for value in compare["PLAYERID"]:
            try:
                if not pd.isna(value):
                    reserved.add(int(float(value)))
            except Exception:
                pass

    # Teams 32..49 are copied from the destination template unchanged.
    save_dir = config.project_dir / ("2005save" if config.is2005 else "2006save")
    template_players = save_dir / "players.dbf"
    if template_players.exists():
        table = DBFTable(template_players)
        for i in range(table.record_count):
            if table.deleted(i):
                continue
            team = table.value(i, "TEAM")
            pid = table.value(i, "PLAYERID")
            if team is not None and pid is not None and 31 < int(team) < 50:
                reserved.add(int(pid))

    return reserved


def _next_free_player_id(used: set[int], reserved: set[int], start: int = 3000) -> int:
    candidate = int(start)
    while candidate in used or candidate in reserved:
        candidate += 1
    return candidate


def _validate_player_appearance_identity(players_path: Path, appearance_path: Path) -> None:
    """Require a one-to-one PLAYERID <-> APPEARID relationship."""
    players = DBFTable(players_path)
    appearances = DBFTable(appearance_path)

    player_ids = [
        int(players.value(i, "PLAYERID"))
        for i in range(players.record_count)
        if not players.deleted(i)
    ]
    appear_ids = [
        int(appearances.value(i, "APPEARID"))
        for i in range(appearances.record_count)
        if not appearances.deleted(i)
    ]

    if len(player_ids) != len(appear_ids):
        raise ValueError(
            f"players.dbf has {len(player_ids)} records but appearance.dbf has "
            f"{len(appear_ids)} records"
        )
    if len(player_ids) != len(set(player_ids)):
        raise ValueError("players.dbf contains duplicate PLAYERID values")
    if len(appear_ids) != len(set(appear_ids)):
        raise ValueError("appearance.dbf contains duplicate APPEARID values")
    if set(player_ids) != set(appear_ids):
        missing_appearance = sorted(set(player_ids) - set(appear_ids))
        missing_player = sorted(set(appear_ids) - set(player_ids))
        raise ValueError(
            "PLAYERID/APPEARID sets differ"
            f"; missing appearance for {missing_appearance[:10]}"
            f"; missing player for {missing_player[:10]}"
        )



def _speech_candidates_for_name(compare: pd.DataFrame, last: str, first: str) -> list[int]:
    """Return distinct named-speech IDs for one player name.

    A second compare identity for the same player name can represent an
    alternate speech identity. Only rows marked SPEECH05 are considered
    confirmed speech assets. Exact swapped first/last storage is also accepted
    for cases such as Yao Ming.
    """
    last_n = last.strip().casefold()
    first_n = first.strip().casefold()
    names = compare["NAME"].fillna("").astype(str).str.strip().str.casefold()
    firsts = compare["FNAME"].fillna("").astype(str).str.strip().str.casefold()

    direct = (names == last_n) & (firsts == first_n)
    swapped = (names == first_n) & (firsts == last_n) if first_n and last_n else False
    rows = compare.loc[(direct | swapped)]

    out: list[int] = []
    for _, row in rows.iterrows():
        if not _truthy(row.get("SPEECH05")):
            continue
        try:
            pid = int(float(row["PLAYERID"]))
        except Exception:
            continue
        if pid not in out:
            out.append(pid)
    return out



def _build_player_records(config: ConversionConfig) -> tuple[list[PlayerDiagnostic], list[tuple], list[tuple], pd.DataFrame, pd.DataFrame, list[str]]:
    project = config.project_dir
    players_2k, teams_2k = read_source(config)
    team_ids = _team_mapping_table(project)
    nickname_table = pd.read_csv(project / "nicknames_v01.csv", dtype={"ID": int, "NICKNAME": str})
    compare = pd.read_csv(project / "compare_v02.csv")
    colleges = pd.read_csv(project / "colleges_v01.csv")
    generic_faces = pd.read_csv(project / ("genericfaces05_v01.csv" if config.is2005 else "genericfaces06_v01.csv"))

    season = int(config.season)
    yeardiff = 2013 - season
    game = 9 if config.is2005 else 8
    active_team_ids = source_active_team_ids(teams_2k, project, season)
    players_fa = players_2k[players_2k["IsFA"] == 1]
    players_withteam = players_2k[players_2k["TeamID1"].isin(active_team_ids)]
    players_nba = pd.concat([players_withteam, players_fa]).drop_duplicates(subset=["ID"], keep="first")

    # Build roster-specific rating anchors once. This maps each source roster's
    # own attribute distribution into a plausible NBA Live-native distribution.
    ratings.prepare_calibration(players_nba)

    diagnostics: list[PlayerDiagnostic] = []
    players_live: list[tuple] = []
    appearance_live: list[tuple] = []
    warnings: list[str] = []

    # PLAYERID/APPEARID are row identities and must be unique. SPEECHID is a
    # separate audio identity and is intentionally allowed to repeat.
    reserved_player_ids = _reserved_player_ids(config, compare)
    used_player_ids: set[int] = set()
    next_spare_id = 3000
    used_speech_ids_by_name: dict[tuple[str, str], set[int]] = {}

    regular_source_team_ids: set[int] = set()
    if {"ID", "TType", "IsSpecial"}.issubset(teams_2k.columns):
        regular_source_team_ids = set(
            teams_2k.loc[
                (teams_2k["TType"].astype(int) == 0)
                & (teams_2k["IsSpecial"].astype(int) == 0),
                "ID",
            ].astype(int).tolist()
        )

    for record in players_nba.iterrows():
        pl = record[1]
        name = _safe_str(pl.get("Last_Name"))
        fname = _safe_str(pl.get("First_Name"))
        full_name = f"{fname} {name}".strip()
        source_id = _safe_int(pl.get("ID"), -1)
        source_team = _safe_int(pl.get("TeamID1"), -1)
        diag = PlayerDiagnostic(source_id, full_name, source_team)
        diagnostics.append(diag)

        if "*" in name:
            diag.insert_status = "skipped"
            diag.insert_reason = "Last name contains '*' (legacy converter skip rule)"
            continue

        try:
            playerlive: list[Any] = [False, name[:13], fname[:12], _nickname_id(nickname_table, pl.get("NickName"))]
            appearlive: list[Any] = [False]

            birthdate = ((_safe_int(pl["BirthYear"]) - game) * 10000) + (_safe_int(pl["BirthMonth"]) * 100) + _safe_int(pl["BirthDay"])
            actual_birthdate = birthdate - ((yeardiff - game) * 10000)
            comparedata = _match_compare(compare, name, fname, actual_birthdate)

            preferred_player_id = None
            if comparedata is not None:
                preferred_player_id = int(comparedata["PLAYERID"].iloc[0])
                diag.identity_status = "matched"
            else:
                diag.identity_status = "new"

            # Keep the canonical Live PLAYERID on the player's regular NBA
            # team row. All-Star/special duplicate rows get a fresh row ID even
            # if they appear earlier in Players.csv.
            canonical_owner = True
            if (
                preferred_player_id is not None
                and regular_source_team_ids
                and source_team not in regular_source_team_ids
            ):
                regular_copy = players_nba[
                    (players_nba["First_Name"].fillna("") == fname)
                    & (players_nba["Last_Name"].fillna("") == name)
                    & (players_nba["TeamID1"].astype(int).isin(regular_source_team_ids))
                ]
                if not regular_copy.empty:
                    canonical_owner = False

            if (
                preferred_player_id is not None
                and canonical_owner
                and preferred_player_id not in used_player_ids
            ):
                player_id = preferred_player_id
            else:
                player_id = _next_free_player_id(
                    used_player_ids, reserved_player_ids, next_spare_id
                )
                next_spare_id = player_id + 1
                if preferred_player_id is not None:
                    reason = "special-team duplicate" if not canonical_owner else "duplicate preferred ID"
                    diag.notes = (
                        f"{reason}: kept shared identity {preferred_player_id}; "
                        f"assigned unique PLAYERID {player_id}."
                    )

            used_player_ids.add(player_id)
            diag.target_playerid = player_id
            playerlive.append(player_id)
            appearlive += [player_id, -1]

            height = round(float(pl["Height"]) / 2.54)
            weight = round(float(pl["Weight"]))
            skintone = appearance_map.set_skintone(_safe_int(pl["SkinTone"]))
            eyewear = 0
            isgenerated = True

            matched_pkg = ""
            pkg_match = False
            if comparedata is not None:
                c = comparedata.iloc[0]
                if not pd.isna(c.get("SKINTONE")) and float(c.get("SKINTONE")) >= 0.0 and _safe_str(c.get("ID7")):
                    skintone = int(c["SKINTONE"])
                    matched_pkg = _safe_str(c["ID7"])
                    eyewear = _safe_int(c.get("EYEWEAR"), 0)
                    isgenerated = False
                    pkg_match = True

            if pkg_match:
                id7 = matched_pkg
                diag.playerpkg_status = "matched"
            else:
                id7 = str(appearance_map.select_random_pkg(generic_faces, skintone))
                diag.playerpkg_status = "fallback_generic"
                pkg_note = "No existing PLAYERPKG match; generic face package assigned."
                diag.notes = f"{diag.notes} {pkg_note}".strip()
            diag.playerpkg = id7

            number = _safe_int(pl["Number"])
            live_number = -1 if number == 100 else number

            # SPEECHID is an audio identity, not a row identity. If compare
            # contains a second confirmed speech identity for the same player
            # name, use that for a duplicate roster row before reusing the
            # first SPEECHID.
            speech_id = 0
            name_key = (fname.strip().casefold(), name.strip().casefold())
            used_name_speech = used_speech_ids_by_name.setdefault(name_key, set())

            if comparedata is not None:
                speech_candidates = _speech_candidates_for_name(compare, name, fname)
                preferred_speech = int(comparedata["PLAYERID"].iloc[0])

                if preferred_speech in speech_candidates:
                    speech_candidates.remove(preferred_speech)
                speech_candidates.insert(0, preferred_speech)

                chosen_speech = next(
                    (sid for sid in speech_candidates if sid not in used_name_speech),
                    speech_candidates[0] if speech_candidates else preferred_speech,
                )
                used_name_speech.add(chosen_speech)

                speech05 = chosen_speech in _speech_candidates_for_name(compare, name, fname)
                if config.is2005:
                    diag.speech_status = "matched" if speech05 else "missing"
                    diag.speechid = str(chosen_speech) if speech05 else ""
                else:
                    speech_id = chosen_speech
                    diag.speech_status = (
                        "alternate_identity"
                        if chosen_speech != preferred_speech
                        else "matched_identity"
                    )
                    diag.speechid = str(speech_id)
                    if chosen_speech != preferred_speech:
                        diag.notes = (
                            f"{diag.notes} Alternate SPEECHID {chosen_speech} "
                            f"used for duplicate player name."
                        ).strip()
            else:
                # Native Live 06 Create Player behavior: generic jersey-number
                # speech is NUMBER + 9900 when no named speech identity exists.
                if not config.is2005 and 0 <= live_number <= 99:
                    speech_id = live_number + 9900
                    used_name_speech.add(speech_id)
                    diag.speech_status = "generic_number"
                    diag.speechid = str(speech_id)
                else:
                    diag.speech_status = "missing"
                    diag.speechid = ""

            if config.is2005:
                appearlive.append(id7)
            appearlive += [height, weight, skintone]

            playerlive.append(live_number)
            playerlive += generaldata.set_position(_safe_int(pl["Pos"]), _safe_int(pl["SecondPos"]))
            playerlive.append(_safe_int(pl["YearsPro"]) - 1)
            playerlive.append(generaldata.set_college(colleges, _safe_int(pl["CollegeID"]), config.is2005))
            playerlive.append(-_safe_int(pl["Hand"]) + 1)
            playerlive.append(generaldata.set_shoe_brand(_safe_int(pl["GShsBrLck"])))
            playerlive += [0, 0]

            attrs = ratings.calc_attributes(record, config.is2005)
            playerlive += attrs

            if config.is2005:
                superstar = 0
                validsstar = 0
                selected_fss_offense = -1
            else:
                live_position = -_safe_int(pl["Pos"]) + 4
                superstar, validsstar, selected_fss_offense, _selected_fss_defense = (
                    ratings.calc_superstar_06(attrs, live_position)
                )

            facialctrl = max(_safe_int(pl["Personality"]) - 1, 0)
            playerlive += [facialctrl, 0, None, facialctrl]
            playerlive.append(ratings.calc_threeptsty(height, attrs[3]))

            if _safe_int(pl["IsFA"]) == 0:
                team = _map_team(team_ids, source_team, config.team_overrides)
                if team is None:
                    raise ValueError(f"No NBA Live team mapping for 2K team {source_team}")
                origteam = team
                if team in (30, 31):
                    # All-Star duplicate player records should point ORIGTEAM to
                    # the player's real NBA team, not whichever duplicate row
                    # happens to appear first in Players.csv.
                    same_name = players_nba[
                        (players_nba["First_Name"] == fname)
                        & (players_nba["Last_Name"] == name)
                    ]
                    regular_source_ids = set(
                        teams_2k.loc[
                            (teams_2k["TType"].astype(int) == 0)
                            & (teams_2k["IsSpecial"].astype(int) == 0),
                            "ID",
                        ].astype(int).tolist()
                    ) if {"TType", "IsSpecial", "ID"}.issubset(teams_2k.columns) else set()
                    if regular_source_ids:
                        regular_rows = same_name[same_name["TeamID1"].astype(int).isin(regular_source_ids)]
                        if not regular_rows.empty:
                            same_name = regular_rows
                    if not same_name.empty:
                        base_source_team = _safe_int(same_name.iloc[0]["TeamID1"], source_team)
                        mapped = _map_team(team_ids, base_source_team, config.team_overrides)
                        if mapped is not None:
                            origteam = mapped
                try:
                    rosterpos = generaldata.set_roster_position(teams_2k, source_team, source_id)
                except Exception:
                    rosterpos = 0
                    warnings.append(f"{full_name}: roster position could not be resolved; set to 0")
                playerlive += [origteam, team, rosterpos]
                diag.target_team = int(team)
                diag.team_status = "mapped"
            else:
                team = 50
                playerlive += [team, team, 0]
                diag.target_team = 50
                diag.team_status = "free_agent"

            playerlive += [birthdate, 2024]
            playerlive += _draft_data(record, team_ids, _safe_int(pl["DraftedBy"], -1))
            playerlive += [0, 0, 1]
            if config.is2005:
                dunkpack = ratings.calc_dunkpack_06(height, attrs[5], weight)
            else:
                dunkpack = ratings.calc_dunkpack_with_fss_06(
                    attrs, height, weight, selected_fss_offense
                )
            destiny = ratings.calc_destiny((_safe_int(pl["BirthYear"]) - game), config.is2005)
            playerlive += [dunkpack, destiny, 0, None, None]

            if config.is2005:
                playerlive += [True, False, False, isgenerated, False, None, id7]
                playerlive += [False, False, 0, 0, 0, 0, 0]
            else:
                playerlive += [True, False, isgenerated, False, None, id7]
                playerlive += [False, False, 0, 0, 0, 0]

            if _safe_int(pl["IsFA"]) == 0:
                cyears = [_safe_int(pl[f"CYear{i}"]) for i in range(1, 7)]
                playerlive.append(int(cyears[0]) / 10000)
                playerlive.append(0)
                playerlive.append(int(max(cyears[1] - cyears[0], 0)) / 10000)
                playerlive.append(_safe_int(pl["CClrYears"]))
                playerlive.append(sum(1 for x in cyears if x != 0))
                playerlive.append(team)
            else:
                playerlive += [0, 0, 0, 0, 0, team]

            # PREF_LEN, MIN_TARGET, LOWBALLED, ISMINIMUM
            playerlive += [0, 0, 0, False]

            # WEEKLYMVP, MONTHLYMVP, SUPERSTAR follows later after rookie fields.
            if config.is2005:
                playerlive += [0] * 76
            else:
                playerlive += [0, 0]      # WEEKLYMVP, MONTHLYMVP
                playerlive.append(superstar) # SUPERSTAR
                playerlive += [0] * 70     # OFFVALUE..CPEJECT
                playerlive.append(ratings.convert_rating(float(pl["SPOT"]), config.is2005))
                # WORKETHC, BIRDRIGHTS, CASHRESIGN, SPEECHID, SPECMAP,
                # ISEDITED, ISORIGSS, VALIDSSTAR, DFLTTEAM
                playerlive += [2, 0, 0, speech_id, 3, False, False, validsstar, team]

            # Appearance record
            appearlive += [appearance_map.set_bodytype(_safe_int(pl["Bodytype"])), _safe_int(pl["Muscles"]), 0, 0]
            appearlive += [appearance_map.set_eyecolor(_safe_int(pl["EyeColor"])), eyewear, _safe_int(pl["GHeadband"])]
            appearlive += [16119285, 8984857, 3557269]
            appearlive += [0, 0, 1, appearance_map.set_sock(_safe_int(pl["GSockLngh"]))]
            appearlive += [16119285, 8984857, 3557269]
            appearlive += [0, 0]
            # Fixed: these are finger accessories, not socks.
            appearlive += [appearance_map.set_finger(_safe_int(pl["GLeftFngr"])), 16119285]
            appearlive += [appearance_map.set_finger(_safe_int(pl["GRghtFngr"])), 16119285]
            appearlive += [appearance_map.set_wrist(_safe_int(pl["GLeftWrst"])), None, None]
            appearlive += [appearance_map.set_wrist(_safe_int(pl["GRghtWrst"])), None, None]

            l_bic, l_elb, l_for = appearance_map.set_arm(_safe_int(pl["GLeftArm"]), _safe_int(pl["GLeftElb"]))
            r_bic, r_elb, r_for = appearance_map.set_arm(_safe_int(pl["GRghtArm"]), _safe_int(pl["GRghtElb"]))
            appearlive += [l_for, None, r_for, None, l_elb, None, r_elb, None, l_bic, None, r_bic, None, 0, 0, 0, 0]
            appearlive.append(False if season > 1990 else True)
            appearlive += ([1, None] if _safe_int(pl["GPresShrt"]) != 0 else [0, None])

            l_knee, l_leg = appearance_map.set_legs(_safe_int(pl["GLeftKnee"]), _safe_int(pl["GLeftLeg"]))
            r_knee, r_leg = appearance_map.set_legs(_safe_int(pl["GRghtKnee"]), _safe_int(pl["GRghtLeg"]))
            appearlive += [l_knee, None, None, r_knee, None, None, None, None, l_leg, None, None, r_leg, None, None]
            if not config.is2005:
                appearlive.append(None)

            diag.player_record = tuple(playerlive)
            diag.appearance_record = tuple(appearlive)
            players_live.append(diag.player_record)
            appearance_live.append(diag.appearance_record)
            diag.insert_status = "generated"
        except Exception as exc:
            diag.insert_status = "failed"
            diag.insert_reason = str(exc)
            warnings.append(f"{full_name or source_id}: {exc}")

    return diagnostics, players_live, appearance_live, players_nba, teams_2k, warnings


def _preserved_special_records(
    template_players: Path,
    template_appearance: Path,
    occupied_ids: set[int] | None = None,
) -> tuple[list[tuple], list[tuple]]:
    """Preserve TEAM 32..49 rows with unique PLAYERID/APPEARID pairs.

    If a preserved special-team row shares PLAYERID with an imported roster
    player, the imported player keeps the canonical ID and the preserved copy
    receives a fresh PLAYERID/APPEARID. Its SPEECHID is intentionally left
    unchanged, because multiple player rows may share one audio identity.
    """
    occupied = set() if occupied_ids is None else set(occupied_ids)

    players_table = DBFTable(template_players)
    appearance_table = DBFTable(template_appearance)

    player_id_index = players_table.field_names.index("PLAYERID")
    appear_id_index = appearance_table.field_names.index("APPEARID")

    # Keep the first template appearance row for each APPEARID. Some template
    # appearance.dbf files themselves contain duplicate APPEARID records.
    appearance_by_id: dict[int, tuple] = {}
    for i in range(appearance_table.record_count):
        if appearance_table.deleted(i):
            continue
        appearid = appearance_table.value(i, "APPEARID")
        if appearid is None:
            continue
        aid = int(appearid)
        if aid not in appearance_by_id:
            appearance_by_id[aid] = tuple(
                appearance_table.value(i, n) for n in appearance_table.field_names
            )

    special_rows: list[tuple] = []
    special_original_ids: set[int] = set()
    for i in range(players_table.record_count):
        if players_table.deleted(i):
            continue
        team = players_table.value(i, "TEAM")
        if team is not None and 31 < int(team) < 50:
            row = tuple(players_table.value(i, n) for n in players_table.field_names)
            special_rows.append(row)
            special_original_ids.add(int(players_table.value(i, "PLAYERID")))

    preserved_players: list[tuple] = []
    preserved_appearance: list[tuple] = []
    next_special_id = 3000

    for player_row in special_rows:
        values = list(player_row)
        original_id = int(values[player_id_index])
        assigned_id = original_id

        if assigned_id in occupied:
            assigned_id = _next_free_player_id(
                occupied,
                special_original_ids,
                next_special_id,
            )
            next_special_id = assigned_id + 1
            values[player_id_index] = assigned_id

        occupied.add(assigned_id)
        preserved_players.append(tuple(values))

        appearance_row = appearance_by_id.get(original_id)
        if appearance_row is None:
            # A preserved player without appearance cannot satisfy the output
            # one-to-one invariant, so fail with a useful message.
            raise ValueError(
                f"Preserved PLAYERID {original_id} has no matching APPEARID "
                f"in {template_appearance.name}"
            )
        app_values = list(appearance_row)
        app_values[appear_id_index] = assigned_id
        preserved_appearance.append(tuple(app_values))

    return preserved_players, preserved_appearance


def _validate_record_lengths(template: Path, diagnostics: list[PlayerDiagnostic], attr: str) -> None:
    count = len(DBFTable(template).fields)
    for d in diagnostics:
        record = getattr(d, attr)
        if record is not None and len(record) != count:
            d.insert_status = "failed"
            d.insert_reason = f"{attr} has {len(record)} values; target DBF requires {count}"


def convert_roster(config: ConversionConfig) -> ConversionResult:
    if config.target_game not in ('2005','2006'):
        raise ValueError("NBA 2K14 conversion supports NBA Live 2005 and 06 only.")
    diagnostics, players_live, appearance_live, players_nba, teams_2k, warnings = _build_player_records(config)

    save_dir = config.project_dir / ("2005save" if config.is2005 else "2006save")
    template_players = save_dir / "players.dbf"
    template_appearance = save_dir / "appearance.dbf"
    output_players = config.output_dir / "players.dbf"
    output_appearance = config.output_dir / "appearance.dbf"

    _validate_record_lengths(template_players, diagnostics, "player_record")
    _validate_record_lengths(template_appearance, diagnostics, "appearance_record")

    # Only records that passed generation/schema validation are written.
    write_diags = [d for d in diagnostics if d.player_record is not None and d.appearance_record is not None and d.insert_status != "failed"]
    if not write_diags:
        detail = next((d.insert_reason for d in diagnostics if d.insert_reason), "Check source and team mappings.")
        raise ValueError(f"No players converted. {detail}")
    player_records = [d.player_record for d in write_diags]
    appearance_records = [d.appearance_record for d in write_diags]

    generated_ids = {
        int(d.target_playerid)
        for d in write_diags
        if d.target_playerid is not None
    }
    preserved_players, preserved_appearance = _preserved_special_records(
        template_players,
        template_appearance,
        generated_ids,
    )

    try:
        clone_with_records(template_players, output_players, player_records + preserved_players)
        clone_with_records(template_appearance, output_appearance, appearance_records + preserved_appearance)
        _validate_player_appearance_identity(output_players, output_appearance)
        for d in write_diags:
            d.insert_status = "inserted"
    except Exception as exc:
        for d in write_diags:
            if d.insert_status != "failed":
                d.insert_status = "failed"
                d.insert_reason = f"DBF write failed: {exc}"
        raise

    result = ConversionResult(config, output_players, output_appearance, diagnostics, warnings, players_nba, teams_2k)
    write_reports(result)
    return result


def write_reports(result: ConversionResult) -> None:
    out = result.config.output_dir
    out.mkdir(parents=True, exist_ok=True)
    rows = [d.as_dict() for d in result.diagnostics]
    report = out / "conversion_players.csv"
    if rows:
        with report.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    warnings_rows: list[dict[str, Any]] = []
    for d in result.diagnostics:
        tags = []
        if d.insert_status not in ("inserted", "generated"):
            tags.append("FAILED_INSERT")
        if d.playerpkg_status == "fallback_generic":
            tags.append("NO_PLAYERPKG")
        if d.speech_status == "missing":
            tags.append("NO_SPEECHID")
        if d.team_status == "":
            tags.append("UNMAPPED_TEAM")
        if tags:
            warnings_rows.append({**d.as_dict(), "warning_types": ",".join(tags)})
    warning_file = out / "conversion_warnings.csv"
    if warnings_rows:
        with warning_file.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(warnings_rows[0].keys()))
            w.writeheader(); w.writerows(warnings_rows)
    else:
        warning_file.write_text("warning_types\n", encoding="utf-8-sig")

    inserted = sum(d.insert_status == "inserted" for d in result.diagnostics)
    failed = sum(d.insert_status == "failed" for d in result.diagnostics)
    skipped = sum(d.insert_status == "skipped" for d in result.diagnostics)
    no_pkg = sum(d.playerpkg_status == "fallback_generic" for d in result.diagnostics)
    no_speech = sum(d.speech_status == "missing" for d in result.diagnostics)
    summary = [
        f"Source folder: {result.config.source_folder}",
        f"Season: {result.config.season}",
        f"Target: {result.config.game_text}",
        f"Inserted: {inserted}",
        f"Failed: {failed}",
        f"Skipped: {skipped}",
        f"No matched PLAYERPKG (generic fallback used): {no_pkg}",
        f"No matched speech/audio identity: {no_speech}",
        f"Players flagged for review: {len(warnings_rows)}",
        f"Additional warnings: {len(result.warnings)}",
    ]
    if result.warnings:
        summary += ["", "Warnings:"] + [f"- {x}" for x in result.warnings]
    (out / "conversion_summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")


def retry_insert(result: ConversionResult, diagnostic: PlayerDiagnostic) -> tuple[bool, str]:
    """Retry only the missing DBF rows for one already-generated player."""
    if diagnostic.player_record is None or diagnostic.appearance_record is None or diagnostic.target_playerid is None:
        return False, "Player does not have generated records to retry."

    # Retry uses a safe rebuild rather than appending binary records in-place: read all
    # current rows, append the missing row(s), then clone using current output as template.
    try:
        players = DBFTable(result.players_path)
        appearances = DBFTable(result.appearance_path)
        pid = diagnostic.target_playerid
        have_player = players.find_record("PLAYERID", pid) is not None
        have_appearance = appearances.find_record("APPEARID", pid) is not None

        if not have_player:
            existing = [tuple(players.value(i, n) for n in players.field_names) for i in range(players.record_count) if not players.deleted(i)]
            clone_with_records(result.players_path, result.players_path, existing + [diagnostic.player_record])
        if not have_appearance:
            appearances = DBFTable(result.appearance_path)
            existing = [tuple(appearances.value(i, n) for n in appearances.field_names) for i in range(appearances.record_count) if not appearances.deleted(i)]
            clone_with_records(result.appearance_path, result.appearance_path, existing + [diagnostic.appearance_record])

        diagnostic.insert_status = "inserted"
        diagnostic.insert_reason = ""
        write_reports(result)
        return True, "Player rows are present in players.dbf and appearance.dbf."
    except Exception as exc:
        diagnostic.insert_status = "failed"
        diagnostic.insert_reason = str(exc)
        write_reports(result)
        return False, str(exc)
