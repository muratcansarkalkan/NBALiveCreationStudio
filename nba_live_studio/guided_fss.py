# SPDX-License-Identifier: GPL-3.0-only
from PyQt6 import QtCore, QtWidgets as W
from .fss_later import BITS, base_tier


class GuidedFss(W.QGroupBox):
    def __init__(self, window, players, row, categories):
        super().__init__('Active Superstar abilities')
        self.window, self.p, self.row = window, players, row
        self.categories = categories
        layout = W.QGridLayout(self)
        self.enabled = W.QCheckBox('Enable selection')
        layout.addWidget(self.enabled, 0, 0, 1, 2)
        self.boxes = []
        for column, (name, group) in enumerate((('Offense', range(6)), ('Defense', range(6, 8)))):
            box = W.QComboBox()
            box.setObjectName('fss_'+name.lower())
            layout.addWidget(W.QLabel(name), 1, column)
            layout.addWidget(box, 2, column)
            self.boxes.append((box, group))
            box.currentIndexChanged.connect(lambda _, b=box, indices=group: self.choose(b, indices))
        hint = W.QLabel('Only Superstar abilities can be selected. Star abilities remain available automatically. Clearing the selection keeps eligibility and animation settings.')
        hint.setWordWrap(True)
        layout.addWidget(hint, 3, 0, 1, 2)
        self.enabled.toggled.connect(self.toggle)
        self.refresh()

    def score(self, i):
        return self.p.integer(self.row, 'SSTAR_'+self.categories[i][1], None)

    def refresh(self):
        valid = self.p.integer(self.row, 'VALIDSSTAR', None)
        active = self.p.integer(self.row, 'SUPERSTAR', None)
        usable = valid is not None and active is not None and 0 <= active <= 255 and 0 <= valid <= 255
        with QtCore.QSignalBlocker(self.enabled):
            self.enabled.setChecked(bool(active))
            self.enabled.setEnabled(usable and bool(valid or active))
        for box, group in self.boxes:
            with QtCore.QSignalBlocker(box):
                box.clear()
                box.addItem('None', 0)
                chosen = (active or 0) & sum(BITS[i] for i in group)
                for i in group:
                    bit = BITS[i]
                    tier = base_tier(valid, bit, self.score(i))
                    box.addItem(f'{self.categories[i][0]} ({tier})', bit)
                    box.model().item(box.count()-1).setEnabled(tier == 'Superstar')
                if chosen and (box.findData(chosen)<0 or not (valid or 0) & chosen):
                    box.addItem(f'Stored mask {chosen} (review)', chosen)
                    box.model().item(box.count()-1).setEnabled(False)
                    box.setCurrentIndex(box.count()-1)
                else:
                    box.setCurrentIndex(box.findData(chosen))
                box.setEnabled(usable and bool(active))

    def choose(self, box, group):
        value = box.currentData()
        if value and not self.p.integer(self.row,'VALIDSSTAR') & value:
            self.refresh()
            return
        other = self.p.integer(self.row,'SUPERSTAR') & ~sum(BITS[i] for i in group)
        self.write(other | value)

    def toggle(self, enabled):
        mask = 0
        if enabled:
            valid = self.p.integer(self.row,'VALIDSSTAR')
            for _, group in self.boxes:
                eligible = [i for i in group if valid & BITS[i]]
                if eligible:
                    winner = max(eligible, key=lambda i: self.p.integer(self.row,'SSTAR_'+self.categories[i][1],-128))
                    mask |= BITS[winner]
        self.write(mask)

    def write(self, value):
        snapshot = self.p.snapshot()
        try:
            self.p.set(self.row, 'SUPERSTAR', value)
            self.window.after_edit('players.dbf', self.row, 'SUPERSTAR')
        except Exception as exc:
            self.p.restore(snapshot)
            self.refresh()
            self.window.error(exc)
