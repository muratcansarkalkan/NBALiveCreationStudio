# SPDX-License-Identifier: GPL-3.0-only
import unittest
from unittest.mock import patch
import struct
import tempfile
from pathlib import Path
from nba_live_studio.dbf import DbfTable, DbfError
from nba_live_studio.roster import Roster
from fixtures import make_dbf,roster_fixture


class DbfTests(unittest.TestCase):
    def fixture(self):return make_dbf([('ID','N',5),('NAME','C',12),('FLAG','L',1),('UNKNOWN','C',8)],[dict(ID=1,NAME='First',FLAG=True,UNKNOWN='secret'),dict(ID=2,NAME='Deleted')],deleted=[1])
    def test_no_edit_is_byte_identical_including_deleted(self):
        raw=self.fixture();table=DbfTable(raw);self.assertEqual(len(table),1);self.assertEqual(table.bytes(),raw);self.assertFalse(table.dirty)
    def test_edit_changes_only_target_bytes(self):
        raw=self.fixture();table=DbfTable(raw);table.set(0,'NAME','New')
        field=table.by_name['NAME'];at=table.header_len+field.offset
        expected=raw[:at]+b'New         '+raw[at+12:];self.assertEqual(table.bytes(),expected)
    def test_fresh_does_not_clone_unknown_fields(self):
        table=DbfTable(self.fixture());table.set(0,'ID',3);row=table.append({'ID':4})
        self.assertEqual(table.value(row,'NAME'),'');self.assertEqual(table.value(row,'UNKNOWN'),'');self.assertEqual(table.value(row,'FLAG'),'False');self.assertEqual(table.value(0,'ID'),'3');self.assertEqual(table.bytes()[-1],26)
        self.assertEqual(struct.unpack_from('<I',table.bytes(),4)[0],3)
    def test_clone_preserves_raw_unknown_bytes_and_pending_edits(self):
        table=DbfTable(self.fixture());table.set(0,'NAME','Edited');row=table.append({'ID':9},source=0)
        self.assertEqual(table.value(row,'NAME'),'Edited');self.assertEqual(table.raw(row,'UNKNOWN'),b'secret  ')
    def test_failed_append_is_atomic(self):
        table=DbfTable(self.fixture());raw=table.bytes()
        with self.assertRaises(DbfError):table.append({'ID':123456})
        self.assertEqual(table.bytes(),raw);self.assertEqual(len(table),1);self.assertFalse(table.dirty)
    def test_revert_removes_new_rows_and_edits(self):
        table=DbfTable(self.fixture());table.append({'ID':9});table.set(0,'NAME','changed');table.revert()
        self.assertEqual(len(table),1);self.assertEqual(table.bytes(),self.fixture());self.assertFalse(table.dirty)
    def test_unsupported_field_preserved_and_cloneable(self):
        raw=bytearray(self.fixture());raw[32+3*32+11]=ord('X');table=DbfTable(raw)
        self.assertEqual(table.bytes(),raw)
        with self.assertRaises(DbfError):table.append({'ID':3})
        table.append({'ID':3},source=0);self.assertEqual(table.raw(1,'UNKNOWN'),b'secret  ')
    def test_empty_schema_can_create_first_row(self):
        table=DbfTable(make_dbf([('ID','N',3),('FLAG','L',1)]));self.assertEqual(table.append({'ID':1,'FLAG':True}),0)
    def test_decimal_ties_match_native_qt_rounding(self):
        table=DbfTable(make_dbf([('VALUE','F',8,2)],[{'VALUE':0}]))
        table.set(0,'VALUE',0.125);self.assertEqual(table.value(0,'VALUE'),'0.13')
        table.set(0,'VALUE',-0.125);self.assertEqual(table.value(0,'VALUE'),'-0.13')
    def test_reject_truncated_records(self):
        with self.assertRaises(DbfError):DbfTable(self.fixture()[:-10])


class RosterTests(unittest.TestCase):
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster');self.roster=Roster(self.folder)
    def tearDown(self):self.temp.cleanup()
    def values(self):return dict(first='New',last='Player',team=50,position=4,rating=50,height=78,weight=220)
    def test_scratch_and_linked_appearance(self):
        row=self.roster.create_player(self.values());p=self.roster.tables['players.dbf'];a=self.roster.tables['appearance.dbf'];ar=self.roster.appearance_row(row)
        self.assertEqual(p.integer(row,'PLAYERID'),a.integer(ar,'APPEARID'));self.assertEqual(p.integer(row,'FGPBASE'),50);self.assertEqual(p.value(row,'UNKN_TEXT'),'');self.assertEqual(p.integer(row,'UNKN_NUM'),0);self.assertEqual(p.integer(row,'CSGAMES'),0);self.assertEqual(p.integer(row,'CASH_TOTAL'),0);self.assertEqual(a.value(ar,'UNKN_TEXT'),'');self.assertEqual(a.integer(ar,'HEIGHT'),78)
    def test_template_is_optional_and_preserves_appearance(self):
        row=self.roster.create_player(self.values(),source=0);p=self.roster.tables['players.dbf'];a=self.roster.tables['appearance.dbf'];ar=self.roster.appearance_row(row)
        self.assertEqual(p.integer(row,'FGPBASE'),99);self.assertEqual(p.value(row,'UNKN_TEXT'),'do not inherit');self.assertEqual(p.integer(row,'CASH_TOTAL'),0);self.assertEqual(a.integer(ar,'COLOR'),4)
    def test_appearance_failure_rolls_back_both_tables(self):
        p=self.roster.tables['players.dbf'];a=self.roster.tables['appearance.dbf'];before=[p.bytes(),a.bytes()]
        with patch.object(a,'append',side_effect=DbfError('test failure')):
            with self.assertRaises(DbfError):self.roster.create_player(self.values())
        self.assertEqual([p.bytes(),a.bytes()],before);self.assertFalse(self.roster.dirty)
    def test_first_player_in_empty_roster(self):
        folder=roster_fixture(Path(self.temp.name)/'empty',True);roster=Roster(folder)
        row=roster.create_player(self.values());self.assertEqual(row,0);self.assertEqual(roster.appearance_row(row),0)
    def test_save_roundtrip_and_companion_copy(self):
        row=self.roster.create_player(self.values());destination=Path(self.temp.name)/'copy';self.roster.save(destination);reload=Roster(destination)
        self.assertEqual(reload.tables['players.dbf'].bytes(),self.roster.tables['players.dbf'].bytes());self.assertEqual(len(reload.tables['players.dbf']),2);self.assertTrue((destination/'notes.txt').exists());self.assertFalse(self.roster.dirty)
    def test_save_backup_and_rollback_on_midway_failure(self):
        before={name:(self.folder/name).read_bytes() for name in ['players.dbf','appearance.dbf']};self.roster.create_player(self.values())
        import nba_live_studio.roster as module
        replace=module.os.replace;calls=[]
        def fail_second(src,dest):
            calls.append(str(dest))
            if len(calls)==2:raise OSError('injected replace failure')
            return replace(src,dest)
        with patch.object(module.os,'replace',side_effect=fail_second):
            with self.assertRaises(OSError):self.roster.save()
        for name,data in before.items():self.assertEqual((self.folder/name).read_bytes(),data)
        self.assertTrue(self.roster.dirty)
    def test_move_rejects_occupied_slot(self):
        row=self.roster.create_player(self.values());p=self.roster.tables['players.dbf'];before=p.bytes()
        with self.assertRaises(DbfError):self.roster.move_player(row,0,0)
        self.assertEqual(p.bytes(),before)
    def test_created_id7_2005(self):
        self.roster.game='05';values=self.values();values.update(first='Al',last='Henderson');row=self.roster.create_player(values);a=self.roster.tables['appearance.dbf'];self.assertEqual(a.value(self.roster.appearance_row(row),'ID7'),'ALHENDE')
