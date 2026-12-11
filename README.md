# Yun: Los Cuatro Talismanes

Juego de game jam en Python/Pygame. Los soldados secuestraron a Lian, la novia de
Yun. Yun conserva el **Talismán del Conejo desde el inicio** y utiliza su poder
para seguir a los captores por el bosque y el Mercado ocupado. La cinta roja de
Lian señala la Fortaleza del Tigre. La aventura continúa por tres niveles hasta
el rescate de Lian y la huida de la fortaleza.
Shift es el impulso del Conejo durante toda la aventura.

El bosque mide **13280 px** y tiene **33 enemigos**: quince soldados en el tramo de
espada, diecisiete amenazas en el de arqueros y un capitán solo. El inicio es seguro.
La meta es una partida de **unos dos minutos**, con aprendizaje progresivo y dos
checkpoints; una ruta optimizada puede terminar antes.
Los tramos se activan por posición: no hay cuenta atrás, derrota por tiempo,
esperas obligatorias ni poderes nuevos. Se mantienen el arte existente, la
resolución interna **640×360**, la física de Yun y su daño/vida originales.
El capitán tiene vida propia calibrada para una pelea de unos 20–30 segundos.
El informe de esta revisión está en [`docs/level1-report.md`](docs/level1-report.md).

## Ejecutar en Windows / PowerShell

Requiere Python 3.12 o posterior. Desde esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Si el entorno ya está preparado, basta con el último comando. No es necesario
activar el entorno ni cambiar la política de ejecución de PowerShell.

Al elegir **Nueva partida**, se muestra una cinemática de siete planos con
movimiento de cámara y fundidos.
Pulsa **Espacio** para omitirla; el juego comienza automáticamente al terminar.

Pantalla completa: añadir `--fullscreen`, pulsar **F11** o elegirla en Pausa.
El mundo conserva sus 640×360 y se amplía por escalas enteras, con bandas si
corresponde. El HUD, textos y menús se dibujan después a resolución de ventana.
`--screenshot ruta.png` guarda el frame compuesto final, incluidas la UI y las bandas.
La UI busca fuentes en `assets/fonts/` (`body.ttf` y `title.ttf` opcionales), después
fuentes con serif del sistema y finalmente la fuente incluida con Pygame.

## Exportar a un ejecutable de Windows

Desde la carpeta del proyecto, instala las dependencias de compilación y ejecuta PyInstaller.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm Yun.spec
```

Abre o comparte `dist/Yun.exe`. El ejecutable incluye Python, Pygame y los
recursos del juego en un solo archivo. Se abre en la portada, sin consola.
`Yun.spec` toma los recursos del catálogo y los planos de la cinemática.

## Arte integrado y revisión de zonas

Los 35 PNG definitivos del manifiesto generado están conectados a la presentación
del bosque, la interfaz o el banco visual de zonas futuras. El cielo candidato
del bosque permanece exclusivamente en revisión; la partida conserva el panorama.
El estado y las capturas están en [el informe de arte](docs/art-production-report.md).

```powershell
.\.venv\Scripts\python.exe main.py --art-review forest
.\.venv\Scripts\python.exe main.py --art-review temple
.\.venv\Scripts\python.exe main.py --art-review fortress
```

En esas vistas: **1/2/3** cambia de zona, **A/D o flechas** desplaza la cámara,
**Espacio** alterna el avance automático, **T** muestra el atlas completo,
**L** aísla capas y partículas, **C** compara candidato y panorama en el bosque,
**F11** alterna pantalla completa y **Esc** cierra. No simulan encuentros ni niveles.
La onda de suelo se muestra como animación de revisión: no tiene un evento jugable
en el bosque y no se añadieron ataques para utilizarla.

## Controles

| Tecla | Acción |
|---|---|
| A / D | Moverse |
| W / Espacio | Saltar; mantener para salto completo. En la cinemática, Espacio la omite |
| Shift | Impulso del Conejo desde el inicio. Un uso aéreo por aterrizaje |
| Enter | Omitir texto; desde una victoria, continuar al siguiente nivel |
| J | Espada; pulsaciones cerca del final encadenan hasta tres golpes |
| K mantenido | Disparo de Chi |
| I | Abrir el inventario y combinar materiales |
| L | Tomar una píldora de jade y recuperar 1 punto de vida |
| E | Interactuar con la llave y la reja en la Fortaleza del Tigre |
| Esc | Pausa; cierra primero la guía si está abierta |
| H / F3 | Abrir/cerrar Cómo jugar, también desde Pausa; detiene la simulación |
| Arriba / Abajo + Enter | Seleccionar/activar botones de los menús; también con ratón |
| F11 | Alternar pantalla completa y recuperar el tamaño de ventana anterior |
| R | Reiniciar el checkpoint con vida y Chi completos |

En Pausa puedes alternar la sacudida de cámara o volver a la portada. Volver
a la portada abandona la partida en curso.

## Menú y obstáculos del mercado

El **nivel 2 tiene dificultad alta**: 33 tropas en nueve formaciones distintas,
arqueros a dos alturas y una escolta final de seis enemigos. Pueden coincidir
dos ataques anunciados, separados al menos 0,30 s dentro de cada escuadra;
solo uno puede ser de espada. El reto está en separar tropas, devolver flechas,
elegir altura y rodear escudos con el Conejo. Vida y daño de Yun se conservan.
Los tres faroles están en X5632, X11840 y X14160. El último guarda la pista
de Lian al cruzarlo, incluso en pleno salto.
Diseño, balance y validación en [el informe del mercado](docs/market-level-report.md).

La portada incorpora la ilustración nueva del repositorio. Usa flechas o W/S y
Enter/Espacio para confirmar. **Nueva partida** inicia la historia en el bosque.
El prólogo dura unos 26 segundos. Esc lo pone en pausa y Espacio lleva al
bosque jugable. Los siete planos combinan cámara, capas animadas, subtítulos
y una pista de audio propia. El plano final está en `animacion/Sendero.png`.
**Seleccionar nivel** permite empezar en el bosque, el mercado o la fortaleza con vida y Chi completos.
El menú admite ratón y F11. En consola, `main.py --level fortress` abre directamente la Fortaleza del Tigre.
El [informe de la fortaleza](docs/fortress-level-report.md) reúne el recorrido, los patrones del Tigre y las pruebas.

En el Mercado ocupado hay cinco carretillas y tres murallas de piedra:

- **Carretilla:** un golpe de espada con J abre el paso.
- **Muralla:** acércate mirando hacia ella, mantén **J durante 1,2 segundos** y
  suéltalo cuando la barra indique **SUELTA J**. Una carga incompleta no la rompe.
- La carga inmoviliza a Yun. Recibir daño, pausar, abrir la guía o el inventario,
  o perder el foco de la ventana cancela la carga.
- Los faroles guardan qué obstáculos estaban destruidos; R restaura ese estado.

Seis caballeros dragón del prototipo remoto se integran en los grupos del mercado.
Se conservan el recorrido local, el inventario y la pista de Lian que conduce a
la Fortaleza del Tigre. Yun mantiene el Conejo durante toda la aventura.

## Nivel 3: Fortaleza del Tigre

El recorrido combina plataformas, trampas con señales visibles, enemigos ya
conocidos y dos faroles de checkpoint. En la galería de sellos, activa con J
la secuencia liebre, dragón y tigre para abrir el salón del trono. Al entrar,
los maestros Mei, Shen y Bao se transforman en el Tigre Espiritual; sus ataques
de zarpazo, aliento y salto tienen avisos y ventanas de recuperación. Tras
vencerlo, acércate a la llave y pulsa E, abre la reja junto a Lian con E y llega
a la salida para completar la campaña. Espacio permite omitir las cinemáticas.

## Encuentros y ritmo del bosque

| Tramo | Meta | Coordenadas X | Encuentro y decisión |
|---|---|---|---|
| Movilidad y Conejo | 0–25 s | 0–4096 | Claro, senda densa, plataformas y cuatro huecos. El último (144 px) enseña salto + dash. Sin enemigos ni bambú que exija espada. |
| Espada y posición | 25–60 s | 4096–8192 | Un recluta lento, pareja y cuatro tríos, uno con escudo. Bambú cortable y plataforma alternativa. |
| Devolución y cobertura | 60–100 s | 8192–12288 | Arquero aislado, pareja mixta en altura, trío, pareja de arqueros alternados y tres tríos mixtos. Siete coberturas, tres perchas y provisiones de vida/Chi. |
| Capitán en la salida | 100–120 s | 12288–13280 | Segundo checkpoint, arena sin escolta y salida al mercado. Dos fases con disparo único y ráfaga. |

Los soldados alertan a su escuadra, anuncian y fijan la dirección de su ataque; el Conejo permite cruzar
su frente y castigar la recuperación. Solo la escuadra más cercana (máximo tres tropas)
presiona; hay una preparación/ataque de tropas a la vez, con un desfase
de 0,22 s entre preparaciones; ambos conservan su aviso y dirección comprometida.
El alcance completo se dibuja antes y durante cada corte. No se apilan ni se empujan por un borde.
En este juego lateral, cerrar la retirada sustituye un flanqueo en profundidad.
Los enemigos tienen límites de persecución; se pueden dejar atrás los reclutas.

Los arqueros buscan una banda cómoda de distancia, retroceden si Yun se acerca
y cancelan el tensado antes de disparar a quemarropa. Su retirada respeta los bordes
de plataforma. Un sonido ascendente, el arco animado, un rombo dorado y una guía
de tiro anuncian la flecha. Solo empiezan a tensar cuando son visibles; un aviso
ya iniciado se conserva si Yun sale de cámara. La puntería deja de seguir a Yun durante los últimos
0,20 s; el proyectil conserva su trayectoria. La espada invierte también la
pendiente de una flecha elevada, por lo que puede volver a su tirador.

El capitán usa tres patrones. Bajo la mitad de vida entra en fase 2:

1. **Rojo: embestida.** Preparación de 0,72 s, dirección comprometida, avance rápido
   y 1,05 s de recuperación marcada en jade. Usar el Conejo crea una ocasión de espada.
2. **Oro: guardia.** Escudo frontal durante 0,52 s, sin giro instantáneo. Rodearlo o
   esperar su recuperación permite castigarlo. Los golpes que entran conservan su daño habitual.
3. **Jade: disparo / ráfaga.** Preparación de 0,85 s; una flecha en fase 1, tres
   cada 0,24 s en fase 2, cuya recuperación baja de 1,05 a 0,85 s. Una devolución
   atraviesa el escudo, interrumpe el patrón y rompe la postura durante 1,4 s.
   El remate de espada rompe la guardia. Durante un ataque anunciado protege su
   cuerpo frente a espada/Chi; esquiva y castiga la recuperación o devuelve la flecha.
   Los golpes normales
   no reinician el reloj de recuperación: ya no se puede inmovilizar al capitán
   indefinidamente encadenando espada. Los remates durante una apertura no la alargan.

**Recompensa preexistente:** se conserva el brote opcional de la primera plataforma
(+1 vida máxima, cura uno y +30 Chi). No se añadieron mejoras, talismanes ni sellos.
Los faroles en X8192 y X12288 guardan posiciones, vida y estados de enemigos, bambú, recompensa,
turno de patrones y cooldowns de escuadra. R restaura ese estado, con vida y Chi de
Yun completos. El guardado dura la sesión; para empezar desde cero, vuelve a abrir el juego.

## Variables de calibración

Todo el balance de enemigos y la distribución del Nivel 1 está en
[`forest_balance.py`](forest_balance.py). Unidades: px internos y segundos.
La agresividad modifica pausas/recuperación; no modifica daño ni vida.

| Grupo / variable | Valor | Efecto |
|---|---|---|
| `SOLDIER.detect / leash` | 350 / 560 | Detección y recorrido máximo desde su puesto |
| `SOLDIER.speed / step / pause` | 96 / 0,48 / 0,12 | Avance escalonado |
| `SOLDIER.windup / recovery` | 0,46 / 0,52 | Anticipación y ventana de castigo |
| `SOLDIER.attack_range / retreat_slot` | 78 / 106 | Presión frontal y hueco del segundo soldado |
| `COMMON.separation / max_attackers / squad_cooldown` | 38 / 1 / 0,20 | Separación y coordinación por escuadra |
| `ARCHER.detect / minimum / optimal / maximum` | 440 / 170 / 255 / 460 | Alerta, retirada, distancia deseada y límite de disparo |
| `ARCHER.retreat_speed / approach_speed / reposition` | 112 / 58 / 0,32 | Reposicionamiento antes de volver a tensar |
| `ARCHER.windup / aim_lock / recovery` | 0,65 / 0,20 / 0,82 | Aviso, puntería fija y cadencia |
| `COMMON.arrow_speed` | 310 | Flechas de arqueros y capitán; barrido de colisión de 4 px |
| `CAPTAIN.windup / charge_speed / charge_duration` | 0,72 / 340 / 0,40 | Aviso y desplazamiento de la embestida |
| `CAPTAIN.guard_duration / recovery / guard_break` | 0,52 / 1,05 / 1,40 | Guardia y ventanas de postura abierta |
| `CAPTAIN.ranged_windup / volley_count / volley_interval` | 0,85 / 3 / 0,24 | Aviso y ritmo de ráfaga |
| `SOLDIER / ARCHER / CAPTAIN.aggression` | 1,12 / 1,10 / 1,00 | Mayor valor: menos descanso; conservar avisos legibles |
| `COMMON.health` y `CAPTAIN.health` | 36 lancero / 90 escudo / 24 arquero / 630 capitán | Tropas conservadas; jefe calibrado aparte |
| `COMMON.damage` | 1 | Daño previo de todos sus ataques |
| `LEVEL / STAGES / ENCOUNTERS / GAPS / PLATFORMS / BAMBOO_FEET` | Coordenadas declaradas | Longitud, transiciones y colocación; sin lógica de reloj |

Yun sigue calibrado en `settings.py`: velocidad 160, dash 360 durante 0,16 s,
recarga inicial de 4 s, invulnerabilidad de dash 0,10 s, espada 18/18/30, Chi 10 y
flecha devuelta 30 a velocidad 360. El Chi cuesta 6, regenera 12/s tras 1,2 s
sin disparar, y se recuperan 3 al golpear con espada u 8 al devolver una flecha.
No se activan los parámetros reservados para otros talismanes.

Los impactos conservan hitstop de 25 ms (60 ms con remate). Usan los cuatro frames
de `hit_spark.png`; las partículas equivalentes quedan como fallback. El impulso
usa la hoja dedicada `yun/dash.png` y una sola estela `rabbit_trail.png` de seis
frames (96×64), pivote (88,32), espejo a la izquierda y disipación de 0,30 s.
Los PNG son los del manifiesto generado; no cambian las reglas del impulso.

Se toma el máximo al golpear varios objetivos. Las pulsaciones recibidas durante
hitstop se conservan; pausa congela toda la simulación y R limpia el feedback.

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

## Verificar el arte real

La validación de PNG usa el Python del sistema con Pillow. El juego utiliza
`.venv` y no necesita Pillow durante la ejecución:

```powershell
python -m pip install -r requirements-art.txt
python tools/verify_generated_art.py
.\.venv\Scripts\python.exe tools/verify_art_integration.py
```

Los scripts históricos `process_assets.py`, `generate_forest_assets.py` y
`prepare_generated_art.py` son herramientas de producción: pueden sobrescribir
los PNG entregados. No se necesitan para ejecutar ni verificar esta integración.

`tools/process_assets.py` exporta 33 PNG RGBA con `Image.NEAREST`. No escribe en
`assets/concepts/`: el manifiesto `assets/processed_manifest.json` registra sus
SHA-256, recortes, escalas y salidas. Las revisiones de diseño y model sheets son
referencias; se usan las secuencias animadas y la versión simple de los talismanes.
El combate usa `assets/sprites/bosses/spirit_tiger_redraw.png`. El pipeline
comprueba sus ocho secuencias, celdas de 256 × 192 y anclaje (128, 176) cada vez
que regenera el manifiesto, y conserva el PNG preparado.

Yun utiliza una unidad corporal común medida por el sombrero, que no cambia al
flexionar las rodillas. Cada fuente se calibra una vez a esa unidad y comparte un
ajuste global para respetar el lienzo de 64x64. No se normaliza el tamaño de cada
pose por separado. La raíz horizontal se registra en la cuadrícula original para
que la alternancia de los pies no arrastre el personaje. Los frames exportados de
salto son ascenso, ápice, caída y preparación/aterrizaje. El dash usa sus cuatro
frames dedicados de 64×64, con el mismo anclaje (32,56).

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
se registran a y=176 y el último frame de muerte sostiene al anterior. El Tigre y
los maestros permanecen fuera de esta demo; el capitán usa `enemy.shield_guard`.

La verificación genera galerías en `artifacts/assets_*.png`, una vista de las
cajas del Tigre en ambas direcciones (`tiger_hitboxes.png`) y capturas del recorrido.
El recorrido automático usa las mismas acciones y reglas del juego.

Fondos por zona: `sky.png` de 640x360; `far.png`, `mid.png` y `foreground.png`
de 1280x360. Las capas desplazables deben repetir horizontalmente sin costuras.
El bosque conserva el panorama (0,30) y suma niebla/luz (0,12), bambú medio (0,55)
y primer plano (1,15), todos transparentes y con caché. Partículas: `leaf.png` de 8x8.
Cada tileset mide 256x256, con tiles de 16 px. Las primeras celdas se reservan
para superficie, relleno, borde izquierdo, borde derecho y plataforma.

Las rutas de audio están en `AUDIO_CATALOG`. Si faltan los WAV de espada, impacto,
Chi, devolución, daño, bloqueo, dash, recompensa, checkpoint y restauración, el
cargador sintetiza sonidos sencillos en memoria de forma local. Los archivos
aportados tienen prioridad. Si no hay dispositivo de audio, el juego sigue
funcionando. Si no existe `forest.ogg`, se reproduce `forest_ambience.wav`, ambiente
procedural local. No se modifican originales de arte.

## Comprobaciones

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --headless --frames 120 --screenshot artifacts/smoke.png
.\.venv\Scripts\python.exe tools/verify_demo.py
python tools/verify_generated_art.py
.\.venv\Scripts\python.exe tools/verify_art_integration.py
```

Los tests usan SDL dummy, sin abrir ventanas. `verify_demo.py` usa acciones normales
a través de `Game.step()`, con hitstop, sin teletransportes, salud artificial ni
bajas concedidas. Usa espada en el segundo tramo, devolución en los mixtos y
observa los tres patrones del capitán. Guarda capturas y tiempos por tramo en
`artifacts/demo_verification.json`. `--visible` muestra el mismo recorrido.

La ruta automática entra a los tramos en **0 / 25,77 / 56,07 / 103,64 s**.
Se completa en **131,24 s**, con capitán de **20,74 s**, 33 bajas y 14 devoluciones.
El tiempo final y la pelea del capitán se registran en
`artifacts/demo_verification.json`; el informe enlazado arriba recoge la medición
final. No se añaden esperas para forzar 120 s. Falta calibración subjetiva con
teclado y escucha real; no hay derrota por tiempo.

Las **101 pruebas** incluyen separación y turnos de soldados, dirección comprometida,
retirada tras dash, bordes de plataforma, aviso/velocidad/puntería de arqueros,
devolución elevada y contra primera línea, tres patrones a vida completa,
evasión con Conejo y castigo, ruptura de postura, restauración del checkpoint,
introducción omitible, ausencia de límite de tiempo, regreso desde los límites de
persecución, recuperación del capitán sin bloqueo infinito y animación real del
Conejo con seis frames, espejo y disipación, además de las regresiones de Yun/arte/HUD.
También cubren el salto que exige Conejo, coberturas, inicio seguro, segundo
checkpoint, diferencia entre fases y cierre omitible. Las capturas permiten revisar composición y avisos; queda la calibración subjetiva
con teclado y escucha real de los sonidos sintetizados.

## Archivos de esta entrega

- `forest_balance.py`: parámetros de IA y balance, tramos y distribución de encuentros.
- `enemies.py`: soldados, arqueros y `ForestCaptain`; `ForestGuardian` queda como alias
  de compatibilidad y `level.guardian` conserva el acceso usado por feedback/checkpoints.
- `levels.py`: mapa ampliado, coordinación, checkpoint, introducción, consejos y salida.
- `combat.py`: flechas calibradas y devolución de pendientes.
- `settings.py`: límites del bosque y alias de vida del capitán al balance central.
- `main.py`, `ui.py`: Enter para omitir, identidad narrativa, Conejo y capitán en el HUD.
- `assets_loader.py`: catálogo del Conejo y avisos sonoros de arco y ataque.
- `tools/process_assets.py`, `assets/processed_manifest.json` y
  `assets/sprites/effects/rabbit_trail.png`: extracción y registro del viento horizontal.
- `tests/test_game.py`, `tests/test_demo.py`, `tests/test_forest_tactics.py` y
  `tools/verify_demo.py`: regresiones, recorrido y medición de ritmo.
- `README.md`: encuentro, calibración, alcance y resultados reproducibles.

El capitán reutiliza el arte y las animaciones del soldado con escudo; los colores
y sonidos distinguen los patrones. Los recursos generados entregados se registran
con hashes y estados de revisión en `assets/generated_art_manifest.json`.
No se implementaron otros niveles, poderes ni guardado en disco.

## Auditoría histórica visual y HUD arcade — 4 de diciembre de 2026

Registro previo a esta revisión; sus conteos de assets y mediciones no describen
el estado actual. Consultar `assets/forest_manifest.json` y el informe del Nivel 1.

Registro histórico del arte antes del pulido jugable del 8 de diciembre. El
inventario de PNG se conserva; las referencias al alcance del Bloque 1 describen
la versión de entonces. El comportamiento vigente está documentado arriba.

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
# Inventario y mejoras de habilidades

`I` abre o cierra el inventario y pausa el juego. También está disponible desde
Pausa. Arriba/Abajo selecciona una receta; Enter o un clic en `COMBINAR` fabrica
el siguiente nivel. Esc/I vuelve al panel de origen o al juego.

Hay cuatro espacios, con una pila por material y hasta 9 unidades. Se recogen al
tocarlos; si la pila está llena, el sobrante permanece en el mundo. Los materiales
sin combinar no dan bonificaciones. Los brotes y provisiones siguen separados.

| Mejora | Materiales principal + secundario | I / II / III | Efecto 0 → I → II → III |
|---|---|---|---|
| Nudo del Conejo | Fibra de bambú + polvo de jade | 2+1 / 3+2 / 4+3 | Recarga: 4 / 3,5 / 3 / 2,5 s |
| Sello de canalización | Polvo de jade + tinta espiritual | 2+1 / 3+2 / 4+3 | Chi por disparo: 6 / 5,5 / 5 / 4,5 |
| Filo de retorno | Fragmento de bronce + tinta espiritual | 2+1 / 3+2 / 4+3 | Chi por impacto de espada: 3 / 4 / 5 / 6 |

El Conejo comienza listo. Su icono se rellena de abajo arriba durante la recarga.
Solo hay un impulso aéreo por aterrizaje; aterrizar no borra una recarga pendiente.
Una mejora se aplica al siguiente uso y no acorta una recarga que ya comenzó.
La devolución de flechas sigue recuperando 8 Chi.

Combina **1 fibra de bambú y 1 polvo de jade** en el inventario para preparar
una píldora de jade. Puedes llevar hasta tres. Pulsa **L** mientras juegas
para recuperar 1 punto de vida. Con vida llena, conservas la píldora.

Los faroles guardan juntos materiales, mejoras, píldoras, objetos restantes y recompensas
únicas de enemigos y bambúes. R o reintentar tras morir restaura ese estado exacto,
con vida/Chi restaurados y Conejo listo. Antes del primer farol se vuelve al estado
de entrada del nivel: el mercado conserva los materiales y mejoras heredados del
bosque. Una caída no letal conserva la progresión.
El guardado dura la sesión; cerrar el programa no crea una partida en disco.

## Nivel 2: Mercado ocupado

Vence al capitán del bosque, alcanza la salida y confirma **Seguir al mercado**.
La transición conserva materiales, orden de pilas, recetas, píldoras y vida máxima.
Restaura vida y Chi y prepara el dash. También hay acceso directo desde consola.

```powershell
.\.venv\Scripts\python.exe main.py --level market
```

El mercado mide 14528 px, con 33 tropas en nueve escuadras, coberturas,
ocho plataformas y tres faroles. Hay materiales para preparar una píldora
antes del farol de la escolta y un peldaño para alcanzar al arquero elevado.

Sigue al transporte de prisioneros y vence a su escolta para abrir la barrera. Acércate a la cinta roja
atada al carro para reconocer el rastro de Lian y cruza hacia la fortaleza.
Los mensajes son omitibles; el talismán permanece con Yun y su estela está completa
desde el bosque. La salida requiere la pista y a Yun con vida. El cierre anuncia
el siguiente nivel.

Los faroles guardan juntos mundo, inventario, mejoras y pista. R/muerte conserva lo
guardado y revierte lo posterior; Yun mantiene el Conejo también al reiniciar.
El mercado utiliza silencio musical explícito y los SFX sintetizados existentes.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --level market --headless --frames 120 --screenshot artifacts/market/owned_talisman/market_smoke.png
.\.venv\Scripts\python.exe tools/verify_market.py
.\.venv\Scripts\python.exe tools/verify_market.py --from-forest
```

[Informe del nivel 2](docs/market-level-report.md) y
[contratos y archivos de arte](assets/market/manifest.json).
Originales en `assets/market/originals/`; `tools/prepare_market_art.py` prepara
derivados separados. Las capturas y resultados actuales están en `artifacts/market/owned_talisman/`.
