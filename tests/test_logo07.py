# SPDX-License-Identifier: GPL-3.0-only
"""Shared 07/08 final templates and install behavior."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image
from PyQt6 import QtWidgets as W

from nba_live_studio import ea, logo_creation as logos
from nba_live_studio.assets import AssetStore
from nba_live_studio.logo_dialog import LogoCreatorDialog
from nba_live_studio.ui import MainWindow


class LaterLogoTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = AssetStore(self.root)

    def png(self, spec):
        w,h = logos.dimensions(spec)
        data = np.full((h,w,4), [210,110,12,129], dtype=np.uint8)
        data[:,w//4:,3] = np.linspace(255,0,w-w//4,dtype=np.uint8)
        path = self.root/'input.png'
        Image.fromarray(data).save(path)
        return path, data

    def test_final_template_exports(self):
        shared = {'large','medium','port_lrg','score','roadtrip','schedule','wordmark'}
        for game in ('07','08'):
            specs = logos.logo_types(game)
            self.assertEqual({s.key for s in specs}, shared | ({'jsel'} if game=='08' else set()))
            folder = self.root/game
            files = logos.export_templates(game,folder)
            self.assertEqual(len(files),len(specs)+1)
            for spec,path in zip(specs,files):
                w,h = logos.dimensions(spec)
                self.assertEqual(path.name,f'NBA_Live_{game}_{spec.key}_{w}x{h}.psd')
                original = Path(logos.__file__).parents[1]/'PhotoshopTemplates'/('NBA_Live_'+game)/path.name
                self.assertEqual(path.read_bytes(),original.read_bytes())
            with self.assertRaises(ea.AssetError):
                logos.export_templates(game,folder)

    def test_every_variant(self):
        for game in ('07','08'):
            for spec in logos.logo_types(game):
                with self.subTest(game=game,key=spec.key):
                    path,pixels = self.png(spec)
                    built = logos.build_logo(spec,'Z9',path)
                    self.assertEqual(len(built.outputs),2 if spec.key=='port_lrg' else 1)
                    for item in built.outputs:
                        original,entries,t = logos._base(item.spec)
                        self.assertEqual(len(item.data),len(original))
                        self.assertIn('z9',item.name)
                        result = ea.unpack_big(item.data)
                        for key,source in entries.items():
                            dest = result[key.replace('aq','z9')]
                            if key.endswith('.fsh'):
                                self.assertEqual(dest[:t.payload],source[:t.payload])
                                self.assertEqual(dest[t.payload+t.length:],source[t.payload+t.length:])
                                np.testing.assert_array_equal(ea.parse_fsh(dest)[0].rgba,pixels)
                            elif key.endswith('.ebo'):
                                token = (Path(key).stem+'1\0').encode()
                                self.assertEqual(dest,source.replace(token,token.replace(b'aq',b'z9')))
                            else:
                                self.assertEqual(dest,source)
                        self.assertTrue(item.preview.rgba.size)
                    if spec.key=='port_lrg':
                        self.assertEqual([i.name for i in built.outputs],
                                         ['logos~port_lrg~z9.big','logos~port_lrg~z9_p.big'])

    def test_paired_backups_and_rollback(self):
        spec = next(s for s in logos.logo_types('08') if s.key=='port_lrg')
        built = logos.build_logo(spec,'ho',self.png(spec)[0])
        folder = self.root/'nba'
        folder.mkdir()
        first,second = [folder/i.name for i in built.outputs]
        first.write_bytes(b'old')
        second.mkdir()
        with self.assertRaises(ea.AssetError):
            logos.install_logo(self.store,built)
        self.assertEqual(first.read_bytes(),b'old')
        first.unlink()
        with self.assertRaises(ea.AssetError):
            logos.install_logo(self.store,built)
        self.assertFalse(first.exists())
        second.rmdir()
        first.write_bytes(b'old')
        second.write_bytes(b'other')
        saved = logos.install_outputs(self.store,built)
        self.assertEqual([backup.read_bytes() for _,backup in saved],[b'old',b'other'])
        self.assertEqual([p.read_bytes() for p,_ in saved],[i.data for i in built.outputs])

    def test_dialog_saves_both_games(self):
        self.app = W.QApplication.instance() or W.QApplication([])
        main = MainWindow()
        self.addCleanup(main.close)
        main.asset_store_override = self.store
        for game in ('07','08'):
            main.game.setCurrentIndex(main.game.findData(game))
            self.assertTrue(main.logo_action.isEnabled())
            dialog = LogoCreatorDialog(main,'ho')
            for i,spec in enumerate(dialog.types):
                dialog.kind.setCurrentIndex(i)
                self.assertIn(spec.key+'_',dialog.required.text())
                dialog.png.setText(str(self.png(spec)[0]))
                dialog.preview()
                self.assertTrue(dialog.install_button.isEnabled(),dialog.status.text())
                dialog.install()
                self.assertFalse(dialog.install_button.isEnabled(),dialog.status.text())
                for output in dialog.built.outputs:
                    self.assertEqual((self.root/'nba'/output.name).read_bytes(),output.data)
            dialog.close()
        self.app.processEvents()
