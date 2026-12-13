# REMS

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Eliu0731/REMS/blob/main/rems_colab.ipynb)

Mapa de **altura sobre el río** en vista oblicua para la República Dominicana: el relieve flota sobre un cielo azul oscuro y se tiñe según los metros que hay sobre el cauce más cercano
(azul oscuro = el río, crema = terreno alto). Se calcula con el DTM de 15 m de Google (GEM-15) y el cauce de OpenStreetMap, y se renderiza con Blender (Cycles).

![Río Yaque del Norte](ejemplos/yaque_del_norte.jpg)

Más ejemplos (mismos parámetros, solo cambian `bbox`, `escena` y la cámara):

![Río Yaque del Sur en Las Yayas de Viajama](ejemplos/yaque_del_sur_las_yayas.jpg)
`rems.generar("Río Yaque del Sur", bbox=(-71.16, 18.43, -70.92, 18.59), escena=(-71.0805, 18.47, -70.9612, 18.59), nombres_rio=["Yaque del Sur"], rumbo=30, dist=8000, cabeceo=26, tx=0.40, ty=0.40)`

![Río Yaque del Sur en Quita Coraza](ejemplos/yaque_del_sur_quita_coraza.jpg)
`rems.generar(**rems.SITIOS["Yaque del Sur · Quita Coraza (Azua)"])` (centrado en 18.4769, -71.0699; escena de 12 × 9 km, `rumbo=20`, exageración vertical 2.4 y sol a 24°)

![Río Bajabonico](ejemplos/bajabonico.jpg)
`rems.generar("Río Bajabonico", bbox=(-71.0, 19.71, -70.78, 19.87), escena=(-70.9828, 19.7587, -70.8568, 19.8252), nombres_rio=["Bajabonico"], rumbo=150, dist=7500, cabeceo=26, tx=0.60, ty=0.53)`

![Río Yaque del Sur en Monte Grande](ejemplos/monte_grande_altura.jpg)
`rems.generar(**rems.SITIOS["Yaque del Sur · Monte Grande (Azua)"])` (meandro en 18.5243, -71.0417; relieve v1.1, malla ×2, cauce suavizado)

## Calidad del relieve y texturas
Probado en Monte Grande (escena de 8 × 6.5 km, cámara a 5 km). Todo se activa con parámetros de `rems.generar` (y en el Colab con los campos del formulario).

| Opción | Qué hace | Resultado en la prueba |
|---|---|---|
| `version="1.1"` | DTM GEM-15 v1.1 (SAR + GEDI, sin franjas de órbita) en lugar de la v1.0 | Llanura de inundación más limpia, menos moteado. Queda unos 2.6 m más baja en promedio; las costuras en bloque siguen. **Recomendado** |
| `remuestreo=2` | Malla de 7.5 m con spline cúbico | Normales más suaves al acercar la cámara; no añade datos. **Recomendado de cerca** |
| `suavizar_rio=0.8` | Gaussiano solo sobre el color | Quita los dientes de sierra del cauce rasterizado. **Recomendado** (1.4 ya desenfoca) |
| `suavizar=0.7` | Gaussiano sobre relieve y color | Pierde detalle sin ganar limpieza. No recomendado |
| `detalle=0.6` | Relieve fino procedural en la normal | Casi imperceptible a esta distancia; es cosmético, no son datos |
| `textura="altura"` | Color por altura sobre el río | Estilo del proyecto |
| `textura="mixta"` | Azul hasta 8 m sobre el río y tinte por altitud encima | Muestra río y relieve a la vez |
| `textura="gris"` | Relieve crema con el cauce en azul | Máximo detalle de forma |
| `textura="hipsometrica"` | Color por altitud | El río se pierde; útil sin cauce |
| Imagen satelital (Sentinel-2) | Sin implementar | Las escenas son accesibles, queda pendiente |

Fuentes que revisé: LiDAR nacional de República Dominicana: hay un plan de vuelos en preparación y no encontré datos públicos aún. Copernicus GLO-30 (30 m) es accesible, pero tiene la mitad de resolución que GEM-15 y no lo probé.

## Uso en Colab
Abre `rems_colab.ipynb` con el botón de arriba: eliges el sitio en una lista (o pones tus coordenadas), la resolución y las muestras, y descargas la imagen. Instala Blender 4.2 portable en la sesión (`rems.instalar_blender()`); no necesita GPU. Un borrador de 960×540 tarda unos 15 s; el render completo (2400×1350, 40 muestras), unos 3 min.

## Uso en Python
```python
import rems
rems.generar(
    "Río Yaque del Norte",
    bbox=(-71.14, 19.44, -70.80, 19.66),               # zona donde se calcula la altura (debe incluir el río)
    escena=(-71.04002, 19.44115, -70.79975, 19.63286),  # recorte que se renderiza (deja fuera costuras o zonas más bajas que el río)
    subtitulo="Altura sobre el río, entre Mao y Esperanza (Valverde, República Dominicana)",
)
```
Deja un JPG de 2400×1350. Con `ancho=960, alto=540, muestras=8` sale un borrador en segundos. El DEM se baja por celdas de 1° (~220 MB), se recorta y se borra.

Parámetros útiles: `nombres_rio` (limita los ríos por fragmento del nombre), `hmax` (m donde termina la escala, 25), `exageracion` (vertical, 3,5), `rumbo` / `cabeceo` / `dist` / `lente` / `tx` / `ty` (cámara),
`az_sol` / `el_sol` (luz), `desvanecer` (difuminado hacia el horizonte), `blender` (`"bpy"` usa el módulo de pip; o la ruta a un ejecutable de Blender).
La cámara por defecto mira hacia el sur (`rumbo=186`): pon el río al norte del punto de mira. Para mirar al norte usa `rumbo` ≈ 10 y baja `ty`.

## Dónde aplicarlo
[`SITIOS.md`](SITIOS.md) tiene el listado de tramos candidatos del país con su evaluación (incluye Yaque del Sur y Yuna). `sitios.csv` trae las 232 ventanas puntuadas.
Para repetir la búsqueda: `python buscar_sitios.py` (unos 15 min; baja y borra cada celda del GEM-15).

![candidatos](ejemplos/candidatos.jpg)

## Cómo se calcula
1. DEM GEM-15 (15 m, terreno desnudo, EGM96). El DTM enmascara el agua: esos huecos son el río.
2. Cauce: ríos de OpenFreeMap (z14) rasterizados. El nivel del agua es la cota mínima de la orilla (7×7 celdas) suavizada a lo largo del cauce.
3. Altura sobre el río = cota − nivel del agua del cauce más cercano (distancia euclídea). Lo que queda más bajo que el río se pone en 0.
4. Color con escala logarítmica (0 → `hmax`), textura sobre una malla de 15 m con exageración vertical, sol bajo, render Cycles con fondo transparente, cielo y rótulos con Pillow.

## Límites
- Las costuras entre celdas del GEM-15 y los bloques sin dato salen como manchas de azul oscuro: hay que recortar la escena. En llanuras casi planas (Bajo Yuna, Boba, Yonú) el ruido del DEM domina.
- Es una altura sobre el cauce más cercano, no una simulación de inundación; no tiene en cuenta caudales, diques ni pendiente del río.
- Solo la zona UTM 19N (toda la RD). Los nombres de río y su geometría vienen de OpenStreetMap y pueden tener huecos.
- Datos: GEM-15 DTM © Google (CC BY 4.0), OpenStreetMap, límites del IGN (DPA), GeoNames. Fuentes: Fira Sans (OFL).
