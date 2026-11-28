# heic2jpg

Free, offline HEIC/HEIF to JPG, PNG or WebP converter. Your photos never leave your computer.

iPhone photos are saved as HEIC, which many Windows apps and websites can't open. This tool
converts them in bulk, fixes rotation, and can keep or strip metadata.

## Features
- Batch convert files or whole folders (including subfolders)
- JPG, PNG or WebP output, adjustable quality
- Correct orientation (no sideways photos)
- Keep or strip metadata (date, camera, GPS) for privacy
- Optional resize (shrink for email or form uploads)
- Never overwrites your files by default
- Multi-threaded, with a simple GUI and a command line

## Install
```bash
git clone https://github.com/JissxAbrahm/heic2jpg
cd heic2jpg
pip install -r requirements.txt
pip install -r requirements-gui.txt   # optional: drag and drop
```

## Use
GUI:
```bash
python run_gui.py
```
Command line:
```bash
python -m heic2jpg photo.heic
python -m heic2jpg "C:\Photos\iPhone" -o "C:\Photos\JPG" -q 85
python -m heic2jpg photos --format PNG --max-side 1920 --strip-exif
```

## Build a Windows .exe
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name heic2jpg --collect-all pillow_heif run_gui.py
```
The exe appears in `dist/`. Publish it under GitHub Releases.

## Test
```bash
pip install pytest && pytest
```

MIT License
