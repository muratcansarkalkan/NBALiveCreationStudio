# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6 import QtCore,QtGui,QtWidgets as W
from nba_live_studio.ui import MainWindow,NewPlayerDialog,TableModel
from nba_live_studio.dbf import DbfTable
from nba_live_studio.field_controls import HeightCombo,ColorEditor,ColorDelegate,ENUMS,is_rgb
from fixtures import roster_fixture,make_dbf

class FieldControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.main=MainWindow();self.errors=[];self.main.error=lambda e:self.errors.append(str(e));self.main.load_folder(roster_fixture(Path(self.temp.name)/'roster'))
        fields=[('APPEARID','N',10),('HEIGHT','N',4),('COLOR','N',2),('BODYTYPE','N',3),('EYECOLOR','N',3),('SHORTSHORT','L',1)]+[(name,'N',10) for name in ('HEADWCOL','HEADWCOL2','HEADWCOL3','SOCKCOL2','LBICEPCOL','LWRISTCOL','LWRISTCOL2')]+[(name,'N',3) for name in ENUMS if name!='COLOR']
        self.a=DbfTable(make_dbf(fields,[dict(APPEARID=1,HEIGHT=75,COLOR=4,BODYTYPE=1,EYECOLOR=3,HEADWCOL=16777215),dict(APPEARID=2,BODYTYPE=2,EYECOLOR=4)]));self.main.roster.tables['appearance.dbf']=self.a
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_height_labels_and_typed_height_store_inches(self):
        box=self.main.field_widget(self.a,0,'HEIGHT','appearance.dbf');self.assertIsInstance(box,HeightCombo);self.assertEqual(box.currentText(),'6\'3"');box.setCurrentIndex(box.findData(76));box.activated.emit(box.currentIndex());self.assertEqual(self.a.integer(0,'HEIGHT'),76);box.setEditText("6'5");self.assertTrue(box.studio_finish());self.assertEqual(self.a.integer(0,'HEIGHT'),77)
        box.setEditText("6'13");self.assertFalse(box.studio_finish());self.assertEqual(self.a.integer(0,'HEIGHT'),77)
    def test_new_player_uses_feet_inches(self):
        dialog=NewPlayerDialog(self.main.roster,0,self.main);self.assertIsInstance(dialog.inputs['height'],HeightCombo);dialog.inputs['height'].setValue(76);self.assertEqual(dialog.inputs['height'].currentText(),'6\'4"');self.assertEqual(dialog.values()[0]['height'],76);dialog.deleteLater()
    def test_birth_town_names_states_and_duplicate_names(self):
        r=self.main.roster;r.tables['birthstate.dbf']=DbfTable(make_dbf([('ID','N',4),('BIRTHSTATE','C',20)],[dict(ID=1,BIRTHSTATE='Massachusetts'),dict(ID=2,BIRTHSTATE='Illinois')]))
        r.tables['birthtown.dbf']=DbfTable(make_dbf([('ID','N',4),('BIRTHTOWN','C',20),('BSTATEID','N',4)],[dict(ID=10,BIRTHTOWN='Springfield',BSTATEID=1),dict(ID=20,BIRTHTOWN='Springfield',BSTATEID=2)]))
        p=r.tables['players.dbf'];box=self.main.field_widget(p,0,'BTOWNID','players.dbf');self.assertTrue(box.isEditable());self.assertIn('Massachusetts',box.itemText(box.findData(10)));box.setCurrentIndex(box.findData(20));self.assertEqual(p.integer(0,'BTOWNID'),20)
    def test_date_calendar_stores_yyyymmdd_and_zero_untouched(self):
        p=self.main.roster.tables['players.dbf'];before=p.raw(0,'BIRTHDATE');control=self.main.field_widget(p,0,'BIRTHDATE','players.dbf');self.assertIsInstance(control,W.QDateEdit);self.assertTrue(control.calendarPopup());self.assertEqual(p.raw(0,'BIRTHDATE'),before);control.setDate(QtCore.QDate(1984,2,29));self.assertEqual(p.integer(0,'BIRTHDATE'),19840229)
        p.set(0,'INJURYDATE',0);before=p.raw(0,'INJURYDATE');date=self.main.field_widget(p,0,'INJURYDATE','players.dbf');self.assertEqual(p.raw(0,'INJURYDATE'),before);self.assertEqual(date.specialValueText(),'Not set')
    def test_rgb_picker_boundaries_cancel_and_hex(self):
        editor=self.main.field_widget(self.a,0,'HEADWCOL','appearance.dbf');self.assertIsInstance(editor,ColorEditor);self.assertEqual(editor.edit.text(),'#FFFFFF');editor.edit.setText('#000000');self.assertTrue(editor.finish());self.assertEqual(self.a.integer(0,'HEADWCOL'),0)
        with patch.object(W.QColorDialog,'getColor',return_value=QtGui.QColor('#123456')):editor.pick.click()
        self.assertEqual(self.a.integer(0,'HEADWCOL'),0x123456)
        with patch.object(W.QColorDialog,'getColor',return_value=QtGui.QColor()):editor.pick.click()
        self.assertEqual(self.a.integer(0,'HEADWCOL'),0x123456);editor.edit.setText('#1000000');self.assertFalse(editor.finish());self.assertEqual(self.a.integer(0,'HEADWCOL'),0x123456)
    def test_skin_tone_is_indexed_and_body_eye_choices_observed(self):
        control=self.main.field_widget(self.a,0,'COLOR','appearance.dbf');self.assertIsInstance(control,W.QComboBox);self.assertEqual(control.currentText(),'Dark Black');self.assertFalse(is_rgb(self.a,'COLOR'))
        for field,expected in [('BODYTYPE',[1,2]),('EYECOLOR',[3,4])]:
            control=self.main.field_widget(self.a,0,field,'appearance.dbf');self.assertEqual([control.itemData(i) for i in range(control.count())],expected)
    def test_accessory_enums_and_conditional_colour_enable(self):
        page=self.main.form('appearance.dbf',0,[('Wrist','LWRISTBAND'),('Color 1','LWRISTCOL'),('Color 2','LWRISTCOL2')]);box=page.findChild(W.QComboBox,'LWRISTBAND');first=page.findChild(ColorEditor,'LWRISTCOL');second=page.findChild(ColorEditor,'LWRISTCOL2');self.assertFalse(first.isEnabled());box.setCurrentIndex(box.findData(7));self.assertTrue(first.isEnabled());self.assertTrue(second.isEnabled());box.setCurrentIndex(box.findData(2));self.assertTrue(first.isEnabled());self.assertFalse(second.isEnabled());self.assertEqual(self.a.integer(0,'LWRISTBAND'),2);page.deleteLater()
    def test_all_restored_accessory_dropdowns_and_unknown_value(self):
        for field in ENUMS:
            control=self.main.field_widget(self.a,0,field,'appearance.dbf');self.assertIsInstance(control,W.QComboBox);self.assertGreater(control.count(),1)
        self.a.set(0,'MUSCLETEXT',99);before=self.a.raw(0,'MUSCLETEXT');control=self.main.field_widget(self.a,0,'MUSCLETEXT','appearance.dbf');self.assertEqual(self.a.raw(0,'MUSCLETEXT'),before);self.assertIn('99',control.currentText())
    def test_teamgear_picker_form_and_table_delegate(self):
        gear=DbfTable(make_dbf([('TEAM','N',3),('AUTOCOLOR','N',8),('AUTOCOLOR2','N',8),('AUTOCOLOR3','N',8),('PRIRGB','N',8)],[dict(TEAM=0,AUTOCOLOR=16777215)]));self.main.roster.tables['teamgear.dbf']=gear;page=self.main.jersey_previews(0);self.assertEqual(len(page.findChildren(ColorEditor)),4)
        model=TableModel(gear);proxy=QtCore.QSortFilterProxyModel();proxy.setSourceModel(model);index=proxy.index(0,model.columns.index('AUTOCOLOR'));delegate=ColorDelegate()
        with patch.object(W.QColorDialog,'getColor',return_value=QtGui.QColor('#ABCDEF')):self.assertIsNone(delegate.createEditor(self.main,W.QStyleOptionViewItem(),index))
        self.assertEqual(gear.integer(0,'AUTOCOLOR'),0xabcdef);self.assertEqual(model.data(model.index(0,1),QtCore.Qt.ItemDataRole.DecorationRole).name(),'#abcdef');page.deleteLater()
    def test_open_roster_documents_path_for_each_game(self):
        docs=Path(self.temp.name)/'Documents'
        with patch.object(QtCore.QStandardPaths,'writableLocation',return_value=str(docs)),patch.object(W.QFileDialog,'getExistingDirectory',return_value='') as picker:
            for game,folder in [(1,'NBA LIVE 06'),(0,'NBA LIVE 2005')]:
                self.main.game.setCurrentIndex(game);self.main.open_roster();self.assertEqual(picker.call_args.args[2],str(docs/folder/'saves'))
    def test_focused_color_edit_is_committed_by_save(self):
        page=self.main.form('appearance.dbf',0,[('Headwear Color 1','HEADWCOL')]);self.main.editor.addTab(page,'Color Test');self.main.editor.setCurrentWidget(page);self.main.show();self.app.processEvents();editor=page.findChild(ColorEditor);editor.edit.setFocus();editor.edit.setText('#FEDCBA');self.main.save();self.assertEqual(self.a.integer(0,'HEADWCOL'),0xfedcba);self.assertFalse(self.errors)

    def test_table_edit_opens_rgb_dialog_and_commits_through_proxy(self):
        table=DbfTable(make_dbf([('AUTOCOLOR','N',8)],[dict(AUTOCOLOR=0)]));self.main.roster.tables['teamgear.dbf']=table;page=self.main.table_page('teamgear.dbf',False);view=page.findChild(W.QTableView);page.show();self.app.processEvents()
        with patch.object(W.QColorDialog,'getColor',return_value=QtGui.QColor('#FFFFFF')) as picker:view.edit(view.model().index(0,0))
        self.assertTrue(picker.called);self.assertEqual(table.integer(0,'AUTOCOLOR'),16777215);self.assertFalse(self.errors);page.close();page.deleteLater()
