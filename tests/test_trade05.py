import unittest
from nba_live_studio.trade05 import calculate, WEIGHTS


class TradeTests(unittest.TestCase):
    def test_each_product_rounds_before_summing(self):
        class Player:
            def integer(self,row,name,default):
                return {'POSITION':2,'FGPBASE':5,'THREEPTBAS':7,'FTPBASE':5}.get(name,0)

        class Weights:
            def __len__(self):return 10
            def value(self,i,k):
                if i==2 and k in WEIGHTS[:3]:return '0.50'
                if i==7 and k=='FG':return '1.00'
                return '0.00'

        class Thresholds:
            def __len__(self):return 18
            def value(self,i,k):return str(i+1 if k=='OFF_VALUE' else 5)

        result=calculate(Player(),0,Weights(),Thresholds())
        self.assertEqual(result['OFF'][:2],(8,8))
        self.assertEqual(result['DEF'][:2],(5,18))
