import math
import bisect
import pandas as pd

def calc_overall_2005(attributes, position):
    table4 = [100,100,100,100,120,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,100]
    table3 = [100,120,100,100,100,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,100]
    table2 = [100,120,100,100,100,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,100]
    table1 = [100,100,100,120,100,120,120,120,100,100,100,100,100,100,100,120,100,0,100,120,0,100]
    table0 = [100,100,100,120,100,120,120,120,100,100,100,100,100,100,100,120,100,0,100,120,0,100]
    tables = (table0, table1, table2, table3, table4)
    if position < 0 or position >= len(tables):
        raise ValueError(f"calc_overall_2005: invalid Live position {position}; expected 0..4")
    table = tables[position]
    multiplied = [a * b for a, b in zip(table, attributes)]
    playervalue = round(33 * sum(multiplied) / 1000)
    overall = round((playervalue-1500)*0.00025641025*99)
    if overall > 99:
        overall = 99
    elif overall < 0:
        overall = 0
    attributes_new = [overall, playervalue]
    attributes_new += attributes
    return attributes_new

def calc_overall_06(attributes, position):
    table4 = [100,100,100,100,120,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,0]
    table3 = [100,120,100,100,100,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,0]
    table2 = [100,120,100,100,100,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,0]
    table1 = [100,100,100,120,100,120,120,120,100,100,100,100,100,100,100,120,100,0,100,120,0,0]
    table0 = [100,100,100,120,100,120,120,120,100,100,100,100,100,100,100,120,100,0,100,120,0,0]
    tables = (table0, table1, table2, table3, table4)
    if position < 0 or position >= len(tables):
        raise ValueError(f"calc_overall_06: invalid Live position {position}; expected 0..4")
    table = tables[position]
    multiplied = [a * b for a, b in zip(table, attributes)]
    playervalue = round(sum(multiplied) * 0.01)
    overall = round((playervalue-100)*0.06666667)
    if overall > 99:
        overall = 99
    elif overall < 0:
        overall = 0
    attributes_new = [overall, playervalue]
    attributes_new += attributes
    return attributes_new

def calc_shoot_range(basethree):
    if basethree < 3:
        return 12
    elif basethree < 10:
        return 13
    elif basethree < 20:
        return 15
    elif basethree < 30:
        return 18
    elif basethree < 50:
        return 20
    elif basethree < 65:
        return 23      
    else:
        return 25


def calc_shoot_range_06(threePtRating):
    """Native NBA Live 06 CreatePlayer::SavePlayer DSHOOTRANG logic."""
    if threePtRating <= 9:
        return 13 if threePtRating > 0 else 12
    if threePtRating <= 19:
        return 15
    if threePtRating <= 29:
        return 18
    if threePtRating <= 49:
        return 20
    if threePtRating <= 59:
        return 23
    return 25


def calc_threeptatt_06(threePtRating):
    """Native NBA Live 06 CreatePlayer::SavePlayer THREEPTATT logic."""
    if threePtRating > 80:
        return 40
    if threePtRating > 60:
        return 20
    if threePtRating > 40:
        return 15
    if threePtRating > 20:
        return 10
    return 0

def calc_dunkpack_06(height, dunkRating, weight):
    """Native NBA Live 06 sub_4BF6A0 -> DUNKPACK."""
    if height < 72:
        if dunkRating >= 60:
            return 14 if dunkRating >= 85 else 5
        return 1

    if height >= 78:
        if height >= 83:
            if height >= 86:
                return 4 * (dunkRating > 30) + 2
            if dunkRating <= 30:
                return 2
            if dunkRating < 60:
                return 11
            if dunkRating >= 85:
                return 15 if weight < 300 else 6
            return 6

        if dunkRating <= 30:
            return 2
        if dunkRating < 50:
            return 11
        if dunkRating < 70:
            return 8
        if dunkRating >= 85:
            return 15
        return 6

    if dunkRating <= 49:
        return 11
    if dunkRating < 70:
        return 14
    if dunkRating >= 85:
        return 9
    return 16

def calc_scorearea(height, dribble, threePtRating, insideScoring):
    """Native NBA Live 06 sub_4BF7D0 -> SCOREAREA."""
    result = 1
    
    if height <= 77 and dribble >= 70:
        result = 6
    
    if height >= 78:
        if threePtRating < 70:
            if insideScoring >= 70:
                result = 9
                return result
            else:
                return 4
        else:
            if insideScoring < 70:
                result = 4
            else:
                result = 10
    
    if height <= 77 and dribble < 70:
        return 2
    
    return result

def calc_threeptsty(height, threePtRating):
    """Native NBA Live 06 sub_4BF5A0 -> THREEPTSTY."""
    if height <= 73:
        if threePtRating >= 40:
            return 1
        else:
            return 3
    
    if height <= 77:
        if threePtRating >= 40:
            return (threePtRating < 70) + 4
        return 6
    
    if height <= 80:
        if threePtRating >= 40:
            return 2 * (threePtRating < 70) + 5
        return 6
    
    if height > 83:
        if threePtRating >= 50:
            return 2 * (threePtRating < 80) + 8
        else:
            return 9
    elif threePtRating >= 40:
        return 2 * (threePtRating >= 70) + 6
    else:
        return 10


# Native NBA Live 06 Freestyle Superstar rules.
#
# Rule order / bits:
#   0 Highflyer       0x04
#   1 Playmaker       0x01
#   2 Power           0x20
#   3 Outside Scorer  0x02
#   4 Inside Scorer   0x40
#   5 3PT Shooter     0x08
#   6 Outside Stopper 0x10
#   7 Inside Stopper  0x80
#
# Each rule contains three required Live ratings, three minimums, then
# position weights in Live POSITION order: C, PF, SF, SG, PG.
_FSS_RULES_06 = (
    ("Highflyer",       0x04, (("DNKABILITY", 85), ("JUMP", 85), ("SPEED", 75)),        (50, 90, 100, 100, 59)),
    ("Playmaker",       0x01, (("BALABILITY", 80), ("OFFABILITY", 81), ("DRIBBLE", 85)), (50, 70, 90, 95, 100)),
    ("Power",           0x20, (("DNKABILITY", 85), ("DSTRENGTH", 85), ("DHARDY", 80)),   (100, 100, 88, 72, 50)),
    ("Outside Scorer",  0x02, (("FGPBASE", 80), ("OFFABILITY", 87), ("DRIBBLE", 80)),    (50, 75, 100, 100, 100)),
    ("Inside Scorer",   0x40, (("FGPBASE", 75), ("OFFABILITY", 85), ("INSIDESC", 80)),   (100, 95, 95, 85, 65)),
    ("3PT Shooter",     0x08, (("THREEPTBAS", 80), ("FGPBASE", 80), ("FTPBASE", 85)),    (50, 75, 100, 100, 100)),
    ("Outside Stopper", 0x10, (("STLABILITY", 80), ("QUICK", 85), ("DEFABILITY", 80)),   (50, 70, 100, 100, 100)),
    ("Inside Stopper",  0x80, (("BLKABILITY", 80), ("DEFABILITY", 80), ("DREABILITY", 80)), (100, 100, 88, 70, 55)),
)

_FSS_DUNKPACK_OVERRIDE_06 = {
    0: 19,  # Highflyer
    2: 18,  # Power
    3: 20,  # Outside Scorer
    4: 21,  # Inside Scorer
}


def _live06_attribute_dict(attributes):
    """Map calc_attributes() output to the Live fields used by FSS."""
    return {
        "FGPBASE":     int(attributes[2]),
        "THREEPTBAS": int(attributes[3]),
        "FTPBASE":     int(attributes[4]),
        "DNKABILITY": int(attributes[5]),
        "STLABILITY": int(attributes[6]),
        "BLKABILITY": int(attributes[7]),
        "DREABILITY": int(attributes[9]),
        "BALABILITY": int(attributes[10]),
        "OFFABILITY": int(attributes[11]),
        "DEFABILITY": int(attributes[12]),
        "SPEED":      int(attributes[13]),
        "QUICK":      int(attributes[14]),
        "JUMP":       int(attributes[15]),
        "DRIBBLE":    int(attributes[16]),
        "DSTRENGTH":  int(attributes[17]),
        "DHARDY":     int(attributes[18]),
        "INSIDESC":   int(attributes[21]),
    }


def calc_fss_score_06(values, requirements, position_weight):
    """Native sub_4D6E20 scoring for one NBA Live 06 FSS category."""
    total = 0
    for field, minimum in requirements:
        value = int(values[field])
        if value < minimum:
            return 0
        total += value - minimum + 1
    return (total * int(position_weight)) // 100


def calc_superstar_06(attributes, position, current_superstar=0):
    """Reproduce NBA Live 06 sub_4F9B60 SUPERSTAR / VALIDSSTAR selection.

    position is the Live POSITION value: 0=C, 1=PF, 2=SF, 3=SG, 4=PG.
    Returns (superstar, validsstar, selected_offense, selected_defense).
    """
    position = max(0, min(4, int(position)))
    values = _live06_attribute_dict(attributes)

    scores = []
    validsstar = 0
    for _name, bit, requirements, weights in _FSS_RULES_06:
        score = calc_fss_score_06(values, requirements, weights[position])
        scores.append(score)
        if score > 0:
            validsstar |= bit

    # Decode the existing selection so a still-valid authored choice is kept,
    # matching sub_4D7140 + sub_4F9B60. For converted 2K players this is
    # normally zero, so the highest-scoring category is selected.
    old_offense = None
    old_defense = None
    for idx, (_name, bit, _reqs, _weights) in enumerate(_FSS_RULES_06):
        if current_superstar & bit:
            if idx <= 5 and old_offense is None:
                old_offense = idx
            elif idx >= 6 and old_defense is None:
                old_defense = idx

    if old_offense is not None and scores[old_offense] > 0:
        offense = old_offense
    else:
        offense = -1
        best = 0
        for idx in range(0, 6):
            if scores[idx] > best:
                best = scores[idx]
                offense = idx

    if old_defense is not None and scores[old_defense] > 0:
        defense = old_defense
    else:
        defense = -1
        best = 0
        for idx in range(6, 8):
            if scores[idx] > best:
                best = scores[idx]
                defense = idx

    superstar = 0
    if offense >= 0:
        superstar |= _FSS_RULES_06[offense][1]
    if defense >= 0:
        superstar |= _FSS_RULES_06[defense][1]

    return superstar, validsstar, offense, defense


def calc_dunkpack_with_fss_06(attributes, height, weight, selected_offense):
    """Apply the FSS dunk-package override used by SavePlayer()."""
    if selected_offense in _FSS_DUNKPACK_OVERRIDE_06:
        return _FSS_DUNKPACK_OVERRIDE_06[selected_offense]
    return calc_dunkpack_06(height, int(attributes[5]), weight)


def calc_destiny(birthyear, is2005):
    if is2005:
        age20 = 1984
    else:
        age20 = 1985
    gap = age20 - birthyear
    if gap >= 16:
        return 8
    elif gap >= 14:
        return 7
    elif gap >= 12:
        return 6
    elif gap >= 10:
        return 5
    elif gap >= 8:
        return 4
    elif gap >= 5:
        return 3
    elif gap >= 3:
        return 2
    else:
        return 1

def convert_rating(rating, is2005):
    if is2005:
        a = -5.9749404576992585e-003
        b = 2.0787304545925460e+000
        c = -4.8233923578751728e+001
    else:
        a = -0.0105726416071245
        b = 2.64884539712128
        c = -59.6132339235793
    new_rating = round((a * (rating ** 2)) + (b * rating) + c)
    if new_rating > 99:
        new_rating = 99
    elif new_rating < 0:
        new_rating = 0
    return int(new_rating)

def _clamp_rating_source(value):
    """Keep a composite source rating in NBA 2K14's documented 25..110 range."""
    return max(25.0, min(110.0, float(value)))


def _weighted(values):
    """Weighted mean from (value, weight) pairs."""
    total_w = sum(weight for _, weight in values)
    if not total_w:
        return 25.0
    return sum(float(value) * weight for value, weight in values) / total_w


def _dunk_source(record):
    """Combine driving and standing dunk without penalizing perimeter players."""
    pos = int(record['Pos'])
    driving = float(record['SDunk'])
    standing = float(record['SStdDunk'])
    standing_weight = {
        0: 0.10,  # PG
        1: 0.10,  # SG
        2: 0.15,  # SF
        3: 0.25,  # PF
        4: 0.35,  # C
    }.get(pos, 0.20)
    return _weighted(((driving, 1.0 - standing_weight), (standing, standing_weight)))


def _inside_scoring_source(record):
    """Collapse 2K's separate post/rim skills into Live's single INSIDESC field."""
    close = float(record['SShtCls'])
    low_post = float(record['SShtLoP'])
    layup = float(record['SLayUp'])
    standing_layup = float(record['SLayUpStnd'])

    # Preserve the old low-post/close baseline, then let actual finishing skill
    # lift it moderately. Using the strongest path directly was too aggressive
    # on historical/generic records with inflated layup values.
    baseline = _weighted(((low_post, 0.50), (close, 0.50)))
    post = _weighted(((low_post, 0.55), (close, 0.45)))
    moving_finish = _weighted(((close, 0.55), (layup, 0.45)))
    standing_finish = _weighted(((close, 0.55), (standing_layup, 0.45)))
    strongest = max(post, moving_finish, standing_finish)
    return _weighted(((baseline, 0.65), (strongest, 0.35)))


def _three_point_attempt_tendency(record):
    """Combine three-point shot share with absolute 2K three-point tendency."""
    three = max(0.0, float(record['T3PTShots']))
    total = (
        max(0.0, float(record['TInsShots']))
        + max(0.0, float(record['TCloseSht']))
        + max(0.0, float(record['TMidShots']))
        + three
    )
    if total <= 0.0 or three <= 0.0:
        return 0
    share = max(0.0, min(100.0, 100.0 * three / total))
    value = math.sqrt(share * max(0.0, min(100.0, three)))
    return int(round(max(0.0, min(100.0, value))))


def calc_attributes_legacy(record, is2005):
    """Original rosterconversion rating formulas retained for regression comparison."""
    pl = record[1]
    attributes = []
    fgpbase = convert_rating(max(pl['SShtCls'], pl['SShtMed']), is2005)
    attributes.append(fgpbase)
    threeptbas = convert_rating(pl['SSht3PT'], is2005)
    attributes.append(threeptbas)
    ftpbase = pl["SShtFT"]
    attributes.append(ftpbase)
    dnkability = convert_rating(pl['SDunk'], is2005)
    attributes.append(dnkability)
    stlability = convert_rating(pl['SSteal'], is2005)
    attributes.append(stlability)
    blkability = convert_rating(pl['SBlock'], is2005)
    attributes.append(blkability)
    oreability = convert_rating(pl['SOReb'], is2005)
    attributes.append(oreability)
    dreability = convert_rating(pl['SDReb'], is2005)
    attributes.append(dreability)
    balability = convert_rating(pl['SPass'], is2005)
    attributes.append(balability)
    offability = convert_rating(pl['SOAwar'], is2005)
    attributes.append(offability)
    defability = convert_rating(pl['SDAwar'], is2005)
    attributes.append(defability)
    speed = convert_rating(pl['SSpeed'], is2005)
    attributes.append(speed)
    quick = convert_rating(pl['SQuick'], is2005)
    attributes.append(quick)
    jump = convert_rating(pl['SVertical'], is2005)
    attributes.append(jump)
    dribble = convert_rating(pl['SBallHndl'], is2005)
    attributes.append(dribble)
    dstrength = convert_rating(pl['SStrength'], is2005)
    attributes.append(dstrength)
    dhardy = convert_rating(pl['SDurab'], is2005)
    attributes.append(dhardy)
    dshootrang = calc_shoot_range(threeptbas)
    attributes.append(dshootrang)
    fatigue = convert_rating(pl['SStamina'], is2005)
    attributes.append(fatigue)
    insidesc = convert_rating(0.5 * (pl['SShtLoP'] + pl['SShtCls']), is2005)
    attributes.append(insidesc)
    threeatt2k = pl['T3PTShots']
    allatts2k = pl['TInsShots'] + pl['TCloseSht'] + pl['TMidShots'] + threeatt2k
    threeatt = int((100 * threeatt2k) / allatts2k) if allatts2k else 0
    attributes.append(threeatt)
    primacy = pl['TTouches']
    attributes.append(primacy)

    position = -(pl['Pos']) + 4
    attributes_new = calc_overall_2005(attributes, position) if is2005 else calc_overall_06(attributes, position)
    height = int(pl['Height'] / 2.54)
    attributes_new.append(calc_scorearea(height, dribble, threeptbas, insidesc))
    return attributes_new


def calc_attributes_v09(record, is2005):
    """v0.9 rating translation retained for regression comparison."""
    pl = record[1]
    attributes = []

    # General field/jump shooting: emphasize mid-range and keep close shooting secondary.
    fgp_source = _clamp_rating_source(_weighted((
        (pl['SShtMed'], 0.70),
        (pl['SShtCls'], 0.30),
    )))
    fgpbase = convert_rating(fgp_source, is2005)
    attributes.append(fgpbase)

    # Direct mappings retained where the two games expose the same concept.
    threeptbas = convert_rating(pl['SSht3PT'], is2005)
    attributes.append(threeptbas)

    ftpbase = int(round(float(pl["SShtFT"])))
    attributes.append(max(0, min(99, ftpbase)))

    dnkability = convert_rating(_clamp_rating_source(_dunk_source(pl)), is2005)
    attributes.append(dnkability)

    stlability = convert_rating(pl['SSteal'], is2005)
    attributes.append(stlability)
    blkability = convert_rating(pl['SBlock'], is2005)
    attributes.append(blkability)
    oreability = convert_rating(pl['SOReb'], is2005)
    attributes.append(oreability)
    dreability = convert_rating(pl['SDReb'], is2005)
    attributes.append(dreability)
    balability = convert_rating(pl['SPass'], is2005)
    attributes.append(balability)
    offability = convert_rating(pl['SOAwar'], is2005)
    attributes.append(offability)

    defense_source = _clamp_rating_source(_weighted((
        (pl['SDAwar'], 0.70),
        (pl['SOnBallD'], 0.30),
    )))
    defability = convert_rating(defense_source, is2005)
    attributes.append(defability)

    speed = convert_rating(pl['SSpeed'], is2005)
    attributes.append(speed)
    quick = convert_rating(pl['SQuick'], is2005)
    attributes.append(quick)
    jump = convert_rating(pl['SVertical'], is2005)
    attributes.append(jump)
    dribble = convert_rating(pl['SBallHndl'], is2005)
    attributes.append(dribble)
    dstrength = convert_rating(pl['SStrength'], is2005)
    attributes.append(dstrength)
    dhardy = convert_rating(pl['SDurab'], is2005)
    attributes.append(dhardy)

    dshootrang = calc_shoot_range(threeptbas)
    attributes.append(dshootrang)

    fatigue = convert_rating(pl['SStamina'], is2005)
    attributes.append(fatigue)

    inside_source = _clamp_rating_source(_inside_scoring_source(pl))
    insidesc = convert_rating(inside_source, is2005)
    attributes.append(insidesc)

    threeatt = _three_point_attempt_tendency(pl)
    attributes.append(threeatt)

    primacy = int(round(float(pl['TTouches'])))
    attributes.append(max(0, min(100, primacy)))

    position = -(int(pl['Pos'])) + 4
    attributes_new = calc_overall_2005(attributes, position) if is2005 else calc_overall_06(attributes, position)

    height = int(float(pl['Height']) / 2.54)
    attributes_new.append(calc_scorearea(height, dribble, threeptbas, insidesc))
    return attributes_new

# ---------------------------------------------------------------------------
# v1.1: source-adaptive, field-specific NBA Live calibration
# ---------------------------------------------------------------------------
#
# The destination quantiles below were measured from the user-supplied
# 2005-06 NBA Live mod players.dbf (normal NBA teams only). They describe
# how NBA Live distributes each *destination field*. They are not
# same-player targets and do not encode any player names.
#
# For each source roster, prepare_calibration() measures that roster's own
# source distribution for the corresponding basketball concept, then maps
# source percentiles into the Live-native destination distribution.
#
# This replaces the old single convert_rating() curve for calibrated fields.
# The native Live overall formula remains unchanged.

_CAL_Q = (
    0.00, 0.02, 0.05, 0.10, 0.20,
    0.30, 0.40, 0.50, 0.60, 0.70,
    0.80, 0.90, 0.95, 0.98, 1.00,
)

_LIVE_REFERENCE_QUANTILES = {
    "FGPBASE":     (23.0,35.64,40.6,44.2,53.0,58.0,60.0,64.0,67.0,71.0,75.0,80.0,82.0,85.36,91.0),
    "THREEPTBAS":  (0.0,1.0,1.0,1.0,1.0,15.0,37.0,55.0,60.0,66.0,72.0,77.0,80.0,83.0,88.0),
    "DNKABILITY":  (0.0,1.0,1.0,10.0,21.8,45.0,55.0,59.0,64.0,68.0,75.0,82.0,90.0,94.36,97.0),
    "STLABILITY":  (3.0,9.64,15.0,21.0,27.0,35.0,41.8,48.0,54.0,60.0,67.0,77.0,80.0,83.0,91.0),
    "BLKABILITY":  (1.0,1.0,2.0,3.0,6.4,10.0,14.0,20.0,28.0,39.4,55.6,72.8,80.0,84.0,97.0),
    "OREABILITY":  (5.0,8.0,10.0,12.0,15.0,21.6,25.0,30.0,38.0,50.0,60.0,70.0,75.0,80.0,85.0),
    "DREABILITY":  (20.0,23.0,25.0,30.0,34.4,40.0,45.0,54.0,60.0,67.4,75.0,80.0,83.8,89.0,99.0),
    "BALABILITY":  (2.0,8.0,11.0,14.0,21.0,24.0,30.0,36.0,42.0,51.0,63.0,82.8,85.4,88.0,99.0),
    "OFFABILITY":  (16.0,30.64,36.0,41.0,46.0,52.6,59.0,64.0,68.0,75.0,77.0,84.8,87.0,89.36,99.0),
    "DEFABILITY":  (24.0,31.0,35.0,39.0,43.0,48.0,52.0,55.0,60.0,64.0,72.6,80.0,84.4,90.0,98.0),
    "SPEED":       (34.0,41.64,46.0,51.0,56.0,60.0,65.0,68.0,71.0,75.0,78.0,82.0,87.0,90.0,99.0),
    "QUICK":       (26.0,40.64,44.6,50.2,56.0,60.0,64.0,67.0,70.0,74.0,78.0,85.0,87.0,90.36,99.0),
    "JUMP":        (20.0,25.0,35.0,40.0,45.0,50.0,50.0,55.0,60.0,65.0,70.0,80.0,87.4,92.0,97.0),
    "DRIBBLE":     (15.0,21.0,24.0,30.0,39.0,47.0,55.0,60.0,63.0,68.4,73.0,80.0,85.0,88.0,99.0),
    "DSTRENGTH":   (28.0,35.0,39.6,43.0,48.0,53.0,56.0,60.0,63.0,67.0,71.0,78.8,85.0,88.36,99.0),
    "DHARDY":      (32.0,38.0,45.0,50.0,57.0,60.0,65.0,69.0,70.0,75.0,77.0,85.0,87.4,90.0,95.0),
    "FATIGUE":     (4.0,15.0,22.0,28.0,35.0,40.0,45.0,54.0,60.0,65.0,71.0,77.0,80.0,83.36,91.0),
    "INSIDESC":    (22.0,32.0,38.0,42.0,47.0,51.0,54.0,58.0,61.0,64.0,69.6,76.8,80.0,84.36,99.0),
}

_CALIBRATION_FIELDS = tuple(_LIVE_REFERENCE_QUANTILES.keys())
_SOURCE_ANCHORS = {}


def _field_value(record, name, fallback=None):
    try:
        value = record[name]
        if pd.isna(value):
            raise KeyError(name)
        return float(value)
    except Exception:
        if fallback is None:
            raise
        if isinstance(fallback, str):
            return _field_value(record, fallback)
        return float(fallback)


def _inside_base(record):
    # 2K14 exposes SShtLoP; 2K13 exposes the broader SShtIns.
    try:
        return _field_value(record, "SShtLoP")
    except Exception:
        return _field_value(record, "SShtIns", "SShtCls")


def _source_proxy(record, live_field):
    """Return the source-roster concept corresponding to one Live field."""
    if live_field == "FGPBASE":
        close = _field_value(record, "SShtCls")
        mid = _field_value(record, "SShtMed")
        inside = _inside_base(record)

        # Live FGPBASE behaves more broadly than a pure mid-range rating.
        # Preserve the stronger legitimate 2PT scoring route: interior/close
        # scoring OR perimeter/mid scoring.
        interior_path = 0.55 * close + 0.45 * inside
        perimeter_path = 0.75 * mid + 0.25 * close
        return max(interior_path, perimeter_path)

    if live_field == "THREEPTBAS":
        return _field_value(record, "SSht3PT")

    if live_field == "DNKABILITY":
        driving = _field_value(record, "SDunk")
        standing = _field_value(record, "SStdDunk", driving)
        # 2K's SDunk is already the broad/general dunk skill (traffic, alley-oops,
        # dunk success). SStdDunk is narrower, so it acts as a secondary modifier
        # rather than letting a standing-dunk specialist dominate the Live field.
        return 0.85 * driving + 0.15 * standing

    if live_field == "STLABILITY":
        return _field_value(record, "SSteal")
    if live_field == "BLKABILITY":
        return _field_value(record, "SBlock")
    if live_field == "OREABILITY":
        return _field_value(record, "SOReb")
    if live_field == "DREABILITY":
        return _field_value(record, "SDReb")
    if live_field == "BALABILITY":
        return _field_value(record, "SPass")
    if live_field == "OFFABILITY":
        return _field_value(record, "SOAwar")

    if live_field == "DEFABILITY":
        aware = _field_value(record, "SDAwar")
        onball = _field_value(record, "SOnBallD", aware)
        lowpost = _field_value(record, "SDLowPost", aware)
        # Live already stores steal, block and rebounding separately. DEFABILITY
        # is therefore awareness plus the stronger man-defense route.
        return 0.65 * aware + 0.35 * max(onball, lowpost)

    if live_field == "SPEED":
        return _field_value(record, "SSpeed")
    if live_field == "QUICK":
        return _field_value(record, "SQuick")
    if live_field == "JUMP":
        return _field_value(record, "SVertical")
    if live_field == "DRIBBLE":
        return _field_value(record, "SBallHndl")
    if live_field == "DSTRENGTH":
        return _field_value(record, "SStrength")
    if live_field == "DHARDY":
        return _field_value(record, "SDurab")
    if live_field == "FATIGUE":
        return _field_value(record, "SStamina")

    if live_field == "INSIDESC":
        close = _field_value(record, "SShtCls")
        inside = _inside_base(record)
        layup = _field_value(record, "SLayUp", close)
        stand = _field_value(record, "SLayUpStnd", layup)
        post = 0.55 * inside + 0.45 * close
        moving = 0.55 * close + 0.45 * layup
        standing = 0.55 * close + 0.45 * stand
        return max(post, moving, standing)

    raise KeyError(live_field)


def _collapse_anchors(xs, ys):
    out_x = []
    out_y = []
    for x, y in zip(xs, ys):
        x = float(x)
        y = float(y)
        if out_x and abs(x - out_x[-1]) < 1e-9:
            # Source distributions often have repeated low-end values (e.g. 25).
            # Keep the highest destination quantile reached by that tied source value.
            out_y[-1] = max(out_y[-1], y)
        else:
            out_x.append(x)
            out_y.append(y)
    return tuple(out_x), tuple(out_y)


def _collapse_anchors_midpoint(xs, ys):
    """Collapse tied source anchors to the middle of their destination span.

    This is useful for heavily quantized source fields such as SStamina:
    if many players share 90/95/99, there is no evidence that every tied 99
    should inherit the very top destination percentile.
    """
    groups = []
    for x, y in zip(xs, ys):
        x = float(x)
        y = float(y)
        if groups and abs(x - groups[-1][0]) < 1e-9:
            groups[-1][1].append(y)
        else:
            groups.append([x, [y]])

    out_x = []
    out_y = []
    for x, values in groups:
        values = sorted(values)
        n = len(values)
        if n % 2:
            mid = values[n // 2]
        else:
            mid = 0.5 * (values[n // 2 - 1] + values[n // 2])
        out_x.append(x)
        out_y.append(float(mid))
    return tuple(out_x), tuple(out_y)


def prepare_calibration(players):
    """Prepare source-roster percentile anchors for the next conversion.

    `players` should be the exact active/free-agent population being converted.
    This makes calibration source-roster aware without player-specific rules.
    """
    global _SOURCE_ANCHORS
    anchors = {}
    if players is None or len(players) < 20:
        _SOURCE_ANCHORS = {}
        return

    for field in _CALIBRATION_FIELDS:
        vals = []
        for _, row in players.iterrows():
            try:
                vals.append(_source_proxy(row, field))
            except Exception:
                continue

        if len(vals) < 20:
            continue

        s = pd.Series(vals, dtype="float64")
        source_q = [float(s.quantile(q)) for q in _CAL_Q]
        target_q = _LIVE_REFERENCE_QUANTILES[field]

        # SStamina is unusually quantized in the historical source rosters
        # (large groups at values such as 90/95/99). Using the highest target
        # anchor for a tied value made every 99 behave like the very top Live
        # fatigue/endurance rating. Map tied stamina values to the midpoint of
        # their destination percentile span instead.
        if field == "FATIGUE":
            anchors[field] = _collapse_anchors_midpoint(source_q, target_q)
        else:
            anchors[field] = _collapse_anchors(source_q, target_q)

    _SOURCE_ANCHORS = anchors


def clear_calibration():
    global _SOURCE_ANCHORS
    _SOURCE_ANCHORS = {}


def _interp(x, xs, ys):
    if not xs:
        return x
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]

    i = bisect.bisect_right(xs, x) - 1
    x0, x1 = xs[i], xs[i + 1]
    y0, y1 = ys[i], ys[i + 1]
    if abs(x1 - x0) < 1e-9:
        return y1
    t = (x - x0) / (x1 - x0)
    return y0 + t * (y1 - y0)


def calibrated_rating(record, live_field, is2005):
    """Convert one ability into the Live-native field distribution.

    If no roster calibration has been prepared, fall back to the old v0.9
    conversion so standalone callers remain functional.
    """
    source = _source_proxy(record, live_field)
    anchors = _SOURCE_ANCHORS.get(live_field)
    if anchors is None:
        return convert_rating(source, is2005)
    xs, ys = anchors
    return int(round(max(0.0, min(99.0, _interp(source, xs, ys)))))


def calc_attributes_v12(record, is2005):
    """v1.2 field-specific, source-adaptive 2K -> NBA Live translation."""
    pl = record[1]
    attributes = []

    fgpbase = calibrated_rating(pl, "FGPBASE", is2005)
    attributes.append(fgpbase)

    threeptbas = calibrated_rating(pl, "THREEPTBAS", is2005)
    attributes.append(threeptbas)

    # The reference audit showed free throws already aligned closely; do not
    # distort them merely to force another distribution.
    ftpbase = int(round(_field_value(pl, "SShtFT")))
    attributes.append(max(0, min(99, ftpbase)))

    dnkability = calibrated_rating(pl, "DNKABILITY", is2005)
    attributes.append(dnkability)

    stlability = calibrated_rating(pl, "STLABILITY", is2005)
    attributes.append(stlability)

    blkability = calibrated_rating(pl, "BLKABILITY", is2005)
    attributes.append(blkability)

    oreability = calibrated_rating(pl, "OREABILITY", is2005)
    attributes.append(oreability)

    dreability = calibrated_rating(pl, "DREABILITY", is2005)
    attributes.append(dreability)

    balability = calibrated_rating(pl, "BALABILITY", is2005)
    attributes.append(balability)

    offability = calibrated_rating(pl, "OFFABILITY", is2005)
    attributes.append(offability)

    defability = calibrated_rating(pl, "DEFABILITY", is2005)
    attributes.append(defability)

    speed = calibrated_rating(pl, "SPEED", is2005)
    attributes.append(speed)

    quick = calibrated_rating(pl, "QUICK", is2005)
    attributes.append(quick)

    jump = calibrated_rating(pl, "JUMP", is2005)
    attributes.append(jump)

    dribble = calibrated_rating(pl, "DRIBBLE", is2005)
    attributes.append(dribble)

    dstrength = calibrated_rating(pl, "DSTRENGTH", is2005)
    attributes.append(dstrength)

    dhardy = calibrated_rating(pl, "DHARDY", is2005)
    attributes.append(dhardy)

    dshootrang = calc_shoot_range(threeptbas)
    attributes.append(dshootrang)

    fatigue = calibrated_rating(pl, "FATIGUE", is2005)
    attributes.append(fatigue)

    insidesc = calibrated_rating(pl, "INSIDESC", is2005)
    attributes.append(insidesc)

    # Tendencies remain tendencies. Do not percentile-calibrate them as abilities.
    threeatt = _three_point_attempt_tendency(pl)
    attributes.append(threeatt)

    primacy = int(round(_field_value(pl, "TTouches", 0)))
    attributes.append(max(0, min(100, primacy)))

    position = -int(_field_value(pl, "Pos")) + 4
    attributes_new = calc_overall_2005(attributes, position) if is2005 else calc_overall_06(attributes, position)

    height = int(_field_value(pl, "Height") / 2.54)
    attributes_new.append(calc_scorearea(height, dribble, threeptbas, insidesc))
    return attributes_new

# ---------------------------------------------------------------------------
# v1.3: preserve native Live overall formula, revise the *ratings* feeding it.
# ---------------------------------------------------------------------------
#
# The default NBA 2K14 roster plus the supplied same-roster visible-overall
# table provide a labeled reference for how 2K values complete player profiles.
# We do NOT write a custom OVERALLRTG formula into the DBF.
#
# Instead:
#   1. v1.2 produces the normal NBA Live ability profile.
#   2. A position-specific positive linear model estimates the 2K14-style
#      overall implied by the source skill profile.
#   3. The Live ability ratings are scaled together, preserving the profile's
#      relative strengths/weaknesses, until the unchanged native Live 05/06
#      overall formula lands as close as practical to that estimate.
#
# No player names or player IDs are used.

_2K14_OVR_SKILLS = ['SShtCls', 'SShtMed', 'SBallHndl', 'SSht3PT', 'SShtFT', 'SShtLoP', 'SRunner', 'SLayUpStnd', 'SLayUp', 'SLayUpSpin', 'SLayUpEuro', 'SLayUpHop', 'SStpThru', 'SDunk', 'SStdDunk', 'SShtInT', 'SShtOfD', 'SHustle', 'SOffHDrib', 'SBallSec', 'SPass', 'SDLowPost', 'SOLowPost', 'SBlock', 'SHands', 'SSteal', 'SSpeed', 'SStamina', 'SEmotion', 'SVertical', 'SOReb', 'SDReb', 'SDurab', 'SDAwar', 'SOAwar', 'SConsis', 'SOnBallD', 'SQuick', 'SPOT', 'SStrength', 'SPstFdaway', 'SPstHook']
_2K14_OVR_MODELS = {0: {'intercept': -42.626706709529984, 'coef': {'SShtCls': 0.022392001225638888, 'SShtMed': 0.07449695195066271, 'SBallHndl': 0.07145555622111126, 'SSht3PT': 0.08167536140216415, 'SShtFT': 0.03489165453057809, 'SShtLoP': 0.0, 'SRunner': 0.0, 'SLayUpStnd': 0.015230590015038932, 'SLayUp': 0.023392110797770625, 'SLayUpSpin': 0.0, 'SLayUpEuro': 0.01183632788300414, 'SLayUpHop': 0.0, 'SStpThru': 0.009490230213389664, 'SDunk': 0.0011310044961612372, 'SStdDunk': 0.01433004439947837, 'SShtInT': 0.018110025607570027, 'SShtOfD': 0.01774615314011516, 'SHustle': 0.014339904906307224, 'SOffHDrib': 0.06142487743807342, 'SBallSec': 0.05830126404933736, 'SPass': 0.10953237701168181, 'SDLowPost': 0.0007533536223458385, 'SOLowPost': 0.00474026982857646, 'SBlock': 0.007697639963697208, 'SHands': 7.082105384721632e-05, 'SSteal': 0.05064896996394333, 'SSpeed': 0.10797629906359958, 'SStamina': 0.0370177953999973, 'SEmotion': 0.0011497915889107442, 'SVertical': 0.02786375113512927, 'SOReb': 0.013861710376526391, 'SDReb': 0.04403350146277786, 'SDurab': 0.01349157795959535, 'SDAwar': 0.1239599059016848, 'SOAwar': 0.1277284004076061, 'SConsis': 0.06061301171957136, 'SOnBallD': 0.1311282988422454, 'SQuick': 0.10764186019388336, 'SPOT': 0.032951818788205973, 'SStrength': 0.02974657571496731, 'SPstFdaway': 0.006043540921923548, 'SPstHook': 0.0}}, 1: {'intercept': -33.19376747454581, 'coef': {'SShtCls': 0.039987756549846605, 'SShtMed': 0.10982365956748094, 'SBallHndl': 0.054994476957536294, 'SSht3PT': 0.10938796223913494, 'SShtFT': 0.03816862466918473, 'SShtLoP': 0.0, 'SRunner': 0.0, 'SLayUpStnd': 0.02565404285141381, 'SLayUp': 0.0, 'SLayUpSpin': 0.014674704992161619, 'SLayUpEuro': 0.010509839333737956, 'SLayUpHop': 0.0, 'SStpThru': 0.0, 'SDunk': 0.013867276043927299, 'SStdDunk': 0.0, 'SShtInT': 0.0311017203618037, 'SShtOfD': 0.008927452659385665, 'SHustle': 0.013407709873108378, 'SOffHDrib': 0.04952339633874161, 'SBallSec': 0.04418465175695695, 'SPass': 0.07051813865495779, 'SDLowPost': 0.020010133349642377, 'SOLowPost': 0.013669230052782672, 'SBlock': 0.0, 'SHands': 0.010682561992846798, 'SSteal': 0.04850873365045749, 'SSpeed': 0.11886034687014137, 'SStamina': 0.055128141341661135, 'SEmotion': 0.0, 'SVertical': 0.03645224598097755, 'SOReb': 0.023782939589477255, 'SDReb': 0.05445328657333067, 'SDurab': 0.0, 'SDAwar': 0.12609862175751585, 'SOAwar': 0.11593724715694366, 'SConsis': 0.05737371261388131, 'SOnBallD': 0.1031943081228372, 'SQuick': 0.05442099464720638, 'SPOT': 0.0, 'SStrength': 0.03297142803109717, 'SPstFdaway': 0.007159510188752913, 'SPstHook': 0.0022751532407927896}}, 2: {'intercept': -28.197574492507655, 'coef': {'SShtCls': 0.042101865980234375, 'SShtMed': 0.10545840025808116, 'SBallHndl': 0.0330374734993863, 'SSht3PT': 0.0593131079670251, 'SShtFT': 0.0365135665288606, 'SShtLoP': 0.012805749506519725, 'SRunner': 0.0, 'SLayUpStnd': 0.07719664380007522, 'SLayUp': 0.000168061233763809, 'SLayUpSpin': 0.0038599018243301014, 'SLayUpEuro': 0.0014128024264529419, 'SLayUpHop': 0.011305028982505357, 'SStpThru': 0.006498661068188262, 'SDunk': 0.015604102824246438, 'SStdDunk': 0.0, 'SShtInT': 0.013244386308667496, 'SShtOfD': 0.04987980453619319, 'SHustle': 0.01974764418126693, 'SOffHDrib': 0.039676413228272804, 'SBallSec': 0.027047169888424608, 'SPass': 0.045812392340487, 'SDLowPost': 0.04614915091241484, 'SOLowPost': 0.025190403639435928, 'SBlock': 0.02465451434128501, 'SHands': 0.0, 'SSteal': 0.020169865951292255, 'SSpeed': 0.04723768596698573, 'SStamina': 0.052761145569799626, 'SEmotion': 0.0006325479580566926, 'SVertical': 0.020442561220376645, 'SOReb': 0.0644893577344692, 'SDReb': 0.08305813431008198, 'SDurab': 0.010055146503564117, 'SDAwar': 0.12002944333267715, 'SOAwar': 0.10107383891875146, 'SConsis': 0.04993275236390333, 'SOnBallD': 0.09546732782905729, 'SQuick': 0.06785032518209635, 'SPOT': 0.0, 'SStrength': 0.0403373310186416, 'SPstFdaway': 0.01240969223619305, 'SPstHook': 0.01685536999295397}}, 3: {'intercept': 20.335632899892296, 'coef': {'SShtCls': 0.0, 'SShtMed': 0.0, 'SBallHndl': 0.0, 'SSht3PT': 0.0, 'SShtFT': 0.0, 'SShtLoP': 0.0, 'SRunner': 0.0, 'SLayUpStnd': 0.0, 'SLayUp': 0.0, 'SLayUpSpin': 0.0, 'SLayUpEuro': 0.028298881650773527, 'SLayUpHop': 0.0, 'SStpThru': 0.0, 'SDunk': 0.0, 'SStdDunk': 0.0, 'SShtInT': 0.0, 'SShtOfD': 0.0, 'SHustle': 0.028006198090997258, 'SOffHDrib': 0.011471772451582502, 'SBallSec': 0.0, 'SPass': 0.0, 'SDLowPost': 0.0, 'SOLowPost': 0.12621252152589638, 'SBlock': 0.04283465038020756, 'SHands': 0.0, 'SSteal': 0.0, 'SSpeed': 0.0, 'SStamina': 0.0, 'SEmotion': 0.010172203937628115, 'SVertical': 0.03747021988118191, 'SOReb': 0.0, 'SDReb': 0.05166506957815072, 'SDurab': 0.0, 'SDAwar': 0.15773259807202536, 'SOAwar': 0.17774441724621118, 'SConsis': 0.06216333061756629, 'SOnBallD': 0.0, 'SQuick': 0.0, 'SPOT': 0.0, 'SStrength': 0.027079427081714683, 'SPstFdaway': 0.0, 'SPstHook': 0.031811629677071476}}, 4: {'intercept': -31.38137949876365, 'coef': {'SShtCls': 0.06495107598581695, 'SShtMed': 0.022173531561540855, 'SBallHndl': 0.009371121566747442, 'SSht3PT': 0.013579472902032992, 'SShtFT': 0.039075936507179054, 'SShtLoP': 1.3756098097712103e-05, 'SRunner': 0.0, 'SLayUpStnd': 0.1143232445168755, 'SLayUp': 0.024323620169083945, 'SLayUpSpin': 0.002714981213913248, 'SLayUpEuro': 0.0, 'SLayUpHop': 0.0, 'SStpThru': 0.005654194855496272, 'SDunk': 0.004059298052779359, 'SStdDunk': 0.0004994585610604582, 'SShtInT': 0.032737595703630204, 'SShtOfD': 0.0037197187101897827, 'SHustle': 0.015516227410092454, 'SOffHDrib': 0.0, 'SBallSec': 0.009097906795551917, 'SPass': 0.027516405022389948, 'SDLowPost': 0.12184776557569683, 'SOLowPost': 0.07497210431117934, 'SBlock': 0.08004166837701786, 'SHands': 0.02187806501205012, 'SSteal': 0.027990512642479377, 'SSpeed': 0.04176679045194952, 'SStamina': 0.02669731404566657, 'SEmotion': 0.004720045606052727, 'SVertical': 0.027415164847654945, 'SOReb': 0.11085803211719482, 'SDReb': 0.10341942658122398, 'SDurab': 0.010725264868301995, 'SDAwar': 0.1128646168653905, 'SOAwar': 0.12587801857239678, 'SConsis': 0.051690000010390015, 'SOnBallD': 0.02378995491112086, 'SQuick': 0.022642648673420956, 'SPOT': 0.0128598139749631, 'SStrength': 0.05644234910200651, 'SPstFdaway': 0.028361214109761973, 'SPstHook': 0.025678590674421332}}}

# Ability slots that actually participate in the native Live overall formula.
# Excludes DSHOOTRANG (17), THREEPTATT (20), PRIMACY (21).
_PROFILE_SCALE_INDICES = (
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9,
    10, 11, 12, 13, 14, 15, 16, 18, 19,
)



# Exact/reconstructed NBA 2K14 overall formula supplied from Sigil research.
# 2K Pos order is PG, SG, SF, PF, C (0..4).
_2K14_OVR_LO = (53.77, 49.22, 46.37, 46.54, 48.85)
_2K14_OVR_HI = (90.01, 86.85, 84.78, 86.51, 86.87)
_2K14_OVR_HEIGHT_WEIGHT = (3.00, 3.00, 3.00, 4.25, 4.50)

_2K14_OVR_WEIGHTS = {
    "SShtCls":     (1.5, 2.5, 3.5, 4.0, 4.0),
    "SShtMed":     (5.0, 7.0, 7.0, 2.25, 1.5),
    "SBallHndl":   (5.0, 4.0, 2.0, 0.5, 0.5),
    "SSht3PT":     (5.0, 7.0, 4.0, 1.5, 1.0),
    "SShtFT":      (2.5, 2.5, 2.5, 2.5, 2.5),
    "SRunner":     (0.05, 0.05, 0.05, 0.05, 0.05),
    "SLayUpStnd":  (1.5, 2.0, 4.5, 7.5, 7.5),
    "SLayUp":      (1.75, 1.75, 1.75, 1.0, 1.0),
    "SLayUpSpin":  (0.05, 0.05, 0.05, 0.05, 0.05),
    "SLayUpEuro":  (0.05, 0.05, 0.05, 0.05, 0.05),
    "SLayUpHop":   (0.05, 0.05, 0.05, 0.05, 0.05),
    "SStpThru":    (0.05, 0.05, 0.05, 0.05, 0.05),
    "SDunk":       (0.0, 1.0, 1.0, 0.5, 0.25),
    "SStdDunk":    (0.0, 0.0, 0.0, 0.25, 0.25),
    "SShtInT":     (1.5, 1.5, 1.5, 2.5, 2.5),
    "SShtOfD":     (1.5, 1.5, 1.0, 0.25, 0.25),
    "SHustle":     (1.0, 1.0, 1.0, 1.0, 1.0),
    "SOffHDrib":   (3.0, 2.75, 2.0, 0.5, 0.5),
    "SBallSec":    (3.5, 2.75, 2.0, 1.0, 1.0),
    "SPass":       (7.5, 4.5, 3.0, 1.5, 1.0),
    "SDLowPost":   (0.5, 1.0, 3.0, 7.0, 7.0),
    "SOLowPost":   (0.5, 0.5, 1.5, 5.0, 5.0),
    "SBlock":      (0.5, 0.5, 1.5, 4.0, 5.0),
    "SHands":      (0.5, 0.5, 0.5, 2.0, 2.0),
    "SSteal":      (3.0, 3.0, 2.5, 2.0, 2.0),
    "SSpeed":      (7.0, 6.0, 4.5, 3.5, 3.5),
    "SStamina":    (3.0, 3.0, 2.5, 1.5, 1.5),
    "SVertical":   (2.0, 2.0, 2.0, 2.0, 2.0),
    "SOReb":       (0.5, 1.5, 4.0, 6.25, 7.0),
    "SDReb":       (2.5, 3.0, 5.0, 6.25, 7.0),
    "SDurab":      (0.5, 0.5, 0.5, 0.5, 0.5),
    "SDAwar":      (8.0, 8.0, 8.0, 8.0, 8.0),
    "SOAwar":      (8.0, 8.0, 8.0, 8.0, 8.0),
    "SConsis":     (3.5, 3.5, 3.5, 3.5, 3.5),
    "SOnBallD":    (7.0, 7.0, 6.0, 2.25, 2.0),
    "SQuick":      (7.0, 4.0, 3.0, 1.5, 0.5),
    "SStrength":   (2.0, 2.5, 3.0, 3.5, 4.0),
    "SPstFdaway":  (0.25, 0.25, 0.5, 1.0, 1.0),
    "SPstHook":    (0.25, 0.25, 0.5, 1.0, 1.0),
}

_2K14_OVR_POST_BAND_FIELDS = {"SPstFdaway", "SPstHook"}


def _round_positive(value):
    """Nearest whole number for non-negative game ratings/overall values."""
    return int(math.floor(float(value) + 0.5))


def _2k14_post_band(value):
    value = _round_positive(value)
    if value <= 40:
        return 25
    if value <= 60:
        return 50
    if value <= 80:
        return 75
    return 99


def calc_2k14_overall(pl):
    """Reconstructed NBA 2K14 overall.

    Returns (stored, Overall_I). The source ratings are rounded to whole
    numbers first. Overall_I is stored + 1.
    """
    try:
        pos = int(_field_value(pl, "Pos"))
        if pos < 0 or pos > 4:
            return None
        height_cm = float(_field_value(pl, "Height"))
    except Exception:
        return None

    score = 0.0
    try:
        for field, weights in _2K14_OVR_WEIGHTS.items():
            raw = _field_value(pl, field)
            rating = (
                _2k14_post_band(raw)
                if field in _2K14_OVR_POST_BAND_FIELDS
                else _round_positive(raw)
            )
            score += float(weights[pos]) * rating
    except Exception:
        # Keep future/non-2K14 schemas compatible with the old fallback path.
        return None

    height_score = (height_cm / 2.54) * _2K14_OVR_HEIGHT_WEIGHT[pos]
    normalized = 40.0 + 59.0 * (
        ((score + height_score) / 100.0) - _2K14_OVR_LO[pos]
    ) / (_2K14_OVR_HI[pos] - _2K14_OVR_LO[pos])

    stored = _round_positive(max(0.0, min(99.0, 0.99 * normalized)))
    stored = max(0, min(99, stored))
    return stored, stored + 1


def estimate_2k14_style_overall(pl):
    """Return reconstructed 2K14 Overall_I for Live profile calibration."""
    result = calc_2k14_overall(pl)
    if result is None:
        return None
    _stored, overall_i = result
    return float(overall_i)


def _native_overall_from_attributes(attributes, position, is2005):
    result = calc_overall_2005(attributes, position) if is2005 else calc_overall_06(attributes, position)
    return int(result[0])


def _scaled_profile_candidate(attributes, factor, is2005):
    out = list(attributes)
    for idx in _PROFILE_SCALE_INDICES:
        out[idx] = int(round(max(0.0, min(99.0, float(attributes[idx]) * factor))))

    # Shoot range is derived from the possibly-adjusted 3PT rating.
    out[17] = calc_shoot_range(out[1]) if is2005 else calc_shoot_range_06(out[1])
    return out


def rebalance_live_profile(attributes, pl, is2005):
    """Scale Live ability ratings toward the source profile's 2K14 value.

    The native Live overall calculation itself is untouched.

    A conservative 0.85..1.25 factor bound prevents one unusual source record
    from exploding or collapsing the entire Live profile.
    """
    target = estimate_2k14_style_overall(pl)
    if target is None:
        return list(attributes), 1.0, None

    position = -int(_field_value(pl, "Pos")) + 4

    best = None
    # 0.0025 steps: deterministic, cheap for roster-sized conversions, and
    # fine-grained enough that the rounded native Live overall usually lands
    # directly on the estimated target.
    for step in range(161):
        factor = 0.85 + step * 0.0025
        candidate = _scaled_profile_candidate(attributes, factor, is2005)
        overall = _native_overall_from_attributes(candidate, position, is2005)
        error = abs(float(overall) - float(target))

        # Prefer a factor closer to 1.0 when two candidates hit equally well.
        key = (error, abs(factor - 1.0))
        if best is None or key < best[0]:
            best = (key, candidate, factor, overall)

    return best[1], best[2], target


def calc_attributes(record, is2005):
    """v1.8: 2K14 production conversion + native NBA Live 06 derived fields/FSS."""
    pl = record[1]
    attributes = []

    fgpbase = calibrated_rating(pl, "FGPBASE", is2005)
    attributes.append(fgpbase)

    threeptbas = calibrated_rating(pl, "THREEPTBAS", is2005)
    attributes.append(threeptbas)

    ftpbase = int(round(_field_value(pl, "SShtFT")))
    attributes.append(max(0, min(99, ftpbase)))

    dnkability = calibrated_rating(pl, "DNKABILITY", is2005)
    attributes.append(dnkability)
    attributes.append(calibrated_rating(pl, "STLABILITY", is2005))
    attributes.append(calibrated_rating(pl, "BLKABILITY", is2005))
    attributes.append(calibrated_rating(pl, "OREABILITY", is2005))
    attributes.append(calibrated_rating(pl, "DREABILITY", is2005))
    attributes.append(calibrated_rating(pl, "BALABILITY", is2005))
    attributes.append(calibrated_rating(pl, "OFFABILITY", is2005))
    attributes.append(calibrated_rating(pl, "DEFABILITY", is2005))

    speed = calibrated_rating(pl, "SPEED", is2005)
    quick = calibrated_rating(pl, "QUICK", is2005)
    jump = calibrated_rating(pl, "JUMP", is2005)
    dribble = calibrated_rating(pl, "DRIBBLE", is2005)
    attributes.extend([speed, quick, jump, dribble])

    attributes.append(calibrated_rating(pl, "DSTRENGTH", is2005))
    attributes.append(calibrated_rating(pl, "DHARDY", is2005))

    attributes.append(calc_shoot_range(threeptbas) if is2005 else calc_shoot_range_06(threeptbas))
    attributes.append(calibrated_rating(pl, "FATIGUE", is2005))

    insidesc = calibrated_rating(pl, "INSIDESC", is2005)
    attributes.append(insidesc)

    if is2005:
        attributes.append(_three_point_attempt_tendency(pl))
    else:
        attributes.append(calc_threeptatt_06(threeptbas))
    primacy = int(round(_field_value(pl, "TTouches", 0)))
    attributes.append(max(0, min(100, primacy)))

    # This is the v1.3 change: adjust the ability profile, not the Live
    # overall formula.
    attributes, _profile_factor, _estimated_2k_ovr = rebalance_live_profile(
        attributes, pl, is2005
    )

    if not is2005:
        attributes[17] = calc_shoot_range_06(attributes[1])
        attributes[20] = calc_threeptatt_06(attributes[1])

    position = -int(_field_value(pl, "Pos")) + 4
    attributes_new = calc_overall_2005(attributes, position) if is2005 else calc_overall_06(attributes, position)

    height = int(_field_value(pl, "Height") / 2.54)
    attributes_new.append(calc_scorearea(height, attributes[14], attributes[1], attributes[19]))
    return attributes_new

