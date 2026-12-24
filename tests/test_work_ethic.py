# SPDX-License-Identifier: GPL-3.0-only
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nba_live_studio import work_ethic as repair, tuning


class RepairTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'offseasn.bin'
        self.data = bytes([17])*2196 + repair.ORIGINAL + bytes(range(21))
        self.path.write_bytes(self.data)

    def test_verified_backup_precedes_replace_and_repeat_is_noop(self):
        replace = os.replace

        def check(staged, target):
            backups = list(self.path.parent.glob('*.bak'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), self.data)
            replace(staged, target)

        with patch.object(repair.os, 'replace', side_effect=check):
            backup = repair.apply_repair(self.path, repair.preview(self.path))
        self.assertEqual(backup.read_bytes(), self.data)
        self.assertEqual(self.path.read_bytes(), self.data[:2196] + repair.FIXED + self.data[2211:])
        self.assertIsNone(repair.preview(self.path))
        rows = tuning.decode_offseason(self.path)['rookie_WORKETHC_by_DESTINY']
        self.assertEqual([r['draws_past_row'] for r in rows], [0]*3)

    def test_reject_unknown_and_changed_source(self):
        for data in (self.data[:-1], bytes(2232), self.data + bytes(74)):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                repair.preview(self.path)
        self.path.write_bytes(b'x' + self.data[1:])
        with self.assertRaises(ValueError):
            repair.apply_repair(self.path, self.data)
        self.assertFalse(list(self.path.parent.glob('*.bak')))

    def test_backup_failure_stops_install(self):
        with patch.object(repair.os, 'fsync', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                repair.apply_repair(self.path, self.data)
        self.assertEqual(self.path.read_bytes(), self.data)

    def test_locked_target_preserves_backup(self):
        with patch.object(repair.os, 'replace', side_effect=PermissionError('locked')):
            with self.assertRaises(OSError):
                repair.apply_repair(self.path, self.data)
        self.assertEqual(self.path.read_bytes(), self.data)
        self.assertEqual(next(self.path.parent.glob('*.bak')).read_bytes(), self.data)
        self.assertFalse(list(self.path.parent.glob('*.tmp')))
