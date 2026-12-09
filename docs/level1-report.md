# Nivel 1 — Bosque de bambú

Revisión del 9 de diciembre de 2026. Solo el bosque está implementado como escena
jugable en este repositorio. Se conservaron los cambios locales encontrados al
inicio; este informe describe la mejora sobre ese estado, no sobre el último commit.

## Diagnóstico inicial y plan

Python/Pygame, 640×360 internos, simulación fija a 120 Hz y presentación a 60 FPS.
`main.py` coordina entrada y bucle; `levels.py` contiene geometría, cámara,
checkpoints y dibujo; `player.py` controla Yun; `enemies.py` contiene las máquinas
de estados; `combat.py` resuelve espada/proyectiles y feedback; `ui.py` dibuja HUD
y menús; `assets_loader.py` valida, recorta y almacena sprites/audio en caché.
`forest_balance.py` centraliza los parámetros del bosque. Sin dependencias nuevas.

El mapa encontrado medía 9984 px, con 30 tropas y capitán. Su recorrido automático
documentado duraba 87,78 s: entradas a tramos en 0 / 10,09 / 32,81 / 68,46 s,
vida mínima 1/5. El recorrido sin combate a 160 px/s sería de unos 62 s. Las
63 pruebas iniciales pasaban: las carencias principales eran de diseño.

| Prioridad | Problema | Mejora aplicada |
|---|---|---|
| Crítico | Bambú obligatorio a X176 y soldados desde X704 adelantaban espada/combate al aprendizaje del Conejo. | Claro sin enemigos ni barreras que exijan espada; salto largo con dash antes del primer soldado. |
| Importante | Un único checkpoint, ninguna cobertura física y escuadras mixtas antes de practicar devolución aislada. | Dos faroles, siete coberturas y presentación gradual de arqueros. |
| Importante | Las fases del capitán solo cambiaban una etiqueta; escolta añadía presión y se mostraban dos barras. | Jefe solo, patrón diferenciado por fase, una barra y ventanas de castigo. |
| Importante | Panorama único, pocos props y ausencia de música ambiental. | Capas transparentes conservando el panorama, rastro de escolta y ambiente local. |
| Menor | Cierre sin confirmar explícitamente el destino del transporte; faltaban medidas reproducibles del jefe. | Viñeta omitible hacia el mercado y medición del combate. |

Se mantuvieron la historia aprobada, el Conejo desde el inicio, la física y las
habilidades de Yun. No hay reloj de derrota, poderes nuevos, sellos ni personajes
ajenos a soldados, arqueros y capitán. No existe selector de dificultad y no se añadió.

## Mapa y encuentros

| Sección | Coordenadas X | Diseño y amenazas |
|---|---|---|
| Claro inicial | 0–1664 | Movimiento, salto, tres huecos cortos, recompensa opcional en la primera plataforma. Cero enemigos. |
| Senda densa | 1664–4096 | Hueco de 144 px que requiere salto + Conejo, desniveles, tocones, plataformas altas y cintas caídas. Cero enemigos. |
| Espada | 4096–8192 | Bambú cortable; recluta lento, pareja y cuatro tríos (uno con escudo): quince enemigos. |
| Arqueros | 8192–12288 | Primer checkpoint; arquero solo, pareja mixta en altura, trío mixto, dos arqueros alternados y tres tríos mixtos: diecisiete enemigos. Siete coberturas de 32×48 y tres perchas. |
| Arena | 12288–13136 | Segundo checkpoint antes de entrar; capitán solo, limitado a su arena. |
| Salida | 13136–13280 | Se abre al vencer al capitán; muestra que el transporte va al mercado, camino de la fortaleza. Enter omite el cierre. |

Huellas y marcas de ruedas guían hacia la derecha. Rocas con cintas, tocones,
faroles abandonados y una carreta refuerzan la persecución. Se conserva el brote
opcional preexistente (+1 vida máxima, cura uno y +30 Chi), sin crear otra habilidad.
Las provisiones caídas de la escolta en X10786 restauran hasta tres segmentos de
vida y 30 Chi, una vez por intento. Compensan el aumento de tropas sin incrementar
la vida máxima. Los faroles restauran vida/Chi y guardan posiciones, salud, IA, bambú y recompensas.
R restaura el último estado guardado y elimina proyectiles/partículas del intento.

Máximo tres miembros por escuadra; solo la escuadra más cercana presiona y hay
una preparación/ataque de tropas a la vez. Las flechas en vuelo conservan su
trayectoria y tiempo de vida. Los arqueros en pareja empiezan desfasados 0,60 s y comparten
turnos. El soldado mantiene su dirección al anunciar el golpe y la puntería de
arqueros se fija 0,20 s antes del disparo. Todas las variantes conservan avisos.

El capitán alterna embestida, guardia y tiro. A media vida cambia de una flecha a
tres y reduce la recuperación. Espada/Chi castigan aperturas; durante ataques
comprometidos protege el cuerpo. Las flechas devueltas interrumpen y abren la
postura; un remate puede romper la guardia. La espada normal no reinicia la
recuperación. Su barra única indica fase 1/2 o 2/2.

## Arte reutilizado y nuevos recursos

Reutilizados: panorama de montañas/bambú; animaciones de Yun de reposo, carrera,
salto, espada, Chi, daño y derrota; lanceros, escudos y arqueros; bambú cortable;
flechas, Chi, corte y estela del Conejo; HUD e impactos/partículas existentes.
El capitán reutiliza el atlas del soldado con escudo. No se procesaron los atlas
de otros jefes ni conceptos originales.

Generador reproducible: `tools/generate_forest_assets.py`, solo Pygame/biblioteca
estándar. Inventario con dimensiones y SHA-256: `assets/forest_manifest.json`.

| Archivo nuevo | Uso |
|---|---|
| `assets/backgrounds/forest/far.png` | Niebla y luz filtrada RGBA, 1280×360, factor 0,12. |
| `assets/backgrounds/forest/mid.png` | Bambú tenue RGBA, 1280×360, factor 0,55. |
| `assets/backgrounds/forest/foreground.png` | Vegetación en bordes RGBA, 1280×360, factor 1,15. |
| `assets/sprites/tiles/forest_tiles.png` | Atlas 256×256, celdas de 16 px; tierra variada y pasarelas de bambú. |
| `assets/sprites/props/forest_cover.png` | Cobertura de bambú atado, RGBA 32×48, coincide con la colisión. |
| `assets/sprites/props/forest_story.png` | Cuatro props RGBA de 96×48: roca/cinta, tocón, farol roto y carreta. |
| `assets/ui/forest_outro.png` | Viñeta de carreta hacia el mercado, 256×64. |
| `assets/audio/music/forest_ambience.wav` | Ambiente de viento/tonos suaves, mono, 22050 Hz, 12 s en bucle. |

Ninguno de los ocho es un placeholder. La viñeta y los props usan pixel art
procedural sencillo. Se mantienen los fallbacks ya existentes de pose `yun.dash`
(carrera + estela), farol de checkpoint, impacto, hojas y parte del HUD; sustituirlos
por arte dibujado es opcional. No se generaron sprites de otras habilidades.
Si existe `forest.ogg`, mantiene prioridad sobre el ambiente nuevo. Los efectos
de espada, dash, golpe y devolución conservan la síntesis local cuando falta WAV.

## Balance para afinar

| Parámetro | Valor final |
|---|---|
| Yun: vida / velocidad | 5 / 160 px/s; brote opcional eleva vida máxima a 6. |
| Conejo | 360 px/s × 0,16 s; 0,65 s de cooldown; 0,10 s de invulnerabilidad. No consume Chi. |
| Espada / Chi / devolución | 18–18–30 / 10 / 30 de daño. |
| Chi | Máximo 100, coste 6, intervalo 0,20 s; regeneración 12/s tras 1,2 s. Espada +3, devolución +8. |
| Tropas: vida | Lancero 36, arquero 24, escudo 90. |
| Ataques enemigos | 1 de daño; Yun conserva 0,9 s de invulnerabilidad tras daño. |
| Soldado normal | Velocidad 96; aviso 0,46 s; recuperación base 0,52 s / agresividad 1,12. |
| Recluta inicial | Velocidad 80; aviso 0,60 s; recuperación base 0,70 s. |
| Soldado con escudo | Velocidad 72; aviso 0,62 s; recuperación base 0,72 s. |
| Arquero | Aviso 0,65 s; recuperación base 0,82 s / 1,10; flecha 310 px/s, vida útil 3 s. |
| Capitán | 630 de vida, 1 de daño. Vida calibrada mediante recorrido para pelea de unos 21 s. |
| Embestida | Aviso 0,72 s; velocidad 340; duración 0,40 s. |
| Guardia / postura rota | 0,52 s / 1,40 s. |
| Tiro del capitán | Aviso 0,85 s; una flecha en fase 1, tres cada 0,24 s en fase 2. |
| Recuperación del capitán | 1,05 s en fase 1; 0,85 s en fase 2. |
| Encuentros por tramo | 0 / 15 / 17 / 1; 33 enemigos en total, frente a 31 al inicio. |

IA/colocación están en `forest_balance.py`; variantes en `Level._make_encounters`.
No se cambiaron el daño, la velocidad o los cooldowns del jugador.

## Verificación y cómo probar

Desde la raíz, PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe tools/verify_demo.py
.\.venv\Scripts\python.exe tools/verify_assets.py
python tools/process_assets.py --check
```

A/D mueve, Espacio/W salta, Shift impulsa, J corta/devuelve y K usa Chi. Enter
omite inicio/cierre, R reinicia el checkpoint, F1 muestra colisiones, F2 conmuta
sacudida, Escape pausa. `verify_demo.py --visible` permite observar la ruta.

Resultado: **71 pruebas**, compilación de Python sin errores, 33 PNG previos
validados y los ocho recursos nuevos comprobados por hash y carga real. El
recorrido usa entradas normales y el bucle `Game.step()`, sin teletransportes,
salud artificial ni bajas concedidas. Verifica victoria, todas las bajas,
ambas fases, los tres patrones y devoluciones contra tropas/capitán.

La ruta final dura **130,67 s**, con pelea de capitán de **20,74 s**,
**14 devoluciones** (cuatro contra el capitán), ambos checkpoints y 5/5 de vida
al terminar (mínimo 2/5). El resultado queda unos once segundos sobre la meta de
dos minutos; no se fuerza el ritmo con esperas ni derrota por tiempo.
Entradas a zonas: **0 / 25,19 / 55,49 / 103,07 s**; hay aproximación
desde el segundo farol hasta activar al jefe. Son mediciones de un piloto
competente reproducible, no una garantía del tiempo de cada jugador.

`artifacts/demo_verification.json` contiene la medición exacta. Capturas revisadas:
`demo_inicio.png`, `demo_salto_conejo.png`, `demo_combate.png`,
`demo_devolucion.png`, `demo_arquero_altura.png`, `demo_checkpoint_capitan.png`,
`demo_guardian_fase2.png` y `demo_victoria.png`. Las cámaras y colisiones se
ejercitan durante todo el recorrido y hay regresiones de bordes, salto/dash,
coberturas, checkpoint, muerte/reinicio y cierre omitible.

Muestreo de 480 cuadros en seis vistas con SDL dummy: media 12,34 ms, percentil 95
16,63 ms, máximo 81,04 ms incluyendo carga inicial. `artifacts/forest_performance.json`
guarda el detalle. Las hojas tienen cantidad fija, las imágenes/capas se cachean,
los actores fuera de vista no se dibujan y los efectos expiran. Esta medición
de software no sustituye una prueba de fluidez ni de audio con pantalla real.

Niveles 2/3: no hay escenas ni lógica jugable que ejecutar. Nueve archivos
reservados de jefes/metadatos conservaron exactamente sus hashes; los contratos
compartidos de assets siguen cubiertos por las pruebas. No se alteraron sus
parámetros ni se implementó el mercado. Pendiente únicamente valoración humana
del reto, ritmo y mezcla sonora; no se conocen bloqueos tras las comprobaciones.
