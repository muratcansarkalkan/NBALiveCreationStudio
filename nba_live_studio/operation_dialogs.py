# SPDX-License-Identifier: GPL-3.0-only
from PyQt6 import QtCore,QtWidgets as W
from . import calculations as calc
from .dunk_packages import TYPES
from .field_controls import HeightCombo
from .lookups import COACH_ENUMS

BULK=[('Overall only','overall'),('Derived fields only','derived'),('Overall + derived (preserve FSS opt-out)','all'),('Assign recommended FSS','fss_enable'),('Disable FSS (keep eligibility)','fss_disable'),('Adjust ratings','adjust'),('Clamp ratings to 0–99','normalize'),('Unlock jerseys','unlock')]

class OperationDialog(W.QDialog):
    def __init__(self,roster,kind,selected=None,record=None,parent=None,operation=None,duplicate=False):
        super().__init__(parent);self.roster=roster;self.kind=kind;self.selected=selected;self.plan=None;self.controls=[];self.setWindowTitle({'bulk':'Bulk Tools','coach':'Create / Duplicate Coach','jersey':'Add Jersey Record','restore':'Restore Removed Player'}[kind]);self.resize(790,740)
        layout=W.QVBoxLayout(self);self.form=W.QFormLayout();layout.addLayout(self.form)
        p=roster.tables['players.dbf'];default_team=p.integer(selected,'TEAM') if selected is not None else None
        if kind=='bulk':
            self.operation=self.add('Operation',W.QComboBox())
            for label,value in BULK:
                self.operation.addItem(label,value)
                if value.startswith('fss_') and roster.game=='05':self.operation.model().item(self.operation.count()-1).setEnabled(False)
            if operation:self.operation.setCurrentIndex(self.operation.findData(operation))
            self.scope=self.add('Scope',W.QComboBox());self.scope.addItem('Selected player','player');self.scope.addItem('Selected team','team');self.scope.addItem('All active records','all');self.scope.setCurrentIndex(2)
            self.team=self.add('Team',self.team_box(default_team));self.fields=self.add('Rating fields',W.QListWidget());self.fields.setSelectionMode(W.QAbstractItemView.SelectionMode.ExtendedSelection);self.fields.addItems([f for f in calc.RATINGS if p.has(f)]);self.fields.selectAll();self.fields.setMaximumHeight(100)
            self.delta=self.add('Adjustment',W.QSpinBox());self.delta.setRange(-99,99);self.recalculate=self.add('',W.QCheckBox('Recalculate available overall/derived fields after rating changes'));self.recalculate.setChecked(False)
            self.operation.currentIndexChanged.connect(self.bulk_state);self.scope.currentIndexChanged.connect(self.bulk_state);self.bulk_state()
        elif kind=='coach':
            self.record=record;self.mode=self.add('Create from',W.QComboBox());self.mode.addItem('From zero',False)
            if record is not None:self.mode.addItem('Selected coach as template',True)
            self.first=self.add('First name',W.QLineEdit('New'));self.last=self.add('Last name',W.QLineEdit('Coach'));self.team=self.add('Team',self.team_box(default_team));self.height=self.add('Height',HeightCombo());self.height.setValue(78);self.weight=self.add('Weight (lb)',W.QSpinBox());self.weight.setRange(100,450);self.weight.setValue(220);self.package=self.add('PLAYERPKG',W.QLineEdit());self.enums={}
            for field,labels in COACH_ENUMS.items():
                box=self.add(field,W.QComboBox())
                for i,label in enumerate(labels):box.addItem(label,i)
                self.enums[field]=box
            self.mode.currentIndexChanged.connect(self.coach_mode)
            if duplicate and self.mode.count()>1:self.mode.setCurrentIndex(1)
        elif kind=='jersey':
            table=roster.tables.get('teamgear.dbf');self.template=self.add('Structural template',W.QComboBox())
            if table is not None:
                for r in range(len(table)):
                    if table.value(r,'DELETED')!='True':self.template.addItem(f"ID {table.value(r,'ID')} · team {table.value(r,'TEAM')} · {table.value(r,'SHPNAME')}",r)
            if record is not None and self.template.findData(record)>=0:self.template.setCurrentIndex(self.template.findData(record))
            self.team=self.add('Destination team',self.team_box(table.integer(record,'TEAM') if table is not None and record is not None else default_team));self.shape=self.add('Shape / asset name',W.QLineEdit());self.template.currentIndexChanged.connect(self.jersey_template);self.jersey_template()
            note=W.QLabel('Copies DBF structure and settings with a fresh ID. This does not generate jersey VIV/BIG/FSH assets.');note.setWordWrap(True);layout.addWidget(note)
        else:
            self.removed=self.add('Removed player',W.QComboBox())
            for r in range(len(p)):
                if p.value(r,'DELETED')=='True':self.removed.addItem(f"{p.value(r,'FNAME')} {p.value(r,'NAME')} [ID {p.value(r,'PLAYERID')}]",r)
            self.team=self.add('Restore to team',self.team_box(default_team));self.linked=self.add('',W.QCheckBox('Also reactivate all removed linked/history rows for this ID'))
            note=W.QLabel('Player and appearance are restored together. Linked history stays removed by default: without a removal log, earlier deletions cannot be distinguished from this player removal.');note.setWordWrap(True);layout.addWidget(note);self.removed.currentIndexChanged.connect(self.restore_team);self.restore_team()
        self.review=W.QPlainTextEdit();self.review.setReadOnly(True);self.review.setMaximumHeight(95);layout.addWidget(self.review);self.changes=W.QTableWidget(0,5);self.changes.setHorizontalHeaderLabels(['Table','Row','Field','Before','After']);self.changes.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers);self.changes.horizontalHeader().setStretchLastSection(True);layout.addWidget(self.changes,1)
        self.preview_button=W.QPushButton('Preview changes');self.preview_button.clicked.connect(self.preview);layout.addWidget(self.preview_button);self.buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);self.buttons.button(W.QDialogButtonBox.StandardButton.Ok).setText('Apply to roster');self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject);layout.addWidget(self.buttons)
        for widget in self.controls:
            signal=widget.textChanged if isinstance(widget,W.QLineEdit) else widget.currentIndexChanged if isinstance(widget,W.QComboBox) else widget.valueChanged if isinstance(widget,W.QSpinBox) else widget.toggled if isinstance(widget,W.QCheckBox) else widget.itemSelectionChanged
            signal.connect(self.invalidate)
            if isinstance(widget,W.QComboBox) and widget.isEditable():widget.editTextChanged.connect(self.invalidate)
        self.invalidate()
    def add(self,label,widget):self.form.addRow(label,widget);self.controls.append(widget);return widget
    def team_box(self,current):
        box=W.QComboBox()
        for team,name in sorted(self.roster.team_names().items(),key=lambda item:item[1]):box.addItem(f'{name} [{team}]',team)
        if box.findData(current)>=0:box.setCurrentIndex(box.findData(current))
        return box
    def bulk_state(self):
        kind=self.operation.currentData();self.fields.setEnabled(kind in ('adjust','normalize'));self.delta.setEnabled(kind=='adjust');self.recalculate.setEnabled(kind in ('adjust','normalize'));self.team.setEnabled(self.scope.currentData()=='team')
        if kind=='unlock' and self.scope.currentData()=='player':self.scope.setCurrentIndex(2)
    def coach_mode(self):
        source=self.mode.currentData();t=self.roster.tables['coaches.dbf'];r=self.record
        self.first.setText((t.value(r,'FNAME') or t.value(r,'FIRSTNAME')) if source else 'New');self.last.setText((t.value(r,'NAME') or t.value(r,'LASTNAME')) if source else 'Coach');self.height.setValue(t.integer(r,'HEIGHT',78) if source else 78);self.weight.setValue(t.integer(r,'WEIGHT',220) if source else 220);self.package.setText(t.value(r,'PLAYERPKG') if source else '')
        if source and self.team.findData(t.integer(r,'TEAM'))>=0:self.team.setCurrentIndex(self.team.findData(t.integer(r,'TEAM')))
        for field,box in self.enums.items():
            value=t.integer(r,field) if source else 0
            if box.findData(value)<0:box.addItem(f'Unknown [{value}]',value)
            box.setCurrentIndex(box.findData(value))
    def jersey_template(self):
        table=self.roster.tables.get('teamgear.dbf');row=self.template.currentData()
        self.shape.setText(table.value(row,'SHPNAME') if table is not None and row is not None else '')
    def restore_team(self):
        row=self.removed.currentData();p=self.roster.tables['players.dbf']
        if row is not None and self.team.findData(p.integer(row,'TEAM'))>=0:self.team.setCurrentIndex(self.team.findData(p.integer(row,'TEAM')))
    def invalidate(self,*args):self.plan=None;self.buttons.button(W.QDialogButtonBox.StandardButton.Ok).setEnabled(False);self.review.setPlainText('Choose settings, then Preview changes.');self.changes.setRowCount(0)
    def preview(self):
        try:
            if self.kind=='bulk':plan=self.roster.prepare_bulk(self.operation.currentData(),self.scope.currentData(),self.selected,self.team.currentData(),[i.text() for i in self.fields.selectedItems()],self.delta.value(),self.recalculate.isChecked())
            elif self.kind=='coach':
                values=dict(first=self.first.text(),last=self.last.text(),team=self.team.currentData(),height=self.height.value(),weight=self.weight.value(),package=self.package.text());values.update({field:box.currentData() for field,box in self.enums.items()});plan=self.roster.prepare_coach(values,self.record if self.mode.currentData() else None)
            elif self.kind=='jersey':plan=self.roster.prepare_jersey(self.template.currentData(),self.team.currentData(),self.shape.text())
            else:plan=self.roster.prepare_restore(self.removed.currentData(),self.team.currentData(),self.linked.isChecked())
            self.plan=plan
            visible=plan.changes[:500]
            note=''
            if len(plan.changes)>500:
                note='\nShowing the first 500 changes.'
                if self.kind=='bulk' and self.roster.game in ('07','08'):
                    ids={field for _,field,_,_ in TYPES}
                    visible.extend(change for change in plan.changes[500:] if change[2] in ids)
                    note='\nShowing the first 500 changes plus any remaining dunk package changes.'
            self.review.setPlainText(plan.description+note)
            self.changes.setRowCount(len(visible))
            for r,change in enumerate(visible):
                name,row,field,before,after=change
                for c,value in enumerate((name,row+1,field,before,after)):self.changes.setItem(r,c,W.QTableWidgetItem(str(value)))
            self.buttons.button(W.QDialogButtonBox.StandardButton.Ok).setEnabled(bool(plan.replacements))
        except Exception as e:self.invalidate();self.review.setPlainText(str(e))
