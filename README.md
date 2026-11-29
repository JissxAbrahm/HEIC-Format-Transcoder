<div align="center">

# 📷 HEIC Converter

**Convert iPhone HEIC photos to JPG, PNG or WebP. Free, offline and private.**

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-0e75b6?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2EA043?style=flat-square)
![Offline](https://img.shields.io/badge/Works-100%25%20offline-8957E5?style=flat-square)

<br>

<div align="center">
  <img src="Assets/dark.png" width="49%" alt="Light theme"/>
  <img src="Assets/light.png" width="49%" alt="Dark theme"/>
</div>
</div>

</div>

<br>

## Why this exists

iPhones save photos as **HEIC**, a format that many Windows apps, printers and websites can't open. Online converters make you upload your personal photos to a stranger's server, add limits, or show ads.

**HEIC Converter runs entirely on your computer.** Your photos never leave your device, and there are no limits, accounts or watermarks.

## Features

- 🖼️ **Batch convert** many files or whole folders (subfolders included)
- 🎨 **JPG, PNG or WebP** output with an adjustable quality slider
- 🔄 **Correct orientation**, so no more sideways photos
- 🔒 **Keep or strip metadata** (date, camera, GPS) for privacy
- 📐 **Optional resize**, to shrink photos for email or form uploads
- 🛡️ **Never overwrites** your files; existing names get a `_1` suffix
- ⚡ **Fast**, with multi-threaded conversion and a progress bar
- 🖱️ **Drag and drop** support
- 🌗 **Dark and light themes**
- ⌨️ **Command line** included for scripting and automation

## Download (Windows)

Grab the latest `heic2jpg.exe` from the [**Releases**](https://github.com/JissxAbrahm/heic2jpg/releases) page, then double-click it. No Python needed.

> **Note:** Windows SmartScreen may warn about an unsigned app. Click **More info → Run anyway**. The full source code is in this repository if you'd like to check it.

## Run from source

**Requirements:** Python 3.9 or newer.

```bash
git clone https://github.com/JissxAbrahm/heic2jpg
cd heic2jpg
pip install -r requirements.txt
pip install -r requirements-gui.txt
python run_gui.py
```

## How to use

### GUI

1. Drag HEIC photos or a folder into the window, or click **Add files** / **Add folder**.
2. Pick a format and quality. Optionally set a maximum size or turn metadata off.
3. Choose a save location, or leave it empty to save next to each original.
4. Click **Convert**. When it finishes you'll see **✔ Completed**, with an **Open folder** button.

### Command line
  <img src="Assets/menu.png" width="58%" alt="Light theme"/>



```bash
# Convert one photo (saved next to the original)
python -m heic2jpg photo.heic

# Convert a whole folder into another folder at quality 85
python -m heic2jpg "C:\Photos\iPhone" -o "C:\Photos\JPG" -q 85

# PNG output, max 1920 px, remove GPS and other metadata
python -m heic2jpg photos --format PNG --max-side 1920 --strip-exif
```

| Option | Description |
|---|---|
| `-o`, `--out-dir` | Output folder (default: next to each file) |
| `-f`, `--format` | `JPG`, `PNG` or `WEBP` (default: `JPG`) |
| `-q`, `--quality` | 1 to 100, for JPG and WebP (default: `90`) |
| `--max-side` | Shrink so the longest side is at most this many pixels |
| `--strip-exif` | Remove metadata (date, camera, GPS) |
| `--overwrite` | Replace existing output files |
| `--no-recursive` | Don't search subfolders |

### Use it in your own Python code

```python
from heic2jpg import convert_one

convert_one("photo.heic", out_dir="converted", fmt="JPG", quality=90)
```

## Build the Windows .exe yourself

```bash
pip install pyinstaller
python -m PyInstaller --clean --onefile --windowed --name heic2jpg --collect-all pillow_heif --collect-all customtkinter --collect-all tkinterdnd2 run_gui.py
```

The exe appears in `dist/`.

## Project structure

```
heic2jpg/
├── heic2jpg/
│   ├── converter.py    # conversion engine
│   ├── cli.py          # command line interface
│   └── gui.py          # CustomTkinter app
├── tests/              # pytest tests
├── assets/             # screenshots for this README
├── run_gui.py          # GUI entry point
├── requirements.txt
└── requirements-gui.txt
```

## Built with

[Pillow](https://python-pillow.org/) · [pillow-heif](https://github.com/bigcat88/pillow_heif) · [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) · [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) · [PyInstaller](https://pyinstaller.org/)

## Run the tests


```bash
pip install pytest
pytest
```
<img src="Assets/success.png" width="58%" alt="Light theme"/>
## Roadmap

- [x] Batch conversion with progress bar
- [x] Orientation fix and metadata options
- [x] Modern GUI with drag and drop
- [ ] Custom app icon
- [ ] Remember last-used settings
- [ ] Convert other formats (WebP, AVIF) to JPG

## Contributing

Ideas and bug reports are welcome. Open an [issue](https://github.com/JissxAbrahm/heic2jpg/issues) or send a pull request.

## License

Released under the [MIT License](LICENSE).

<div align="center">

Made by [Jiss Abraham](https://github.com/JissxAbrahm) ⭐ If this helped you, a star is appreciated.

</div>
