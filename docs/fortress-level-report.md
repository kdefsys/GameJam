# Nivel 3 · Fortaleza del Tigre

## Referencia y diagnóstico

La referencia es `28cd4d6`, con árbol limpio y **150 pruebas aprobadas**. El arranque de 120 cuadros y las capturas de Pygame confirmaron una fortaleza de 10 880 px con dos faroles, ocho huecos, 22 plataformas de un sentido, patrullas, cinco trampas, tres sellos, un combate y el rescate. Se conservaron cuadros del menú, los tramos, los maestros, los avisos y el rescate. Algunas posiciones y estados de la referencia se encuadraron con fixtures de captura. Las imágenes posteriores del recorrido se tomaron durante la partida automatizada por teclado.

| Problema | Evidencia de la referencia | Consecuencia | Prioridad | Solución aplicada | Verificación |
| --- | --- | --- | --- | --- | --- |
| Aterrizaje del Tigre ligado a Yun | El área se construía a partir de `player.rect.left`; `aim_x` se guardaba sin gobernar el vuelo | Alejarse del punto anunciado podía causar daño igualmente | P0 | Objetivo limitado al espacio físico, vuelo hacia ese punto y área anclada al aterrizaje | Fixture mueve a Yun después del aviso. Aterrizaje y colisión coinciden |
| Garra y aliento desalineados | La garra activa quedaba entre y=204 y y=272 con Yun de pie entre y=286 y y=320; el aviso partía del centro y el golpe del borde | El golpe terrestre podía pasar sobre Yun y la marca no representaba la zona activa | P0 | La señal, la actividad y el daño comparten geometría, con bandas terrestres saltables | Regresión de garra y aliento y capturas en actividad |
| Dirección y bloqueo del jefe | Una devolución aceptada giraba al Tigre y entraba en `stagger`. Un remate o devolución podía reiniciar ese estado sin límite | La dirección dejaba de ser fiable y una cadena podía anular el patrón | P0 | Dirección fija hasta completar el ataque. Las devoluciones conservan el daño y dan hasta 0,22 s extra en la recuperación en curso | Golpes desde el lado opuesto durante el aviso y serie sostenida de remates y devoluciones |
| Lanzadores sin compromiso | La dirección se calculaba al disparar y el ciclo avanzaba fuera de cámara | Una flecha podía entrar desde fuera del encuadre o salir en dirección imprevista | P0 | Activación cercana y visible, dirección fija, carril con cuenta atrás y vida de flecha limitada | Fixture sale de cámara, vuelve a entrar y cruza al otro lado durante el aviso |
| Final y reja sin continuidad espacial | Lian aparecía a la izquierda de la reja y se reposicionaba respecto de Yun en cada dibujo | El bloqueo y el rescate contaban cosas distintas; Lian podía deslizarse sobre obstáculos | P0 | Celda tras el portón, reja animada durante la liberación y seguimiento a velocidad constante en un tramo llano | Bloqueo de salida sin Lian y recorrido completo posterior |
| Sellos activados por combate y pérdida de progreso | Los sellos eran blancos de espada, Chi y devoluciones; un error apagaba los anteriores | El combate podía generar cambios de objetivo ambiguos y obligar a retroceder mucho | P1 | E cerca del sello, símbolos numerados, nombres en español, orden en HUD y error que conserva sellos encendidos | Orden correcto, error tras Conejo y restauración con faroles |
| Ciclos del jefe poco diferenciados | La fase 2 intentaba un salto y lo reemplazaba por garra a corta distancia; varios relojes se aceleraban juntos | El jefe podía ocultar su patrón distintivo | P1 | La fase 2 arranca con salto y ondas, y conserva los tiempos de lectura de garra y aliento | Todos los patrones previstos observados durante la ruta base |
| Galerías y secuencia visual repetitivas | Las tomas iniciales mostraban fondos muy parecidos y plataformas regulares; el salón tenía columnas dependientes del borde visible | Menos referencias para orientarse y poca distinción entre zonas | P2 | Galerías ancladas al mundo, salas con paletas y estandartes propios, bordes transitables marcados y trono de referencia | Comparaciones de recorrido, Tigre y cierre |
| Reintentos y cine | El reinicio repetía la transformación y el mensaje de omisión mostraba la tecla usada para otro flujo | Se perdía tiempo y una entrada retenida podía salir de escena hacia el combate | P1 | Se conserva haber visto la introducción durante la sesión. Espacio omite, Esc pausa y las entradas retenidas requieren liberación | Prueba de pausa, omisión y primer reintento desde el segundo farol |
| Feedback sin caducidad | Capturas de validación mostraron el aviso de materiales varios tramos después | El texto competía con el suelo y el jefe | P3 | Caducidad durante la simulación y limpieza de avisos al empezar escenas | Capturas de combate y rescate revisadas tras el ajuste |

La posibilidad de quedar encajonado se comprobó aparte. El cuerpo del Tigre recibe impactos, y Yun puede atravesarlo incluso junto al límite. El riesgo llega de las áreas activas, las ondas y la posición elegida al leer el aviso.

## Recorrido y curva

El recorrido actual mide **10 176 px**. Los faroles siguen en x=3520 y x=7200. La salida se adelanta a x=10 064 para cerrar con una huida llana. Yun corre a 160 px/s, salta hasta 64,2 px y el impulso base recorre 57,6 px en 0,16 s. Los peldaños encadenados suben 48 px. Los huecos normales miden 96–112 px y el de la galería mide 160 px. La ruta usa el Conejo en ese cruce, sin cambiar la física.

| Tramo | Intención y lectura | Presión, alternativas y recuperación |
| --- | --- | --- |
| Escalinata imperial · 0–2048 | Presentar bordes dorados, primer pincho con cuenta atrás y sello del Conejo | El primer hueco tiene pasarela alta. Puedes usar el suelo y saltar en el momento de reposo, o subir. Hay espacio para aterrizar antes del sello y para leer a los defensores de la escalera |
| Galería de guardia · 2048–4096 | Combinar arquero en altura, cobertura y puente roto de 160 px | Puedes cubrirte, devolver con J o salir del carril por arriba. En el hueco, conserva el impulso para después del ápice y busca la orilla marcada. El primer farol concede vida y Chi después del cruce |
| Tres sellos · 4096–6960 | Mezclar cambios de altura, prioridad de amenazas y control del carril | Dragón ocupa una plataforma de 48 px junto al arquero. El carril del segundo lanzador tiene cobertura. Tigre está detrás de los pinchos y cerca de una pareja de guardia. Puedes despejar, distraer o esquivar a los guardias. Las provisiones restauran hasta 2 de vida y 30 Chi. La puerta indica el siguiente sello pendiente |
| Ante el trono · 6960–8048 | Cerrar la prueba de sellos y marcar una pausa antes del examen final | Segundo farol tras la puerta, sin trampas alrededor. La luz cálida y el corredor limpio dan tiempo para usar inventario o consultar la guía |
| Tigre espiritual · 8048–9120 | Leer y ceder espacio durante el aviso. Recuperar distancia para castigar | El combate admite salir del área, pasar al lado opuesto, saltar el aliento o devolver la onda. La segunda fase añade un aterrizaje comprometido y dos ondas. Las barreras de arena se retiran con la derrota |
| Rescate y huida · 9120–10 176 | Liberar tensión y resolver el objetivo de la historia | La llave cae donde termina el combate. E recoge la llave y E abre la reja. Lian camina con pasos animados y la salida espera a ambos. El tramo final tiene suelo continuo y ninguna trampa |

El objetivo de diseño para una primera partida humana sin reinicios es de **2–4 minutos**, incluido el tiempo de lectura, recuperación y elección de ruta. La trayectoria guiada establece una referencia de **94,22 s** con pasos a 120 Hz y escenas completas. El tiempo humano y la percepción de la dificultad siguen pendientes.

## Tigre Espiritual

Los tiempos de actividad son relativos al inicio de la ejecución. Durante la recuperación, la marca jade acompaña la pose de agotamiento. La defensa ámbar acompaña las aproximaciones y ataques comprometidos. La espada y el Chi hacen daño durante la recuperación. Las ondas que Yun devuelve hacen daño al Tigre también durante su ataque. El cuerpo no inflige daño por contacto.

| Ataque | Señal visual y sonora | Anticipación | Alcance real y actividad | Respuestas | Recuperación | Diferencia entre fases |
| --- | --- | --- | --- | --- | --- | --- |
| Garra | Pose de garra, rectángulo con barra ámbar y aviso corto | 0,65 s. Lado fijado al inicio | Rectángulo de 112×48 px desde 8 px dentro del borde frontal. Activo 0,08–0,27 s | Sal de la marca, cruza al otro lado o usa el Conejo. Un salto completo supera el borde superior si empieza a tiempo | 0,88 s tras 0,36 s de ejecución | Fases 1 y 2, tiempos iguales |
| Aliento bajo | Banda de aviso baja, aliento visible y rugido grave | 0,84 s. Lado fijado al inicio | 224×26 px, desde 38 hasta 12 px sobre el suelo. Activo 0,12–0,37 s | Salta con la señal, retrocede fuera de la banda o pasa detrás | 1,10 s tras 0,49 s de ejecución | Fases 1 y 2, y en la fase 2 puede suceder al salto y a la garra |
| Salto y ondas | Marca del impacto en el suelo, rugido de carga y golpe al caer | 0,88 s, luego 0,72 s de vuelo. Punto fijo hasta 230 px del despegue y dentro de la arena | Impacto de 128×32 px durante 0–0,12 s del aterrizaje. Dos ondas desde los bordes a 210 px/s, con caja de 28×18 px y vida de 2,8 s | Abandona la marca durante el aviso y el vuelo. Salta las ondas o devuélvelas con J | 1,30 s tras 0,15 s de impacto. Una devolución durante esa ventana añade como máximo 0,22 s | Exclusivo de fase 2; abre la fase incluso si Yun está cerca |

El balance está en `fortress_balance.py`. El Tigre tiene 480 puntos y entra en la segunda fase al llegar al 62 %. La referencia jugada registró golpes de 30–40 puntos por oportunidad durante gran parte de la primera fase y 172 en un ciclo de salto, devolución y castigo. El umbral adelantado permite que la garra y el aliento reaparezcan antes de acabar la segunda fase con una ruta eficiente. El paso entre fases conserva el contrato del ataque que el jefe ya haya iniciado. Las barreras laterales limitan el espacio, pero dejan espacio para cruzar el cuerpo y cambiar de lado.

## Checkpoints y estados

| Estado | Al activar un farol | Al morir o usar R |
| --- | --- | --- |
| Yun | Guarda posición y vida máxima. Rellena vida y Chi | Reaparece en el farol con recursos completos y sin instancia previa de dash, combo, carga o defensa temporal |
| Inventario y recompensas | Guarda materiales, mejoras, provisiones recogidas, botín restante y recompensas ya emitidas | Restaura la instantánea. Un cambio posterior se vuelve a obtener jugando |
| Soldados | Guarda vida, posición y bajas | Restaura esas propiedades. Los supervivientes retoman desde reposo y vuelven a anunciar ataques |
| Sellos y puerta del trono | Guarda símbolos encendidos y estado de apertura | Restaura el orden hasta ese farol. El segundo conserva los tres sellos y el permiso de entrar |
| Jefe, llave y rescate | El segundo farol está antes del salón | El combate, la llave y la liberación se repiten desde ese farol. La presentación ya vista se omite en el reintento durante la misma sesión |
| Trampas y proyectiles | Se guarda al jugador fuera del carril de peligro | Se retiran proyectiles y efectos. Las trampas comienzan desarmadas y entregan el aviso completo al volver a su zona |

La historia conserva el Talismán del Conejo inicial y el secuestro de Lian. Se puede pausar el relato inicial y las secuencias de fortaleza. La llave aparece después de una derrota real, la animación de la reja ocurre con la simulación de movimiento parada y omitir el rescate requiere haberlo iniciado con la llave.

## Dirección de arte y recursos

Piedra oscura, laca cálida y ribetes de bronce conectan el exterior con las salas. La galería usa madera cobriza, los sellos un fondo frío, la antesala recupera el oro y la arena pasa a tonos vino. Los relieves de la piedra y el brocado tienen menos contraste que los personajes y las señales de combate. La marca de recuperación del Tigre es jade y las zonas activas de ataque son bermellón. El fondo exterior reaparece en la huida.

| Clasificación | Recursos existentes y comprobación |
| --- | --- |
| Existente y validado | `assets/backgrounds/fortress/{sky,far,mid}.png` carga capas desplazadas por módulo. `assets/sprites/tiles/fortress_tiles.png` aporta terreno; se aplican variantes de relleno y remates de bordes. Yun, lanceros, arqueros, escudos y caballeros siguen usando sus atlas y anclajes del catálogo. Se revisaron fotogramas en suelo, salto y ataque |
| Existente que necesitó adaptación | `assets/sprites/bosses/{mei,shen,bao}.png` usa canalización a 10 fps, poses de espera a 6 fps y poses caídas precalculadas. `spirit_tiger.png` usa anticipación, ejecución y agotamiento alineados con el reloj jugable. Frame de 256×192, anclaje (128,176), atlas original 12×8, con 6–12 frames por fila; paso de 10 fps, caída a 8 fps y ejecución temporizada por ataque. Se conservaron los PNG base |
| Existente que necesitó adaptación | `assets/sprites/traps/{spikes,arrow_launcher}.png` usa estados y dirección de los lanzadores. Ambos atlas son de 4 frames de 32×32. Los proyectiles `arrow.png`, `ground_wave.png` y `chi_bolt.png` mantienen sus atlas y el recorte de dibujo del catálogo. Se añadieron sprites para el aviso de las trampas, la cuenta de carga, el carril y el brillo de devolución |
| Opcional | `foreground.png` queda disponible en el catálogo de arte. La fortaleza jugable usa brasas altas y deja despejada el área de combate. Las ilustraciones de `animacion/` continúan en el relato inicial |
| Faltantes de la auditoría visual | Señal de salida en dos estados, arcón de provisiones, barreras de la arena, jambas, remates de plataformas y cantos de huecos. También faltaban sprites de anticipación y alcance, apoyo del Tigre, destellos de combate, canalización y polvo de cinemática |
| Arte de prototipo | Se reemplazaron los ocho atlas de sellos, reja, trono, llave, cobertura, Lian, estandartes y salón con los contratos de abajo |
| Defectos puntuales | Se limpiaron las celdas fuera de las secuencias del Caballero Dragón. Los 30 cuadros usados conservan sus píxeles. El apoyo de los maestros caídos se calcula desde el límite visible de cada pose rotada |

Los atlas de `assets/sprites/fortress/` son RGBA y de una fila. Los cuatro cuadros del salón son opacos y repiten desde la mitad de una columna compartida. Las bases del salón y de los props se recortaron y ajustaron a la escala del juego. Los remates y efectos se compusieron a resolución nativa para respetar el suelo y las áreas de advertencia. El generador de prototipos exporta a `artifacts/fortress/legacy-art/`.

| Ruta dentro de `assets/sprites/fortress/` | Registro en CATALOG | Uso | Frame y disposición | Cadencia y anclaje |
| --- | --- | --- | --- | --- |
| `seal.png` | `fortress.seal` | Conejo, Dragón y Tigre | 56×72, 6 columnas; tres apagados y tres activos | Cambio por interacción, (28,72) |
| `gate.png` | `fortress.gate` | Portón de los sellos y reja de Lian | 64×192, 5 columnas de cerrado a abierto | Reja a 5 cuadros/s durante la escena, (32,192) |
| `throne.png` | `fortress.throne` | Punto de referencia junto a la celda | 192×144, 1 cuadro | Estático, (96,144) |
| `key.png` | `fortress.key` | Llave junto al punto de derrota | 32×24, 2 columnas | Brillo a 3 cuadros/s, (16,12) |
| `cover.png` | `fortress.cover` | Cobertura de flechas | 32×48, 1 cuadro | Estático, (16,48) |
| `lian.png` | `fortress.lian` | Prisionera, liberación, reposo y paso | 48×64, 11 columnas; 1 atada, 3 al levantarse, 1 en reposo, 6 de paso | Liberación a 4 cuadros/s. Paso cada 8 px, hasta 22,5 cuadros/s. (24,64) |
| `banner.png` | `fortress.banner` | Un estandarte por tramo | 72×104, 6 variantes | Estático, (36,0) |
| `hall.png` | `fortress.hall` | Arquerías de las cuatro salas interiores | 320×288, 4 variantes | Estático, (0,0) |

La opción `--music` del generador conserva la exportación de `assets/audio/music/fortress.wav` y `assets/audio/music/boss.wav`. Son bucles mono originales a 22 050 Hz, de 12,48 s y 7,36 s, registrados en `AUDIO_CATALOG`. Mezclan pedal grave, notas pulsadas y golpe corto. El volumen de las dos pistas se ajusta a 0,65 para dejar margen a los avisos. El rugido de 0,52 s y el golpe de trampa se sintetizan y se almacenan en memoria mediante el cargador existente. El juego arranca y dibuja con el mezclador desconectado.

## Mediciones y reproducción

| Resultado | Acceso directo | Campaña bosque → mercado → fortaleza |
| --- | --- | --- |
| Estadísticas de entrada | 5 vida máxima, 100 Chi, mejoras 0/0/0 | 5 vida máxima, 100 Chi, Conejo / Canalización / Retorno I, materiales 7/6/7/6 conservados al entrar |
| Fortaleza / jefe | 94,22 s / 20,98 s | 94,22 s / 20,98 s |
| Vida mínima / final, daño, muertes | 4 / 5, 1 de daño, 0 muertes y 0 reinicios | 4 / 5, 1 de daño, 0 muertes y 0 reinicios |
| Entradas y objetivos | 18 saltos, 1 impulso, 3 devoluciones incluida 1 onda, 2 faroles, 3 sellos, llave, Lian y salida | Los mismos hitos |
| Fases y ataques | Fase 1, garra y aliento. Fase 2, salto, garra y aliento | Los mismos patrones |

La pasada de campaña midió 131,24 s en el bosque y 144,62 s en el mercado, y combinó materiales del recorrido con clics en inventario. Las mejoras de nivel I reducen el coste o la recarga y aumentan la recuperación de Chi. La ruta eficiente usa un único dash y no agota el Chi, por lo que repite el tiempo de combate en esta muestra.

| Tramo | Entrada (s) | Hasta el siguiente (s) | Daño recibido |
| --- | --- | --- | --- |
| Escalinata | 0,00 | 12,55 | 0 |
| Galería | 12,55 | 12,89 | 0 |
| Sellos | 25,44 | 18,81 | 1 |
| Antes del trono | 44,25 | 6,80 | 0 |
| Arena, escenas, llave y reja | 51,05 | 37,42 | 0 |
| Huida | 88,47 | 5,76 | 0 |

La suite aprobó **162 pruebas**, incluidas 15 de fortaleza. El arranque headless de 120 cuadros terminó correctamente y la comprobación de carga validó **81 recursos reales, sin avisos**. La prueba de fortaleza entrega eventos de teclado y usa `Game.step()` con física y salud normales. Las regresiones de ventanas, bloqueos, daño, rescate y checkpoints sitúan actores en condiciones controladas. La medición de render previa a la renovación usó SDL dummy y 56 partículas en tres encuadres. El percentil 95 fue de 8,82–10,13 ms a 640×360 y de 10,44–12,10 ms a 1280×720, únicamente para el dibujo en caliente.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe main.py --level fortress
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe main.py --headless --frames 10
.\.venv\Scripts\python.exe main.py --level fortress --headless --frames 120
.\.venv\Scripts\python.exe tools/verify_fortress.py
.\.venv\Scripts\python.exe tools/verify_fortress.py --campaign
```

En el menú, usa flechas y Enter/Espacio o ratón. Selecciona una tarjeta y confirma **Comenzar**. Esc o **Volver** regresa a la portada. F11 alterna pantalla completa. En partida, E interactúa, H abre la guía, I abre inventario y R reinicia en el último farol. La prueba automatizada acepta `--visible`.

La evidencia local se guardó en `artifacts/fortress/`.

- [Recorrido antes y después](../artifacts/fortress/comparacion-recorrido.png), [Tigre y avisos](../artifacts/fortress/comparacion-tigre.png) y [menú, selector y rescate](../artifacts/fortress/comparacion-cierre.png).
- [Recorrido base](../artifacts/fortress/route.json), [campaña](../artifacts/fortress/campaign.json), [medición de render](../artifacts/fortress/render.json) y [suite](../artifacts/fortress/tests.log).
- [Revisión de los seis tramos](../artifacts/fortress/revision-recorrido.png), [revisión de combates y cinemáticas](../artifacts/fortress/revision-efectos.png) y [render a 120 cuadros](../artifacts/fortress_visual_check.png).

La revisión visual se hizo con capturas de la ruta automatizada. La salida bloqueada se revisó en un encuadre controlado y la salida habilitada se capturó durante la huida, antes del panel de victoria.
