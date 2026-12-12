"""
Saturn disc extractor
---------------------
Copies every file off the data track of a Sega Saturn disc image into a folder.

How to use:
  1. Double-click this file (or run:  py extract_disc.py)
  2. A window opens: pick the "Track 1" .bin file of your disc image.
  3. Wait. Files appear in a folder called "extracted" next to this script.

You can also pass the path yourself:
  py extract_disc.py "C:\\path\\to\\Track 1.bin" "C:\\path\\to\\output_folder"

This only reads your disc image. It never changes it.
Use it only with a disc you own. Do not share the extracted files.
"""

import csv
import os
import struct
import sys

SECTOR_RAW = 2352          # size of one raw CD sector in a .bin file
SECTOR_DATA = 2048         # size of the usable data inside one sector
SYNC = bytes([0x00] + [0xFF] * 10 + [0x00])


def pick_file():
    """Show a file picker window and return the chosen path."""
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError:
        return input("Type the full path to the Track 1 .bin file: ").strip().strip('"')
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askopenfilename(
        title="Choose the Track 1 .bin file of your Saturn disc image",
        filetypes=[("Disc image data track", "*.bin *.img *.iso"), ("All files", "*.*")],
    )
    root.destroy()
    return path


class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.f.seek(0, os.SEEK_END)
        self.size = self.f.tell()
        head = self._raw(0)
        if head[:12] == SYNC:
            self.sector_size = SECTOR_RAW
            mode = head[15]
            # Mode 1: data starts after 16 bytes. Mode 2: after 24 bytes.
            self.data_offset = 16 if mode == 1 else 24
        else:
            # Plain 2048-byte-per-sector ISO
            self.sector_size = SECTOR_DATA
            self.data_offset = 0

    def _raw(self, n):
        self.f.seek(n * (self.sector_size if hasattr(self, "sector_size") else SECTOR_RAW))
        return self.f.read(self.sector_size if hasattr(self, "sector_size") else SECTOR_RAW)

    def sector(self, n):
        self.f.seek(n * self.sector_size + self.data_offset)
        return self.f.read(SECTOR_DATA)

    def read(self, lba, length):
        out = bytearray()
        n = 0
        while len(out) < length:
            chunk = self.sector(lba + n)
            if not chunk:
                break
            out += chunk
            n += 1
        return bytes(out[:length])


def walk(disc, lba, length, path=""):
    """Yield (path, lba, size) for every file under a directory."""
    data = disc.read(lba, length)
    i = 0
    while i < len(data):
        rec_len = data[i]
        if rec_len == 0:                       # padding at end of a sector
            i = (i // SECTOR_DATA + 1) * SECTOR_DATA
            continue
        rec = data[i:i + rec_len]
        ext_lba = struct.unpack("<I", rec[2:6])[0]
        ext_len = struct.unpack("<I", rec[10:14])[0]
        is_dir = bool(rec[25] & 2)
        name_len = rec[32]
        raw_name = rec[33:33 + name_len]
        i += rec_len
        if raw_name in (b"\x00", b"\x01"):     # "." and ".." entries
            continue
        name = raw_name.decode("ascii", "replace").split(";")[0]
        full = f"{path}/{name}" if path else name
        if is_dir:
            yield from walk(disc, ext_lba, ext_len, full)
        else:
            yield full, ext_lba, ext_len


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else pick_file()
    if not src:
        print("No file chosen. Nothing to do.")
        return
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "extracted")

    print(f"Reading: {src}")
    disc = Disc(src)

    pvd = disc.sector(16)
    if pvd[1:6] != b"CD001":
        print("This doesn't look like a data track (no disc file system found).")
        print("Make sure you picked the Track 1 file, not an audio track.")
        return
    root = pvd[156:190]
    root_lba = struct.unpack("<I", root[2:6])[0]
    root_len = struct.unpack("<I", root[10:14])[0]

    files = list(walk(disc, root_lba, root_len))
    total_bytes = sum(s for _, _, s in files)
    print(f"Found {len(files)} files, {total_bytes / 1048576:.0f} MB in total.")
    print(f"Writing to: {out_dir}")

    os.makedirs(out_dir, exist_ok=True)
    manifest = []
    done_bytes = 0
    last_pct = -1
    for idx, (path, lba, size) in enumerate(files, 1):
        dest = os.path.join(out_dir, *path.split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as out:
            remaining = size
            n = 0
            while remaining > 0:
                chunk = disc.sector(lba + n)
                out.write(chunk[:min(remaining, SECTOR_DATA)])
                remaining -= SECTOR_DATA
                n += 1
        manifest.append((path, lba, size))
        done_bytes += size
        pct = int(done_bytes * 100 / max(total_bytes, 1))
        if pct != last_pct and pct % 5 == 0:
            print(f"  {pct}%  ({idx}/{len(files)} files)")
            last_pct = pct

    with open(os.path.join(out_dir, "_manifest.csv"), "w", newline="") as m:
        w = csv.writer(m)
        w.writerow(["path", "start_sector", "size_bytes"])
        w.writerows(manifest)

    print()
    print(f"Done. {len(files)} files written to:\n  {out_dir}")
    print("A list of every file is in _manifest.csv.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nSomething went wrong: {e}")
    if os.name == "nt" and len(sys.argv) <= 1:
        input("\nPress Enter to close this window...")
