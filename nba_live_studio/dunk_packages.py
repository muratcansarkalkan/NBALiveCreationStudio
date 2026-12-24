# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass
from pathlib import Path
from random import choice

# Native type order, players.dbf selector, VALIDSSTAR mask, AI file.
TYPES = (
    ('Regular', 'DUNKPACK', 0, 'dpckreg.inf'),
    ('High Flyer', 'SS_HF_ANI', 4, 'dpckhf.inf'),
    ('Power', 'SS_PW_ANI', 32, 'dpckpow.inf'),
)


@dataclass(frozen=True)
class Package:
    limits: tuple
    moves: tuple

    def blockers(self, stats):
        reasons = []
        for i, (name, value) in enumerate(zip(('Height', 'Weight', 'Dunk'), stats)):
            low, high = self.limits[2*i:2*i+2]
            if not low <= value <= high:
                reasons.append(f'{name} {low}-{high}')
        return reasons


# EA short English localization IDs. Some entries only store the numeric ID.
_WEIGHTS = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_', (588,4926,3025,1128,2035,7413,5774,4787,1082,2135,1675,7255,7617,
    7738,4615,6304,6995,5468,3311,6914,4567,5768,1743,1382,4544,4524,
    5757,7535,408,5274,1092,2565,7332,23,3296,2222,2566)))


def move_name(token, catalog):
    key = token.lstrip("$").upper()
    if catalog and set(key) <= _WEIGHTS.keys():
        identity = sum(_WEIGHTS[c] for c in key)
        for table in catalog.tables:
            label = table.lookup(identity, key)
            if label:
                return label
    return token


def load_packages(root, catalog=None):
    ai = Path(root) / 'ai'
    moves = []
    path = ai / 'dpckani.inf'
    for n, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f'Invalid animation at {path}, line {n}')
        key, anim = parts
        moves.append(f'{move_name(key, catalog)} ({anim})')
    result = {}
    for _, field, _, filename in TYPES:
        path = ai / filename
        rows = []
        for n, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
            try:
                values = tuple(map(int, line.split()))
                if (len(values) < 7 or any(values[i] > values[i+1] for i in (0, 2, 4))
                        or any(i < 0 or i >= len(moves) for i in values[6:])):
                    raise ValueError
            except ValueError as e:
                raise ValueError(f'Invalid package at {path}, line {n}') from e
            rows.append(Package(values[:6], tuple(moves[i] for i in values[6:])))
        if not rows:
            raise ValueError(f'Empty package list in {path}')
        result[field] = rows
    return result


# The two PC releases have identical stock limits. Keep row IDs, including
# repeated bounds for packages with different moves. No animation assets here.
_STOCK = {
    'DUNKPACK': (
        (0,84,0,200,0,100), (0,84,0,200,0,100), (0,84,0,250,0,100),
        (0,90,0,500,0,100), (0,84,0,500,0,100), (0,84,0,500,45,100),
        (0,84,0,500,45,100), (0,90,0,250,70,100), (0,90,250,500,70,100),
        (0,84,0,500,70,100), (0,84,0,500,75,100), (0,84,0,500,75,100),
        (0,84,0,500,75,100), (81,90,250,500,75,100), (0,90,240,500,70,100),
        (81,90,270,500,75,100), (77,84,0,500,80,100)),
    'SS_HF_ANI': ((0,84,0,500,0,100),) * 2,
    'SS_PW_ANI': ((0,90,0,500,0,100),) * 2,
}


def automatic_packages(root):
    if root:
        return load_packages(root)
    return {field: tuple(Package(bounds, ()) for bounds in rows)
            for field, rows in _STOCK.items()}


class Selection:
    def __init__(self, roster, row, packages, ar=None):
        if roster.game not in ('07', '08'):
            raise ValueError('Select Live 07 or 08.')
        self.table = p = roster.tables['players.dbf']
        self.row = row
        self.packages = packages
        if ar is None:
            ar = roster.appearance_row(row)
        if ar is None:
            raise ValueError('No matching appearance record.')
        a = roster.tables['appearance.dbf']
        self.stats = (a.integer(ar, 'HEIGHT', None), a.integer(ar, 'WEIGHT', None),
                      p.integer(row, 'DNKABILITY', None))
        if None in self.stats:
            raise ValueError('Height, weight and dunk ability are required.')
        self.mask = p.integer(row, 'VALIDSSTAR', None)
        self.original = {}
        self.locked = {}
        self.valid = {}
        for _, field, bit, _ in TYPES:
            self.original[field] = p.integer(row, field, None)
            if not p.has(field):
                self.locked[field] = f'Missing {field}'
            elif bit and (self.mask is None or not self.mask & bit):
                self.locked[field] = f'Requires VALIDSSTAR bit 0x{bit:02X}'
            else:
                self.valid[field] = [i for i, pkg in enumerate(packages[field])
                                     if not pkg.blockers(self.stats)]

    def repair(self, current):
        return {field: choice(ids) if ids else 0 for field, ids in self.valid.items()
                if current[field] not in (ids or [0])}

    def apply(self, current):
        changes = {k: v for k, v in current.items() if v != self.original[k]}
        for field, value in changes.items():
            if field not in self.valid or value not in (self.valid[field] or [0]):
                raise ValueError(f'Unavailable package {value} for {field}')
        if changes:
            snapshot = self.table.snapshot()
            try:
                for field, value in changes.items():
                    self.table.set(self.row, field, value)
            except Exception:
                self.table.restore(snapshot)
                raise
        return changes
