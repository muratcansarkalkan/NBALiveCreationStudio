from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import shutil
import struct
from typing import Any, Iterable, Iterator


@dataclass(frozen=True)
class DBFField:
    name: str
    type: str
    length: int
    decimals: int
    offset: int


class DBFTable:
    """Small dBASE III reader/editor used by the converter and review UI.

    It intentionally supports only the field types used by NBA Live roster DBFs:
    character, numeric, logical and date.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data = bytearray(self.path.read_bytes())
        self._backup_done = False
        self._parse_header()

    def _parse_header(self) -> None:
        if len(self.data) < 32:
            raise ValueError(f"{self.path}: not a valid DBF")
        self.record_count = struct.unpack_from("<I", self.data, 4)[0]
        self.header_length = struct.unpack_from("<H", self.data, 8)[0]
        self.record_length = struct.unpack_from("<H", self.data, 10)[0]

        fields: list[DBFField] = []
        pos = 32
        field_offset = 1  # record deletion marker
        while pos + 32 <= self.header_length and self.data[pos] != 0x0D:
            desc = self.data[pos:pos + 32]
            name = bytes(desc[0:11]).split(b"\0", 1)[0].decode("ascii", errors="replace").strip().upper()
            if not name:
                break
            ftype = chr(desc[11])
            length = int(desc[16])
            decimals = int(desc[17])
            fields.append(DBFField(name, ftype, length, decimals, field_offset))
            field_offset += length
            pos += 32

        if field_offset != self.record_length:
            raise ValueError(
                f"{self.path.name}: DBF field widths total {field_offset}, record length is {self.record_length}"
            )
        self.fields = fields
        self.field_map = {f.name: f for f in fields}

    @property
    def field_names(self) -> list[str]:
        return [f.name for f in self.fields]

    def _record_start(self, index: int) -> int:
        if index < 0 or index >= self.record_count:
            raise IndexError(index)
        return self.header_length + index * self.record_length

    def deleted(self, index: int) -> bool:
        return self.data[self._record_start(index)] == 0x2A

    def value(self, index: int, field_name: str) -> Any:
        field = self.field_map[field_name.upper()]
        start = self._record_start(index) + field.offset
        raw = bytes(self.data[start:start + field.length])
        if field.type == "C":
            return raw.decode("cp1252", errors="replace").rstrip(" \0")
        if field.type in ("N", "F"):
            txt = raw.decode("ascii", errors="ignore").strip()
            if not txt:
                return None
            try:
                return float(txt) if field.decimals else int(txt)
            except ValueError:
                return txt
        if field.type == "L":
            c = raw[:1].upper()
            if c in (b"T", b"Y"):
                return True
            if c in (b"F", b"N"):
                return False
            return None
        if field.type == "D":
            return raw.decode("ascii", errors="ignore").strip()
        return raw

    def record(self, index: int) -> dict[str, Any]:
        return {name: self.value(index, name) for name in self.field_names}

    def records(self) -> Iterator[dict[str, Any]]:
        for i in range(self.record_count):
            if not self.deleted(i):
                yield self.record(i)

    def find_record(self, field_name: str, value: Any) -> int | None:
        field_name = field_name.upper()
        if field_name not in self.field_map:
            return None
        for i in range(self.record_count):
            if self.deleted(i):
                continue
            current = self.value(i, field_name)
            if current == value:
                return i
            try:
                if current is not None and float(current) == float(value):
                    return i
            except (TypeError, ValueError):
                pass
            if str(current).strip() == str(value).strip():
                return i
        return None

    @staticmethod
    def _encode_field(field: DBFField, value: Any) -> bytes:
        if field.type == "C":
            if value is None:
                value = ""
            encoded = str(value).encode("cp1252", errors="replace")
            if len(encoded) > field.length:
                encoded = encoded[:field.length]
            return encoded.ljust(field.length, b" ")
        if field.type in ("N", "F"):
            if value is None or str(value).strip() == "":
                return b" " * field.length
            if field.decimals:
                text = f"{float(value):.{field.decimals}f}"
            else:
                # numpy ints/floats and bools all normalize through float -> int.
                text = str(int(float(value)))
            if len(text) > field.length:
                raise ValueError(f"{field.name}: {text!r} exceeds DBF width {field.length}")
            return text.rjust(field.length).encode("ascii")
        if field.type == "L":
            if value is None:
                c = b"?"
            else:
                c = b"T" if bool(value) else b"F"
            return c.ljust(field.length, b" ")
        if field.type == "D":
            if value is None:
                return b" " * field.length
            if hasattr(value, "strftime"):
                text = value.strftime("%Y%m%d")
            else:
                text = str(value).replace("-", "")
            if text and (len(text) != 8 or not text.isdigit()):
                raise ValueError(f"{field.name}: date must be YYYYMMDD, got {value!r}")
            return text.encode("ascii").ljust(field.length, b" ")
        raise ValueError(f"Unsupported DBF field type {field.type!r} ({field.name})")

    def set_value(self, index: int, field_name: str, value: Any) -> None:
        field = self.field_map[field_name.upper()]
        payload = self._encode_field(field, value)
        start = self._record_start(index) + field.offset
        self.data[start:start + field.length] = payload

    def ensure_backup(self) -> Path:
        backup = self.path.with_suffix(self.path.suffix + ".bak")
        if not self._backup_done and not backup.exists():
            shutil.copy2(self.path, backup)
        self._backup_done = True
        return backup

    def save(self, backup: bool = True) -> None:
        if backup:
            self.ensure_backup()
        self.path.write_bytes(self.data)


def clone_with_records(template_path: str | Path, output_path: str | Path, records: Iterable[Iterable[Any]]) -> None:
    """Create a new DBF using template schema/header and the supplied field values."""
    template_path = Path(template_path)
    output_path = Path(output_path)
    template = DBFTable(template_path)
    rows = list(records)

    header = bytearray(template.data[:template.header_length])
    today = date.today()
    header[1] = today.year - 1900
    header[2] = today.month
    header[3] = today.day
    struct.pack_into("<I", header, 4, len(rows))

    body = bytearray()
    fields = template.fields
    for row_number, row in enumerate(rows):
        values = list(row)
        if len(values) != len(fields):
            raise ValueError(
                f"{output_path.name} row {row_number}: expected {len(fields)} values, got {len(values)}"
            )
        encoded = bytearray(b" ")  # dBASE deletion marker
        for field, value in zip(fields, values):
            encoded.extend(DBFTable._encode_field(field, value))
        if len(encoded) != template.record_length:
            raise AssertionError((len(encoded), template.record_length))
        body.extend(encoded)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(header + body + b"\x1A")
