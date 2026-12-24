# SPDX-License-Identifier: GPL-3.0-only
import unittest
from unittest.mock import Mock, call

from nba_live_studio.body05 import describe_body, model_name, LABELS
from nba_live_studio.ea import AssetError


class Body05Tests(unittest.TestCase):
    def test_table(self):
        self.assertEqual(len(LABELS), 10)
        self.assertEqual([model_name(i,'EXAMPLE') for i in range(10)],
                         ['player_skinny','player_lean','player_med','player_cut',
                          'player_medcut','player_thick','player_thickcut','dummy',
                          'player_historic','player_example'])
        for i in (-128,-1,10,127):
            self.assertEqual(model_name(i,''),'player_historic')

    def test_custom_available_on_standard_body(self):
        store = Mock()
        text = describe_body('2','YAMING_ ',store)
        self.assertIn('Medium',text)
        self.assertIn('All three',text)
        self.assertEqual(store.resolve.call_args_list,
                         [call(f'player_yaming_{s}.ebo',f'players/plyrlod{s.lower()}.viv')
                          for s in 'BCD'])

    def test_partial_and_absent(self):
        store = Mock()
        store.resolve.side_effect = [True,AssetError('missing'),True]
        self.assertIn('Only found B, D',describe_body('9','YAMING_',store))
        self.assertIn('game folder',describe_body('9','YAMING_',None))
        self.assertIn('dummy',describe_body('7','',None))
        self.assertIn('requires PLAYERPKG',describe_body('9','',store))
        self.assertIn('Cannot use',describe_body('9','../abc',store))
        self.assertEqual(store.resolve.call_count,3)
