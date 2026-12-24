# SPDX-License-Identifier: GPL-3.0-only
#!/usr/bin/env python3
"""Read-only NBA Live 2005, 06, 07 and 08 tuning decoder. No third-party dependencies.

Usage: python -m nba_live_studio.tuning BIN_DIRECTORY [--player player.json]
Only prints JSON. Never writes a BIN, DBF, or executable.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

POSITIONS = ('C', 'PF', 'SF', 'SG', 'PG')
# Recovered constructor mapping at VA 0x651994..0x651A2E.
SELECTORS = {
    7: 'FGPBASE', 8: 'THREEPTBAS', 9: 'FTPBASE', 10: 'INSIDESC',
    11: 'DNKABILITY', 12: 'STLABILITY', 13: 'BLKABILITY', 14: 'DEFABILITY',
    15: 'DREABILITY', 16: 'DREABILITY', 17: 'BALABILITY', 18: 'OFFABILITY',
    19: 'DRIBBLE', 20: 'QUICK', 21: 'JUMP', 22: 'DSTRENGTH', 23: 'SPEED',
    24: 'FATIGUE', 25: 'DHARDY',
}

def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def matrix(data, offset, rows, columns):
    return [list(data[offset+r*columns:offset+(r+1)*columns]) for r in range(rows)]


def identity(path, data):
    return {'filename': path.name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def _new_layout(game):
    if game not in ('06','07','08'):
        raise ValueError('Tuning data requires NBA Live 06, 07 or 08.')
    return game in ('07','08')


def decode_trade(path, game='06'):
    data = path.read_bytes()
    if _new_layout(game):
        if len(data) != 303 or not data.endswith(b'BRK'):
            raise ValueError('Live 07/08 tradeval.bin must contain 303 bytes ending in BRK.')
        extra = {'vector_at_0x121':list(data[289:300]), 'trailer':'BRK'}
    elif len(data) < 316:
        raise ValueError('tradeval.bin must contain at least the 316 bytes copied by this EXE')
    else:
        extra = {'constructor_overwritten_file_span':'0x124..0x13A (inclusive)',
                 'bytes_after_constructor_copy':data[316:].hex()}
    offense = list(struct.unpack_from('<18h', data, 0))
    defense = list(struct.unpack_from('<18h', data, 36))
    profiles = {}
    for p, name in enumerate(POSITIONS):
        profiles[name] = {}
        for side, start, width in [('offense',72,10), ('defense',122,7)]:
            raw = list(struct.unpack_from(f'<{width}b', data, start+p*width))
            profiles[name][side] = {
                'selectors':raw,
                'fields':[None if s == -1 else SELECTORS.get(s, f'UNMAPPED_SELECTOR_{s}') for s in raw],
            }
    return {
        **identity(path,data), 'offense_thresholds_descending':offense,
        'defense_thresholds_descending':defense,
        'tier_rule':'17 - count of initial thresholds greater than sum; at most first 17 thresholds tested',
        'position_profiles':profiles,
        'decision_matrix_11_by_10':matrix(data,157,11,10),
        'special_column_10':list(data[267:278]),
        'secondary_decile_vector':list(data[278:289]),
        'game':game, **extra,
    }


def classify(total, thresholds):
    tier = 17
    for threshold in thresholds[:17]:
        if total >= threshold:
            break
        tier -= 1
    return tier


def trade_value(decoded, player):
    position = int(player['POSITION'])
    if not 0 <= position < 5:
        raise ValueError('POSITION must be 0..4 (C, PF, SF, SG, PG)')
    result = {'position':POSITIONS[position]}
    for side in ('offense','defense'):
        fields = decoded['position_profiles'][POSITIONS[position]][side]['fields']
        contributions = [{'field':f, 'value':int(player[f])} for f in fields if f is not None]
        total = sum(c['value'] for c in contributions)
        tier = classify(total, decoded[f'{side}_thresholds_descending'])
        result[side] = {'contributions':contributions,'sum':total,'tier':tier}
    return result


def decode_cash(path, game='06'):
    data = path.read_bytes()
    shift = 4 if game != '05' and _new_layout(game) else 0
    if shift and (len(data) != 680 or not data.endswith(b'BRK')):
        raise ValueError('Live 07/08 cashdata.bin must contain 680 bytes ending in BRK.')
    if not shift and len(data) != 673:
        raise ValueError('Live 2005/06 cashdata.bin must contain 673 bytes.')
    return {
        **identity(path,data),
        'game':game,
        **({'mid_level_first_year_salary':struct.unpack_from('<H',data,48)[0],
            'mid_level_raise_percent':struct.unpack_from('<H',data,50)[0],
            'trailer':'BRK'} if shift else {}),
        'salary_limits_by_experience':[dict(zip(('minimum','maximum'),struct.unpack_from('<HH',data,4*i))) for i in range(11)],
        **dict(zip(('initial_salary_cap', 'salary_cap_increment'),
                   struct.unpack_from('<HH', data, 44))),
        'position_factors':dict(zip(POSITIONS,data[48+shift:53+shift])),
        'rating_percentage_by_experience':matrix(data,53+shift,11,20),
        'age_factor_by_experience':matrix(data,273+shift,11,20),
        'term_weights_by_age_and_rating_group':matrix(data,493+shift,20,9),
        'term_group_order':['OVERALLRTG < 51','51 <= OVERALLRTG < 76','OVERALLRTG >= 76'],
        'term_bucket_lengths':term_lengths(game),
    }


def term_lengths(game):
    if game == '05':
        # Middle branch uses integer division by 33, including 99 // 33.
        return [[1, 2], [3, 4, 5, 6], [6, 7]]
    return [[1, 2], [3, 4], [5, 6] if game == '06' else [5]]


def _offseason_05(data, offset):
    return {
        'retirement': {
            'file_offset': offset,
            'overall_bands': ['<58', '58-67', '68-77', '78-89', '90+'],
            'thresholds_by_game_age': dict(zip(
                ['34 (unused)', '35 (YEARS_LEFT = 0)', '36', '37', '38', '39', '40-41'],
                matrix(data, offset, 7, 5))),
            'rule': 'Skip ages through 34. At 35 skip active contracts. '
                    'Retire on draw < threshold. From 42 this path bypasses the draw and retires.'},
        'height_growth': {
            'file_offset': offset + 35,
            'height_bands_inches': [f'{h}-{h+1}' for h in range(74, 88, 2)],
            'thresholds_by_game_age': dict(zip(
                ['18 or below', '19', '20', '21', '22'], matrix(data, offset + 35, 5, 7))),
            'rule': 'Add one inch on draw < threshold for eligible heights only.'},
        'note': 'Game age uses elapsed days divided by 365, rounded down. '
                'Draws range from 0 to 99. The constructor replaces the trailing placeholders.'}


def _work_ethic(data, offset):
    # 0x547271 selects a five-byte row by DESTINY // 3.
    # Count draws within the row only. Native code can continue past it.
    rows = []
    for group, row in enumerate(matrix(data, offset, 3, 5)):
        counts = [0] * 5
        for draw in range(100):
            for index, threshold in enumerate(row):
                if draw <= threshold:
                    counts[index] += 1
                    break
        rows.append({'destiny': list(range(group * 3, group * 3 + 3)),
                     'file_offset': offset + group * 5,
                     'thresholds': row,
                     'draw_counts_for_WORKETHC_0_to_4': counts,
                     'draws_past_row': 100 - sum(counts)})
    return {'rookie_WORKETHC_by_DESTINY': rows,
            'note': 'The game scans until draw <= threshold. Counts cover draws 0 through 99. '
                    'The game can scan past a row. Studio stops there. '
                    'The constructor replaces the trailing placeholder bytes.'}


def decode_offseason(path, game='06'):
    """Decode PC offseason tables using the selected game layout."""
    layouts = {'05': (2213, 20), '06': (2232, 21), '07': (2306, 22), '08': (2306, 22)}
    if game not in layouts:
        raise ValueError('Unknown offseason game.')
    size, count = layouts[game]
    data = path.read_bytes()
    if len(data) != size:
        raise ValueError(f'Live {game} offseasn.bin must contain {size} bytes.')
    attr = 112 + count * 68
    stride = 13 + count
    initial = attr + 5 * stride
    age = initial + 6
    tail = age + 20 * 24
    placeholder = size - count
    ratings = []
    for i in range(count):
        raw = data[0x70 + i * 68:0x70 + (i + 1) * 68]
        ratings.append({'position_max_min': matrix(raw, 0, 5, 2),
                        'initial_ranges': matrix(raw, 10, 5, 3),
                        'envelope_modifiers_signed': list(struct.unpack_from('<25b', raw, 25)),
                        'envelope_ranges': matrix(raw, 50, 9, 2)})
    attributes = {}
    for i, position in enumerate(POSITIONS):
        raw = data[attr + i * stride:attr + (i + 1) * stride]
        attributes[position] = {'height_max_min': list(raw[:2]), 'weight_max_min': list(raw[2:4]),
                                'height_percentages': list(raw[4:7]),
                                'weight_percentages': matrix(raw, 7, 3, 2),
                                'value_modifiers': list(raw[13:])}
    ages = []
    for i in range(20):
        raw = data[age + i * 24:age + (i + 1) * 24]
        ages.append({'initial_envelope_percentages': list(raw[:9]),
                     'envelope_modifier_percentages': matrix(raw, 9, 3, 5)})
    return {**identity(path, data), 'game': game,
            'consecutive_table': matrix(data, 0, 5, 5),
            'variance_table': matrix(data, 0x19, 5, 2),
            'zone_position_table': matrix(data, 0x23, 7, 5),
            'zone_pick_table': list(data[0x46:0x4d]),
            'skin_tone_table': matrix(data, 0x4d, 7, 5),
            'rating_profiles': ratings, 'position_attribute_profiles': attributes,
            'initial_age_percentages': list(data[initial:age]),
            'age_profiles': ages, 
            **(_offseason_05(data, tail) if game == '05' else _work_ethic(data, tail)),
            f'constructor_overwritten_file_tail_{placeholder:#x}': list(data[placeholder:])}


def annual_salary(decoded, player, *, interpolate=True):
    """Integer path at 0x64DEC0 -> 0x64DE30; salary units match input BIN."""
    position = int(player['POSITION'])
    if not 0 <= position < 5:
        raise ValueError('POSITION must be 0..4')
    age = clamp(int(player['AGE']),18,37)-18
    experience = clamp(int(player['YEARSEXP']),0,10)
    overall = clamp(int(player['OVERALLRTG']),0,99)
    percentage = decoded['rating_percentage_by_experience'][experience][overall//5]
    if interpolate and 0 < percentage < 95:
        percentage += overall % 5
    after_position = percentage * decoded['position_factors'][POSITIONS[position]] // 100
    age_factor = decoded['age_factor_by_experience'][experience][age]
    after_age = after_position * age_factor // 100
    limits = decoded['salary_limits_by_experience'][experience]
    salary = limits['minimum'] + (limits['maximum']-limits['minimum'])*after_age//100
    return {'age_index':age,'experience_index':experience,'overall':overall,
            'rating_percentage':percentage,'after_position_factor':after_position,
            'age_factor':age_factor,'after_age_factor':after_age,
            'annual_salary_units':salary,
            'ISMINIMUM_from_rating_table':decoded['rating_percentage_by_experience'][experience][overall//5] == 0}


def term_weights(decoded, player):
    age = clamp(int(player['AGE']),18,37)-18
    overall = int(player['OVERALLRTG'])
    group = 0 if overall < 51 else 1 if overall < 76 else 2
    row = decoded['term_weights_by_age_and_rating_group'][age]
    return {'age_index':age,'rating_group':group,'weights':row[group*3:group*3+3],
            'selection_rule':('draw 0..99; while draw > weight subtract weight and advance; then floor(second_draw/50) + [1,3,5][bucket]'
                              if decoded.get('game','06')=='06' else
                               'Advance on draw > weight. Second draw selects 1 + draw//50, 3 + draw//33 or 6 + draw//50.'
                               if decoded['game'] == '05' else
                               'Advance on draw >= weight, subtracting each skipped weight. Second draw selects 1–2 or 3–4 years, last bucket always 5.')}



def _contract_base(decoded, player):
    game = decoded.get('game', '06')
    if game not in ('05', '06', '07', '08'):
        raise ValueError('Unsupported contract game.')
    # The 2005 generator passes the table byte directly to 0x63F3A0.
    return annual_salary(decoded, player, interpolate=game != '05')


def _bucket(game, weights, draw):
    for index, weight in enumerate(weights[:2]):
        if draw < weight or (game in ('05', '06') and draw == weight):
            return index
        draw -= weight
    # Every index >= 2 reaches the same final branch, even for 95-point rows.
    return 2


def _years(game, bucket, draw):
    if game == '05':
        return (1 + draw//50, 3 + draw//33, 6 + draw//50)[bucket]
    if bucket == 2 and game in ('07', '08'):
        return 5
    return 1 + 2*bucket + draw//50


def generated_expectation(decoded, player, draws):
    """Replay term draws (0..99 twice) and one 0..4 variation per year."""
    salary = _contract_base(decoded, player)
    base = salary['annual_salary_units']
    if salary['ISMINIMUM_from_rating_table']:
        return {'years':1, 'total_salary_units':base}
    source = iter(draws)
    def take(bound):
        n = next(source, None)
        if type(n) is not int or not 0 <= n < bound:
            raise ValueError(f'Expected a contract draw from 0 to {bound-1}.')
        return n
    game = decoded.get('game', '06')
    bucket = _bucket(game, term_weights(decoded,player)['weights'], take(100))
    years = _years(game, bucket, take(100))
    total = sum(base * (95 + take(5)) // 100 for _ in range(years))
    return {'years':years, 'total_salary_units':total}


def expectation_ranges(decoded, player):
    """Count the 10,000 equally weighted term draw pairs, excluding offer acceptance."""
    from collections import Counter
    salary = _contract_base(decoded, player)
    base = salary['annual_salary_units']
    if salary['ISMINIMUM_from_rating_table']:
        return {1: (10000, base, base)}
    game = decoded.get('game', '06')
    weights = term_weights(decoded,player)['weights']
    buckets = Counter(_bucket(game, weights, n) for n in range(100))
    counts = Counter()
    for bucket, frequency in buckets.items():
        for n in range(100):
            counts[_years(game, bucket, n)] += frequency
    return {years: (count, years*(base*95//100), years*(base*99//100))
            for years, count in sorted(counts.items())}


def tuning_folder(folder, game):
    folder = Path(folder)
    if game in ('07', '08') and (folder / 'tuning').is_dir():
        return folder / 'tuning'
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bin_directory',type=Path)
    parser.add_argument('--player',type=Path,help='JSON object containing POSITION, AGE, YEARSEXP, OVERALLRTG, plus profile rating fields')
    parser.add_argument('--game',choices=('05','06','07','08'),default='06')
    args = parser.parse_args()
    folder = tuning_folder(args.bin_directory, args.game)
    output = {'format': f'Live{args.game} tuning research v0.1'}
    for key, name, decoder in [('cash', 'cashdata.bin', decode_cash),
                               ('offseason', 'offseasn.bin', decode_offseason),
                               ('trade', 'tradeval.bin', decode_trade)]:
        path = folder / name
        if path.is_file() and (key != 'trade' or args.game != '05'):
            output[key] = decoder(path, args.game)
    if len(output) == 1:
        parser.error('No supported tuning files found.')
    if args.player:
        player = json.loads(args.player.read_text(encoding='utf-8'))
        results = output['player_diagnostics'] = {}
        if 'trade' in output:
            results['trade'] = trade_value(output['trade'], player)
        if 'cash' in output:
            results['salary'] = annual_salary(output['cash'], player)
            results['contract_term'] = term_weights(output['cash'], player)
            results['expectation_by_years'] = {
                years: dict(draw_pairs=count, minimum_total=low, maximum_total=high)
                for years,(count,low,high) in expectation_ranges(output['cash'],player).items()}
            if 'contract_draws' in player:
                results['generated_expectation'] = generated_expectation(output['cash'], player, player['contract_draws'])
    print(json.dumps(output,indent=2))

if __name__ == '__main__':
    main()
