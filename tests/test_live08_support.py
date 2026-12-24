# SPDX-License-Identifier: GPL-3.0-only
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6 import QtWidgets as W
from fixtures import make_dbf, roster_fixture
from nba_live_studio.dbf import DbfError
from nba_live_studio.roster import Roster
from nba_live_studio.ui import MainWindow


class Live08Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = roster_fixture(Path(temp.name)/'save')
        fields = [('PLAYERID','N',5), ('FNAME','C',12), ('NAME','C',15),
                  ('TEAM','N',3), ('ROSTERPOS','N',2), ('DELETED','L',1),
                  ('SSTAR_HF','N',3), ('SS_HF_ANI','N',2), ('FGPBASE','N',2),
                  ('OVERALLRTG','N',2), ('AUDIONICK','C',2)]
        fields.extend((f'HOTSPOT_{i}','N',2) for i in range(14))
        fields.extend([('GOTOMOVE','N',3), ('GTMHOTSPOT','N',5), ('SIGSHT1','N',3)])
        rows = [dict(PLAYERID=1, TEAM=0, FNAME='A', NAME='One', GTMHOTSPOT=15360,
                     SIGSHT1=9, GOTOMOVE=117, HOTSPOT_2=61, AUDIONICK='Q2'),
                dict(PLAYERID=2, TEAM=43, NAME='Two', SIGSHT1=22,
                     GOTOMOVE='', GTMHOTSPOT='')]
        (self.folder/'players.dbf').write_bytes(make_dbf(fields, rows))
        (self.folder/'appearance.dbf').write_bytes(make_dbf(
            [('APPEARID','N',5), ('AGE','C',2), ('BODYTYPE','N',1)],
            [dict(APPEARID=1,BODYTYPE=3), dict(APPEARID=2)]))
        (self.folder/'save.dat').write_bytes(b'companion')
        self.window = MainWindow()
        self.errors = []
        self.window.error = lambda e: self.errors.append(str(e))
        self.window.load_folder(self.folder)
        self.r = self.window.roster
        self.p = self.r.tables['players.dbf']

    def tearDown(self):
        self.window.confirm_discard = lambda: True
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def control(self, name, kind=W.QLineEdit):
        tabs = self.window.editor
        page = next(tabs.widget(i) for i in range(tabs.count()) if tabs.tabText(i)=='Hot Spots / Moves')
        control = page.findChild(kind, name)
        self.assertIsNotNone(control)
        return control

    def test_detection_and_read_only_open(self):
        self.assertEqual(self.window.game.currentData(), '08')
        self.assertEqual(self.window.default_roster_dir().parts[-2:], ('NBA LIVE 08','saves'))
        self.assertTrue(self.window.logo_action.isEnabled())
        self.assertEqual(self.r.game, '08')
        self.assertIn('Custom', self.window.editor.findChild(W.QComboBox,'BODYTYPE').currentText())
        self.assertIn(43,self.r.filter_teams('players.dbf'))
        self.assertNotIn(43,self.r.team_names())
        self.assertIn('unknown TEAM 43',' '.join(self.r.validate()))
        self.assertFalse(self.r.dirty)

    def test_mask_bits_and_only_target_byte_changed(self):
        original = self.p.bytes()
        boxes = [self.control(f'zone_{i}',W.QCheckBox) for i in range(14)]
        self.assertEqual([i for i,box in enumerate(boxes) if box.isChecked()], [10,11,12,13])
        boxes[0].click()
        self.assertEqual(self.p.integer(0,'GTMHOTSPOT'),15361)
        self.assertEqual(sum(a!=b for a,b in zip(original,self.p.bytes())),1)
        boxes[0].click()
        self.assertEqual(original,self.p.bytes())

    def test_mask_preserves_higher_bits_and_rejects_overflow(self):
        edit = self.control('GTMHOTSPOT')
        edit.setText('16384')
        edit.editingFinished.emit()
        self.control('zone_13',W.QCheckBox).click()
        self.assertEqual(self.p.integer(0,'GTMHOTSPOT'),24576)
        for invalid in ('123456','4.5','negative'):
            edit.setText(invalid)
            self.assertFalse(edit.studio_finish())
            self.assertEqual(edit.text(),'24576')
        self.assertEqual(len(self.errors),3)

    def test_blank_and_roster_picker(self):
        self.window.select_player(1)
        self.assertEqual(self.control('GTMHOTSPOT').text(),'')
        self.assertFalse(self.r.dirty)
        picker = self.control('GOTOMOVE_examples',W.QComboBox)
        picker.activated.emit(picker.findData(117))
        self.assertEqual(self.p.integer(1,'GOTOMOVE'),117)
        self.assertEqual(self.p.value(1,'GTMHOTSPOT'),'')
        self.assertEqual(self.p.integer(1,'SIGSHT1'),22)

    def test_save_and_reopen(self):
        for i in range(14):
            edit = self.control(f'HOTSPOT_{i}')
            edit.setText(str(90-i))
            edit.editingFinished.emit()
        target = self.folder.parent/'copy'
        self.r.save(target)
        self.assertEqual((target/'save.dat').read_bytes(),b'companion')
        saved = Roster(target,'08').tables['players.dbf']
        for i in range(14):
            self.assertEqual(saved.integer(0,f'HOTSPOT_{i}'),90-i)
        self.assertEqual(saved.value(0,'AUDIONICK'),'Q2')
        self.assertEqual(saved.raw(1,'GOTOMOVE'),b'   ')

    def test_create_and_duplicate(self):
        row = self.r.create_player(dict(first='New',last='Player',team=50,position=2,
                                        rating=75,birth=date(1985,10,2)))
        self.assertEqual(self.r.tables['appearance.dbf'].value(row,'AGE'),'21')
        self.assertEqual(self.p.integer(row,'OVERALLRTG'),75)
        self.assertEqual(self.p.value(row,'HOTSPOT_13'),'0')
        package = self.r.export_player(0)
        self.assertEqual(package['game'],'08')
        package['game'] = '2008'
        self.r.apply_player_plan(self.r.prepare_player_import(package,50))
        self.assertEqual(self.p.value(3,'HOTSPOT_2'),'61')
        self.assertEqual(self.p.value(3,'GTMHOTSPOT'),'15360')
        package['game'] = '07'
        with self.assertRaises(DbfError):
            self.r.check_package(package)

    def test_calculations_available_but_fss_blocked(self):
        self.r.apply_auto(0)
        for op in ('overall','all','derived'):
            self.r.prepare_bulk(op)
        for op in ('fss_enable','fss_disable'):
            with self.assertRaises(DbfError):
                self.r.prepare_bulk(op)
        self.r.apply_operation(self.r.prepare_bulk('adjust',fields=['FGPBASE'],delta=4,recalculate=True))
        self.assertEqual(self.p.integer(0,'FGPBASE'),4)
        self.assertEqual(self.p.integer(0,'HOTSPOT_2'),61)

    def test_career_row_ids_reserved_and_remapped(self):
        from nba_live_studio.dbf import DbfTable
        history = DbfTable(make_dbf([('ID','N',5), ('PLAYERID','N',5)],
                                     [dict(ID=3,PLAYERID=1),dict(ID=4,PLAYERID=1),
                                      dict(ID=9,PLAYERID=7)],deleted=[2]))
        self.r.tables['career.dbf'] = history
        plan = self.r.prepare_player_duplicate(0,50,include_career=True)
        self.r.apply_player_plan(plan)
        self.assertEqual([history.integer(i,'ID') for i in range(4)],[3,4,10,11])
        self.assertEqual(history.integer(3,'PLAYERID'),8)

    def test_fiba_lineup_and_names(self):
        teams = self.r.tables['teams.dbf']
        teams.append(dict(TEAMNUM=72,TEAMCODE=14,CITYNAME='$TXT_SCHOOL_FRANCE',TEAMNAME='$TXT_SCHOOL_FRANCE'))
        self.assertEqual(self.r.team_names()[72],'France')
        self.r.move_player(0,72)
        self.r.move_player(1,72)
        self.r.assign_slot(0,1)
        self.assertEqual(self.p.integer(1,'ROSTERPOS'),0)
        self.assertTrue(self.r._special(50))

    def test_switch_away_cancel_then_discard(self):
        self.p.set(0,'SIGSHT1',10)
        self.window.confirm_discard = lambda: False
        self.window.game.setCurrentIndex(self.window.game.findData('06'))
        self.assertEqual(self.window.game.currentData(),'08')
        self.assertIs(self.window.roster,self.r)
        self.window.confirm_discard = lambda: True
        self.window.game.setCurrentIndex(self.window.game.findData('06'))
        self.assertIsNone(self.window.roster)
        self.assertTrue(self.window.logo_action.isEnabled())
        self.assertEqual(self.r.game,'08')
