"""Verify a mastered TyraX ISO9660 DVD and its copied runtime payloads."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

SECTOR = 2048
DVD_MIN_SECTORS = 452_850
DVD_PATH_TABLE_LBA = 257


def _record(raw: bytes) -> tuple[bytes, int, int, bool]:
    if len(raw) < 34 or raw[0] < 34:
        raise ValueError("Invalid ISO9660 directory record")
    ident = raw[33 : 33 + raw[32]]
    return (
        ident,
        struct.unpack_from("<I", raw, 2)[0],
        struct.unpack_from("<I", raw, 10)[0],
        bool(raw[25] & 2),
    )


def _directory_records(data: bytes):
    offset = 0
    while offset < len(data):
        length = data[offset]
        if length == 0:
            offset = ((offset // SECTOR) + 1) * SECTOR
            continue
        if offset + length > len(data):
            raise ValueError("Truncated ISO9660 directory record")
        yield offset, length, _record(data[offset : offset + length])
        offset += length


def _read_pvd(stream) -> bytearray:
    stream.seek(16 * SECTOR)
    descriptor = bytearray(stream.read(SECTOR))
    if descriptor[:7] != b"\x01CD001\x01":
        raise ValueError("Missing ISO9660 primary volume descriptor")
    return descriptor


def _both(descriptor: bytes, offset: int) -> int:
    little = struct.unpack_from("<I", descriptor, offset)[0]
    big = struct.unpack_from(">I", descriptor, offset + 4)[0]
    if little != big:
        raise ValueError(f"Mismatched ISO9660 both-endian field at {offset}")
    return little


def _scan_tree(stream, descriptor: bytes) -> tuple[dict[str, tuple[int, int]], dict[str, tuple[int, int]]]:
    root_lba = struct.unpack_from("<I", descriptor, 158)[0]
    root_size = struct.unpack_from("<I", descriptor, 166)[0]
    pending = [("", root_lba, root_size)]
    files: dict[str, tuple[int, int]] = {}
    directories: dict[str, tuple[int, int]] = {}
    while pending:
        prefix, lba, size = pending.pop()
        stream.seek(lba * SECTOR)
        data = stream.read(size)
        if len(data) != size:
            raise ValueError(f"Truncated ISO9660 directory at LBA {lba}")
        directories[prefix] = (lba, size)
        for _, _, (ident, child_lba, child_size, is_dir) in _directory_records(data):
            if ident in (b"\x00", b"\x01"):
                continue
            name = ident.decode("ascii").split(";", 1)[0].upper()
            path = f"{prefix}/{name}" if prefix else name
            if is_dir:
                pending.append((path, child_lba, child_size))
            else:
                files[path] = (child_lba, child_size)
    return files, directories


def _path_table(stream, descriptor: bytes) -> tuple[int, bytes, list[tuple[str, int, int]]]:
    lba = struct.unpack_from("<I", descriptor, 140)[0]
    size = _both(descriptor, 132)
    if not lba or not size:
        raise ValueError("PVD has no type-L path table")
    length = ((size + SECTOR - 1) // SECTOR) * SECTOR
    stream.seek(lba * SECTOR)
    table = stream.read(length)
    if len(table) != length:
        raise ValueError("Truncated ISO9660 type-L path table")
    entries: list[tuple[str, int, int]] = []
    offset = 0
    while offset < size:
        name_length = table[offset]
        if name_length == 0:
            break
        if offset + 8 + name_length > size:
            raise ValueError("Truncated ISO9660 path-table entry")
        extent = struct.unpack_from("<I", table, offset + 2)[0]
        parent = struct.unpack_from("<H", table, offset + 6)[0]
        ident = table[offset + 8 : offset + 8 + name_length]
        name = "" if ident == b"\x00" else ident.decode("ascii").upper()
        entries.append((name, extent, parent))
        offset += 8 + name_length + (name_length & 1)
    if not entries:
        raise ValueError("Empty ISO9660 type-L path table")
    return lba, table, entries


def _udf_bridge_markers(stream) -> list[str]:
    markers = []
    for lba in range(18, 64):
        stream.seek(lba * SECTOR)
        descriptor = stream.read(SECTOR)
        if len(descriptor) == SECTOR and descriptor[0] == 0:
            marker = descriptor[1:6]
            if marker in (b"BEA01", b"NSR02", b"TEA01"):
                markers.append(marker.decode("ascii"))
    return markers


def digest(stream, n: int) -> str:
    result = hashlib.sha256()
    while n:
        part = stream.read(min(1024 * 1024, n))
        if not part:
            raise EOFError("Truncated data extent")
        result.update(part)
        n -= len(part)
    return result.hexdigest()


def _read_extent(stream, lba: int, size: int) -> bytes:
    stream.seek(lba * SECTOR)
    value = stream.read(size)
    if len(value) != size:
        raise EOFError("Truncated data extent")
    return value


def _aliases(map_data: bytes) -> dict[str, str]:
    result = {}
    for line in map_data.decode("ascii").splitlines():
        if not line or line.startswith("#"):
            continue
        for separator in ("\t", "=", "|", " "):
            if separator not in line:
                continue
            source, target = line.split(separator, 1)
            result[source.strip().replace("\\", "/").lower()] = (
                target.strip().replace("\\", "/").strip("/").upper().split(";", 1)[0]
            )
            break
    return result


def verify(
    iso: Path,
    folder: Path,
    elf: Path | None = None,
    source_iso: Path | None = None,
) -> dict:
    with iso.open("rb") as stream:
        physical_sectors, remainder = divmod(iso.stat().st_size, SECTOR)
        if remainder:
            raise ValueError("Unaligned ISO image")
        if physical_sectors < DVD_MIN_SECTORS:
            raise ValueError("Master the final DVD-sized volume before verifying it")
        descriptor = _read_pvd(stream)
        volume_sectors = _both(descriptor, 80)
        if not 0 < volume_sectors <= physical_sectors:
            raise ValueError("Invalid ISO9660 volume-space size")
        path_lba, table, path_entries = _path_table(stream, descriptor)
        if path_lba != DVD_PATH_TABLE_LBA:
            raise ValueError(f"PS2 DVD type-L path table must be at LBA {DVD_PATH_TABLE_LBA}")
        stream.seek(DVD_PATH_TABLE_LBA * SECTOR)
        if stream.read(len(table)) != table:
            raise ValueError("DVD path table does not match the PVD type-L table")

        files, directories = _scan_tree(stream, descriptor)
        root_lba = struct.unpack_from("<I", descriptor, 158)[0]
        if path_entries[0][1] != root_lba or path_entries[0][2] != 1:
            raise ValueError("Path-table root does not match the PVD root directory")
        for offset, fmt in ((144, "<I"), (148, ">I"), (152, ">I")):
            lba, = struct.unpack_from(fmt, descriptor, offset)
            if lba:
                stream.seek(lba * SECTOR + 2)
                if struct.unpack(fmt, stream.read(4))[0] != root_lba:
                    raise ValueError(f"Alternate path-table root mismatch at LBA {lba}")
        for name, extent, parent in path_entries[1:]:
            if parent == 1 and directories.get(name, (None, None))[0] != extent:
                raise ValueError(f"Path-table directory extent mismatch: {name}")

        map_lba, map_size = files["TYRAFS.MAP"]
        aliases = _aliases(_read_extent(stream, map_lba, map_size))
        asset_report = {}
        for filename in ("pages.bin", "root.bin", "route.bin"):
            path = folder / filename
            relative = f"flight/{path.name.lower()}"
            name = aliases.get(relative, relative.upper())
            if name not in files:
                raise ValueError(f"Missing disc asset: {name}")
            lba, size = files[name]
            if size != path.stat().st_size:
                raise ValueError(f"Size mismatch for {path}: disc={size} host={path.stat().st_size}")
            stream.seek(lba * SECTOR)
            actual = digest(stream, size)
            with path.open("rb") as original:
                expected = digest(original, size)
            if actual != expected:
                raise ValueError(f"SHA-256 mismatch for {path}")
            asset_report[relative] = {
                "alias": name,
                "lba": lba,
                "bytes": size,
                "sectors": (size + SECTOR - 1) // SECTOR,
                "sha256": actual,
            }
        system_lba, system_size = files["SYSTEM.CNF"]
        system = _read_extent(stream, system_lba, system_size).decode("ascii")
        match = re.search(r"cdrom0:\\([^\r\n]+)", system, re.IGNORECASE)
        if not match:
            raise ValueError("SYSTEM.CNF has no cdrom0 boot path")
        boot_name = match.group(1).split(";", 1)[0].upper()
        if boot_name not in files:
            raise ValueError(f"Missing boot ELF: {boot_name}")
        boot_lba, boot_size = files[boot_name]
        stream.seek(boot_lba * SECTOR)
        boot_sha = digest(stream, boot_size)
        stream.seek(boot_lba * SECTOR)
        if stream.read(4) != b"\x7fELF":
            raise ValueError("Boot extent is not an ELF")
        boot_report = {"name": boot_name, "lba": boot_lba, "bytes": boot_size, "sha256": boot_sha}
        if elf:
            with elf.open("rb") as source:
                expected_size = elf.stat().st_size
                expected_sha = digest(source, expected_size)
            if expected_size != boot_size or expected_sha != boot_sha:
                raise ValueError(f"Boot ELF differs from {elf}")
            boot_report["host"] = str(elf)
        if source_iso:
            with source_iso.open("rb") as source:
                source_descriptor = _read_pvd(source)
                source_files, _ = _scan_tree(source, source_descriptor)
                if boot_name not in source_files:
                    raise ValueError(f"Source ISO has no boot ELF: {boot_name}")
                source_lba, source_size = source_files[boot_name]
                source.seek(source_lba * SECTOR)
                source_sha = digest(source, source_size)
            if source_size != boot_size or source_sha != boot_sha:
                raise ValueError(f"Boot ELF differs from {source_iso}")
            boot_report["source_iso"] = str(source_iso)

        markers = _udf_bridge_markers(stream)
        stream.seek(0)
        image_sha = digest(stream, physical_sectors * SECTOR)
        return {
            "disc": {
                "sha256": image_sha,
                "sectors": physical_sectors,
                "volume_sectors": volume_sectors,
                "udf_bridge": all(marker in markers for marker in ("BEA01", "NSR02", "TEA01")),
                "udf_markers": markers,
                "path_table_lba": path_lba,
                "root_lba": root_lba,
                "root_size": struct.unpack_from("<I", descriptor, 166)[0],
            },
            "boot": boot_report,
            "assets": asset_report,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("--elf", type=Path, help="Disc boot ELF to compare byte-for-byte")
    parser.add_argument("--source-iso", type=Path, help="Plain export to compare the relocated boot ELF")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(args.iso, args.assets, args.elf, args.source_iso), indent=2)
    print(result)
    if args.out:
        args.out.write_text(result + "\n", encoding="utf-8")
