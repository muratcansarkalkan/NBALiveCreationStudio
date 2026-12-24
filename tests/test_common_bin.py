import tempfile
import unittest
from pathlib import Path
from nba_live_studio import tuning


class CommonBinTests(unittest.TestCase):
    def test_offseason_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'offseasn.bin'
            for game, size, count, attr, age, end in [
                    ('05', 2213, 20, 1472, 1643, 2193),
                    ('07', 2306, 22, 1608, 1789, 2284),
                    ('08', 2306, 22, 1608, 1789, 2284)]:
                data = bytearray(size)
                data[attr-1:attr+1] = bytes([30, 89])
                data[age-7:age] = bytes([42, 0, 15, 35, 63, 96, 100])
                data[age+479] = 77
                data[end-1:end+1] = b'Za'
                path.write_bytes(data)
                info = tuning.decode_offseason(path, game)
                self.assertEqual(len(info['rating_profiles']), count)
                self.assertEqual(info['rating_profiles'][-1]['envelope_ranges'][-1][-1], 30)
                attrs = info['position_attribute_profiles']
                self.assertEqual(attrs['C']['height_max_min'][0], 89)
                self.assertEqual(attrs['PG']['value_modifiers'][-1], 42)
                self.assertEqual(info['age_profiles'][-1]['envelope_modifier_percentages'][-1][-1], 77)
                self.assertEqual(info[f'constructor_overwritten_file_tail_{end:#x}'][0], 97)
                with self.assertRaises(ValueError):
                    tuning.decode_offseason(path, '06')

    def test_cash_years_and_factors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'cashdata.bin'
            data = bytearray(673)
            data[:4] = bytes([100, 0, 76, 4])
            data[48], data[53+16], data[273] = 105, 50, 90
            path.write_bytes(data)
            cash = tuning.decode_cash(path, '05')
            player = dict(POSITION=0, AGE=18, YEARSEXP=0, OVERALLRTG=82)
            self.assertEqual(tuning.annual_salary(cash, player)['annual_salary_units'], 580)
            self.assertEqual(cash['term_bucket_lengths'][2], [6, 7])
            path.write_bytes(data[:48]+bytes(4)+data[48:]+b'BRK')
            for game in ('07','08'):
                self.assertEqual(tuning.decode_cash(path, game)['term_bucket_lengths'][2], [5])
            with self.assertRaises(ValueError):
                tuning.decode_cash(path, '05')
