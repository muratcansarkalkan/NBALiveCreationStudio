# SPDX-License-Identifier: GPL-3.0-only
"""NBA Live 08 player shooting fields. Zone IDs follow GetPlayerGotoMoveZones."""
from PyQt6 import QtWidgets as W


def shooting_page(window, row):
    players = window.roster.tables['players.dbf']
    page = W.QWidget()
    layout = W.QVBoxLayout(page)

    def editor(field):
        if not players.has(field):
            return W.QLabel('Missing field')
        edit = window.field_widget(players, row, field, 'players.dbf')
        edit.setObjectName(field)
        edit.setPlaceholderText('Unset')
        return edit

    def id_row(field):
        edit = editor(field)
        line = W.QHBoxLayout()
        line.addWidget(edit)
        if not players.has(field):
            return line
        picker = W.QComboBox()
        picker.setObjectName(field+'_examples')
        picker.addItem('Copy ID from roster…')
        examples = {}
        for i in range(len(players)):
            raw = players.value(i, field)
            if not raw.isdecimal() or players.value(i, 'DELETED') == 'True':
                continue
            name = f"{players.value(i,'FNAME')} {players.value(i,'NAME')}".strip()
            examples.setdefault(int(raw), {}).setdefault(name, None)
        for number, names in sorted(examples.items()):
            sample = ', '.join(list(names)[:2]) if number else ''
            picker.addItem(f'{number}   {sample}'.strip(), number)

        def copy(index):
            if index > 0:
                edit.setText(str(picker.itemData(index)))
                edit.studio_finish()
                picker.setCurrentIndex(0)

        picker.activated.connect(copy)
        line.addWidget(picker, 2)
        return line

    moves = W.QGroupBox('Shot and move IDs')
    form = W.QFormLayout(moves)
    form.addRow('Signature shot  ·  SIGSHT1', id_row('SIGSHT1'))
    form.addRow('Go-to move  ·  GOTOMOVE', id_row('GOTOMOVE'))
    mask = editor('GTMHOTSPOT')
    form.addRow('Zone mask  ·  GTMHOTSPOT', mask)
    layout.addWidget(moves)
    note = W.QLabel('Hot spot values and go-to move zones are independent. '
                    'Check a zone to include it in the move mask. Zone numbers follow the game’s internal order.')
    note.setWordWrap(True)
    layout.addWidget(note)
    group = W.QGroupBox('Hot spots')
    grid = W.QGridLayout(group)
    boxes = []
    for column in (0, 4):
        grid.addWidget(W.QLabel('Field'), 0, column)
        grid.addWidget(W.QLabel('Value'), 0, column+1)
        grid.addWidget(W.QLabel('Go-to move'), 0, column+2)
    grid.setColumnMinimumWidth(3, 16)
    for zone in range(14):
        field = f'HOTSPOT_{zone}'
        line, col = 1 + zone % 7, 4 * (zone // 7)
        grid.addWidget(W.QLabel(field), line, col)
        grid.addWidget(editor(field), line, col+1)
        box = W.QCheckBox(f'Zone {zone}')
        box.setObjectName(f'zone_{zone}')
        box.setToolTip(f'Bit {zone} · decimal {1 << zone}')
        grid.addWidget(box, line, col+2)
        boxes.append(box)
    layout.addWidget(group)
    summary = W.QLabel()
    summary.setWordWrap(True)
    layout.addWidget(summary)
    layout.addStretch()

    def refresh():
        raw = players.value(row, 'GTMHOTSPOT')
        valid = players.has('GTMHOTSPOT') and (not raw or raw.isdecimal())
        value = int(raw) if raw.isdecimal() else 0
        for bit, box in enumerate(boxes):
            box.setEnabled(valid)
            box.setChecked(bool(value & (1 << bit)))
        if not valid:
            summary.setText('Zone selection requires a nonnegative GTMHOTSPOT value or an empty field.')
        elif not raw:
            summary.setText('No zone mask set.')
        else:
            text = f'{(value & 0x3fff).bit_count()} of 14 zones selected'
            if value >> 14:
                text += '  •  Higher bits preserved'
            summary.setText(text)

    def toggle(bit, checked):
        value = players.integer(row, 'GTMHOTSPOT')
        updated = value | (1 << bit) if checked else value & ~(1 << bit)
        mask.setText(str(updated))
        mask.studio_finish()
        refresh()

    if players.has('GTMHOTSPOT'):
        # field_widget commits first, including rollback on DBF width errors.
        mask.editingFinished.connect(refresh)
        finish = mask.studio_finish

        def commit_mask():
            ok = finish()
            refresh()
            return ok

        mask.studio_finish = commit_mask
        for bit, box in enumerate(boxes):
            box.clicked.connect(lambda checked, i=bit: toggle(i, checked))
    refresh()
    scroll = W.QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(page)
    return scroll
