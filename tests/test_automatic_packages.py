# SPDX-License-Identifier: GPL-3.0-only
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6 import QtWidgets as W
from fixtures import make_dbf, roster_fixture
from nba_live_studio.dbf import DbfTable
from nba_live_studio.dunk_packages import TYPES
from nba_live_studio.roster import Roster
from nba_live_studio.operation_dialogs import OperationDialog


class AutomaticPackages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=W.QApplication.instance() or W.QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.r=Roster(roster_fixture(self.root/'save'),'07')
        p=self.r.tables['players.dbf']
        fields=[(f.name,f.type,f.length,f.decimals) for f in p.fields]
        fields.extend((f,'N',3) for f in ('SS_HF_ANI','SS_PW_ANI') if not p.has(f))
        values={f.name:p.value(0,f.name) for f in p.fields}
        values.update(VALIDSSTAR=36,SUPERSTAR=4,DNKABILITY=85,DUNKPACK=16,SS_HF_ANI=1,SS_PW_ANI=0)
        self.p=self.r.tables['players.dbf']=DbfTable(make_dbf(fields,[values]))
        self.new=dict(first='New',last='Player',team=50,position=4,rating=75,height=80,weight=190)

    def test_create_and_template(self):
        for g in ('07','08'):
            self.r.game=g
            with patch('nba_live_studio.dunk_packages.choice',return_value=12) as draw:
                row=self.r.create_player(self.new)
                draw.assert_called_once()
                self.assertEqual([self.p.integer(row,k) for k in
                    ('OVERALLRTG','DSHOOTRANG','THREEPTATT','THREEPTSTY','SCOREAREA','DUNKPACK')],
                    [93,25,20,5,10,12])
            with patch('nba_live_studio.dunk_packages.choice',side_effect=AssertionError):
                row=self.r.create_player(self.new,source=0)
                self.assertEqual(self.p.integer(row,'DUNKPACK'),16)
                self.r.apply_auto(row)
            row=self.r.create_player(dict(self.new,height=89),source=0)
            self.assertNotEqual(self.p.integer(row,'DUNKPACK'),16)
            self.assertEqual(self.p.integer(0,'DUNKPACK'),16)

    def test_only_invalid_unlocked_fields_change(self):
        for g in ('07','08'):
            self.r.game=g
            self.p.set(0,'VALIDSSTAR',4)
            for field in ('SS_HF_ANI','SS_PW_ANI'):
                self.p.set(0,field,7)
            self.r.apply_auto(0,'overall')
            self.assertEqual(self.p.integer(0,'SS_HF_ANI'),7)
            self.r.apply_auto(0)
            self.assertIn(self.p.integer(0,'SS_HF_ANI'),(0,1))
            self.assertEqual(self.p.integer(0,'SS_PW_ANI'),7)
            self.assertEqual(self.p.integer(0,'DUNKPACK'),16)
            self.p.set(0,'VALIDSSTAR',36)
            self.r.apply_operation(self.r.prepare_bulk('derived'))
            self.assertIn(self.p.integer(0,'SS_PW_ANI'),(0,1))
            self.assertEqual(self.p.integer(0,'SUPERSTAR'),4)
            self.assertEqual(self.p.integer(0,'VALIDSSTAR'),36)

    def test_bulk_preview_uses_adjusted_rating_and_commits_exact_draw(self):
        for game in ('07','08'):
            self.r.game=game
            self.p.set(0,'DUNKPACK',16)
            self.p.set(0,'DNKABILITY',85)
            before=self.p.bytes()
            d=OperationDialog(self.r,'bulk',0,operation='adjust')
            self.assertTrue(d.recalculate.isEnabled())
            d.fields.clearSelection()
            for i in range(d.fields.count()):
                if d.fields.item(i).text()=='DNKABILITY':
                    d.fields.item(i).setSelected(True)
            d.delta.setValue(-10)
            d.preview()
            self.assertFalse(any(c[2]=='DUNKPACK' for c in d.plan.changes))
            d.recalculate.setChecked(True)
            self.assertIsNone(d.plan)
            d.preview()
            self.assertEqual(before,self.p.bytes())
            expected=next(c[4] for c in d.plan.changes if c[2]=='DUNKPACK')
            with patch('nba_live_studio.dunk_packages.choice',side_effect=AssertionError):
                self.r.apply_operation(d.plan)
                self.assertEqual(self.p.value(0,'DUNKPACK'),expected)
                self.assertFalse(self.r.prepare_bulk('all').changes)
            d.deleteLater()

    def test_custom_limits_and_rollback(self):
        self.r.game_dir=self.root
        ai=self.root/'ai'
        ai.mkdir()
        (ai/'dpckani.inf').write_text('$TXT_TEST anim4')
        for _,_,_,name in TYPES:
            (ai/name).write_text('0 90 0 500 0 100 0')
        self.r.apply_auto(0)
        self.assertEqual(self.p.integer(0,'DUNKPACK'),0)
        before={k:t.bytes() for k,t in self.r.tables.items()}
        (ai/'dpckreg.inf').write_text('broken')
        with self.assertRaises(ValueError):
            self.r.create_player(self.new)
        with self.assertRaises(ValueError):
            self.r.prepare_bulk('all')
        self.assertEqual(before,{k:t.bytes() for k,t in self.r.tables.items()})
