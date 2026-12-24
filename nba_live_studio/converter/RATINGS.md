# Ratings conversion

## Current production path: NBA 2K14

The converter uses NBA 2K14's individual skill ratings to create NBA Live
2005/06 ratings. It then uses the default NBA 2K14 roster's visible-overall
philosophy to determine whether the converted Live profile is being valued too
high or too low.

The converter adjusts the underlying Live ratings only.

`OVERALLRTG` is still calculated by the original NBA Live 2005/06 overall
formula. The converter does not write a 2K overall directly into the DBF.

The profile adjustment is player-specific and position-aware; it is not a
fixed position multiplier.

## NBA 2K13

NBA 2K13 support is intentionally parked for now. 2K13 uses a different source
rating schema and custom rosters can use substantially different authoring
scales. It should use its own model rather than the 2K14 model when development
resumes.

## Production status

NBA 2K14 is the preferred/current rating source for roster conversion.


## Native NBA Live 06 derived fields

NBA Live 06 now uses the game's own Create Player derivation rules after the
primary Live ratings have been generated:

- `DSHOOTRANG` from `THREEPTBAS`
- `THREEPTATT` from `THREEPTBAS`
- `THREEPTSTY` from `THREEPTBAS` + `HEIGHT`
- `DUNKPACK` from `DNKABILITY` + `HEIGHT` + `WEIGHT`
- `SCOREAREA` from `HEIGHT` + `DRIBBLE` + `THREEPTBAS` + `INSIDESC`

These fields are derived from NBA Live 06's own functions rather than mapped
independently from NBA 2K14.

NBA Live 2005 behavior is intentionally unchanged until equivalent 2005
functions are verified.


## Native NBA Live 06 Freestyle Superstar

For NBA Live 06, `SUPERSTAR` and `VALIDSSTAR` are now generated from the
converted Live ratings using the game's native Freestyle Superstar rules.

The eight categories are:

- Highflyer (`0x04`)
- Playmaker (`0x01`)
- Power (`0x20`)
- Outside Scorer (`0x02`)
- Inside Scorer (`0x40`)
- 3PT Shooter (`0x08`)
- Outside Stopper (`0x10`)
- Inside Stopper (`0x80`)

Each category uses three minimum Live ratings plus a position multiplier.
The converter evaluates categories 0–5 as offensive FSS types and 6–7 as
defensive FSS types, writes every qualifying bit to `VALIDSSTAR`, and selects
the highest-scoring offensive and defensive categories for `SUPERSTAR`.

Native FSS dunk-package overrides are also preserved:

- Highflyer -> `DUNKPACK 19`
- Power -> `DUNKPACK 18`
- Outside Scorer -> `DUNKPACK 20`
- Inside Scorer -> `DUNKPACK 21`

`ISORIGSS` remains `False` for converted players because it is a separate
EA-authored/original-roster flag whose semantics are not yet fully verified.
