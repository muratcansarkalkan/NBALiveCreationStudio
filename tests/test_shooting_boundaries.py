import unittest
from nba_live_studio import calculations as c

class Tables:
    def __init__(self, three=0, height=78):
        self.three, self.height = three, height
    def integer(self, row, field):
        return {'THREEPTBAS': self.three, 'HEIGHT': self.height,
                'WEIGHT': 200, 'DRIBBLE': 60, 'INSIDESC': 60}.get(field, 50)

class ShootingThresholdTests(unittest.TestCase):
    def test_range_and_attempt_boundaries(self):
        # Native player-edit paths use strict greater-than comparisons.
        cases = [(0,12,0),(1,13,0),(9,13,0),(10,15,0),(19,15,0),
                 (20,18,0),(21,18,10),(29,18,10),(30,20,10),
                 (40,20,10),(41,20,15),(49,20,15),(50,23,15),
                 (59,23,15),(60,25,15),(61,25,20),(80,25,20),(81,25,40)]
        for game in ('05','07','08'):
            for rating,shoot,attempt in cases:
                with self.subTest(game=game, rating=rating):
                    t=Tables(rating)
                    result=c.derived(t,t,0,0,game)
                    self.assertEqual((result['DSHOOTRANG'],result['THREEPTATT']),(shoot,attempt))
                    if game != '05':self.assertNotIn('DUNKPACK',result)

    def test_style_height_and_rating_boundaries(self):
        cases = [(73,39,3),(73,40,1),(74,39,6),(74,40,5),
                 (77,69,5),(77,70,4),(78,69,7),(78,70,5),
                 (80,70,5),(81,39,10),(81,40,6),(81,70,8),
                 (83,70,8),(84,49,9),(84,50,10),(84,80,8)]
        for game in ('05','07','08'):
            for h, rating, expected in cases:
                with self.subTest(game=game,height=h,rating=rating):
                    t=Tables(rating,h)
                    self.assertEqual(c.derived(t,t,0,0,game)['THREEPTSTY'], expected)

    def test_without_appearance_only_height_independent_fields(self):
        for game in ('05','07','08'):
            self.assertEqual(c.derived(Tables(81),None,0,None,game),
                             {'DSHOOTRANG':25,'THREEPTATT':40})
