# SPDX-License-Identifier: GPL-3.0-only
"""Narrow Live 06 offseason repair. No roster changes."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

OFFSET = 2196
ORIGINAL = bytes([12,15,20,25,28, 20,20,20,20,20, 30,25,20,20,5])
# Verified cumulative thresholds from both PC 07 and 08 tables at 2269.
FIXED = bytes([12,27,47,72,100, 20,40,60,80,100, 30,55,75,95,100])
REGION = slice(OFFSET, OFFSET + len(FIXED))


def preview(path):
    path = Path(path)
    if path.name.lower() != 'offseasn.bin' or path.is_symlink() or not path.is_file():
        raise ValueError('Select a regular Live 06 offseasn.bin file.')
    data = path.read_bytes()
    if len(data) != 2232:
        raise ValueError('Expected a 2,232-byte Live 06 offseasn.bin.')
    if data[REGION] == FIXED:
        return None
    if data[REGION] != ORIGINAL:
        raise ValueError('Unrecognized WORKETHC values. Custom or partially changed rows were left intact.')
    return data


def _verified_copy(path, data, suffix):
    with NamedTemporaryFile(dir=path.parent, prefix=path.name + '.', suffix=suffix,
                            delete=False) as stream:
        copy = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except OSError:
            stream.close()
            copy.unlink(missing_ok=True)
            raise
    if copy.read_bytes() != data:
        copy.unlink(missing_ok=True)
        raise OSError(f'File verification failed for {copy}')
    return copy


def apply_repair(path, reviewed):
    path = Path(path)
    if reviewed is None or preview(path) != reviewed:
        raise ValueError('File changed since preview. Reopen the repair to review it again.')
    backup = _verified_copy(path, reviewed, '.bak')
    updated = reviewed[:REGION.start] + FIXED + reviewed[REGION.stop:]
    try:
        staged = _verified_copy(path, updated, '.tmp')
        try:
            if preview(path) != reviewed or backup.read_bytes() != reviewed:
                raise OSError('Source or backup changed during repair.')
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)
        if path.read_bytes() != updated:
            raise OSError('Installed file failed verification. Restore the backup before playing.')
    except (OSError, ValueError) as exc:
        raise OSError(f'{exc}\nBackup location: {backup}') from exc
    return backup
