"""Leer clips: datos, sonido y fotogramas."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .comun import FOTO, SR, corre, huella_archivo


@lru_cache(maxsize=None)
def _datos(ruta: str, _huella: str) -> dict:
    d = json.loads(corre(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", ruta]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    dura = float(d["format"].get("duration") or (v or a or {}).get("duration") or 0)
    sale = {"dura": round(dura, 3), "audio": a is not None, "video": v is not None}
    if v:
        giro = next((int(float(s["rotation"])) for s in v.get("side_data_list", []) if "rotation" in s), 0)
        w, h = v["width"], v["height"]
        if abs(giro) % 180 == 90:
            w, h = h, w
        n, m = (v.get("avg_frame_rate") or "0/1").split("/")
        sale |= {"ancho": w, "alto": h, "giro": giro, "fps": round(float(n) / max(1, float(m)), 2), "codec": v["codec_name"],
                 "hdr": v.get("color_transfer") in ("arib-std-b67", "smpte2084"), "matriz": v.get("color_space"), "rango": v.get("color_range") or ("pc" if str(v.get("pix_fmt")).startswith("yuvj") else None)}
    return sale


def datos(p: Path) -> dict:
    return dict(_datos(str(p), huella_archivo(p)))


JUSTO = "flags=bicubic+accurate_rnd+full_chroma_int"
SON_709 = "setparams=colorspace=bt709:range=tv"
HDR = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"


def a_video(formato: str = "yuv420p") -> str:
    """De RGB a los colores de un vídeo en alta definición. Si no se le dice, ffmpeg usa los de la tele antigua y el rojo cambia."""
    return f"scale=out_color_matrix=bt709:out_range=tv:{JUSTO},format={formato},{SON_709}"


def colores(p: Path, formato: str = "yuv420p") -> list[str]:
    """Lo que necesita un clip o una foto para llegar al montaje con sus colores de verdad, venga de donde venga: un móvil en HDR, una
    cámara antigua, una captura de pantalla o un PNG. Nada, si ya viene bien."""
    d = datos(p)
    if es_foto(p):
        return [a_video(formato)]
    if d.get("hdr"):
        return [HDR, SON_709]
    if d.get("rango") != "pc" and (d.get("matriz") == "bt709" or d.get("matriz") in (None, "unknown") and min(d["ancho"], d["alto"]) >= 700):
        return [SON_709]
    return [a_video(formato)]


def es_foto(p: Path) -> bool:
    return p.suffix.lower() in FOTO


def transparente(p: Path) -> bool:
    from PIL import Image
    with Image.open(p) as im:
        return im.mode in ("RGBA", "LA", "PA") and im.convert("RGBA").getextrema()[3][0] < 255


def sonido(p: Path, de: float = 0, a: float | None = None, sr: int = SR, canales: int = 2, filtros: str = "") -> np.ndarray:
    """Muestras float32 (n, canales). Si el clip no tiene sonido, silencio."""
    dura = (a if a is not None else datos(p)["dura"]) - de
    if not datos(p)["audio"]:
        return np.zeros((int(dura * sr), canales), np.float32)
    orden = ["ffmpeg", "-v", "error", "-ss", f"{max(0, de):.4f}", "-t", f"{dura:.4f}", "-i", p, "-vn"]
    if filtros:
        orden += ["-af", filtros]
    crudo = corre([*orden, "-ac", canales, "-ar", sr, "-f", "f32le", "-"]).stdout
    return np.frombuffer(crudo, np.float32).reshape(-1, canales).copy()


def pasa(x: np.ndarray, filtros: str, sr: int = SR) -> np.ndarray:
    """Muestras → filtros de ffmpeg → muestras."""
    canales = 1 if x.ndim == 1 else x.shape[1]
    s = np.frombuffer(corre(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", sr, "-ac", canales, "-i", "-", "-af", filtros, "-f", "f32le", "-ac", canales, "-ar", sr, "-"], entrada=np.ascontiguousarray(x, np.float32).tobytes()).stdout, np.float32).copy()
    return s if x.ndim == 1 else s.reshape(-1, canales)


def fotograma(p: Path, t: float, alto: int = 320) -> bytes:
    """Un PNG del segundo t."""
    return corre(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", p, "-frames:v", 1, "-vf", ",".join([f"scale=-2:{alto}", *colores(p)]), "-f", "image2pipe", "-c:v", "png", "-"]).stdout
