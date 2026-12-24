# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6 import QtCore,QtWidgets as W
from nba_live_studio.ui import MainWindow
from nba_live_studio.dbf import DbfTable
from nba_live_studio.player_dialogs import PlayerTransferDialog
from fixtures import roster_fixture,make_dbf

class PlayerToolsUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster');self.main=MainWindow();self.errors=[];self.main.error=lambda e:self.errors.append(str(e));self.main.load_folder(self.folder)
        for name in ('players.dbf','appearance.dbf'):
            table=self.main.roster.tables[name];fields=[(f.name,f.type,f.length,f.decimals) for f in table.fields]
            if not table.has('DELETED'):fields.append(('DELETED','L',1))
            self.main.roster.tables[name]=DbfTable(make_dbf(fields,[{f.name:table.value(0,f.name) for f in table.fields}]))
        self.main.roster.tables['players.dbf'].set(0,'ROSTERPOS',0);self.main.rebuild();self.main.show();self.app.processEvents()
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_review_dialog_validates_id_and_name(self):
        package=self.main.roster.export_player(0);dialog=PlayerTransferDialog(self.main.roster,package,True,self.main);self.assertIsNotNone(dialog.plan);self.assertIn('PLAYERID 1 → 2',dialog.review.toPlainText());dialog.identity.setText('1');self.assertIsNone(dialog.plan);self.assertFalse(dialog.buttons.button(W.QDialogButtonBox.StandardButton.Ok).isEnabled());dialog.identity.setText('2');dialog.first.setText('Copy');self.assertIsNotNone(dialog.plan);dialog.deleteLater()
    def test_duplicate_action_and_export_import_file_flow(self):
        with patch.object(PlayerTransferDialog,'exec',return_value=W.QDialog.DialogCode.Accepted):self.main.duplicate_player()
        self.assertEqual(self.main.roster.tables['players.dbf'].integer(self.main.current_player,'PLAYERID'),2)
        path=Path(self.temp.name)/'player.json'
        with patch.object(W.QFileDialog,'getSaveFileName',return_value=(str(path),'')):self.main.export_player()
        self.assertTrue(path.exists())
        with patch.object(W.QFileDialog,'getOpenFileName',return_value=(str(path),'')),patch.object(PlayerTransferDialog,'exec',return_value=W.QDialog.DialogCode.Accepted):self.main.import_player()
        self.assertEqual(len(self.main.roster.tables['players.dbf']),3);self.assertEqual(len(self.main.roster.tables['appearance.dbf']),3);self.assertFalse(self.errors)
        for tab in (7,0,1,0):self.main.navigation.setCurrentIndex(tab);self.app.processEvents()
    def test_remove_confirmation_cancel_and_accept_then_save_reload(self):
        before=self.main.roster.tables['players.dbf'].bytes()
        with patch.object(W.QMessageBox,'question',return_value=W.QMessageBox.StandardButton.No):self.main.remove_player()
        self.assertEqual(self.main.roster.tables['players.dbf'].bytes(),before)
        with patch.object(W.QMessageBox,'question',return_value=W.QMessageBox.StandardButton.Yes):self.main.remove_player()
        self.assertEqual(self.main.player_proxy.rowCount(),0);self.assertIsNone(self.main.current_player);self.assertFalse(self.main.player_actions['Duplicate Player…'].isEnabled());self.assertTrue(self.main.player_actions['Import Player Package…'].isEnabled());self.assertEqual(self.main.roster.tables['appearance.dbf'].value(0,'DELETED'),'True');self.main.save();self.main.load_folder(self.folder);self.assertIsNone(self.main.current_player);self.assertFalse(self.errors)
    def test_declining_transfer_dialog_has_no_effect(self):
        before=self.main.roster.tables['players.dbf'].bytes()
        with patch.object(PlayerTransferDialog,'exec',return_value=W.QDialog.DialogCode.Rejected):self.main.duplicate_player()
        self.assertEqual(self.main.roster.tables['players.dbf'].bytes(),before)
