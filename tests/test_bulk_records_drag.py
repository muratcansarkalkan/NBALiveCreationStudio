# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest,struct
from pathlib import Path
from unittest.mock import patch
from PyQt6 import QtWidgets as W,QtCore,QtGui
from nba_live_studio.roster import Roster
from nba_live_studio.dbf import DbfTable,DbfError
from nba_live_studio.ui import MainWindow
from nba_live_studio.operation_dialogs import OperationDialog
from nba_live_studio.lookups import LookupNames,LocalizationCatalog,key_hash
from fixtures import roster_fixture,make_dbf
from test_localization_validation import eng

class BulkRecordTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster');self.r=Roster(self.folder);self.p=self.r.tables['players.dbf'];self.p.set(0,'ROSTERPOS',0)
        self.r.tables['coaches.dbf']=DbfTable(make_dbf([('COACHID','N',4),('FIRSTNAME','C',20),('LASTNAME','C',20),('TEAM','N',4),('HEIGHT','N',3),('WEIGHT','N',3),('COLOR','N',3),('BODYTYPE','N',3),('EYECOLOR','N',3),('EYEWEAR','N',3),('SUIT','N',3),('PLAYERPKG','C',7),('DELETED','L',1)],[dict(COACHID=10,FIRSTNAME='Old',LASTNAME='Coach',TEAM=0,HEIGHT=80,WEIGHT=230,SUIT=9)]))
        self.r.tables['teamgear.dbf']=DbfTable(make_dbf([('ID','N',4),('TEAM','N',4),('SHPNAME','C',8),('ISUNLOCKED','N',1),('AUTOCOLOR','N',8),('DELETED','L',1)],[dict(ID=5,TEAM=0,SHPNAME='home',AUTOCOLOR=123)]))
    def tearDown(self):self.temp.cleanup()
    def snapshot(self):return {n:t.bytes() for n,t in self.r.tables.items()}
    def test_bulk_scope_clamp_and_preview_byte_safety(self):
        self.p.append(dict(PLAYERID=2,TEAM=50,ROSTERPOS=0,FGPBASE=5));before=self.snapshot();plan=self.r.prepare_bulk('adjust','team',team=0,fields=['FGPBASE'],delta=20);self.assertEqual(self.snapshot(),before);self.r.apply_operation(plan);self.assertEqual(self.p.integer(0,'FGPBASE'),99);self.assertEqual(self.p.integer(1,'FGPBASE'),5)
        plan=self.r.prepare_bulk('adjust','all',fields=['FGPBASE'],delta=-99);self.r.apply_operation(plan);self.assertEqual([self.p.integer(i,'FGPBASE') for i in range(2)],[0,0])
    def test_bulk_normalize_overall_and_fss_disable(self):
        self.p.set(0,'FGPBASE',120);self.r.apply_operation(self.r.prepare_bulk('normalize',fields=['FGPBASE']));self.assertEqual(self.p.integer(0,'FGPBASE'),99);self.r.apply_operation(self.r.prepare_bulk('overall'));self.assertTrue(0<=self.p.integer(0,'OVERALLRTG')<=99);self.p.set(0,'SUPERSTAR',8);self.p.set(0,'VALIDSSTAR',127);self.r.apply_operation(self.r.prepare_bulk('fss_disable'));self.assertEqual(self.p.integer(0,'SUPERSTAR'),0);self.assertEqual(self.p.integer(0,'VALIDSSTAR'),127)
        self.r.game='05'
        with self.assertRaises(DbfError):self.r.prepare_bulk('fss_enable')
    def test_bulk_recommended_fss_and_deleted_rows_ignored(self):
        for f in __import__('nba_live_studio.calculations',fromlist=['RATINGS']).RATINGS:
            if self.p.has(f):self.p.set(0,f,99)
        self.r.apply_operation(self.r.prepare_bulk('fss_enable'));self.assertGreater(self.p.integer(0,'VALIDSSTAR'),0);self.assertGreater(self.p.integer(0,'SUPERSTAR'),0)
    def test_unlock_scoped_jerseys_and_stale_plan_rejected(self):
        gear=self.r.tables['teamgear.dbf'];gear.append(dict(ID=6,TEAM=50,SHPNAME='away'));plan=self.r.prepare_bulk('unlock','team',team=0);self.r.apply_operation(plan);self.assertEqual(gear.integer(0,'ISUNLOCKED'),1);self.assertEqual(gear.integer(1,'ISUNLOCKED'),0)
        plan=self.r.prepare_bulk('overall');self.p.set(0,'NAME','Changed')
        with self.assertRaises(DbfError):self.r.apply_operation(plan)
    def test_coach_zero_template_and_reserved_ids(self):
        values=dict(first='New',last='Coach',team=50,height=75,weight=200);before=self.snapshot();plan=self.r.prepare_coach(values);self.assertEqual(self.snapshot(),before);key,row=self.r.apply_operation(plan);coach=self.r.tables[key];self.assertEqual(coach.integer(row,'COACHID'),11);self.assertEqual(coach.integer(row,'SUIT'),0);self.assertEqual(coach.value(row,'FIRSTNAME'),'New')
        key,row=self.r.apply_operation(self.r.prepare_coach(values,0));self.assertEqual(self.r.tables[key].integer(row,'SUIT'),9)
    def test_jersey_template_copies_unknown_settings_unique_id_and_save(self):
        gear=self.r.tables['teamgear.dbf'];before=self.snapshot();plan=self.r.prepare_jersey(0,50,'serd');self.assertEqual(self.snapshot(),before);key,row=self.r.apply_operation(plan);self.assertEqual(gear.integer(row,'ID'),6);self.assertEqual(gear.integer(row,'TEAM'),50);self.assertEqual(gear.integer(row,'AUTOCOLOR'),123);self.assertEqual(gear.value(row,'SHPNAME'),'serd');self.r.save(self.folder);loaded=Roster(self.folder);self.assertEqual(loaded.tables[key].value(row,'SHPNAME'),'serd')
    def test_creation_overflow_has_no_partial_change(self):
        before=self.snapshot()
        with self.assertRaises(DbfError):self.r.prepare_coach(dict(first='N'*80,last='C',team=0,height=78,weight=220))
        with self.assertRaises(DbfError):self.r.prepare_jersey(0,0,'longer_than_eight')
        self.assertEqual(self.snapshot(),before)
    def removed_player(self):
        fields=[(f.name,f.type,f.length,f.decimals) for f in self.p.fields]
        if not self.p.has('DELETED'):fields.append(('DELETED','L',1))
        self.p=DbfTable(make_dbf(fields,[dict(PLAYERID=1,FNAME='Removed',NAME='Player',TEAM=0,ROSTERPOS=0,DELETED=True)]));self.r.tables['players.dbf']=self.p;self.r.tables['appearance.dbf']=DbfTable(make_dbf([('APPEARID','N',4),('DELETED','L',1)],[dict(APPEARID=1,DELETED=True)]));self.r.tables['career.dbf']=DbfTable(make_dbf([('PLAYERID','N',4),('DELETED','L',1)],[dict(PLAYERID=1,DELETED=True)]))
    def test_restore_player_appearance_and_history_opt_in(self):
        self.removed_player();self.p.append(dict(PLAYERID=2,TEAM=0,ROSTERPOS=0));before=self.snapshot();plan=self.r.prepare_restore(0,0);self.assertEqual(self.snapshot(),before);self.r.apply_operation(plan);self.assertEqual(self.p.integer(0,'ROSTERPOS'),1);self.assertEqual(self.p.value(0,'DELETED'),'False');self.assertEqual(self.r.tables['appearance.dbf'].value(0,'DELETED'),'False');self.assertEqual(self.r.tables['career.dbf'].value(0,'DELETED'),'True')
        self.p.set(0,'DELETED',True);self.r.apply_operation(self.r.prepare_restore(0,50,True));self.assertEqual(self.r.tables['career.dbf'].value(0,'DELETED'),'False')
    def test_restore_failure_rolls_back_all_replacements(self):
        self.removed_player();plan=self.r.prepare_restore(0,0,True);before=self.snapshot();a=self.r.tables['players.dbf'];original=a.restore;calls=[]
        def fail_once(data):
            calls.append(1)
            if len(calls)==1:raise OSError('injected replacement failure')
            return original(data)
        with patch.object(a,'restore',side_effect=fail_once):
            with self.assertRaises(OSError):self.r.apply_operation(plan)
        self.assertEqual(self.snapshot(),before)
    def test_cross_team_court_drop_swaps_into_free_slot_and_full_rejection(self):
        row=self.p.append(dict(PLAYERID=2,TEAM=50,ROSTERPOS=0));self.r.place_player(row,0,0);self.assertEqual(self.p.integer(row,'TEAM'),0);self.assertEqual(self.p.integer(row,'ROSTERPOS'),0);self.assertEqual(self.p.integer(0,'ROSTERPOS'),1)
        for i in range(2,15):self.p.append(dict(PLAYERID=i+1,TEAM=0,ROSTERPOS=i))
        source=self.p.append(dict(PLAYERID=100,TEAM=50,ROSTERPOS=0));before=self.snapshot()
        with self.assertRaises(DbfError):self.r.place_player(source,0,0)
        self.assertEqual(self.snapshot(),before)
    def test_generic_sentinel_and_tombstones_do_not_shift_labels(self):
        root=Path(self.temp.name)/'game';(root/'loc').mkdir(parents=True);(root/'loc/locale.eng').write_bytes(eng([(key_hash('TXT_CP_SHOE_ACC_GENERIC_',1),None,'Generic One'),(key_hash('TXT_CP_SHOE_ACC_GENERIC_',2),None,'Generic Two')]))
        self.r.tables['shoesacc.dbf']=DbfTable(make_dbf([('ID','N',4),('SHOEBRAND','N',3),('DELETED','L',1)],[dict(ID=-1,SHOEBRAND=4),dict(ID=0,SHOEBRAND=4),dict(ID=10,SHOEBRAND=4,DELETED=True),dict(ID=20,SHOEBRAND=4)],deleted=[2]));names=LookupNames(self.r,LocalizationCatalog(root));self.assertEqual(names.name('shoesacc.dbf',2),'Generic Two')

    def test_bulk_excludes_logically_removed_players(self):
        self.removed_player();self.p.set(0,'FGPBASE',10);row=self.p.append(dict(PLAYERID=2,TEAM=0,FGPBASE=20));self.r.apply_operation(self.r.prepare_bulk('adjust',fields=['FGPBASE'],delta=5));self.assertEqual(self.p.integer(0,'FGPBASE'),10);self.assertEqual(self.p.integer(row,'FGPBASE'),25)
