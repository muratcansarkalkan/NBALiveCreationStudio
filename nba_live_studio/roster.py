# SPDX-License-Identifier: GPL-3.0-only
from datetime import date, datetime
from pathlib import Path
import os
import re
import shutil
import tempfile
from .dbf import DbfTable, DbfError
from . import calculations as calc, fss_later
from .dunk_packages import Selection, TYPES, automatic_packages
from .player_ops import PlayerOperations
from .operations import Operations


class Roster(PlayerOperations,Operations):
    def __init__(self, folder, game='06', game_dir=None):
        self.game_dir=game_dir
        self.folder=Path(folder)
        self.game=game
        self.tables={}
        for path in sorted(self.folder.iterdir()):
            if path.suffix.lower()=='.dbf':
                key=path.name.lower()
                if key in self.tables:raise DbfError(f'Duplicate table name: {path.name}')
                self.tables[key]=DbfTable.load(path)
        if 'players.dbf' not in self.tables:raise DbfError('Select a folder containing players.dbf')
        # Protect the complete 08 shooting schema when opened under an older profile.
        p=self.tables['players.dbf']
        if all(p.has(f) for f in ('GOTOMOVE','SIGSHT1','GTMHOTSPOT','HOTSPOT_0','HOTSPOT_13')):
            self.game='08'

    @property
    def dirty(self):return any(t.dirty for t in self.tables.values())

    def team_names(self):
        t=self.tables.get('teams.dbf')
        if t is None:return {}
        result={}
        for i in range(len(t)):
            city,name=t.value(i,'CITYNAME'),t.value(i,'TEAMNAME')
            label=f'{city} {name}'.strip()
            if self.game=='08' and city==name and name.startswith('$TXT_SCHOOL_'):
                country=name.removeprefix('$TXT_SCHOOL_').replace('_',' ')
                label=country if country=='USA' else country.title()
            identity=t.integer(i,'TEAMNUM')
            result[identity]=label or t.value(i,'TEAMABR4') or str(identity)
        return result

    def filter_teams(self,key):
        names=self.team_names()
        table=self.tables[key]
        if self.game=='08' and table.has('TEAM'):
            for row in range(len(table)):
                try:identity=int(table.value(row,'TEAM'))
                except ValueError:continue
                names.setdefault(identity,'Missing team record')
        return names

    def appearance_row(self, row):
        p=self.tables['players.dbf'];a=self.tables.get('appearance.dbf')
        if a is None:return None
        player=p.integer(row,'PLAYERID')
        return next((i for i in range(len(a)) if a.integer(i,'APPEARID')==player),None)

    def _special(self, team):
        t=self.tables.get('teams.dbf')
        # 08 Team adidas and FIBA selections have distinct ordered lineups.
        ordered=(0,13,14) if self.game=='08' else (0,)
        return t is not None and any(t.integer(i,'TEAMNUM')==team and t.integer(i,'TEAMCODE') not in ordered for i in range(len(t)))

    def free_slot(self, team, ignore=None):
        p=self.tables['players.dbf']
        used={p.integer(i,'ROSTERPOS') for i in range(len(p)) if i!=ignore and p.value(i,'DELETED')!='True' and p.integer(i,'TEAM')==team}
        return next((i for i in range(15) if i not in used),None)

    def _package_changes(self, row, ar, packages=None, fresh=False):
        p=self.tables['players.dbf']
        a=self.tables.get('appearance.dbf')
        if self.game not in ('07','08') or ar is None or a is None:
            return {}
        if not any(p.has(field) for _,field,_,_ in TYPES):
            return {}
        # An incomplete record cannot establish that a saved choice is invalid.
        if any(t.integer(i,f,None) is None for t,i,f in
               ((a,ar,'HEIGHT'),(a,ar,'WEIGHT'),(p,row,'DNKABILITY'))):
            return {}
        if packages is None:
            packages=automatic_packages(self.game_dir)
        selection=Selection(self,row,packages,ar)
        current=selection.original.copy()
        if fresh:
            # DbfTable.append initializes numeric fields to zero. A new player
            # has no prior choice, whereas an existing package 0 can be valid.
            current['DUNKPACK']=None
        return selection.repair(current)

    def later_fss(self,row,rows=None,activate=True,required=False):
        p=self.tables['players.dbf']
        fields=['SSTAR_'+k for k in fss_later.CATEGORIES]+['VALIDSSTAR','SUPERSTAR']
        values={}
        if all(p.has(f) for f in fields):
            values=fss_later.calculate(p,row,rows or fss_later.rules(self.game_dir))
        if not values:
            if required:raise DbfError('Complete FSS fields, position and ratings are required.')
            return
        if not activate:values['SUPERSTAR']=0
        for field,value in values.items():
            # Native -100 cannot fit stock three-character DBF columns.
            if field.startswith('SSTAR_') and p.by_name[field].length==3:
                value=max(-99,value)
            if p.integer(row,field,None)!=value:p.set(row,field,value)

    def apply_auto(self, row, mode='all', force=False, *, packages=None, rules=None):
        p=self.tables['players.dbf'];a=self.tables.get('appearance.dbf');ar=self.appearance_row(row)
        if self.game not in ('05','06','07','08'):raise DbfError(f'Unsupported game {self.game}')
        if mode=='overall':values={'OVERALLRTG':calc.overall(p,row,self.game)}
        elif mode=='fss' and self.game in ('07','08'):
            values={}
        elif mode=='fss':
            if self.game!='06':raise DbfError('FSS calculations are available for Live 06')
            info=calc.fss(p,row,True,force);values=dict(SUPERSTAR=info['active'],VALIDSSTAR=info['valid'])
            for bit,pack in [(4,19),(32,18),(2,20),(64,21)]:
                if info['active']&bit:values['DUNKPACK']=pack;break
        else:
            if mode=='derived':
                values=calc.derived(p,a,row,ar,self.game)
            else:
                values=calc.all_values(self.game,p,a,row,ar,True,force)
        snapshot=p.snapshot()
        try:
            if mode!='overall':
                if self.game in ('07','08'):
                    self.later_fss(row,rules,force or bool(p.integer(row,'SUPERSTAR')),mode=='fss')
                values.update(self._package_changes(row,ar,packages))
            for field,value in values.items():
                if p.has(field):p.set(row,field,value)
        except Exception:
            p.restore(snapshot);raise

    def create_player(self, values, source=None):
        p=self.tables['players.dbf'];a=self.tables.get('appearance.dbf')
        if a is None or not p.has('PLAYERID') or not a.has('APPEARID'):raise DbfError('Player and appearance ID schemas are required')
        if len(p)!=len(a):raise DbfError('Player and appearance record counts must match')
        if not str(values.get('first','')).strip() and not str(values.get('last','')).strip():raise DbfError('Enter a player name')
        team=int(values['team']);position=int(values['position']);rating=int(values.get('rating',50))
        height=int(values.get('height',78));weight=int(values.get('weight',220));number=int(values.get('number',0))
        if team not in self.team_names():raise DbfError('Select a valid destination team')
        if not 0<=position<=4 or not 0<=rating<=99 or not 0<=number<=99 or not 60<=height<=96 or not 100<=weight<=450:raise DbfError('Invalid rating, position, number, height or weight')
        slot=self.free_slot(team)
        if slot is None and not self._special(team):raise DbfError('The destination team has no free roster slot')
        ar=self.appearance_row(source) if source is not None else None
        if source is not None and ar is None:raise DbfError('The template has no matching appearance record')
        player_id=self.next_player_id()
        birth=values.get('birth',date(1985,1,1))
        if not isinstance(birth,date):birth=date.fromisoformat(str(birth))
        pov=dict(PLAYERID=player_id,FNAME=str(values['first']).strip(),NAME=str(values['last']).strip(),TEAM=team,ORIGTEAM=team,DFLTTEAM=team,CASH_TEAM=team,POSITION=position,NUMBER=number,BIRTHDATE=int(birth.strftime('%Y%m%d')),HAND=int(values.get('hand',0)),PLAYERPKG=str(values.get('package','')).strip()[:7].upper(),ISPLAYABLE=True,ISCREATED=True,DELETED=False,ISGENERATE=False,ISHISTORIC=False,ISORIGSS=False,SUPERSTAR=0,VALIDSSTAR=0)
        if slot is not None:pov['ROSTERPOS']=slot
        if source is None:
            pov.update({f:rating for f in calc.RATINGS});pov['POSITION2']=position
        for f in ['CASH_YEAR','CASH_TOTAL','CASH_RAISE','YEARS_LONG','YEARS_LEFT','PREF_LEN','MIN_TARGET','ISMINIMUM','YEARSEXP','RAWOFFVAL','RAWDEFVAL','OFFVALUE','DEFVALUE','LOWBALLED','ROOKVALUE','ROOKIERANK','ROOKIERNK2','BIRDRIGHTS','CASHRESIGN','SCRATCH1','SCRATCH2','SCRATCH3','INJURYID','INJURYDATE','RECOVRDATE']:pov[f]=0
        if self.game=='08':pov.update(CPTHREEAT=0,CASHYR_EXP=0)
        stat=re.compile(r'^(?:CS|CP|S|P)(?:GAMES|GSTART|MINUTES|FGMAD|FGATT|THREEMAD|THREEATT|FTMAD|FTATT|OFFREB|DEFREB|ASSISTS|STEALS|BLOCKS|TURNOVER|PERFOUL|EJECT|EJECTIONS)$')
        for f in p.fields:
            if stat.match(f.name.upper()):pov[f.name]=0
        aov=dict(APPEARID=player_id,HEIGHT=height,WEIGHT=weight,DELETED=False,FACEID=-1)
        if self.game=='05':aov['ID7']=(re.sub('[^A-Z]','',str(values['first']).upper())[:2]+re.sub('[^A-Z]','',str(values['last']).upper())[:5])[:7]
        if self.game in ('06','07','08'):
            season_year={'06':2005,'07':2006,'08':2007}[self.game]
            aov['AGE']=max(0,season_year-birth.year-((10,1)<(birth.month,birth.day)))
        ps,aps=p.snapshot(),a.snapshot()
        try:
            row=p.append(pov,source);new_ar=a.append(aov,ar)
            calculated=calc.all_values(self.game,p,a,row,new_ar,False,bool(values.get('fss',True)))
            if self.game in ('07','08') and not p.has('POSITION'):
                # A partial custom schema without position cannot use positional weights.
                calculated.pop('OVERALLRTG',None)
                if source is None:calculated['OVERALLRTG']=rating
            if self.game in ('07','08'):
                self.later_fss(row,activate=bool(values.get('fss',True)))
            calculated.update(self._package_changes(row,new_ar,fresh=source is None))
            for field,value in calculated.items():
                if p.has(field):p.set(row,field,value)
        except Exception:
            p.restore(ps);a.restore(aps);raise
        return row

    def move_player(self,row,team,slot=None):
        p=self.tables['players.dbf']
        if team not in self.team_names():raise DbfError('Unknown team')
        if slot is None:slot=self.free_slot(team,row)
        if slot is None and not self._special(team):raise DbfError('Team roster is full')
        if slot is not None and not self._special(team):
            if not 0<=slot<=14:raise DbfError('Roster slot must be 0..14')
            if any(i!=row and p.integer(i,'TEAM')==team and p.integer(i,'ROSTERPOS')==slot for i in range(len(p))):raise DbfError('Roster slot is already occupied')
        snapshot=p.snapshot()
        try:
            p.set(row,'TEAM',team)
            if slot is not None and p.has('ROSTERPOS'):p.set(row,'ROSTERPOS',slot)
        except Exception:p.restore(snapshot);raise

    def assign_slot(self,row,slot):
        p=self.tables['players.dbf'];team=p.integer(row,'TEAM')
        if not p.has('ROSTERPOS'):raise DbfError('ROSTERPOS is required to manage the lineup')
        if self._special(team):raise DbfError('This team does not use a normal 15-player lineup')
        if not 0<=slot<=14:raise DbfError('Roster slot must be 0..14')
        old=p.integer(row,'ROSTERPOS')
        if not 0<=old<=14:raise DbfError('Correct the selected player’s invalid roster slot first')
        occupants=[i for i in range(len(p)) if i!=row and p.value(i,'DELETED')!='True' and p.integer(i,'TEAM')==team and p.integer(i,'ROSTERPOS')==slot]
        if len(occupants)>1 or any(i!=row and p.integer(i,'TEAM')==team and p.integer(i,'ROSTERPOS')==old for i in range(len(p))):raise DbfError('Resolve duplicate roster slots before swapping')
        snapshot=p.snapshot()
        try:
            p.set(row,'ROSTERPOS',slot)
            for other in occupants:p.set(other,'ROSTERPOS',old)
        except Exception:p.restore(snapshot);raise

    def validate(self):
        from .validation import validate
        return validate(self)

    def save(self, destination=None):
        """Stage all changed DBFs, back up originals, roll back on replacement failure."""
        target=Path(destination) if destination else self.folder
        target.mkdir(parents=True,exist_ok=True)
        dirty=[(name,t) for name,t in self.tables.items() if t.dirty or destination is not None]
        if not dirty:return None
        stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup=target/f'StudioBackup-{stamp}'
        stage=Path(tempfile.mkdtemp(prefix='.studio-save-',dir=target))
        replaced=[]
        try:
            for name,t in dirty:
                filename=t.path.name if t.path else name
                with open(stage/filename,'wb') as stream:
                    stream.write(t.bytes());stream.flush();os.fsync(stream.fileno())
                if (target/filename).exists():
                    backup.mkdir(exist_ok=True);shutil.copy2(target/filename,backup/filename)
            # Save As also retains non-DBF companion files at the roster root.
            if destination is not None and target.resolve()!=self.folder.resolve():
                for source in self.folder.iterdir():
                    if source.is_file() and source.suffix.lower()!='.dbf' and not (target/source.name).exists():shutil.copy2(source,target/source.name)
            for name,t in dirty:
                filename=t.path.name if t.path else name
                os.replace(stage/filename,target/filename);replaced.append(filename)
        except Exception:
            for filename in reversed(replaced):
                if (backup/filename).exists():shutil.copy2(backup/filename,target/filename)
                else:(target/filename).unlink(missing_ok=True)
            raise
        finally:shutil.rmtree(stage,ignore_errors=True)
        for name,t in dirty:t.accept_saved(target/(t.path.name if t.path else name))
        self.folder=target
        return backup if backup.exists() else None
