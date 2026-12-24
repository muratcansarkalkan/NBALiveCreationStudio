# SPDX-License-Identifier: GPL-3.0-only
import unittest

from nba_live_studio.diagnostics import negotiation_targets_05, resign_outcomes


class ResignTests(unittest.TestCase):
    def setUp(self):
        self.cash = {'salary_limits_by_experience':
                     [dict(minimum=412, maximum=12750)] * 10 +
                     [dict(minimum=1178, maximum=17850)]}

    def test_draw_order_and_truncation(self):
        for rating, expected in [(39,(9999,)*3), (40,(9999,)*3),
                                 (70,(9999,)*3), (71,(9999,)*3),
                                 (80,(9999,)*3), (81,(10080,10176,10272)),
                                 (90,(10080,10176,10272)), (91,(10368,10464,10560))]:
            self.assertEqual(resign_outcomes(rating,3200,3,10001,0,self.cash), expected)
        self.assertEqual(resign_outcomes(70,3333,3,9999,0,self.cash),(9999,9999,10098))

    def test_limits(self):
        self.assertEqual(resign_outcomes(99,1,3,9,14,self.cash),(3534,)*3)
        self.assertEqual(resign_outcomes(99,16001,3,45001,0,self.cash),(50403,)*3)
        self.assertEqual(resign_outcomes(40,8000,3,9002,0,self.cash),(9720,)*3)
        self.assertIsNone(resign_outcomes(80,0,0,0,0,self.cash))

    def test_2005_target_percentages(self):
        for rating, base in [(50,85),(51,90),(75,90),(76,95)]:
            self.assertEqual(negotiation_targets_05(rating,False),tuple(range(base,base+5)))
            self.assertEqual(negotiation_targets_05(rating,True),(100,))
