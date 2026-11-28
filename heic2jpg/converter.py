"""Core conversion logic. Everything runs offline."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

HEIC_EXT = {".heic", ".heif", ".hif"}
# format name -> (file extension, Pillow format)
FORMATS = {"JPG": (".jpg", "JPEG"), "PNG": (".png", "PNG"), "WEBP": (".webp", "WEBP")}
ORIENTATION_TAG = 0x0112


def find_heic_files(paths, recursive=True):
    """Expand files/folders into a sorted list of unique HEIC/HEIF files."""
    found: dict[Path, None] = {}
    for p in map(Path, paths):
        if p.is_dir():
            it = p.rglob("*") if recursive else p.glob("*")
            for f in it:
                if f.is_file() and f.suffix.lower() in HEIC_EXT:
                    found[f] = None
        elif p.is_file() and p.suffix.lower() in HEIC_EXT:
            found[p] = None
    return sorted(found)


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    n = 1
    while True:
        candidate = path.with_name(f"{path.stem}_{n}{path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def convert_one(src, out_dir=None, *, fmt="JPG", quality=90, keep_exif=True,
                max_side=None, overwrite=False) -> Path:
    """Convert one HEIC/HEIF file. Returns the output path."""
    src = Path(src)
    fmt = fmt.upper()
    if fmt not in FORMATS:
        raise ValueError(f"Unsupported format: {fmt}")
    if src.suffix.lower() not in HEIC_EXT:
        raise ValueError(f"Not a HEIC/HEIF file: {src.name}")
    ext, pil_fmt = FORMATS[fmt]
    out_dir = Path(out_dir) if out_dir else src.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / (src.stem + ext)
    if not overwrite:
        out = _unique_path(out)

    with Image.open(src) as im:
        exif = im.getexif()
        had_orientation = ORIENTATION_TAG in exif
        im = ImageOps.exif_transpose(im)  # bake rotation into the pixels
        if had_orientation:
            exif[ORIENTATION_TAG] = 1     # avoid double-rotation in viewers
        if max_side:
            im.thumbnail((max_side, max_side), Image.LANCZOS)
        if pil_fmt == "JPEG" and im.mode != "RGB":
            if im.mode in ("RGBA", "LA", "P"):
                rgba = im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, "white")
                bg.paste(rgba, mask=rgba.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
        kwargs = {}
        if pil_fmt in ("JPEG", "WEBP"):
            kwargs["quality"] = int(quality)
        if pil_fmt == "JPEG":
            kwargs["optimize"] = True
        if keep_exif and len(exif):
            kwargs["exif"] = exif.tobytes()
        im.save(out, pil_fmt, **kwargs)
    return out


def convert_many(files, out_dir=None, *, workers=4, on_progress=None, **opts):
    """Convert files in parallel. Returns (results, errors); one bad file never stops the batch."""
    files = [Path(f) for f in files]
    results, errors = [], []
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(convert_one, f, out_dir, **opts): f for f in files}
        for fut in as_completed(futures):
            f = futures[fut]
            try:
                results.append(fut.result())
            except Exception as e:
                errors.append((f, str(e)))
            done += 1
            if on_progress:
                on_progress(done, len(files), f)
    return results, errors
