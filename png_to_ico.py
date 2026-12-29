#!/usr/bin/env python3
"""Simple PNG -> ICO converter with a minimal tkinter GUI.

Conversion rules
----------------
* Every *.png in the input (a single file or every png of a folder) is
  converted to <name>.ico next to the source (or into --out-dir).
* Each .ico embeds six sizes: 16, 32, 48, 64, 128 and 256 px.
* Transparency is preserved: frames are written as PNG-compressed entries,
  so RGBA sources keep their alpha at every size (no flattening). The ICO
  container is assembled by hand because Pillow's own saver only embeds
  sizes that fit inside the source image (a small logo would otherwise
  lose its 128/256 frames).

Usage
-----
    python png_to_ico.py                    # open the GUI
    python png_to_ico.py input.png          # convert one file (CLI)
    python png_to_ico.py folder             # batch-convert every png in it
    python png_to_ico.py -o outdir a.png b.png ...
"""

from __future__ import annotations

import io
import struct
import sys
from pathlib import Path

from PIL import Image

SIZES = [16, 32, 48, 64, 128, 256]


def png_to_ico(src: Path, out_dir: Path | None = None) -> Path:
    """Convert one PNG file to an .ico with sizes SIZES; return the output path."""
    src = Path(src)
    out_dir = Path(out_dir) if out_dir else src.parent
    out = out_dir / (src.stem + ".ico")

    im = Image.open(src)
    im.load()
    has_alpha = im.mode == "RGBA" or (im.mode in ("P", "LA") and "transparency" in im.info)
    if not has_alpha:  # flatten onto white so RGB sources still get a clean frame set
        im = im.convert("RGB").convert("RGBA")

    chunks = []
    offset = 6 + 16 * len(SIZES)  # header(6) + directory entries come first
    for w in SIZES:
        frame = im if im.size == (w, w) else im.resize((w, w), Image.LANCZOS)
        buf = io.BytesIO()
        frame.save(buf, format="PNG")  # PNG frames keep the alpha channel
        data = buf.getvalue()
        chunks.append(
            (
                struct.pack(
                    "<BBBBHHII",
                    0 if w == 256 else w,  # bWidth (0 means 256)
                    0 if w == 256 else w,  # bHeight
                    0,                     # bColorCount
                    0,                     # bReserved
                    1,                     # wPlanes
                    32,                    # wBitCount (RGBA)
                    len(data),             # dwBytesInRes
                    offset,                # dwImageOffset
                ),
                data,
            )
        )
        offset += len(data)

    out.write_bytes(
        struct.pack("<HHH", 0, 1, len(SIZES))
        + b"".join(rec for rec, _ in chunks)   # all directory entries ...
        + b"".join(d for _, d in chunks)       # ... then all frame data
    )
    return out


def convert_paths(paths: list[Path], out_dir: Path | None = None) -> tuple[list[Path], list[str]]:
    """Convert a list of files/folders; returns (outputs, error messages)."""
    outputs: list[Path] = []
    errors: list[str] = []
    for p in paths:
        p = Path(p)
        if not p.exists():
            errors.append(f"{p}: does not exist")
            continue
        files = sorted(p.rglob("*.png")) if p.is_dir() else [p]
        for f in files:
            try:
                outputs.append(png_to_ico(f, out_dir))
            except Exception as exc:  # keep batch going on a bad file
                errors.append(f"{f.name}: {exc}")
    return outputs, errors


# --------------------------------------------------------------------------- GUI

def run_gui() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.title("PNG → ICO")
    root.minsize(480, 260)
    root.attributes("-topmost", False)

    mode = tk.StringVar(value="file")
    src_var = tk.StringVar()
    out_var = tk.StringVar()

    def pick_source() -> None:
        if mode.get() == "folder":
            path = filedialog.askdirectory(title="Select folder with PNGs")
        else:
            path = filedialog.askopenfilename(
                title="Select a PNG",
                filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
            )
        if path:
            src_var.set(path)

    def pick_out() -> None:
        path = filedialog.askdirectory(title="Output folder (optional)")
        if path:
            out_var.set(path)

    def convert() -> None:
        raw = src_var.get().strip()
        if not raw:
            messagebox.showwarning("PNG → ICO", "Pick a source first.")
            return
        p = Path(raw)
        if mode.get() == "file" and p.is_dir():  # user pasted a folder into file mode
            src_var.set(p.as_posix())
            mode.set("folder")
        out_dir = Path(out_var.get().strip()) if out_var.get().strip() else None
        outputs, errors = convert_paths([p], out_dir)
        msg = f"{len(outputs)} icon(s) written:\n" + "\n".join(str(o) for o in outputs[:10])
        if len(outputs) > 10:
            msg += f"\n… and {len(outputs) - 10} more"
        if errors:
            msg += "\n\nErrors:\n" + "\n".join(errors[:10])
        messagebox.showinfo("PNG → ICO", msg)

    frm = tk.Frame(root, padx=12, pady=12)
    frm.pack(fill="both", expand=True)

    # source row -------------------------------------------------------------
    tk.Label(frm, text="Source:").grid(row=0, column=0, sticky="w")
    src_entry = tk.Entry(frm, textvariable=src_var)
    src_entry.grid(row=1, column=0, columnspan=3, sticky="ew")

    rb_file = tk.Radiobutton(
        frm, text="single file", variable=mode, value="file", command=pick_source
    )
    rb_folder = tk.Radiobutton(
        frm, text="folder (batch)", variable=mode, value="folder", command=pick_source
    )
    rb_file.grid(row=2, column=0, sticky="w", pady=(8, 0))
    rb_folder.grid(row=2, column=1, sticky="w", pady=(8, 0))

    tk.Button(frm, text="Browse…", command=pick_source).grid(
        row=3, column=0, sticky="ew", pady=(4, 0)
    )
    tk.Button(frm, text="Convert", command=convert).grid(row=3, column=1, sticky="ew", pady=(4, 0))

    # output row -------------------------------------------------------------
    tk.Label(frm, text="Output folder (optional):").grid(row=4, column=0, sticky="w", pady=(12, 0))
    out_entry = tk.Entry(frm, textvariable=out_var)
    out_entry.grid(row=5, column=0, columnspan=3, sticky="ew")
    tk.Button(frm, text="Browse…", command=pick_out).grid(
        row=6, column=0, sticky="w", pady=(4, 0)
    )

    for col in (0, 1):
        frm.columnconfigure(col, weight=1)
    src_entry.focus_set()
    root.mainloop()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    out_dir: Path | None = None
    if len(args) >= 2 and args[-1].lower() in ("-o", "--out-dir"):
        out_dir = Path(args.pop())
    elif len(args) >= 3 and args[-2].lower() in ("-o", "--out-dir"):
        out_dir = Path(args[-2])
        del args[-2:]

    if not args:
        run_gui()
    else:
        outputs, errors = convert_paths([Path(a) for a in args], out_dir)
        for o in outputs:
            print("wrote", o)
        for e in errors:
            print("error:", e, file=sys.stderr)
        sys.exit(1 if errors else 0)