# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
from PyQt6 import QtCore, QtGui, QtWidgets as W
from .logo_creation import logo_types, dimensions, build_logo, install_outputs, output_specs, export_templates, higher_priority_override
from .asset_widgets import qimage
from . import logo07

class LogoCreatorDialog(W.QDialog):
    def __init__(self,owner,initial_code=None):
        super().__init__(owner);self.owner=owner;self.game=owner.game.currentData();self.types=logo_types(self.game);self.built=None;self.review_root=None;self.setWindowTitle('Create Team Logo');self.resize(760,780)
        layout=W.QVBoxLayout(self)
        title=W.QLabel('Create Team Logo — NBA Live '+('2005' if self.game=='05' else self.game));title.setStyleSheet('font-size:19px;font-weight:600');layout.addWidget(title)
        step1=W.QGroupBox('1. Start with a Photoshop template');l=W.QVBoxLayout(step1)
        note=W.QLabel('Export the PSDs for this game, draw on the transparent artwork layer, then export a PNG without resizing or trimming. Each PSD includes a hidden base-reference layer.')
        if self.game in logo07.LAYOUTS:note.setText('Export the full PNG from the final PSD. Keep the template mask enabled. Studio preserves your PNG transparency exactly.')
        note.setWordWrap(True);l.addWidget(note)
        self.export_button=W.QPushButton('Export Photoshop Templates…');self.export_button.clicked.connect(self.export_psds);l.addWidget(self.export_button);layout.addWidget(step1)
        step2=W.QGroupBox('2. Choose a logo type and PNG');form=W.QFormLayout(step2)
        self.kind=W.QComboBox()
        for spec in self.types:self.kind.addItem(spec.label,spec)
        form.addRow('Logo type',self.kind)
        self.required=W.QLabel();self.required.setWordWrap(True);form.addRow('Required PNG',self.required)
        self.team=W.QComboBox();self.team.addItem('Custom asset code',None)
        roster=owner.roster
        if roster and roster.game==self.game and 'teams.dbf' in roster.tables:
            table=roster.tables['teams.dbf']
            for row in range(len(table)):
                if table.value(row,'DELETED')!='True':self.team.addItem(roster.team_names().get(table.integer(row,'TEAMNUM'),str(table.integer(row,'TEAMNUM'))),row)
        form.addRow('Team',self.team)
        self.code=W.QLineEdit(initial_code or '');self.code.setMaxLength(4);form.addRow('Asset code',self.code)
        png_row=W.QWidget();h=W.QHBoxLayout(png_row);h.setContentsMargins(0,0,0,0);self.png=W.QLineEdit();self.png.setReadOnly(True);h.addWidget(self.png);choose=W.QPushButton('Choose PNG…');choose.clicked.connect(self.choose_png);h.addWidget(choose);form.addRow('PNG file',png_row);layout.addWidget(step2)
        step3=W.QGroupBox('3. Preview and install');l=W.QVBoxLayout(step3)
        self.destination=W.QLabel();self.destination.setWordWrap(True);self.destination.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse);l.addWidget(self.destination)
        self.shadow=W.QLabel();self.shadow.setWordWrap(True);self.shadow.setStyleSheet('color:#a05a00');l.addWidget(self.shadow)
        self.preview_button=W.QPushButton('Build Preview');self.preview_button.clicked.connect(self.preview);l.addWidget(self.preview_button)
        self.image=W.QLabel('Choose a PNG, then build the preview.');self.image.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);self.image.setMinimumHeight(190);self.image.setStyleSheet('background:#e4e6e8;border:1px solid #aeb5bb');l.addWidget(self.image)
        self.status=W.QLabel();self.status.setWordWrap(True);l.addWidget(self.status)
        bottom=W.QHBoxLayout();folder=W.QPushButton('Game Folder…');folder.clicked.connect(self.choose_folder);bottom.addWidget(folder);bottom.addStretch();self.install_button=W.QPushButton('Save to Game / nba');self.install_button.setEnabled(False);self.install_button.clicked.connect(self.install);bottom.addWidget(self.install_button);l.addLayout(bottom);layout.addWidget(step3)
        close=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Close);close.rejected.connect(self.reject);layout.addWidget(close)
        self.kind.currentIndexChanged.connect(self.kind_changed);self.code.textChanged.connect(self.invalidate);self.png.textChanged.connect(self.invalidate);self.team.currentIndexChanged.connect(self.team_changed)
        self.kind_changed()
    def spec(self):return self.kind.currentData()
    def kind_changed(self):
        if self.game in logo07.LAYOUTS:
            size=dimensions(self.spec())
            self.required.setText(f'{size[0]} × {size[1]} pixels · '+logo07.template_path(self.spec(),size).name)
        else:
            w,h=dimensions(self.spec());self.required.setText(f'{w} × {h} pixels (width × height). '+('DXT3; alpha uses 4-bit precision.' if self.spec().key=='trans' else 'RGBA texture; transparency is preserved.'))
        self.code.setPlaceholderText('4-character transition asset code' if self.spec().key=='trans' else '2-character TEAMABR2 code')
        if self.team.currentData() is not None:self.team_changed()
        self.invalidate()
    def team_changed(self):
        row=self.team.currentData()
        if row is not None:
            field='TEAMABR4' if self.spec().key=='trans' else 'TEAMABR2'
            self.code.setText(self.owner.roster.tables['teams.dbf'].value(row,field).strip().lower())
        self.invalidate()
    def invalidate(self,*args):
        self.built=None;self.review_root=None;self.install_button.setEnabled(False);self.status.clear();self.image.clear();self.image.setText('Build Preview to review this PNG.');self.update_destination()
    def update_destination(self):
        code=self.code.text().strip().lower();spec=self.spec();name=code+'_trans.fsh' if spec.key=='trans' else spec.path.name.replace('aq',code or '{code}')
        store=self.owner.asset_store();self.shadow.clear()
        if self.game in logo07.LAYOUTS:
            outputs=[item.path.name.replace('aq',code or '{code}') for item in output_specs(spec)]
            if store:
                self.destination.setText(f'Save to {store.game_dir / "nba"} with backups\n'+', '.join(outputs))
                if len(code)==2 and code.isascii() and code.isalnum() and any(higher_priority_override(store,n) for n in outputs):
                    self.shadow.setText('An sgsm override may hide the new logo.')
            else:
                self.destination.setText('Choose a game folder to save. Preview and template export are available.')
            return
        if store:
            self.destination.setText('Output: '+str(store.game_dir/'nba'/name)+'\nExisting files receive a timestamped backup before replacement.')
            if len(code)==spec.code_length:
                shadow=higher_priority_override(store,name)
                if shadow:self.shadow.setText('A higher-priority sgsm override exists: '+str(shadow)+'. It may hide the new nba logo; this tool leaves it in place.')
        else:self.destination.setText('Choose a game folder to save into its nba directory. Preview and template export do not need a game folder.')
    def choose_png(self):
        path,_=W.QFileDialog.getOpenFileName(self,'Choose Logo PNG',filter='PNG image (*.png)')
        if path:self.png.setText(path)
    def choose_folder(self):self.owner.choose_game_dir();self.invalidate()
    def export_psds(self):
        directory=W.QFileDialog.getExistingDirectory(self,'Export Photoshop Templates')
        if not directory:return
        try:
            folder=Path(directory)/('NBA_Live_'+self.game+'_Logo_Templates');paths=export_templates(self.game,folder)
            self.status.setText(f'Exported {len(paths)-1} PSD templates and instructions to {folder}')
        except Exception as e:self.status.setText(str(e))
    def preview(self):
        self.built=None;self.install_button.setEnabled(False)
        try:
            if not self.png.text():raise ValueError('Choose a PNG image first.')
            W.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
            try:built=build_logo(self.spec(),self.code.text(),self.png.text())
            finally:W.QApplication.restoreOverrideCursor()
            self.built=built;store=self.owner.asset_store();self.review_root=store.game_dir if store else None
            pixmap=QtGui.QPixmap.fromImage(qimage(built.preview.rgba));self.image.setPixmap(pixmap.scaled(420,220,QtCore.Qt.AspectRatioMode.KeepAspectRatio,QtCore.Qt.TransformationMode.SmoothTransformation))
            names=', '.join(item.name for item in built.outputs)
            self.status.setText(f'Ready: {names} · source PNG {built.size[0]}×{built.size[1]} · {sum(len(item.data) for item in built.outputs):,} bytes\n'+built.preview.detail)
            self.install_button.setEnabled(store is not None);self.update_destination()
        except Exception as e:self.image.clear();self.image.setText('Preview unavailable');self.status.setText(str(e))
    def install(self):
        if self.built is None:return
        try:
            store=self.owner.asset_store()
            if store is None or store.game_dir!=self.review_root:raise ValueError('Game folder changed. Build the preview again before saving.')
            saved=install_outputs(store,self.built)
            target=saved[0][0]
            self.status.setText('\n'.join('Saved: '+str(p)+('\nBackup: '+str(b) if b else '') for p,b in saved))
            self.owner.statusBar().showMessage('Logo saved: '+str(target))
            from .asset_widgets import PreviewWidget
            for widget in self.owner.findChildren(PreviewWidget):widget.reload()
            self.install_button.setEnabled(False)
        except Exception as e:self.status.setText(str(e))
