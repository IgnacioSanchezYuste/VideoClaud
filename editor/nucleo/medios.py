"""Leer clips: datos, sonido y fotogramas."""
from __future__ import annotations

import io
import json
import math
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np

from .comun import FOTO, SR, Fallo, a_medias, acaba, aviso, clips, corre, dos, escribe, huella, huella_archivo, lee, sitio


@lru_cache(maxsize=None)
def _datos(ruta: str, _huella: str) -> dict:
    if es_foto(Path(ruta)):
        from PIL import Image
        with Image.open(derecha(Path(ruta))) as im:
            return {"dura": 0.04, "audio": False, "video": True, "ancho": im.width, "alto": im.height, "giro": 0, "fps": 25.0, "codec": "foto", "hdr": None, "matriz": None, "rango": None}
    try:
        d = json.loads(corre(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", ruta]).stdout)
    except Fallo as e:
        if str(e).startswith("Ha fallado ffprobe"):
            raise Fallo(dos(f"{Path(ruta).name} no se puede abrir: está roto o copiado a medias. Vuelve a copiarlo", f"{Path(ruta).name} can't be opened: it's damaged or only half copied. Copy it again")) from e
        raise
    v = next((s for s in d["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    dura = float(d["format"].get("duration") or (v or a or {}).get("duration") or 0)
    sale = {"dura": round(dura, 3), "audio": a is not None, "video": v is not None}
    if v:
        # Cuánto tarda en empezar la imagen desde que empieza el archivo: muchos móviles y grabadores de pantalla abren antes el sonido
        tarde = float(v.get("start_time") or 0) - float(d["format"].get("start_time") or 0)
        giro = next((int(float(s["rotation"])) for s in v.get("side_data_list", []) if "rotation" in s), 0)
        w, h = v["width"], v["height"]
        if abs(giro) % 180 == 90:
            w, h = h, w
        n, m = (v.get("avg_frame_rate") or "0/1").split("/")
        sale |= {"ancho": w, "alto": h, "giro": giro, "fps": round(float(n) / max(1, float(m)), 2), "codec": v["codec_name"], "pix": v.get("pix_fmt"), "tarde": round(tarde, 4) if 0.02 < tarde < dura else 0.0,
                 "hdr": {"arib-std-b67": "hlg", "smpte2084": "pq"}.get(v.get("color_transfer")), "matriz": v.get("color_space"), "rango": v.get("color_range") or ("pc" if str(v.get("pix_fmt")).startswith("yuvj") else None)}
    return sale


def datos(p: Path) -> dict:
    return dict(_datos(str(p), huella_archivo(p)))


def _cortado(p: Path) -> bool:
    """Si a un vídeo le falta el final: la imagen y el sonido dicen que ocupan más de lo que hay. Pasa al copiarlo a medias, y por fuera no se nota."""
    if p.suffix.lower() not in (".mp4", ".mov", ".m4v", ".3gp", ".m4a"):
        return False
    total, en = p.stat().st_size, 0
    with p.open("rb") as f:
        while en + 8 <= total:
            f.seek(en)
            c = f.read(16)
            n = int.from_bytes(c[:4], "big")
            n = int.from_bytes(c[8:16], "big") if n == 1 else total - en if n == 0 else n
            if c[4:8] == b"mdat" and en + n > total * 1.02:
                return True
            if n < 8:  # por dentro es otra cosa, o lleva algo pegado al final
                break
            en += n
    return False


@lru_cache(maxsize=None)
def _sirve(ruta: str, h: str) -> bool:
    p = Path(ruta)
    try:
        if es_foto(p):
            from PIL import Image
            with Image.open(derecha(p)) as im:
                im.load()
            return True
        d = _datos(ruta, h)
        return (d["audio"] or d["video"]) and d["dura"] > 0 and not _cortado(p)
    except (Fallo, OSError, SyntaxError, ValueError, KeyError):
        return False


def sirve(p: Path) -> bool:
    """Si un archivo se abre y está entero."""
    return _sirve(str(p), huella_archivo(p))


_avisados: set[Path] = set()


def buenos(video: str) -> list[Path]:
    """Los clips de un vídeo que se pueden usar. Si hay alguno roto se avisa y se sigue sin él: por uno copiado a medias no se para todo."""
    salen = []
    for c in clips(video):
        if sirve(c):
            salen.append(c)
        elif c not in _avisados:
            _avisados.add(c)
            aviso(dos(f"{c.name} no se puede abrir: está roto o copiado a medias. Sigo sin él; hay que volver a copiarlo", f"{c.name} can't be opened: it's damaged or only half copied. Carrying on without it; it has to be copied again"))
    return salen


NITIDEZ = 2.2  # cuántas veces se puede ampliar una imagen antes de que se vea borrosa


def tope(p: Path, W: int, H: int, parte: list[float] | None = None) -> float:
    """El zoom más grande que aguanta un clip que llena W×H, o la `parte` de él que se usa."""
    d, u = datos(p), parte or (0, 0, 1, 1)
    return round(max(1.12, NITIDEZ / max(W / (d["ancho"] * (u[2] - u[0])), H / (d["alto"] * (u[3] - u[1])))), 2)


JUSTO = "flags=bicubic+accurate_rnd+full_chroma_int"
EN_JPG = f"out_color_matrix=bt601:out_range=pc:{JUSTO},format=yuvj420p"  # va detrás de un «scale=…:». Los ffmpeg nuevos se niegan a hacerlo solos con los vídeos de móvil
# Las etiquetas de color, dichas dos veces: aquí y escritas dentro del vídeo. Desde el 9, ffmpeg no hace caso a las primeras; y si dos planos
# seguidos llevan etiquetas distintas (una foto y un clip, o un trozo negro y una silueta), a mitad de vídeo vuelve a contar los fotogramas desde cero y todo sale a destiempo.
EN_HD = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
         "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0:chroma_sample_loc_type=0"]
SON_709 = "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv"


def _de_hdr(x: np.ndarray, curva: str) -> np.ndarray:
    """De la señal HDR de un móvil (BT.2020 en HLG o PQ, de 0 a 1) a los colores de siempre. Las caras y los tonos medios se quedan como
    estaban; solo se comprimen las luces que una pantalla normal no puede dar."""
    if curva == "hlg":
        e = np.where(x <= 0.5, x * x / 3, (np.exp((x - 0.55991073) / 0.17883277) + 0.28466892) / 12)
        luz = 1000 * e * np.maximum(e @ [0.2627, 0.6780, 0.0593], 1e-9)[:, None] ** 0.2
    else:
        p = np.maximum(x, 0) ** (1 / 78.84375)
        luz = 10_000 * (np.maximum(p - 0.8359375, 0) / (18.8515625 - 18.6875 * p)) ** (1 / 0.1593017578125)
    luz = luz / 203 @ np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]]).T  # 203 nits: un papel blanco
    gris, menor = luz @ [0.2126, 0.7152, 0.0722], luz.min(1)
    luz = np.maximum(gris[:, None] + (luz - gris[:, None]) * np.where(menor < 0, gris / np.maximum(gris - menor, 1e-9), 1)[:, None], 0)  # los colores que no caben pierden viveza, no cambian de tono

    def dobla(v: np.ndarray, k: float = 0.5, tope: float = 1000 / 203) -> np.ndarray:
        t, m = (np.minimum(v, tope) - k) / (1 - k), (tope - k) / (1 - k)
        return np.where(v <= k, v, k + (1 - k) * t * (1 + t / m ** 2) / (1 + np.maximum(t, 0)))

    mayor = np.maximum(luz.max(1), 1e-9)[:, None]
    return np.clip((luz * dobla(mayor) / mayor + dobla(luz)) / 2, 0, 1) ** (1 / 2.4)


@lru_cache(maxsize=None)
def _tabla_hdr(curva: str, donde: str, n: int = 65) -> Path:
    s = Path(donde) / f"hdr_{curva}_1.cube"
    if not s.exists():
        s.parent.mkdir(parents=True, exist_ok=True)
        e = np.linspace(0, 1, n)
        b, g, r = np.meshgrid(e, e, e, indexing="ij")
        tmp = a_medias(s)
        with open(tmp, "w", encoding="ascii") as f:
            f.write(f"LUT_3D_SIZE {n}\n")
            np.savetxt(f, _de_hdr(np.stack([r, g, b], -1).reshape(-1, 3), curva), "%.5f")
        acaba(tmp, s)
    return s


def en_filtro(p: Path) -> str:
    """Una ruta escrita como la quiere ffmpeg dentro de un filtro: los dos puntos de «C:» y los apóstrofos son letras suyas."""
    return "'" + p.resolve().as_posix().replace(":", "\\:").replace("'", "\\'").replace("'", "'\\''") + "'"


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
        return [f"scale=in_color_matrix=bt2020:in_range={'pc' if d.get('rango') == 'pc' else 'tv'}:out_range=pc:{JUSTO},format=gbrp10le,lut3d={en_filtro(_tabla_hdr(d['hdr'], str(sitio().trabajo)))}:interp=tetrahedral,{a_video(formato)}"]
    if d.get("rango") != "pc" and (d.get("matriz") == "bt709" or d.get("matriz") in (None, "unknown") and min(d["ancho"], d["alto"]) >= 700):
        return [SON_709]
    return [a_video(formato)]


def _franja(q: np.ndarray) -> float:
    """Cuánto ocupa (de 0 a 1) la franja negra con la que empieza `q`, si la hay: negra del todo y, de golpe, imagen de punta a punta.
    Con -1, está tan oscuro que no se sabe."""
    negras = (q.mean(1) <= 4) & (q.max(1) <= 12)
    if not negras[0]:
        return 0.0
    n = int(np.argmin(negras))
    borde = q[n:n + max(4, round(len(q) * 0.005))]
    llenas = ((borde > 20).mean(1) >= 0.55) & (borde.mean(1) > 24)
    return round((n + int(np.argmax(llenas)) + 1) / len(q), 4) if not negras.all() and llenas.any() else -1.0


_mirando, _bandas = Lock(), {}


def _bandas_en(p: Path, ts: list[float]) -> list[list[float]]:
    """Las franjas negras de un clip en esos segundos: [izquierda, arriba, derecha, abajo] cada vez. Lo ya mirado queda apuntado."""
    h = huella_archivo(p)
    s = sitio().trabajo / "vistas" / f"bandas_{p.stem}_{huella(2, h)}.json"
    with _mirando:
        ya = _bandas.setdefault(str(s), None) or lee(s, {})
        _bandas[str(s)] = ya
    d, N = datos(p), 64

    def mira(t: float) -> list[float]:
        x = np.frombuffer(corre(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", p, "-map", "0:v:0", "-an", "-frames:v", 1, "-filter_complex",
                                 f"[0:v:0]split[a][b];[a]scale={N}:{d['alto']}:flags=area:out_range=pc,format=gray[c];[b]scale={d['ancho']}:{N}:flags=area:out_range=pc,format=gray,transpose=1[e];[c][e]vstack",
                                 "-f", "rawvideo", "-pix_fmt", "gray", "-"]).stdout, np.uint8)
        if len(x) < (d["alto"] + d["ancho"]) * N:
            return [-1.0] * 4
        x = x[: (d["alto"] + d["ancho"]) * N].reshape(-1, N)
        filas, cols = x[: d["alto"]], x[d["alto"]:]
        return [_franja(cols), _franja(filas), _franja(cols[::-1]), _franja(filas[::-1])]
    if faltan := [t for t in dict.fromkeys(ts) if f"{t:g}" not in ya]:
        with ThreadPoolExecutor(3) as ex:
            nuevas = dict(zip((f"{t:g}" for t in faltan), ex.map(mira, faltan)))
        with _mirando:
            ya.update(nuevas)
            escribe(s, ya)
    return [ya[f"{t:g}"] for t in ts]


def util(p: Path, de: float, a: float) -> list[float] | None:
    """La parte con imagen de un trozo de clip, sin las franjas negras que traiga de fábrica: [x0, y0, x1, y1] de 0 a 1. Nada, si no trae.
    Se mira en segundos redondos: al recortar un poco el plano no hay que volver a mirar."""
    if es_foto(p):
        return None
    paso = 1
    while (a - de) / paso > 5:
        paso *= 2
    ve = _bandas_en(p, [float(t) for t in range(math.ceil((de + 0.05) / paso) * paso, math.ceil(a - 0.05), paso)] or [round((de + a) / 2, 1)])
    lados = []
    for k in range(4):
        sabe = [v[k] for v in ve if v[k] >= 0]
        hay = [x for x in sabe if x]
        lados.append(max(hay) if hay and len(hay) >= 0.6 * len(sabe) and max(hay) < 0.45 else 0.0)
    for i in (0, 1):  # una franja ancha viene con su pareja al otro lado; si no, será parte de la imagen
        x, y = lados[i], lados[i + 2]
        if max(x, y) > 0.04 and abs(x - y) > max(0.02, 0.2 * max(x, y)):
            lados[i], lados[i + 2] = (v if v <= 0.04 else 0.0 for v in (x, y))
    return None if not any(lados) else [round(lados[0], 4), round(lados[1], 4), round(1 - lados[2], 4), round(1 - lados[3], 4)]


def es_foto(p: Path) -> bool:
    return p.suffix.lower() in FOTO


def desde(p: Path, t: float, dura: float | None = None) -> list:
    """Lo que hay que decirle a ffmpeg para que empiece en el segundo `t`. A una foto, nada: en un JPG, hasta un «desde el 0» lo deja sin imagen."""
    return [] if es_foto(p) else ["-ss", f"{max(0, t):.4f}", *(["-t", f"{dura:.4f}"] if dura is not None else [])]


@lru_cache(maxsize=1024)
def _derecha(ruta: str, h: str, donde: str) -> str:
    from PIL import Image, ImageCms, ImageOps
    p, base = Path(ruta), Path(donde) / f"foto_{Path(ruta).stem}_{huella(1, h)}"
    if ya := next((x for x in (Path(f"{base}.jpg"), Path(f"{base}.png")) if x.exists()), None):
        return str(ya)
    Image.MAX_IMAGE_PIXELS = 500_000_000  # las panorámicas del móvil pasan del tope de serie
    if p.suffix.lower() in (".heic", ".heif"):
        try:
            from pi_heif import register_heif_opener
            register_heif_opener()
        except ImportError:
            pass
    try:
        with Image.open(p) as im:
            icc, giro = im.info.get("icc_profile"), im.getexif().get(0x0112, 1)
            perfil = None
            if icc:
                try:
                    perfil = ImageCms.ImageCmsProfile(io.BytesIO(icc))
                    perfil = None if "srgb" in ImageCms.getProfileDescription(perfil).lower() else perfil
                except ImageCms.PyCMSError:
                    perfil = None
            if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif") and im.mode in ("RGB", "RGBA", "L", "LA", "P", "PA", "1") and giro in (None, 0, 1) and not perfil and max(im.size) <= 6000:
                return ruta
            im = ImageOps.exif_transpose(im)
            if im.mode.startswith("I;16"):
                im = Image.fromarray((np.asarray(im, np.uint16) >> 8).astype(np.uint8))
            alfa = im.convert("RGBA").getchannel("A") if im.mode in ("RGBA", "LA", "PA", "P") else None
            if perfil:
                try:
                    im = ImageCms.profileToProfile(im if im.mode in ("RGB", "CMYK", "L") else im.convert("RGB"), perfil, ImageCms.createProfile("sRGB"), outputMode="RGB")
                except ImageCms.PyCMSError:
                    pass
            im = im.convert("RGB")
            if alfa and alfa.getextrema()[0] < 250:
                im.putalpha(alfa)
            im.thumbnail((5000, 5000))
            sale = Path(f"{base}.{'png' if im.mode == 'RGBA' else 'jpg'}")
            sale.parent.mkdir(parents=True, exist_ok=True)
            tmp = a_medias(sale)
            im.info.clear()
            im.save(tmp, **({} if im.mode == "RGBA" else {"quality": 95, "subsampling": 0}))
            acaba(tmp, sale)
            return str(sale)
    except (OSError, SyntaxError, ValueError) as e:
        if p.suffix.lower() in (".heic", ".heif"):
            raise Fallo(dos(f"No sé abrir {p.name}, que es una foto HEIC de iPhone. Guárdala en JPG o, en el iPhone, elige Ajustes › Cámara › Formatos › «Más compatible»",
                            f"I can't open {p.name}, an iPhone HEIC photo. Save it as JPG or, on the iPhone, choose Settings › Camera › Formats › “Most Compatible”")) from e
        raise Fallo(dos(f"{p.name} no se puede abrir: parece que está rota", f"{p.name} can't be opened: it looks damaged")) from e


def derecha(p: Path) -> Path:
    """La foto lista para usar: del derecho, con colores normales y en un formato que abre cualquiera. Los móviles las guardan giradas, en
    HEIC y con colores ampliados. Si ya está bien, es ella misma."""
    return Path(_derecha(str(p), huella_archivo(p), str(sitio().trabajo / "vistas"))) if es_foto(p) else p


def transparente(p: Path) -> bool:
    from PIL import Image
    with Image.open(derecha(p)) as im:
        return im.mode in ("RGBA", "LA", "PA") and im.convert("RGBA").getextrema()[3][0] < 255


# El sonido, cuadrado con el reloj del archivo: si empieza tarde o tiene huecos (grabaciones de pantalla, descargas), se rellenan con silencio.
# Sin esto, todo lo que va detrás se adelanta y los subtítulos no caen con la voz
EN_HORA = "aresample=async=1:min_hard_comp=0.03:first_pts=0"


def sonido(p: Path, de: float = 0, a: float | None = None, sr: int = SR, canales: int = 2, filtros: str = "") -> np.ndarray:
    """Muestras float32 (n, canales). Si el clip no tiene sonido, silencio."""
    dura = (a if a is not None else datos(p)["dura"]) - de
    if not datos(p)["audio"]:
        return np.zeros((int(dura * sr), canales), np.float32)
    orden = ["ffmpeg", "-v", "error", "-ss", f"{max(0, de):.4f}", "-t", f"{dura:.4f}", "-i", p, "-vn", "-af", f"{EN_HORA},{filtros}" if filtros else EN_HORA]
    crudo = corre([*orden, "-ac", canales, "-ar", sr, "-f", "f32le", "-"]).stdout
    return np.frombuffer(crudo, np.float32).reshape(-1, canales).copy()


def pasa(x: np.ndarray, filtros: str, sr: int = SR) -> np.ndarray:
    """Muestras → filtros de ffmpeg → muestras."""
    canales = 1 if x.ndim == 1 else x.shape[1]
    s = np.frombuffer(corre(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", sr, "-ac", canales, "-i", "-", "-af", filtros, "-f", "f32le", "-ac", canales, "-ar", sr, "-"], entrada=np.ascontiguousarray(x, np.float32).tobytes()).stdout, np.float32).copy()
    return s if x.ndim == 1 else s.reshape(-1, canales)


def fotograma(p: Path, t: float, alto: int = 320) -> bytes:
    """Un PNG del segundo t."""
    return corre(["ffmpeg", "-v", "error", *desde(p, t), "-i", p, "-frames:v", 1, "-vf", ",".join([f"scale=-2:{alto}", *colores(p)]), "-f", "image2pipe", "-c:v", "png", "-"]).stdout
