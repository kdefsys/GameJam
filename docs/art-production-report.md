# Producción de arte de Yun: Los Cuatro Talismanes

Se generaron **36 PNG por separado con ImageGen integrado**: **35 terminados** y **un cielo del bosque entregado como candidato sin activar**. Se revisaron sobre fondo neutro, sobre el panorama del juego y, para los fondos, con sus capas apiladas.

La galería está en [artifacts/yun-art-production/gallery.html](../artifacts/yun-art-production/gallery.html). Incluye hojas completas, animaciones en bucle, comparación de Yun con sus originales y dos repeticiones de cada conjunto de capas. Los [prompts y las fuentes seleccionadas](../artifacts/yun-art-production/requests.json), el [informe técnico](../artifacts/yun-art-production/verification.json) y el [manifiesto de entrega](../assets/generated_art_manifest.json) permiten inspeccionar cada recurso.

## Estado y correcciones

Los PNG terminados no presentan defectos pendientes detectados en esta revisión. Yun requirió tres pasadas para ajustar su sombrero, cabeza y silueta al modelo existente. Se corrigieron también los separadores dibujados del atlas, la invasión entre celdas de la estela, las variaciones de estructura del farol y los residuos de color en píxeles casi transparentes de los fondos.

El cielo se guardó en **assets/candidates/backgrounds/forest/sky.png**. **assets/backgrounds/forest/sky.png no existe** y Pygame conserva el panorama. Su [composición con las capas actuales](../artifacts/yun-art-production/forest-layers-repeat.png) deja demasiado cielo abierto: requiere ajustar el conjunto de capas antes de considerar su activación. El archivo candidato tiene el tamaño y la opacidad solicitados.

## Dimensiones

Los 36 archivos son PNG RGBA con las dimensiones exactas de la solicitud. Las animaciones tienen celdas uniformes, sin márgenes ni separadores. Los atlas tienen 16×16 celdas de 16×16. Se conservaron los índices 2–12 del terreno del bosque utilizados en levels.py.

## Transparencia

Los sprites, iconos, partículas, marcos y efectos tienen alfa real, sin cuadrícula dibujada. Los interiores de los marcos de Chi y jefe son transparentes en los huecos exactos de 100×6 y 320×8 desde (2,2). Los rellenos son rectángulos opacos recortables. Los dos orbes comparten exactamente la misma máscara alfa.

Los cielos y el panel narrativo son opacos. Las capas far, mid y foreground conservan su transparencia. Los residuos con alfa casi nulo se limpiaron para evitar bordes de color.

## Alineación

Se comprobó el apoyo de Yun en y=56, del farol en y=64 y de la onda en y=32, dentro de sus respectivas celdas. La estela queda detrás del origen (88,32) y no invade celdas vecinas. El impacto está centrado en su celda de 24×24. El cuerpo del farol es idéntico entre frames: solo cambia la ventana de la llama.

## Continuidad

Todos los frames de cada hoja animada son distintos. Se revisaron las fases del impulso, la expansión y fragmentación del impacto, el bucle de la llama y la disipación de la estela. Los diez dígitos 0–9 se verificaron visualmente a tamaño ampliado.

Las seis capas desplazables de templo y fortaleza cierran horizontalmente: la primera y la última columna RGBA coinciden exactamente. El cierre se obtuvo recortando y reflejando píxeles generados; la galería muestra la simetría resultante y las uniones. No se añadieron dibujos geométricos como sustituto del arte.

## Integración y validación

- 36 PNG superan tools/verify_generated_art.py: dimensiones, alfa, celdas, anclajes, estructura del farol, máscaras de salud, repetición y originales de concepts.
- Los 35 recursos de rutas definitivas cargan como recursos reales en AssetLoader. El cielo candidato queda fuera de la ruta activa de cielo del bosque.
- Las 95 pruebas del proyecto pasan. Se actualizó únicamente la expectativa obsoleta que afirmaba que yun.dash todavía no existía. La prueba de integración de arte volvió a pasar después de la última revisión del impulso.
- Se comprobó la escena en Pygame con el panorama conservado: [captura](../artifacts/yun-art-production/game-preview.png).
- No se modificaron físicas, colisiones, balance ni mecánicas. Los originales de assets/concepts/ conservan sus hashes.

## Recursos entregados

Todas las rutas de esta tabla son relativas a assets/.

| Recurso | PNG | Organización | Estado |
| --- | --- | --- | --- |
| [`sprites/player/yun/dash.png`](../assets/sprites/player/yun/dash.png) | 256×64 | 4 celdas de 64×64 | Terminado |
| [`sprites/props/checkpoint.png`](../assets/sprites/props/checkpoint.png) | 288×64 | 6 celdas de 48×64 | Terminado |
| [`sprites/effects/hit_spark.png`](../assets/sprites/effects/hit_spark.png) | 96×24 | 4 celdas de 24×24 | Terminado |
| [`backgrounds/forest/leaf.png`](../assets/backgrounds/forest/leaf.png) | 8×8 | Imagen | Terminado |
| [`ui/health_full.png`](../assets/ui/health_full.png) | 12×12 | Imagen | Terminado |
| [`ui/health_empty.png`](../assets/ui/health_empty.png) | 12×12 | Imagen | Terminado |
| [`ui/chi_frame.png`](../assets/ui/chi_frame.png) | 104×10 | Imagen | Terminado |
| [`ui/chi_fill.png`](../assets/ui/chi_fill.png) | 100×6 | Imagen | Terminado |
| [`ui/keycap.png`](../assets/ui/keycap.png) | 16×16 | Imagen | Terminado |
| [`ui/materials/bamboo_fiber.png`](../assets/ui/materials/bamboo_fiber.png) | 20×20 | Imagen | Terminado |
| [`ui/materials/jade_dust.png`](../assets/ui/materials/jade_dust.png) | 20×20 | Imagen | Terminado |
| [`ui/materials/bronze_fragment.png`](../assets/ui/materials/bronze_fragment.png) | 20×20 | Imagen | Terminado |
| [`ui/materials/spirit_ink.png`](../assets/ui/materials/spirit_ink.png) | 20×20 | Imagen | Terminado |
| [`sprites/tiles/forest_tiles.png`](../assets/sprites/tiles/forest_tiles.png) | 256×256 | 256 tiles de 16×16 | Terminado |
| [`sprites/props/forest_cover.png`](../assets/sprites/props/forest_cover.png) | 32×48 | Imagen | Terminado |
| [`sprites/props/forest_story.png`](../assets/sprites/props/forest_story.png) | 384×48 | 4 celdas de 96×48 | Terminado |
| [`ui/forest_outro.png`](../assets/ui/forest_outro.png) | 256×64 | Imagen | Terminado |
| [`sprites/effects/rabbit_trail.png`](../assets/sprites/effects/rabbit_trail.png) | 576×64 | 6 celdas de 96×64 | Terminado |
| [`sprites/projectiles/ground_wave.png`](../assets/sprites/projectiles/ground_wave.png) | 128×32 | 4 celdas de 32×32 | Terminado |
| [`ui/selection_frame.png`](../assets/ui/selection_frame.png) | 28×28 | Imagen | Terminado |
| [`ui/boss_bar_frame.png`](../assets/ui/boss_bar_frame.png) | 324×12 | Imagen | Terminado |
| [`ui/boss_bar_fill.png`](../assets/ui/boss_bar_fill.png) | 320×8 | Imagen | Terminado |
| [`ui/digits.png`](../assets/ui/digits.png) | 80×8 | 10 celdas de 8×8 | Terminado |
| [`candidates/backgrounds/forest/sky.png`](../assets/candidates/backgrounds/forest/sky.png) | 640×360 | Imagen | Candidato, sin activar |
| [`sprites/tiles/temple_tiles.png`](../assets/sprites/tiles/temple_tiles.png) | 256×256 | 256 tiles de 16×16 | Terminado |
| [`backgrounds/temple/sky.png`](../assets/backgrounds/temple/sky.png) | 640×360 | Imagen | Terminado |
| [`backgrounds/temple/far.png`](../assets/backgrounds/temple/far.png) | 1280×360 | Imagen | Terminado |
| [`backgrounds/temple/mid.png`](../assets/backgrounds/temple/mid.png) | 1280×360 | Imagen | Terminado |
| [`backgrounds/temple/foreground.png`](../assets/backgrounds/temple/foreground.png) | 1280×360 | Imagen | Terminado |
| [`backgrounds/temple/petal.png`](../assets/backgrounds/temple/petal.png) | 8×8 | Imagen | Terminado |
| [`sprites/tiles/fortress_tiles.png`](../assets/sprites/tiles/fortress_tiles.png) | 256×256 | 256 tiles de 16×16 | Terminado |
| [`backgrounds/fortress/sky.png`](../assets/backgrounds/fortress/sky.png) | 640×360 | Imagen | Terminado |
| [`backgrounds/fortress/far.png`](../assets/backgrounds/fortress/far.png) | 1280×360 | Imagen | Terminado |
| [`backgrounds/fortress/mid.png`](../assets/backgrounds/fortress/mid.png) | 1280×360 | Imagen | Terminado |
| [`backgrounds/fortress/foreground.png`](../assets/backgrounds/fortress/foreground.png) | 1280×360 | Imagen | Terminado |
| [`backgrounds/fortress/ember.png`](../assets/backgrounds/fortress/ember.png) | 4×4 | Imagen | Terminado |

## Preparación y archivos de revisión

Los originales de ImageGen seleccionados se copiaron a artifacts/yun-art-production/raw/. Los cinco PNG provisionales reemplazados tienen respaldo en artifacts/yun-art-production/originals/. La preparación usa recortes y escalado uniforme nearest-neighbor, además del montaje de bordes, celdas y la ventana de llama a partir de los píxeles generados.

Para verificar con el Python del sistema y Pillow (sin regenerar):

```powershell
python tools/verify_generated_art.py
```

La galería también se entrega como seis hojas PNG (fondo neutro y panorama), GIF de cada animación y vistas de capas repetidas. El ZIP contiene los PNG finales y las referencias necesarias para abrir la galería después de extraerlo.

## Integración comprobada en Pygame

La validación anterior describía la producción de PNG. Esta revisión adicional
comprueba su uso real en el render, con [51 capturas](../artifacts/yun-art-integration/gallery.html)
y [resultados reproducibles](../artifacts/yun-art-integration/verification.json).
`tools/verify_art_integration.py` prepara fixtures visuales en memoria; los cambios
de posición, vida y materiales de esas capturas no forman parte del juego.

| Recursos | Uso que ya existía | Integración o corrección de esta revisión |
| --- | --- | --- |
| Dash, farol, impacto y Conejo | Eventos y animaciones desde el catálogo | Verificados ambos sentidos, cuatro fases de dash e impacto, cinco de farol activo y disipación. El impacto PNG evita el burst equivalente; las partículas siguen como fallback. |
| Hoja, atlas, cobertura y objetos narrativos del bosque | Partículas, tiles 2–12, cobertura sobre sus colisiones y las cuatro celdas narrativas | Conservados; margen transparente de roca con tela roja, tocón, marcador y carro compensado para apoyar sus píxeles visibles en el suelo. |
| Viñeta final | Pantalla de victoria | Verificada en el cierre, sin cambiar botones. |
| Orbes, Chi, teclas y cuatro materiales | HUD, guía, recogidas, inventario y recetas | Conservados; Chi ahora comparte un recorte del relleno original con la barra del jefe. Las letras se dibujan sobre keycaps vacías. |
| Selección, jefe y dígitos | Declarados, sin uso de esos PNG en el HUD | Marco del Conejo, barra del capitán con hueco 320×8 y dígitos 0–9 en Chi, bajas y pilas. Rellenos recortados antes de escalar; contorno de dígitos para legibilidad. |
| Atlas, cielos, far, mid, foreground, pétalos y brasas de templo/fortaleza | Declarados, sin escenas accesibles | Banco visual con el mismo render de capas del bosque, parallax, repetición, partículas y atlas completo. |
| Onda de suelo | Declarada; sin emisor jugable del bosque | Muestra animada en el banco visual, sin añadir ataques. |
| Cielo candidato del bosque | Fuera de las rutas activas | Clave de revisión separada y comparación con panorama. No se carga en partida normal. |

### Abrir las vistas de revisión

```powershell
.\.venv\Scripts\python.exe main.py --art-review forest
.\.venv\Scripts\python.exe main.py --art-review temple
.\.venv\Scripts\python.exe main.py --art-review fortress
```

1/2/3: zona; A/D o flechas: cámara; Espacio: movimiento automático; T: atlas;
L: composición/cielo/far/mid/foreground/partícula; C: candidato o panorama del
bosque; F11: pantalla completa; Esc: salir. Las vistas no avanzan la simulación
del bosque. Se conservan las transparencias y el orden cielo → far → mid →
foreground → partículas. `ZoneVisuals` comparte el render de capas entre juego y
revisión, sin construir niveles futuros.

### Comprobaciones de integración

```powershell
python tools/verify_generated_art.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe main.py --headless --frames 10
.\.venv\Scripts\python.exe tools/verify_art_integration.py
.\.venv\Scripts\python.exe tools/verify_demo.py
```

- Contratos de los 36 PNG correctos; concepts sin cambios. Los 35 definitivos
  cargan como imágenes reales. Los hashes de los 36 PNG permanecen idénticos.
- 101 pruebas correctas, incluidas seis nuevas regresiones de integración:
  recursos reales/candidato aislado, recorte exacto de barras a escalas 1–4,
  desplazamiento de un píxel al cruzar las seis uniones futuras, impacto sin
  efecto duplicado/fallback, farol apagado/activo y escena sin simulación jugable.
- Arranque/dibujo correctos con SDL dummy. Inventario y controles comprobados a
  640×360, 1280×720, 1920×1080, 2560×1440 y ventana 1400×900 con bandas.
- Recorrido de entradas normales terminado en victoria en 131,24 s simulados:
  33 bajas, 14 devoluciones (cuatro al capitán), ambos checkpoints y ambas fases.
  Informe: [demo_verification.json](../artifacts/demo_verification.json).
- Capturas revisadas de partida, dash/estela en ambos sentidos, impactos,
  checkpoint apagado/activo, terreno/cobertura, inventario, HUD, cierre, atlas y
  capas futuras antes/después de cada unión. Se corrigió también el glifo de
  confirmación que la fuente local mostraba como un recuadro.

No se modificaron físicas, colisiones, daño, velocidades, costes, balance,
progresión ni geometría. No se ejecutaron generadores ni se escribieron PNG de arte.

### Defecto visual conservado en revisión

El cielo candidato del bosque deja demasiado cielo abierto con las capas
actuales; el defecto sigue visible únicamente en el banco visual. La simetría
de las capas futuras procede del arte entregado y se conserva. No se detectaron
otros defectos concretos en las capturas revisadas. Esta validación usa render
real y entradas automáticas; no equivale a una sesión humana de teclado y audio.
