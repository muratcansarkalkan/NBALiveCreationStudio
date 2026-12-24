# SPDX-License-Identifier: GPL-3.0-only
import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from nba_live_studio.roster import Roster
from nba_live_studio.dbf import DbfTable,DbfError
from fixtures import roster_fixture,make_dbf

class PlayerOperationsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster');self.roster=Roster(self.folder);self.p=self.roster.tables['players.dbf'];self.p.set(0,'ROSTERPOS',0)
        fields=[(f.name,f.type,f.length,f.decimals) for f in self.p.fields]+[('DELETED','L',1)]
        values={f.name:self.p.value(0,f.name) for f in self.p.fields};self.p=DbfTable(make_dbf(fields,[values]));self.roster.tables['players.dbf']=self.p
        self.roster.tables['career.dbf']=DbfTable(make_dbf([('PLAYERID','N',10),('YEAR','N',4),('POINTS','N',10),('DELETED','L',1)],[dict(PLAYERID=1,YEAR=2004,POINTS=900,DELETED=False)]))
    def tearDown(self):self.temp.cleanup()
    def snapshots(self):return {name:t.bytes() for name,t in self.roster.tables.items()}
    def test_duplicate_identity_slot_exact_copy_and_optional_history(self):
        before=self.p.record(0);plan=self.roster.prepare_player_duplicate(0,0);row=self.roster.apply_player_plan(plan)
        self.assertEqual(self.p.record(0),before);self.assertEqual(self.p.integer(row,'PLAYERID'),2);self.assertEqual(self.p.integer(row,'ROSTERPOS'),1);self.assertEqual(self.p.value(row,'UNKN_TEXT'),'do not inherit');self.assertEqual(self.p.integer(row,'CSGAMES'),42);self.assertEqual(self.p.integer(row,'CASH_TOTAL'),20000);self.assertEqual(len(self.roster.tables['career.dbf']),1)
        ar=self.roster.appearance_row(row);self.assertEqual(self.roster.tables['appearance.dbf'].value(ar,'UNKN_TEXT'),'template face')
        row=self.roster.apply_player_plan(self.roster.prepare_player_duplicate(0,50,include_career=True));career=self.roster.tables['career.dbf'];self.assertEqual(career.integer(1,'PLAYERID'),self.p.integer(row,'PLAYERID'));self.assertEqual(career.integer(1,'POINTS'),900)
    def test_colliding_id_reserved_by_appearance_and_career(self):
        self.roster.tables['career.dbf'].append(dict(PLAYERID=100,YEAR=2000));self.assertEqual(self.roster.next_player_id(),101)
        before=self.snapshots()
        with self.assertRaises(DbfError):self.roster.prepare_player_duplicate(0,50,new_id=100)
        self.assertEqual(self.snapshots(),before)
    def test_import_export_career_remap_and_raw_field_preservation(self):
        package=self.roster.export_player(0);row=self.roster.apply_player_plan(self.roster.prepare_player_import(package,50));pid=self.p.integer(row,'PLAYERID');self.assertEqual(pid,2);self.assertEqual(self.roster.tables['career.dbf'].integer(1,'PLAYERID'),pid);self.assertEqual(self.p.raw(row,'FGPBASE'),self.p.raw(0,'FGPBASE'))
        self.assertEqual(self.p.value(row,'ISCREATED'),self.p.value(0,'ISCREATED'))
    def test_import_edited_json_overrides_matching_raw_record(self):
        package=self.roster.export_player(0);package['player']['FNAME']='Edited';row=self.roster.apply_player_plan(self.roster.prepare_player_import(package,50));self.assertEqual(self.p.value(row,'FNAME'),'Edited')
    def test_legacy_cpp_json_and_empty_destination(self):
        package=self.roster.export_player(0)
        for key in ('version','schemas','encoding','raw_records'):package.pop(key,None)
        package['game']='NBA Live 06';target=Roster(roster_fixture(Path(self.temp.name)/'empty',empty=True));target.tables['career.dbf']=DbfTable(make_dbf([('PLAYERID','N',10),('YEAR','N',4),('POINTS','N',10),('DELETED','L',1)]))
        row=target.apply_player_plan(target.prepare_player_import(package,50));self.assertEqual(row,0);self.assertEqual(len(target.tables['appearance.dbf']),1);self.assertEqual(target.tables['career.dbf'].integer(0,'PLAYERID'),1)
    def test_cross_game_invalid_appearance_and_nonfinite_values_reject(self):
        source=self.roster.export_player(0);before=self.snapshots()
        for mutate in [lambda p:p.update(game='05'),lambda p:p['appearance'].update(APPEARID='999'),lambda p:p['career'][0].update(PLAYERID='999'),lambda p:p['player'].update(FGPBASE=float('nan'))]:
            package=copy.deepcopy(source);mutate(package)
            with self.assertRaises(DbfError):self.roster.prepare_player_import(package,50)
        self.assertEqual(self.snapshots(),before)
    def test_full_team_and_overflow_are_atomic(self):
        for slot in range(1,15):self.p.append(dict(PLAYERID=slot+1,TEAM=0,ROSTERPOS=slot))
        # Keep appearance count valid for this deliberately filled roster.
        a=self.roster.tables['appearance.dbf']
        for pid in range(2,16):a.append(dict(APPEARID=pid))
        before=self.snapshots()
        with self.assertRaises(DbfError):self.roster.prepare_player_duplicate(0,0)
        with self.assertRaises(DbfError):self.roster.prepare_player_duplicate(0,50,new_id=10**12)
        self.assertEqual(self.snapshots(),before)
    def test_append_failure_rolls_back_all_tables(self):
        plan=self.roster.prepare_player_duplicate(0,50,include_career=True);before=self.snapshots();career=self.roster.tables['career.dbf']
        with patch.object(career,'append_record',side_effect=OSError('injected failure')):
            with self.assertRaises(OSError):self.roster.apply_player_plan(plan)
        self.assertEqual(self.snapshots(),before)
    def test_stale_plan_rejected(self):
        plan=self.roster.prepare_player_duplicate(0,50);self.roster.tables['career.dbf'].set(0,'POINTS',3);before=self.snapshots()
        with self.assertRaises(DbfError):self.roster.apply_player_plan(plan)
        self.assertEqual(self.snapshots(),before)
    def test_unsupported_raw_fields_retained(self):
        # Change a character descriptor to an opaque type after creating its bytes.
        table=self.roster.tables['appearance.dbf'];data=bytearray(table.bytes());index=[f.name for f in table.fields].index('UNKN_TEXT');data[32+index*32+11]=ord('B');self.roster.tables['appearance.dbf']=DbfTable(bytes(data))
        row=self.roster.apply_player_plan(self.roster.prepare_player_duplicate(0,50));a=self.roster.tables['appearance.dbf'];self.assertEqual(a.raw(self.roster.appearance_row(row),'UNKN_TEXT'),a.raw(0,'UNKN_TEXT'))
    def test_removal_marks_linked_records_and_frees_slot_without_repack(self):
        a=self.roster.tables['appearance.dbf'];data=make_dbf([('APPEARID','N',10),('DELETED','L',1)],[dict(APPEARID=1,DELETED=False)]);self.roster.tables['appearance.dbf']=DbfTable(data)
        counts={k:t.count for k,t in self.roster.tables.items()};plan=self.roster.prepare_player_removal(0);self.roster.apply_player_plan(plan)
        for key in ('players.dbf','appearance.dbf','career.dbf'):self.assertEqual(self.roster.tables[key].value(0,'DELETED'),'True')
        self.assertEqual({k:t.count for k,t in self.roster.tables.items()},counts);self.assertEqual(self.roster.free_slot(0),0);self.assertNotIn('Team 0: duplicate slot 0',self.roster.validate());self.assertEqual(self.roster.next_player_id(),2)
        self.roster.save(self.folder);loaded=Roster(self.folder);self.assertEqual(loaded.tables['players.dbf'].value(0,'DELETED'),'True')
    def test_removal_missing_flag_and_duplicate_identity_reject(self):
        before=self.snapshots()
        with self.assertRaisesRegex(DbfError,'appearance.dbf'):self.roster.prepare_player_removal(0)
        self.assertEqual(self.snapshots(),before)
    def test_import_preview_reports_ignored_fields(self):
        package=self.roster.export_player(0);package['player']['EXTRA_FIELD']='example';plan=self.roster.prepare_player_import(package,50);self.assertIn('EXTRA_FIELD',plan.description)
    def test_malformed_raw_record_rejected_without_changes(self):
        package=self.roster.export_player(0);package['raw_records']['appearance']='!!!';before=self.snapshots()
        with self.assertRaises(DbfError):self.roster.prepare_player_import(package,50)
        self.assertEqual(self.snapshots(),before)
    def test_removal_failure_rolls_back_all_flags(self):
        self.roster.tables['appearance.dbf']=DbfTable(make_dbf([('APPEARID','N',10),('DELETED','L',1)],[dict(APPEARID=1,DELETED=False)]));plan=self.roster.prepare_player_removal(0);before=self.snapshots()
        with patch.object(self.roster.tables['career.dbf'],'set',side_effect=OSError('injected linked flag failure')):
            with self.assertRaises(OSError):self.roster.apply_player_plan(plan)
        self.assertEqual(self.snapshots(),before)
    def test_physically_deleted_ids_remain_reserved(self):
        self.roster.tables['career.dbf']=DbfTable(make_dbf([('PLAYERID','N',10)],[dict(PLAYERID=400)],deleted=[0]));self.assertEqual(len(self.roster.tables['career.dbf']),0);self.assertEqual(self.roster.next_player_id(),401)
