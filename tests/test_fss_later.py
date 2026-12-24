import unittest
from nba_live_studio.fss_later import calculate, score, DEFAULTS, FIELDS


class Player(dict):
    def integer(self,row,key,default=0):
        return self.get(key,default)


class LaterTests(unittest.TestCase):
    def test_scores(self):
        p=Player(DNKABILITY=80,JUMP=80,SPEED=75)
        self.assertEqual(score(DEFAULTS[0],2,p),4)
        self.assertEqual(score(DEFAULTS[0],0,p),1)
        p.update(DNKABILITY=79,SPEED=74)
        self.assertEqual(score(DEFAULTS[0],2,p),-1)
        p.update(DNKABILITY=0,SPEED=0)
        self.assertEqual(score(DEFAULTS[0],0,p),-100)

    def test_active_and_valid(self):
        p=Player.fromkeys(FIELDS,99)
        p.update(POSITION=2,SUPERSTAR=4|128)
        result=calculate(p,0)
        self.assertEqual(result['VALIDSSTAR'],255)
        self.assertEqual(result['SUPERSTAR'],132)
        p['DNKABILITY']=40
        result=calculate(p,0)
        self.assertFalse(result['VALIDSSTAR']&4)
        self.assertEqual(result['SUPERSTAR']&144,128)
        self.assertTrue(result['SUPERSTAR']&111)
        del p['JUMP']
        self.assertEqual(calculate(p,0),{})

    def test_positive_below_cutoff_and_exact_cutoff(self):
        p=Player.fromkeys(FIELDS,0)
        p.update(POSITION=2,DNKABILITY=80,JUMP=80,SPEED=75)
        self.assertEqual(calculate(p,0)['VALIDSSTAR'],0)
        p.update(DNKABILITY=99,JUMP=85)
        result=calculate(p,0)
        self.assertEqual(result['SSTAR_HF'],43)
        self.assertEqual(result['VALIDSSTAR'],4)
        self.assertEqual(result['SUPERSTAR'],4)


class TierTests(unittest.TestCase):
    def test_gameplay_priority(self):
        from nba_live_studio.fss_later import base_tier
        self.assertEqual(base_tier(4,4,-1),'Superstar')
        self.assertEqual(base_tier(4,1,1),'Star')
        self.assertEqual(base_tier(0,4,99),'Star')
        self.assertEqual(base_tier(0,4,0),'None')
        self.assertEqual(base_tier(0,4,-1),'None')

    def test_defensive_comparison(self):
        from nba_live_studio.fss_later import original_defense_08
        p=Player(POSITION=0,BLKABILITY=80,DEFABILITY=80,DREABILITY=80)
        self.assertEqual(original_defense_08(p,0),{'STI':5})
        self.assertEqual(score(DEFAULTS[7],0,p),25)
