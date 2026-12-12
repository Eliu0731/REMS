"""Busca en toda la República Dominicana los tramos de río más adecuados para el mapa de «altura sobre el río» (rems.py).

    python buscar_sitios.py            # tarda ~15 min la primera vez; deja sitios.csv, sitios.md y candidatos.jpg en la carpeta de trabajo

1) mosaico: GEM-15 reducido a 60 m (baja cada celda de 1°, la recorta y la borra: nunca hay más de ~220 MB en disco);
2) ríos con nombre de OpenFreeMap (z12) de todo el país;
3) ventanas de 12 km a lo largo de cada río; puntúa sinuosidad (S) y relieve del valle en 4 km: fracción baja (<4 m sobre el río), media (4-40 m) y alta (≥40 m);
   «cero» = fracción de terreno más bajo que el río (costuras del DEM, diques naturales, deltas): penaliza los sitios con artefactos.
"""
import os, sys, json, math, gzip, re, unicodedata, concurrent.futures as cf
import numpy as np
RES = 60; X0, X1, Y0, Y1 = 180000, 560000, 1900000, 2250000
BBOX_RD = (-72.1, 17.4, -68.3, 20.1)


def _norm(t):
    t = unicodedata.normalize("NFD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", "", t).replace("rio ", "").strip()


def mosaico(trabajo):
    import rasterio, gem15
    from rasterio.enums import Resampling
    NX, NY = (X1 - X0) // RES, (Y1 - Y0) // RES; M = np.full((NY, NX), np.nan, np.float32)
    for g, c in gem15.celdas(BBOX_RD):
        try: f = gem15.descargar(gem15.url_dtm(g, c), os.path.join(trabajo, "celdas"))
        except Exception as e: print("  sin celda", c, repr(e)[:50]); continue
        d = rasterio.open(f); st = RES // 15
        a = d.read(1, out_shape=(d.height // st, d.width // st), resampling=Resampling.nearest).astype("float32"); l, b, r, t = d.bounds
        j0 = int(round((l - X0) / RES)); i0 = int(round((Y1 - t) / RES)); ii0, jj0 = max(i0, 0), max(j0, 0); ii1, jj1 = min(i0 + a.shape[0], NY), min(j0 + a.shape[1], NX)
        if ii1 > ii0 and jj1 > jj0:
            sub = a[ii0 - i0:ii1 - i0, jj0 - j0:jj1 - j0]; cur = M[ii0:ii1, jj0:jj1]; M[ii0:ii1, jj0:jj1] = np.where(np.isnan(cur), sub, cur)
        d.close(); os.remove(f); print("  celda", c, "ok", flush=True)
    return M


def rios_pais(z=12):
    import httpx, mapbox_vector_tile as mvt, rems
    ub = rems._url_base(); n = 2 ** z
    tx = lambda lon: int((lon + 180) / 360 * n); ty = lambda lat: int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    def ll(a, b, q):
        X = a * 512 + q[0] / 4096 * 512; Y = (b + 1) * 512 - q[1] / 4096 * 512; N = 512 * n
        return X / N * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / N))))
    tiles = [(a, b) for a in range(tx(BBOX_RD[0]), tx(BBOX_RD[2]) + 1) for b in range(ty(BBOX_RD[3]), ty(BBOX_RD[1]) + 1)]
    def get(ab):
        a, b = ab
        for _ in range(3):
            try:
                r = httpx.get(f"{ub}{z}/{a}/{b}.pbf", timeout=60, follow_redirects=True)
                if r.status_code != 200: return []
                d = r.content
                try: d = gzip.decompress(d)
                except Exception: pass
                out = []
                for f in mvt.decode(d).get("waterway", {}).get("features", []):
                    p = f["properties"]; nm = p.get("name:es") or p.get("name")
                    if p.get("class") != "river" or not nm: continue
                    g = f["geometry"]
                    for l in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]): out.append((re.sub(r"\s*\(.*?\)\s*", " ", str(nm)).strip(), [ll(a, b, q) for q in l]))
                return out
            except Exception: pass
        return []
    rios = {}
    with cf.ThreadPoolExecutor(8) as ex:
        for res in ex.map(get, tiles):
            for nm, l in res: rios.setdefault(nm, []).append(l)
    return rios


def ventanas(M, rios, carpeta_datos=".", LW=12000, STEP=3000, Smin=1.15):
    from shapely.geometry import LineString, Point
    from shapely.ops import linemerge, unary_union, substring
    from shapely.strtree import STRtree
    from pyproj import Transformer
    from rasterio import features
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi
    from pyogrio import read_dataframe
    import rotulos as rt
    AQUI = os.path.dirname(os.path.abspath(__file__)); NY, NX = M.shape
    T = Transformer.from_crs(4326, 32619, always_xy=True); Ti = Transformer.from_crs(32619, 4326, always_xy=True)
    pr = read_dataframe(os.path.join(AQUI, "datos", "provincias.gpkg")); mu = read_dataframe(os.path.join(AQUI, "datos", "municipios.gpkg"))
    dr = unary_union(pr.geometry.values).buffer(2000)
    gn = rt.geonames(carpeta_datos); pob = [(r[1], float(r[4]), float(r[5]), int(r[14] or 0)) for r in gn if r[6] == "P"]
    pxy = np.array([T.transform(p[2], p[1]) for p in pob]); ppop = np.array([p[3] for p in pob])
    por = {}
    for nm, ls in rios.items(): por.setdefault(_norm(nm), (nm, []))[1].extend(ls)
    res = []
    for k, (nm, ls) in por.items():
        sh = []
        for l in ls:
            xs, ys = T.transform([p[0] for p in l], [p[1] for p in l])
            if len(xs) > 1: sh.append(LineString(zip(xs, ys)))
        u = unary_union(sh)
        if u.geom_type == "LineString": piezas = [u]
        else:
            try: m = linemerge(u); piezas = list(m.geoms) if m.geom_type == "MultiLineString" else [m]
            except Exception: piezas = [g for g in getattr(u, "geoms", [u]) if g.geom_type == "LineString"]
        for pz in piezas:
            if pz.length < LW: continue
            for s0 in np.arange(0, pz.length - LW + 1, STEP):
                w = substring(pz, s0, s0 + LW); c = np.array(w.coords); S = w.length / max(math.hypot(*(c[-1] - c[0])), 1)
                if S < Smin: continue
                cx, cy = w.centroid.x, w.centroid.y
                if not dr.contains(Point(cx, cy)): continue
                bx = w.bounds; pad = 4500; j0, j1 = int((bx[0] - pad - X0) / RES), int((bx[2] + pad - X0) / RES); i0, i1 = int((Y1 - bx[3] - pad) / RES), int((Y1 - bx[1] + pad) / RES)
                if i0 < 0 or j0 < 0 or i1 >= NY or j1 >= NX: continue
                D = M[i0:i1, j0:j1]
                if np.isnan(D).mean() > 0.08: continue
                tr = from_origin(X0 + j0 * RES, Y1 - i0 * RES, RES, RES)
                ch = features.rasterize([(w, 1)], out_shape=D.shape, transform=tr, all_touched=True, dtype="uint8").astype(bool)
                Df = np.where(np.isnan(D), np.nanmedian(D), D); zr = np.where(ch, ndi.minimum_filter(Df, 3), np.nan)
                num = ndi.gaussian_filter(np.where(ch, zr, 0).astype("float64"), 6); den = ndi.gaussian_filter(ch.astype("float64"), 6)
                zs = np.where(ch, num / np.maximum(den, 1e-9), np.nan); dist, (ii, jj) = ndi.distance_transform_edt(~ch, return_indices=True)
                h = Df - zs[ii, jj]; zone = dist * RES <= 4000; hv = h[zone]
                fl = (hv < 4).mean(); fm = ((hv >= 4) & (hv < 40)).mean(); fh = (hv >= 40).mean(); cero = ((h <= 0.3) & (dist * RES > 800) & zone).mean()
                sc = min(S, 2.2) * min(fl / 0.15, 1) * min(fm / 0.20, 1) * min(fh / 0.20, 1) * (1 - min(cero, 0.4) * 1.5)
                d2 = np.hypot(pxy[:, 0] - cx, pxy[:, 1] - cy); cand = np.where((d2 < 9000) & (ppop >= 500))[0]
                p_ = Point(cx, cy); pn = pr[pr.geometry.contains(p_)]; mn = mu[mu.geometry.contains(p_)]; lo, la = Ti.transform(cx, cy)
                res.append(dict(rio=nm, S=round(S, 2), bajo=round(fl, 2), medio=round(fm, 2), alto=round(fh, 2), cero=round(cero, 2), p95=round(float(np.percentile(hv, 95))), score=round(sc, 3),
                                lat=round(la, 4), lon=round(lo, 4), cerca=pob[cand[np.argmin(d2[cand])]][0] if len(cand) else "", mun=str(mn["TOPO2"].iloc[0]) if len(mn) else "",
                                prov=str(pn["TOPONIMIA"].iloc[0]).title() if len(pn) else "", cx=cx, cy=cy))
    res.sort(key=lambda r: -r["score"]); return res


def main(trabajo="trabajo_sitios"):
    os.makedirs(trabajo, exist_ok=True); f = os.path.join(trabajo, "mosaico60.npy")
    M = np.load(f) if os.path.exists(f) else mosaico(trabajo)
    if not os.path.exists(f): np.save(f, M)
    f2 = os.path.join(trabajo, "rios_pais.json")
    rios = json.load(open(f2)) if os.path.exists(f2) else rios_pais()
    json.dump(rios, open(f2, "w"))
    res = ventanas(M, rios, trabajo); json.dump(res, open(os.path.join(trabajo, "ranking.json"), "w"), ensure_ascii=False)
    import csv
    with open(os.path.join(trabajo, "sitios.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["puntuacion", "rio", "provincia", "municipio", "cerca_de", "lat", "lon", "sinuosidad", "bajo", "medio", "alto", "cero", "p95_m"])
        for r in res: w.writerow([r["score"], r["rio"], r["prov"], r["mun"], r["cerca"], r["lat"], r["lon"], r["S"], r["bajo"], r["medio"], r["alto"], r["cero"], r["p95"]])
    print(len(res), "ventanas ->", os.path.join(trabajo, "sitios.csv"))


if __name__ == "__main__":
    main(*sys.argv[1:2])
