# SPDX-License-Identifier: GPL-3.0-only
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from nba_live_studio.dbf import DbfTable
from nba_live_studio.dunk_packages import TYPES, Selection, load_packages, move_name
from fixtures import make_dbf


def table(**values):
    return DbfTable(make_dbf([(k, 'N', 4, 0) for k in values], [values]))


class DunkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        ai = self.root / 'ai'
        ai.mkdir()
        (ai / 'dpckani.inf').write_text('$TXT_TEST anim4\n$TXT_OTHER anim8\n')
        for _, _, _, name in TYPES:
            (ai / name).write_text('0 80 0 200 0 100 0\n81 84 250 270 75 100 1 0\n')
        self.rows = load_packages(self.root)
        self.p = table(DUNKPACK=0, SS_HF_ANI=1, SS_PW_ANI=8, SUPERSTAR=32,
                       VALIDSSTAR=4, DNKABILITY=75)
        self.a = table(HEIGHT=81, WEIGHT=250)
        self.r = SimpleNamespace(game='07', appearance_row=lambda row: 0,
                                 tables={'players.dbf': self.p, 'appearance.dbf': self.a})

    def selection(self):
        return Selection(self.r, 0, self.rows)

    def test_inclusive_and_row_ids(self):
        pkg = self.rows['DUNKPACK'][1]
        self.assertEqual(pkg.moves, ('$TXT_OTHER (anim8)', '$TXT_TEST (anim4)'))
        for stats in [(81,250,75), (84,270,100)]:
            self.assertFalse(pkg.blockers(stats))
        for stats in [(80,250,75), (85,250,75), (81,249,75), (81,271,75),
                      (81,250,74), (81,250,101)]:
            self.assertTrue(pkg.blockers(stats))
        self.assertEqual(self.selection().valid, {'DUNKPACK':[1], 'SS_HF_ANI':[1]})

    def test_gates_and_repair(self):
        s = self.selection()
        with self.assertRaises(ValueError):
            s.apply({'SS_PW_ANI':1})
        changes = s.repair(s.original)
        self.assertEqual(changes, {'DUNKPACK':1})
        s.apply(changes)
        self.assertEqual(self.p.integer(0, 'SS_PW_ANI'), 8)
        self.r.game = '08'
        self.p.set(0, 'VALIDSSTAR', 32)
        s = self.selection()
        self.assertIn('SS_HF_ANI', s.locked)
        self.assertEqual(s.repair(s.original), {'SS_PW_ANI':1})
        self.assertEqual(self.p.integer(0, 'SUPERSTAR'), 32)

    def test_empty_fallback(self):
        self.a.set(0, 'HEIGHT', 91)
        s = self.selection()
        self.assertEqual(s.valid['DUNKPACK'], [])
        s.apply(s.repair(s.original))
        self.assertEqual(self.p.integer(0, 'SS_HF_ANI'), 0)

    def test_bad_data(self):
        (self.root / 'ai/dpckreg.inf').write_text('0 90 0 500 0 100 -1')
        with self.assertRaises(ValueError):
            load_packages(self.root)

    def test_rollback(self):
        self.p.set(0, 'VALIDSSTAR', 36)
        s = self.selection()
        before = self.p.bytes()
        write = self.p.set
        def fail(row, field, value):
            if field == 'SS_PW_ANI':
                raise ValueError
            write(row, field, value)
        with patch.object(self.p, 'set', fail), self.assertRaises(ValueError):
            s.apply(s.repair(s.original))
        self.assertEqual(self.p.bytes(), before)

    def test_localization(self):
        catalog = SimpleNamespace(tables=[SimpleNamespace(
            lookup=lambda h,k: 'test' if h == 29138 and k == 'TXT_CZ_2272' else '')])
        self.assertEqual(move_name('$TXT_CZ_2272', catalog), 'test')
        self.assertEqual(move_name('$TXT_OTHER', catalog), '$TXT_OTHER')
