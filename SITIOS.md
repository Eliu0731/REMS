# Dónde aplicar REMS

Búsqueda automática (`buscar_sitios.py`) sobre todos los ríos con nombre de la República Dominicana: tramos de 12 km, GEM-15 reducido a 60 m. **Puntuación** = sinuosidad × que haya a la vez llanura baja (<4 m sobre el río), terrazas (4–40 m) y relieve alto (≥40 m) en 4 km a cada lado × penalización por terreno más bajo que el río (**cero**: costuras del DEM, diques, humedales).
La nota (★ muy bueno · ◐ bueno con recorte · ○ aceptable · ✗ descartar) sale de mirar la vista previa a 60 m de cada tramo, no solo de la puntuación; no se ha comprobado a 15 m salvo el Yaque del Norte.

![candidatos](ejemplos/candidatos.jpg)

![Yaque del Sur y Yuna](ejemplos/yaque_del_sur_y_yuna.jpg)

## Listado (mejores tramos distintos, RD)

| # | Río | Lugar | Coordenadas | Punt. | Cero | Nota |
|---|---|---|---|---|---|---|
| 1 | Río Yaque del Norte | Amina, Mao, Valverde | 19.5506, -70.9696 | 2.06 | 0.04 | ★ Hecho (ejemplo del repo). Cinturón de meandros en llanura limpia, lomas al fondo. |
| 2 | Río San Juan | San Juan de la Maguana, San Juan, San Juan | 18.7825, -71.2382 | 1.88 | 0.06 | ◐ Valle muy ancho y limpio, pero la mitad norte del DEM tiene costuras en abanico: recortar hacia el sur. |
| 3 | Río Yuboa | Piedra Blanca, Piedra Blanca, Monseñor Nouel | 18.8589, -70.3541 | 1.83 | 0.11 | ◐ Cañón con relieve fuerte alrededor de Piedra Blanca; hay huecos y costuras del DEM al este y al norte. |
| 4 | Río Bajabonico | Guananico, Imbert, Puerto Plata | 19.7912, -70.8946 | 1.76 | 0.05 | ★ Valle con meandros entre lomas, limpio. Mejor alternativa al Yaque del Norte. |
| 5 | Río Tocino | Bánica, Bánica, Elías Piña | 19.0534, -71.6716 | 1.75 | 0.05 | ◐ Meandros encajados cerca de la frontera; terreno más bajo que el río en el norte (posible embalse o artefacto). |
| 6 | Río Yaque del Sur | Vicente Noble, Vicente Noble, Barahona | 18.4362, -71.1308 | 1.72 | 0.05 | ◐ Yaque del Sur: valle amplio con relieve. Costura diagonal del DEM al oeste; recortar hacia el este. |
| 7 | Río Boba | Nagua, María Trinidad Sánchez | 19.4313, -70.0243 | 1.70 | 0.07 | ✗ Llanura con mucho terreno por debajo del nivel del río (humedales): se ve manchado. |
| 8 | Río Yásica | Jamao al Norte, Jamao Al Norte, Espaillat | 19.6598, -70.4435 | 1.69 | 0.04 | ★ Meandros sobre la llanura costera frente a lomas con karst: buen contraste. |
| 9 | Río Chacuey | Cotuí, Sánchez Ramírez | 19.0342, -70.0653 | 1.68 | 0.03 | ○ Valles encajados con karst (Los Haitises) al este; el tramo queda disperso. |
| 10 | Río Yonú | Higüey, La Altagracia | 18.7847, -68.6763 | 1.61 | 0.04 | ✗ Llanura baja con mucho terreno bajo el río; poco relieve. |
| 11 | Río Ozama | Don Juan, Yamasá, Monte Plata | 18.7921, -69.9507 | 1.57 | 0.01 | ★ Ozama cerca de Yamasá: meandros claros y limpios, relieve suave. |
| 12 | Río Veragua | Veragua Arriba, Gaspar Hernández, Espaillat | 19.5987, -70.3308 | 1.54 | 0.07 | ○ Meandros hacia la costa; zona baja grande al norte. |
| 13 | Rio Mao | Mao, Mao, Valverde | 19.5098, -71.0848 | 1.46 | 0.06 | sin revisar la vista previa |
| 14 | Río Yaque del Norte | Villa González, Santiago, Santiago | 19.5029, -70.7899 | 1.42 | 0.02 | sin revisar la vista previa |
| 15 | Río Boyá | Monte Plata, Monte Plata, Monte Plata | 18.8582, -69.7555 | 1.42 | 0.08 | sin revisar la vista previa |
| 16 | Río Yuna | Cotuí, Sánchez Ramírez | 18.9416, -70.2723 | 1.39 | 0.02 | ◐ Yuna en Cotuí: valle con relieve fuerte; lo plano del centro parece el embalse de Hatillo (habría que tratarlo como lago). |
| 17 | Río Cuarón | Miches, El Seibo | 18.9385, -68.946 | 1.38 | 0.08 | sin revisar la vista previa |
| 18 | Río Caña | Matayaya, Las Matas De Farfán, San Juan | 18.8604, -71.589 | 1.37 | 0.04 | sin revisar la vista previa |
| 19 | Río Guayubín | Guayubín, Monte Cristi | 19.5883, -71.4044 | 1.35 | 0.03 | sin revisar la vista previa |
| 20 | Río Camú | La Vega, La Vega, La Vega | 19.2375, -70.5354 | 1.34 | 0.09 | sin revisar la vista previa |
| 21 | Río Jima | Sabana del Puerto, Bonao, Monseñor Nouel | 19.0089, -70.4493 | 1.33 | 0.09 | sin revisar la vista previa |
| 22 | Rio Yabon | El Valle, Sabana De La Mar, Hato Mayor | 18.9962, -69.3746 | 1.31 | 0.02 | sin revisar la vista previa |
| 23 | Río Yaque del Sur | Villarpando, San Juan, San Juan | 18.6904, -71.0524 | 1.30 | 0.09 | sin revisar la vista previa |
| 24 | Rio Amina | San José De Las Matas, Santiago | 19.4401, -70.9667 | 1.29 | 0.05 | sin revisar la vista previa |
| 25 | Río Yaque del Norte | Villa Elisa, Guayubín, Monte Cristi | 19.6641, -71.3228 | 1.24 | 0.02 | sin revisar la vista previa |
| 26 | Río Yaguajal | San Ignacio de Sabaneta, San Ignacio De Sabaneta, Santiago Rodriguez | 19.4635, -71.3309 | 1.22 | 0.03 | sin revisar la vista previa |
| 27 | Río Yaque del Sur | Las Yayas De Viajama, Azua | 18.5114, -71.037 | 1.19 | 0.02 | ★ Yaque del Sur en Las Yayas de Viajama (Azua): meandro encajado muy marcado, el más espectacular a la vista aunque la puntuación sea baja. |
| 28 | Río Jura | Peralta, Azua, Azua | 18.5221, -70.8063 | 1.16 | 0.1 | sin revisar la vista previa |
| 29 | Río Nagua | El Factor, El Factor, María Trinidad Sánchez | 19.285, -69.9185 | 1.16 | 0.1 | sin revisar la vista previa |
| 30 | Rio Libon | Restauración, Restauración, Dajabón | 19.2841, -71.7492 | 1.16 | 0.04 | sin revisar la vista previa |
| 31 | Río Cibao | Hato Mayor del Rey, Hato Mayor, Hato Mayor | 18.7836, -69.2134 | 1.15 | 0.08 | sin revisar la vista previa |
| 32 | Río Yubazo | Cambita Garabitos, Cambita Garabitos, San Cristóbal | 18.4486, -70.1843 | 1.14 | 0.07 | sin revisar la vista previa |
| 33 | Río Yaque del Norte | Villa Bisonó, Bisonó, Santiago | 19.5372, -70.8767 | 1.14 | 0.02 | sin revisar la vista previa |
| 34 | Río Duey | Higüey, La Altagracia | 18.6832, -68.7564 | 1.12 | 0.04 | sin revisar la vista previa |
| 35 | Río Yuna | Bonao, Bonao, Monseñor Nouel | 18.953, -70.3582 | 0.91 | 0.03 | ◐ Yuna en Bonao: valle con relieve; abanico de costuras del DEM al oeste, recortar hacia el este. |
| 36 | Río Yuna | Bonao, Monseñor Nouel | 18.7788, -70.4447 | 0.72 | 0.1 | ✗ Yuna al sur de Bonao: área circular sin dato/artefacto; descartado. |

## Yaque del Sur
- **Las Yayas de Viajama (Azua)**, 18.511, -71.037: ★ meandro encajado muy marcado; el más vistoso.
- **Vicente Noble (Barahona)**, 18.436, -71.131: ◐ valle amplio; recortar la costura diagonal del oeste.
- **Villarpando (San Juan)**, 18.690, -71.052: ✗ costuras en bandas y bloques sin dato.

## Yuna
- **Cotuí (Sánchez Ramírez)**, 18.942, -70.272: ◐ valle con relieve fuerte, con el embalse en medio.
- **Bonao (Monseñor Nouel)**, 18.953, -70.358: ◐ valle con relieve; recortar el abanico de costuras del oeste.
- **Bajo Yuna (Villa Riva, Arenoso, Pimentel)**, 19.17, -69.89: ✗ llanura de 0–3 m: el ruido del DEM y las costuras dominan el mapa. Se probó y se descartó.

## Qué hace buena a una zona
Meandros (S ≥ 1,5), valle con 5–60 m de desnivel, lomas detrás para el fondo de la imagen y un DEM sin costuras en el recorte. Las llanuras costeras casi planas (Bajo Yuna, Boba, Yonú) salen manchadas.
