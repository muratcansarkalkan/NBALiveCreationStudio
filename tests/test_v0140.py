# SPDX-License-Identifier: GPL-3.0-only
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PyQt6 import QtWidgets as W

from asset_fixtures import scene
from nba_live_studio import ea, tuning
from nba_live_studio.converter import converter_core as core
from nba_live_studio.converter.dialog import ConverterDialog, run_job
from nba_live_studio.tuning_browser import inspect_bin
from nba_live_studio.ui import MainWindow


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_apt8_static_movie(self):
        data = scene()
        modern = data.replace(b'Apt Data:7', b'Apt Data:8')
        self.assertNotEqual(data, modern)
        np.testing.assert_array_equal(ea.render_big(modern).rgba, ea.render_big(data).rgba)
        with self.assertRaisesRegex(ea.AssetError, 'Unsupported APT signature'):
            ea.render_big(data.replace(b'Apt Data:7', b'Apt Data:9'))

    def test_trade_layouts_and_thresholds(self):
        path = self.folder / 'tradeval.bin'
        data = bytearray(303)
        struct.pack_into('<18h',data,0,*range(85,-1,-5))
        data[72:157] = b'\xff'*85
        data[72] = 7
        data[289:300] = bytes(range(11))
        data[300:] = b'BRK'
        path.write_bytes(data)
        for game in ('07','08'):
            trade = tuning.decode_trade(path, game)
            self.assertEqual(trade['vector_at_0x121'], list(range(11)))
            for rating, tier in [(85,17),(84,16),(0,0)]:
                result = tuning.trade_value(trade, dict(POSITION=0, FGPBASE=rating))
                self.assertEqual(result['offense']['tier'], tier)
        with self.assertRaises(ValueError):
            tuning.decode_trade(path, '06')
        path.write_bytes(data[:-1]+b'X')
        with self.assertRaises(ValueError):
            tuning.decode_trade(path, '08')

    def test_cash_offsets_and_legacy_isolation(self):
        path = self.folder / 'cashdata.bin'
        data = bytearray(680)
        struct.pack_into('<HH',data,0,100,1100)
        struct.pack_into('<HH',data,48,5356,8)
        data[52:57] = bytes([100]*5)
        data[57+16] = 50
        data[277] = 100
        data[497+6:497+9] = bytes([10,20,70])
        data[677:] = b'BRK'
        path.write_bytes(data)
        player = dict(POSITION=0, OVERALLRTG=82, AGE=18, YEARSEXP=0)
        for game in ('07','08'):
            cash = tuning.decode_cash(path, game)
            self.assertEqual(tuning.annual_salary(cash,player)['annual_salary_units'],620)
            self.assertEqual(tuning.term_weights(cash,player)['weights'], [10,20,70])
            with self.assertRaises(ValueError):
                tuning.generated_expectation(cash,player,[])
        with self.assertRaises(ValueError):
            tuning.decode_cash(path)
        path.write_bytes(data[:48]+data[52:677])
        self.assertEqual(tuning.annual_salary(tuning.decode_cash(path),player)['annual_salary_units'],620)
        with self.assertRaises(ValueError):
            tuning.decode_cash(path, '07')

    def test_folder_decoders(self):
        for name,length,key,count in [('lineups.bin',1920,'lineup_records',120),
                                      ('primacy.bin',174,'bench_percentages',8)]:
            path = self.folder/name
            path.write_bytes(bytes(length))
            self.assertEqual(len(inspect_bin(path,'07')[0][key]),count)
        unknown = self.folder/'unknown.bin'
        unknown.write_bytes(b'\x00BRK')
        info, raw = inspect_bin(unknown,'08')
        self.assertTrue(info['ends_in_BRK'])
        self.assertEqual(raw, unknown.read_bytes())
        self.assertIn('No matching decoder',info['layout'])

    def test_target_restrictions_and_reset(self):
        window = MainWindow()
        for game in ('05','07','06','08'):
            window.cash_data = window.trade_data = {'game':'other'}
            window.game.setCurrentIndex(window.game.findData(game))
            self.assertEqual(window.convert_action.isEnabled(),game in ('05','06'))
            self.assertIsNone(window.cash_data)
            self.assertIsNone(window.trade_data)
        window.close()
        for game in ('07','08'):
            with self.assertRaises(ValueError):
                run_job(game,'ros',self.folder,2014)
            with self.assertRaises(ValueError):
                core.ConversionConfig(self.folder,self.folder,2014,'20'+game,self.folder)

    def test_converter_resources_and_mapping_invalidation(self):
        root = Path(core.__file__).parent
        for game in ('2005','2006'):
            self.assertGreaterEqual(len(core.load_live_team_catalog(root,game)),30)
            for table in ('players','appearance'):
                self.assertTrue((root/(game+'save')/(table+'.dbf')).is_file())
        d = ConverterDialog('05')
        d.table.setRowCount(1)
        d.convert.setEnabled(True)
        d.year.setValue(1992)
        self.assertEqual(d.table.rowCount(),0)
        self.assertFalse(d.convert.isEnabled())
        d.close()

    def test_mixed_redmc_separators(self):
        (self.folder/'Teams.csv').write_text('ID\tCity\n4\tBoston\n',encoding='utf-16')
        (self.folder/'Players.csv').write_text('ID,TeamID1\n35,4\n',encoding='utf-8-sig')
        players,teams = core.read_redmc_source(self.folder)
        self.assertEqual(players.iloc[0]['TeamID1'],teams.iloc[0]['ID'])

    def test_failed_export_leaves_no_partial_files(self):
        original = self.folder/'players.dbf'
        original.write_bytes(b'original')
        def fail(config):
            (config.output_dir/'players.dbf').write_bytes(b'partial')
            raise ValueError('failed conversion')
        with patch.object(core,'convert_roster',fail), self.assertRaisesRegex(ValueError,'failed conversion'):
            run_job('06','ros',self.folder/'x.ROS',2014,self.folder,{1:5})
        self.assertEqual(list(self.folder.iterdir()),[original])
        self.assertEqual(original.read_bytes(),b'original')

