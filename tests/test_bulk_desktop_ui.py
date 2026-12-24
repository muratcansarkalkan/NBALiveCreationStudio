# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6 import QtWidgets as W,QtCore,QtGui
from nba_live_studio.ui import MainWindow
from nba_live_studio.operation_dialogs import OperationDialog
from nba_live_studio.dbf import DbfTable
from nba_live_studio.roster_manager import MIME
from fixtures import roster_fixture,make_dbf

class BulkDesktopUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.main=MainWindow();self.errors=[];self.main.error=lambda e:self.errors.append(str(e));self.main.load_folder(roster_fixture(Path(self.temp.name)/'roster'));self.p=self.main.roster.tables['players.dbf'];self.p.set(0,'ROSTERPOS',0)
        self.main.roster.tables['coaches.dbf']=DbfTable(make_dbf([('COACHID','N',4),('FNAME','C',20),('NAME','C',20),('TEAM','N',4),('HEIGHT','N',3),('WEIGHT','N',3),('DELETED','L',1)]))
        self.main.roster.tables['teamgear.dbf']=DbfTable(make_dbf([('ID','N',4),('TEAM','N',4),('SHPNAME','C',8),('ISUNLOCKED','N',1)],[dict(ID=1,TEAM=0,SHPNAME='home')]))
        self.main.rebuild()
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_shared_save_actions_shortcuts_and_menu_order(self):
        names=[a.text() for a in self.main.menuBar().actions()];self.assertEqual(names[:5],['File','Edit','Tools','Help','Other Tools']);save=self.main.toolbar_actions['Save'];self.assertEqual(save.shortcut(),QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.Save));menu=self.main.menuBar().actions()[0].menu();self.assertIn(save,menu.actions());self.assertEqual(self.main.toolbar_actions['Save As…'].shortcut(),QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.SaveAs))
    def test_bulk_preview_cancel_and_invalidation(self):
        d=OperationDialog(self.main.roster,'bulk',0,parent=self.main,operation='adjust');before=self.p.bytes();d.fields.clearSelection();d.fields.item(0).setSelected(True);d.delta.setValue(-10);d.preview();self.assertIsNotNone(d.plan);self.assertEqual(self.p.bytes(),before);self.assertTrue(d.buttons.button(W.QDialogButtonBox.StandardButton.Ok).isEnabled());d.delta.setValue(-20);self.assertIsNone(d.plan);d.reject();self.assertEqual(self.p.bytes(),before);d.deleteLater()
    def test_new_coach_and_new_jersey_menu_flow(self):
        def accept(dialog):dialog.preview();return W.QDialog.DialogCode.Accepted
        with patch.object(OperationDialog,'exec',accept):self.main.new_coach()
        self.assertEqual(len(self.main.roster.tables['coaches.dbf']),1);self.assertEqual(self.main.navigation.currentIndex(),2)
        with patch.object(OperationDialog,'exec',accept):self.main.add_jersey()
        self.assertEqual(len(self.main.roster.tables['teamgear.dbf']),2);self.assertEqual(self.main.navigation.currentIndex(),3);self.assertFalse(self.errors)
    def test_drag_mime_uses_id_and_rejects_other_rosters(self):
        row=self.p.append(dict(PLAYERID=10,FNAME='Other',NAME='Player',TEAM=50,ROSTERPOS=0));manager=self.main.manager;manager.team.setCurrentIndex(manager.team.findData(0));mime=manager.drag_mime(row);self.assertTrue(manager.drop_player(mime,0));self.assertEqual(self.p.integer(row,'ROSTERPOS'),0);self.assertEqual(self.p.integer(0,'ROSTERPOS'),1)
        foreign=QtCore.QMimeData();foreign.setData(MIME,b'{"token":"other","player_id":10}');before=self.p.bytes();self.assertFalse(manager.drop_player(foreign,4));self.assertEqual(self.p.bytes(),before)
    def test_drag_refresh_waits_until_native_source_can_be_released(self):
        row=self.p.append(dict(PLAYERID=2,TEAM=0,ROSTERPOS=5));manager=self.main.manager;manager.team.setCurrentIndex(manager.team.findData(0));manager.active_drag=True
        with patch.object(manager,'refresh') as refresh:self.assertTrue(manager.drop_player(manager.drag_mime(row),0));refresh.assert_not_called()
        self.assertTrue(manager.pending_refresh);manager.active_drag=False;manager.refresh()
    def test_restore_action_available_when_all_players_removed(self):
        p=self.main.roster.tables['players.dbf'];fields=[(f.name,f.type,f.length,f.decimals) for f in p.fields]
        if not p.has('DELETED'):fields.append(('DELETED','L',1))
        self.main.roster.tables['players.dbf']=DbfTable(make_dbf(fields,[dict(PLAYERID=1,TEAM=0,DELETED=True)]));self.main.current_player=None;self.main.rebuild();self.assertTrue(self.main.player_actions['Restore Removed Player…'].isEnabled());self.assertFalse(self.main.player_actions['Duplicate Player…'].isEnabled())
    def test_unsaved_save_failure_blocks_open_or_close(self):
        self.p.set(0,'NAME','Unsaved')
        with patch.object(W.QMessageBox,'warning',return_value=W.QMessageBox.StandardButton.Save),patch.object(self.main,'save',return_value=None):self.assertFalse(self.main.confirm_discard())
