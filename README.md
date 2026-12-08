# El Paso de los Cuatro Sellos — Bloque 1

Demo local Python/Pygame. Incluye el Sendero de Bambú (1536 px), movimiento,
salto variable, dash, combo de espada, disparos de Chi, bambú destructible,
lanceros, arqueros, checkpoint, pausa, victoria y depuración.

## Ejecutar en Windows / PowerShell

Requiere Python 3.12 o posterior. Desde esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Si el entorno ya está preparado, basta con el último comando. No es necesario
activar el entorno ni cambiar la política de ejecución de PowerShell.

Pantalla completa: añadir `--fullscreen`. El render interno es 640x360; la
presentación usa escalas enteras, sin suavizado y con bandas si corresponde.

## Controles

| Tecla | Acción |
|---|---|
| A / D | Moverse |
| W / Espacio | Saltar; mantener para salto completo |
| Shift | Dash; uno en el aire por salto |
| J | Espada; pulsaciones cerca del final encadenan hasta tres golpes |
| K mantenido | Disparo de Chi |
| F1 | Mostrar/ocultar cuerpos, lienzos, anclajes y áreas de ataque |
| Esc | Pausa; también hay botones con ratón |
| R | Reiniciar el checkpoint con vida y Chi completos |

Los poderes, trampas y jefe se incorporarán en los siguientes bloques.
L, Q/E y 1–4 quedan reservadas. El catálogo gráfico ya incluye sus recursos.

## Recorrido para la prueba local

1. Corta el bambú inicial con J. Comprueba el golpe con F1.
2. Salta la raíz y prueba el combo contra el lancero. Mantén K para disparar.
3. Cruza el arroyo (64 px) con salto completo; también puedes usar dash aéreo.
4. Derrota al segundo lancero y alcanza el altar intermedio (alrededor de X=820).
5. Salta hacia el arquero, esquiva sus flechas o córtalas con la espada.
6. Vence al grupo final y alcanza el farol de la derecha para terminar.
7. Prueba R, la pausa y el redimensionado de ventana. El juego se pausa al perder foco.

## Sustituir gráficos

Las rutas, medidas, anclajes y animaciones
están declaradas en `assets_loader.py`, en `CATALOG`. Para listar todos los PNG:

```powershell
.\.venv\Scripts\python.exe main.py --list-assets
```

Ejemplo: `assets/sprites/player/yun/run.png` debe medir **512x64**, ocho frames
horizontales de 64x64 sin separación. Yun mira a la derecha y sus pies se anclan
en (32,56). El PNG debe ser RGBA, exportado al 100 %, sin recortar transparencias.
Reinicia la aplicación después de incorporar un archivo.

Las imágenes se cargan con `convert_alpha()` después de crear la pantalla.
Un archivo ausente, ilegible o de tamaño incorrecto utiliza un placeholder
procedural del mismo tamaño. La advertencia se imprime una sola vez por recurso.
No se generan PNG sobre tus archivos ni se cambian colisiones al sustituir arte.
Las cargas y los reflejos se guardan en caché.

## Preparar el arte real

El pipeline se ejecuta con el Python del sistema que tiene Pillow. El juego sigue
utilizando `.venv` y no necesita Pillow durante la ejecución:

```powershell
python -m pip install -r requirements-art.txt
python tools/process_assets.py
python tools/process_assets.py --check
.\.venv\Scripts\python.exe tools/verify_assets.py
```

`tools/process_assets.py` exporta 32 PNG RGBA con `Image.NEAREST`. No escribe en
`assets/concepts/`: el manifiesto `assets/processed_manifest.json` registra sus
SHA-256, recortes, escalas y salidas. Las revisiones de diseño y model sheets son
referencias; se usan las secuencias animadas y la versión simple de los talismanes.
El atlas preparado original del Tigre se conserva una vez en
`assets/sources/spirit_tiger.original.png`; las ejecuciones posteriores parten de
esa copia, evitando degradar el resultado o desplazarlo repetidamente.

Yun utiliza una unidad corporal común medida por el sombrero, que no cambia al
flexionar las rodillas. Cada fuente se calibra una vez a esa unidad y comparte un
ajuste global para respetar el lienzo de 64x64. No se normaliza el tamaño de cada
pose por separado. La raíz horizontal se registra en la cuadrícula original para
que la alternancia de los pies no arrastre el personaje. Los frames exportados de
salto son ascenso, ápice, caída y preparación/aterrizaje. El dash sigue usando su
placeholder hasta disponer de una hoja dedicada.

El cargador expone `is_real(key)` después de validar la imagen. El corte adicional
de espada solo se dibuja si Yun usa el placeholder. El arquero muestra el frame 5
de ataque en el mismo paso que emite su flecha.

El panorama compuesto del bosque se exporta como `backgrounds/forest/panorama.png`
de 2160x360. Combina la imagen original y su reflejo para cerrar la unión sin
fundidos. Se desplaza como una sola capa al factor 0,30. Cuando están disponibles
las cuatro capas reales, `Level` vuelve automáticamente al parallax original.
También se acepta el archivo original `forest-background.png` si aún no existe
el panorama procesado. No se superpone el foreground procedural sobre el panorama.

Las cajas bípedas del Tigre están centralizadas en `settings.py` y en `AssetSpec`:
`local_rect()` aplica el reflejo `ancho - x - ancho_caja`; `world_rect()` las sitúa
con el mismo anclaje que el sprite. El núcleo mantiene el multiplicador reservado
de 1,5. El atlas conserva el movimiento aéreo y la disolución; las poses de suelo
se registran a y=176 y el último frame de muerte sostiene al anterior. El jefe y
los maestros todavía no son encuentros jugables del Bloque 1.

La verificación genera galerías en `artifacts/assets_*.png`, una vista de las
cajas del Tigre en ambas direcciones (`tiger_hitboxes.png`) y capturas del recorrido
con F1. El recorrido automático usa las mismas acciones y reglas del juego.

Fondos por zona: `sky.png` de 640x360; `far.png`, `mid.png` y `foreground.png`
de 1280x360. Las capas desplazables deben repetir horizontalmente sin costuras.
El bosque usa factores 0 / 0,15 / 0,45 / 1,15. Partículas: `leaf.png` de 8x8.
Cada tileset mide 256x256, con tiles de 16 px. Las primeras celdas se reservan
para superficie, relleno, borde izquierdo, borde derecho y plataforma.

El audio es opcional. Las rutas están en `AUDIO_CATALOG`; si falta, se juega
en silencio. La imagen de referencia original no se modifica.

## Comprobaciones

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --headless --frames 120 --screenshot artifacts/smoke.png
```

Los tests usan SDL dummy, sin abrir una ventana. La comprobación visual local
del control, ritmo y sensación del combate sigue siendo parte de la prueba.

## Auditoría visual y HUD arcade — 4 de diciembre de 2026

Comparación completa de `CATALOG` con las rutas reales: **64 texturas declaradas,
32 PNG presentes y válidos, 32 ausentes**. Los conceptos, originales y model sheets
fuera de las rutas del catálogo no cuentan como sprites utilizables. No hay PNG
presentes con tamaño incorrecto. El audio opcional queda fuera de este inventario.

La demo solo utiliza el bosque. Sus cuatro capas separadas están ausentes, pero el
panorama real de 2160×360 está validado y las sustituye. Esas cuatro ausencias no
provocan arte procedural visible mientras se utiliza el panorama. Los recursos de
Templo, Fortaleza, poderes y jefes todavía no se presentan como encuentros jugables.
`selection_frame` se conserva como prioridad alta de producción de UI, aunque la
selección de talismanes todavía no aparece en el HUD del Bloque 1.

### Inventario completo de texturas faltantes

Rutas relativas a `assets/`. Las medidas son del **PNG completo**. Exportar RGBA,
sin separación ni margen entre frames, sin suavizado y sin recortar transparencias.
Los personajes y proyectiles miran a la derecha. Las capas de fondo desplazables
deben repetir horizontalmente; solo el cielo es opaco.

| Prioridad | Ruta faltante | PNG / celdas | Qué dibujar |
|---|---|---|---|
| Alta | `sprites/tiles/forest_tiles.png` | 256×256; 16×16 celdas de 16×16 | Tierra oscura por capas, piedras, raíces, musgo y hierba. Índices 0 superficie, 1 relleno, 2 borde izquierdo, 3 derecho, 4 plataforma. |
| Alta | `sprites/props/checkpoint.png` | 288×64; 6 frames de 48×64 | Farol de piedra tradicional. Frame 0 apagado, 1–5 con llama cálida. Anclaje (24,64). El juego añade resplandor y motas doradas. |
| Alta | `backgrounds/forest/leaf.png` | 8×8 | Hoja alargada de bambú oliva/jade, nervadura clara y transparencia. |
| Alta | `ui/health_full.png` | 12×12 | Orbe jade iluminado, contorno oscuro, aro dorado y reflejo. |
| Alta | `ui/health_empty.png` | 12×12 | Misma silueta y aro que el orbe lleno, interior apagado. |
| Alta | `ui/chi_frame.png` | 104×10 | Marco dorado fino con interior oscuro; hueco de 100×6 en (2,2). |
| Alta | `ui/chi_fill.png` | 100×6 | Energía jade con reflejo superior; recortable horizontalmente. |
| Alta | `ui/selection_frame.png` | 28×28 | Marco dorado ornamental, centro transparente para icono de 24×24. |
| Media | `sprites/player/yun/dash.png` | 256×64; 4 frames de 64×64 | Yun en impulso horizontal, ropa y cinta arrastradas; pies en (32,56), cuerpo (22,22,20,34). |
| Media | `sprites/effects/hit_spark.png` | 96×24; 4 frames de 24×24 | Impacto marfil/dorado: aparición, expansión, fragmentación y disipación. Centro (12,12). |
| Media | `ui/keycap.png` | 16×16 | Tecla sin letra, interior oscuro, borde claro y relieve inferior; la UI incorpora la etiqueta. |
| Baja / poderes | `sprites/effects/rabbit_trail.png` | 256×64; 4 frames de 64×64 | Estela jade del Conejo, de intensa a disuelta; anclaje (32,56). |
| Baja / jefe | `sprites/projectiles/ground_wave.png` | 128×32; 4 frames de 32×32 | Onda espiritual rasante que avanza a la derecha; base (16,32), cuerpo (0,8,32,24). |
| Baja / jefe | `ui/boss_bar_frame.png` | 324×12 | Marco oscuro/dorado, relleno de 320×8 en (2,2). |
| Baja / jefe | `ui/boss_bar_fill.png` | 320×8 | Energía carmesí con reflejo; recortable horizontalmente. |
| Baja | `ui/digits.png` | 80×8; 10 frames de 8×8 | Dígitos 0–9 con alineación común y transparencia. |
| Baja / panorama disponible | `backgrounds/forest/sky.png` | 640×360 | Cielo claro, montañas muy lejanas y bruma; capa opaca. |
| Baja / panorama disponible | `backgrounds/forest/far.png` | 1280×360 | Montañas y arboledas lejanas desaturadas, capa transparente repetible. |
| Baja / panorama disponible | `backgrounds/forest/mid.png` | 1280×360 | Bosque de bambú intermedio, transparente y repetible. |
| Baja / panorama disponible | `backgrounds/forest/foreground.png` | 1280×360 | Vegetación oscura periférica; centro transparente, repetición horizontal. |
| Baja / zona futura | `sprites/tiles/temple_tiles.png` | 256×256; tiles de 16×16 | Losas y piedra envejecida, grietas, musgo y plataformas; índices iniciales 0–4 como bosque. |
| Baja / zona futura | `backgrounds/temple/sky.png` | 640×360 | Cielo y niebla del templo; capa opaca. |
| Baja / zona futura | `backgrounds/temple/far.png` | 1280×360 | Montañas y pagodas lejanas, transparente y repetible. |
| Baja / zona futura | `backgrounds/temple/mid.png` | 1280×360 | Patios, tejados y columnas, transparente y repetible. |
| Baja / zona futura | `backgrounds/temple/foreground.png` | 1280×360 | Ramas y arquitectura periférica; centro transparente, repetición horizontal. |
| Baja / zona futura | `backgrounds/temple/petal.png` | 8×8 | Pétalo rosado con dos o tres tonos y transparencia. |
| Baja / zona futura | `sprites/tiles/fortress_tiles.png` | 256×256; tiles de 16×16 | Mampostería oscura, metal, desgaste y plataformas; índices iniciales 0–4 como bosque. |
| Baja / zona futura | `backgrounds/fortress/sky.png` | 640×360 | Cielo nocturno o ahumado; capa opaca. |
| Baja / zona futura | `backgrounds/fortress/far.png` | 1280×360 | Murallas y torres lejanas, transparente y repetible. |
| Baja / zona futura | `backgrounds/fortress/mid.png` | 1280×360 | Bastiones, tejados y estandartes, transparente y repetible. |
| Baja / zona futura | `backgrounds/fortress/foreground.png` | 1280×360 | Vigas y cadenas periféricas; centro transparente, repetición horizontal. |
| Baja / zona futura | `backgrounds/fortress/ember.png` | 4×4 | Brasa naranja con núcleo claro y extremos translúcidos. |

### Cambios visuales implementados

- HUD sin bandas a todo el ancho: cinco orbes jade en (12,12), Chi de 104×10
  debajo con número integrado y cartel de zona/bajas de 227×35 arriba a la derecha.
  Atajos discretos debajo; pausa, derrota y victoria conservan botones de ratón.
- `ui.render_outlined_text()` compone texto sin antialias, contorno negro de 1 px
  en ocho direcciones y sombra desplazada 2 px. Se aplica a todo texto del HUD,
  tutorial, estandartes y menús.
- Estandarte centrado de 2,5 s por tramo: entrada de 0,35 s y salida de 0,5 s.
  Retroceder no repite títulos ya vistos. Reiniciar muestra el título del checkpoint.
- Un tutorial contextual a la vez, con fundido de 0,25 s: movimiento sobre Yun,
  corte sobre bambú, salto sobre raíz/arroyo, Chi y dash sobre Yun. Los consejos
  completados desaparecen; un bambú nuevo puede volver a ofrecer su tecla de corte.
- Terreno procedural determinista: estratos de tierra, piedras incrustadas, raíces,
  borde irregular de musgo y matas de hierba cacheadas por plataforma. El atlas real
  usa los índices contractuales 0–4; las variantes 5–12 solo se usan en el fallback.
  La hierba adicional desaparece automáticamente cuando se aporta el tileset real.
- Farol de piedra con frame apagado, cinco frames de llama, resplandor cálido,
  motas doradas y ráfaga de activación de 1,1 s. El farol inicial está encendido;
  el intermedio se enciende al alcanzar el activador y conserva ese estado al reiniciar.
- Hojas oliva/jade con nervadura, caída y balanceo sinusoidal, usando tres
  orientaciones precalculadas sin suavizado.

Los temporizadores viven en `Level.update()` y se congelan durante la pausa.
El render no avanza animaciones ni progreso. Se mantienen resolución interna,
anclajes y geometría física; los PNG definitivos siguen teniendo preferencia.

### Verificación del rediseño

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_game.py -v
```

Además de las pruebas jugables, `VisualPresentationTests` verifica contorno/sombra,
áreas del HUD despejadas, duración/fundidos de títulos, retirada de tutoriales,
estados del farol y congelación durante pausa. Las capturas de revisión están en
`artifacts/hud_arcade_*.png`, a resolución interna 640×360.
