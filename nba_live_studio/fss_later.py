# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path

CATEGORIES = ('HF','PM','PW','SCO','SCI','SH','STO','STI')
BITS = (4,1,32,2,64,8,16,128)
FIELDS = ('FGPBASE','THREEPTBAS','FTPBASE','INSIDESC','DNKABILITY','STLABILITY',
          'BLKABILITY','DEFABILITY','DREABILITY','DREABILITY','BALABILITY',
          'OFFABILITY','DRIBBLE','QUICK','JUMP','DSTRENGTH','SPEED','FATIGUE','DHARDY')
DEFAULTS = (
    (11,21,23,80,80,75,50,90,100,100,59,43),
    (17,18,19,80,80,80,50,70,90,95,100,40),
    (11,22,25,80,80,80,100,100,88,72,50,45),
    (7,18,19,75,80,80,50,75,100,100,100,35),
    (7,18,10,75,80,80,100,95,95,85,65,33),
    (8,7,9,80,80,80,50,75,100,100,100,30),
    (12,20,14,70,75,75,50,70,100,100,100,35),
    (13,14,16,75,75,75,100,100,88,70,55,30),
)


def rules(root):
    if not root:
        return DEFAULTS
    data = (Path(root)/'tuning'/'plyrevol.bin').read_bytes()
    if len(data) != 832:
        raise ValueError('Expected 832 bytes in plyrevol.bin')
    rows = tuple(tuple(data[i:i+12]) for i in range(609,705,12))
    for row in rows:
        if any(not 7 <= n <= 25 for n in row[:3]) or any(not 1 <= n <= 98 for n in row[3:6]) or max(row[6:11]) > 100:
            raise ValueError('Unsupported FSS rule in plyrevol.bin')
    return rows


def score(row, pos, ratings):
    pairs = [(ratings[FIELDS[i-7]], limit) for i,limit in zip(row[:3],row[3:6])]
    missed = [(limit-value,limit) for value,limit in pairs if value < limit]
    weight = row[6+pos]
    if missed:
        deficit = sum(n for n,_ in missed)*(200-weight)//100
        return -min(100,deficit*100//sum(limit for _,limit in missed))
    surplus = sum(value-limit+1 for value,limit in pairs)
    return (surplus*weight//100)*100//sum(99-limit for _,limit in pairs)


def calculate(p, index, rows=DEFAULTS):
    pos = p.integer(index,'POSITION',None)
    ratings = {FIELDS[n-7]:p.integer(index,FIELDS[n-7],None) for row in rows for n in row[:3]}
    if pos not in range(5) or None in ratings.values():
        return {}
    scores = [score(row,pos,ratings) for row in rows]
    valid = sum(bit for bit,s,row in zip(BITS,scores,rows) if s >= row[-1])
    old = p.integer(index,'SUPERSTAR')
    active = 0
    for group in (range(6),range(6,8)):
        chosen = next((i for i in reversed(group) if old & BITS[i]),None)
        if chosen is None or not valid & BITS[chosen]:
            chosen = max(group,key=scores.__getitem__)
            if scores[chosen] < 1:
                continue
        active |= valid & BITS[chosen]
    return dict({'SSTAR_'+k:s for k,s in zip(CATEGORIES,scores)},VALIDSSTAR=valid,SUPERSTAR=active)


def base_tier(mask, bit, value):
    # The gameplay record stores each signed score in one byte.
    if mask is None:
        return 'Unknown'
    if mask & bit:
        return 'Superstar'
    if value is None:
        return 'Unknown'
    return 'Star' if 0 < (value & 255) < 128 else 'None'


def original_defense_08(p, index):
    # Empirical Origdb comparison only. Never use this for native edit writes.
    pos = p.integer(index, 'POSITION', None)
    if pos not in range(5):
        return {}
    result = {}
    for key, limits, row in zip(('STO','STI'), ((75,80,80),(80,80,80)), DEFAULTS[6:]):
        ratings = {FIELDS[n-7]:p.integer(index,FIELDS[n-7],None) for n in row[:3]}
        if None not in ratings.values():
            result[key] = max(-99, score(row[:3]+limits+row[6:],pos,ratings))
    return result
