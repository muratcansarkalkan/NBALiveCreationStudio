# SPDX-License-Identifier: GPL-3.0-only
"""Standalone conversion workflow. The open Studio roster is never an output target."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from PyQt6 import QtCore, QtGui, QtWidgets as W

TARGETS = {'05': '2005', '06': '2006'}


def run_job(game, mode, source, year, destination=None, mapping=None):
    if game not in TARGETS:
        raise ValueError('Select NBA Live 2005 or 06 to convert a roster.')
    from . import converter_core as core
    root = Path(core.__file__).parent
    config = core.ConversionConfig(root, source, year, TARGETS[game], destination,
                                   team_overrides=mapping or {}, source_mode=mode)
    if destination is None:
        _, teams = core.read_source(config)
        rows = core.build_default_team_mapping(root, teams, year, config.target_game)
        active = [r for r in rows if r['Active']]
        if not active:
            raise ValueError('No active teams found. Check the source and season.')
        return active, core.load_live_team_catalog(root, config.target_game)
    if not destination.is_dir():
        raise ValueError('Choose an existing output folder.')
    if not mapping or None in mapping.values():
        raise ValueError('Choose a Live team for each active source team.')
    output = destination / f'Live{config.target_game}_{year}_{uuid4().hex[:8]}'
    with TemporaryDirectory(dir=destination) as stage:
        config.output_dir = Path(stage)
        core.convert_roster(config)
        summary = (config.output_dir / 'conversion_summary.txt').read_text(encoding='utf-8-sig')
        config.output_dir.rename(output)
    return output, summary


class Worker(QtCore.QThread):
    def __init__(self, parent, args):
        super().__init__(parent)
        self.args = args
        self.error = None

    def run(self):
        try:
            self.result = run_job(*self.args)
        except ModuleNotFoundError as exc:
            self.error = f'{exc}. Run install_dependencies.bat and restart Studio.'
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class ConverterDialog(W.QDialog):
    def __init__(self, game, parent=None):
        super().__init__(parent)
        if game not in TARGETS:
            raise ValueError('Unsupported conversion target')
        self.game = game
        self.worker = None
        self.output = None
        self.setWindowTitle('NBA 2K14 Roster Converter')
        self.resize(810, 640)
        layout = W.QVBoxLayout(self)
        layout.addWidget(W.QLabel(f'<b>NBA 2K14 → NBA Live {TARGETS[game]}</b>'))
        layout.addWidget(W.QLabel('Exports players.dbf and appearance.dbf with reports in a new subfolder. '
                                  'Your open roster remains unchanged.', wordWrap=True))
        self.inputs = W.QWidget()
        form = W.QFormLayout(self.inputs)
        form.setContentsMargins(0, 0, 0, 0)
        self.mode = W.QComboBox()
        self.mode.addItem('NBA 2K14 roster (.ROS)', 'ros')
        self.mode.addItem('RED MC folder (Players.csv and Teams.csv)', 'redmc')
        form.addRow('Source format', self.mode)
        self.source = W.QLineEdit()
        self.destination = W.QLineEdit()
        for label, field in [('Source', self.source), ('Output folder', self.destination)]:
            line = W.QHBoxLayout()
            line.addWidget(field)
            browse = W.QPushButton('Browse…')
            browse.clicked.connect(lambda _, f=field: self.browse(f))
            line.addWidget(browse)
            form.addRow(label, line)
        self.year = W.QSpinBox()
        self.year.setRange(1947, 2100)
        self.year.setValue(2003)
        review = W.QPushButton('Review teams')
        review.clicked.connect(lambda: self.start(False))
        line = W.QHBoxLayout()
        line.addWidget(self.year)
        line.addStretch()
        line.addWidget(review)
        self.save_profile = W.QPushButton('Save mapping…')
        self.load_profile = W.QPushButton('Load mapping…')
        self.save_profile.clicked.connect(self.save_mapping)
        self.load_profile.clicked.connect(self.load_mapping)
        line.addWidget(self.save_profile)
        line.addWidget(self.load_profile)
        form.addRow('Season ending year', line)
        layout.addWidget(self.inputs)
        self.table = W.QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['2K14 team', 'Initial match', 'Live destination'])
        self.table.horizontalHeader().setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)
        self.report = W.QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setMaximumHeight(170)
        layout.addWidget(self.report)
        buttons = W.QHBoxLayout()
        self.open_output = W.QPushButton('Open output folder')
        self.open_output.clicked.connect(lambda: QtGui.QDesktopServices.openUrl(
            QtCore.QUrl.fromLocalFile(str(self.output))))
        buttons.addWidget(self.open_output)
        self.details = W.QPushButton('Player report…')
        self.details.clicked.connect(self.player_report)
        buttons.addWidget(self.details)
        self.review_output = W.QPushButton('Open in Studio')
        self.review_output.clicked.connect(self.accept)
        buttons.addWidget(self.review_output)
        buttons.addStretch()
        self.convert = W.QPushButton('Convert roster')
        self.convert.clicked.connect(lambda: self.start(True))
        buttons.addWidget(self.convert)
        close = W.QPushButton('Close')
        close.clicked.connect(self.reject)
        buttons.addWidget(close)
        layout.addLayout(buttons)
        self.source.textChanged.connect(self.reset)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.year.valueChanged.connect(self.reset)
        self.reset()

    def reject(self):
        if self.worker is None:
            super().reject()

    def reset(self):
        self.table.setRowCount(0)
        self.save_profile.setEnabled(False)
        self.load_profile.setEnabled(False)
        self.set_output(None)
        self.convert.setEnabled(False)
        self.report.setPlainText('Choose a source and season, then review the team assignments.')

    def change_mode(self):
        self.source.clear()
        self.reset()

    def browse(self, field):
        if field is self.source and self.mode.currentData() == 'ros':
            path, _ = W.QFileDialog.getOpenFileName(self, 'Open NBA 2K14 roster', '', 'Roster (*.ROS *.ros)')
        else:
            path = W.QFileDialog.getExistingDirectory(self, 'Select folder')
        if path:
            field.setText(path)

    def set_output(self, path):
        self.output = path
        for button in (self.open_output, self.details, self.review_output):
            button.setEnabled(path is not None)

    def mapping(self):
        return {self.table.item(i, 0).data(QtCore.Qt.ItemDataRole.UserRole):
                self.table.cellWidget(i, 2).currentData() for i in range(self.table.rowCount())}

    def save_mapping(self):
        name, _ = W.QFileDialog.getSaveFileName(self, 'Save team mapping',
                    f'team_mapping_{self.year.value()}.json', 'JSON (*.json)')
        if name:
            try:
                obj = dict(season=self.year.value(), game=self.game, mapping=self.mapping())
                Path(name).write_text(json.dumps(obj, indent=2), encoding='utf-8')
            except OSError as exc:
                self.report.setPlainText(str(exc))

    def load_mapping(self):
        name, _ = W.QFileDialog.getOpenFileName(self, 'Load team mapping', '', 'JSON (*.json)')
        if not name:
            return
        try:
            obj = json.loads(Path(name).read_text(encoding='utf-8-sig'))
            if obj['season'] != self.year.value() or obj.get('game', self.game) != self.game:
                raise ValueError('Choose a mapping for the selected game and season.')
            changes = []
            for row, source in enumerate(self.mapping()):
                key = str(source)
                if key not in obj['mapping']:
                    continue
                box = self.table.cellWidget(row, 2)
                target = obj['mapping'][key]
                index = 0 if target is None else box.findData(int(target))
                if index < 0:
                    raise ValueError(f'Unknown Live team {target} for 2K team {source}.')
                changes.append((box, index))
            for box, index in changes:
                box.setCurrentIndex(index)
            self.report.setPlainText(f'Loaded {len(changes)} assignments. Review them before export.')
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
            self.report.setPlainText(f'Cannot load mapping. {exc}')

    def player_report(self):
        try:
            with (self.output/'conversion_players.csv').open(encoding='utf-8-sig', newline='') as f:
                records = list(csv.DictReader(f))
        except (OSError, csv.Error, UnicodeError) as exc:
            self.report.setPlainText(str(exc))
            return
        dialog = W.QDialog(self)
        dialog.resize(1040, 580)
        dialog.setWindowTitle('Player conversion report')
        layout = W.QVBoxLayout(dialog)
        filters = W.QComboBox()
        filters.addItems(['All players', 'Failed or skipped', 'Generic face', 'Missing speech'])
        layout.addWidget(filters)
        search = W.QLineEdit()
        search.setPlaceholderText('Search by player name or ID')
        layout.addWidget(search)
        fields = ['name','target_playerid','target_team','insert_status','insert_reason',
                  'playerpkg','playerpkg_status','speechid','speech_status','notes']
        table = W.QTableWidget(len(records), len(fields))
        table.setHorizontalHeaderLabels(['Name','PLAYERID','Team','Status','Reason','Package',
                                        'Face match','Speech ID','Speech match','Notes'])
        table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        for i, record in enumerate(records):
            for j, field in enumerate(fields):
                table.setItem(i, j, W.QTableWidgetItem(record.get(field, '')))
        table.resizeColumnsToContents()
        layout.addWidget(table)
        def refresh():
            query = search.text().casefold().strip()
            for i, r in enumerate(records):
                show = (True, r['insert_status'] != 'inserted', r['playerpkg_status']=='fallback_generic',
                        r['speech_status']=='missing')[filters.currentIndex()]
                table.setRowHidden(i, not show or query not in (r['name']+' '+r['target_playerid']).casefold())
        search.textChanged.connect(refresh)
        filters.currentIndexChanged.connect(refresh)
        info = W.QLabel('For future automatic matches, edit converter/compare_v02.csv. '
                        'ID7 supplies PLAYERPKG. For 2005 speech candidates, SPEECH05 marks known identities. '
                        'Generic packages come from genericfaces05_v01.csv or genericfaces06_v01.csv. The summary and warnings files describe the original conversion.')
        info.setWordWrap(True)
        layout.addWidget(info)
        edit = W.QPushButton('Edit selected match...')
        layout.addWidget(edit)

        def edit_match():
            selected = table.currentRow()
            if selected < 0:
                W.QMessageBox.information(dialog, 'Select a player', 'Select a player first.')
                return
            record = records[selected]
            if record['insert_status'] != 'inserted':
                W.QMessageBox.warning(dialog, 'Cannot edit', 'This player was not inserted.')
                return
            from .dbf_utils import DBFTable
            try:
                players = DBFTable(self.output / 'players.dbf')
                appearance = DBFTable(self.output / 'appearance.dbf')
                ident = int(record['target_playerid'])
                pi = players.find_record('PLAYERID', ident)
                ai = appearance.find_record('APPEARID', ident)
                if pi is None or ai is None:
                    raise ValueError('Player or linked appearance record was not found.')
                form = W.QDialog(dialog)
                form.setWindowTitle('Edit match - ' + record['name'])
                fl = W.QFormLayout(form)
                pkg = W.QComboBox()
                pkg.setEditable(True)
                pkg.addItem(str(players.value(pi, 'PLAYERPKG') or ''))
                import csv as csv_module
                lookup = Path(__file__).parent / 'compare_v02.csv'
                with lookup.open(encoding='utf-8-sig', newline='') as source:
                    choices = sorted({r['ID7'].strip() for r in csv_module.DictReader(source) if r.get('ID7', '').strip()})
                pkg.addItems([v for v in choices if v != pkg.currentText()])
                pkg.completer().setFilterMode(QtCore.Qt.MatchFlag.MatchContains)
                fl.addRow('PLAYERPKG', pkg)
                speech = W.QComboBox()
                speech.setEditable(True)
                initial = ident if self.game == '05' else int(players.value(pi, 'SPEECHID') or 0)
                speech.addItem(str(initial))
                with lookup.open(encoding='utf-8-sig', newline='') as source:
                    for candidate in csv.DictReader(source):
                        if self.game == '05' and candidate.get('SPEECH05', '').upper() != 'TRUE':
                            continue
                        sid = candidate.get('PLAYERID', '').strip()
                        if sid.isdigit():
                            speech.addItem(f"{sid} | {candidate.get('FNAME','')} {candidate.get('NAME','')}")
                speech.completer().setFilterMode(QtCore.Qt.MatchFlag.MatchContains)
                fl.addRow('Speech ID / PLAYERID' if self.game == '05' else 'SPEECHID', speech)
                hint = W.QLabel('In 2005 speech uses PLAYERID. Changing it also changes APPEARID. Other roster files may reference the old ID.' if self.game == '05' else 'Choose a candidate or enter a speech ID.')
                hint.setWordWrap(True)
                fl.addRow(hint)
                buttons = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Save | W.QDialogButtonBox.StandardButton.Cancel)
                buttons.accepted.connect(form.accept)
                buttons.rejected.connect(form.reject)
                fl.addRow(buttons)
                if form.exec() != W.QDialog.DialogCode.Accepted:
                    return
                value = pkg.currentText().strip().upper()
                if not value or len(value.encode('cp1252')) > players.field_map['PLAYERPKG'].length:
                    raise ValueError('PLAYERPKG is empty or too long.')
                old_pkg = str(players.value(pi, 'PLAYERPKG') or '')
                players.set_value(pi, 'PLAYERPKG', value)
                if value != old_pkg and 'ISGENERATE' in players.field_map:
                    players.set_value(pi, 'ISGENERATE', False)
                if self.game == '05':
                    appearance.set_value(ai, 'ID7', value)
                val = int(speech.currentText().split('|', 1)[0].strip())
                if val < 0:
                    raise ValueError('Speech ID must be non-negative.')
                if self.game == '06':
                    players.set_value(pi, 'SPEECHID', val)
                elif val != ident:
                    if players.find_record('PLAYERID', val) is not None or appearance.find_record('APPEARID', val) is not None:
                        raise ValueError('That PLAYERID is already in use. Choose an unused ID.')
                    players.set_value(pi, 'PLAYERID', val)
                    appearance.set_value(ai, 'APPEARID', val)
                # Prepare all changes and backups before writing either DBF.
                players.ensure_backup()
                if self.game == '05':
                    appearance.ensure_backup()
                old_players = players.path.read_bytes()
                old_appearance = appearance.path.read_bytes()
                old_report = (self.output/'conversion_players.csv').read_bytes()
                try:
                    players.save(backup=False)
                    if self.game == '05':
                        appearance.save(backup=False)
                except OSError:
                    players.path.write_bytes(old_players)
                    appearance.path.write_bytes(old_appearance)
                    raise
                record['playerpkg'] = value
                if value != old_pkg:
                    record['playerpkg_status'] = 'manual'
                    record['notes'] = record.get('notes', '').replace('No existing PLAYERPKG match; generic face package assigned.', '').strip()
                if val != initial:
                    record['speechid'] = str(val)
                    record['speech_status'] = 'manual'
                if self.game == '05':
                    record['target_playerid'] = str(val)
                try:
                    with (self.output/'conversion_players.csv').open('w', encoding='utf-8-sig', newline='') as target:
                        writer = csv.DictWriter(target, fieldnames=records[0].keys())
                        writer.writeheader()
                        writer.writerows(records)
                except OSError:
                    players.path.write_bytes(old_players)
                    appearance.path.write_bytes(old_appearance)
                    (self.output/'conversion_players.csv').write_bytes(old_report)
                    raise
                # The original summary and warnings are conversion-time snapshots.
                for j, field in enumerate(fields):
                    table.item(selected, j).setText(record.get(field, ''))
                refresh()
            except (OSError, ValueError, KeyError, UnicodeError) as exc:
                W.QMessageBox.warning(dialog, 'Could not update match', str(exc))

        edit.clicked.connect(edit_match)
        dialog.exec()

    def start(self, export):
        if self.worker is not None:
            return
        if not self.source.text().strip():
            self.report.setPlainText('Choose a source first.')
            return
        args = (self.game, self.mode.currentData(), Path(self.source.text().strip()), self.year.value())
        if export:
            if not self.destination.text().strip():
                self.report.setPlainText('Choose an output folder first.')
                return
            mapping = self.mapping()
            if None in mapping.values():
                self.report.setPlainText('Choose a destination for each unmatched team.')
                return
            args += (Path(self.destination.text().strip()), mapping)
        else:
            self.reset()
        self.inputs.setEnabled(False)
        self.table.setEnabled(False)
        self.convert.setEnabled(False)
        self.set_output(None)
        self.report.setPlainText('Converting roster…' if export else 'Reading teams…')
        self.worker = Worker(self, args)
        self.worker.finished.connect(self.completed)
        self.worker.start()

    def completed(self):
        job, self.worker = self.worker, None
        job.deleteLater()
        self.inputs.setEnabled(True)
        self.table.setEnabled(True)
        self.convert.setEnabled(bool(self.table.rowCount()))
        if job.error:
            self.report.setPlainText(job.error)
            return
        if self.table.rowCount():
            output, summary = job.result
            self.set_output(output)
            self.report.setPlainText(f'Output: {self.output}\n{summary}')
            return
        rows, catalog = job.result
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            item = W.QTableWidgetItem(f"{row['2KID']} · {row['City']} {row['Name']} {row['Abbr']}")
            item.setData(QtCore.Qt.ItemDataRole.UserRole, row['2KID'])
            self.table.setItem(i, 0, item)
            self.table.setItem(i, 1, W.QTableWidgetItem(row['MatchMethod']))
            box = W.QComboBox()
            box.addItem('Choose a Live team…', None)
            for team in catalog:
                box.addItem(f"{team['TEAMNUM']} · {team['CITYNAME']} {team['TEAMNAME']}", team['TEAMNUM'])
            box.setCurrentIndex(max(0, box.findData(row['EAID'])))
            self.table.setCellWidget(i, 2, box)
        self.convert.setEnabled(True)
        self.save_profile.setEnabled(True)
        self.load_profile.setEnabled(True)
        self.report.setPlainText(f'{len(rows)} active teams. Check the assignments before converting.')

