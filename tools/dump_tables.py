"""
Dump the numeric game tables from files you extracted from your own disc.

Usage:  py dump_tables.py <extracted_folder> [output_folder]

Reads (never modifies):  DEVILS.BIN, MAGTBL.BIN
Writes to output_folder (default ./out):  demons.csv, spells.csv

The output is built from your game data. Keep it private; do not commit or share it.
The repository's .gitignore excludes *.csv for that reason.
"""
import csv, os, struct, sys

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "out"
    os.makedirs(out, exist_ok=True)

    d = open(os.path.join(src, "DEVILS.BIN"), "rb").read()
    n = len(d) // 44
    with open(os.path.join(out, "demons.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record", "level", "hp", "mp", "stat1", "stat2", "stat3",
                    "stat4", "stat5", "stat6", "byte18", "byte19", "race_icon",
                    "alignment", "byte22_hi", "byte24", "byte28", "byte29",
                    "spell_rows_33_40"])
        for i in range(1, n):
            r = d[i*44:(i+1)*44]
            align = ["none", "law", "neutral", "chaos"][r[22] & 3]
            w.writerow([i, r[0], struct.unpack(">H", r[6:8])[0],
                        struct.unpack(">H", r[10:12])[0], *r[12:18], r[18], r[19],
                        r[21], align, r[22] >> 4, r[24], r[28], r[29],
                        " ".join(str(x) for x in r[33:41])])

    m = open(os.path.join(src, "MAGTBL.BIN"), "rb").read()
    with open(os.path.join(out, "spells.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["slot", "row", "type", "power", "target_bits", "byte3",
                    "effect", "byte5", "ailment_hi", "ailment_lo"])
        for row in range(1, len(m)//8):
            r = m[row*8:(row+1)*8]
            w.writerow([row+20, row, *r])
    print("Wrote", out)

if __name__ == "__main__":
    main()
