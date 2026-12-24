# SPDX-License-Identifier: GPL-3.0-only
"""Port of the v0.0.36 calculation behavior; no new engine formulas inferred."""
import json
import math
from pathlib import Path

DATA = json.loads(Path(__file__).with_name('calculation_data.json').read_text())
RATINGS = ['FGPBASE','THREEPTBAS','FTPBASE','DNKABILITY','STLABILITY','BLKABILITY','OREABILITY','DREABILITY','BALABILITY','OFFABILITY','DEFABILITY','SPEED','QUICK','JUMP','DRIBBLE','DSTRENGTH','DHARDY','DSHOOTRANG','FATIGUE','INSIDESC','THREEPTATT','PRIMACY']
OFF_BITS = [2,64,32,4,8,1]
DEF_BITS = [16,128]
NAMES = {r[1]:r[0] for r in DATA['fss_rules']}


def rounded(n):
    return math.floor(n+.5) if n>=0 else math.ceil(n-.5)


def overall(table,row,game):
    if game not in ('05','06','07','08'):
        raise ValueError(f'Overall calculation is not verified for NBA Live {game}.')
    pos=max(0,min(4,table.integer(row,'POSITION')))
    weights=DATA['weights'][pos]
    total=sum(table.integer(row,f)*weights[i] for i,f in enumerate(RATINGS) if game=='05' or i!=21)
    value=rounded(33*total/1000) if game=='05' else rounded(total*.01)
    rating=rounded((value-1500)*.00025641025*99) if game=='05' else rounded((value-100)*.06666667)
    return max(0,min(99,rating))


def fss(table,row,preserve=True,force=False):
    pos=max(0,min(4,table.integer(row,'POSITION')))
    scores={}
    valid=0
    for name,bit,off,requirements,weights in DATA['fss_rules']:
        margin=[table.integer(row,f)-minimum for f,minimum in requirements]
        score=(sum(n+1 for n in margin)*weights[pos])//100 if min(margin)>=0 else 0
        scores[bit]=score
        if score>0:valid|=bit
    def best(bits):
        # Original rule order determines ties.
        candidates=[r[1] for r in DATA['fss_rules'] if r[1] in bits]
        winner=max(candidates,key=lambda b:scores[b])
        return winner if scores[winner]>0 else 0
    recommended=best(OFF_BITS)|best(DEF_BITS)
    existing=table.integer(row,'SUPERSTAR')
    if not force and not existing:active=0
    elif not preserve or not existing:active=recommended
    else:
        active=0
        for bits in (OFF_BITS,DEF_BITS):
            mask=sum(bits)
            if existing&mask:
                retained=next((r[1] for r in DATA['fss_rules'] if r[1] in bits and existing&r[1] and valid&r[1]),0)
                active|=retained or best(bits)
    return {'valid':valid,'active':active,'recommended':recommended,'scores':scores}


def dunk_pack(h,d,w):
    if h<72:return (14 if d>=85 else 5) if d>=60 else 1
    if h>=78:
        if h>=83:
            if h>=86:return 4*int(d>30)+2
            if d<=30:return 2
            if d<60:return 11
            if d>=85:return 15 if w<300 else 6
            return 6
        if d<=30:return 2
        if d<50:return 11
        if d<70:return 8
        if d>=85:return 15
        return 6
    if d<=49:return 11
    if d<70:return 14
    if d>=85:return 9
    return 16


def dunk_pack_05(h,d,w):
    # Native PC 2005 routine at 0x4c8f30.
    if h < 72:
        return 2 if d < 30 else 4 if d < 60 else 7 if d < 85 else 11
    if h < 78:
        return 3 if d <= 30 else 5 if d < 50 else 7 if d < 70 else 9 if d < 85 else 11
    if h < 83:
        return 3 if d <= 30 else 6 if d < 50 else 8 if d < 70 else 9 if d < 85 else 12
    if h < 86:
        return 3 if d <= 30 else 13 if d < 60 else 14 if d < 85 else 10 if w < 300 else 15
    return 3 if d <= 30 else 17


def derived(players,appearance,pr,ar,game='06'):
    p=lambda f:players.integer(pr,f)
    th=p('THREEPTBAS')
    shoot=13 if th>0 else 12
    for threshold,value in [(9,15),(19,18),(29,20),(49,23),(59,25)]:
        if th>threshold:shoot=value
    attempt=40 if th>80 else 20 if th>60 else 15 if th>40 else 10 if th>20 else 0
    if appearance is None or ar is None:
        return {} if game == '06' else {'DSHOOTRANG':shoot, 'THREEPTATT':attempt}
    h,w=appearance.integer(ar,'HEIGHT'),appearance.integer(ar,'WEIGHT')
    score=6 if h<=77 and p('DRIBBLE')>=70 else 1
    if h>=78:score=(9 if p('INSIDESC')>=70 else 4) if th<70 else (4 if p('INSIDESC')<70 else 10)
    if h<=77 and p('DRIBBLE')<70:score=2
    if h<=73:style=1 if th>=40 else 3
    elif h<=77:style=(int(th<70)+4) if th>=40 else 6
    elif h<=80:style=(2*int(th<70)+5) if th>=40 else 6
    elif h>83:style=(2*int(th<80)+8) if th>=50 else 9
    else:style=(2*int(th>=70)+6) if th>=40 else 10
    out = dict(DSHOOTRANG=shoot, THREEPTSTY=style, SCOREAREA=score)
    out['THREEPTATT'] = attempt
    if game in ('05','06'):
        out['DUNKPACK'] = (dunk_pack_05 if game == '05' else dunk_pack)(h,p('DNKABILITY'),w)
    return out


def all_values(game,players,appearance,pr,ar,preserve=True,force=False):
    if game not in ('05','06','07','08'):
        raise ValueError(f'Automatic calculations are not verified for NBA Live {game}.')
    out={'OVERALLRTG':overall(players,pr,game)}
    if game=='06':
        out.update(derived(players,appearance,pr,ar,game))
        info=fss(players,pr,preserve,force)
        out.update(SUPERSTAR=info['active'],VALIDSSTAR=info['valid'])
        for bit,pack in [(4,19),(32,18),(2,20),(64,21)]:
            if info['active']&bit:out['DUNKPACK']=pack;break
    else:
        out.update(derived(players,appearance,pr,ar,game))
    return out
