# SPDX-License-Identifier: GPL-3.0-only
"""Previewable database operations. Preparation only changes temporary tables."""
from dataclasses import dataclass
import copy
from .dbf import DbfTable,DbfError
from . import calculations as calc, fss_later
from .dunk_packages import automatic_packages, TYPES

@dataclass
class OperationPlan:
    description:str
    snapshots:dict
    replacements:dict
    changes:list
    result:object=None

class Operations:
    def _working_copy(self):
        other=copy.copy(self);other.tables={n:DbfTable(t.bytes(),t.path,t.encoding) for n,t in self.tables.items()};return other
    def _operation_plan(self,working,title,result=None):
        changes=[];replacements={}
        for name,t in working.tables.items():
            old=self.tables[name]
            if t.bytes()==old.bytes():continue
            replacements[name]=t.bytes()
            for r in range(len(t)):
                for f in t.fields:
                    if r>=len(old) or t.raw(r,f.name)!=old.raw(r,f.name):changes.append((name,r,f.name,old.value(r,f.name) if r<len(old) else '(new record)',t.value(r,f.name)))
        return OperationPlan(f'{title}\n{len(changes)} field changes across {len(replacements)} tables.\nUse Save / Save As to write the roster.',{n:t.bytes() for n,t in self.tables.items()},replacements,changes,result)
    def apply_operation(self,plan):
        if set(plan.snapshots)!=set(self.tables) or any(self.tables[n].bytes()!=data for n,data in plan.snapshots.items()):raise DbfError('The roster changed after review; prepare the operation again')
        try:
            for name,data in plan.replacements.items():self.tables[name].restore(data)
        except Exception:
            for name,data in plan.snapshots.items():self.tables[name].restore(data)
            raise
        return plan.result
    def prepare_bulk(self,operation,scope='all',selected=None,team=None,fields=None,delta=0,recalculate=False):
        working=self._working_copy();p=working.tables['players.dbf']
        if scope not in ('player','team','all'):raise DbfError('Unknown operation scope')
        if scope=='player' and (selected is None or not 0<=selected<len(p) or p.value(selected,'DELETED')=='True'):raise DbfError('Select an active player')
        if scope=='team' and team not in self.team_names():raise DbfError('Choose a valid team')
        rows=[r for r in range(len(p)) if p.value(r,'DELETED')!='True' and (scope=='all' or scope=='player' and r==selected or scope=='team' and p.integer(r,'TEAM')==team)]
        if operation.startswith('fss_') and self.game!='06':
            if self.game not in ('07','08') or not all(p.has(f) for f in ['SUPERSTAR','VALIDSSTAR']+['SSTAR_'+k for k in fss_later.CATEGORIES]):
                raise DbfError('Complete FSS fields are required')
        
        if operation=='fss_enable' and (not p.has('SUPERSTAR') or not p.has('VALIDSSTAR')):raise DbfError('SUPERSTAR and VALIDSSTAR are required')
        if operation=='unlock':
            if scope=='player':raise DbfError('Unlock jerseys uses team or all scope')
            gear=working.tables.get('teamgear.dbf')
            if gear is None or not gear.has('ISUNLOCKED'):raise DbfError('teamgear.dbf with ISUNLOCKED is required')
            targets=[r for r in range(len(gear)) if gear.value(r,'DELETED')!='True' and (scope=='all' or gear.integer(r,'TEAM')==team)]
            if not targets:raise DbfError('No active jerseys match this scope')
            for r in targets:gear.set(r,'ISUNLOCKED',True if gear.by_name['ISUNLOCKED'].type=='L' else 1)
            return self._operation_plan(working,f'Unlock {len(targets)} jerseys')
        if not rows:raise DbfError('No active players match this scope')
        targets=list(dict.fromkeys(fields if fields is not None else calc.RATINGS))
        if operation in ('adjust','normalize'):
            if not targets or any(f not in calc.RATINGS or not p.has(f) for f in targets):raise DbfError('Choose supported rating fields present in players.dbf')
            if not -99<=int(delta)<=99:raise DbfError('Rating adjustment must be -99..99')
        packages=None
        derived=operation in ('derived','all','fss_enable') or (operation in ('adjust','normalize') and recalculate)
        skipped=0
        rules=fss_later.rules(self.game_dir) if derived and self.game in ('07','08') and p.has('SSTAR_HF') else None
        if derived and self.game in ('07','08') and any(p.has(f) for _,f,_,_ in TYPES):
            packages=automatic_packages(self.game_dir)
        for r in rows:
            if operation in ('overall','all','derived'):
                working.apply_auto(r,operation,packages=packages,rules=rules)
            elif operation=='fss_disable':
                if not p.has('SUPERSTAR'):raise DbfError('SUPERSTAR is missing')
                p.set(r,'SUPERSTAR',0)
            elif operation=='fss_enable' and self.game in ('07','08'):
                if fss_later.calculate(p,r,rules):
                    working.apply_auto(r,'fss',True,packages=packages,rules=rules)
                else:
                    skipped+=1
            elif operation=='fss_enable':
                info=calc.fss(p,r,False,True)
                for field,value in [('VALIDSSTAR',info['valid']),('SUPERSTAR',info['active'])]:
                    if p.has(field):p.set(r,field,value)
                values=calc.derived(p,working.tables.get('appearance.dbf'),r,working.appearance_row(r))
                if 'DUNKPACK' in values and p.has('DUNKPACK'):p.set(r,'DUNKPACK',values['DUNKPACK'])
                for bit,pack in ((4,19),(32,18),(2,20),(64,21)):
                    if info['active']&bit and p.has('DUNKPACK'):p.set(r,'DUNKPACK',pack);break
            elif operation in ('adjust','normalize'):
                for field in targets:p.set(r,field,max(0,min(99,p.integer(r,field)+(int(delta) if operation=='adjust' else 0))))
                if recalculate:working.apply_auto(r,'all',packages=packages,rules=rules)
            else:raise DbfError('Unknown bulk operation')
        plan=self._operation_plan(working,f'{operation}: {len(rows)} active players; scope {scope}')
        if derived and self.game=='08':
            defense=sum(f in ('SSTAR_STO','SSTAR_STI') for _,_,f,_,_ in plan.changes)
            if defense:
                plan.description=f'08: {defense} defensive score changes. Native edit rules differ from stored roster scores.\n'+plan.description
        if skipped:plan.description+=f'\nSkipped {skipped} incomplete FSS records.'
        if packages is not None:
            fields={field for _,field,_,_ in TYPES}
            count=sum(field in fields for _,_,field,_,_ in plan.changes)
            source=self.game_dir or 'stock 07/08 limits'
            plan.description+=f'\nDunk package replacements: {count} ({source})'
        return plan
    def _next_record_id(self,name,field):
        t=self.tables[name]
        if not t.has(field):raise DbfError(f'{name} has no {field}')
        f=t.by_name[field];ids=[]
        for r in range(t.count):
            at=t.header_len+r*t.record_len+f.offset
            try:ids.append(int(bytes(t._data[at:at+f.length]).strip()))
            except ValueError:pass
        return max(ids+[-1])+1
    def prepare_coach(self,values,source=None):
        if 'coaches.dbf' not in self.tables:raise DbfError('coaches.dbf is required')
        t=self.tables['coaches.dbf'];team=int(values['team'])
        if not t.has('TEAM') or not any(t.has(f) for f in ('FNAME','FIRSTNAME','NAME','LASTNAME')):raise DbfError('Coach TEAM and name fields are required')
        if team not in self.team_names():raise DbfError('Choose a valid team')
        if not str(values.get('first','')).strip() and not str(values.get('last','')).strip():raise DbfError('Enter a coach name')
        h,w=int(values.get('height',78)),int(values.get('weight',220))
        if not 60<=h<=96 or not 100<=w<=450:raise DbfError('Invalid coach height or weight')
        working=self._working_copy();t=working.tables['coaches.dbf'];identity=self._next_record_id('coaches.dbf','COACHID')
        first='FNAME' if t.has('FNAME') else 'FIRSTNAME';last='NAME' if t.has('NAME') else 'LASTNAME'
        overrides={first:str(values.get('first','')).strip(),last:str(values.get('last','')).strip(),'COACHID':identity,'TEAM':team,'HEIGHT':h,'WEIGHT':w,'PLAYERPKG':str(values.get('package','')).strip(),'DELETED':False}
        for field in ('COLOR','BODYTYPE','EYECOLOR','EYEWEAR'):
            from .lookups import COACH_ENUMS
            value=int(values.get(field,0))
            if not 0<=value<len(COACH_ENUMS[field]) and not (source is not None and value==t.integer(source,field)):raise DbfError(f'Invalid coach {field}')
            overrides[field]=value
        row=t.append(overrides,source)
        return self._operation_plan(working,f"{'Duplicate' if source is not None else 'Create'} coach as COACHID {identity}",('coaches.dbf',row))
    def prepare_jersey(self,source,team,shape=None):
        t=self.tables.get('teamgear.dbf')
        if t is None or source is None or not 0<=source<len(t) or t.value(source,'DELETED')=='True':raise DbfError('Choose an active jersey template')
        if team not in self.team_names():raise DbfError('Choose a valid team')
        if not t.has('TEAM') or shape is not None and not t.has('SHPNAME'):raise DbfError('Jersey TEAM and SHPNAME fields are required')
        working=self._working_copy();identity=self._next_record_id('teamgear.dbf','ID');overrides={'ID':identity,'TEAM':team,'DELETED':False}
        if shape is not None:
            if not str(shape).strip():raise DbfError('Enter a shape/asset name')
            overrides['SHPNAME']=str(shape).strip()
        row=working.tables['teamgear.dbf'].append(overrides,source)
        return self._operation_plan(working,f'Add jersey ID {identity} from row {source+1}. Asset references are copied; no game assets are created.',('teamgear.dbf',row))
    def prepare_restore(self,row,team,restore_linked=False):
        p=self.tables['players.dbf']
        if row is None or not 0<=row<len(p) or p.value(row,'DELETED')!='True':raise DbfError('Choose a logically removed player')
        pid=p.integer(row,'PLAYERID')
        if sum(p.integer(i,'PLAYERID')==pid for i in range(len(p)))!=1:raise DbfError('Resolve duplicate PLAYERIDs before restoration')
        if team not in self.team_names():raise DbfError('Choose a valid team')
        a=self.tables.get('appearance.dbf');matches=[i for i in range(len(a)) if a.integer(i,'APPEARID')==pid] if a is not None else []
        if len(matches)!=1:raise DbfError('Restoration requires one matching appearance record')
        slot=p.integer(row,'ROSTERPOS');used={p.integer(i,'ROSTERPOS') for i in range(len(p)) if p.value(i,'DELETED')!='True' and p.integer(i,'TEAM')==team}
        if slot in used or not 0<=slot<=14:slot=self.free_slot(team)
        if slot is None and not self._special(team):raise DbfError('The destination team has no free roster slot')
        working=self._working_copy();wp=working.tables['players.dbf'];wp.set(row,'DELETED',False);wp.set(row,'TEAM',team)
        if slot is not None and wp.has('ROSTERPOS'):wp.set(row,'ROSTERPOS',slot)
        wa=working.tables['appearance.dbf']
        if wa.has('DELETED'):wa.set(matches[0],'DELETED',False)
        if restore_linked:
            for name,t in working.tables.items():
                if name in ('players.dbf','appearance.dbf') or not t.has('PLAYERID') or not t.has('DELETED'):continue
                for i in range(len(t)):
                    if t.integer(i,'PLAYERID')==pid and t.value(i,'DELETED')=='True':t.set(i,'DELETED',False)
        return self._operation_plan(working,f'Restore PLAYERID {pid} to team {team}. Other linked records: {"restore all removed rows for this ID" if restore_linked else "leave unchanged"}.',('players.dbf',row))
    def place_player(self,row,team,slot=None):
        p=self.tables['players.dbf'];snapshot=p.snapshot()
        if not 0<=row<len(p) or p.value(row,'DELETED')=='True':raise DbfError('Choose an active player')
        try:
            if p.integer(row,'TEAM')!=team:self.move_player(row,team)
            if slot is not None and not self._special(team):self.assign_slot(row,slot)
        except Exception:p.restore(snapshot);raise
