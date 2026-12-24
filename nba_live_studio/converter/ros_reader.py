#!/usr/bin/env python3
"""NBA 2K14 PC roster reader for packed and UTF-16BE string tables."""
from functools import lru_cache
from typing import NamedTuple
from pathlib import Path
import argparse, csv, json, struct

PLAYER_COUNT=1665
PLAYER_RECORD_START=0x9EAC*8
PLAYER_RECORD_BITS=3644
def _encode_pool_text(text):
    return b"".join((ord(ch) << 3).to_bytes(2, "big") for ch in text) + b"\x00\x00"

# Stable beginning of the common 2K14 string heap in both supplied full ROS files.
# We locate the heap dynamically because preceding variable-length tables can move it.
_STRING_POOL_SIGNATURE = (
    _encode_pool_text("Carter-Williams")
    + _encode_pool_text("Michael")
    + b"\x00\x00"
    + _encode_pool_text("Anderson")
    + _encode_pool_text("James")
)

TEAMS_START_BYTE = 0xDA4C8
UTF16_TEAMS_START_BYTE = 0xDA57C


class Layout(NamedTuple):
    teams: int
    common: int
    custom: int | None = None


@lru_cache(maxsize=2)
def _layout(data):
    # Cache by immutable content, never just the file length or stored checksum.
    signature = b"\x01\x30\x00\x00" + "Carter-Williams\0Michael\0".encode("utf-16-be")
    pos = data.find(signature)
    if pos >= 0:
        custom = data.rfind(b"\x01\x2f\x00\x00", 0, pos)
        if custom < 0 or (pos - custom) % 2:
            raise ValueError("Invalid NBA 2K14 ROS custom string table")
        for i in range(30):
            bit = UTF16_TEAMS_START_BYTE * 8 + i * TEAM_RECORD_BITS
            if bit + TEAM_RECORD_BITS > custom * 8 or get_bits_be(data, bit + 25, 7) != i:
                raise ValueError("Unexpected NBA 2K14 ROS team layout")
        return Layout(UTF16_TEAMS_START_BYTE, pos + 4, custom + 4)
    pos = data.find(_STRING_POOL_SIGNATURE)
    if pos < 0:
        pos = data.find(_encode_pool_text("Carter-Williams") + _encode_pool_text("Michael"))
    if pos < 0:
        raise ValueError("NBA 2K14 ROS string pool signature was not found")
    return Layout(TEAMS_START_BYTE, pos)


def find_string_pool_base(data):
    return _layout(data).common


TEAM_RECORD_BITS = 5764
TEAM_COUNT = 105

# Native free-agent roster membership.
# Confirmed against both supplied ROS+RED MC pairs and a controlled
# Tom LaGarde IsFA 1 -> 0 edit.
FREE_AGENT_LIST_START = 0xD7DF2
FREE_AGENT_LIST_CAPACITY = 1000
FREE_AGENT_LIST_ENTRY_BYTES = 4
FREE_AGENT_LIST_COUNT_OFFSET = 0xD8D92
FREE_AGENT_ENTRY_TAG = 0x0103

TEAM_FIELDS = {
    "ID": (25, 7),
    "ArenaID": (953, 7),
    "GID": (966, 10),
    "PlNum": (1036, 4),
    "Year": (1145, 7),
    "AudioID": (3928, 16),
    "TType": (3987, 5),
    "IsSpecial": (3992, 1),
    "Division": (5752, 4),
}

TEAM_ROSTER_FIELDS = [
    "Ros_PG", "Ros_SG", "Ros_SF", "Ros_PF", "Ros_C",
    "Ros_S6", "Ros_S7", "Ros_S8", "Ros_S9", "Ros_S10",
    "Ros_S11", "Ros_S12", "Ros_R13", "Ros_R14", "Ros_R15",
    "Ros_R16", "Ros_R17", "Ros_R18", "Ros_R19", "Ros_R20",
]

TEAM_STRING_FIELDS = {
    "Name": 672,
    "Abbr": 704,
    "City": 736,
    "CityUnique": 768,
    "Logo": 3104,
    "Nickname": 3168,
}
PLAYER_NICKNAME_REF_BIT=1897
SKILL_BLOCK_OFFSET=2844
SKILL_ORDER=['SShtCls', 'SShtMed', 'SBallHndl', 'SSht3PT', 'SShtFT', 'SShtLoP', 'SRunner', 'SLayUpStnd', 'SLayUp', 'SLayUpSpin', 'SLayUpEuro', 'SLayUpHop', 'SStpThru', 'SDunk', 'SStdDunk', 'SShtInT', 'SShtOfD', 'SHustle', 'SOffHDrib', 'SBallSec', 'SPass', 'SDLowPost', 'SOLowPost', 'SBlock', 'SHands', 'SSteal', 'SSpeed', 'SStamina', 'SEmotion', 'SVertical', 'SOReb', 'SDReb', 'SDurab', 'SDAwar', 'SOAwar', 'SConsis', 'SOnBallD', 'SQuick', 'SPOT', 'SStrength', 'SPstFdaway', 'SPstHook']
LINK_FIELDS={"TeamID1":(217,7,206),"TeamID2":(2338,7,2327),"DraftedBy":(379,5,366)}
CORE_FIELDS={'ID2': (16, 16, 'raw'), 'Last_Name_Code': (48, 16, 'raw'), 'First_Name_Code': (80, 16, 'raw'), 'TeamID1_raw': (217, 7, 'raw'), 'PortrID': (256, 16, 'raw'), 'BirthYear': (272, 12, 'raw'), 'BirthMonth': (284, 4, 'raw'), 'BirthDay': (288, 5, 'raw'), 'SlotType': (293, 2, 'raw'), 'IsRegular': (295, 1, 'raw'), 'IsUnused': (296, 1, 'raw'), 'Number': (301, 7, 'raw'), 'PeakAgeS': (308, 6, 'raw'), 'PeakAgeE': (314, 6, 'raw'), 'CollegeID': (342, 10, 'max_minus1'), 'DraftedBy_raw': (379, 5, 'raw'), 'HS_ID': (403, 13, 'raw'), 'InjType': (449, 7, 'raw'), 'Pos': (456, 3, 'raw'), 'SecondPos': (459, 3, 'raw'), 'Personality': (463, 2, 'raw'), 'MinsAsg': (465, 7, 'raw'), 'Hand': (479, 1, 'raw'), 'DunkHand': (480, 2, 'raw'), 'InjDaysLeft': (482, 16, 'raw'), 'CF_ID': (498, 16, 'max_minus1'), 'CRole': (953, 3, 'raw'), 'YearsPro': (960, 5, 'raw'), 'CClrYears': (965, 3, 'raw'), 'BirdYears': (968, 5, 'raw'), 'YrsForCurT': (973, 5, 'raw'), 'GShsBrand': (1202, 4, 'raw'), 'OvrdStYrs_A': (1203, 1, 'raw'), 'GShsBrLck': (1206, 4, 'raw'), 'GShsColHSd': (1211, 2, 'raw'), 'GShsColHTr': (1214, 2, 'raw'), 'GShsColASd': (1217, 2, 'raw'), 'GShsColATr': (1220, 2, 'raw'), 'NmOrder': (1225, 1, 'raw'), 'GenericF': (1226, 1, 'raw'), 'Bodytype': (1228, 2, 'raw'), 'Muscles': (1230, 1, 'raw'), 'SkinTone': (1231, 3, 'raw'), 'CAP_Hstl': (1234, 6, 'raw'), 'CAP_Hcol': (1240, 4, 'raw'), 'EyeColor': (1244, 3, 'raw'), 'CAP_Eyebr': (1247, 4, 'raw'), 'GHeadband': (1256, 1, 'raw'), 'CAP_Moust': (1257, 3, 'raw'), 'CAP_Fhcol': (1260, 4, 'raw'), 'CAP_BStyle': (1264, 4, 'raw'), 'CAP_Goatee': (1268, 5, 'raw'), 'GLeftElb': (1273, 3, 'raw'), 'GRghtElb': (1276, 3, 'raw'), 'GLeftWrst': (1279, 4, 'raw'), 'HZ9': (1285, 2, 'raw'), 'HZ5': (1287, 2, 'raw'), 'HZ12': (1289, 2, 'raw'), 'GUndrshrt': (1291, 2, 'raw'), 'GPresShrt': (1293, 2, 'raw'), 'GRghtWrst': (1295, 4, 'raw'), 'GLeftFngr': (1299, 3, 'raw'), 'GRghtFngr': (1302, 3, 'raw'), 'GLeftLeg': (1306, 3, 'raw'), 'GRghtLeg': (1310, 3, 'raw'), 'GLeftKnee': (1313, 3, 'raw'), 'GRghtKnee': (1316, 3, 'raw'), 'GLeftAnkl': (1319, 2, 'raw'), 'GSockLngh': (1321, 4, 'raw'), 'GRghtAnkl': (1325, 2, 'raw'), 'GUndrsCol': (1327, 2, 'raw'), 'GPrsShCol': (1329, 2, 'raw'), 'GLElbCol': (1331, 2, 'raw'), 'GRElbCol': (1333, 2, 'raw'), 'GLArmCol': (1335, 2, 'raw'), 'GRArmCol': (1337, 2, 'raw'), 'GLWrstC1': (1339, 2, 'raw'), 'GLWrstC2': (1341, 2, 'raw'), 'GRWrstC1': (1343, 2, 'raw'), 'GRWrstC2': (1345, 2, 'raw'), 'GLFngrCol': (1347, 2, 'raw'), 'GRFngrCol': (1349, 2, 'raw'), 'GLLegCol': (1351, 2, 'raw'), 'GRLegCol': (1353, 2, 'raw'), 'CAP_Hlen': (1355, 8, 'raw'), 'PlayType1': (1366, 4, 'raw'), 'PlayType2': (1370, 4, 'raw'), 'PlayType3': (1374, 4, 'raw'), 'PlayType4': (1378, 4, 'raw'), 'PlayInitor': (1384, 1, 'raw'), 'GLKneeCol': (1385, 2, 'raw'), 'GRKneeCol': (1387, 2, 'raw'), 'GLAnklCol': (1389, 2, 'raw'), 'GRAnklCol': (1391, 2, 'raw'), 'CAP_TLftN': (1431, 6, 'raw'), 'Fatigue': (1441, 7, 'raw'), 'COption': (1449, 2, 'raw'), 'PlayStyle': (1454, 5, 'raw'), 'OvrdStYrs': (1478, 1, 'raw'), 'DraftYear_Code': (1490, 7, 'raw'), 'CNoTrade': (1638, 1, 'raw'), 'HZ10': (1755, 2, 'raw'), 'HZ11': (1757, 2, 'raw'), 'HZ13': (1789, 2, 'raw'), 'HZ14': (1793, 2, 'raw'), 'HZ2': (1795, 2, 'raw'), 'HZ4': (1797, 2, 'raw'), 'DraftPos': (1820, 6, 'raw'), 'HZ8': (1831, 2, 'raw'), 'NmShType': (1881, 2, 'raw'), 'CAP_Nick': (1883, 7, 'raw'), 'CYear1': (1929, 32, 'raw'), 'CYear2': (1961, 32, 'raw'), 'CYear3': (1993, 32, 'raw'), 'CYear4': (2025, 32, 'raw'), 'CYear5': (2057, 32, 'raw'), 'CYear6': (2089, 32, 'raw'), 'OvrlRank': (2153, 16, 'raw'), 'PosRank': (2169, 16, 'raw'), 'TeamID2_raw': (2338, 7, 'raw'), 'ASA_ID': (2425, 16, 'raw'), 'FARestr': (2501, 2, 'raw'), 'Loyalty': (2508, 7, 'raw'), 'Play4Winner': (2515, 7, 'raw'), 'FinSecurity': (2522, 7, 'raw'), 'CAP_FaceT': (2565, 2, 'raw'), 'AudioID_M': (2600, 15, 'max_minus1'), 'DraftRound': (2659, 4, 'raw'), 'HZ1': (2669, 2, 'raw'), 'GLeftArm': (2673, 3, 'raw'), 'GRghtArm': (2676, 3, 'raw'), 'HZ6': (2679, 2, 'raw'), 'HZ7': (2681, 2, 'raw'), 'CtrThoughts_low': (2807, 1, 'raw'), 'GoesTo3PT': (2818, 1, 'raw')}
TENDENCY_OFFSETS={'TShtTend': 3181, 'TInsShots': 3189, 'TCloseSht': 3197, 'TMidShots': 3205, 'T3PTShots': 3213, 'TDriveLn': 3221, 'TDriveRvL': 3229, 'TPullUp': 3237, 'TPumpFake': 3245, 'TTrplThrt': 3253, 'TNoTT': 3261, 'TTTShot': 3269, 'TSizeUp': 3277, 'THesitat': 3285, 'TStrghtDr': 3293, 'TCrossov': 3301, 'TSpin': 3309, 'TStepBack': 3317, 'THalfSpin': 3325, 'TDblCross': 3333, 'TBhndBack': 3341, 'THesCross': 3349, 'TInAndOut': 3357, 'TDPSimpDr': 3365, 'TAttackB': 3373, 'TPassOut': 3381, 'TFadeaway': 3389, 'TDunkvLU': 3397, 'TVShCrash': 3405, 'TTouches': 3413, 'TPostUp': 3421, 'TPckRlvFd': 3429, 'TPostSpn': 3437, 'TPostDrpSt': 3445, 'TPostShmSh': 3453, 'TPostFaceU': 3461, 'TLeavePost': 3469, 'TPostBDown': 3477, 'TPostAgBd': 3485, 'TPostShots': 3493, 'TPostHook': 3501, 'TPostFdawy': 3509, 'TPostDrv': 3517, 'TPostHopSh': 3525, 'TPutbacks': 3533, 'TFlshPass': 3541, 'TAlleyOop': 3549, 'TDrawFoul': 3557, 'TPassLane': 3565, 'TTakeChrg': 3573, 'TOnBalStl': 3581, 'TContShot': 3589, 'TCommFoul': 3597, 'THardFoul': 3605, 'TUseGlass': 3613, 'TStpbJmpr': 3621, 'TSpinJmpr': 3629, 'TThrowAO': 3637}
POS_NAMES={0: 'PG', 1: 'SG', 2: 'SF', 3: 'PF', 4: 'C', 5: 'Not Assigned'}

def get_bits_be(data, bitpos, width):
    v=0
    for i in range(width):
        p=bitpos+i
        v=(v<<1)|((data[p//8]>>(7-(p%8)))&1)
    return v

def decode_string(data, handle, max_chars=256, *, marker=0x0130):
    layout = _layout(data)
    if layout.custom is not None:
        if marker not in (0x012F, 0x0130):
            return ""
        start, end = ((layout.custom, layout.common - 4) if marker == 0x012F
                      else (layout.common, len(data)))
        pos = start + int(handle) * 2
        if not start <= pos < end:
            return ""
        stop = min(pos + 2 * max_chars, end)
        for i in range(pos, stop, 2):
            if data[i:i+2] == b"\0\0":
                stop = i
                break
        return data[pos:stop].decode("utf-16-be", errors="replace")
    pos = layout.common + int(handle) * 2
    if pos < 0 or pos >= len(data):
        return ""
    chars = []
    for i in range(max_chars):
        p = pos + i * 2
        if p + 2 > len(data):
            break
        unit = int.from_bytes(data[p:p+2], "big")
        if unit == 0:
            break
        try:
            chars.append(chr(unit >> 3))
        except ValueError:
            chars.append("\uFFFD")
    return "".join(chars)

def decode_string_ref(data, bitpos):
    marker = get_bits_be(data, bitpos, 16)
    handle = get_bits_be(data, bitpos + 16, 16)
    if marker != 0x0130 and not (marker == 0x012F and _layout(data).custom is not None):
        return "", marker, handle
    return decode_string(data, handle, marker=marker), marker, handle

def decode_free_agent_ids(data):
    """Return native player IDs currently in the ROS free-agent roster."""
    count = int.from_bytes(
        data[FREE_AGENT_LIST_COUNT_OFFSET:FREE_AGENT_LIST_COUNT_OFFSET + 2],
        "big",
    )
    if count > FREE_AGENT_LIST_CAPACITY:
        raise ValueError(f"Invalid native free-agent count: {count}")

    ids = []
    for i in range(count):
        off = FREE_AGENT_LIST_START + i * FREE_AGENT_LIST_ENTRY_BYTES
        tag = int.from_bytes(data[off:off+2], "big")
        player_id = int.from_bytes(data[off+2:off+4], "big")
        if tag != FREE_AGENT_ENTRY_TAG:
            raise ValueError(
                f"Unexpected free-agent entry tag 0x{tag:04X} at slot {i}"
            )
        ids.append(player_id)
    return ids

def is_free_agent(data, player_id):
    return int(player_id) in set(decode_free_agent_ids(data))

def decode_team(data, team_id):
    if team_id < 0 or team_id >= TEAM_COUNT:
        raise IndexError(team_id)
    base = _layout(data).teams * 8 + team_id * TEAM_RECORD_BITS
    out = {}
    for name, (off, width) in TEAM_FIELDS.items():
        out[name] = get_bits_be(data, base + off, width)
    # Roster slots are native player references. Each slot is 32 bits:
    # 0x0103 + uint16 player ID, or 0x00000000 for an empty slot.
    for i, name in enumerate(TEAM_ROSTER_FIELDS):
        off = base + 32 + i * 32
        marker = get_bits_be(data, off, 16)
        player_id = get_bits_be(data, off + 16, 16)
        out[name] = player_id if marker == 0x0103 else -1
    for name, off in TEAM_STRING_FIELDS.items():
        text, marker, handle = decode_string_ref(data, base + off)
        out[name] = text
        out[name + "_Handle"] = handle
        out[name + "_Marker"] = marker
    return out

def decode_teams(data):
    return [decode_team(data, i) for i in range(TEAM_COUNT)]

def get_float32_be(data, bitpos):
    u=get_bits_be(data,bitpos,32)
    return struct.unpack(">f",u.to_bytes(4,"big"))[0]

def decode_rating(raw):
    x=raw/3.0+25.0
    return int(round(x)) if abs(x-round(x))<1e-9 else round(x,4)

def decode_draft_year(raw):
    return 2000+raw if raw<=46 else 1900+raw

def decode_player(data,pid):
    base=PLAYER_RECORD_START+pid*PLAYER_RECORD_BITS
    out={"ID":pid,"Height":round(get_float32_be(data,base+128),4),
         "Weight":round(get_float32_be(data,base+160),4)}
    for name,(off,width,mode) in CORE_FIELDS.items():
        raw=get_bits_be(data,base+off,width)
        if mode=="max_minus1" and raw==(1<<width)-1:
            raw=-1
        out[name]=raw
    for link_name,(raw_off,width,present_off) in LINK_FIELDS.items():
        present=get_bits_be(data,base+present_off,1)
        raw=get_bits_be(data,base+raw_off,width)
        out[link_name]=raw if present else -1
    out["DraftYear"]=decode_draft_year(out["DraftYear_Code"])
    if _layout(data).custom is not None:
        for field, off in (("Last_Name", 32), ("First_Name", 64), ("NickName", PLAYER_NICKNAME_REF_BIT)):
            out[field], _, out[field + "_Code"] = decode_string_ref(data, base + off)
    else:
        out["First_Name"] = "" if out["First_Name_Code"] == 0 else decode_string(data, out["First_Name_Code"])
        out["Last_Name"] = "" if out["Last_Name_Code"] == 0 else decode_string(data, out["Last_Name_Code"])
        nick_marker = get_bits_be(data, base + PLAYER_NICKNAME_REF_BIT, 16)
        nick_handle = get_bits_be(data, base + PLAYER_NICKNAME_REF_BIT + 16, 16)
        out["NickName"] = decode_string(data, nick_handle) if nick_marker == 0x0130 and nick_handle else ""
        out["NickName_Code"] = nick_handle
    out["IsFA"] = 1 if is_free_agent(data, pid) else 0
    out["PosName"]=POS_NAMES.get(out.get("Pos"),str(out.get("Pos")))
    out["SecondPosName"]=POS_NAMES.get(out.get("SecondPos"),str(out.get("SecondPos")))
    sb=base+SKILL_BLOCK_OFFSET
    for i,name in enumerate(SKILL_ORDER):
        out[name]=decode_rating(get_bits_be(data,sb+i*8,8))
    for name,off in TENDENCY_OFFSETS.items():
        out[name]=get_bits_be(data,base+off,7)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("ros",type=Path)
    ap.add_argument("--output",type=Path,default=Path("Players_native_v0_5.csv"))
    ap.add_argument("--count",type=int,default=PLAYER_COUNT)
    ap.add_argument("--name-codebook",type=Path,
                    help="Optional JSON containing first/last code->name dictionaries.")
    ap.add_argument("--codebook-key",type=str,
                    help="Optional top-level roster key when using the supplied sample codebook bundle.")
    args=ap.parse_args()

    data=args.ros.read_bytes()
    codebook={"first":{},"last":{}}
    if args.name_codebook:
        obj=json.loads(args.name_codebook.read_text(encoding="utf-8"))
        if args.codebook_key:
            obj=obj[args.codebook_key]
        codebook=obj

    rows=[]
    for pid in range(args.count):
        r=decode_player(data,pid)
        if codebook.get("first"):
            r["First_Name"] = codebook["first"].get(str(r["First_Name_Code"]), r["First_Name"])
        if codebook.get("last"):
            r["Last_Name"] = codebook["last"].get(str(r["Last_Name_Code"]), r["Last_Name"])
        rows.append(r)

    with args.output.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()))
        w.writeheader();w.writerows(rows)
    print(f"Wrote {len(rows)} records to {args.output}")

if __name__=="__main__":
    main()
