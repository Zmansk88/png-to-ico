# PNG to ICO

Converts ONLY PNG files to Windows `.ico` icons with **all six standard sizes**
(16, 32, 48, 64, 128, 256) as PNG-compressed frames with full RGBA alpha.

Works from a GUI (double-click, pick your file) or from the command line.

![PNG to ICO](PNG%20to%20ICO.ico)

## Why this one?

Pillow's built-in ICO saver only embeds sizes that fit *inside* the source
image — feed it a 94×94 PNG and its 128 and 256 frames are silently dropped.
This converter assembles the ICO container by hand instead, so **every source
gets all six sizes**, alpha preserved at every scale.

## Usage

**GUI — no arguments:**
    python png_to_ico.py

**Single file:**
    python png_to_ico.py logo.png

**Batch a folder:**
    python png_to_ico.py my_icons/

**Custom output folder:**
    python png_to_ico.py logo.png --out-dir icons/

## Requirements

- Python 3.8+
- Pillow: `pip install pillow`

## Not supported (yet)

The converter takes **PNG** input only. These are not accepted:

- **JPEG / JPG** — no alpha channel to preserve anyway, but rejected on extension
- **SVG** — vector format; needs rasterizing first (Pillow can't read it natively)
- **GIF** — especially animated GIFs (needs frame selection)
- **WEBP** — including animated WEBP
- **BMP / TIFF / TGA** — raster formats Pillow can read, but not wired in
- **AVIF** — needs the `pillow-avif-plugin`
- **HEIC / HEIF** — iPhone photos; needs `pillow-heif`
- **PDF** — needs rasterizing (e.g. Ghostscript / PyMuPDF)
- **PSD** — Photoshop files; layers/flatten semantics
- **RAW camera files** (CR2, NEF, ARW…) — needs `rawpy`
- **ICNS** — macOS icon format (output-only territory)
- **EXR / HDR** — high-dynamic-range formats

Workaround for any of the above: convert to PNG first (any editor, or
`magick input.jpg out.png` with ImageMagick), then run the converter.

## Troubleshooting

Some users need to run the GUI **as Administrator** for it to work
(PowerShell/GUI permission quirk on certain installs). Safe — it's the
same script, just elevated.

## License

MIT — see [LICENSE](LICENSE)
