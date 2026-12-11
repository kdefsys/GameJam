# Los Cuatro Talismanes

El encuentro comienza al cruzar el umbral del salón tras abrir los tres sellos. Los maestros se turnan hasta los 10 s y el último turno en curso termina con su recuperación. Los golpes de Yun hacen tambalear a los maestros, que permanecen en pie para la fusión. El farol guarda los sellos. Tras completar u omitir la fusión con Espacio, reintentar coloca a Yun en la entrada del salón frente al Tigre.

[Storyboard de seis paneles](fortress-fusion-storyboard.png) · [Poses de referencia](../assets/concepts/throne-fusion-keys.png)

## Atlas de maestros

Los atlas nuevos están en `assets/sprites/fortress/throne`. Los 20 cuadros de cada maestro ocupan cuatro columnas por cinco filas, en celdas de 80 × 80 px con los pies en (40, 72). Los atlas originales aportan las poses de espera (6 cuadros), desplazamiento (8) e impacto (2). Las fases y anclajes se registran en `assets_loader.py`. El dibujo usa vecino más cercano.

| Fila | Poses | Mei | Shen | Bao |
|---|---|---:|---:|---:|
| 0 | Anticipación | 0,46 s | 0,63 s | 0,72 s |
| 1 | Ejecución | 0,23 s | 0,16 s | 0,25 s |
| 2 | Recuperación | 0,65 s | 0,74 s | 0,97 s |
| 3 | Retroceso | 0,70 s | 0,70 s | 0,70 s |
| 4 | Canalización | 11 cuadros/s | 11 cuadros/s | 11 cuadros/s |

Las filas 0–3 distribuyen sus cuatro poses uniformemente en cada intervalo. El impacto se sostiene durante 0,20 s, dividido en dos poses.

## Atlas de transformación

`tiger_fusion.png` contiene 22 cuadros en seis columnas por cuatro filas. Se leen de izquierda a derecha y de arriba abajo. Las últimas dos celdas están vacías. Las celdas miden 256 × 192 px y se colocan con el anclaje (128, 176) en el punto de aparición del jefe. Las poses miran hacia la izquierda y se reflejan según la posición de Yun. El cuadro 21 coincide con la primera pose de espera del Tigre jugable.

| Cuadro | Inicio (s) | Duración (s) | Cuadro | Inicio (s) | Duración (s) |
|---:|---:|---:|---:|---:|---:|
| 0 | 1,60 | 0,10 | 11 | 2,58 | 0,06 |
| 1 | 1,70 | 0,09 | 12 | 2,64 | 0,06 |
| 2 | 1,79 | 0,09 | 13 | 2,70 | 0,08 |
| 3 | 1,88 | 0,10 | 14 | 2,78 | 0,09 |
| 4 | 1,98 | 0,10 | 15 | 2,87 | 0,11 |
| 5 | 2,08 | 0,10 | 16 | 2,98 | 0,14 |
| 6 | 2,18 | 0,09 | 17 | 3,12 | 0,15 |
| 7 | 2,27 | 0,08 | 18 | 3,27 | 0,13 |
| 8 | 2,35 | 0,08 | 19 | 3,40 | 0,16 |
| 9 | 2,43 | 0,08 | 20 | 3,56 | 0,22 |
| 10 | 2,51 | 0,07 | 21 | 3,78 | 0,22 |

## Capas PNG

| Archivo | Celda (px) | Anclaje (px) | Cuadros y duración |
|---|---:|---:|---|
| `mark_mei.png` | 176 × 12 | (88, 9) | 1, durante los 0,46 s de aviso |
| `mark_bao.png` | 104 × 20 | (52, 15) | 1, durante los 0,72 s de aviso |
| `fusion_stream_0.png`, `_1.png`, `_2.png` | 24 × 20 | (12, 10) | 4 por maestro a 18 cuadros/s, desde 0,70 s hasta la convergencia |
| `fusion_seal.png` | 192 × 48 | (96, 33) | 8 a 12 cuadros/s, hasta 2,70 s |
| `fusion_sparks.png` | 16 × 16 | (8, 8) | 5 variantes, con opacidad animada a lo largo de cada arco |
| `fusion_wave.png` | 384 × 52 | (192, 34) | 8 en los 0,70 s posteriores a la caída |
| `fusion_dust.png` | 96 × 40 | (48, 34) | 8 a 13 cuadros/s al plantar los pies y a 9 cuadros/s tras la caída |
| `fusion_glow.png` | 256 × 176 | (128, 144) | 1, con opacidad animada hasta 2,70 s |

## Audio y relevo jugable

La música de la Fortaleza baja durante el retroceso. La carga empieza a los 0,70 s y se corta a los 1,48 s, 0,12 s antes del primer cuadro de la silueta. El golpe de las patas coincide con el cuadro 13 a los 2,70 s y el rugido con el cuadro 19 a los 3,40 s. Cuando termina la fusión, entra la música del jefe, aparece la barra y Yun recupera el control. El Tigre espera 0,62 s antes de pasar a su lógica de combate.

Si Yun termina cerca del punto de fusión, da unos pasos hacia atrás durante la formación para dejar la transformación a la vista.

Para regenerar los atlas y los dos WAV nuevos, ejecuta `python tools/prepare_throne_assets.py` desde el proyecto con Pygame instalado.
