#!/usr/bin/env python3
"""Clips de directo -> vertical. Interfaz web local (se abre en tu navegador).

    python clipper_app.py
"""
import json
import mimetypes
import os
import queue
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import clipper
import fuentes
from ui_html import HTML

LOCK = threading.RLock()
RENDERQ: "queue.Queue[str]" = queue.Queue()
S = dict(status="idle", step="", progress=0.0, log=[], error=None, cands=[], source=None,
         mode=None, url=None, workdir=None, outdir=None, opts={}, info={})

DETAIL: list = []
T0 = [time.time()]
LAST = [time.time()]
HEARTBEAT_S = 15
TK_ROOT = None

def detail(level: str, msg: str, beat: bool = False):
    with LOCK:
        if not beat:
            LAST[0] = time.time()
        DETAIL.append((len(DETAIL) + 1, round(time.time() - T0[0], 2), level, str(msg)))
        if len(DETAIL) > 6000:
            del DETAIL[:1000]


def log(msg: str):
    with LOCK:
        S["log"].append(msg)
        S["log"] = S["log"][-60:]
        S["step"] = msg
    detail("warn" if msg.lstrip().startswith("[aviso]") else "info", msg)


def set_progress(p: float):
    with LOCK:
        S["progress"] = max(0.0, min(1.0, p))


def get_cand(cid):
    for c in S["cands"]:
        if c["id"] == cid:
            return c
    return None


def fmt_t(sec: float) -> str:
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def tpl_info() -> dict:
    cfg = clipper.load_config()
    return dict(banner=bool(clipper.tpl_asset("banner")), final=bool(clipper.tpl_asset("final")),
                final_seconds=cfg.get("final_seconds"))


def labels_info():
    g, b = clipper.label_counts()
    m = clipper.load_learned()
    return dict(good=g, bad=b, need=clipper.MIN_LABELS, per_class=clipper.MIN_PER_CLASS,
                can_learn=(g + b >= clipper.MIN_LABELS and min(g, b) >= clipper.MIN_PER_CLASS),
                model=({"n": m["n"], "acc": round(m["acc"], 2)} if m else None))


def cand_public(c, full=False):
    d = {k: c[k] for k in ("id", "start", "end", "pad_start", "pad_end", "score100", "layout", "burn",
                           "style", "rating", "selected", "rendering", "rev", "preview", "error", "react", "fmt", "tpl")}
    d["label"] = f"{fmt_t(c['start'])} · {c['end'] - c['start']:.0f} s"
    if full:
        d["words"] = [
            [round(s, 2), round(e, 2), w, round(prob, 3)]
            for s, e, w, prob in c["words"]
        ]
        d["wave"] = c["wave"]
        d["feat"] = {k: round(c[k], 2) for k in ("pitch_dev", "pitch_var", "loud_dev", "speech", "wps")}
    return d


def render_preview(cid: str):
    with LOCK:
        c = get_cand(cid)
        if c is None or S.get("workdir") is None:
            return
        wd = Path(S["workdir"])
        target_rev = c["rev"]
        snap = dict(
            src=c["src"], src_offset=c["src_offset"], start=c["start"], end=c["end"],
            words=list(c["words"]), layout=c["layout"], burn=c["burn"],
            style=dict(c["style"]), fmt=clipper.clean_fmt(c["fmt"]),
            tpl=clipper.clean_tpl(c.get("tpl")),
        )
        name = f"prev_{cid}_{target_rev}.mp4"

    t0 = time.time()
    detail("info", f"Vista previa de {cid} (v{target_rev})…")
    try:
        clipper.render_clip(snap["src"], snap["src_offset"], snap["start"], snap["end"], snap["words"],
                            snap["layout"], snap["burn"], snap["style"], wd / "previews" / name,
                            preview=True, fmt=snap["fmt"], tpl=snap["tpl"])
        with LOCK:
            c2 = get_cand(cid)
            if c2 is not None:
                old = c2.get("preview")
                c2["preview"] = name
                c2["error"] = None
                if old and old != name:
                    (wd / "previews" / old).unlink(missing_ok=True)
                if c2["rev"] == target_rev:
                    c2["rendering"] = False
        detail("info", f"✓ Vista previa de {cid} lista en {time.time() - t0:.1f} s")
    except subprocess.CalledProcessError as e:
        err = (e.stderr or b"").decode("utf-8", "ignore")[-300:]
        with LOCK:
            c2 = get_cand(cid)
            if c2 is not None:
                c2["error"] = err
                if c2["rev"] == target_rev:
                    c2["rendering"] = False
        detail("error", f"✗ Vista previa de {cid} falló: {err}")
    except Exception as e:  # noqa: BLE001
        with LOCK:
            c2 = get_cand(cid)
            if c2 is not None:
                c2["error"] = str(e)
                if c2["rev"] == target_rev:
                    c2["rendering"] = False
        detail("error", f"✗ Vista previa de {cid} falló: {e}")


def heartbeat():
    while True:
        time.sleep(HEARTBEAT_S)
        with LOCK:
            busy = S["status"] == "running" or any(c["rendering"] for c in S["cands"])
            quiet = time.time() - LAST[0]
            step_ = S.get("step") or ""
        if busy and quiet >= HEARTBEAT_S - 0.5:
            detail("info", f"⏳ Sigo trabajando… (último paso: {step_[:90]}) — {quiet:.0f} s", beat=True)


def render_worker():
    while True:
        cid = RENDERQ.get()
        render_preview(cid)


def queue_render(c):
    with LOCK:
        c["rev"] += 1
        c["rendering"] = True
        cid = c["id"]
    RENDERQ.put(cid)


def run_job(o: dict):
    try:
        with LOCK:
            S.update(status="running", error=None, cands=[], log=[], progress=0.02, info={})
            DETAIL.clear()
            T0[0] = time.time()
            S["t_start"], S["t_end"] = T0[0], None
        detail("info", "══ Nuevo trabajo ══")
        detail("debug", "opciones: " + json.dumps(o, ensure_ascii=False))
        outdir = Path(o.get("outdir") or (Path.home() / "Videos" / "clips"))
        wd = outdir / "_trabajo"
        (wd / "previews").mkdir(parents=True, exist_ok=True)
        with LOCK:
            S.update(outdir=str(outdir), workdir=str(wd), opts=o)
        src = o["source"].strip().strip('"')

        if fuentes.is_url(src):
            log("Leyendo el link...")
            info = fuentes.get_info(src, log)
            with LOCK:
                S["info"] = {"title": info.get("title"), "duration": info.get("duration")}
                S["url"] = src
            detail("debug", f"link: título={info.get('title')!r}, duración={info.get('duration')} s")
            if fuentes.is_clip_url(src):
                log("Es un clip de Twitch: lo bajo entero...")
                video = fuentes.download_full(src, wd, log)
                with LOCK:
                    S.update(mode="file", source=str(video))
                audio_src = video
            else:
                log("Es un directo (VOD): bajo solo el audio para analizar...")
                t_a = time.time()
                audio_src = fuentes.download_audio(src, wd, log)
                detail("info", f"✓ Audio descargado: {Path(audio_src).stat().st_size / 1e6:.0f} MB en {time.time() - t_a:.0f} s")
                with LOCK:
                    S.update(mode="url", source=src)
        else:
            if not Path(src).exists():
                raise FileNotFoundError(f"No encuentro el archivo: {src}")
            with LOCK:
                S.update(mode="file", source=src)
            audio_src = Path(src)
        set_progress(0.12)

        log("Extrayendo audio...")
        t_x = time.time()
        wav = wd / "_audio.wav"
        clipper.extract_audio(Path(audio_src), wav)
        audio = clipper.load_wav(wav)
        wav.unlink(missing_ok=True)
        total = len(audio) / clipper.SR
        log(f"Duración: {total / 60:.1f} min")
        detail("info", f"✓ Audio listo en {time.time() - t_x:.0f} s")
        set_progress(0.2)

        g, b_ = clipper.label_counts()
        if g + b_ >= clipper.MIN_LABELS and min(g, b_) >= clipper.MIN_PER_CLASS:
            clipper.train_model(log)
        no_subs = o.get("subs") == "none"
        model = None if no_subs else clipper.load_model(
    o.get("model", "large-v3-turbo"),
    o.get("device", "auto"),
    log
)
        top = int(o.get("top", 8))
        rows = clipper.build_candidates(
    audio,
    total,
    top * 2 if model else top,
    float(o.get("pre", 15)),
    float(o.get("post", 25)),
    float(o.get("min_gap", 45)),
    o.get("lang", "es"),
    model,
    log,
    vocabulary=o.get("vocab", "")
)
        rows = sorted(rows, key=lambda r: r["score"], reverse=True)[:top]
        rows.sort(key=lambda r: r["start"])
        detail("info", f"✓ Listos los {len(rows)} mejores momentos: "
                       + ", ".join(f"{fmt_t(r['start'])} ({r['score']:.1f})" for r in rows))
        set_progress(0.6)

        layout = o.get("layout", "avatar")
        burn = o.get("subs", "burn") == "burn"
        style = {"preset": o.get("caption", "pop"), "size": "M", "bottom": None}
        cands = []
        with LOCK:
            mode = S["mode"]
            url = S["url"]
            main_src = S["source"]
        for i, r in enumerate(rows, 1):
            c = dict(r, id=f"c{i}", layout=layout, burn=burn, style=dict(style), rating="", selected=True,
                     rendering=False, rev=0, preview=None, error=None, fmt=clipper.default_fmt(), tpl=clipper.load_tpl(),
                     score100=clipper.score100(r["score"], r.get("p")))
            if mode == "url":
                log(f"Bajando tramo {i}/{len(rows)} del video...")
                seg = fuentes.download_section(url, r["pad_start"], r["pad_end"], wd / f"seg_{c['id']}.mp4", log)
                c["src"], c["src_offset"] = str(seg), r["pad_start"]
            else:
                c["src"], c["src_offset"] = main_src, 0.0
            cands.append(c)
            set_progress(0.6 + 0.3 * i / len(rows))
        with LOCK:
            S["cands"] = cands
        for c in cands:
            queue_render(c)
        log("Generando vistas previas...")
        with LOCK:
            S["status"] = "done"
            S["t_end"] = time.time()
        detail("info", f"══ Listo en {time.time() - T0[0]:.0f} s ══")
        set_progress(1.0)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        msg = str(e)
        if isinstance(e, subprocess.CalledProcessError):
            msg = (e.stderr or b"").decode("utf-8", "ignore")[-400:] or msg
        detail("error", "✗ " + msg[:600])
        for ln in traceback.format_exc().splitlines()[-12:]:
            detail("debug", ln)
        with LOCK:
            S.update(status="error", error=msg[:600])
            S["t_end"] = time.time()


def export(ids, nvenc):
    with LOCK:
        outdir = Path(S["outdir"])
        sel = [dict(c) for c in S["cands"] if c["id"] in ids]
        all_cands = [dict(c) for c in S["cands"]]
    sel.sort(key=lambda c: c["start"])
    res = []
    detail("info", f"══ Exportando {len(sel)} clips a {outdir} ══")
    for n, c in enumerate(sel, 1):
        t_e = time.time()
        mm, ss = divmod(int(c["start"]), 60)
        hh, mm = divmod(mm, 60)
        name = f"clip_{n:02}_{hh:d}h{mm:02d}m{ss:02d}s"
        c["file"] = f"{name}.mp4"
        clipper.render_clip(c["src"], c["src_offset"], c["start"], c["end"], c["words"], c["layout"],
                            c["burn"], c["style"], outdir / c["file"], nvenc=nvenc,
                            srt_path=outdir / f"{name}.srt", fmt=c["fmt"], tpl=c.get("tpl"))
        res.append(c["file"])
        detail("info", f"✓ {c['file']} exportado en {time.time() - t_e:.1f} s")
    file_map = {c["id"]: c["file"] for c in sel}
    rows = []
    for c in all_cands:
        rows.append(dict(c, file=file_map.get(c["id"], ""), elegido=c["id"] in ids,
                         rating={"up": "bueno", "down": "malo"}.get(c["rating"], "")))
    clipper.write_candidates_csv(rows, outdir / "candidatos.csv")
    detail("info", "✓ candidatos.csv guardado con tus 👍/👎")
    return res


def browse_file(kind: str = "video"):
    global TK_ROOT

    from tkinter import filedialog

    if TK_ROOT is None:
        return ""

    result = {"path": ""}
    finished = threading.Event()

    def open_dialog():
        try:
            if kind == "image":
                result["path"] = filedialog.askopenfilename(
                    parent=TK_ROOT,
                    title="Elige la imagen del banner (PNG con fondo transparente)",
                    filetypes=[
                        ("Imagen", "*.png *.webp"),
                        ("Todos", "*.*")
                    ]
                )
            else:
                result["path"] = filedialog.askopenfilename(
                    parent=TK_ROOT,
                    title="Elige el video" if kind == "card" else "Elige la grabación del directo",
                    filetypes=[
                        ("Video", "*.mkv *.mp4 *.mov *.flv *.ts *.m4a"),
                        ("Todos", "*.*")
                    ]
                )
        finally:
            finished.set()

    TK_ROOT.after(0, open_dialog)
    finished.wait()

    return result["path"]


def open_folder(path):
    if os.name == "nt":
        os.startfile(path)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == "/":
            data = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif path == "/api/state":
            with LOCK:
                self._json(dict(status=S["status"], step=S["step"], progress=S["progress"], error=S["error"],
                                log=S["log"][-8:], info=dict(S["info"]), outdir=S["outdir"], mode=S["mode"],
                                presets=clipper.PRESETS, labels=labels_info(),
                                cands=[cand_public(c) for c in S["cands"]]))
        elif path == "/api/log":
            since = int((parse_qs(urlparse(self.path).query).get("since") or ["0"])[0])
            with LOCK:
                lines = [list(x) for x in DETAIL if x[0] > since][:500]
                end = S.get("t_end") or time.time()
                self._json(dict(lines=lines, last=(lines[-1][0] if lines else since),
                                count=(DETAIL[-1][0] if DETAIL else 0),
                                status=S["status"],
                                elapsed=round(end - S["t_start"], 1) if S.get("t_start") else 0,
                                busy=S["status"] == "running" or any(c["rendering"] for c in S["cands"])))
        elif path == "/api/tpl":
            self._json(dict(tpl=clipper.load_tpl(), **tpl_info()))
        elif path == "/api/tpl/banner":
            f = clipper.tpl_asset("banner")
            if not f:
                return self.send_error(404)
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        elif path == "/api/frame":
            cid = (parse_qs(urlparse(self.path).query).get("id") or [""])[0]
            with LOCK:
                c = get_cand(cid)
                wd = Path(S["workdir"]) if S.get("workdir") else None
                snap = dict(src=c["src"], src_offset=c["src_offset"], start=c["start"]) if c else None
            if not snap or not wd:
                return self.send_error(404)
            out = wd / f"frame_{cid}.jpg"
            try:
                clipper._run([clipper._tool("ffmpeg"), "-y", "-loglevel", "error", "-ss",
                              f"{max(snap['start'] - snap['src_offset'], 0) + 1:.1f}",
                              "-i", str(Path(snap["src"]).resolve()),
                              "-frames:v", "1", "-vf", "scale=1280:-2", out.name], cwd=out.parent)
                data = out.read_bytes()
            except Exception as e:  # noqa: BLE001
                return self._json({"error": str(e)}, 500)
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        elif path.startswith("/api/cand/"):
            with LOCK:
                c = get_cand(path.rsplit("/", 1)[1])
                self._json(cand_public(c, True) if c else {"error": "no existe"}, 200 if c else 404)
        elif path.startswith("/media/"):
            self._serve_media(path[len("/media/"):])
        else:
            self.send_error(404)

    def _serve_media(self, name):
        with LOCK:
            wd = S.get("workdir")
        f = (Path(wd) / "previews" / Path(name).name) if wd else None
        if not f or not f.exists():
            self.send_error(404)
            return
        size = f.stat().st_size
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        code = 200
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            start = int(a) if a else 0
            end = int(b) if b else size - 1
            code = 206
        end = min(end, size - 1)
        self.send_response(code)
        self.send_header("Content-Type", mimetypes.guess_type(str(f))[0] or "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(f, "rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            b = self._body()
            if path == "/api/start":
                with LOCK:
                    if S["status"] == "running":
                        return self._json({"error": "Ya hay un proceso en marcha."}, 409)
                    S["status"] = "running"
                threading.Thread(target=run_job, args=(b,), daemon=True).start()
                return self._json({"ok": True})
            if path == "/api/update":
                targets = []
                with LOCK:
                    c = get_cand(b["id"])
                    if not c:
                        return self._json({"error": "no existe"}, 404)
                    if "start" in b:
                        c["start"] = max(c["pad_start"], min(float(b["start"]), c["pad_end"] - 2))
                    if "end" in b:
                        c["end"] = min(c["pad_end"], max(float(b["end"]), c["start"] + 2))
                    if c["end"] <= c["start"] + 1:
                        c["end"] = min(c["pad_end"], c["start"] + 2)
                    for k in ("layout", "burn"):
                        if k in b:
                            c[k] = b[k]
                    if "style" in b:
                        c["style"].update(b["style"])
                    if "words" in b:
                        old_words = c.get("words", [])
                        new_words = [
                            (
                                float(w[0]),
                                float(w[1]),
                                str(w[2]),
                                float(w[3]) if len(w) > 3 else 1.0
                            )
                            for w in b["words"]
                        ]

                        used_old = set()

                        for new in new_words:
                            new_text = new[2].strip()
                            new_mid = (new[0] + new[1]) / 2

                            if not new_text:
                                continue

                            best_index = None
                            best_distance = float("inf")

                            for i, old in enumerate(old_words):
                                if i in used_old:
                                    continue

                                old_text = str(old[2]).strip()
                                old_mid = (float(old[0]) + float(old[1])) / 2

                                distance = abs(new_mid - old_mid)

                                if distance < best_distance:
                                    best_distance = distance
                                    best_index = i

                            if best_index is not None and best_distance <= 0.35:
                                used_old.add(best_index)

                                old_text = str(old_words[best_index][2]).strip()

                                if (
                                    old_text
                                    and new_text
                                    and old_text.casefold() != new_text.casefold()
                                ):
                                    clipper.save_correction(old_text, new_text)

                        c["words"] = new_words
                    if "fmt" in b:
                        c["fmt"] = clipper.clean_fmt({**c["fmt"], **b["fmt"]})
                    if "tpl" in b:
                        c["tpl"] = clipper.clean_tpl({**c.get("tpl", {}), **b["tpl"]})
                    if b.get("save_default"):
                        cfg = clipper.load_config()
                        cfg["fmt"] = {k: c["fmt"][k] for k in clipper.DEFAULT_FMT}
                        clipper.save_config(cfg)
                        detail("info", "Formato guardado por defecto para próximos videos.")
                    targets.append(c)
                    if b.get("apply_all"):
                        for o2 in S["cands"]:
                            if o2 is not c:
                                o2["layout"], o2["burn"] = c["layout"], c["burn"]
                                o2["style"], o2["fmt"] = dict(c["style"]), dict(c["fmt"])
                                o2["tpl"] = dict(c.get("tpl") or {})
                                targets.append(o2)
                        detail("info", f"Formato aplicado a los {len(targets)} clips.")
                if b.get("render", True):
                    for t_ in targets:
                        queue_render(t_)
                return self._json({"ok": True})
            if path == "/api/rate":
                with LOCK:
                    c = get_cand(b["id"])
                    if c:
                        c["rating"] = b.get("rating", "")
                        good = {"up": True, "down": False}.get(c["rating"])
                        clipper.save_label(S.get("url") or S.get("source") or "?", c["t"], c["start"],
                                           c["end"], clipper.feat_vector(c), good)
                        detail("info", f"Voto guardado para {c['id']}: {c['rating'] or 'sin voto'}")
                return self._json({"ok": True})
            if path == "/api/learn":
                m = clipper.train_model(lambda msg: detail("info", msg))
                g, b_ = clipper.label_counts()
                return self._json({"ok": bool(m), "good": g, "bad": b_,
                                   "msg": (f"Aprendí de {m['n']} votos (acierto {m['acc'] * 100:.0f}%)."
                                           if m else f"Aún faltan votos ({g} 👍 / {b_} 👎).")})
            if path == "/api/box":
                box = clipper.clean_fmt({"box": b["box"]})["box"]
                cfg = clipper.load_config()
                cfg["avatar_box"] = box
                clipper.save_config(cfg)
                with LOCK:
                    cands_snap = list(S["cands"])
                    for c in cands_snap:
                        c["fmt"]["box"] = list(box)
                for c in cands_snap:
                    queue_render(c)
                detail("info", f"Zona de cámara guardada: {[round(v) for v in box]}")
                return self._json({"ok": True, "box": box})
            if path == "/api/select":
                with LOCK:
                    c = get_cand(b["id"])
                    if c:
                        c["selected"] = bool(b.get("selected"))
                return self._json({"ok": True})
            if path == "/api/export":
                with LOCK:
                    ids = set(b.get("ids") or [c["id"] for c in S["cands"] if c.get("selected")])
                    outdir = S["outdir"]
                files = export(ids, bool(b.get("nvenc")))
                return self._json({"ok": True, "files": files, "outdir": outdir})
            if path == "/api/tpl":
                with LOCK:
                    tpl = clipper.save_tpl(b.get("tpl") or {})
                    if b.get("apply_all"):
                        for c in S["cands"]:
                            c["tpl"] = dict(tpl)
                            queue_render(c)
                detail("info", "Plantilla guardada" + (" y aplicada a todos los clips." if b.get("apply_all") else "."))
                return self._json({"ok": True, "tpl": tpl})
            if path == "/api/tpl/asset":
                kind = "banner" if b.get("kind") == "banner" else "final"
                info = clipper.install_asset(kind, b.get("path") or "")
                if kind == "final":
                    cfg = clipper.load_config()
                    cfg["final_seconds"] = info.get("seconds")
                    clipper.save_config(cfg)
                with LOCK:
                    for c in S["cands"]:
                        queue_render(c)
                detail("info", f"{'Banner' if kind == 'banner' else 'Tarjeta final'} guardado en la plantilla.")
                return self._json(dict(info, **tpl_info()))
            if path == "/api/browse":
                return self._json({"path": browse_file(b.get("kind") or "video") or ""})
            if path == "/api/openfolder":
                with LOCK:
                    od = S.get("outdir")
                if od:
                    open_folder(od)
                return self._json({"ok": True})
            self.send_error(404)
        except subprocess.CalledProcessError as e:
            self._json({"error": (e.stderr or b"").decode("utf-8", "ignore")[-400:]}, 500)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._json({"error": str(e)}, 500)


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], (ConnectionError, BrokenPipeError, TimeoutError)):
            return
        super().handle_error(request, client_address)



def main():
    global TK_ROOT

    import tkinter as tk

    clipper.DEBUG = lambda m: detail("debug", m)
    clipper.STEP = log

    # Tkinter permanece en el hilo principal.
    TK_ROOT = tk.Tk()
    TK_ROOT.withdraw()
    TK_ROOT.attributes("-topmost", True)

    threading.Thread(target=heartbeat, daemon=True).start()
    threading.Thread(target=render_worker, daemon=True).start()

    port = int(os.environ.get("CLIPPER_PORT", "8765"))
    srv = None
    server_thread = None

    try:
        for p in range(port, port + 20):
            try:
                srv = QuietServer(("127.0.0.1", p), Handler)
                break
            except OSError:
                continue

        if srv is None:
            sys.exit("No pude abrir un puerto local.")

        url = f"http://127.0.0.1:{srv.server_address[1]}"

        print("Abriendo", url, "(deja esta ventana abierta; ciérrala para salir)")

        # El servidor web funciona en segundo plano.
        server_thread = threading.Thread(
            target=srv.serve_forever,
            daemon=True
        )
        server_thread.start()

        if not os.environ.get("CLIPPER_NO_BROWSER"):
            TK_ROOT.after(800, lambda: webbrowser.open(url))

        # El hilo principal atiende los eventos de Tkinter.
        TK_ROOT.mainloop()

    except KeyboardInterrupt:
        pass

    finally:
        if srv:
            if server_thread and server_thread.is_alive():
                srv.shutdown()
                server_thread.join(timeout=2)

            srv.server_close()

        if TK_ROOT:
            TK_ROOT.destroy()
            TK_ROOT = None



if __name__ == "__main__":
    main()
