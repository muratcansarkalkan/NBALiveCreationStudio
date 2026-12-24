# SPDX-License-Identifier: GPL-3.0-only
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile
import unittest
from datetime import date
from pathlib import Path
from PyQt6 import QtWidgets as W
from nba_live_studio import calculations as calc
from nba_live_studio.dbf import DbfError,DbfTable
from nba_live_studio.roster import Roster
from nba_live_studio.ui import MainWindow
from fixtures import make_dbf,roster_fixture


class Live07SupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster')
        self.roster=Roster(self.folder,'07')
    def tearDown(self):self.temp.cleanup()

    def test_07_auto_and_bulk_agree(self):
        p=self.roster.tables['players.dbf']
        self.roster.apply_auto(0,'all')
        self.assertEqual(p.integer(0,'OVERALLRTG'),calc.overall(p,0,'07'))
        self.assertFalse(self.roster.prepare_bulk('all').changes)
        with self.assertRaises(DbfError):self.roster.prepare_bulk('fss_enable')

    def test_from_scratch_07_player_is_structural_and_uses_07_age(self):
        row=self.roster.create_player(dict(first='New',last='Seven',team=50,position=4,rating=63,birth=date(1985,1,1)))
        p=self.roster.tables['players.dbf'];a=self.roster.tables['appearance.dbf'];ar=self.roster.appearance_row(row)
        self.assertEqual(p.integer(row,'OVERALLRTG'),77)
        self.assertEqual(a.integer(ar,'AGE'),21)
        self.assertEqual(p.integer(row,'SSTAR_HF'),0)
        package=self.roster.export_player(row);self.assertEqual(package['game'],'07');self.roster.check_package(package)

    def test_07_ui_fields_custom_body_and_extended_jersey_labels(self):
        players=self.roster.tables['players.dbf']
        fields=[(field.name,field.type,field.length,field.decimals) for field in players.fields]
        fss_fields=['HF','PM','PW','SCO','SCI','SH','STO','STI']
        fields += [(f'SSTAR_{suffix}','N',3) for suffix in fss_fields]
        fields += [(f'SS_{suffix}_ANI','N',2) for suffix in fss_fields]
        values={field.name:players.value(0,field.name) for field in players.fields}
        self.roster.tables['players.dbf']=DbfTable(make_dbf(fields,[values]))
        appearance=DbfTable(make_dbf([('APPEARID','N',10),('BODYTYPE','N',3)],[dict(APPEARID=1,BODYTYPE=3)]));self.roster.tables['appearance.dbf']=appearance
        gear=DbfTable(make_dbf([('ID','N',4),('TEAM','N',4),('NECKTYPE','N',2),('JERSEYTYPE','N',2)],[dict(ID=1,TEAM=0,NECKTYPE=5,JERSEYTYPE=8)]));self.roster.tables['teamgear.dbf']=gear
        window=MainWindow();window.game.setCurrentIndex(window.game.findData('07'));window.roster=self.roster
        body=window.field_widget(appearance,0,'BODYTYPE','appearance.dbf');self.assertIn('Custom / player-specific body',[body.itemText(i) for i in range(body.count())])
        neck=window.field_widget(gear,0,'NECKTYPE','teamgear.dbf');jersey=window.field_widget(gear,0,'JERSEYTYPE','teamgear.dbf')
        self.assertEqual(neck.currentText(),'Round Neck — Wide Shoulders');self.assertEqual(jersey.currentText(),'Europe Live Jersey')
        window.current_player=0;window.rebuild();self.assertGreaterEqual(next(i for i in range(window.editor.count()) if window.editor.tabText(i)=='Freestyle Superstar'),0)
        fss=next(window.editor.widget(i) for i in range(window.editor.count()) if window.editor.tabText(i)=='Freestyle Superstar')
        self.assertIn('eight FSS categories',fss.findChild(W.QLabel).text())
        window.confirm_discard=lambda:True;window.close();window.deleteLater();self.app.processEvents()

    def test_game_selector_and_documents_target_include_07(self):
        window=MainWindow();index=window.game.findData('07');self.assertGreaterEqual(index,0);window.game.setCurrentIndex(index)
        self.assertEqual(window.default_roster_dir().parts[-2:],('NBA LIVE 07','saves'))
        window.close();window.deleteLater()

    def test_07_special_team_slots_and_shared_coach_ids_are_valid(self):
        teams=self.roster.tables['teams.dbf'];teams.append(dict(TEAMNUM=41,CITYNAME='International',TEAMNAME='All-Stars',TEAMCODE=11))
        players=self.roster.tables['players.dbf'];players.set(0,'ORIGTEAM',-1);players.set(0,'TEAM',41);players.set(0,'ROSTERPOS',1)
        players.append(dict(PLAYERID=2,FNAME='Other',NAME='Player',TEAM=41,ORIGTEAM=-1,ROSTERPOS=1))
        self.roster.tables['coaches.dbf']=DbfTable(make_dbf([('COACHID','N',4),('TEAM','N',4)],[dict(COACHID=9,TEAM=0),dict(COACHID=9,TEAM=41)]))
        issues='\n'.join(self.roster.validate())
        self.assertNotIn('unknown ORIGTEAM -1',issues)
        self.assertNotIn('Team 41: duplicate slot',issues)
        self.assertNotIn('duplicate COACHID 9',issues)

