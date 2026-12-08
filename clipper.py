#!/usr/bin/env python3
"""
clipper.py - Saca clips verticales (9:16) con subtítulos de una grabación de directo.

Uso:
    python3 clipper.py grabacion.mkv
    python3 clipper.py grabacion.mkv --top 10 --pre 12 --post 8 --out clips

Requisitos (en WSL/Ubuntu):
    sudo apt install ffmpeg
    pip install numpy faster-whisper --break-system-packages
"""
import argparse
import csv
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import wave
from pathlib import Path

import numpy as np


def _tool(name: str) -> str:
    """Usa ffmpeg.exe junto al programa si existe; si no, el del PATH."""
    base = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
    for cand in (base / f"{name}.exe", base / name):
        if cand.exists():
            return str(cand)
    return name


DEBUG = lambda msg: None


def dbg(msg: str) -> None:
    try:
        DEBUG(msg)
    except Exception:  # noqa: BLE001
        pass


STEP = lambda msg: None


def step(msg: str) -> None:
    try:
        STEP(msg)
    except Exception:  # noqa: BLE001
        pass


def _run(cmd, cwd=None):
    flags = 0x08000000 if os.name == "nt" else 0
    shown = " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd)
    dbg("$ " + (shown if len(shown) < 700 else shown[:700] + " …"))
    t0 = time.time()
    try:
        subprocess.run(cmd, check=True, cwd=cwd, creationflags=flags,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        dbg(f"  ✗ falló (código {e.returncode}) tras {time.time() - t0:.1f} s: "
            + (e.stderr or b"").decode("utf-8", "ignore").strip()[-4000:])
        raise
    dbg(f"  ✓ terminó en {time.time() - t0:.1f} s")


SR = 16000
WIN = 0.5
BASE_WIN = 60.0


def extract_audio(video: Path, wav: Path) -> None:
    cmd = [_tool("ffmpeg"), "-y", "-loglevel", "error", "-i", str(video),
           "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(wav)]
    _run(cmd)


def load_wav(wav: Path) -> np.ndarray:
    with wave.open(str(wav), "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def loudness_db(audio: np.ndarray) -> np.ndarray:
    n = int(SR * WIN)
    frames = len(audio) // n
    if frames <= 0:
        return np.array([], dtype=np.float32)
    x = audio[: frames * n].reshape(frames, n)
    rms = np.sqrt((x ** 2).mean(axis=1) + 1e-10)
    return 20.0 * np.log10(rms)


def rolling_median(x: np.ndarray, size: int) -> np.ndarray:
    if len(x) == 0:
        return np.empty(0, dtype=np.float32)
    out = np.empty_like(x, dtype=np.float32)
    half = max(1, size // 2)
    step_n = max(1, size // 10)
    for i in range(0, len(x), step_n):
        seg = x[max(0, i - half): min(len(x), i + half)]
        out[i: i + step_n] = np.median(seg) if len(seg) else 0.0
    return out


def find_peaks(db: np.ndarray, count: int, min_gap: float):
    if len(db) == 0:
        return []
    base = rolling_median(db, int(BASE_WIN / WIN))
    excess = db - base
    k = max(1, int(2.0 / WIN))
    smooth = np.convolve(excess, np.ones(k, dtype=np.float32) / k, mode="same")
    order = np.argsort(smooth)[::-1]
    chosen = []
    for idx in order:
        t = idx * WIN
        if all(abs(t - c[0]) >= min_gap for c in chosen):
            chosen.append((t, float(smooth[idx])))
        if len(chosen) >= count:
            break
    return chosen


W_PITCH = 1.75
W_PITCH_VAR = 1.65
W_LOUD = 0.70
W_SPEECH = 0.65
W_WPS = 1.05
W_REACT = 1.85

VOICE_MARGIN_DB = 6.5
BASELINE_SECS = 300
SCORE_WIN = 6

DEFAULT_REACTIONS = """# Palabras o frases de reacción (una por línea). Sin acentos da igual.
# Cada vez que Whisper oiga una en un momento candidato, sube su puntaje.
no mames
no manches
no puede ser
que fue eso
que pedo
que onda
que miedo
a la verga
que verga
wey
guey
ayuda
dios mio
increible
vamos
ganamos
perdimos
lo logre
jaja
jeje
puta
chingado
carajo
cuidado
corre
"""


def _data_file(name: str) -> Path:
    base = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
    return base / name


def load_reactions() -> list[str]:
    path = _data_file("reacciones.txt")
    try:
        if not path.exists():
            path.write_text(DEFAULT_REACTIONS, encoding="utf-8")
        text = path.read_text(encoding="utf-8")
    except OSError:
        text = DEFAULT_REACTIONS
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            nt = norm_text(line)
            if nt:
                out.append(nt)
    return list(dict.fromkeys(out))


def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def count_reactions(words, reactions):
    if not words or not reactions:
        return []
    text = " " + re.sub(r"\s+", " ", " ".join(norm_text(w[2]) for w in words if w[2])) + " "
    found = []
    for r in reactions:
        n = text.count(f" {r} ")
        if n > 0:
            mult = 2 if len(r.split()) >= 2 else 1
            found += [r] * (n * mult)
    return found


def _nanmedian_rolling(x: np.ndarray, size: int) -> np.ndarray:
    import warnings
    n = len(x)
    if n == 0:
        return np.empty(0, dtype=np.float64)
    out = np.full(n, np.nan, dtype=np.float64)
    half = max(1, size // 2)
    step_n = max(1, size // 10)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        glob = float(np.nanmedian(x)) if np.isfinite(x).any() else np.nan
        for i in range(0, n, step_n):
            seg = x[max(0, i - half): min(n, i + half)]
            m = float(np.nanmedian(seg)) if np.isfinite(seg).sum() >= 5 else glob
            out[i: i + step_n] = m
    return out


def speech_mask(audio: np.ndarray, db: np.ndarray) -> np.ndarray:
    if len(db) == 0:
        return np.zeros(0, dtype=bool)
    vad = np.ones(len(db), dtype=bool)
    try:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        vad[:] = False
        for ts in get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=250)):
            a = max(0, int(ts["start"] / SR / WIN))
            b = min(len(db), int(math.ceil(ts["end"] / SR / WIN)))
            if b > a:
                vad[a:b] = True
    except Exception:  # noqa: BLE001
        pass
    ref = db[vad] if vad.any() else db
    voice_level = float(np.percentile(ref, 90))
    cutoff = voice_level - VOICE_MARGIN_DB
    mask = vad & (db >= cutoff)
    if mask.mean() < 0.015:
        mask = db >= (float(np.percentile(db, 85)) - 2.0)
    dbg(f"voz: VAD {vad.mean() * 100:.0f}% del audio; nivel de voz ≈ {voice_level:.1f} dB; "
        f"corte {cutoff:.1f} dB -> {mask.mean() * 100:.0f}% como voz")
    return mask


def estimate_f0(audio: np.ndarray, mask: np.ndarray):
    win, hop = 1024, 640
    if len(audio) < win or len(mask) == 0:
        return np.array([]), np.array([])
    n = (len(audio) - win) // hop + 1
    centers = (np.arange(n) * hop + win // 2) / SR
    bi = np.minimum((centers / WIN).astype(int), len(mask) - 1)
    keep = np.where(mask[bi])[0]
    if len(keep) == 0:
        return np.array([]), np.array([])
    hann = np.hanning(win).astype(np.float32)
    lag_lo, lag_hi = int(SR / 420), int(SR / 70)
    times, semis = [], []
    for c0 in range(0, len(keep), 4096):
        idx = keep[c0: c0 + 4096]
        starts = idx * hop
        frames = audio[starts[:, None] + np.arange(win)[None, :]] * hann
        spec = np.fft.rfft(frames, n=2 * win)
        r = np.fft.irfft(spec * np.conj(spec))
        r0 = r[:, 0] + 1e-9
        seg = r[:, lag_lo: lag_hi + 1] / r0[:, None]
        k = seg.argmax(axis=1)
        peak = seg[np.arange(len(idx)), k]
        rms = np.sqrt((frames ** 2).mean(axis=1) / 0.375)
        ok = (peak > 0.38) & (rms > 0.0045)
        if ok.any():
            f0 = SR / (k[ok] + lag_lo)
            times.append(centers[idx][ok])
            semis.append(12.0 * np.log2(f0 / 100.0))
    if not times:
        return np.array([]), np.array([])
    return np.concatenate(times), np.concatenate(semis)


def _second_means_vectorized(mask_or_db: np.ndarray, total_sec: int, only_mask: np.ndarray | None = None) -> np.ndarray:
    blk_per_sec = max(1, int(round(1.0 / WIN)))
    needed = total_sec * blk_per_sec
    vals = mask_or_db.astype(np.float64)
    if len(vals) < needed:
        pad_val = np.nan if np.isnan(vals).any() else 0.0
        vals = np.pad(vals, (0, needed - len(vals)), constant_values=pad_val)
    else:
        vals = vals[:needed]

    if only_mask is None:
        return vals.reshape(total_sec, blk_per_sec).mean(axis=1)

    om = only_mask[:needed].astype(np.float64)
    if len(om) < needed:
        om = np.pad(om, (0, needed - len(om)), constant_values=0.0)
    m = om.reshape(total_sec, blk_per_sec)
    v = np.where(np.isfinite(vals.reshape(total_sec, blk_per_sec)) & (m > 0),
                 vals.reshape(total_sec, blk_per_sec), 0.0)
    cnt = m.sum(axis=1)
    out = np.full(total_sec, np.nan, dtype=np.float64)
    ok = cnt > 0
    out[ok] = v[ok].sum(axis=1) / cnt[ok]
    return out


def analyze(audio: np.ndarray):
    t_an = time.time()
    step("Detectando cuándo hablas...")
    db = loudness_db(audio)
    mask = speech_mask(audio, db)
    dbg(f"  detección de voz lista en {time.time() - t_an:.1f} s")

    T = max(1, int(math.ceil(len(audio) / SR)))
    speech = _second_means_vectorized(mask, T)
    voice_db = _second_means_vectorized(db, T, only_mask=mask)

    step("Midiendo tono y variación de tu voz...")
    t_f0 = time.time()
    ft, fs = estimate_f0(audio, mask)
    dbg(f"  tono medido en {time.time() - t_f0:.1f} s")
    if len(fs):
        dbg(f"tono: {len(fs)} tramas con voz; mediana ≈ {100 * 2 ** (np.median(fs) / 12):.0f} Hz "
            f"(p10 {100 * 2 ** (np.percentile(fs, 10) / 12):.0f} Hz, p90 {100 * 2 ** (np.percentile(fs, 90) / 12):.0f} Hz)")
    else:
        dbg("tono: no encontré tramas con voz para medir el tono")

    f0_mean = np.full(T, np.nan, dtype=np.float64)
    f0_std = np.full(T, np.nan, dtype=np.float64)
    if len(ft):
        sec = np.clip(ft.astype(int), 0, T - 1)
        cnt = np.bincount(sec, minlength=T).astype(np.float64)
        s1 = np.bincount(sec, weights=fs, minlength=T)
        s2 = np.bincount(sec, weights=fs ** 2, minlength=T)
        good = cnt >= 5
        f0_mean[good] = s1[good] / cnt[good]
        f0_std[good] = np.sqrt(np.maximum(s2[good] / cnt[good] - f0_mean[good] ** 2, 0.0))

    step("Calculando puntaje de cada momento...")
    bsz = BASELINE_SECS
    base_f0 = _nanmedian_rolling(f0_mean, bsz)
    base_std = _nanmedian_rolling(f0_std, bsz)
    base_db = _nanmedian_rolling(voice_db, bsz)

    pitch_dev = np.nan_to_num(np.maximum(f0_mean - base_f0, 0.0) / 1.8)
    pitch_var = np.nan_to_num(np.maximum(f0_std - base_std, 0.0) / 1.25)
    loud_dev = np.nan_to_num(np.maximum(voice_db - base_db, 0.0) / 3.0)

    comp = (W_PITCH * np.minimum(pitch_dev, 3.2)
            + W_PITCH_VAR * np.minimum(pitch_var, 3.2)
            + W_LOUD * np.minimum(loud_dev, 2.5)
            + W_SPEECH * speech)
    k = np.ones(SCORE_WIN, dtype=np.float64) / SCORE_WIN
    score = np.convolve(comp, k, mode="same")
    dbg(f"puntaje por segundo: máx {score.max():.2f}, media {score.mean():.2f}; "
        f"base tono {np.nanmedian(base_f0) if np.isfinite(base_f0).any() else float('nan'):.1f} st, "
        f"base voz {np.nanmedian(base_db) if np.isfinite(base_db).any() else float('nan'):.1f} dB")
    feat = dict(pitch_dev=pitch_dev, pitch_var=pitch_var, loud_dev=loud_dev, speech=speech,
                speech_frac=float(mask.mean()) if len(mask) else 0.0)
    return feat, score


def pick_peaks_1s(score: np.ndarray, count: int, min_gap: float):
    if len(score) == 0:
        return []
    order = np.argsort(score)[::-1]
    chosen = []
    raw_target = min(len(score), max(count * 2, count + 6))
    for idx in order:
        if score[idx] <= 0.15:
            break
        t = float(idx)
        if all(abs(t - c[0]) >= min_gap for c in chosen):
            chosen.append((t, float(score[idx])))
        if len(chosen) >= raw_target:
            break
    chosen.sort(key=lambda x: x[0])
    merged = []
    for t, sc in chosen:
        if merged and (t - merged[-1][0]) < max(25.0, min_gap * 1.15):
            if sc > merged[-1][1]:
                merged[-1] = (t, sc)
        else:
            merged.append((t, sc))
    merged.sort(key=lambda x: x[1], reverse=True)
    return merged[:count]


def window_feats(feat: dict, t: float, pre: float, post: float) -> dict:
    n = len(feat["speech"])
    a = max(0, int(t - pre))
    b = min(n, int(t + post) + 1)
    out = {}
    for k in ("pitch_dev", "pitch_var", "loud_dev", "speech"):
        seg = feat[k][a:b]
        out[k] = float(seg.mean()) if len(seg) else 0.0
    return out


def snap_to_pauses(words, start, end, pre_lo, post_hi):
    if not words:
        return start, end
    gap = 0.32
    starts = [words[0][0]] + [words[i][0] for i in range(1, len(words)) if words[i][0] - words[i - 1][1] >= gap]
    ends = [words[i][1] for i in range(len(words) - 1) if words[i + 1][0] - words[i][1] >= gap] + [words[-1][1]]
    s_ok = [c for c in starts if start - 3.0 <= c <= start + 1.2]
    e_ok = [c for c in ends if end - 1.2 <= c <= end + 3.5]
    ns = max(s_ok) - 0.15 if s_ok else start
    ne = min(e_ok) + 0.30 if e_ok else end
    ns = max(pre_lo, ns)
    ne = min(post_hi, ne)
    if ne <= ns + 2.0:
        return start, end
    return ns, ne


def _candidate_site_dirs() -> list:
    import site
    roots = []
    try:
        roots += [Path(x) for x in site.getsitepackages()]
    except Exception:  # noqa: BLE001
        pass
    try:
        roots.append(Path(site.getusersitepackages()))
    except Exception:  # noqa: BLE001
        pass
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).resolve().parent
        roots += [exe, exe / "_internal", Path(getattr(sys, "_MEIPASS", exe))]
    la, ap = os.environ.get("LOCALAPPDATA"), os.environ.get("APPDATA")
    pats = []
    if la:
        pats += [f"{la}/Python/*/Lib/site-packages", f"{la}/Programs/Python/Python*/Lib/site-packages"]
    if ap:
        pats += [f"{ap}/Python/Python*/site-packages"]
    pats += ["C:/Python*/Lib/site-packages", "C:/Program Files/Python*/Lib/site-packages"]
    for pat in pats:
        roots += [Path(x) for x in glob.glob(pat)]
    return roots


def find_cuda_dll_dirs(roots=None) -> list:
    dirs = []
    for base in (roots if roots is not None else _candidate_site_dirs()):
        for sub in ("cublas", "cudnn", "cuda_runtime", "cuda_nvrtc"):
            d = Path(base) / "nvidia" / sub / "bin"
            if d.is_dir() and any(d.glob("*.dll")):
                dirs.append(str(d))
    cuda = os.environ.get("CUDA_PATH")
    if cuda:
        for sub in ("bin", "bin/x64"):
            d = Path(cuda) / sub
            if d.is_dir():
                dirs.append(str(d))
    seen, out = set(), []
    for d in dirs:
        if d.lower() not in seen:
            seen.add(d.lower())
            out.append(d)
    return out


def _add_cuda_dll_dirs() -> bool:
    if os.name != "nt":
        return True
    dirs = find_cuda_dll_dirs()
    for d in dirs:
        try:
            os.add_dll_directory(d)
        except OSError:
            pass
        os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
    where = [d for d in dirs if (Path(d) / "cublas64_12.dll").exists()]
    dbg("DLL de CUDA: " + (f"cublas64_12.dll encontrada en {where[0]}" if where else "cublas64_12.dll NO encontrada")
        + f" (carpetas revisadas: {len(dirs)})")
    return bool(where)


def _ensure_model_downloaded(name: str, log=print) -> None:
    try:
        from faster_whisper.utils import download_model
    except Exception:  # noqa: BLE001
        return
    try:
        download_model(name, local_files_only=True)
        return
    except Exception:  # noqa: BLE001
        pass
    mb_total = {
    "tiny": 75,
    "base": 145,
    "small": 485,
    "medium": 1500,
    "large-v3": 3100,
    "large-v3-turbo": 1600
}.get(name, 500)
    log(f"Descargando el modelo de Whisper '{name}' (unos {mb_total} MB, solo la primera vez)…")
    res = {}

    def work():
        try:
            res["ok"] = download_model(name)
        except Exception as e:  # noqa: BLE001
            res["err"] = e

    th = threading.Thread(target=work, daemon=True)
    th.start()
    hub = Path(os.environ.get("HF_HUB_CACHE") or (Path(os.environ.get("HF_HOME") or (Path.home() / ".cache" / "huggingface")) / "hub"))
    folder = hub / f"models--Systran--faster-whisper-{name}"
    t0 = time.time()
    while th.is_alive():
        th.join(8)
        size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()) / 1e6 if folder.exists() else 0
        log(f"    descargando el modelo… {size:.0f} de ~{mb_total} MB ({time.time() - t0:.0f} s)")
    if "err" in res:
        raise res["err"]
    log("✓ Modelo descargado.")


def load_model(name: str, device: str, log=print):
    from faster_whisper import WhisperModel
    have_cublas = _add_cuda_dll_dirs()
    _ensure_model_downloaded(name, log)
    if device in ("auto", "cuda"):
        try:
            m = WhisperModel(name, device="cuda", compute_type="float16")
            segs, _ = m.transcribe(np.zeros(SR, dtype=np.float32), beam_size=1, vad_filter=False)
            list(segs)
            dbg(f"Whisper: modelo {name}, GPU, float16")
            log("Whisper usará la GPU.")
            return m
        except Exception as e:  # noqa: BLE001
            why = str(e)[:110]
            if os.name == "nt" and not have_cublas:
                log(f"[aviso] La GPU no sirve para Whisper: no encuentro las librerías de NVIDIA ({why}). "
                    "Instálalas con: py -m pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 nvidia-cuda-runtime-cu12 "
                    "y vuelve a abrir el programa. Mientras tanto uso la CPU (más lento).")
            else:
                log(f"[aviso] La GPU no sirve para Whisper ({why}). Uso la CPU (más lento).")
    log("Whisper usará la CPU.")
    threads = max(4, (os.cpu_count() or 8) - 2)
    dbg(f"Whisper: modelo {name}, CPU, int8, {threads} hilos")
    return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads)

def load_corrections():
    if not CORRECTIONS_FILE.exists():
        return []

    try:
        with open(CORRECTIONS_FILE, "r", encoding="utf-8") as f:
            corrections = json.load(f)

        return [
            item["corrected"]
            for item in sorted(
                corrections.values(),
                key=lambda x: x.get("count", 0),
                reverse=True
            )
            if item.get("count", 0) >= 2
        ][:30]

    except Exception as e:
        print(f"No se pudieron cargar las correcciones: {e}")
        return []
    
def transcribe(model, chunk: np.ndarray, lang: str, vocabulary: str = ""):
    t0 = time.time()

    vocabulary = str(vocabulary or "").strip()[:800]
    learned_words = load_corrections()
    learned_context = ", ".join(learned_words)

    if learned_context:
        vocabulary = ", ".join(
            part for part in [vocabulary, learned_context] if part
        )

    vocabulary = vocabulary[:500]
    hotwords = vocabulary if vocabulary else None

    segments, _ = model.transcribe(
        chunk,
        language=lang,
        word_timestamps=True,
        vad_filter=True,
        hotwords=hotwords,
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
        log_prob_threshold=-1.0,
        compression_ratio_threshold=2.0,
        hallucination_silence_threshold=2.0,
    )

    words = []
    for s in segments:
        for w in (s.words or []):
            words.append((
                w.start,
                w.end,
                w.word.strip(),
                float(w.probability)
            ))

    dbg(
        f"  whisper: {len(words)} palabras en "
        f"{len(chunk) / SR:.0f} s de audio, "
        f"tardó {time.time() - t0:.1f} s"
    )

    return words


SUB_FONT = "Arial Black"
SUB_WORDS = 2
WHITE, PINK, GREEN, RED = "&H00FFFFFF", "&H00B469FF", "&H0000FF00", "&H003C3CFF"
SIZES = {"S": 90, "M": 120, "L": 150}
PRESETS = {
    "clasico": "Clásico: 3 palabras blancas con borde; las de reacción en color",
    "pop": "Pop: 2 palabras, alterna blanco y rosa",
    "karaoke": "Karaoke: resalta la palabra que dices",
    "caja": "Caja: texto sobre fondo gris claro",
    "rosa": "Rosa: mayúsculas rosas",
}
DEFAULT_STYLE = {"preset": "clasico", "size": "M", "bottom": None}
SUB_BOTTOM = {"avatar": 440, "blur": 560, "center": 440}
N_PER = {"clasico": 3, "pop": 2, "karaoke": 3, "caja": 4, "rosa": 3}


def ass_time(t: float) -> str:
    cs = int(round(max(t, 0) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def _clean(t: str) -> str:
    return t.replace("{", "").replace("}", "").replace("\\", "")


def load_reaction_marks() -> list:
    """[(palabras, color)] de reacciones.txt: las líneas que empiezan con ! van en rojo, las demás en verde."""
    path = _data_file("reacciones.txt")
    try:
        text = path.read_text(encoding="utf-8") if path.exists() else DEFAULT_REACTIONS
    except OSError:
        text = DEFAULT_REACTIONS
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        toks = norm_text(s.lstrip("!")).split()
        if toks:
            out.append((toks, RED if s.startswith("!") else GREEN))
    out.sort(key=lambda x: -len(x[0]))          # primero las frases largas
    return out


def reaction_marks(texts, marks_list) -> list:
    """Por cada palabra: el color si forma parte de una frase de reacción, o None."""
    nw = [norm_text(t).replace(" ", "") for t in texts]
    res = [None] * len(nw)
    for i in range(len(nw)):
        for toks, color in marks_list:
            n = len(toks)
            if nw[i: i + n] == toks and all(r is None for r in res[i: i + n]):
                for j in range(i, i + n):
                    res[j] = color
                break
    return res


def write_ass(words, path: Path, layout: str = "avatar", style: dict | None = None,
              marks: list | None = None, sub_top: int | None = None) -> None:
    """Subtítulos con estilo (tiempos relativos al inicio del clip).
    marks: color por palabra (o None). sub_top: si se da, el texto va pegado arriba (bajo el avatar)."""
    st = dict(DEFAULT_STYLE)
    st.update({k: v for k, v in (style or {}).items() if v is not None})
    preset = st["preset"] if st["preset"] in PRESETS else "clasico"
    size = SIZES.get(st["size"], 120)
    if preset == "clasico":
        size = int(size * 0.8)
    if sub_top is not None and st.get("bottom") is None:
        align, mv = 8, int(sub_top)             # arriba-centro: el texto crece hacia abajo desde el avatar
    else:
        align = 2
        mv = int(st["bottom"]) if st.get("bottom") is not None else SUB_BOTTOM.get(layout, 440)
    if preset == "caja":
        size = int(size * 0.62)
        style_line = (f"Style: Default,{SUB_FONT},{size},&H00000000,&H00000000,&H00E6E6E6,&H00000000,"
                      f"-1,0,0,0,100,100,0,0,3,16,0,{align},60,60,{mv},1")
    else:
        style_line = (f"Style: Default,{SUB_FONT},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,"
                      f"-1,0,0,0,100,100,0,0,1,9,0,{align},60,60,{mv},1")
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n"
        "WrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"{style_line}\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    pop = r"\fscx80\fscy80\t(0,90,\fscx100\fscy100)"
    n_per = N_PER[preset]
    groups = [words[i: i + n_per] for i in range(0, len(words), n_per)]
    lines = []
    width_em = 0.58 if preset == "caja" else 0.68          # ancho aproximado de una letra, en tamaños de fuente

    def dlg(a, b, text):
        lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Default,,0,0,0,,{text}")

    def fit(texts):
        """Si la línea no cabe a lo ancho, achica la letra solo para ella."""
        chars = len(" ".join(texts))
        fs = min(size, int(980 / (width_em * max(chars, 1))))
        return r"\fs" + str(fs) if fs < size else ""

    off = 0
    for gi, grp in enumerate(groups):
        g_start = grp[0][0]
        g_next = groups[gi + 1][0][0] if gi + 1 < len(groups) else grp[-1][1] + 0.4
        g_end = max(min(g_next, grp[-1][1] + 0.5), g_start + 0.25)
        up = preset != "caja"
        texts = [(_clean(w[2]).upper() if up else _clean(w[2]).lower()) for w in grp]
        fsz = fit(texts)
        if preset == "karaoke":
            for wi, w in enumerate(grp):
                a = w[0]
                b = grp[wi + 1][0] if wi + 1 < len(grp) else g_end
                b = max(b, a + 0.12)
                parts = [r"{\c" + (GREEN if wj == wi else WHITE) + "}" + t for wj, t in enumerate(texts)]
                lead = r"{" + pop + fsz + "}" if wi == 0 else r"{" + fsz + "}"
                dlg(a, b, lead + " ".join(parts))
        elif preset == "caja":
            dlg(g_start, g_end, (r"{" + fsz + "}" if fsz else "") + " ".join(texts))
        else:
            base = (PINK if gi % 2 else WHITE) if preset == "pop" else (PINK if preset == "rosa" else WHITE)
            parts = []
            for j, t in enumerate(texts):
                col = marks[off + j] if marks and off + j < len(marks) and marks[off + j] else base
                parts.append(r"{\c" + col + "}" + t)
            dlg(g_start, g_end, r"{" + pop + fsz + "}" + " ".join(parts))
        off += len(grp)
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def srt_time(t: float) -> str:
    ms = int(round(max(t, 0) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(words, path: Path) -> None:
    groups = [words[i: i + SUB_WORDS] for i in range(0, len(words), SUB_WORDS)]
    out = []
    for gi, grp in enumerate(groups):
        start = grp[0][0]
        nxt = groups[gi + 1][0][0] if gi + 1 < len(groups) else grp[-1][1] + 0.4
        end = max(min(nxt, grp[-1][1] + 0.5), start + 0.25)
        text = " ".join(w[2] for w in grp).upper()
        out.append(f"{gi + 1}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")
    path.write_text("\n".join(out), encoding="utf-8")


LAYOUTS = ("avatar", "blur", "center")
AVATAR_BOX = (10, 325, 430, 270)
DEFAULT_FMT = dict(cam_show=True, cam_w=760, cam_y=60, game_s=1080, game_y=580,
                   game_zoom=1.0, game_pan=30, bg_dim=0.25)
FMT_LIMITS = dict(cam_w=(300, 1080), cam_y=(0, 900), game_s=(600, 1080), game_y=(200, 1100),
                  game_zoom=(1.0, 2.5), game_pan=(-600, 600), bg_dim=(0.0, 0.7))


def clean_fmt(f: dict | None) -> dict:
    out = dict(DEFAULT_FMT)
    out["box"] = list(AVATAR_BOX)
    for k, v in (f or {}).items():
        if k == "cam_show":
            out[k] = bool(v)
        elif k in FMT_LIMITS:
            lo, hi = FMT_LIMITS[k]
            out[k] = max(lo, min(hi, float(v)))
        elif k == "box" and v and len(v) == 4:
            x, y, w, h = [float(t) for t in v]
            out[k] = [max(0, x), max(0, y), max(40, min(1920, w)), max(40, min(1080, h))]
    return out


# ---------------------------------------------------------- plantilla (banner, tarjeta final, colores)
DEFAULT_TPL = dict(subs_pos="avatar", color_words=True, banner=True, banner_w=0.80, banner_bottom=80, end_card=True)
TPL_LIMITS = dict(banner_w=(0.3, 1.0), banner_bottom=(0, 700))


def clean_tpl(t: dict | None = None) -> dict:
    out = dict(DEFAULT_TPL)
    for k, v in (t or {}).items():
        if k in ("color_words", "banner", "end_card"):
            out[k] = bool(v)
        elif k == "subs_pos":
            out[k] = v if v in ("avatar", "bottom") else "avatar"
        elif k in TPL_LIMITS:
            lo, hi = TPL_LIMITS[k]
            out[k] = max(lo, min(hi, float(v)))
    return out


def load_tpl() -> dict:
    return clean_tpl(load_config().get("tpl"))


def save_tpl(t: dict) -> dict:
    cfg = load_config()
    cfg["tpl"] = clean_tpl(t)
    save_config(cfg)
    return cfg["tpl"]


def tpl_dir() -> Path:
    d = DATA_DIR / "plantilla"
    d.mkdir(parents=True, exist_ok=True)
    return d


def tpl_asset(kind: str):
    f = tpl_dir() / ("banner.png" if kind == "banner" else "final.mp4")
    return f if f.exists() else None


def _ffmpeg_text(args) -> str:
    flags = 0x08000000 if os.name == "nt" else 0
    r = subprocess.run([_tool("ffmpeg"), *args], capture_output=True, creationflags=flags)
    return (r.stderr or b"").decode("utf-8", "ignore")


def install_asset(kind: str, src) -> dict:
    """Guarda el banner (recortando los márgenes transparentes) o la tarjeta final en la carpeta de la plantilla."""
    src = Path(str(src).strip().strip('"'))
    if not src.exists():
        raise FileNotFoundError(f"No encuentro el archivo: {src}")
    d = tpl_dir()
    if kind == "banner":
        out = d / "banner.png"
        txt = _ffmpeg_text(["-hide_banner", "-i", str(src), "-vf", "alphaextract,cropdetect=limit=0.02:round=2:skip=0:reset=0",
                            "-frames:v", "2", "-f", "null", "-"])
        m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", txt)
        args = ["-y", "-loglevel", "error", "-i", str(src)]
        if m:
            args += ["-vf", "crop=%s:%s:%s:%s" % m[-1]]
        _run([_tool("ffmpeg"), *args, "-frames:v", "1", str(out)])
        dbg(f"banner instalado: {out} (recorte {m[-1] if m else 'ninguno: no tiene transparencia'})")
        return {"ok": True, "crop": list(m[-1]) if m else None}
    out = d / "final.mp4"
    shutil.copyfile(src, out)
    mt = re.search(r"Duration: (\d+):(\d+):([\d.]+)", _ffmpeg_text(["-hide_banner", "-i", str(out)]))
    secs = int(mt.group(1)) * 3600 + int(mt.group(2)) * 60 + float(mt.group(3)) if mt else None
    dbg(f"tarjeta final instalada: {out} ({secs} s)")
    return {"ok": True, "seconds": secs}


def sub_top_for(layout: str, fmt: dict | None, tpl: dict) -> int | None:
    """Altura (px sobre 1920) donde empieza el texto si va pegado bajo el avatar; None = abajo."""
    if layout != "avatar" or tpl.get("subs_pos") != "avatar":
        return None
    fm = clean_fmt(fmt)
    if fm["cam_show"]:
        ax, ay, aw, ah = fm["box"]
        return int(fm["cam_y"] + fm["cam_w"] * ah / aw + 14)
    return int(fm["game_y"] + 14)


def build_filter(layout: str, ass_name: str | None, k: float = 1.0, fmt: dict | None = None,
                 banner=None, out_label: str = "v") -> str:
    """Filtro de ffmpeg para pasar de 16:9 a vertical. k=1 -> 1080x1920; k=0.5 -> vista previa 540x960.
    banner: (ancho como fracción del lienzo, distancia al borde de abajo en px) usando la entrada 1."""
    fm = clean_fmt(fmt)
    ev = lambda v: int(round(v * k / 2)) * 2   # número par (lo exige el codificador)
    W, H = ev(1080), ev(1920)
    ax, ay, aw, ah = fm["box"]
    rel = f"iw*{aw:.1f}/1920:ih*{ah:.1f}/1080:iw*{ax:.1f}/1920:ih*{ay:.1f}/1080"
    # el fondo borroso se hace en pequeño y se amplía: se ve igual y es mucho más rápido
    bgc = f"[bg]scale=-2:240,crop=135:240,boxblur=6:2,eq=brightness=-{fm['bg_dim']:.2f},scale={W}:{H}[b]"
    if layout == "center":
        f = f"[0:v]fps=30,scale=-2:{H},crop={W}:{H}:(iw-{W})/2+{fm['game_pan'] * 1.7778 * k:.1f}:0[v0]"
    elif layout == "blur":
        f = (f"[0:v]fps=30,split=2[bg][g];{bgc};"
             f"[g]scale={W}:-2[gg];[b][gg]overlay=0:(H-h)/2[v0]")
    else:  # avatar: cámara arriba, juego debajo, fondo borroso
        gs, z, pan = ev(fm["game_s"]), fm["game_zoom"], fm["game_pan"]
        side = f"ih/{z:.3f}"
        game = (f"[g]crop={side}:{side}:(iw-{side})/2+iw*{pan:.0f}/1920:(ih-{side})/2,scale={gs}:{gs}[gg]")
        if fm["cam_show"]:
            f = ("[0:v]fps=30,split=3[bg][g][c];" + bgc + ";" + game + ";"
                 f"[c]crop={rel},scale={ev(fm['cam_w'])}:-2[cc];"
                 f"[b][cc]overlay=(W-w)/2:{ev(fm['cam_y'])}[t1];"
                 f"[t1][gg]overlay=(W-w)/2:{ev(fm['game_y'])}[v0]")
        else:
            f = ("[0:v]fps=30,split=2[bg][g];" + bgc + ";" + game + ";"
                 f"[b][gg]overlay=(W-w)/2:{ev(fm['game_y'])}[v0]")
    last = "v0"
    print("FPS DE ANIMACION: 30")
    if banner:
        bw, bb = banner
        f += (
            f";[1:v]scale={int(round(W * bw / 2)) * 2}:-2,"
            f"format=rgba,"
            f"rotate='0.010472*sin(2*PI*t/8)':c=none:bilinear=1:"
            f"ow=rotw(0.010472):oh=roth(0.010472)[bn];"
            f"[{last}][bn]overlay="
            f"x=(W-w)/2:"
            f"y=H-h-{ev(bb)}:"
            f"eval=frame[v1]"
        )
        last = "v1"
    if ass_name:
        f += f";[{last}]ass={ass_name}[v2]"
        last = "v2"
    f += f";[{last}]null[{out_label}]"
    print("FILTRO BANNER:", f)
    return f


def render_clip(src, src_offset, start, end, words_abs, layout, burn, style, out,
                nvenc=False, preview=False, srt_path=None, fmt=None, tpl=None):
    """Corta [start, end] en vertical con la plantilla (subtítulos, banner y, al exportar, tarjeta final)."""
    src, out = Path(src), Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tp = clean_tpl(tpl)
    dur = end - start
    banner_path = tpl_asset("banner") if tp["banner"] else None
    card_path = tpl_asset("final") if (tp["end_card"] and not preview) else None
    dbg(f"render {'(vista previa)' if preview else '(final)'} {out.name}: {start:.1f}→{end:.1f} s del original, "
        f"formato {layout}, subtítulos {'quemados' if burn else 'aparte'}, banner {'sí' if banner_path else 'no'}, "
        f"tarjeta final {'sí' if card_path else 'no'}")
    rel = [
        (max(0.0, s - start), e - start, w)
        for s, e, w, *_ in words_abs
        if s >= start - 0.01 and e <= end + 0.05 and w.strip()
    ]
    ass = None
    if rel and burn:
        ass = out.with_suffix(".ass")
        marks = reaction_marks([w[2] for w in rel], load_reaction_marks()) if tp["color_words"] else None
        write_ass(rel, ass, layout, style, marks=marks, sub_top=sub_top_for(layout, fmt, tp))
    elif rel and srt_path:
        write_srt(rel, Path(srt_path))
    fc = build_filter(layout, ass.name if ass else None, 0.5 if preview else 1.0, fmt,
                      banner=(tp["banner_w"], tp["banner_bottom"]) if banner_path else None,
                      out_label="vm" if card_path else "v")
    inputs = ["-ss", f"{max(start - src_offset, 0):.2f}", "-t", f"{dur:.2f}", "-i", str(src.resolve())]
    nxt = 1
    if banner_path:
        inputs += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", str(banner_path)]
        nxt += 1
    maps = ["-map", "[v]", "-map", "0:a:0?"]
    card_graph = ""
    if card_path:
        inputs += ["-i", str(card_path)]
        ci = nxt
        nxt += 1
        # tarjeta final: se ajusta a 1080x1920, se iguala su volumen y se pega al final del clip
        card_graph = (f";[vm]fade=t=out:st={max(0.0, dur - 0.7):.3f}:d=0.7:color=black,"
              f"setsar=1,format=yuv420p[vm2];"
                      f"[{ci}:v]fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                      f"setsar=1,format=yuv420p[ec];"
                      f"[ASRC]aresample=48000[a0];[{ci}:a]aresample=48000,loudnorm=I=-18:LRA=11:TP=-1.5[a1];"
                      f"[vm2][a0][ec][a1]concat=n=2:v=1:a=1[v][a]")
        maps = ["-map", "[v]", "-map", "[a]"]
    cpu_v = ["-c:v", "libx264", "-preset", "ultrafast" if preview else "fast", "-crf", "31" if preview else "20"]
    nv_v = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "22"]

    def cmd_for(venc, silent=False):
        ins, graph = list(inputs), fc + card_graph
        if card_graph:
            if silent:      # el video de origen no tiene audio: se usa silencio
                ins += ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=r=48000:cl=stereo"]
                graph = graph.replace("[ASRC]", f"[{nxt}:a]")
            else:
                graph = graph.replace("[ASRC]", "[0:a]")
        return [_tool("ffmpeg"), "-y", "-loglevel", "error", *ins, "-filter_complex", graph, *maps,
                 *venc, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", f"{dur:.2f}" if not card_graph else f"{dur + 7.8:.2f}", out.name]

    attempts = [(nv_v, False)] if (nvenc and not preview) else []
    attempts.append((cpu_v, False))
    if card_path:
        attempts.append((cpu_v, True))
    err = None
    try:
        for venc, silent in attempts:
            try:
                _run(cmd_for(venc, silent), cwd=out.parent)   # cwd = carpeta de salida (para el .ass)
                err = None
                break
            except subprocess.CalledProcessError as e:
                err = e
        if err is not None:
            raise err
    finally:
        if ass is not None:
            ass.unlink(missing_ok=True)
    return out


DATA_DIR = Path(os.environ.get("CLIPPER_DATA") or (Path.home() / ".clipper_directos"))
CORRECTIONS_FILE = DATA_DIR / "correcciones.json"


def save_correction(original, corrected):
    original = str(original).strip()
    corrected = str(corrected).strip()

    if not original or not corrected:
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        if CORRECTIONS_FILE.exists():
            with open(CORRECTIONS_FILE, "r", encoding="utf-8") as f:
                corrections = json.load(f)
        else:
            corrections = {}

        key = original.lower()
        entry = corrections.setdefault(key, {
            "original": original,
            "corrected": corrected,
            "count": 0
        })

        if entry["corrected"].lower() == corrected.lower():
            entry["count"] += 1
        else:
            entry["corrected"] = corrected
            entry["count"] = 1

        with open(CORRECTIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(corrections, f, ensure_ascii=False, indent=2)

    except Exception as e:
        print(f"No se pudo guardar la corrección: {e}")
FEATURES = ["pitch_dev", "pitch_var", "loud_dev", "speech", "wps", "n_react"]
LABEL_COLS = ["fuente", "t", "inicio", "fin", "bueno"] + FEATURES
MIN_LABELS, MIN_PER_CLASS = 20, 6


def data_path(name: str) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR / name


def load_config() -> dict:
    try:
        return json.loads(data_path("config.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def save_config(cfg: dict) -> None:
    data_path("config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")


def default_fmt() -> dict:
    cfg = load_config()
    f = clean_fmt(cfg.get("fmt"))
    if cfg.get("avatar_box"):
        f["box"] = list(clean_fmt({"box": cfg["avatar_box"]})["box"])
    return f


def feat_vector(r: dict) -> list:
    return [float(r.get("pitch_dev", 0)), float(r.get("pitch_var", 0)), float(r.get("loud_dev", 0)),
            float(r.get("speech", 0)), float(r.get("wps", 0)), float(len(r.get("react") or []))]


def read_labels() -> list:
    path = data_path("etiquetas.csv")
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_label(source: str, t: float, start: float, end: float, feats: list, good) -> None:
    rows = [r for r in read_labels() if not (r["fuente"] == source and abs(float(r["t"]) - t) < 1.0)]
    if good is not None:
        rows.append(dict(zip(LABEL_COLS, [source, f"{t:.1f}", f"{start:.1f}", f"{end:.1f}", int(bool(good))]
                             + [f"{v:.4f}" for v in feats])))
    with open(data_path("etiquetas.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=LABEL_COLS)
        w.writeheader()
        w.writerows(rows)


def label_counts():
    rows = read_labels()
    good = sum(1 for r in rows if str(r["bueno"]) == "1")
    return good, len(rows) - good


def load_learned():
    try:
        return json.loads(data_path("pesos.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def learned_logit(r: dict, m: dict) -> float:
    x = (np.array(feat_vector(r)) - np.array(m["mean"])) / np.array(m["std"])
    return float(x @ np.array(m["w"]) + m["b"])


def learned_prob(r: dict, m: dict) -> float:
    z = learned_logit(r, m)
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def train_model(log=print):
    rows = read_labels()
    good, bad = label_counts()
    if len(rows) < MIN_LABELS or min(good, bad) < MIN_PER_CLASS:
        log(f"Aún no hay suficientes votos para aprender ({good} 👍 / {bad} 👎; "
            f"hacen falta {MIN_LABELS} en total y al menos {MIN_PER_CLASS} de cada tipo).")
        return None
    X = np.array([[float(r[f]) for f in FEATURES] for r in rows])
    y = np.array([float(r["bueno"]) for r in rows])
    mu, sd = X.mean(axis=0), X.std(axis=0) + 1e-6
    Z = (X - mu) / sd
    w, b = np.zeros(Z.shape[1]), 0.0
    for _ in range(2500):
        p = 1.0 / (1.0 + np.exp(-np.clip(Z @ w + b, -30.0, 30.0)))
        w -= 0.2 * (Z.T @ (p - y) / len(y) + 0.05 * w)
        b -= 0.2 * float((p - y).mean())
    acc = float((((1.0 / (1.0 + np.exp(-np.clip(Z @ w + b, -30.0, 30.0)))) > 0.5) == (y > 0.5)).mean())
    m = dict(features=FEATURES, mean=mu.tolist(), std=sd.tolist(), w=w.tolist(), b=float(b),
             n=len(y), good=good, bad=bad, acc=acc)
    data_path("pesos.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    dbg("modelo aprendido: " + ", ".join(f"{f}={wi:+.2f}" for f, wi in zip(FEATURES, w)) + f", sesgo {b:+.2f}")
    log(f"✓ Aprendí de {len(y)} votos ({good} 👍 / {bad} 👎); acierto sobre tus propios votos: {acc * 100:.0f}%")
    return m


PAD = 14.0


def score100(raw: float, p: float | None = None) -> int:
    if p is not None:
        return int(round(100 * p))
    return int(round(100 * (1 - math.exp(-max(raw, 0) / 5.5))))


def wave_bins(audio: np.ndarray, a: float, b: float, n: int = 160):
    seg = audio[max(0, int(a * SR)): min(len(audio), int(b * SR))]
    if len(seg) < n:
        return [0.0] * n
    k = len(seg) // n
    x = np.sqrt((seg[: k * n].reshape(n, k) ** 2).mean(axis=1))
    x = x / (x.max() + 1e-9)
    return [round(float(v), 3) for v in x]


def build_candidates(audio, total, ncand, pre, post, min_gap, lang, model, log=print, vocabulary=""):
    log("Analizando tu voz (tono, variación, ritmo)...")
    feat, score = analyze(audio)
    log(f"    hablas el {feat['speech_frac'] * 100:.0f}% del tiempo")
    if feat["speech_frac"] < 0.015:
        log("    [aviso] casi no detecto tu voz; uso solo picos de volumen.")
        cands = [(t, e) for t, e in find_peaks(loudness_db(audio), ncand, min_gap)]
    else:
        cands = pick_peaks_1s(score, ncand, min_gap)
    reactions = load_reactions()
    learned = load_learned()
    if learned:
        log(f"Uso lo que aprendí de tus {learned['n']} votos para ordenar los momentos.")
    dbg(f"{len(cands)} momentos candidatos (s): " + ", ".join(f"{t:.0f} (puntaje {s:.1f})" for t, s in cands))
    dbg(f"{len(reactions)} palabras/frases de reacción cargadas de reacciones.txt")
    rows = []
    for n, (t, base_score) in enumerate(cands, 1):
        start0, end0 = max(0.0, t - pre), min(total, t + post)
        pad_a, pad_b = max(0.0, start0 - PAD), min(total, end0 + PAD)
        wf = window_feats(feat, t, pre, post)
        words, react, wps = [], [], 0.0
        start, end = start0, end0
        if model:
            log(f"Transcribiendo momento {n}/{len(cands)}...")
            raw = transcribe(
        model,
    audio[int(pad_a * SR): int(pad_b * SR)],
    lang,
    vocabulary
)
            
            words = [
                (pad_a + s, pad_a + e, w, prob)
                for s, e, w, prob in raw
            ]
            start, end = snap_to_pauses(words, start0, end0, pad_a, pad_b)
            inwin = [w for w in words if start0 <= w[0] <= end0]
            wps = len(inwin) / max(end0 - start0, 1.0)
            react = count_reactions(inwin, reactions)
        final = base_score + W_WPS * min(wps, 4.0) + W_REACT * min(len(react), 4)
        dbg(f"momento {t:.0f}s: voz {base_score:.2f} (tono {wf['pitch_dev']:.2f}, variación {wf['pitch_var']:.2f}, "
            f"volumen {wf['loud_dev']:.2f}, habla {wf['speech']:.2f}) + palabras/s {wps:.2f} + reacciones {len(react)} "
            f"{sorted(set(react))} = {final:.2f}; clip {start:.1f}→{end:.1f} (ajuste a pausas: "
            f"{start - start0:+.1f} / {end - end0:+.1f} s)")
        row = dict(t=float(t), score=float(final), base=float(base_score), start=float(start),
                   end=float(end), pad_start=float(pad_a), pad_end=float(pad_b), words=words,
                   wps=wps, react=react, wave=wave_bins(audio, pad_a, pad_b), **wf)
        if learned:
            z = learned_logit(row, learned)
            pr = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
            row["p"], row["score_heur"], row["score"] = pr, float(final), z
            dbg(f"  tu modelo da {pr * 100:.0f}% de que te guste (puntaje de reglas {final:.2f})")
        rows.append(row)
    return rows


CSV_COLS = ["elegido", "archivo", "inicio_s", "fin_s", "puntaje", "puntaje_voz", "tono_alto",
            "tono_variable", "volumen_voz", "habla", "palabras_por_s", "n_reacciones",
            "reacciones", "etiqueta_buena_o_mala"]


def write_candidates_csv(rows, path: Path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLS)
        for r in sorted(rows, key=lambda r: r["score"], reverse=True):
            w.writerow(["si" if r.get("elegido") else "no", r.get("file", ""),
                        f"{r['start']:.1f}", f"{r['end']:.1f}", f"{r['score']:.2f}", f"{r['base']:.2f}",
                        f"{r['pitch_dev']:.2f}", f"{r['pitch_var']:.2f}", f"{r['loud_dev']:.2f}",
                        f"{r['speech']:.2f}", f"{r['wps']:.2f}", len(r["react"]),
                        " | ".join(sorted(set(r["react"]))), r.get("rating", "")])


def process(video, out, top=8, pre=10.0, post=8.0, min_gap=45.0, lang="es",
            model_name="small", device="auto", no_subs=False, nvenc=False,
            layout="avatar", burn_subs=True, style=None, log=print):
    video, out = Path(video), Path(out)
    if not video.exists():
        raise FileNotFoundError(f"No encuentro {video}")
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "_audio.wav"
    log("1/4 Extrayendo audio...")
    extract_audio(video, wav)
    audio = load_wav(wav)
    total = len(audio) / SR
    log(f"    duración: {total / 60:.1f} min")
    model = None if no_subs else load_model(model_name, device, log)
    log("2/4 Buscando y transcribiendo momentos...")
    rows = build_candidates(audio, total, top * 2 if model else top, pre, post, min_gap, lang, model, log)
    best = sorted(rows, key=lambda r: r["score"], reverse=True)[:top]
    best.sort(key=lambda r: r["start"])
    log(f"3/4 Cortando {len(best)} clips...")
    for i, r in enumerate(best, 1):
        mm, ss = divmod(int(r["start"]), 60)
        hh, mm = divmod(mm, 60)
        name = f"clip_{i:02}_{hh:d}h{mm:02d}m{ss:02d}s"
        r["file"], r["elegido"] = f"{name}.mp4", True
        render_clip(video, 0.0, r["start"], r["end"], r["words"], layout, burn_subs, style,
                    out / r["file"], nvenc, srt_path=out / f"{name}.srt")
        log(f"    {name}.mp4  (puntaje {r['score']:.1f})")
    log("4/4 Guardando el detalle de cada momento (candidatos.csv)...")
    write_candidates_csv(rows, out / "candidatos.csv")
    wav.unlink(missing_ok=True)
    log(f"Listo. Clips en: {out.resolve()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Clips verticales automáticos de un directo")
    ap.add_argument("video", type=Path)
    ap.add_argument("--out", type=Path, default=Path("clips"))
    ap.add_argument("--top", type=int, default=8, help="cuántos clips sacar")
    ap.add_argument("--pre", type=float, default=10, help="segundos antes del pico")
    ap.add_argument("--post", type=float, default=8, help="segundos después del pico")
    ap.add_argument("--min-gap", type=float, default=45, help="separación mínima entre clips (s)")
    ap.add_argument("--lang", default="es")
    ap.add_argument("--model", default="small", help="tiny/base/small/medium/large-v3")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--no-subs", action="store_true", help="no transcribir ni poner subtítulos")
    ap.add_argument("--nvenc", action="store_true", help="codificar con la GPU NVIDIA")
    ap.add_argument("--layout", default="avatar", choices=LAYOUTS)
    ap.add_argument("--no-burn", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--caption", default="pop", choices=list(PRESETS))
    a = ap.parse_args()
    globals()["STEP"] = print
    if a.verbose:
        globals()["DEBUG"] = lambda m: print("  ·", m)
    try:
        process(a.video, a.out, a.top, a.pre, a.post, a.min_gap, a.lang, a.model, a.device,
                a.no_subs, a.nvenc, a.layout, not a.no_burn, {"preset": a.caption})
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
