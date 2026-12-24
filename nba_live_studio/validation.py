# SPDX-License-Identifier: GPL-3.0-only
"""Read-only cross-table validation. Missing optional lookups are not guessed."""
import csv
from collections import Counter
from pathlib import Path

def validate(roster):
    tables=roster.tables;issues=[]
    def active(t,r):return t.value(r,'DELETED')!='True'
    def ids(name,field,include_removed=False):
        t=tables.get(name)
        return {t.integer(r,field) for r in range(len(t)) if include_removed or active(t,r)} if t is not None and t.has(field) else set()
    def unique(name,field,allow_special_team_duplicate=False):
        t=tables.get(name)
        if t is None or not t.has(field):return
        seen={}
        for r in range(len(t)):
            raw=t.value(r,field)
            try:identity=int(raw)
            except ValueError:issues.append(f'{name} row {r+1}: invalid {field}={raw!r}');continue
            if identity in seen:
                first=seen[identity]
                allowed=allow_special_team_duplicate and t.has('TEAM') and (t.integer(first,'TEAM') in selections or t.integer(r,'TEAM') in selections)
                if not allowed:issues.append(f'{name}: duplicate {field} {identity}')
            else:seen[identity]=r
    def foreign(name,field,allowed,available=True,sentinels=()):
        t=tables.get(name)
        if t is None or not t.has(field) or not available:return
        for r in range(len(t)):
            if not active(t,r):continue
            raw=t.value(r,field)
            if not raw:
                if field in ('TEAM','PLAYERID'):issues.append(f'{name} row {r+1}: missing {field}')
                continue
            try:identity=int(raw)
            except ValueError:issues.append(f'{name} row {r+1}: invalid {field}={raw!r}');continue
            if identity not in allowed and identity not in sentinels:issues.append(f'{name} row {r+1}: unknown {field} {identity}')
    p=tables['players.dbf'];a=tables.get('appearance.dbf');teams=ids('teams.dbf','TEAMNUM');players=ids('players.dbf','PLAYERID');all_players=ids('players.dbf','PLAYERID',True)
    for name,field in [('players.dbf','PLAYERID'),('appearance.dbf','APPEARID'),('teams.dbf','TEAMNUM'),('teamgear.dbf','ID')]:unique(name,field)
    # A coach can have a second assignment on a national team with an ordered lineup.
    special=tables.get('teams.dbf')
    selections={special.integer(i,'TEAMNUM') for i in range(len(special)) if special.integer(i,'TEAMCODE')!=0} if special is not None else set()
    unique('coaches.dbf','COACHID',True)
    if roster.game=='08':unique('career.dbf','ID')
    foreign('players.dbf','TEAM',teams,'teams.dbf' in tables)
    foreign('players.dbf','ORIGTEAM',teams,'teams.dbf' in tables,(-1,))
    for field in ('DFLTTEAM','CASH_TEAM'):foreign('players.dbf',field,teams,'teams.dbf' in tables,(-1,))
    for name in ('coaches.dbf','teamgear.dbf'):foreign(name,'TEAM',teams,'teams.dbf' in tables)
    foreign('career.dbf','PLAYERID',players)
    slots={};counts=Counter()
    for r in range(len(p)):
        if not active(p,r):continue
        pid=p.integer(r,'PLAYERID');team=p.integer(r,'TEAM');slot=p.integer(r,'ROSTERPOS');counts[team]+=1
        if not roster._special(team) and p.has('ROSTERPOS'):
            if not 0<=slot<=14:issues.append(f'Player {pid}: invalid roster slot {slot}')
            if (team,slot) in slots:issues.append(f'Team {team}: duplicate slot {slot}')
            slots[team,slot]=pid
    for team,count in counts.items():
        if count>15 and not roster._special(team):issues.append(f'Team {team}: {count} active players exceeds 15 slots')
    if a is None and len(p):issues.append('appearance.dbf is missing; player appearance links cannot be checked')
    if 'teams.dbf' not in tables and len(p):issues.append('teams.dbf is missing; team references cannot be checked')
    if a is not None:
        all_appearance=ids('appearance.dbf','APPEARID',True);appearance=ids('appearance.dbf','APPEARID')
        for pid in all_players-all_appearance:issues.append(f'Player {pid}: missing appearance')
        for pid in all_appearance-all_players:issues.append(f'Orphan appearance {pid}')
        for pid in players-appearance:issues.append(f'Player {pid}: no active appearance')
        for pid in appearance-players:
            if pid in all_players:issues.append(f'Appearance {pid}: player is removed')
        if len(a)!=len(p):issues.append('Player / appearance record counts differ')
        elif [a.integer(r,'APPEARID') for r in range(len(a))]!=[p.integer(r,'PLAYERID') for r in range(len(p))]:issues.append('Player / appearance ID ordering differs')
    def lookup(name,fields):
        t=tables.get(name)
        if t is None:return set(),False
        field=next((f for f in fields if t.has(f)),None)
        return (ids(name,field),True) if field else (set(),False)
    town,has_town=lookup('birthtown.dbf',['ID','BTOWNID']);foreign('players.dbf','BTOWNID',town,has_town)
    states,has_states=lookup('birthstate.dbf',['ID','BSTATEID']);foreign('birthtown.dbf','BSTATEID',states,has_states)
    injuries,has_injury=lookup('injury.dbf',['INJURYID','ID']);foreign('players.dbf','INJURYID',injuries,has_injury,(0,))
    locations,has_locations=lookup('location.dbf',['LOCATIONID','ID'])
    if not has_locations:locations,has_locations=lookup('locations.dbf',['LOCATIONID','ID'])
    foreign('teams.dbf','LOCATIONID',locations,has_locations)
    schools,has_schools=lookup('schools.dbf',['SCHOOLID','SCHOOLNUM','ID'])
    if not has_schools:
        with Path(__file__).with_name('colleges.csv').open(encoding='utf-8-sig',newline='') as source:
            schools={int(row['SCHOOLID']) for row in csv.DictReader(source) if roster.game!='05' or row['IS05'].strip().upper()=='TRUE'}
    foreign('players.dbf','SCHOOLNUM',schools)
    for field,name in [('HOMESHOE','shoesacc.dbf'),('AWAYSHOE','shoesacc.dbf'),('HEADWEAR','headacc.dbf'),('SOCKS','sockacc.dbf'),('EYEWEAR','eyeacc.dbf')]:
        allowed,available=lookup(name,['ID']);foreign('appearance.dbf',field,allowed,available,(-1,0))
    return issues
