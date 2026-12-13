"""REMS · Relieve de Elevación sobre el Margen (del río) de Sitios: mapa de «altura sobre el río» en vista oblicua.

    import rems
    rems.generar("Río Yaque del Norte", bbox=(-71.14, 19.44, -70.80, 19.66), escena=(-71.04, 19.46, -70.80, 19.62),
                 subtitulo="Altura sobre el río, entre Mao y Esperanza (Valverde, República Dominicana)")

Pasos: DEM GEM-15 de 15 m (gem15.py) + cauce de OpenStreetMap (OpenFreeMap) -> altura de cada celda sobre el cauce más cercano (HAND euclídeo con el nivel
del agua suavizado a lo largo del río) -> color (azul oscuro = río, crema = terreno alto) -> render de Blender (Cycles) con cámara en perspectiva -> título y leyenda.
"""
import os, sys, json, math, gzip, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
EPSG = 32619                                   # UTM 19N: toda la República Dominicana cae en esta zona
RAMPA = [(0, (8, 28, 64)), (0.22, (20, 66, 122)), (0.45, (66, 142, 168)), (0.64, (150, 190, 184)), (0.82, (186, 186, 168)), (1, (172, 169, 158))]


# ---------------------------------------------------------------- sitios listos y ayudas
SITIOS = {
    "Yaque del Norte · Mao y Esperanza (Valverde)": dict(
        titulo="Río Yaque del Norte", bbox=(-71.14, 19.44, -70.80, 19.66), escena=(-71.04002, 19.44115, -70.79975, 19.63286),
        subtitulo="Altura sobre el río, entre Mao y Esperanza (Valverde, República Dominicana)"),
    "Yaque del Sur · Las Yayas de Viajama (Azua)": dict(
        titulo="Río Yaque del Sur", bbox=(-71.16, 18.43, -70.92, 18.59), escena=(-71.0805, 18.47, -70.9612, 18.59), nombres_rio=["Yaque del Sur"],
        subtitulo="Altura sobre el río en Las Yayas de Viajama (Azua, República Dominicana)", rumbo=30, dist=8000, cabeceo=26, tx=0.40, ty=0.40),
    "Yaque del Sur · Quita Coraza (Azua)": dict(
        titulo="Río Yaque del Sur", bbox=(-71.1552, 18.4091, -70.9847, 18.5447), escena=(-71.1268, 18.4362, -71.0131, 18.5176), nombres_rio=["Yaque del Sur"],
        subtitulo="Altura sobre el río en Quita Coraza (Azua, República Dominicana)", rumbo=20, dist=7800, cabeceo=26, tx=0.5, ty=0.5, exageracion=2.4, el_sol=24),
    "Yaque del Sur · Monte Grande (Azua)": dict(
        titulo="Río Yaque del Sur", bbox=(-71.14, 18.46, -70.94, 18.59), escena=(-71.0795, 18.4949, -71.0039, 18.5537), nombres_rio=["Yaque del Sur"],
        subtitulo="Altura sobre el río en Monte Grande (Azua, República Dominicana)", rumbo=340, dist=5200, cabeceo=28, tx=0.5, ty=0.5, exageracion=2.6, el_sol=24, az_sol=255,
        version="1.1", remuestreo=2, suavizar_rio=0.8),
    "Bajabonico · Imbert y Guananico (Puerto Plata)": dict(
        titulo="Río Bajabonico", bbox=(-71.0, 19.71, -70.78, 19.87), escena=(-70.9828, 19.7587, -70.8568, 19.8252), nombres_rio=["Bajabonico"],
        subtitulo="Altura sobre el río entre Imbert y Guananico (Puerto Plata, República Dominicana)", rumbo=150, dist=7500, cabeceo=26, tx=0.60, ty=0.53),
}


def sitio_personalizado(lat, lon, ancho_km=12, fondo_km=9, rio=None, rumbo=30, titulo=None, subtitulo=""):
    """Parámetros para generar() de una escena centrada en (lat, lon): ancho_km (este-oeste) × fondo_km (norte-sur). rio: fragmento del nombre en OpenStreetMap (None = todos los ríos).
    rumbo: hacia dónde mira la cámara en grados (0 = norte, 90 = este, 180 = sur). El DEM se calcula en la escena más 3 km de margen."""
    kx, ky = 111.32 * math.cos(math.radians(lat)), 110.57
    dx, dy, mx, my = ancho_km / 2 / kx, fondo_km / 2 / ky, 3 / kx, 3 / ky
    return dict(titulo=titulo or (f"Río {rio}" if rio else "Altura sobre el río"), subtitulo=subtitulo or f"Altura sobre el río cerca de {lat:.3f}, {lon:.3f} (República Dominicana)",
                bbox=(lon - dx - mx, lat - dy - my, lon + dx + mx, lat + dy + my), escena=(lon - dx, lat - dy, lon + dx, lat + dy), nombres_rio=[rio] if rio else None,
                rumbo=rumbo, dist=round(0.65 * max(ancho_km, fondo_km) * 1000), cabeceo=26, tx=0.5, ty=0.5)


BLENDER_URL = "https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz"


def instalar_blender(destino="blender_portable"):
    """Descarga Blender 4.2 LTS portable (Linux, ~350 MB) y devuelve la ruta al ejecutable; pásala a generar(blender=...). Útil en Google Colab."""
    import tarfile
    exe = os.path.join(destino, "blender-4.2.3-linux-x64", "blender")
    if os.path.exists(exe): return os.path.abspath(exe)
    os.makedirs(destino, exist_ok=True); tar = os.path.join(destino, "b.tar.xz")
    subprocess.run(["curl", "-sL", "-o", tar, BLENDER_URL], check=True)
    with tarfile.open(tar) as t: t.extractall(destino)
    os.remove(tar); return os.path.abspath(exe)


# ---------------------------------------------------------------- datos
def dem(bbox, trabajo, cs=15, version="1.0"):
    """Lee el GEM-15 (version "1.0" o "1.1") que cubre bbox=(lon0, lat0, lon1, lat1). Devuelve (A, transform) en UTM 19N; NaN = sin dato (el DTM enmascara el agua)."""
    import gem15, rasterio
    from rasterio.windows import from_bounds
    from rasterio.transform import from_origin
    from pyproj import Transformer
    T = Transformer.from_crs(4326, EPSG, always_xy=True); x0, y0 = T.transform(bbox[0], bbox[1]); x1, y1 = T.transform(bbox[2], bbox[3])
    X0, X1, Y0, Y1 = [round(v / cs) * cs for v in (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1))]
    A = None
    for u in gem15.fuentes(bbox, version):
        f = gem15.descargar(u, os.path.join(trabajo, "gem15")); d = rasterio.open(f); w = from_bounds(X0, Y0, X1, Y1, d.transform)
        a = d.read(1, window=w, boundless=True, fill_value=np.nan).astype("float32"); d.close(); os.remove(f)      # la celda pesa ~220 MB: se borra tras recortar
        A = a if A is None else np.where(np.isnan(A), a, A)
    return A, from_origin(X0, Y1, cs, cs)


def _url_base():
    import httpx, re
    r = httpx.get("https://tiles.openfreemap.org/planet", timeout=30, follow_redirects=True).json()
    return re.sub(r"\{z\}.*$", "", r["tiles"][0])


def rios_osm(bbox, nombres=None, z=14):
    """Líneas de río (clase river) de OpenFreeMap dentro de bbox: [(nombre, [(lon, lat), ...])]. nombres: filtra por fragmento del nombre (None = todos)."""
    import httpx
    import mapbox_vector_tile as mvt
    ub = _url_base(); n = 2 ** z; out = []
    tx = lambda lon: int((lon + 180) / 360 * n); ty = lambda lat: int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    def ll(a, b, q):
        X = a * 512 + q[0] / 4096 * 512; Y = (b + 1) * 512 - q[1] / 4096 * 512; N = 512 * n
        return X / N * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / N))))
    filtro = [t.lower() for t in (nombres or [])]
    with httpx.Client(timeout=60, follow_redirects=True) as c:
        for a in range(tx(bbox[0]), tx(bbox[2]) + 1):
            for b in range(ty(bbox[3]), ty(bbox[1]) + 1):
                r = c.get(f"{ub}{z}/{a}/{b}.pbf")
                if r.status_code != 200: continue
                d = r.content
                try: d = gzip.decompress(d)
                except Exception: pass
                for f in mvt.decode(d).get("waterway", {}).get("features", []):
                    p = f["properties"]; nm = p.get("name:es") or p.get("name") or ""
                    if p.get("class") != "river" or (filtro and not any(t in nm.lower() for t in filtro)): continue
                    g = f["geometry"]
                    for l in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]): out.append((nm, [ll(a, b, q) for q in l]))
    return out


# ---------------------------------------------------------------- altura sobre el río
def altura_sobre_rio(A, tr, lineas, sigma=20):
    """HAND euclídeo. A: DEM (NaN = agua/sin dato). lineas: [(nombre, [(lon, lat)])]. Devuelve (hand, z_malla, agua).
    El nivel del agua es la cota mínima de la orilla (7×7) suavizada a lo largo del cauce (sigma celdas); las celdas más bajas que el río quedan en 0."""
    from rasterio import features
    from shapely.geometry import LineString
    from pyproj import Transformer
    from scipy import ndimage as ndi
    H, W = A.shape; T = Transformer.from_crs(4326, EPSG, always_xy=True); sh = []
    for _, pts in lineas:
        xs, ys = T.transform([p[0] for p in pts], [p[1] for p in pts]); sh.append((LineString(list(zip(xs, ys))), 1))
    canal = features.rasterize(sh, out_shape=(H, W), transform=tr, all_touched=True, dtype="uint8").astype(bool)
    canal = ndi.binary_dilation(canal, iterations=1); nan = np.isnan(A)
    agua = (nan & (ndi.distance_transform_edt(~canal) < 12)) | canal
    mn = ndi.minimum_filter(np.where(nan, np.inf, A), size=7); mn = np.where(np.isinf(mn), np.nan, mn)
    zref = np.where(canal, mn, np.nan); ok = canal & ~np.isnan(zref)
    num = ndi.gaussian_filter(np.where(ok, zref, 0).astype("float64"), sigma); den = ndi.gaussian_filter(ok.astype("float64"), sigma)
    zc = np.where(canal & (den > 1e-4), num / np.maximum(den, 1e-9), np.nan)
    _, (ii, jj) = ndi.distance_transform_edt(np.isnan(zc), return_indices=True)
    _, (ai, aj) = ndi.distance_transform_edt(nan, return_indices=True); Af = A[ai, aj]
    hand = Af - zc[ii, jj]; hand = np.where(agua, 0, np.maximum(hand, 0)).astype("float32")
    return hand, np.where(agua, zc[ii, jj], Af).astype("float32"), agua


def color(h, hmax=25, h0=0.4):
    t = np.clip(np.log1p(h / h0) / np.log1p(hmax / h0), 0, 1); o = np.zeros(h.shape + (3,))
    for c in range(3): o[..., c] = np.interp(t, [s[0] for s in RAMPA], [s[1][c] for s in RAMPA])
    return o


# ---------------------------------------------------------------- texturas
TEXTURAS = ("altura", "gris", "hipsometrica", "mixta")
HIPSO = [(0, (86, 110, 84)), (0.18, (140, 156, 102)), (0.38, (190, 176, 118)), (0.58, (176, 140, 98)), (0.78, (196, 184, 170)), (1, (238, 235, 228))]


def textura_color(textura, hc, zc, hmax=25):
    """Color (RGB 0-255, float) de cada celda según la textura: altura (altura sobre el río), gris (solo el relieve, con el cauce en azul),
    hipsometrica (por cota absoluta) o mixta (azul del río hasta ~8 m sobre el cauce y tinte hipsométrico encima)."""
    if textura == "altura": return color(hc, hmax)
    if textura == "gris":
        w = np.exp(-hc / 1.2)[..., None]; base = np.array([200, 197, 187.0]); rio = np.array([20, 66, 122.0])
        return base * (1 - w) + rio * w
    lo, hi = np.percentile(zc, [1, 99]); t = np.clip((zc - lo) / max(hi - lo, 1), 0, 1); o = np.zeros(zc.shape + (3,))
    for c in range(3): o[..., c] = np.interp(t, [q[0] for q in HIPSO], [q[1][c] for q in HIPSO])
    if textura == "hipsometrica": return o
    if textura == "mixta":
        w = np.clip(1 - hc / 8.0, 0, 1)[..., None] ** 1.3
        return o * (1 - w) + color(hc, 8) * w
    raise SystemExit(f"textura desconocida: {textura}. Opciones: {', '.join(TEXTURAS)}")


def remuestrear(a, k, suavizar=0.0):
    """Interpola la malla k veces más fina (spline cúbico) tras un suavizado gaussiano opcional (sigma en celdas originales)."""
    from scipy import ndimage as ndi
    if suavizar: a = ndi.gaussian_filter(a, suavizar)
    return a if k <= 1 else ndi.zoom(a, k, order=3, mode="nearest").astype("float32")


# ---------------------------------------------------------------- imagen final
def _fondo(src, top=(9, 15, 28), hor=(46, 64, 92)):
    im = Image.open(src).convert("RGBA"); W, H = im.size; t = np.linspace(0, 1, H)[:, None, None] ** 0.8
    bg = (np.array(top)[None, None, :] * (1 - t) + np.array(hor)[None, None, :] * t) * np.ones((1, W, 1))
    return Image.alpha_composite(Image.fromarray(bg.astype("uint8"), "RGB").convert("RGBA"), im).convert("RGB")


def _f(n, s): return ImageFont.truetype(os.path.join(AQUI, "fuentes", n), int(s))


def rotular(src, dst, titulo, subtitulo="", creditos="", hmax=25, h0=0.4, textura="altura", rango=None):
    img = _fondo(src); W, H = img.size; u = W / 2400
    a = np.asarray(img).astype("float32"); k = np.clip(1 - np.arange(H) / (330 * u), 0, 1)[:, None, None] ** 1.4 * 0.78
    a = a * (1 - k) + np.array([8, 13, 24], dtype="float32")[None, None, :] * k; img = Image.fromarray(a.astype("uint8")); dr = ImageDraw.Draw(img)
    cl = (238, 235, 226); x = 70 * u; fo = _f("FiraSans-Medium.ttf", 74 * u)
    for ch in titulo.upper(): dr.text((x, 50 * u), ch, font=fo, fill=cl); x += dr.textlength(ch, font=fo) + 7 * u
    dr.text((72 * u, 150 * u), subtitulo, font=_f("FiraSans-Medium.ttf", 27 * u), fill=(200, 208, 218))
    dr.text((72 * u, 192 * u), creditos, font=_f("FiraSans-Regular.ttf", 19 * u), fill=(150, 160, 176))
    bw = 520 * u; x1 = W - 80 * u; x0 = x1 - bw; y0 = 88 * u; gris = (208, 214, 224)
    def barra(rampa, marcas, titulo_leyenda, x_de):
        dr.text((x0, 48 * u), titulo_leyenda, font=_f("FiraSans-Regular.ttf", 21 * u), fill=gris)
        for i in range(int(bw)):
            t = i / (bw - 1); c = tuple(int(np.interp(t, [q[0] for q in rampa], [q[1][j] for q in rampa])) for j in range(3)); dr.line([(x0 + i, y0), (x0 + i, y0 + 16 * u)], fill=c)
        fo = _f("FiraSans-Regular.ttf", 20 * u)
        for v, tx in marcas:
            x = x0 + x_de(v) * bw; w_ = dr.textlength(tx, font=fo); dr.text((min(max(x - w_ / 2, x0), x1 - w_), y0 + 26 * u), tx, font=fo, fill=gris)
            dr.line([(x, y0 + 16 * u), (x, y0 + 22 * u)], fill=gris, width=max(1, int(1.5 * u)))
    pos = lambda h: np.clip(np.log1p(h / h0) / np.log1p(hmax / h0), 0, 1)
    if textura == "altura":
        barra(RAMPA, ((0, "Río"), (3, "3 m"), (10, "10 m"), (hmax, f"{hmax} m +")), "ALTURA SOBRE EL NIVEL DEL RÍO", pos)
    elif textura == "gris":
        dr.text((x0, 48 * u), "RELIEVE SOMBREADO", font=_f("FiraSans-Regular.ttf", 21 * u), fill=gris); dr.text((x0, 80 * u), "El azul marca el cauce del río", font=_f("FiraSans-Regular.ttf", 20 * u), fill=(170, 180, 194))
    else:
        lo, hi = rango or (0, 1)
        barra(HIPSO, ((lo, f"{lo:.0f} m"), ((lo + hi) / 2, f"{(lo + hi) / 2:.0f} m"), (hi, f"{hi:.0f} m")), "ALTURA SOBRE EL NIVEL DEL MAR", lambda v: (v - lo) / max(hi - lo, 1))
        if textura == "mixta": dr.text((x0, y0 + 56 * u), "En azul: hasta 8 m sobre el río", font=_f("FiraSans-Regular.ttf", 20 * u), fill=(170, 200, 226))
    img.save(dst, quality=93); return dst


# ---------------------------------------------------------------- todo junto
def generar(titulo, bbox, escena=None, salida=None, trabajo="trabajo_rems", nombres_rio=None, blender="bpy", hmax=25,
            exageracion=3.5, sol=3.6, ambiente=0.22, az_sol=318, el_sol=16, rumbo=186, cabeceo=24, dist=10000, lente=28, tx=0.45, ty=0.52, tz=120,
            ancho=2400, alto=1350, muestras=40, desvanecer=0.14, subtitulo="", creditos="GEM-15 DTM 15 m (Google)  ·  trazado de rayos en Blender  ·  cauce de OpenStreetMap  ·  Claude",
            reutilizar=True, mostrar=False, version="1.0", remuestreo=1, suavizar=0.0, suavizar_rio=0.0, textura="altura", detalle=0.0):
    """Genera la imagen. bbox=(lon0, lat0, lon1, lat1): zona donde se calcula la altura sobre el río (incluye el río). escena: recorte (mismo formato) que se renderiza
    (por defecto, todo bbox); conviene dejar fuera costuras del DEM o zonas más bajas que el río. nombres_rio: fragmentos de nombre para limitar los ríos (None = todos).
    Cámara: rumbo (° hacia donde mira; 186 = hacia el sur), cabeceo (° bajo la horizontal), dist (m al punto de mira), tx/ty (punto de mira, fracción de la escena; ty crece al norte),
    exageracion (vertical), az_sol/el_sol (° del sol). desvanecer: fracción de la escena que se difumina hacia el horizonte.
    Calidad del relieve: version del DTM GEM-15 ("1.0" o "1.1"); remuestreo (2, 3…) = malla k veces más fina con spline cúbico; suavizar = sigma (celdas) del filtro gaussiano previo a relieve y color; suavizar_rio = sigma (celdas) solo para el color (quita los dientes de sierra del cauce rasterizado);
    detalle (0–1) = relieve fino procedural que se suma a la normal (cosmético, no son datos). Textura: "altura", "gris", "hipsometrica" o "mixta"."""
    from pyproj import Transformer
    os.makedirs(trabajo, exist_ok=True); salida = salida or f"{titulo.lower().replace(' ', '_')}.jpg"
    ca, mp = os.path.join(trabajo, "dem.npy"), os.path.join(trabajo, "meta.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    if reutilizar and os.path.exists(ca) and meta.get("bbox") == [round(v, 6) for v in bbox] and meta.get("version", "1.0") == str(version):      # el DEM en caché solo vale si es de este mismo bbox
        A = np.load(ca); from rasterio.transform import from_origin; tr = from_origin(meta["X0Y1"][0], meta["X0Y1"][1], 15, 15)
    else:
        A, tr = dem(bbox, trabajo, version=str(version)); np.save(ca, A); json.dump({"X0Y1": [tr.c, tr.f], "bbox": [round(v, 6) for v in bbox], "version": str(version)}, open(mp, "w"))
    lineas = rios_osm(bbox, nombres_rio); print(f"DEM {A.shape}, {len(lineas)} líneas de río")
    if not lineas: raise SystemExit(f"No encontré ningún río{' con ' + str(nombres_rio) if nombres_rio else ''} dentro de la zona. Revisa el nombre (OpenStreetMap suele escribirlo «Río Nombre») o déjalo vacío para usar todos los ríos.")
    hand, z, agua = altura_sobre_rio(A, tr, lineas)
    j0, j1, i0, i1 = 0, A.shape[1], 0, A.shape[0]
    if escena:
        T = Transformer.from_crs(4326, EPSG, always_xy=True); xa, ya = T.transform(escena[0], escena[1]); xb, yb = T.transform(escena[2], escena[3])
        j0, j1 = int((min(xa, xb) - tr.c) / 15), int((max(xa, xb) - tr.c) / 15); i0, i1 = int((tr.f - max(ya, yb)) / 15), int((tr.f - min(ya, yb)) / 15)
        j0, i0 = max(j0, 0), max(i0, 0); j1, i1 = min(j1, A.shape[1]), min(i1, A.shape[0])
    hc, zc = hand[i0:i1, j0:j1], z[i0:i1, j0:j1]
    if suavizar_rio:
        from scipy import ndimage as ndi; hc = ndi.gaussian_filter(hc, suavizar_rio)
    if remuestreo > 1 or suavizar: hc, zc = np.maximum(remuestrear(hc, remuestreo, suavizar), 0), remuestrear(zc, remuestreo, suavizar)
    h, w = hc.shape
    alfa = np.ones((h, w)); f = max(1, int(desvanecer * h)); g = max(1, int(0.03 * w))
    alfa[:f] = np.linspace(0, 1, f)[:, None] ** 1.6; alfa[-f:] = np.minimum(alfa[-f:], np.linspace(1, 0, f)[:, None] ** 1.6)
    alfa[:, :g] *= np.linspace(0, 1, g)[None, :]; alfa[:, -g:] *= np.linspace(1, 0, g)[None, :]
    Image.fromarray(np.dstack([textura_color(textura, hc, zc, hmax).clip(0, 255).astype("uint8"), (alfa * 255).astype("uint8")]), "RGBA").save(os.path.join(trabajo, "albedo.png")); np.save(os.path.join(trabajo, "z_crop.npy"), zc)
    P = dict(carpeta=os.path.abspath(trabajo), exageracion=exageracion, sol=sol, ambiente=ambiente, az=az_sol, el=el_sol, sol_ang=3, tx=tx, ty=ty, tz=tz, rumbo=rumbo, cabeceo=cabeceo,
             dist=dist, lente=lente, ancho=ancho, alto=alto, muestras=muestras, cs=15.0 / max(int(remuestreo), 1), detalle=detalle, salida=os.path.abspath(os.path.join(trabajo, "render.png")))
    pj = os.path.join(trabajo, "params.json"); json.dump(P, open(pj, "w")); script = os.path.join(AQUI, "render_oblicuo_bl.py")
    cmd = [sys.executable, script, pj] if blender == "bpy" else [blender, "-b", "-P", script, "--", pj]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if "RENDER OK" not in r.stdout: raise SystemExit("falló el render de Blender:\n" + (r.stdout + r.stderr)[-1500:])
    rotular(P["salida"], salida, titulo, subtitulo, creditos, hmax, textura=textura, rango=tuple(np.percentile(zc, [1, 99]))); print("listo:", salida)
    if mostrar:
        from IPython.display import Image as _I, display; display(_I(salida))
    return salida
