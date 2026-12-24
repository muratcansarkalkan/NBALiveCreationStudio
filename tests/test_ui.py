# SPDX-License-Identifier: GPL-3.0-only
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile
import unittest
from pathlib import Path
from PyQt6 import QtWidgets as W, QtCore
from nba_live_studio.ui import MainWindow,NewPlayerDialog
from fixtures import roster_fixture


class UiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster');self.window=MainWindow();self.errors=[];self.window.error=lambda error:self.errors.append(str(error));self.window.load_folder(self.folder);self.window.show();self.app.processEvents()
    def tearDown(self):self.window.confirm_discard=lambda:True;self.window.close();self.window.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_open_and_navigation(self):
        self.assertEqual(self.window.player_model.rowCount(),1);self.assertGreater(self.window.editor.count(),5)
        for i in range(9):self.window.navigation.setCurrentIndex(i);self.app.processEvents()
        self.assertFalse(self.errors)
    def test_edit_and_save(self):
        p=self.window.roster.tables['players.dbf'];widget=self.window.field_widget(p,0,'FNAME','players.dbf');widget.setText('Changed');widget.editingFinished.emit();self.assertEqual(p.value(0,'FNAME'),'Changed');self.window.save();self.assertFalse(p.dirty);self.assertFalse(self.errors)
    def test_raw_edit(self):
        model=self.window.player_model;index=model.index(0,model.columns.index('FNAME'));self.assertTrue(model.setData(index,'Raw edit'));self.assertEqual(model.data(index),'Raw edit')
    def test_scratch_dialog_defaults(self):
        dialog=NewPlayerDialog(self.window.roster,0,self.window);values,source=dialog.values();self.assertIsNone(source);self.assertEqual(values['rating'],50);self.assertEqual(values['height'],78);dialog.mode.setCurrentIndex(1);values,source=dialog.values();self.assertEqual(source,0);self.assertFalse(dialog.inputs['rating'].isEnabled());dialog.deleteLater()
    def test_create_refresh_and_switch_game(self):
        row=self.window.roster.create_player(dict(first='Created',last='Test',team=50,position=4,rating=0));self.window.current_player=row;self.window.rebuild();self.app.processEvents();self.assertEqual(self.window.player_model.rowCount(),2);self.assertEqual(self.window.current_player,row);self.window.game.setCurrentIndex(0);self.app.processEvents();self.assertEqual(self.window.roster.game,'05');self.assertFalse(self.errors)
    def test_goggle_labels_use_final_order(self):
        a=self.window.roster.tables['appearance.dbf'];control=self.window.field_widget(a,0,'EYEWEAR','appearance.dbf');box=control if isinstance(control,W.QComboBox) else control.findChild(W.QComboBox);labels=[box.itemText(i) for i in range(box.count())]
        for expected in ['Gray New School [1]','Black New School [16]','Gray Old School [17]','Black Old School [32]']:self.assertIn(expected,labels)

    def test_save_commits_focused_line_edit(self):
        edit=next(w for w in self.window.findChildren(W.QLineEdit) if w.property('dbf_field')=='FNAME')
        edit.setFocus();self.app.processEvents();edit.setText('Still focused')
        self.window.save()
        self.assertEqual(self.window.roster.tables['players.dbf'].value(0,'FNAME'),'Still focused')
        self.assertFalse(self.window.roster.dirty);self.assertFalse(self.errors)

    def test_top_navigation_uses_icons(self):
        self.assertIsInstance(self.window.navigation,W.QTabBar)
        self.assertEqual(self.window.navigation.count(),9)
        for i in range(9):self.assertFalse(self.window.navigation.tabIcon(i).isNull())

    def test_async_portrait_preview_uses_128_canvas(self):
        from asset_fixtures import big,scene
        from nba_live_studio.assets import AssetStore
        from nba_live_studio.asset_widgets import PreviewWidget
        game=Path(self.temp.name)/'game';(game/'fe').mkdir(parents=True);(game/'fe'/'plyrprts.viv').write_bytes(big({'plyrprts~test.big':scene()}))
        self.window.roster.tables['players.dbf'].set(0,'PLAYERPKG','test');self.window.asset_store_override=AssetStore(game);self.window.build_player_editor()
        QtCore.QThreadPool.globalInstance().waitForDone(5000);self.app.processEvents()
        preview=next(w for w in self.window.editor.widget(0).findChildren(PreviewWidget) if w.title()=='Player Portrait')
        self.assertIsNotNone(preview.image,preview.detail.text());self.assertEqual(preview.image.size(),QtCore.QSize(128,128));self.assertEqual(preview.image.pixelColor(20,30).alpha(),128)
        before=preview.image;preview.loaded(preview.ticket-1,None,None,'stale failure');self.assertIs(preview.image,before)
        self.window.grab()

    def test_manual_preview_does_not_authorize_install_in_source_folder(self):
        from asset_fixtures import scene
        from nba_live_studio.asset_widgets import AssetBrowser
        from nba_live_studio.assets import AssetRef
        path=Path(self.temp.name)/'plyrprts~test.big';path.write_bytes(scene())
        browser=AssetBrowser(lambda:None,lambda:None,self.window);browser._show(AssetRef(path.name,str(path),path))
        QtCore.QThreadPool.globalInstance().waitForDone(5000);self.app.processEvents()
        self.assertIsNotNone(browser.current_preview.image)
        with self.assertRaises(ValueError):browser.current_preview._store()
        self.assertFalse((path.parent/'nba').exists());browser.deleteLater()

    def test_sock_ui_icons_use_id_instead_of_game_texture(self):
        from fixtures import make_dbf
        from nba_live_studio.dbf import DbfTable
        tables=self.window.roster.tables
        tables['appearance.dbf']=DbfTable(make_dbf([('SOCKS','N',3)],[{'SOCKS':1}]))
        tables['sockacc.dbf']=DbfTable(make_dbf([('ID','N',3),('TEXNAME','C',8)],[{'ID':1,'TEXNAME':'r001'},{'ID':2,'TEXNAME':'r002'}]))
        for identity in (1,2):
            tables['appearance.dbf'].set(0,'SOCKS',identity)
            spec=self.window.accessory_spec(0,'SOCKS')
            self.assertEqual(spec.name,f'misc~creaicns~so{identity:02d}.big')
            self.assertEqual(spec.viv,'misc.viv')
            self.assertEqual(tables['sockacc.dbf'].value(identity-1,'TEXNAME'),f'r{identity:03d}')
