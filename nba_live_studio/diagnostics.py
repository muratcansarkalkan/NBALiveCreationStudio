# SPDX-License-Identifier: GPL-3.0-only
"""Human-readable diagnostics. Unset expectations are normal for fresh players."""
from . import tuning


def resign_range(overall,annual,preferred,total):
    if not 0<=overall<=99:raise ValueError('Overall rating must be between 0 and 99.')
    if annual<0 or total<0:raise ValueError('Annual and total salary must not be negative.')
    if preferred==0:return None
    if not 1<=preferred<=6:raise ValueError('Preferred contract length must be between 1 and 6 years.')
    low=108 if overall>90 else 105 if overall>80 else 102 if overall>70 else 88 if overall<40 else 99
    return max(total,annual*low//100*preferred),max(total,annual*(low+2)//100*preferred)


def resign_outcomes(overall, annual, preferred, total, experience, cash):
    """07/08 CASHRESIGN values in native draw order (0, 1, 2)."""
    if not 0 <= overall <= 99:
        raise ValueError('Overall rating must be between 0 and 99.')
    if min(annual, total) < 0 or max(annual, total) > 2147483647 // 125:
        raise ValueError('Salary outside the supported calculation range.')
    if preferred == 0:
        return None
    if not 1 <= preferred <= 5:
        raise ValueError('Expected a generated term of 1 to 5 years.')
    limits = cash['salary_limits_by_experience'][max(0, min(10, experience))]
    if overall > 90:
        base, ceiling = 108, 125
    elif overall > 80:
        base, ceiling = 105, 120
    elif overall > 70:
        base, ceiling = 102, 115
    elif overall >= 40:
        base, ceiling = 99, 108
    else:
        base, ceiling = 90, 100
    average = total // preferred
    upper = average * ceiling // 100
    values = []
    for draw in range(3):
        percent = base - draw if overall < 40 else base + draw
        amount = min(upper, max(average, annual * percent // 100))
        if amount < limits['minimum']:
            amount = limits['minimum']
        elif amount > limits['maximum']:
            amount = min(amount, annual * 105 // 100)
        values.append(amount * preferred)
    return tuple(values)


def negotiation_targets_05(overall, minimum):
    if not 0 <= overall <= 99:
        raise ValueError('Overall rating must be between 0 and 99.')
    if minimum:
        return (100,)
    base = 85 if overall < 51 else 90 if overall < 76 else 95
    return tuple(range(base, base + 5))


def _later_resign_lines(p, row, number, cash):
    lines = ['RE-SIGN EXPECTATION (read only)',
             f'Stored CASHRESIGN: {p.value(row, "CASHRESIGN") or "not set"}']
    try:
        years = number('PREF_LEN')
        if not years:
            return lines + ['No contract expectation is set (preferred length is 0).']
        if cash is None:
            return lines + ['Load cashdata.bin to calculate re-sign amounts.']
        rating, total, experience = map(number, ('OVERALLRTG', 'CASH_TOTAL', 'YEARSEXP'))
        lines.append(f'{years} yr totals in game salary units for draws 0, 1 and 2')
        for field in ('CASHYR_EXP', 'CASH_YEAR'):
            try:
                values = resign_outcomes(rating, number(field), years, total, experience, cash)
                lines.append(f'Using {field}: ' + ', '.join(f'{v:,}' for v in values))
            except ValueError as e:
                lines.append(f'Using {field}: {e}')
    except ValueError as e:
        lines.append(f'Cannot calculate re-sign expectation: {e}')
    return lines


def describe(roster,row,trade,cash,valuation,draws=None):
    if row is None:return 'Select a player.'
    p=roster.tables['players.dbf'];out=[]
    def number(field):
        value=p.value(row,field)
        if not value:raise ValueError(f'{field} has not been set.')
        try:return int(value)
        except ValueError:raise ValueError(f'{field} is not a valid whole number.') from None
    player={}
    for field in p.fields:
        if field.type in ('N','F'):
            try:player[field.name]=int(p.value(row,field.name))
            except ValueError:pass
    if roster.game == '05':
        from .trade05 import describe_trade
        out, details = describe_trade(roster, row)
        out.append('')
        if cash is None:
            out.append('Load cashdata.bin for salary estimates or load the game folder to inspect offseason tables.')
    elif trade is not None:
        out+=['TRADE VALUES',f'Source: {trade["filename"]}',f'SHA-256: {trade["sha256"]}']
        try:
            result=tuning.trade_value(trade,player)
            for side,field in [('offense','OFFVALUE'),('defense','DEFVALUE')]:
                values=result[side];out.append(f'{side.title()}: stored {p.value(row,field) or "not set"}; calculated tier {values["tier"]}; rating sum {values["sum"]}')
                out.extend(f'  {c["field"]}: {c["value"]}' for c in values['contributions'])
        except (ValueError,KeyError,IndexError) as e:out.append(f'Cannot calculate trade values: {str(e)}')
        out.append('')
    if cash is not None:
        out+=['SALARY BASELINE',f'Source: {cash["filename"]}',f'SHA-256: {cash["sha256"]}',f'Valuation date: {valuation.isoformat()}']
        if 'initial_salary_cap' in cash:
            out += [f"Starting salary cap: {cash['initial_salary_cap']:,} game salary units",
                    f"Increase per cap update: {cash['salary_cap_increment']:,} game salary units"]
        if 'mid_level_first_year_salary' in cash:
            base = cash['mid_level_first_year_salary']
            rate = cash['mid_level_raise_percent']
            out += [f"Mid-level exception first year: {base:,} game salary units",
                    f"Fixed annual raise: {rate}% of first year ({base * rate // 100:,} units)"]
        try:
            from datetime import datetime
            born=datetime.strptime(p.value(row,'BIRTHDATE'),'%Y%m%d').date()
            if valuation<born:raise ValueError('Valuation date precedes the birth date.')
            player['AGE']=valuation.year-born.year-((valuation.month,valuation.day)<(born.month,born.day))
            result=tuning.annual_salary(cash,player);weights=tuning.term_weights(cash,player)['weights']
            labels = [str(b[0]) if len(b)==1 else f'{b[0]}–{b[-1]}' for b in tuning.term_lengths(roster.game)]
            terms = ', '.join(f'{label} years = {weight}' for label,weight in zip(labels,weights))
            if roster.game == '05':
                terms += ' (middle bucket reaches 6 only on draw 99)'
            out += [f'Annual baseline: {result["annual_salary_units"]:,} game salary units',f'Age: {player["AGE"]} (calculation age {result["age_index"]+18}); experience index: {result["experience_index"]}',f'Rating percentage: {result["rating_percentage"]}; after position factor: {result["after_position_factor"]}; age factor: {result["age_factor"]}',f'Minimum classification: {"Yes" if result["ISMINIMUM_from_rating_table"] else "No"}',f'Term weights: {terms}']
            out.extend(['', 'CONTRACT EXPECTATION (read only)'])
            if result['ISMINIMUM_from_rating_table']:
                out.append('One year at the minimum salary. No draws are used.')
            else:
                if roster.game=='05':
                    base=tuning.annual_salary(cash,player,interpolate=False)['annual_salary_units']
                    out.append(f'2005 contract base: {base:,} before annual variation (whole rating bucket).')
                out.append('Each year contributes 95 to 99 percent of the contract base, rounded down.')
            if draws is not None:
                sample=tuning.generated_expectation(cash,player,draws)
                years=sample['years']
                out.append(f"Sample: {years} yr, {sample['total_salary_units']:,} total salary units")
                if roster.game in ('07', '08'):
                    total = sample['total_salary_units']
                    amounts = resign_outcomes(number('OVERALLRTG'), total // years, years,
                                              total, number('YEARSEXP'), cash)
                    out.append('Sample CASHRESIGN using generated CASHYR_EXP (draws 0, 1, 2): ' +
                               ', '.join(f'{v:,}' for v in amounts))
                if not result['ISMINIMUM_from_rating_table']:
                    out.append('Draws used: '+', '.join(map(str,draws[:2+years])))
            out.append('Term / share of draw pairs / total salary units')
            for years,(count,low,high) in tuning.expectation_ranges(cash,player).items():
                amounts=f'{low:,}' if low==high else f'{low:,} to {high:,}'
                out.append(f'  {years} yr   {count/100:.2f}%   {amounts}')
            out.extend(['','Salary limits by experience (minimum / maximum):'])
            out.extend(f'  {i}{"+" if i==10 else ""}: {r["minimum"]:,} / {r["maximum"]:,}' for i,r in enumerate(cash['salary_limits_by_experience']))
        except (ValueError,KeyError,IndexError) as e:out.append(f'Cannot calculate salary baseline: {str(e)}')
        out.append('')
    if roster.game == '05':
        out.extend(['', 'NEGOTIATION TARGET (read only)',
                    'NBA Live 2005 has no CASHRESIGN field.',
                    f'Stored MIN_TARGET: {p.value(row, "MIN_TARGET") or "not set"}'])
        flag = p.value(row, 'ISMINIMUM')
        try:
            for minimum in (False, True):
                if flag and flag != str(minimum):
                    continue
                targets = negotiation_targets_05(number('OVERALLRTG'), minimum)
                out.append(f'MIN_TARGET if ISMINIMUM is {minimum}: ' +
                           ', '.join(f'{v}%' for v in targets))
        except ValueError as e:
            out.append(str(e))
        return '\n'.join(out + [''] + details)
    if roster.game in ('07', '08'):
        out.extend(_later_resign_lines(p, row, number, cash))
        return '\n'.join(out)
    out+=['RE-SIGN EXPECTATION']
    try:
        text=p.value(row,'PREF_LEN')
        if not text:out.append('No preferred contract length is set for this player.')
        else:
            preferred=number('PREF_LEN')
            if preferred==0:out.append('No contract expectation is set for this player (preferred length is 0).')
            else:
                result=resign_range(number('OVERALLRTG'),number('CASH_YEAR'),preferred,number('CASH_TOTAL'))
                out.extend([f'Stored CASHRESIGN: {p.value(row,"CASHRESIGN") or "not set"}',f'Generated range: {result[0]:,}–{result[1]:,} game salary units'])
    except ValueError as e:out.append(f'Cannot calculate re-sign expectation: {e}')
    if trade is None and cash is None:out+=['','Load tradeval.bin and/or cashdata.bin to inspect trade tiers and salary limits.']
    return '\n'.join(out)
