# SPDX-License-Identifier: GPL-3.0-only
"""Reviewed, atomic player operations; package JSON never installs game assets."""
import base64
from dataclasses import dataclass
from .dbf import DbfError

FORMAT='NBALiveCreationStudioPlayer'

def identity(value):
    text=str(value).strip()
    if not text.isascii() or not text.isdecimal():raise DbfError('PLAYERID must be a nonnegative integer')
    return int(text)


def schema(table):return [[f.name,f.type,f.length,f.decimals] for f in table.fields]


def record_text(table,record,f):
    value=record[f.offset:f.offset+f.length].decode(table.encoding).replace('\0','')
    if f.type=='C':return value.rstrip(' ')
    if f.type=='L':return 'True' if value.strip().upper()[:1] in ('T','Y') else 'False' if value.strip().upper()[:1] in ('F','N') else ''
    return value.strip()


@dataclass
class PlayerPlan:
    description:str
    snapshots:dict
    appends:list
    updates:list
    player_id:int


class PlayerOperations:
    def reserved_player_ids(self):
        found=set()
        for table in self.tables.values():
            field='APPEARID' if table.has('APPEARID') else 'PLAYERID' if table.has('PLAYERID') else None
            if field:
                f=table.by_name[field]
                # Reserve IDs even in physical tombstones and logically removed records.
                for row in range(table.count):
                    at=table.header_len+row*table.record_len+f.offset
                    try:found.add(int(bytes(table._data[at:at+f.length]).strip()))
                    except ValueError:pass
        return found
    def next_player_id(self):return max(self.reserved_player_ids()|{0})+1
    def export_player(self,row):
        p=self.tables['players.dbf']
        if not 0<=row<len(p):raise DbfError('Select a player')
        pid=p.integer(row,'PLAYERID');ar=self.appearance_row(row)
        if ar is None:raise DbfError('The player has no matching appearance record')
        package={'format':FORMAT,'version':1,'game':self.game,'player':{},'appearance':{},'career':[],'schemas':{},'raw_records':{},'encoding':{}}
        def export(name,rows,key):
            t=self.tables[name];objects=[{f.name:t.value(r,f.name) for f in t.fields} for r in rows]
            package[key]=objects if key=='career' else objects[0]
            package['schemas'][key]=schema(t);package['encoding'][key]=t.encoding
            raw=[base64.b64encode(t.record(r)).decode('ascii') for r in rows];package['raw_records'][key]=raw if key=='career' else raw[0]
        export('players.dbf',[row],'player');export('appearance.dbf',[ar],'appearance')
        career=self.tables.get('career.dbf')
        if career is not None:export('career.dbf',[r for r in range(len(career)) if career.integer(r,'PLAYERID')==pid and career.value(r,'DELETED')!='True'],'career')
        return package
    def check_package(self,package):
        if not isinstance(package,dict) or package.get('format')!=FORMAT:raise DbfError('Not an NBA Live Creation Studio player package')
        if package.get('version',1)!=1:raise DbfError('Unsupported player package version')
        game=str(package.get('game','')).strip().lower().replace('nba live','').strip()
        if game in ('2005','2006','2007','2008'):game=game[2:]
        if game not in ('05','06','07','08') or game!=self.game:raise DbfError('The package must match the selected game; cross-game conversion is not implemented')
        for key in ('player','appearance'):
            if not isinstance(package.get(key),dict) or not package[key]:raise DbfError(f'Package has no valid {key} record')
        career=package.get('career',[])
        if not isinstance(career,list) or len(career)>1000 or any(not isinstance(c,dict) for c in career):raise DbfError('Invalid career record list')
        for key,records in [('player',[package['player']]),('appearance',[package['appearance']]),('career',career)]:
            for record in records:
                if any(not isinstance(k,str) or k!=k.upper() or not isinstance(v,(str,int,float,bool,type(None))) for k,v in record.items()):raise DbfError(f'Invalid {key} field values')
        pid=identity(package['player'].get('PLAYERID',''))
        if identity(package['appearance'].get('APPEARID',''))!=pid:raise DbfError('Package player and appearance IDs do not match')
        for record in career:
            if identity(record.get('PLAYERID',''))!=pid:raise DbfError('Career record belongs to a different player')
        for key in ('schemas','encoding','raw_records'):
            if key in package and not isinstance(package[key],dict):raise DbfError(f'Invalid package {key}')
        return pid
    def prepare_player_import(self,package,team,new_id=None,include_career=True,player_package=None,duplicate=False):
        wanted=self.check_package(package);p=self.tables['players.dbf'];a=self.tables.get('appearance.dbf')
        if a is None or not p.has('PLAYERID') or not a.has('APPEARID'):raise DbfError('Player and appearance ID schemas are required')
        if len(p)!=len(a):raise DbfError('Player and appearance record counts must match')
        if team not in self.team_names():raise DbfError('Select a valid destination team')
        pid=identity(new_id) if new_id is not None else self.next_player_id() if wanted in self.reserved_player_ids() or duplicate else wanted
        if pid in self.reserved_player_ids():raise DbfError(f'PLAYERID {pid} is already used or reserved by a linked record')
        slot=self.free_slot(team)
        if slot is None and not self._special(team):raise DbfError('The destination team has no free roster slot')
        appends=[];notes=[];snapshots={name:t.snapshot() for name,t in self.tables.items() if t.has('PLAYERID') or t.has('APPEARID') or name=='teams.dbf'}
        career_start=None
        def encode(name,key,values,index=None):
            table=self.tables.get(name)
            if table is None:raise DbfError(f'{name} is required to import these records')
            if not table.has('APPEARID' if key=='appearance' else 'PLAYERID'):raise DbfError(f'{name} has no player identity field')
            raw=package.get('raw_records',{}).get(key)
            if index is not None:
                if raw is not None and (not isinstance(raw,list) or len(raw)!=len(package.get('career',[]))):raise DbfError('Invalid raw career records')
                raw=raw[index] if raw is not None else None
            compatible=package.get('schemas',{}).get(key)==schema(table) and package.get('encoding',{}).get(key)==table.encoding
            if compatible and raw is not None:
                try:record=bytearray(base64.b64decode(raw,validate=True))
                except Exception as e:raise DbfError('Invalid encoded DBF record') from e
                if len(record)!=table.record_len or record[0] not in (32,42):raise DbfError('Invalid raw record size or marker')
            else:
                record=bytearray(b' '*table.record_len)
                for f in table.fields:
                    if f.type not in ('N','F','L','C','D'):raise DbfError(f'{name}: cannot initialize unsupported field {f.name} without a matching raw schema')
                    default=0 if f.type in ('N','F') else False if f.type=='L' else ''
                    record[f.offset:f.offset+f.length]=table._encode(f,default)
                missing=[f.name for f in table.fields if f.name not in values]
                if missing:notes.append(f'{name}: {len(missing)} destination fields use schema defaults')
            record[0]=32
            ignored=[k for k in values if not table.has(k)]
            if ignored:notes.append(f'{name}: ignored fields: '+', '.join(ignored))
            for field,value in values.items():
                if not table.has(field):continue
                f=table.by_name[field]
                if compatible and raw is not None and str(value)==record_text(table,record,f):continue
                record[f.offset:f.offset+f.length]=table._encode(f,value)
            overrides={'APPEARID' if key=='appearance' else 'PLAYERID':pid,'DELETED':False}
            if key=='career' and career_start is not None:
                overrides['ID']=career_start+index
            if key=='player':
                overrides.update(TEAM=team)
                if duplicate:overrides['ISCREATED']=True
                if slot is not None:overrides['ROSTERPOS']=slot
                if player_package is not None:overrides['PLAYERPKG']=player_package
            for field,value in overrides.items():
                if table.has(field):
                    f=table.by_name[field];record[f.offset:f.offset+f.length]=table._encode(f,value)
            snapshots[name]=table.snapshot();appends.append((name,bytes(record)))
        encode('players.dbf','player',package['player']);encode('appearance.dbf','appearance',package['appearance'])
        career=package.get('career',[])
        if include_career:
            history=self.tables.get('career.dbf')
            if self.game=='08' and career and history is not None and history.has('ID'):
                career_start=self._next_record_id('career.dbf','ID')
                notes.append(f'New career record IDs start at {career_start}.')
            for i,values in enumerate(career):encode('career.dbf','career',values,i)
        elif career:notes.append(f'{len(career)} career records excluded')
        name=' '.join(str(package['player'].get(k,'')) for k in ('FNAME','NAME')).strip()
        description=f"{'Duplicate' if duplicate else 'Import'} {name}\nPLAYERID {wanted} → {pid}\nTeam: {self.team_names()[team]}\nRoster slot: {slot if slot is not None else 'special team'}\nAppend 1 player, 1 appearance, {len(career) if include_career else 0} career records.\nExisting players will not be overwritten."
        if notes:description+='\n\n'+'\n'.join(dict.fromkeys(notes))
        return PlayerPlan(description,snapshots,appends,[],pid)
    def prepare_player_duplicate(self,row,team,new_id=None,player_package=None,include_career=False):
        return self.prepare_player_import(self.export_player(row),team,new_id,include_career,player_package,True)
    def prepare_player_removal(self,row):
        p=self.tables['players.dbf']
        if not 0<=row<len(p) or p.value(row,'DELETED')=='True':raise DbfError('Select an active player')
        pid=p.integer(row,'PLAYERID');updates=[];snapshots={};notes=[]
        for name,table in self.tables.items():
            field='APPEARID' if name=='appearance.dbf' else 'PLAYERID' if table.has('PLAYERID') else None
            if field is None:continue
            rows=[r for r in range(len(table)) if table.integer(r,field)==pid and table.value(r,'DELETED')!='True']
            if not rows:continue
            if not table.has('DELETED') or table.by_name['DELETED'].type!='L':raise DbfError(f'{name} has {len(rows)} linked records without a logical DELETED flag; removal was not applied')
            snapshots[name]=table.snapshot();updates.extend((name,r) for r in rows);notes.append(f'{name}: {len(rows)} records')
        if sum(name=='players.dbf' for name,r in updates)!=1:raise DbfError('Duplicate PLAYERID; resolve it before removal')
        description=f"Remove {p.value(row,'FNAME')} {p.value(row,'NAME')} (PLAYERID {pid})\n\n"+'\n'.join(notes)+'\n\nMark DELETED=True without repacking DBFs or deleting asset files. The roster slot becomes available. Use Save / Save As to write the changes.'
        return PlayerPlan(description,snapshots,[],updates,pid)
    def apply_player_plan(self,plan):
        for name,snapshot in plan.snapshots.items():
            if self.tables[name].snapshot()!=snapshot:raise DbfError('The roster changed after review; prepare this operation again')
        result=None
        try:
            for name,record in plan.appends:
                row=self.tables[name].append_record(record)
                if name=='players.dbf':result=row
            for name,row in plan.updates:self.tables[name].set(row,'DELETED',True)
        except Exception:
            for name,snapshot in plan.snapshots.items():self.tables[name].restore(snapshot)
            raise
        return result
