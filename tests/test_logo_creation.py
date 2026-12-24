# SPDX-License-Identifier: GPL-3.0-only
import io,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from PyQt6 import QtWidgets as W
from nba_live_studio import ea
from nba_live_studio.assets import AssetStore
from nba_live_studio.logo_creation import (logo_types,dimensions,build_logo,install_logo,photoshop_template,export_templates,higher_priority_override,_base)
from nba_live_studio.logo_dialog import LogoCreatorDialog
from nba_live_studio.ui import MainWindow
from fixtures import roster_fixture

class LogoCreationTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def png(self,spec,color=(25,100,210,170)):
        p=self.root/'logo.png';Image.new('RGBA',dimensions(spec),color).save(p);return p
    def test_all_real_bases_replace_pixels_preserve_geometry_and_headers(self):
        for game in ('05','06'):
            for spec in logo_types(game):
                with self.subTest(game=game,key=spec.key):
                    built=build_logo(spec,'bost' if spec.key=='trans' else 'bo',self.png(spec));original,entries,t=_base(spec)
                    if spec.key=='trans':self.assertEqual(built.name,'bost_trans.fsh');result=built.data
                    else:
                        generated=ea.unpack_big(built.data);result=generated[t.member.replace('aq','bo')]
                        for name,data in entries.items():
                            new=generated[name.replace('aq','bo')]
                            if name.endswith(('.apt','.const')):self.assertEqual(new,data)
                            if name.endswith('.ebo'):self.assertEqual(new,data.replace((Path(name).stem+'1\0').encode(),(Path(name).stem.replace('aq','bo')+'1\0').encode()))
                    tex=ea.parse_fsh(result)[0].rgba;self.assertEqual(tex.shape[:2],(t.height,t.width));self.assertEqual(len(built.data),len(original))
                    if t.fmt==0x7d:self.assertTrue(np.all(tex==np.array((25,100,210,170))))
                    else:self.assertLess(np.abs(tex[:,:,:3].astype(int)-np.array((25,100,210))).max(),12);self.assertTrue(np.all(tex[:,:,3]==170))
                    self.assertEqual(result[:t.payload],entries[t.member][:t.payload]);self.assertEqual(result[t.payload+t.length:],entries[t.member][t.payload+t.length:])
    def test_dimension_mismatch_rejected(self):
        spec=logo_types('06')[2];p=self.root/'bad.png';Image.new('RGBA',(64,256)).save(p)
        with self.assertRaisesRegex(ea.AssetError,'256×64'):build_logo(spec,'bo',p)
        self.assertFalse((self.root/'nba').exists())
    def test_non_png_animation_and_invalid_codes(self):
        spec=logo_types('06')[0];p=self.root/'image.png';Image.new('RGB',dimensions(spec)).save(p,format='JPEG')
        with self.assertRaisesRegex(ea.AssetError,'PNG'):build_logo(spec,'bo',p)
        png=self.png(spec)
        for code in ('../bo','b','bost','b/','éé',' b: '):
            with self.assertRaises(ea.AssetError):build_logo(spec,code,png)
        Image.new('RGBA',dimensions(spec),(1,2,3,255)).save(p,format='PNG',save_all=True,append_images=[Image.new('RGBA',dimensions(spec),(3,2,1,255))])
        with self.assertRaisesRegex(ea.AssetError,'single-frame'):build_logo(spec,'bo',p)
    def test_transparent_png_alpha_retained(self):
        spec=logo_types('06')[0];rgba=np.zeros((256,256,4),dtype=np.uint8);rgba[10:80,20:90]=[200,10,100,90];p=self.root/'alpha.png';Image.fromarray(rgba).save(p)
        built=build_logo(spec,'bo',p);result=ea.parse_fsh(ea.unpack_big(built.data)['bo_l.fsh'])[0].rgba;np.testing.assert_array_equal(result,rgba)
    def test_psd_layers_dimensions_all_bases(self):
        for game in ('05','06'):
            for spec in logo_types(game):
                data=photoshop_template(spec);im=Image.open(io.BytesIO(data));im.load();self.assertEqual(im.size,dimensions(spec));self.assertEqual(im.mode,'RGBA');self.assertEqual(im.getchannel('A').getextrema(),(0,0));self.assertIn(b'Your logo - export PNG',data);self.assertIn(b'Base reference - hidden',data);self.assertIn(b'8BIMnorm'+bytes((255,0,2,0)),data)
    def test_export_does_not_overwrite(self):
        folder=self.root/'templates';paths=export_templates('06',folder);self.assertEqual(len(paths),9);first=paths[0].read_bytes()
        with self.assertRaises(ea.AssetError):export_templates('06',folder)
        self.assertEqual(paths[0].read_bytes(),first)
    def test_install_nba_backup_case_priority(self):
        spec=logo_types('06')[0];built=build_logo(spec,'bo',self.png(spec));store=AssetStore(self.root);nba=self.root/'NBA';nba.mkdir();old=nba/built.name.upper();old.write_bytes(b'old');sgsm=self.root/'sgsm';sgsm.mkdir();shadow=sgsm/built.name;shadow.write_bytes(b'shadow')
        target,backup=install_logo(store,built);self.assertEqual(target,old);self.assertEqual(backup.read_bytes(),b'old');self.assertEqual(old.read_bytes(),built.data);self.assertEqual(shadow.read_bytes(),b'shadow');self.assertEqual(higher_priority_override(store,built.name),shadow)
    def test_atomic_write_failure_keeps_original(self):
        spec=logo_types('06')[0];built=build_logo(spec,'bo',self.png(spec));store=AssetStore(self.root);nba=self.root/'nba';nba.mkdir();target=nba/built.name;target.write_bytes(b'old')
        with patch('nba_live_studio.assets.os.replace',side_effect=OSError('blocked')):
            with self.assertRaises(OSError):install_logo(store,built)
        self.assertEqual(target.read_bytes(),b'old')
    def test_symlink_and_unknown_game(self):
        with self.assertRaises(ea.AssetError):logo_types('09')
        spec=logo_types('06')[0];built=build_logo(spec,'bo',self.png(spec))
        with tempfile.TemporaryDirectory() as outside:
            try:
                (self.root/'nba').symlink_to(outside,target_is_directory=True)
            except OSError as exc:
                if getattr(exc,'winerror',None)!=1314: raise
                import _winapi
                _winapi.CreateJunction(outside,str(self.root/'nba'))
            with self.assertRaises(ea.AssetError):install_logo(AssetStore(self.root),built)
    def test_export_preflights_collisions(self):
        folder=self.root/'templates';folder.mkdir();(folder/'LOGO_TEMPLATES_README.md').write_text('keep')
        with self.assertRaises(ea.AssetError):export_templates('06',folder)
        self.assertEqual(len(list(folder.iterdir())),1)

class LogoCreatorUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=W.QApplication.instance() or W.QApplication([])
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.main=MainWindow();self.main.asset_store_override=AssetStore(self.root);self.main.load_folder(roster_fixture(self.root/'roster'));self.dialog=LogoCreatorDialog(self.main,'bo')
    def tearDown(self):
        self.dialog.close();self.main.roster=None;self.main.close();W.QApplication.processEvents();self.tmp.cleanup()
    def test_preview_install_invalidation(self):
        p=self.root/'logo.png';Image.new('RGBA',dimensions(self.dialog.spec()),(1,20,150,255)).save(p);self.dialog.png.setText(str(p));self.dialog.preview();self.assertIsNotNone(self.dialog.built);self.assertTrue(self.dialog.install_button.isEnabled());name=self.dialog.built.name;self.dialog.install();self.assertEqual((self.root/'nba'/name).read_bytes(),self.dialog.built.data);self.assertFalse(self.dialog.install_button.isEnabled());self.dialog.code.setText('la');self.assertIsNone(self.dialog.built)
    def test_wrong_size_cancel_and_team_selector(self):
        self.assertGreater(self.dialog.team.count(),1);self.dialog.team.setCurrentIndex(1);p=self.root/'bad.png';Image.new('RGBA',(8,8)).save(p);self.dialog.png.setText(str(p));self.dialog.preview();self.assertFalse(self.dialog.install_button.isEnabled());self.assertIn('exactly',self.dialog.status.text());self.dialog.reject();self.assertFalse((self.root/'nba').exists())
    def test_folder_change_requires_review(self):
        p=self.root/'logo.png';Image.new('RGBA',dimensions(self.dialog.spec()),(1,20,150,255)).save(p);self.dialog.png.setText(str(p));self.dialog.preview();other=self.root/'other';other.mkdir();self.main.asset_store_override=AssetStore(other);self.dialog.install();self.assertIn('changed',self.dialog.status.text());self.assertFalse((other/'nba').exists())
    def test_menu_available(self):self.assertTrue(any(a.text()=='Create Team Logo…' for m in self.main.findChildren(W.QMenu) for a in m.actions()))
