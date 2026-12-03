"""Master the exported ISO9660 image as a PS2-readable DVD.

The PS2 DVD path-table reader starts at LBA 257 instead of using the PVD
pointer.  The canonical TyraX export has the boot ELF crossing that sector,
so this tool relocates the colliding extent, moves the root directory to the
end of the image, copies the type-L path table to LBA 257, and extends the
ISO9660 volume to a DVD-sized 900 MiB image.  It is deliberately portable:
it edits the ISO9660 sectors directly and does not require IMAPI or a host
filesystem bridge.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import struct

SECTOR = 2048
DVD_SECTORS = 460_800
DVD_MIN_SECTORS = 452_850
DVD_PATH_TABLE_LBA = 257


def both(value: int) -> bytes:
    return struct.pack("<I", value) + struct.pack(">I", value)


@dataclass
class Directory:
    prefix: str
    lba: int
    size: int
    data: bytearray
    parent: "Directory | None"
    is_root: bool = False


@dataclass
class FileRef:
    directory: Directory
    offset: int
    lba: int
    size: int


def record(raw: bytes) -> tuple[bytes, int, int, bool]:
    if len(raw) < 34 or raw[0] < 34:
        raise ValueError("Invalid ISO9660 directory record")
    ident = raw[33 : 33 + raw[32]]
    return (
        ident,
        struct.unpack_from("<I", raw, 2)[0],
        struct.unpack_from("<I", raw, 10)[0],
        bool(raw[25] & 2),
    )


def directory_records(data: bytes):
    offset = 0
    while offset < len(data):
        length = data[offset]
        if length == 0:
            offset = ((offset // SECTOR) + 1) * SECTOR
            continue
        if offset + length > len(data):
            raise ValueError("Truncated ISO9660 directory record")
        yield offset, length, record(data[offset : offset + length])
        offset += length


def read_pvd(stream) -> bytearray:
    stream.seek(16 * SECTOR)
    descriptor = bytearray(stream.read(SECTOR))
    if descriptor[:7] != b"\x01CD001\x01":
        raise ValueError("Expected an ISO9660 primary volume descriptor")
    return descriptor


def volume_sectors(descriptor: bytes) -> int:
    little = struct.unpack_from("<I", descriptor, 80)[0]
    big = struct.unpack_from(">I", descriptor, 84)[0]
    if little != big:
        raise ValueError("Mismatched ISO9660 volume-space fields")
    return little


def root_extent(descriptor: bytes) -> tuple[int, int]:
    return (
        struct.unpack_from("<I", descriptor, 158)[0],
        struct.unpack_from("<I", descriptor, 166)[0],
    )


def collect_tree(stream, descriptor: bytes) -> tuple[list[Directory], list[FileRef]]:
    root_lba, root_size = root_extent(descriptor)
    if root_size > SECTOR:
        raise ValueError("The canonical export root directory exceeds one sector")
    root = Directory("", root_lba, root_size, bytearray(), None, True)
    pending = [root]
    directories: list[Directory] = []
    files: list[FileRef] = []
    while pending:
        directory = pending.pop()
        stream.seek(directory.lba * SECTOR)
        directory.data = bytearray(stream.read(directory.size))
        if len(directory.data) != directory.size:
            raise ValueError(f"Truncated directory at LBA {directory.lba}")
        directories.append(directory)
        for offset, _, (ident, child_lba, child_size, is_dir) in directory_records(directory.data):
            if ident in (b"\x00", b"\x01"):
                continue
            name = ident.decode("ascii").split(";", 1)[0]
            if is_dir:
                prefix = f"{directory.prefix}/{name}" if directory.prefix else name
                pending.append(Directory(prefix, child_lba, child_size, bytearray(), directory))
            else:
                files.append(FileRef(directory, offset, child_lba, child_size))
    if not directories or not files:
        raise ValueError("The ISO9660 tree is empty")
    return directories, files


def sectors_for(size: int) -> int:
    return (size + SECTOR - 1) // SECTOR


def update_extent(data: bytearray, offset: int, lba: int, size: int) -> None:
    data[offset + 2 : offset + 18] = both(lba) + both(size)


def update_directory_links(directory: Directory, root_lba: int, root_size: int) -> None:
    for offset, _, (ident, _, _, is_dir) in directory_records(directory.data):
        if not is_dir or ident not in (b"\x00", b"\x01"):
            continue
        if ident == b"\x00":
            target_lba = root_lba if directory.is_root else directory.lba
            target_size = root_size if directory.is_root else directory.size
        else:
            parent = directory.parent
            if directory.is_root:
                target_lba, target_size = root_lba, root_size
            else:
                target_lba = root_lba if parent is not None and parent.is_root else (parent.lba if parent else directory.lba)
                target_size = root_size if parent is not None and parent.is_root else (parent.size if parent else directory.size)
        update_extent(directory.data, offset, target_lba, target_size)


def path_table(stream, descriptor: bytes) -> tuple[int, int, bytearray]:
    lba = struct.unpack_from("<I", descriptor, 140)[0]
    size = struct.unpack_from("<I", descriptor, 132)[0]
    if not lba or not size:
        raise ValueError("ISO9660 PVD has no type-L path table")
    length = sectors_for(size) * SECTOR
    stream.seek(lba * SECTOR)
    table = bytearray(stream.read(length))
    if len(table) != length:
        raise ValueError("Truncated ISO9660 path table")
    return lba, size, table


def update_alternate_roots(stream, descriptor, root):
    # ISO9660 also carries a big-endian path table and may carry backups.
    for offset, fmt in ((144, "<I"), (148, ">I"), (152, ">I")):
        lba, = struct.unpack_from(fmt, descriptor, offset)
        if lba:
            stream.seek(lba * SECTOR)
            if stream.read(2) != b"\x01\x00":
                raise ValueError(f"Invalid alternate path table at sector {lba}")
            stream.write(struct.pack(fmt, root))


def master(path: Path) -> dict[str, int]:
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    if path.stat().st_size % SECTOR:
        raise ValueError("Unaligned ISO image")

    with path.open("r+b") as stream:
        descriptor = read_pvd(stream)
        for lba in range(18, 64):
            stream.seek(lba * SECTOR)
            marker = stream.read(6)
            if marker[:1] == b"\x00" and marker[1:6] in (b"BEA01", b"NSR02", b"TEA01"):
                raise ValueError("Expected the plain ISO9660 export, not a UDF bridge")
        physical_sectors = path.stat().st_size // SECTOR
        if volume_sectors(descriptor) > physical_sectors:
            raise ValueError("ISO9660 volume is larger than the source image")
        pvd_path_lba, path_size, table = path_table(stream, descriptor)
        root_lba, root_size = root_extent(descriptor)
        if (
            pvd_path_lba == DVD_PATH_TABLE_LBA
            and root_size >= SECTOR * 2
            and volume_sectors(descriptor) >= DVD_MIN_SECTORS
        ):
            update_alternate_roots(stream, descriptor, root_lba)
            return {
                "sectors": physical_sectors,
                "path_table_source_lba": DVD_PATH_TABLE_LBA,
                "path_table_lba": DVD_PATH_TABLE_LBA,
                "path_table_bytes": path_size,
                "root_lba": root_lba,
            }

        directories, files = collect_tree(stream, descriptor)
        table_sectors = sectors_for(path_size)
        target_end = DVD_PATH_TABLE_LBA + table_sectors
        def intersects_table(start, length):
            return start < target_end and start + length > DVD_PATH_TABLE_LBA

        if intersects_table(pvd_path_lba, table_sectors):
            raise ValueError("The source path table already overlaps DVD LBA 257")
        for directory in directories:
            if intersects_table(directory.lba, sectors_for(directory.size)):
                raise ValueError(f"Directory at LBA {directory.lba} occupies DVD LBA 257")

        stream.seek(DVD_PATH_TABLE_LBA * SECTOR)
        occupied = stream.read(table_sectors * SECTOR)
        colliding_files = [
            item
            for item in files
            if intersects_table(item.lba, sectors_for(item.size))
        ]
        if any(occupied) and not colliding_files:
            raise ValueError("DVD path-table destination LBA 257 is occupied")

        append_lba = max(physical_sectors, target_end)
        for item in colliding_files:
            stream.seek(item.lba * SECTOR)
            payload = stream.read(item.size)
            if len(payload) != item.size or not payload.startswith(b"\x7fELF"):
                raise ValueError("The extent crossing DVD LBA 257 is not a valid ELF")
            new_lba = append_lba
            stream.seek(new_lba * SECTOR)
            stream.write(payload)
            padding = sectors_for(item.size) * SECTOR - item.size
            if padding:
                stream.write(bytes(padding))
            update_extent(item.directory.data, item.offset, new_lba, item.size)
            append_lba += sectors_for(item.size)

        new_root_lba = append_lba
        new_root_size = SECTOR * max(2, sectors_for(root_size))
        for directory in directories:
            update_directory_links(directory, new_root_lba, new_root_size)
        for directory in directories:
            if directory.is_root:
                continue
            stream.seek(directory.lba * SECTOR)
            stream.write(directory.data)

        root = next(item for item in directories if item.is_root)
        root_data = bytearray(root.data)
        root_data.extend(bytes(new_root_size - len(root_data)))
        stream.seek(new_root_lba * SECTOR)
        stream.write(root_data)
        target_sectors = max(DVD_SECTORS, append_lba + sectors_for(new_root_size))

        # Update the root extent in the type-L path table and keep a copy at
        # both its original location and the DVD reader's fixed location.
        struct.pack_into("<I", table, 2, new_root_lba)
        stream.seek(pvd_path_lba * SECTOR)
        stream.write(table)
        stream.seek(DVD_PATH_TABLE_LBA * SECTOR)
        stream.write(table)

        descriptor[140:144] = struct.pack("<I", DVD_PATH_TABLE_LBA)
        descriptor[158:174] = both(new_root_lba) + both(new_root_size)
        update_alternate_roots(stream, descriptor, new_root_lba)
        descriptor[80:88] = both(target_sectors)
        stream.seek(16 * SECTOR)
        stream.write(descriptor)
        stream.truncate(target_sectors * SECTOR)

    return {
        "sectors": target_sectors,
        "path_table_source_lba": pvd_path_lba,
        "path_table_lba": DVD_PATH_TABLE_LBA,
        "path_table_bytes": path_size,
        "root_lba": new_root_lba,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    args = parser.parse_args()
    result = master(args.iso)
    print(
        f"{args.iso}: {result['sectors']} sectors, "
        f"DVD path table at LBA {result['path_table_lba']}, "
        f"root at LBA {result['root_lba']}"
    )
