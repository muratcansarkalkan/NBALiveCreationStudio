# SPDX-License-Identifier: GPL-3.0-only
from PyQt6 import QtWidgets as W
from .dunk_packages import TYPES


class DunkDialog(W.QDialog):
    def __init__(self, selection, parent=None):
        super().__init__(parent)
        self.selection = s = selection
        self.setWindowTitle('Choose Dunk Packages')
        self.resize(760, 540)
        layout = W.QVBoxLayout(self)
        h, w, d = s.stats
        layout.addWidget(W.QLabel(f'Height {h} in     Weight {w} lb     Dunk ability {d}     VALIDSSTAR {s.mask}'))
        tabs = W.QTabWidget()
        layout.addWidget(tabs)
        self.boxes = {}
        for name, field, bit, filename in TYPES:
            page = W.QWidget()
            form = W.QVBoxLayout(page)
            ids = s.valid.get(field, [])
            tabs.addTab(page, f'{name} ({len(ids)})')
            old = s.original[field]
            form.addWidget(W.QLabel(f'{field}    Current ID {old if old is not None else "unset"}    /    {filename}'))
            box = self.boxes[field] = W.QComboBox()
            form.addWidget(box)
            if old not in ids:
                box.addItem(s.locked.get(field, 'Keep current value (outside limits)'), old)
            for i in ids:
                box.addItem(f'Package {i}   /   {len(s.packages[field][i].moves)} moves', i)
            if field in s.valid and not ids and old != 0:
                box.addItem('No matches - game fallback ID 0', 0)
            box.setEnabled(field in s.valid and box.count() > 1)
            if old in ids:
                box.setCurrentIndex(box.findData(old))
            table = W.QTableWidget(len(s.packages[field]), 5)
            table.setHorizontalHeaderLabels(['ID', 'Height (in)', 'Weight (lb)', 'Dunk', 'Availability'])
            table.verticalHeader().hide()
            table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
            table.horizontalHeader().setStretchLastSection(True)
            for i, pkg in enumerate(s.packages[field]):
                reasons = pkg.blockers(s.stats)
                if field in s.locked:
                    reasons.insert(0, s.locked[field])
                ranges = [f'{lo}-{hi}' for lo, hi in zip(pkg.limits[::2], pkg.limits[1::2])]
                for col, text in enumerate([str(i), *ranges, ', '.join(reasons) or 'Available']):
                    table.setItem(i, col, W.QTableWidgetItem(text))
            table.resizeColumnsToContents()
            form.addWidget(table, 2)
            form.addWidget(W.QLabel('Select any row to inspect moves. Use the dropdown above to change the package.'))
            preview = W.QPlainTextEdit()
            preview.setReadOnly(True)
            form.addWidget(preview, 1)

            def inspect(index, column, previous, previous_col, f=field, view=preview):
                if index >= 0:
                    view.setPlainText(f'Package {index}\n' + '\n'.join(s.packages[f][index].moves))

            def highlight(index, combo=box, grid=table):
                value = combo.currentData()
                grid.setCurrentCell(value if value in range(grid.rowCount()) else 0, 0)

            table.currentCellChanged.connect(inspect)
            box.currentIndexChanged.connect(highlight)
            highlight(box.currentIndex())
        repair = W.QPushButton('Repair invalid selections (random eligible ID, or 0 if none)')
        repair.clicked.connect(self.repair)
        layout.addWidget(repair)
        self.summary = W.QLabel()
        layout.addWidget(self.summary)
        buttons = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok | W.QDialogButtonBox.StandardButton.Cancel)
        self.ok = buttons.button(W.QDialogButtonBox.StandardButton.Ok)
        self.ok.setText('Apply to roster')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for box in self.boxes.values():
            box.currentIndexChanged.connect(self.review)
        self.review()

    def values(self):
        return {k: box.currentData() for k, box in self.boxes.items()}

    def review(self):
        changes = [f'{k} -> {v}' for k, v in self.values().items() if v != self.selection.original[k]]
        self.summary.setText('    '.join(changes) or 'No changes')
        self.ok.setEnabled(bool(changes))

    def repair(self):
        for field, value in self.selection.repair(self.values()).items():
            box = self.boxes[field]
            box.setCurrentIndex(box.findData(value))
