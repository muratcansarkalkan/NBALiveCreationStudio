# SPDX-License-Identifier: GPL-3.0-only
import struct,tempfile,unittest
from pathlib import Path
from PyQt6 import QtCore,QtWidgets as W
from nba_live_studio import ea
from nba_live_studio.ui import MainWindow
from nba_live_studio.dbf import DbfError,DbfTable
from nba_live_studio.roster import Roster
from nba_live_studio.assets import AssetRef,AssetStore
from fixtures import roster_fixture,make_dbf
from asset_fixtures import fsh,numbered_scene


class FormatTests(unittest.TestCase):
    def test_flagged_fsh_decodes_base_level(self):
        data=bytearray(fsh(name='texture0:buni'));offset=struct.unpack_from('>I',data,16)[0];struct.pack_into('<H',data,offset+2,0x2000)
        decoded=ea.parse_fsh(data);self.assertEqual(decoded[0].rgba.shape,(2,2,4));self.assertEqual(decoded[0].rgba[0,0].tolist(),[240,90,30,128])
        struct.pack_into('<H',data,offset+2,0x4000)
        with self.assertRaises(ea.AssetError):ea.parse_fsh(data)
    def test_authored_single_and_two_digit_placements(self):
        apt,const,package=numbered_scene()
        for number,expected in [('7',[118]),('23',[96,131]),('00',[94,128]),('0',[111])]:
            items=ea.display_list(apt,const,number=number);self.assertEqual([i['matrix'][4] for i in items],expected);self.assertTrue(all(i['matrix'][5]==124 for i in items));self.assertGreater(ea.render_big(package,number=number).rgba[:,:,3].max(),0)
    def test_number_missing_metadata_is_explicit(self):
        apt,const,package=numbered_scene()
        with self.assertRaisesRegex(ea.AssetError,'digit_9'):ea.display_list(apt,const,number='9')
        with self.assertRaises(ea.AssetError):ea.display_list(apt,const,number='100')
    def test_number_part_of_render_cache_key(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'jersey.big';path.write_bytes(numbered_scene()[2]);store=AssetStore(d);ref=AssetRef(path.name,path.name,path)
            one=store.render(ref,number='7');two=store.render(ref,number='23');self.assertIsNot(one,two);self.assertIs(one,store.render(ref,number='7'))

    def test_digit_external_image_id_resolves_fsh_texture(self):
        from asset_fixtures import big,ebo
        apt,const,package=numbered_scene();apt=bytearray(apt);struct.pack_into('<I',apt,408,7)
        package=big({'jersey.apt':bytes(apt),'jersey.const':const,'jersey.ebo':ebo(),'jersey.fsh':fsh(name='7')})
        self.assertGreater(ea.render_big(package,number='23').rgba[:,:,3].max(),0)


class ManagerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=roster_fixture(Path(self.temp.name)/'roster');self.main=MainWindow();self.main.error=lambda e:self.fail(str(e));self.main.load_folder(self.folder)
    def tearDown(self):self.main.confirm_discard=lambda:True;self.main.close();self.main.deleteLater();self.app.processEvents();self.temp.cleanup()
    def add(self,identity,slot,overall=50,team=0):
        return self.main.roster.tables['players.dbf'].append({'PLAYERID':identity,'TEAM':team,'ROSTERPOS':slot,'FNAME':'Test','NAME':str(identity),'OVERALLRTG':overall,'NUMBER':identity%100})
    def test_numeric_id_sort_and_source_mapping(self):
        p=self.main.roster.tables['players.dbf']
        for identity in (10,100,2,0,1001):self.add(identity,identity%15)
        self.main.rebuild();proxy=self.main.player_proxy;proxy.sort(0,QtCore.Qt.SortOrder.AscendingOrder)
        self.assertEqual([int(proxy.data(proxy.index(i,0))) for i in range(proxy.rowCount())],[0,1,2,10,100,1001]);self.main.player_table.setCurrentIndex(proxy.index(2,0));self.assertEqual(p.integer(self.main.current_player,'PLAYERID'),2)
    def test_college_selection_writes_id_and_filters_05(self):
        p=self.main.roster.tables['players.dbf'];box=self.main.field_widget(p,0,'SCHOOLNUM','players.dbf');self.assertIsInstance(box,W.QComboBox);box.setCurrentIndex(box.findData(2));self.assertEqual(p.integer(0,'SCHOOLNUM'),2);self.assertIn('Alabama',box.currentText())
        count=box.count();self.main.roster.game='05';other=self.main.field_widget(p,0,'SCHOOLNUM','players.dbf');self.assertLess(other.count(),count)
    def test_other_tools_disabled(self):
        menu=next(a.menu() for a in self.main.menuBar().actions() if a.text()=='Other Tools')
        self.assertEqual([a.text() for a in menu.actions() if not a.isEnabled()],['Headshape Wizard','Jersey Editor','Audio Studio'])
    def test_best_player_highest_overall_and_id_tie(self):
        row=self.add(2,1,99);self.add(3,2,99);self.add(4,3,100,team=50);self.assertEqual(self.main.best_player(0),row)
    def test_swapping_starter_and_bench_persists(self):
        p=self.main.roster.tables['players.dbf'];p.set(0,'ROSTERPOS',0);row=self.add(2,5);before=p.value(0,'FNAME');self.main.roster.assign_slot(row,0)
        self.assertEqual(p.integer(0,'ROSTERPOS'),5);self.assertEqual(p.integer(row,'ROSTERPOS'),0);self.assertEqual(p.value(0,'FNAME'),before);self.main.roster.save(self.folder);loaded=Roster(self.folder);self.assertEqual(loaded.tables['players.dbf'].integer(row,'ROSTERPOS'),0)
    def test_duplicate_swap_rejects_without_mutation(self):
        p=self.main.roster.tables['players.dbf'];p.set(0,'ROSTERPOS',0);self.add(2,1);self.add(3,1);snapshot=p.bytes()
        with self.assertRaises(DbfError):self.main.roster.assign_slot(0,1)
        self.assertEqual(p.bytes(),snapshot)
    def test_manager_transfer_and_court_assignment(self):
        p=self.main.roster.tables['players.dbf'];p.set(0,'ROSTERPOS',0);row=self.add(2,5);pool=self.add(3,0,team=50);manager=self.main.manager;manager.team.setCurrentIndex(manager.team.findData(0));manager.refresh();manager.table.selectRow(manager.rows.index(row));manager.assign(0)
        self.assertEqual(p.integer(row,'ROSTERPOS'),0);self.assertEqual(p.integer(0,'ROSTERPOS'),5);manager.pool.selectRow(manager.pool_rows.index(pool));manager.add_player();self.assertEqual(p.integer(pool,'TEAM'),0);self.assertEqual(len(manager.court.cards),5);self.assertEqual(len({p.integer(i,'ROSTERPOS') for i in (0,row,pool)}),3)
    def test_full_team_transfer_does_not_mutate_player(self):
        p=self.main.roster.tables['players.dbf'];p.set(0,'ROSTERPOS',0)
        for i in range(1,15):self.add(i+1,i)
        row=self.add(100,0,team=50);snapshot=p.bytes()
        with self.assertRaises(DbfError):self.main.roster.move_player(row,0)
        self.assertEqual(p.bytes(),snapshot)

    def test_jersey_spec_uses_best_player_number(self):
        tables=self.main.roster.tables
        tables['teams.dbf']=DbfTable(make_dbf([('TEAMNUM','N',4),('TEAMABR2','C',2),('TEAMABR4','C',4)],[dict(TEAMNUM=0,TEAMABR2='at',TEAMABR4='atla')]))
        tables['teamgear.dbf']=DbfTable(make_dbf([('TEAM','N',4),('SHPNAME','C',8)],[dict(TEAM=0,SHPNAME='c93h')]))
        row=self.add(23,1,99);tables['players.dbf'].set(row,'NUMBER',23)
        from nba_live_studio.asset_widgets import PreviewWidget
        page=self.main.jersey_previews(0);preview=next(w for w in page.findChildren(PreviewWidget) if w.title()=='Jersey Portrait')
        self.assertEqual(preview.spec_getter().number,'23');self.assertEqual(preview.spec_getter().name,'jerseys~at~at_c93h.big');page.deleteLater()
    def test_all_court_portraits_load_and_render_at_native_size(self):
        from asset_fixtures import scene
        from nba_live_studio.asset_widgets import PreviewWidget
        game=Path(self.temp.name)/'game';(game/'sgsm').mkdir(parents=True);(game/'sgsm/plyrprts~TEST.big').write_bytes(scene());self.main.asset_store_override=AssetStore(game)
        p=self.main.roster.tables['players.dbf'];p.set(0,'ROSTERPOS',0);p.set(0,'PLAYERPKG','TEST')
        for i in range(1,5):p.set(self.add(i+1,i),'PLAYERPKG','TEST')
        self.main.show();self.main.navigation.setCurrentIndex(7);QtCore.QThreadPool.globalInstance().waitForDone(5000);self.app.processEvents()
        court=self.main.manager.court;image=court.grab().toImage()
        for card in court.cards:
            preview=card.findChild(PreviewWidget);self.assertIsNotNone(preview.image);self.assertEqual(preview.image.size(),QtCore.QSize(128,128))
            pixel=image.pixelColor(card.x()+35,card.y()+32)
            self.assertGreater(pixel.red(),pixel.green())
