"""Modern CustomTkinter GUI for heic2jpg. Drag and drop works via tkinterdnd2."""
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .converter import FORMATS, convert_many, find_heic_files

try:  # optional drag-and-drop support
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:  # pragma: no cover
    DND_FILES, TkinterDnD = None, None

ACCENT = ("#2563eb", "#3b82f6")
ACCENT_HOVER = ("#1d4ed8", "#2563eb")
SUCCESS = ("#15803d", "#4ade80")
WARNING = ("#b45309", "#fbbf24")
MUTED = ("#6b7280", "#9ca3af")
CARD = ("#ffffff", "#1f2430")
CARD_BORDER = ("#d1d5db", "#2f3646")
MAX_ROWS = 200  # keep the list fast with huge batches


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def _open_folder(path: Path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)])
        else:
            subprocess.run(["xdg-open", str(path)])
    except Exception:
        pass


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("HEIC Converter")
        self.geometry("760x780")
        self.minsize(680, 700)
        self.configure(fg_color=("#f3f4f6", "#14171f"))

        self.files: list[Path] = []
        self.msgs: queue.Queue = queue.Queue()
        self.last_out: Path | None = None
        self.dnd_ok = False
        if TkinterDnD is not None:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self.dnd_ok = True
            except Exception:
                self.dnd_ok = False

        self._build()
        self._refresh_list()
        self.after(100, self._poll)

    # ------------------------------------------------------------------ UI
    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="HEIC Converter", font=ctk.CTkFont(size=28, weight="bold")
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(head, text="Turn iPhone photos into JPG, PNG or WebP. Offline and private.",
                     font=ctk.CTkFont(size=13), text_color=MUTED).grid(row=1, column=0, sticky="w")
        self.theme = ctk.CTkSwitch(head, text="Dark", width=60, command=self._toggle_theme)
        self.theme.select()
        self.theme.grid(row=0, column=1, rowspan=2, sticky="e")

        # Drop zone / file list card
        self.card = ctk.CTkFrame(self, corner_radius=16, fg_color=CARD, border_width=2,
                                 border_color=CARD_BORDER)
        self.card.grid(row=1, column=0, sticky="nsew", padx=24, pady=6)
        self.card.grid_columnconfigure(0, weight=1)
        self.card.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self.card, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        ctk.CTkButton(bar, text="+  Add files", width=110, height=34, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, command=self.add_files).pack(side="left")
        ctk.CTkButton(bar, text="+  Add folder", width=110, height=34, fg_color="transparent",
                      border_width=1, border_color=CARD_BORDER, text_color=("#111827", "#e5e7eb"),
                      hover_color=("#e5e7eb", "#2a3040"), command=self.add_folder
                      ).pack(side="left", padx=8)
        self.clear_btn = ctk.CTkButton(bar, text="Clear", width=70, height=34, fg_color="transparent",
                                       text_color=MUTED, hover_color=("#e5e7eb", "#2a3040"),
                                       command=self.clear)
        self.clear_btn.pack(side="left")
        self.count = ctk.CTkLabel(bar, text="0 photos", text_color=MUTED)
        self.count.pack(side="right")

        self.listframe = ctk.CTkScrollableFrame(self.card, fg_color="transparent")
        self.listframe.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.listframe.grid_columnconfigure(0, weight=1)

        if self.dnd_ok:
            for w in (self.card, self.listframe):
                try:
                    w.drop_target_register(DND_FILES)
                    w.dnd_bind("<<Drop>>", self._on_drop)
                    w.dnd_bind("<<DropEnter>>", lambda e: self.card.configure(border_color=ACCENT))
                    w.dnd_bind("<<DropLeave>>", lambda e: self.card.configure(border_color=CARD_BORDER))
                except Exception:
                    self.dnd_ok = False

        # Options card
        opt = ctk.CTkFrame(self, corner_radius=16, fg_color=CARD, border_width=1,
                           border_color=CARD_BORDER)
        opt.grid(row=2, column=0, sticky="ew", padx=24, pady=6)
        opt.grid_columnconfigure(1, weight=1)
        lab = dict(font=ctk.CTkFont(size=13, weight="bold"), anchor="w")

        ctk.CTkLabel(opt, text="Format", **lab).grid(row=0, column=0, padx=(16, 10), pady=(16, 8), sticky="w")
        self.fmt = ctk.CTkSegmentedButton(opt, values=list(FORMATS), command=self._on_format)
        self.fmt.set("JPG")
        self.fmt.grid(row=0, column=1, padx=(0, 16), pady=(16, 8), sticky="w")

        ctk.CTkLabel(opt, text="Quality", **lab).grid(row=1, column=0, padx=(16, 10), pady=8, sticky="w")
        qf = ctk.CTkFrame(opt, fg_color="transparent"); qf.grid(row=1, column=1, padx=(0, 16), pady=8, sticky="ew")
        qf.grid_columnconfigure(0, weight=1)
        self.quality = ctk.CTkSlider(qf, from_=40, to=100, number_of_steps=60, command=self._on_quality)
        self.quality.set(90)
        self.quality.grid(row=0, column=0, sticky="ew")
        self.qlabel = ctk.CTkLabel(qf, text="90", width=40); self.qlabel.grid(row=0, column=1, padx=(10, 0))

        ctk.CTkLabel(opt, text="Max size", **lab).grid(row=2, column=0, padx=(16, 10), pady=8, sticky="w")
        sf = ctk.CTkFrame(opt, fg_color="transparent"); sf.grid(row=2, column=1, padx=(0, 16), pady=8, sticky="w")
        self.maxside = ctk.CTkEntry(sf, width=110, placeholder_text="e.g. 1920")
        self.maxside.pack(side="left")
        ctk.CTkLabel(sf, text="px on the longest side (optional)", text_color=MUTED).pack(side="left", padx=10)

        ctk.CTkLabel(opt, text="Metadata", **lab).grid(row=3, column=0, padx=(16, 10), pady=8, sticky="w")
        self.keep_exif = ctk.CTkSwitch(opt, text="Keep date, camera and GPS info")
        self.keep_exif.select()
        self.keep_exif.grid(row=3, column=1, padx=(0, 16), pady=8, sticky="w")

        ctk.CTkLabel(opt, text="Save to", **lab).grid(row=4, column=0, padx=(16, 10), pady=(8, 16), sticky="w")
        of = ctk.CTkFrame(opt, fg_color="transparent"); of.grid(row=4, column=1, padx=(0, 16), pady=(8, 16), sticky="ew")
        of.grid_columnconfigure(0, weight=1)
        self.outdir = ctk.CTkEntry(of, placeholder_text="Same folder as each photo")
        self.outdir.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(of, text="Browse", width=80, fg_color="transparent", border_width=1,
                      border_color=CARD_BORDER, text_color=("#111827", "#e5e7eb"),
                      hover_color=("#e5e7eb", "#2a3040"), command=self.pick_out
                      ).grid(row=0, column=1, padx=(8, 0))

        # Action area
        act = ctk.CTkFrame(self, fg_color="transparent")
        act.grid(row=3, column=0, sticky="ew", padx=24, pady=(8, 20))
        act.grid_columnconfigure(0, weight=1)
        self.btn = ctk.CTkButton(act, text="Convert", height=48, corner_radius=12,
                                 font=ctk.CTkFont(size=16, weight="bold"), fg_color=ACCENT,
                                 hover_color=ACCENT_HOVER, command=self.start)
        self.btn.grid(row=0, column=0, sticky="ew")
        self.bar = ctk.CTkProgressBar(act, height=10, progress_color=("#16a34a", "#22c55e"))
        self.bar.set(0)  # gridded only while converting
        status_row = ctk.CTkFrame(act, fg_color="transparent")
        status_row.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        status_row.grid_columnconfigure(0, weight=1)
        self.status = ctk.CTkLabel(status_row, text="Ready", text_color=MUTED,
                                   font=ctk.CTkFont(size=14), anchor="w")
        self.status.grid(row=0, column=0, sticky="w")
        self.open_btn = ctk.CTkButton(status_row, text="Open folder", width=110, height=30,
                                      fg_color="transparent", border_width=1, border_color=SUCCESS,
                                      text_color=SUCCESS, hover_color=("#dcfce7", "#14301f"),
                                      command=self.open_out)

    # ------------------------------------------------------------- handlers
    def _toggle_theme(self):
        dark = self.theme.get() == 1
        ctk.set_appearance_mode("dark" if dark else "light")
        self.theme.configure(text="Dark" if dark else "Light")

    def _on_format(self, value):
        self.quality.configure(state="disabled" if value == "PNG" else "normal")
        self.qlabel.configure(text="–" if value == "PNG" else str(int(self.quality.get())))

    def _on_quality(self, v):
        self.qlabel.configure(text=str(int(float(v))))

    # ------------------------------------------------------------ file list
    def _on_drop(self, event):
        self.card.configure(border_color=CARD_BORDER)
        self._add(self.tk.splitlist(event.data))

    def _add(self, paths):
        known = set(self.files)
        for f in find_heic_files(paths):
            if f not in known:
                self.files.append(f); known.add(f)
        self._refresh_list()

    def _remove(self, f: Path):
        if f in self.files:
            self.files.remove(f)
        self._refresh_list()

    def _refresh_list(self):
        for w in self.listframe.winfo_children():
            w.destroy()
        n = len(self.files)
        self.count.configure(text=f"{n} photo{'s' if n != 1 else ''}")
        self.clear_btn.configure(state="normal" if n else "disabled")
        if not n:
            hint = ctk.CTkFrame(self.listframe, fg_color="transparent")
            hint.grid(row=0, column=0, pady=60)
            ctk.CTkLabel(hint, text="📷", font=ctk.CTkFont(size=48)).pack()
            ctk.CTkLabel(hint, text="Drop HEIC photos or folders here" if self.dnd_ok
                         else "Add HEIC photos or a folder to begin",
                         font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(6, 0))
            ctk.CTkLabel(hint, text="or use the Add buttons above", text_color=MUTED).pack()
            return
        for i, f in enumerate(self.files[:MAX_ROWS]):
            row = ctk.CTkFrame(self.listframe, corner_radius=8,
                               fg_color=("#f3f4f6", "#262c3a"))
            row.grid(row=i, column=0, sticky="ew", pady=2, padx=2)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=f.name, anchor="w").grid(row=0, column=0, sticky="ew", padx=(12, 6), pady=6)
            try:
                size = _human_size(f.stat().st_size)
            except OSError:
                size = ""
            ctk.CTkLabel(row, text=size, text_color=MUTED, width=70, anchor="e").grid(row=0, column=1, padx=4)
            ctk.CTkButton(row, text="✕", width=28, height=28, fg_color="transparent",
                          text_color=MUTED, hover_color=("#fecaca", "#4b2323"),
                          command=lambda p=f: self._remove(p)).grid(row=0, column=2, padx=(0, 6))
        if n > MAX_ROWS:
            ctk.CTkLabel(self.listframe, text=f"+ {n - MAX_ROWS} more not shown", text_color=MUTED
                         ).grid(row=MAX_ROWS, column=0, pady=6)

    def add_files(self):
        self._add(filedialog.askopenfilenames(
            title="Choose HEIC photos", filetypes=[("HEIC/HEIF", "*.heic *.heif *.hif"), ("All", "*.*")]))

    def add_folder(self):
        d = filedialog.askdirectory(title="Choose a folder")
        if d:
            self._add([d])

    def clear(self):
        self.files.clear(); self._refresh_list()

    def pick_out(self):
        d = filedialog.askdirectory(title="Output folder")
        if d:
            self.outdir.delete(0, "end"); self.outdir.insert(0, d)

    def open_out(self):
        if self.last_out:
            _open_folder(self.last_out)

    # ------------------------------------------------------------ conversion
    def start(self):
        if not self.files:
            messagebox.showinfo("Nothing to convert", "Add some HEIC photos first.")
            return
        raw = self.maxside.get().strip()
        try:
            max_side = int(raw) if raw else None
        except ValueError:
            messagebox.showerror("Invalid size", "Max size must be a whole number."); return
        fmt = self.fmt.get()
        opts = dict(fmt=fmt, quality=int(self.quality.get()),
                    keep_exif=bool(self.keep_exif.get()), max_side=max_side)
        files = list(self.files)
        out = self.outdir.get().strip() or None
        self.last_out = Path(out) if out else files[0].parent

        self.btn.configure(state="disabled", text="Converting…")
        self.open_btn.grid_forget()
        self.bar.set(0); self.bar.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        self.status.configure(text="Starting…", text_color=MUTED)
        total = len(files)

        def work():
            res, err = convert_many(files, out, on_progress=lambda i, n, f: self.msgs.put(("p", i, total, f.name)), **opts)
            self.msgs.put(("done", len(res), err))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            while True:
                m = self.msgs.get_nowait()
                if m[0] == "p":
                    _, i, total, name = m
                    self.bar.set(i / total)
                    self.status.configure(text=f"Converting {i} of {total}:  {name}", text_color=MUTED)
                else:
                    _, ok, err = m
                    self.btn.configure(state="normal", text="Convert")
                    self.bar.grid_forget()  # remove the green progress line
                    if err:
                        self.status.configure(text=f"Completed with errors: {ok} converted, {len(err)} failed",
                                              text_color=WARNING)
                        messagebox.showwarning("Some files failed",
                                               "\n".join(f"{f.name}: {e}" for f, e in err[:10]))
                    else:
                        self.status.configure(text=f"✔  Completed: {ok} photo{'s' if ok != 1 else ''} converted",
                                              text_color=SUCCESS)
                    if ok:
                        self.open_btn.grid(row=0, column=1, padx=(10, 0))
        except queue.Empty:
            pass
        self.after(100, self._poll)


def main():
    App().mainloop()


if __name__ == "__main__":
    main()