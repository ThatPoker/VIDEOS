#!/usr/bin/env python3
"""Ventana sencilla para clipper.py (esto es lo que se convierte en .exe)."""
import queue
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import clipper


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Clips de directo -> vertical")
        self.geometry("640x560")
        self.q = queue.Queue()

        self.video = tk.StringVar()
        self.out = tk.StringVar(value=str(Path.home() / "Videos" / "clips"))
        self.top = tk.IntVar(value=8)
        self.pre = tk.DoubleVar(value=10)
        self.post = tk.DoubleVar(value=8)
        self.model = tk.StringVar(value="small")
        self.device = tk.StringVar(value="auto")
        self.no_subs = tk.BooleanVar(value=False)
        self.nvenc = tk.BooleanVar(value=True)
        self.layout = tk.StringVar(value="avatar")
        self.no_burn = tk.BooleanVar(value=False)

        f = ttk.Frame(self, padding=12)
        f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text="Grabación:").grid(row=0, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.video).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(f, text="Elegir...", command=self.pick_video).grid(row=0, column=2)

        ttk.Label(f, text="Guardar en:").grid(row=1, column=0, sticky="w", pady=6)
        ttk.Entry(f, textvariable=self.out).grid(row=1, column=1, sticky="ew", padx=6)
        ttk.Button(f, text="Elegir...", command=self.pick_out).grid(row=1, column=2)

        opts = ttk.Frame(f)
        opts.grid(row=2, column=0, columnspan=3, sticky="ew", pady=6)
        for i, (txt, var, w) in enumerate([("Clips", self.top, 4),
                                           ("Seg. antes", self.pre, 5),
                                           ("Seg. después", self.post, 5)]):
            ttk.Label(opts, text=txt).grid(row=0, column=i * 2, padx=(0, 4))
            ttk.Spinbox(opts, from_=1, to=200, textvariable=var, width=w).grid(
                row=0, column=i * 2 + 1, padx=(0, 12))

        opts2 = ttk.Frame(f)
        opts2.grid(row=3, column=0, columnspan=3, sticky="ew")
        ttk.Label(opts2, text="Modelo").grid(row=0, column=0)
        ttk.Combobox(opts2, textvariable=self.model, width=9, state="readonly",
                     values=["tiny", "base", "small", "medium", "large-v3"]).grid(row=0, column=1, padx=8)
        ttk.Label(opts2, text="Whisper en").grid(row=0, column=2)
        ttk.Combobox(opts2, textvariable=self.device, width=6, state="readonly",
                     values=["auto", "cuda", "cpu"]).grid(row=0, column=3, padx=8)
        ttk.Checkbutton(opts2, text="Sin subtítulos", variable=self.no_subs).grid(row=0, column=4, padx=8)
        ttk.Checkbutton(opts2, text="Codificar con GPU", variable=self.nvenc).grid(row=0, column=5)

        opts3 = ttk.Frame(f)
        opts3.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        ttk.Label(opts3, text="Formato").grid(row=0, column=0)
        ttk.Combobox(opts3, textvariable=self.layout, width=10, state="readonly",
                     values=["avatar", "blur", "center"]).grid(row=0, column=1, padx=8)
        ttk.Checkbutton(opts3, text="No quemar subtítulos (guardar .srt aparte)",
                        variable=self.no_burn).grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Label(opts3, text="avatar = cámara arriba + juego abajo | blur = juego con fondo borroso | center = recorte central",
                  foreground="#666").grid(row=0, column=2, padx=4)

        self.btn = ttk.Button(f, text="Crear clips", command=self.start)
        self.btn.grid(row=5, column=0, columnspan=3, pady=10)

        self.log = tk.Text(f, height=16, state="disabled", wrap="word")
        self.log.grid(row=6, column=0, columnspan=3, sticky="nsew")
        f.rowconfigure(6, weight=1)

        self.after(150, self.poll)

    def pick_video(self):
        p = filedialog.askopenfilename(title="Grabación del directo",
                                       filetypes=[("Video", "*.mkv *.mp4 *.mov *.flv *.ts"), ("Todos", "*.*")])
        if p:
            self.video.set(p)

    def pick_out(self):
        p = filedialog.askdirectory(title="Carpeta de salida")
        if p:
            self.out.set(p)

    def write(self, msg):
        self.q.put(msg)

    def poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg is None:
                    self.btn.config(state="normal")
                    continue
                self.log.config(state="normal")
                self.log.insert("end", msg + "\n")
                self.log.see("end")
                self.log.config(state="disabled")
        except queue.Empty:
            pass
        self.after(150, self.poll)

    def start(self):
        if not self.video.get():
            messagebox.showwarning("Falta el video", "Elige primero la grabación.")
            return
        self.btn.config(state="disabled")
        args = dict(video=self.video.get(), out=self.out.get(), top=self.top.get(),
                    pre=self.pre.get(), post=self.post.get(), model_name=self.model.get(),
                    device=self.device.get(), no_subs=self.no_subs.get(),
                    nvenc=self.nvenc.get(), layout=self.layout.get(),
                    burn_subs=not self.no_burn.get(), log=self.write)
        threading.Thread(target=self.work, args=(args,), daemon=True).start()

    def work(self, args):
        try:
            clipper.process(**args)
        except subprocess.CalledProcessError as e:
            err = (e.stderr or b"").decode("utf-8", "ignore")[-600:]
            self.write(f"ERROR de ffmpeg:\n{err}")
        except Exception as e:  # noqa: BLE001
            self.write(f"ERROR: {e}")
        finally:
            self.write(None)


if __name__ == "__main__":
    App().mainloop()
