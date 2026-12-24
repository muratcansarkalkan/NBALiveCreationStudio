# SPDX-License-Identifier: GPL-3.0-only
import tempfile,unittest
from pathlib import Path
from PyQt6 import QtCore,QtWidgets as W
from nba_live_studio.ui import MainWindow
from nba_live_studio.asset_widgets import PreviewWidget
from nba_live_studio.dbf import DbfTable
from fixtures import roster_fixture,make_dbf

class TeamsJerseysTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.main=MainWindow();self.errors=[];self.main.error=lambda e:self.errors.append(str(e));self.main.load_folder(roster_fixture(Path(self.temp.name)/'roster'));tables=self.main.roster.tables
        tables['teams.dbf']=DbfTable(make_dbf([('TEAMNUM','N',4),('TEAMNAME','C',20),('CITYNAME','C',20),('TEAMABR2','C',2),('TEAMABR4','C',4),('OVERALL','N',3),('OFFPLAY1','N',4)],[dict(TEAMNUM=0,TEAMNAME='Celtics',CITYNAME='Boston',TEAMABR2='bo',TEAMABR4='bost',OVERALL=90),dict(TEAMNUM=1,TEAMNAME='Hawks',CITYNAME='Atlanta',TEAMABR2='at',TEAMABR4='atla',OVERALL=80)]))
        tables['teamgear.dbf']=DbfTable(make_dbf([('ID','N',4),('TEAM','N',4),('SHPNAME','C',8),('NECKTYPE','N',3),('NAMETYPE','N',3),('AUTOCOLOR','N',8)],[dict(ID=1,TEAM=0,SHPNAME='home',NECKTYPE=0,NAMETYPE=0),dict(ID=2,TEAM=0,SHPNAME='away',NECKTYPE=4,NAMETYPE=1),dict(ID=3,TEAM=1,SHPNAME='home',NECKTYPE=99,NAMETYPE=99)]));self.main.rebuild()
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_team_tabs_default_general_and_lazy_gui(self):
        page=self.main.pages.widget(1);tabs=page.findChild(W.QTabWidget,'team_editor');self.assertEqual([tabs.tabText(i) for i in range(tabs.count())],['General','Ratings','Playbook','Venue / Flags','GUI','All Fields']);self.assertEqual(tabs.currentIndex(),0);self.assertFalse(tabs.findChildren(PreviewWidget));tabs.setCurrentIndex(4);self.assertGreater(len(tabs.currentWidget().findChildren(PreviewWidget)),0)
    def test_general_edits_visible_in_all_fields(self):
        tabs=self.main.pages.widget(1).findChild(W.QTabWidget,'team_editor');edit=tabs.currentWidget().findChild(W.QLineEdit,'TEAMNAME');edit.setText('Renamed');edit.editingFinished.emit();tabs.setCurrentIndex(5);self.assertEqual(tabs.currentWidget().findChild(W.QLineEdit,'TEAMNAME').text(),'Renamed');self.assertFalse(self.errors)
    def test_team_selection_preserves_selected_editor_tab(self):
        page=self.main.pages.widget(1);tabs=page.findChild(W.QTabWidget,'team_editor');tabs.setCurrentIndex(1);view=page.findChild(W.QTableView,'teams.dbf_view');view.setCurrentIndex(view.model().index(1,0));self.app.processEvents();tabs=next(t for t in page.findChildren(W.QTabWidget,'team_editor') if not t.isHidden());self.assertEqual(tabs.tabText(tabs.currentIndex()),'Ratings')
    def test_jersey_filter_combines_team_and_text_and_clears_preview(self):
        page=self.main.pages.widget(3);teams=page.findChild(W.QComboBox,'jersey_team_filter');view=page.findChild(W.QTableView,'teamgear.dbf_view');proxy=view.model();self.assertEqual(proxy.rowCount(),3);teams.setCurrentIndex(teams.findData(0));self.assertEqual(proxy.rowCount(),2)
        search=next(w for w in page.findChildren(W.QLineEdit) if w.placeholderText()=='Filter rows');search.setText('away');self.assertEqual(proxy.rowCount(),1);self.assertEqual(proxy.data(proxy.index(0,2)),'away');teams.setCurrentIndex(teams.findData(1));self.assertEqual(proxy.rowCount(),0);self.assertFalse(view.currentIndex().isValid());search.clear();self.assertEqual(proxy.rowCount(),1);self.assertEqual(proxy.sourceModel().table.integer(proxy.mapToSource(view.currentIndex()).row(),'TEAM'),1)
    def test_neck_and_name_dropdown_mapping_and_unknown_preservation(self):
        table=self.main.roster.tables['teamgear.dbf'];neck=self.main.field_widget(table,0,'NECKTYPE','teamgear.dbf');name=self.main.field_widget(table,0,'NAMETYPE','teamgear.dbf');self.assertEqual([neck.itemText(i) for i in range(neck.count())],['Round Neck','V-Neck','T-Neck','V-Neck — Wide Shoulders','V-Neck — Triangle Detail']);self.assertEqual(name.itemText(0),'Name arched over number');self.assertEqual(name.itemText(1),'Name horizontal over number');neck.setCurrentIndex(3);name.setCurrentIndex(1);self.assertEqual(table.integer(0,'NECKTYPE'),3);self.assertEqual(table.integer(0,'NAMETYPE'),1)
        before=table.raw(2,'NECKTYPE');unknown=self.main.field_widget(table,2,'NECKTYPE','teamgear.dbf');self.assertIn('99',unknown.currentText());self.assertEqual(table.raw(2,'NECKTYPE'),before)
    def test_jersey_details_dropdowns_edit_selected_filtered_row(self):
        page=self.main.pages.widget(3);teams=page.findChild(W.QComboBox,'jersey_team_filter');teams.setCurrentIndex(teams.findData(1));view=page.findChild(W.QTableView,'teamgear.dbf_view');row=view.model().mapToSource(view.currentIndex()).row();self.assertEqual(row,2)
        # Retired preview widgets wait for Qt deferred deletion; select the live panel.
        self.app.sendPostedEvents(None,QtCore.QEvent.Type.DeferredDelete)
        boxes=[b for group in page.findChildren(W.QGroupBox) if group.title()=='Jersey Details' for b in group.findChildren(W.QComboBox)];self.assertEqual(len(boxes),2);boxes[0].setCurrentIndex(boxes[0].findData(2));self.assertEqual(self.main.roster.tables['teamgear.dbf'].integer(2,'NECKTYPE'),2);self.assertEqual(self.main.roster.tables['teamgear.dbf'].integer(0,'NECKTYPE'),0)
