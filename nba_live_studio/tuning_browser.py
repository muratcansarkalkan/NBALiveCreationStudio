# SPDX-License-Identifier: GPL-3.0-only
"""Read-only tuning directory inspector. Unknown tables stay in hex."""
import json
import struct
from pathlib import Path

from PyQt6 import QtWidgets as W, QtGui
from . import tuning


def inspect_bin(path, game):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('File exceeds the tuning viewer limit of 1 MiB.')
    data = path.read_bytes()
    name = path.name.casefold()
    info = tuning.identity(path, data)
    info['game'] = game
    info['ends_in_BRK'] = data.endswith(b'BRK')
    try:
        if name == 'tradeval.bin':
            info.update(tuning.decode_trade(path, game))
        elif name == 'cashdata.bin':
            info.update(tuning.decode_cash(path, game))
        elif name == 'offseasn.bin':
            info.update(tuning.decode_offseason(path, game))
        elif name == 'primacy.bin' and len(data) == 174:
            info.update(totals=struct.unpack_from('<8H', data),
                        starter_percentages=struct.unpack_from('<8H', data, 16),
                        bench_percentages=tuning.matrix(data, 32, 8, 10),
                        rating_ids=dict(zip(tuning.POSITIONS, tuning.matrix(data, 112, 5, 4))),
                        modifiers={p:struct.unpack_from('<4H', data, 132+8*i)
                                   for i,p in enumerate(tuning.POSITIONS)},
                        one_rating_per_hit=data[172], starter_spread_by_five=data[173])
        elif name == 'lineups.bin' and len(data) == 1920:
            records = []
            for offset in range(0, len(data), 16):
                values = struct.unpack_from('<10b', data, offset)
                records.append(dict(group=offset//240, slot=offset//16%15,
                                    bench_index=values[0], preferred_position=values[1],
                                    secondary_position=values[2], secondary_penalty=values[3],
                                    rating_id_percent_pairs=[values[i:i+2] for i in (4,6,8)],
                                    remaining_bytes=list(data[offset+10:offset+16])))
            info['lineup_records'] = records
        else:
            info['layout'] = 'No matching decoder. See raw bytes.'
    except (ValueError, struct.error) as exc:
        info['error'] = str(exc)
    return info, data


class BinBrowser(W.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.files = {}
        self.folder = None
        layout = W.QVBoxLayout(self)
        self.location = W.QLabel('Choose a tuning folder to inspect its BIN files.')
        self.location.setWordWrap(True)
        layout.addWidget(self.location)
        self.names = W.QComboBox()
        self.names.currentTextChanged.connect(self.select)
        layout.addWidget(self.names)
        views = W.QTabWidget()
        layout.addWidget(views)
        self.info = W.QPlainTextEdit()
        self.raw = W.QPlainTextEdit()
        for label, editor in [('Tables and file details',self.info), ('Raw bytes',self.raw)]:
            editor.setReadOnly(True)
            editor.setFont(QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont))
            views.addTab(editor, label)

    def load(self, folder, game):
        folder = tuning.tuning_folder(folder, game)
        paths = sorted((p for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower()=='.bin'),
                       key=lambda p:p.name.casefold())
        if not paths:
            raise ValueError('No BIN files here. Choose the extracted tuning folder.')
        files = {}
        for p in paths:
            try:
                files[p.name] = inspect_bin(p, game)
            except (OSError, ValueError) as exc:
                files[p.name] = ({'error':str(exc)}, b'')
        self.folder = folder.resolve()
        self.files = files
        self.location.setText(f'Live {game}  ·  {len(files)} files  ·  {folder}')
        self.names.clear()
        self.names.addItems(list(files))
        return {name.casefold():info for name,(info,_) in files.items() if 'error' not in info}

    def select(self, name):
        if name not in self.files:
            return
        info, data = self.files[name]
        self.info.setPlainText(json.dumps(info, indent=2, ensure_ascii=False))
        self.raw.setPlainText('\n'.join(f'{i:06X}   {data[i:i+16].hex(" ")}'
                                        for i in range(0,len(data),16)))

