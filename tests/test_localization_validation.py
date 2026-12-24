# SPDX-License-Identifier: GPL-3.0-only
import struct,tempfile,unittest
from pathlib import Path
from nba_live_studio.lookups import EaLocalization,LocalizationCatalog,LookupNames,key_hash
from nba_live_studio.roster import Roster
from nba_live_studio.dbf import DbfTable
from nba_live_studio.ea import AssetError
from fixtures import roster_fixture,make_dbf


def eng(entries):
    count=len(entries);data=bytearray(8+count*12);struct.pack_into('<II',data,0,0x10100,count)
    for i,(h,key,value) in enumerate(entries):
        struct.pack_into('<I',data,8+4*i,h)
        for base,text in ((8+4*count,key),(8+8*count,value)):
            at=0 if text is None else len(data);struct.pack_into('<I',data,base+4*i,at)
            if text is not None:data.extend(text if isinstance(text,bytes) else text.encode('utf-8'));data.append(0)
    return bytes(data)


class LocalizationTests(unittest.TestCase):
    def test_hash_collision_literal_and_stripped_keys(self):
        h=key_hash('TXT_CZ_',12);self.assertEqual(h,key_hash('TXT_CZ_',21));t=EaLocalization(eng([(h,'TXT_CZ_12','Twelve'),(h,'TXT_CZ_21','Twenty one')]));self.assertEqual(t.lookup(h,'TXT_CZ_12'),'Twelve');self.assertEqual(t.lookup(h,'TXT_CZ_21'),'Twenty one');self.assertEqual(t.lookup(h,'TXT_CZ_99'),'')
        t=EaLocalization(eng([(h,None,'Stripped')]));self.assertEqual(t.lookup(h,'TXT_CZ_12'),'Stripped');self.assertEqual(EaLocalization(eng([(h,None,'One'),(h,None,'Two')])).lookup(h,'TXT_CZ_12'),'')
    def test_utf8_latin1_and_corrupt_offsets(self):
        t=EaLocalization(eng([(1,'a','Türkçe'),(2,'b',b'caf\xe9')]));self.assertEqual(t.lookup(1,'a'),'Türkçe');self.assertEqual(t.lookup(2,'b'),'café');data=bytearray(eng([(1,'a','v')]));struct.pack_into('<I',data,16,999999)
        with self.assertRaises(AssetError):EaLocalization(data)
        with self.assertRaises(AssetError):EaLocalization(b'bad')
    def test_catalog_priority_and_case_insensitive_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'LoC').mkdir();h=key_hash('TXT_CZ_',5);(root/'LoC/LOCALE.ENG').write_bytes(eng([(h,None,'First')]));(root/'LoC/gameloc.eng').write_bytes(eng([(h,None,'Second')]));catalog=LocalizationCatalog(root);self.assertEqual(catalog.lookup('TXT_CZ_',5),'First');self.assertEqual(len(catalog.sources),2)
    def test_generic_shoes_sock_and_headband_names(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Roster(roster_fixture(root/'roster'));(root/'loc').mkdir()
            entries=[(key_hash(prefix,n),None,text) for prefix,n,text in [('TXT_CP_SHOE_ACC_GENERIC_',1,'Generic One'),('TXT_CP_SHOE_ACC_GENERIC_',2,'Generic Two'),('TXT_CP_SOCK_ACC_RETRO_',1,'Retro Sock'),('TXT_CZ_',42,'Black NBA Sock'),('TXT_CP_MULTICOLORED_HEADBAND_',1,'Multicolor Band'),('TXT_CP_NBA_HEADBAND_',10,'NBA Band 10')]];entries.extend([(78508,None,'Team Headband'),(72546,None,'Solid Headband')]);(root/'loc/locale.eng').write_bytes(eng(entries))
            fields=[('ID','N',4),('LOCID','N',4),('COLOURTYPE','N',2),('SHOEBRAND','N',2),('TEXNAME','C',12)]
            r.tables['shoesacc.dbf']=DbfTable(make_dbf(fields,[dict(ID=20,SHOEBRAND=4),dict(ID=10,SHOEBRAND=4)]));r.tables['sockacc.dbf']=DbfTable(make_dbf(fields,[dict(ID=1,LOCID=41,COLOURTYPE=1),dict(ID=2,LOCID=5,COLOURTYPE=2),dict(ID=3,COLOURTYPE=3)]));r.tables['headacc.dbf']=DbfTable(make_dbf(fields,[dict(ID=1,COLOURTYPE=0),dict(ID=2,COLOURTYPE=2),dict(ID=3,COLOURTYPE=3),dict(ID=4,COLOURTYPE=5,TEXNAME='hb10')]))
            names=LookupNames(r,LocalizationCatalog(root));self.assertEqual([names.name('shoesacc.dbf',i) for i in range(2)],['Generic Two','Generic One']);self.assertEqual(names.name('sockacc.dbf',1),'Black NBA Sock');self.assertEqual(names.name('sockacc.dbf',2),'Retro Sock');self.assertEqual([names.name('headacc.dbf',i) for i in range(4)],['Team Headband','Solid Headband','Multicolor Band','NBA Band 10'])
    def test_05_fallback_and_unresolved_06_do_not_invent_names(self):
        with tempfile.TemporaryDirectory() as d:
            r=Roster(roster_fixture(Path(d)));r.tables['shoesacc.dbf']=DbfTable(make_dbf([('ID','N',4),('LOCID','N',4)],[dict(ID=1,LOCID=999)]));names=LookupNames(r,LocalizationCatalog());self.assertIn('Unresolved',names.name('shoesacc.dbf',0));r.game='05';self.assertEqual(names.name('shoesacc.dbf',0),'Air Jordan I')


class ValidationTests(unittest.TestCase):
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.r=Roster(roster_fixture(Path(self.temp.name)));self.p=self.r.tables['players.dbf']
    def tearDown(self):self.temp.cleanup()
    def table(self,name,fields,rows):self.r.tables[name]=DbfTable(make_dbf(fields,rows));return self.r.tables[name]
    def test_foreign_keys_and_validation_never_modify_bytes(self):
        self.table('career.dbf',[('PLAYERID','N',5)],[dict(PLAYERID=999)])
        self.table('coaches.dbf',[('COACHID','N',4),('TEAM','N',4)],[dict(COACHID=5,TEAM=999),dict(COACHID=5,TEAM=0)])
        self.table('teamgear.dbf',[('ID','N',4),('TEAM','N',4)],[dict(ID=1,TEAM=999),dict(ID=1,TEAM=0)])
        before={n:t.bytes() for n,t in self.r.tables.items()};issues='\n'.join(self.r.validate())
        for text in ('career.dbf','coaches.dbf','teamgear.dbf','duplicate COACHID','duplicate ID','unknown TEAM 999'):self.assertIn(text,issues)
        self.assertEqual({n:t.bytes() for n,t in self.r.tables.items()},before)
    def test_birth_school_injury_and_location_foreign_keys(self):
        self.table('birthtown.dbf',[('ID','N',4),('BSTATEID','N',4)],[dict(ID=3,BSTATEID=99)]);self.table('birthstate.dbf',[('ID','N',4)],[dict(ID=1)]);self.table('schools.dbf',[('SCHOOLID','N',4)],[dict(SCHOOLID=2)]);self.table('injury.dbf',[('INJURYID','N',4)],[dict(INJURYID=4)]);self.table('location.dbf',[('LOCATIONID','N',4)],[dict(LOCATIONID=5)]);self.table('teams.dbf',[('TEAMNUM','N',4),('LOCATIONID','N',4)],[dict(TEAMNUM=0,LOCATIONID=99)]);self.p.set(0,'BTOWNID',999);self.p.set(0,'SCHOOLNUM',999);self.p.set(0,'INJURYID',999);issues='\n'.join(self.r.validate())
        for field in ('BTOWNID','BSTATEID','SCHOOLNUM','INJURYID','LOCATIONID'):self.assertIn('unknown '+field,issues)
    def test_missing_optional_lookup_is_not_guessed(self):
        self.p.set(0,'BTOWNID',999);self.p.set(0,'INJURYID',999);issues='\n'.join(self.r.validate());self.assertNotIn('unknown BTOWNID',issues);self.assertNotIn('unknown INJURYID',issues)
    def test_free_agents_code_three_has_no_lineup_limit(self):
        self.p.set(0,'TEAM',50)
        for i in range(20):self.p.append(dict(PLAYERID=i+2,TEAM=50,ROSTERPOS=0))
        self.assertTrue(self.r._special(50));issues='\n'.join(self.r.validate());self.assertNotIn('Team 50: duplicate slot',issues);self.assertNotIn('Team 50: 21 active players',issues)
    def test_active_team_over_limit_and_removed_coaches_ignored(self):
        for i in range(15):self.p.append(dict(PLAYERID=i+2,TEAM=0,ROSTERPOS=i))
        self.table('coaches.dbf',[('COACHID','N',4),('TEAM','N',4),('DELETED','L',1)],[dict(COACHID=1,TEAM=999,DELETED=True)]);issues='\n'.join(self.r.validate());self.assertIn('16 active players exceeds 15',issues);self.assertNotIn('coaches.dbf row',issues)

    def test_missing_core_tables_and_blank_required_foreign_key(self):
        del self.r.tables['appearance.dbf'];del self.r.tables['teams.dbf'];self.table('coaches.dbf',[('COACHID','N',4),('TEAM','N',4)],[dict(COACHID=1)]);issues='\n'.join(self.r.validate());self.assertIn('appearance.dbf is missing',issues);self.assertIn('teams.dbf is missing',issues)
        self.table('teams.dbf',[('TEAMNUM','N',4)],[dict(TEAMNUM=0)]);self.r.tables['coaches.dbf'].set(0,'TEAM','');self.assertIn('missing TEAM','\n'.join(self.r.validate()))
