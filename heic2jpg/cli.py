import argparse
import sys
from .converter import convert_many, find_heic_files, FORMATS


def main(argv=None):
    p = argparse.ArgumentParser(prog="heic2jpg", description="Offline HEIC to JPG/PNG/WebP converter")
    p.add_argument("paths", nargs="+", help="HEIC files and/or folders")
    p.add_argument("-o", "--out-dir", help="output folder (default: next to each file)")
    p.add_argument("-f", "--format", choices=list(FORMATS), default="JPG")
    p.add_argument("-q", "--quality", type=int, default=90, help="1-100 (JPG/WebP)")
    p.add_argument("--max-side", type=int, help="shrink so the longest side is at most this many pixels")
    p.add_argument("--strip-exif", action="store_true", help="remove metadata (date, GPS, camera)")
    p.add_argument("--overwrite", action="store_true", help="replace existing output files")
    p.add_argument("--no-recursive", action="store_true", help="don't search subfolders")
    a = p.parse_args(argv)

    files = find_heic_files(a.paths, recursive=not a.no_recursive)
    if not files:
        print("No HEIC/HEIF files found.", file=sys.stderr)
        return 1
    results, errors = convert_many(
        files, a.out_dir, fmt=a.format, quality=a.quality, keep_exif=not a.strip_exif,
        max_side=a.max_side, overwrite=a.overwrite,
        on_progress=lambda i, n, f: print(f"[{i}/{n}] {f.name}"))
    print(f"Converted {len(results)} file(s), {len(errors)} failed.")
    for f, e in errors:
        print("FAIL", f, "-", e, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
