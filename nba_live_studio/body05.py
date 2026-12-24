# SPDX-License-Identifier: GPL-3.0-only
"""NBA Live 2005 roster body selection and local model inventory."""
import re
from .ea import AssetError

# 0xBDF68C in nba2005.exe. Slot 7 contains the literal "dummy".
MODELS = ('player_skinny', 'player_lean', 'player_med', 'player_cut',
          'player_medcut', 'player_thick', 'player_thickcut', 'dummy',
          'player_historic')
LABELS = ('Skinny', 'Lean', 'Medium', 'Cut', 'Medium cut', 'Thick',
          'Thick cut', 'Dummy / placeholder', 'Historic',
          'Custom / player-specific body')


def model_name(value, package):
    if value == 9:
        return 'player_' + package.strip().lower() if package.strip() else None
    return MODELS[value if 0 <= value < 9 else 8]


def describe_body(raw, package, store):
    try:
        value = int(raw)
    except (ValueError, TypeError):
        value = None
    if value is None:
        active = 'BODYTYPE is unset or invalid.'
    elif value == 7:
        active = 'BODYTYPE 7 points to dummy. No standard body model is assigned.'
    elif value == 9:
        active = 'BODYTYPE 9 uses the custom body for this PLAYERPKG.'
    else:
        label = LABELS[value] if 0 <= value <= 8 else 'Historic fallback'
        active = f'BODYTYPE {value} uses {label} ({model_name(value, package)}).'

    stem = model_name(9, package)
    if not stem:
        return active + '\nCustom body lookup requires PLAYERPKG.'
    if not re.fullmatch(r'player_[^\\/:*?"<>|\x00-\x1f]+', stem):
        return active + '\nCannot use this PLAYERPKG as a model filename.'
    names = [f'{stem}{lod}.ebo' for lod in 'BCD']
    if store is None:
        status = 'Choose the game folder to check the files.'
    else:
        found = []
        for lod, name in zip('BCD', names):
            try:
                store.resolve(name, f'players/plyrlod{lod.lower()}.viv')
            except (AssetError, OSError, ValueError):
                continue
            found.append(lod)
        if len(found) == 3:
            status = 'All three models found.'
        elif found:
            status = 'Only found ' + ', '.join(found) + '.'
        else:
            status = 'No matching models found.'
    return active + '\nCustom models [9]  ' + ', '.join(names) + '\n' + status
