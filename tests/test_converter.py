import pytest
from PIL import Image
from pillow_heif import from_pillow

from heic2jpg import convert_many, convert_one, find_heic_files


def make_heic(path, size=(400, 300), color="orange", orientation=None):
    im = Image.new("RGB", size, color)
    heif = from_pillow(im)
    if orientation:
        exif = Image.Exif(); exif[0x0112] = orientation
        heif.info["exif"] = exif.tobytes()
    heif.save(path, quality=90)


def test_basic_jpg(tmp_path):
    src = tmp_path / "a.heic"; make_heic(src)
    out = convert_one(src, tmp_path / "out")
    with Image.open(out) as im:
        assert im.format == "JPEG" and im.size == (400, 300)


def test_png_webp_and_resize(tmp_path):
    src = tmp_path / "a.heic"; make_heic(src)
    for fmt in ("PNG", "WEBP"):
        out = convert_one(src, tmp_path, fmt=fmt, max_side=100)
        with Image.open(out) as im:
            assert max(im.size) == 100


def test_orientation_is_applied(tmp_path):
    src = tmp_path / "rot.heic"; make_heic(src, orientation=6)  # rotated 90 degrees
    out = convert_one(src, tmp_path)
    with Image.open(out) as im:
        assert im.size == (300, 400)


def test_no_overwrite_by_default(tmp_path):
    src = tmp_path / "a.heic"; make_heic(src)
    first = convert_one(src); second = convert_one(src)
    assert first != second and second.name == "a_1.jpg"


def test_batch_with_bad_file(tmp_path):
    good = tmp_path / "g.heic"; make_heic(good)
    bad = tmp_path / "b.heic"; bad.write_bytes(b"not an image")
    results, errors = convert_many([good, bad], tmp_path / "out")
    assert len(results) == 1 and len(errors) == 1


def test_find_files_recursive(tmp_path):
    (tmp_path / "sub").mkdir()
    make_heic(tmp_path / "a.HEIC"); make_heic(tmp_path / "sub" / "b.heic")
    (tmp_path / "c.jpg").write_bytes(b"x")
    assert len(find_heic_files([tmp_path])) == 2
