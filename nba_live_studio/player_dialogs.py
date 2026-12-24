# SPDX-License-Identifier: GPL-3.0-only
import copy
from PyQt6 import QtWidgets as W


class PlayerTransferDialog(W.QDialog):
    def __init__(self,roster,package,duplicate=False,parent=None):
        super().__init__(parent);self.roster=roster;self.package=package;self.duplicate=duplicate;self.plan=None
        wanted=roster.check_package(package);self.setWindowTitle('Duplicate Player' if duplicate else 'Import Player Package');self.resize(650,620)
        layout=W.QVBoxLayout(self);form=W.QFormLayout();layout.addLayout(form)
        self.first=W.QLineEdit(str(package['player'].get('FNAME','')));self.last=W.QLineEdit(str(package['player'].get('NAME','')));form.addRow('First name',self.first);form.addRow('Last name',self.last)
        self.identity=W.QLineEdit(str(roster.next_player_id() if duplicate or wanted in roster.reserved_player_ids() else wanted));form.addRow('New PLAYERID',self.identity)
        self.team=W.QComboBox()
        for identity,name in sorted(roster.team_names().items(),key=lambda item:item[1]):self.team.addItem(f'{name} [{identity}]',identity)
        try:source_team=int(package['player'].get('TEAM',-1))
        except (ValueError,TypeError):source_team=-1
        index=self.team.findData(source_team);self.team.setCurrentIndex(index if index>=0 else 0);form.addRow('Destination team',self.team)
        self.asset=W.QLineEdit(str(package['player'].get('PLAYERPKG','')));form.addRow('PLAYERPKG / asset name',self.asset)
        self.career=W.QCheckBox(f"Include career history ({len(package.get('career',[]))} records)");self.career.setChecked(not duplicate and 'career.dbf' in roster.tables);self.career.setEnabled('career.dbf' in roster.tables and bool(package.get('career')));form.addRow(self.career)
        note=W.QLabel('Copies ratings, appearance, contract and player statistics. Career history is optional. Packages contain DBF records; portrait, face and other asset files stay separate.');note.setWordWrap(True);layout.addWidget(note)
        self.review=W.QPlainTextEdit();self.review.setReadOnly(True);layout.addWidget(self.review,1)
        self.buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);self.buttons.button(W.QDialogButtonBox.StandardButton.Ok).setText('Duplicate' if duplicate else 'Import');layout.addWidget(self.buttons);self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject)
        for edit in (self.first,self.last,self.identity,self.asset):edit.textChanged.connect(self.refresh)
        self.team.currentIndexChanged.connect(self.refresh);self.career.toggled.connect(self.refresh);self.refresh()
    def refresh(self):
        self.plan=None
        try:
            package=copy.deepcopy(self.package);package['player'].update(FNAME=self.first.text(),NAME=self.last.text())
            if not (self.first.text().strip() or self.last.text().strip()):raise ValueError('Enter a player name')
            self.plan=self.roster.prepare_player_import(package,self.team.currentData(),self.identity.text(),self.career.isChecked(),self.asset.text(),self.duplicate)
            self.review.setPlainText(self.plan.description+'\n\nUse Save / Save As to write the roster changes.')
        except Exception as e:self.review.setPlainText(str(e))
        self.buttons.button(W.QDialogButtonBox.StandardButton.Ok).setEnabled(self.plan is not None)
