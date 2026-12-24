# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest
from pathlib import Path
from PyQt6 import QtWidgets as W,QtCore
from nba_live_studio.ui import MainWindow
from nba_live_studio.assets import AssetStore
from nba_live_studio.dbf import DbfTable
from nba_live_studio.lookups import TEAM_CODES,CONFERENCES,DIVISIONS,COACH_ENUMS,key_hash
from fixtures import roster_fixture,make_dbf
from test_localization_validation import eng

class LookupUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.main=MainWindow();self.main.load_folder(roster_fixture(Path(self.temp.name)/'roster'));self.errors=[];self.main.error=lambda e:self.errors.append(str(e))
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_all_user_mappings_and_future_team_codes(self):
        table=DbfTable(make_dbf([('TEAMCODE','N',3),('CONFERENCE','N',3),('DIVISION','N',3)],[dict(TEAMCODE=14,CONFERENCE=4,DIVISION=7)]))
        for field,expected in [('TEAMCODE',TEAM_CODES),('CONFERENCE',CONFERENCES),('DIVISION',DIVISIONS)]:
            box=self.main.field_widget(table,0,field,'teams.dbf');self.assertEqual([box.itemText(i) for i in range(box.count())],expected);box.setCurrentIndex(0);self.assertEqual(table.integer(0,field),0)
        coach=DbfTable(make_dbf([(field,'N',3) for field in COACH_ENUMS],[{}]))
        for field,expected in COACH_ENUMS.items():
            box=self.main.field_widget(coach,0,field,'coaches.dbf');self.assertEqual([box.itemText(i) for i in range(box.count())],expected)
    def test_localized_shoe_reload_and_lookup_column_are_read_only(self):
        root=Path(self.temp.name)/'game';(root/'loc').mkdir(parents=True);path=root/'loc/locale.eng';path.write_bytes(eng([(key_hash('TXT_CZ_',4),None,'Real Shoe Name')]))
        self.main.asset_store_override=AssetStore(root);r=self.main.roster;r.tables['shoesacc.dbf']=DbfTable(make_dbf([('ID','N',4),('LOCID','N',4),('TEXNAME','C',8)],[dict(ID=1,LOCID=4,TEXNAME='shoe01')]));a=DbfTable(make_dbf([('APPEARID','N',4),('HOMESHOE','N',4)],[dict(APPEARID=1,HOMESHOE=1)]));r.tables['appearance.dbf']=a;box=self.main.field_widget(a,0,'HOMESHOE','appearance.dbf');box.setParent(self.main);combo=box.findChild(W.QComboBox);self.assertIn('Real Shoe Name',combo.currentText());before={n:t.bytes() for n,t in r.tables.items()};path.write_bytes(eng([(key_hash('TXT_CZ_',4),None,'Updated Shoe Name')]));self.main.reload_lookup_names();self.assertIn('Updated Shoe Name',combo.currentText());self.assertEqual({n:t.bytes() for n,t in r.tables.items()},before)
        page=self.main.table_page('shoesacc.dbf',False);view=page.findChild(W.QTableView);model=view.model().sourceModel();column=model.columns.index('LOOKUP NAME');self.assertEqual(model.data(model.index(0,column)),'Updated Shoe Name');self.assertFalse(model.flags(model.index(0,column)) & QtCore.Qt.ItemFlag.ItemIsEditable);page.deleteLater()
    def test_audio_studio_is_disabled(self):
        menu=next(a.menu() for a in self.main.menuBar().actions() if a.text()=='Other Tools');action=next(a for a in menu.actions() if a.text()=='Audio Studio');self.assertFalse(action.isEnabled())
    def test_injury_and_drafted_team_selectors(self):
        r=self.main.roster;r.tables['injury.dbf']=DbfTable(make_dbf([('INJURYID','N',4),('NAME','C',30),('DURATION','N',3)],[dict(INJURYID=5,NAME='Ankle',DURATION=7)]));p=r.tables['players.dbf'];box=self.main.field_widget(p,0,'INJURYID','players.dbf');self.assertIn('Ankle',box.itemText(box.findData(5)));box.setCurrentIndex(box.findData(5));self.assertEqual(p.integer(0,'INJURYID'),5);draft=self.main.field_widget(p,0,'DRAFTEDBY','players.dbf');self.assertIn('Free Agents',draft.itemText(draft.findData(50)))
