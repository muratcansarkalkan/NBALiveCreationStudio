# SPDX-License-Identifier: GPL-3.0-only
"""Final 07 and 08 team-logo layouts and Photoshop artwork."""
from pathlib import Path
from . import ea

TEMPLATES = Path(__file__).resolve().parents[1] / 'PhotoshopTemplates'
SHARED = [
    ('large', 'Large', 'logos~large~aq_l.big'),
    ('medium', 'Medium', 'logos~medium~aq.big'),
    ('port_lrg', 'Portrait Large (+ P)', 'logos~port_lrg~aq.big'),
    ('roadtrip', 'Road Trip', 'logos~roadtrip~aq.big'),
    ('schedule', 'Schedule', 'schedule~sched_aq.big'),
    ('score', 'Score', 'logos~score~aq_s.big'),
    ('wordmark', 'Wordmark', 'logos~wordmark~aq.big'),
]
LAYOUTS = {'07': SHARED, '08': SHARED + [('jsel', 'Jersey Selection', 'logos~large~aq_jsel.big')]}


def template_path(spec, size):
    w, h = size
    prefix = f'NBA_Live_{spec.game}'
    return TEMPLATES / prefix / f'{prefix}_{spec.key}_{w}x{h}.psd'


def template_bytes(spec, size):
    path = template_path(spec, size)
    data = path.read_bytes()
    if (data[:6] != b'8BPS\x00\x01' or len(data) < 26 or
            (int.from_bytes(data[18:22], 'big'), int.from_bytes(data[14:18], 'big')) != size):
        raise ea.AssetError(f'Invalid Photoshop template or canvas size: {path.name}')
    return data


def instructions(game, rows):
    return (f'# NBA Live {game} logo templates\n\n'
            'Place artwork inside the masked group where present. Keep the Score fade'
            ' and any Jersey Selection translucency in the PNG. Studio preserves alpha'
            ' exactly. Export a single transparent PNG at the full canvas size.\n\n'
            'Enter a two-character TEAMABR2 code. Portrait Large creates both the regular'
            ' and _p packages from one PNG. Save writes to nba immediately.\n\n'
            '| Type | PNG size | Photoshop template |\n|---|---|---|\n'
            + '\n'.join(rows) + '\n')
