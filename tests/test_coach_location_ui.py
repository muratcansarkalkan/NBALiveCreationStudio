# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest
from pathlib import Path
from PyQt6 import QtWidgets as W
from nba_live_studio.ui import MainWindow
from nba_live_studio.dbf import DbfTable
from fixtures import roster_fixture,make_dbf

class CoachLocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.main=MainWindow();self.errors=[];self.main.error=lambda e:self.errors.append(str(e));self.main.load_folder(roster_fixture(Path(self.temp.name)/'roster'));tables=self.main.roster.tables
        tables['teams.dbf']=DbfTable(make_dbf([('TEAMNUM','N',4),('TEAMNAME','C',20),('TEAMCODE','N',3),('LOCATIONID','N',4),('CONFERENCE','N',3),('DIVISION','N',3)],[dict(TEAMNUM=0,TEAMNAME='Celtics',TEAMCODE=0,LOCATIONID=5,CONFERENCE=1,DIVISION=2),dict(TEAMNUM=50,TEAMNAME='Free Agents',TEAMCODE=5)]))
        tables['location.dbf']=DbfTable(make_dbf([('LOCATIONID','N',4),('CITY','C',20),('STATE','C',20),('STADIUM','C',30),('DELETED','L',1)],[dict(LOCATIONID=5,CITY='Boston',STATE='MA',STADIUM='Garden'),dict(LOCATIONID=12,CITY='Atlanta',STATE='GA',STADIUM='Arena'),dict(LOCATIONID=13,CITY='Removed',DELETED=True)]))
        self.coaches=DbfTable(make_dbf([('COACHID','N',4),('FIRSTNAME','C',20),('LASTNAME','C',20),('TEAM','N',4),('HEIGHT','N',3),('WEIGHT','N',4),('COLOR','N',3),('BODYTYPE','N',3),('EYECOLOR','N',3),('EYEWEAR','N',3),('SUIT','N',3),('BEHAVIOR','N',3)],[dict(COACHID=1,FIRSTNAME='Coach',LASTNAME='One',TEAM=0,HEIGHT=75),dict(COACHID=2,FIRSTNAME='Coach',LASTNAME='Two',TEAM=50,HEIGHT=76)]));tables['coaches.dbf']=self.coaches;self.main.rebuild()
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_conference_verified_values_and_unknown_preservation(self):
        table=self.main.roster.tables['teams.dbf'];box=self.main.field_widget(table,0,'CONFERENCE','teams.dbf');self.assertEqual([box.itemText(i) for i in range(box.count())],['West','East','East/West All-Stars/International Teams/Rookie & Sophomores','Referee','Decade All-Stars/Retired/Rookie/Free Agents']);self.assertEqual(box.currentData(),1);box.setCurrentIndex(0);self.assertEqual(table.integer(0,'CONFERENCE'),0);table.set(0,'CONFERENCE',99);raw=table.raw(0,'CONFERENCE');box=self.main.field_widget(table,0,'CONFERENCE','teams.dbf');self.assertIn('99',box.currentText());self.assertEqual(table.raw(0,'CONFERENCE'),raw)
    def test_location_search_labels_ids_and_deleted_rows(self):
        table=self.main.roster.tables['teams.dbf'];box=self.main.field_widget(table,0,'LOCATIONID','teams.dbf');self.assertTrue(box.isEditable());self.assertIn('Boston, MA — Garden',box.currentText());self.assertEqual(box.findData(13),-1);box.setCurrentIndex(box.findData(12));self.assertEqual(table.integer(0,'LOCATIONID'),12)
    def test_location_absent_preserves_current_id(self):
        del self.main.roster.tables['location.dbf'];table=self.main.roster.tables['teams.dbf'];before=table.raw(0,'LOCATIONID');box=self.main.field_widget(table,0,'LOCATIONID','teams.dbf');self.assertIsInstance(box,W.QComboBox);self.assertEqual(table.raw(0,'LOCATIONID'),before)
    def test_coach_panel_tabs_team_choices_and_name_aliases(self):
        page=self.main.pages.widget(2);tabs=page.findChild(W.QTabWidget,'coach_editor');self.assertEqual([tabs.tabText(i) for i in range(tabs.count())],['General','Appearance','All Fields']);self.assertEqual(tabs.currentIndex(),0);self.assertIsNotNone(tabs.currentWidget().findChild(W.QLineEdit,'FIRSTNAME'));view=page.findChild(W.QTableView,'coaches.dbf_view');row=view.model().mapToSource(view.currentIndex()).row();team=tabs.currentWidget().findChild(W.QComboBox,'TEAM');self.assertIsNotNone(team);self.assertIn('Celtics',team.itemText(team.findData(0)));team.setCurrentIndex(team.findData(0));self.assertEqual(self.coaches.integer(row,'TEAM'),0);self.assertFalse(self.errors)
    def test_coach_appearance_refresh_and_unverified_fields_remain_numeric(self):
        tabs=self.main.pages.widget(2).findChild(W.QTabWidget,'coach_editor');tabs.setCurrentIndex(1)
        for field in ('SUIT',):self.assertIsInstance(tabs.currentWidget().findChild(W.QLineEdit,field),W.QLineEdit)
        tabs.setCurrentIndex(0);name=tabs.currentWidget().findChild(W.QLineEdit,'LASTNAME');name.setText('Changed');name.editingFinished.emit();tabs.setCurrentIndex(2);self.assertEqual(tabs.currentWidget().findChild(W.QLineEdit,'LASTNAME').text(),'Changed')
    def test_teamcode_and_division_use_confirmed_user_mappings(self):
        table=self.main.roster.tables['teams.dbf']
        for field in ('TEAMCODE','DIVISION'):self.assertIsInstance(self.main.field_widget(table,0,field,'teams.dbf'),W.QComboBox)
