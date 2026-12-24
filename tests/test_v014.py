# SPDX-License-Identifier: GPL-3.0-only
import os,subprocess,sys,tempfile,unittest
from pathlib import Path
from nba_live_studio.assets import AssetStore
from asset_fixtures import big,scene

class RegressionTests(unittest.TestCase):
    def test_roster_manager_to_players_native_crash_regression(self):
        root=Path(__file__).resolve().parent.parent
        env=os.environ.copy();env['QT_QPA_PLATFORM']='offscreen';env['PYTHONPATH']=os.pathsep.join((str(root),str(root/'tests')))
        result=subprocess.run([sys.executable,str(root/'tests/roster_switch_probe.py')],cwd=root,env=env,capture_output=True,text=True,timeout=45)
        self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr);self.assertIn('ROSTER_SWITCH_OK',result.stdout)
    def test_faces_loose_asset_case_insensitive(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'FaCeS').mkdir();path=root/'FaCeS/PLYRPRTS~TEST.BIG';path.write_bytes(scene());ref=AssetStore(root).resolve('plyrprts~test.big','plyrprts.viv');self.assertEqual(ref.path,path);self.assertIsNone(ref.entry)
    def test_nba_and_faces_archive_locations(self):
        for folder in ('nba','faces'):
            with self.subTest(folder=folder),tempfile.TemporaryDirectory() as d:
                root=Path(d);(root/folder).mkdir();(root/folder/'plyrprts.viv').write_bytes(big({'plyrprts~test.big':scene()}));ref=AssetStore(root).resolve('plyrprts~test.big','plyrprts.viv');self.assertEqual(ref.path.parent,root/folder);self.assertEqual(ref.entry,'plyrprts~test.big')
    def test_loose_override_priority_remains_sgsm_then_nba(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for folder in ('sgsm','nba','faces'):
                (root/folder).mkdir();(root/folder/'test.big').write_bytes(scene())
            store=AssetStore(root);self.assertEqual(store.resolve('test.big').path.parent,root/'sgsm');(root/'sgsm/test.big').unlink();self.assertEqual(store.resolve('test.big').path.parent,root/'nba');(root/'nba/test.big').unlink();self.assertEqual(store.resolve('test.big').path.parent,root/'faces')
    def test_faces_uniform_archive_and_active_override_install(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'faces/uniforms').mkdir(parents=True);(root/'faces/uniforms/test.viv').write_bytes(big({'test.big':scene()}));store=AssetStore(root);self.assertEqual(store.resolve('test.big','test.viv',True).path.parent,root/'faces/uniforms')
            path=root/'faces/test.big';path.write_bytes(scene());store.install('test.big',scene(),'test.viv');self.assertEqual(store.resolve('test.big','test.viv').path,path);self.assertTrue(list((root/'StudioAssetBackups').rglob('test.big')))
