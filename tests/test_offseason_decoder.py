import tempfile
import unittest
from pathlib import Path

from nba_live_studio import tuning


class OffseasonDecoderTests(unittest.TestCase):
    def test_live06_threshold_scan(self):
        data = bytearray(2232)
        data[2196:2211] = bytes([12,15,20,25,28] + [20]*5 + [30,25,20,20,5])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'offseasn.bin'
            path.write_bytes(data)
            rows = tuning.decode_offseason(path)['rookie_WORKETHC_by_DESTINY']
            self.assertEqual(rows[0]['draw_counts_for_WORKETHC_0_to_4'], [13,3,5,5,3])
            self.assertEqual([r['draws_past_row'] for r in rows], [71,79,69])
            self.assertEqual(rows[2]['destiny'], [6,7,8])

    def test_cap_across_editions(self):
        data = bytearray(673)
        data[44:48] = bytes.fromhex('5c c1 f4 01')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'cashdata.bin'
            path.write_bytes(data)
            cash = tuning.decode_cash(path)
            self.assertEqual(cash['initial_salary_cap'], 49500)
            self.assertEqual(cash['salary_cap_increment'], 500)
            self.assertEqual(tuning.decode_cash(path, '05')['salary_cap_increment'], 500)
            path.write_bytes(data[:48] + bytes.fromhex('5f 14 08 00') + data[48:] + b'BRK')
            for game in ('07', '08'):
                cash = tuning.decode_cash(path, game)
                self.assertEqual(cash['mid_level_first_year_salary'], 5215)
                self.assertEqual(cash['mid_level_raise_percent'], 8)

    def test_later_work_ethic_and_2005_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'offseasn.bin'
            data = bytearray(2306)
            data[2269:2284] = bytes([12,27,47,72,100,20,40,60,80,100,30,55,75,95,100])
            path.write_bytes(data)
            for game in ('07', '08'):
                rows = tuning.decode_offseason(path, game)['rookie_WORKETHC_by_DESTINY']
                self.assertEqual([r['draws_past_row'] for r in rows], [0,0,0])
                self.assertEqual(rows[1]['draw_counts_for_WORKETHC_0_to_4'], [21,20,20,20,19])
            data = bytearray(2213)
            data[2157:2159] = bytes([95,22])
            data[2192] = 2
            path.write_bytes(data)
            result = tuning.decode_offseason(path, '05')
            self.assertNotIn('rookie_WORKETHC_by_DESTINY', result)
            self.assertEqual(result['retirement']['thresholds_by_game_age']['40-41'][4], 95)
            growth = result['height_growth']['thresholds_by_game_age']
            self.assertEqual(growth['18 or below'][0], 22)
            self.assertEqual(growth['22'][6], 2)

    def test_boundaries_and_signed_values(self):
        data = bytearray(2232)
        data[0x70 + 25] = 255
        data[0x604] = 89
        data[0x6ae] = 17
        data[0x6b4] = 23
        data[0x894] = 31
        data[0x8a3] = 42
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'offseasn.bin'
            path.write_bytes(data)
            result = tuning.decode_offseason(path)
            self.assertEqual(result['rating_profiles'][0]['envelope_modifiers_signed'][0], -1)
            self.assertEqual(result['position_attribute_profiles']['C']['height_max_min'][0], 89)
            self.assertEqual(result['initial_age_percentages'][0], 17)
            self.assertEqual(result['age_profiles'][0]['initial_envelope_percentages'][0], 23)
            self.assertEqual(result['rookie_WORKETHC_by_DESTINY'][0]['thresholds'][0], 31)
            self.assertEqual(result['constructor_overwritten_file_tail_0x8a3'][0], 42)
            with self.assertRaises(ValueError):
                tuning.decode_offseason(path, '07')
            path.write_bytes(data[:-1])
            with self.assertRaises(ValueError):
                tuning.decode_offseason(path)
