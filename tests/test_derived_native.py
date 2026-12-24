import unittest
from nba_live_studio import calculations as calc

class NativeDerivedTests(unittest.TestCase):
    def test_2005_dunk_boundaries(self):
        cases = [(71,29,200,2),(71,30,200,4),(71,60,200,7),
                 (71,85,200,11),(72,30,200,3),(72,31,200,5),
                 (78,85,200,12),(83,85,299,10),(83,85,300,15),
                 (86,30,200,3),(86,31,200,17)]
        for h,d,w,expected in cases:
            with self.subTest(h=h,d=d,w=w):
                self.assertEqual(calc.dunk_pack_05(h,d,w), expected)

    def test_later_games_do_not_recalculate_dunk_or_fss(self):
        class Table:
            def integer(self, row, name):
                return {'HEIGHT': 78, 'WEIGHT': 200, 'THREEPTBAS': 70,
                        'DRIBBLE': 75, 'INSIDESC': 75, 'DNKABILITY': 90}.get(name, 75)
        for game in ('07','08'):
            result = calc.all_values(game, Table(), Table(), 0, 0)
            self.assertEqual(result['DSHOOTRANG'], 25)
            self.assertEqual(result['THREEPTATT'], 20)
            self.assertEqual(result['SCOREAREA'], 10)
            self.assertNotIn('DUNKPACK', result)
            self.assertNotIn('SUPERSTAR', result)
