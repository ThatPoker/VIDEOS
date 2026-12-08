"""Descarga de videos desde un link (Twitch y otros que entienda yt-dlp).

Estrategia para directos largos (VOD):
  1) bajar solo el AUDIO (pesa poco) para analizar;
  2) bajar solo los TRAMOS de video de los momentos elegidos.
Los clips de Twitch (cortos) se bajan enteros.
"""
import re
from pathlib import Path

URL_RE = re.compile(r"^https?://", re.I)


def is_url(text: str) -> bool:
    return bool(URL_RE.match(text.strip()))


def is_clip_url(url: str) -> bool:
    return "/clip/" in url or "clips.twitch.tv" in url


class _Logger:
    def __init__(self, log):
        self.log = log

    def debug(self, msg):
        self._d(msg)

    def info(self, msg):
        self._d(msg)

    def warning(self, msg):
        self._d("(aviso) " + str(msg))

    @staticmethod
    def _d(msg):
        from clipper import dbg
        msg = str(msg).strip()
        if msg:
            dbg("[yt-dlp] " + (msg if len(msg) < 300 else msg[:300] + " …"))

    def error(self, msg):
        self.log(f"    [yt-dlp] {msg}")


def _opts(log, extra=None):
    from clipper import _tool
    o = {"quiet": True, "no_warnings": True, "noprogress": True, "retries": 5,
         "fragment_retries": 5, "logger": _Logger(log), "noplaylist": True,
         # Twitch entrega el video en miles de trocitos; bajar varios a la vez evita que la espera
         # dependa de la latencia de cada petición en vez de tu velocidad de internet
         "concurrent_fragment_downloads": 6}
    ff = _tool("ffmpeg")
    if ff != "ffmpeg":
        o["ffmpeg_location"] = ff
    o.update(extra or {})
    return o


def _find(stem: Path) -> Path:
    cands = sorted(stem.parent.glob(stem.name + ".*"), key=lambda p: p.stat().st_mtime, reverse=True)
    cands = [c for c in cands if c.suffix not in (".part", ".ytdl", ".json")]
    if not cands:
        raise FileNotFoundError(f"yt-dlp no dejó ningún archivo ({stem}).")
    return cands[0]


def get_info(url: str, log=print) -> dict:
    import yt_dlp
    with yt_dlp.YoutubeDL(_opts(log)) as y:
        return y.extract_info(url, download=False)


def download_audio(url: str, workdir: Path, log=print) -> Path:
    """Baja solo el audio (o el formato más ligero) para analizar."""
    import yt_dlp
    workdir.mkdir(parents=True, exist_ok=True)
    state = {"last": -10}

    def hook(d):
        if d.get("status") == "downloading" and d.get("total_bytes") or d.get("total_bytes_estimate"):
            tot = d.get("total_bytes") or d.get("total_bytes_estimate")
            pct = 100 * d.get("downloaded_bytes", 0) / tot
            if pct - state["last"] >= 10:
                state["last"] = pct
                log(f"    audio {pct:.0f}%")

    stem = workdir / "audio"
    o = _opts(log, {"format": "Audio_Only/bestaudio/worst", "outtmpl": str(stem) + ".%(ext)s",
                    "progress_hooks": [hook], "overwrites": True})
    with yt_dlp.YoutubeDL(o) as y:
        y.download([url])
    return _find(stem)


def download_section(url: str, start: float, end: float, out: Path, log=print) -> Path:
    """Baja solo [start, end] segundos del video, en buena calidad."""
    import yt_dlp
    from yt_dlp.utils import download_range_func
    out.parent.mkdir(parents=True, exist_ok=True)
    stem = out.with_suffix("")
    for old in out.parent.glob(stem.name + ".*"):
        old.unlink(missing_ok=True)
    o = _opts(log, {"format": "best[height<=1080]/best", "outtmpl": str(stem) + ".%(ext)s",
                    "download_ranges": download_range_func(None, [(float(start), float(end))]),
                    "force_keyframes_at_cuts": True, "merge_output_format": "mp4", "overwrites": True})
    with yt_dlp.YoutubeDL(o) as y:
        y.download([url])
    return _find(stem)


def download_full(url: str, workdir: Path, log=print) -> Path:
    """Baja el video entero (para clips cortos de Twitch)."""
    import yt_dlp
    workdir.mkdir(parents=True, exist_ok=True)
    stem = workdir / "video"
    o = _opts(log, {"format": "best[height<=1080]/best", "outtmpl": str(stem) + ".%(ext)s",
                    "merge_output_format": "mp4", "overwrites": True})
    with yt_dlp.YoutubeDL(o) as y:
        y.download([url])
    return _find(stem)
