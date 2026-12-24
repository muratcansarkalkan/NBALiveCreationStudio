# SPDX-License-Identifier: GPL-3.0-only
import math
import struct
from pathlib import Path

from .dbf import DbfTable

TABLES = ('offdefinit.dbf', 'offdeflist.dbf')
RATINGS = ('FGPBASE THREEPTBAS FTPBASE INSIDESC OREABILITY JUMP DSTRENGTH QUICK '
           'BALABILITY DRIBBLE OFFABILITY DREABILITY STLABILITY BLKABILITY '
           'DEFABILITY PRIMACY SPEED DHARDY DNKABILITY FATIGUE').split()
WEIGHTS = ('FG THREE FT INS_SC OFF_REB JUMP STRENGTH QUICK PASS DRIBBLE OFF_AWARE '
           'DEF_REB STEAL BLOCK DEF_AWARE PRIMACY SPEED HARDINESS DUNKING FATIGUE').split()


def single(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def tables(roster):
    if any(name in roster.tables for name in TABLES):
        if not all(name in roster.tables for name in TABLES):
            raise ValueError('The roster needs both offdefinit.dbf and offdeflist.dbf.')
        return roster.tables[TABLES[0]], roster.tables[TABLES[1]], 'Open roster'
    if not roster.game_dir:
        raise ValueError('Choose the 2005 game folder to use its database/Origdb tables.')
    folder = Path(roster.game_dir) / 'database' / 'Origdb'
    return DbfTable.load(folder/TABLES[0]), DbfTable.load(folder/TABLES[1]), str(folder)


def calculate(players, row, weights, limits):
    pos = players.integer(row, 'POSITION', None)
    if pos not in range(5):
        raise ValueError('POSITION must be 0 to 4.')
    if len(weights) != 10 or len(limits) != 18:
        raise ValueError('Expected 10 position profiles and 18 threshold rows.')
    values = [players.integer(row, field, None) for field in RATINGS]
    if None in values:
        raise ValueError('Missing or invalid rating ' + RATINGS[values.index(None)])
    result = {}
    for side, key, index in [('Offense','OFF',pos), ('Defense','DEF',pos+5)]:
        parts = []
        for name, rating, column in zip(RATINGS, values, WEIGHTS):
            weight = single(float(weights.value(index, column)))
            if not math.isfinite(weight):
                raise ValueError('Invalid weight for ' + column)
            # Native FMUL -> float32 store -> FISTP with nearest-even rounding.
            parts.append((name, rating, weight, round(single(rating * weight))))
        total = sum(part[3] for part in parts)
        boundaries = [int(limits.value(i, key+'_VALUE')) for i in range(18)]
        tier = next((i for i, threshold in enumerate(boundaries) if total < threshold), 18)
        result[key] = (total, tier, parts)
    return result


def describe_trade(roster, row):
    p = roster.tables['players.dbf']
    lines = ['TRADE VALUES (2005)']
    try:
        weights, limits, source = tables(roster)
        results = calculate(p, row, weights, limits)
        lines.extend([source + ' / offdefinit.dbf + offdeflist.dbf',
                      'Emulated game initialization: nearest-even rounding per rating.'])
        details = []
        for key, label in [('OFF','Offense'), ('DEF','Defense')]:
            total, tier, parts = results[key]
            raw = p.value(row,'RAW'+key+'VAL') or 'unset'
            stored = p.value(row,key+'VALUE') or 'unset'
            lines.append(f'{label}: calculated {total} (tier {tier}), stored {raw} (tier {stored})')
            details.append(label + ' contributions')
            details.extend(f'  {name}: {rating} x {weight:g} = {points} rounded'
                           for name,rating,weight,points in parts if weight)
        lines.append('Original rosters can contain zero placeholders.')
        return lines, details
    except (ValueError, OSError, OverflowError, KeyError, IndexError) as exc:
        return lines + [f'Cannot calculate trade values: {exc}'], []
