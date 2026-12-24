# SPDX-License-Identifier: GPL-3.0-only
"""Byte-preserving DBF editing. No third-party DBF writer rewrites the schema."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import math
import os
import struct
import tempfile


@dataclass(frozen=True)
class Field:
    name: str
    type: str
    length: int
    decimals: int
    offset: int


class DbfError(ValueError):
    pass


class DbfTable:
    def __init__(self, data: bytes, path=None, encoding='latin-1'):
        self.path = Path(path) if path else None
        self.encoding = encoding
        self._baseline = bytes(data)
        self._data = bytearray(data)
        self._parse()

    @classmethod
    def load(cls, path, encoding='latin-1'):
        return cls(Path(path).read_bytes(), path, encoding)

    def _parse(self):
        b = self._data
        if len(b) < 32:
            raise DbfError('DBF header is truncated')
        self.count, self.header_len, self.record_len = struct.unpack_from('<IHH', b, 4)
        if self.header_len < 33 or self.record_len < 1 or len(b) < self.header_len:
            raise DbfError('Invalid DBF header')
        if self.header_len + self.count * self.record_len > len(b):
            raise DbfError('DBF record data is truncated')
        self.fields = []
        offset = 1
        at = 32
        while at + 32 <= self.header_len and b[at] != 13:
            descriptor = b[at:at+32]
            name = bytes(descriptor[:11]).split(b'\0', 1)[0].decode('ascii').strip()
            field = Field(name, chr(descriptor[11]), descriptor[16], descriptor[17], offset)
            if not name or not field.length:
                raise DbfError('Invalid DBF field descriptor')
            self.fields.append(field)
            offset += field.length
            at += 32
        if at >= self.header_len or b[at] != 13 or offset != self.record_len:
            raise DbfError('DBF schema does not match its record layout')
        self.by_name = {f.name.upper(): f for f in self.fields}
        if len(self.by_name) != len(self.fields):
            raise DbfError('Duplicate DBF field names')
        self.physical = [i for i in range(self.count) if b[self.header_len+i*self.record_len] != 42]

    def __len__(self):
        return len(self.physical)

    def has(self, name):
        return name.upper() in self.by_name

    def _position(self, row, field):
        if not 0 <= row < len(self):
            raise DbfError('Invalid row')
        return self.header_len + self.physical[row]*self.record_len + field.offset

    def raw(self, row, name):
        f = self.by_name[name.upper()]
        at = self._position(row, f)
        return bytes(self._data[at:at+f.length])

    def value(self, row, name):
        f = self.by_name.get(name.upper())
        if f is None or not 0 <= row < len(self):
            return ''
        text = self.raw(row, name).decode(self.encoding).replace('\0', '')
        if f.type == 'C':
            return text.rstrip(' ')
        if f.type == 'L':
            key = text.strip().upper()[:1]
            return 'True' if key in ('T', 'Y') else 'False' if key in ('F', 'N') else ''
        return text.strip()

    def integer(self, row, name, default=0):
        try:
            return int(self.value(row, name))
        except (TypeError, ValueError):
            return default

    def _encode(self, f, value):
        if f.type == 'L':
            yes = value if isinstance(value, bool) else str(value).strip().lower() in ('1', 't', 'true', 'y', 'yes')
            result = b'T' if yes else b'F'
        elif f.type in ('N', 'F'):
            if value is None or not str(value).strip():
                return b' ' * f.length
            try:
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError('non-finite number')
                if f.decimals:
                    text = format(Decimal.from_float(number).quantize(Decimal(1).scaleb(-f.decimals), rounding=ROUND_HALF_UP), f'.{f.decimals}f')
                else:
                    text = str(int(Decimal(str(number)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)))
                result = text.encode('ascii')
            except (ValueError, InvalidOperation, OverflowError) as exc:
                raise DbfError(f'{f.name}: invalid numeric value') from exc
        elif f.type in ('C', 'D'):
            try:
                result = ('' if value is None else str(value).lower() if isinstance(value,bool) else str(value)).encode(self.encoding)
            except UnicodeError as exc:
                raise DbfError(f'{f.name}: text cannot be encoded as {self.encoding}') from exc
        else:
            raise DbfError(f'{f.name}: unsupported field type {f.type}; raw bytes are preserved')
        if len(result) > f.length:
            raise DbfError(f'{f.name}: value exceeds {f.length} bytes')
        return result.rjust(f.length, b' ') if f.type in ('N', 'F') else result.ljust(f.length, b' ')

    def set(self, row, name, value):
        f = self.by_name.get(name.upper())
        if f is None:
            raise DbfError(f'Unknown field {name}')
        at = self._position(row, f)
        encoded = self._encode(f, value)
        self._data[at:at+f.length] = encoded

    def append(self, overrides, source=None):
        if source is None:
            record = bytearray(b' ' * self.record_len)
            for f in self.fields:
                if f.type not in ('N', 'F', 'L', 'C', 'D'):
                    raise DbfError(f'Cannot initialize unsupported field {f.name} ({f.type})')
                value = 0 if f.type in ('N', 'F') else False if f.type == 'L' else ''
                record[f.offset:f.offset+f.length] = self._encode(f, value)
        else:
            if not 0 <= source < len(self):
                raise DbfError('Invalid template row')
            at = self.header_len + self.physical[source]*self.record_len
            record = self._data[at:at+self.record_len].copy()
        record[0] = 32
        for name, value in overrides.items():
            f = self.by_name.get(name.upper())
            if f:
                record[f.offset:f.offset+f.length] = self._encode(f, value)
        at = self.header_len + self.count*self.record_len
        self._data[at:at] = record
        self.physical.append(self.count)
        self.count += 1
        struct.pack_into('<I', self._data, 4, self.count)
        return len(self)-1

    def record(self,row):
        if not 0<=row<len(self):raise DbfError('Invalid row')
        at=self.header_len+self.physical[row]*self.record_len
        return bytes(self._data[at:at+self.record_len])

    def append_record(self,record):
        if len(record)!=self.record_len or record[0]!=32:raise DbfError('Invalid active DBF record')
        at=self.header_len+self.count*self.record_len
        self._data[at:at]=record;self.physical.append(self.count);self.count+=1
        struct.pack_into('<I',self._data,4,self.count)
        return len(self)-1

    @property
    def dirty(self):
        return bytes(self._data) != self._baseline

    def bytes(self):
        return bytes(self._data)

    def revert(self):
        self._data = bytearray(self._baseline)
        self._parse()

    def snapshot(self):
        return self.bytes()

    def restore(self, data):
        self._data = bytearray(data)
        self._parse()

    def accept_saved(self, path):
        self.path = Path(path)
        self._baseline = self.bytes()

    def changes(self):
        result = []
        old = DbfTable(self._baseline, self.path, self.encoding)
        for row, physical in enumerate(self.physical):
            if physical >= old.count:
                result.append(f'{self.path.name if self.path else "DBF"}: appended physical record {physical}')
                continue
            for f in self.fields:
                at = self.header_len + physical*self.record_len + f.offset
                if self._data[at:at+f.length] != old._data[at:at+f.length]:
                    result.append(f'{self.path.name if self.path else "DBF"} row {row}: {f.name} → {self.value(row, f.name)}')
        return result

    def save(self, path=None):
        destination = Path(path) if path else self.path
        if destination is None:
            raise DbfError('Choose a save path')
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix='.studio-', dir=destination.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(self.bytes())
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, destination)
        finally:
            if os.path.exists(name):
                os.unlink(name)
        self.accept_saved(destination)
