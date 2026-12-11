# Nivel 2: Mercado ocupado — dificultad alta

## Revisión del tramo final · 11 de diciembre de 2026

- El farol de salida guarda la pista aunque Yun lo cruce saltando. Los otros faroles también se activan al pasar en el aire.
- La barrera abre al vencer al último guardia. El objetivo indica cuántos quedan y la flecha de guía señala al más cercano, con un aviso especial para el arquero elevado.
- Un peldaño da acceso al arquero de la plataforma alta. El segundo farol está más cerca de la escolta. Tras ella, un solo carro lleva la cinta y la calle hasta la salida es más corta.
- Antes del segundo farol hay fibra de bambú y polvo de jade para preparar una píldora de jade desde el inventario. Se guarda con el resto de la progresión y recupera 1 punto de vida al pulsar L.

| Punto del recorrido | X |
|---|---:|
| Farol antes de la escolta | 11840 |
| Barrera de la escolta | 13576 |
| Cinta de Lian | 13856 |
| Farol tras reconocer la pista | 14160 |
| Salida | 14464 |

## Revisión de dificultad anterior

Actualizado el 10 de diciembre de 2026. Python 3.12.10 / Pygame 2.6.1.

## Análisis y decisión de diseño

La versión anterior repetía nueve tríos con un único atacante global, tres
plataformas y el primer farol en X11072. El piloto la completaba en 125,49 s con
vida mínima 4/5. Había poca presión combinada y demasiada repetición; fallar al
final del primer tramo obligaba a repetir casi todo el mercado.

La revisión aumenta las decisiones simultáneas y la variedad de formaciones.
No aumenta el daño, la vida de las tropas, ni cambia física, controles,
inventario, estadísticas de Yun o balance del bosque. La dificultad procede de
combinar amenazas y aprovechar menos oportunidades de ataque.

- **Presión legible:** hasta dos preparaciones/ataques, con desfase de 0,30 s
  en cada escuadra. Solo un enemigo cuerpo a cuerpo puede preparar/atacar a la
  vez. Puede acompañarlo un arquero, o pueden alternarse dos arqueros.
- **Nueve encuentros distintos:** introducción mixta de dos tropas; control de
  caballero/escudo/arco; arqueros elevados; parejas de arqueros a distinta altura;
  cierre de seis tropas. La escolta combina dos líneas de espada con arco de
  suelo y elevado, sin añadir jefe ni poderes.
- **Siete perchas transitables:** los arqueros elevados tienen suelo físico
  visible. Saltar para atacarlos expone a las flechas del otro tirador; quedarse
  abajo permite devolverlas, pero exige controlar la primera línea.
- **Tres controles de calle:** delante de las murallas X2304/X5200/X8704 hay
  patrullas mixtas. Cargar J durante 1,2 s sigue inmovilizando a Yun: despejar
  la zona hace segura la apertura. No se exige matar a todas las patrullas para
  avanzar; una evasión bien ejecutada también es válida. La escolta final sí
  debe caer para reconocer la cinta.
- **Recuperación entre tramos:** faroles X5632 y X11072 antes de los sectores
  duros; el último, X14656, conserva la pista ya reconocida. Hay once coberturas
  de aproximación y un suministro de +2 vida/+24 Chi, de un solo uso.

La entrada conserva un margen seguro de unos 1000 px y la primera carretilla.
No hay límite de tiempo, oleadas infinitas, daño de contacto añadido ni disparos
que empiecen fuera de cámara. Se conservan los avisos de espada de 0,46 s y de
caballero de 0,66 s. El arquero avisa durante 0,64 s y fija puntería los últimos
0,22 s. Toda la calibración está en `market_balance.py`.

| Parámetro | Antes | Ahora |
|---|---|---|
| Enemigos / escolta final | 27 / 3 | 33 / 6 |
| Ataques simultáneos | 1 | 2, máximo un corte |
| Flechas | 310 px/s | 350 px/s |
| Soldado: velocidad / recuperación efectiva | 96 px/s / 0,464 s | 112 px/s / 0,424 s |
| Arquero: recuperación efectiva | 0,745 s | 0,643 s |
| Caballero: velocidad / recuperación | 78 px/s / 0,82 s | 92 px/s / 0,76 s |
| Vida: lancero / arquero / escudo / caballero | 36 / 24 / 90 / 108 | 36 / 24 / 90 / 108 |
| Daño por impacto enemigo | 1 | 1 |
| Plataformas / coberturas | 3 / 9 | 7 / 11 |
| Checkpoints | X11072, X14656 | X5632, X11072, X14656 |

## Historia confirmada por el usuario

**Yun tiene el Talismán del Conejo durante toda la aventura. Los soldados
secuestran a Lian, su novia. El talismán ayuda a Yun a llegar hasta ella.**

La guía narrativa anterior conserva la versión en la que Yun recuperaba el
talismán en el mercado. El README y este informe describen la trama actual.

El bosque termina al vencer al capitán y seguir al transporte hacia el mercado.
En el Mercado ocupado Yun combate a la escolta y reconoce la cinta roja de Lian,
atada al carro de prisioneros. La pista conduce a la Fortaleza del Tigre, donde
continuará el rescate. La salida requiere jugador vivo, pista reconocida y llegar
al extremo del mapa.

## Corrección implementada

- `Player` y `Level` comienzan con `rabbit_owned=True` en ambos niveles. El talismán
  permanece con Yun al morir, reiniciar o continuar desde el bosque.
- Shift vuelve a presentarse como **Impulso del Conejo** desde el principio. El HUD
  muestra el icono normal y la estela conserva su intensidad completa desde el bosque.
- Se eliminaron el estado `rabbit_recovered`, el activador de recogida, la reliquia
  flotante sobre el carro y el mensaje «Mi talismán... Ahora voy por ti, Lian».
- El objetivo del mercado es seguir al transporte, vencer a la escolta y encontrar
  la cinta. La pista se reconoce por proximidad una vez vencida la escolta final.
  Omitir textos no completa objetivos.
- Los snapshots restauran pista, enemigos, obstáculos, inventario, recetas y vida
  máxima. El segundo farol requiere reconocer la pista. El Conejo siempre se conserva.
- Se corrigieron introducciones, encabezados, consejos, guía, HUD y cierre. El cierre
  anuncia que el poder del Conejo ayudará a Yun a llegar hasta Lian.

La corrección conserva movimiento, saltos, dash, cooldown, invulnerabilidad, daño,
mejoras y controles. También conserva las carretillas rompibles, murallas con
carga de espada y caballeros dragón presentes en el proyecto al iniciar esta tarea.

## Plano actual

Mapa de 15360×384 px, suelo Y320, resolución interna 640×360, FIXED_DT=1/120.

| Sector | X | Objetivo |
|---|---|---|
| Calle tomada | 0–4096 | Pareja mixta y control de caballero, escudo y arco antes de la muralla |
| Fuego entre tejados | 4096–8192 | Arquero elevado, primera pareja de tiradores y primer farol |
| Cerco | 8192–11264 | Dos parejas de arqueros y tropas de bloqueo; alcanzar el segundo farol |
| Última escolta | 11264–13824 | Aproximación con cobertura y seis defensores del transporte |
| Pista y salida | 13824–15360 | Reconocer la cinta en X14336 y salir por X15296 |

Hay 33 tropas en nueve escuadras, cinco carretillas, tres murallas,
siete plataformas y tres faroles. Se conservan los seis caballeros dragón.
Los puestos y carros narrativos
son decoración; las colisiones y activadores son independientes del alfa.

## Recursos

La corrección narrativa reutiliza el arte existente. El carro de la escolta usa
`prop.forest_story[3]`; el de prisioneros usa `prop.prison_cart`, con la cinta
`prop.lian_ribbon` atada a su lateral. El icono del Conejo se muestra en el HUD.

Los [contratos y rutas finales](../assets/market/manifest.json) documentan los
recursos adaptados a partir de los [originales](../assets/market/originals/).
`tools/prepare_market_art.py` prepara derivados separados. Música del mercado:
silencio explícito; SFX sintetizados existentes.

## Verificación del diseño difícil

| Comprobación | Resultado |
|---|---|
| Suite completa tras integrar main | **143 pruebas OK**, [registro](../artifacts/market/hard_mode/merge_tests.log) |
| Campaña bosque → mercado | Ambas victorias, progreso trasladado y Conejo presente todo el tiempo |
| Bosque | 131,24 s, 33 bajas, 14 devoluciones, dos fases del capitán y ambos faroles |
| Mercado | **144,62 s**, 33 bajas, 15 devoluciones, vida mínima **1/5** y final 5 |
| Presión medida | 9 impactos recibidos; máximo dos ataques y presión conjunta de arco/espada confirmada |
| Obstáculos | Cinco carretillas y tres murallas superadas con entradas normales |
| Eventos del mercado | Faroles 44,67 / 104,06 / 135,34 s; pista 133,09 s; salida 139,39 s activos |
| Arranque | Smoke de mercado de 10 frames con captura |
| Presentación | Suite de HUD/modales/clics en 640×360, 1280×720, 1920×1080 y 1400×900 |
| Reinicios/transición | Pista e inventario vuelven al snapshot; el Conejo se conserva |

Los 144,62 s incluyen hitstop; `event_times` mide tiempo activo del mundo y lo
excluye. El piloto usa `Game.step()` y entradas normales, sin teletransportes,
bajas concedidas, salud artificial ni física diferente. No fabrica mejoras.

El tramo anterior al segundo farol acumula cinco impactos, recuperando dos en
las provisiones; la escolta recibe cuatro. La vida final se restaura en el último
farol, por lo que **no sirve como medida de dificultad**. La mínima y el daño
por encuentro sí permiten detectar dónde está la presión.

Las ocho pruebas nuevas cubren la concurrencia, el desfase, la duración real de
avisos, puntería fija, prohibición de iniciar disparos fuera de cámara, soporte
de perchas, coberturas de escolta, provisiones, reinicios y aislamiento del bosque.
Además se migraron cinco regresiones del prototipo remoto al mercado actual en
`tests/test_market_mechanics.py`; su antiguo balance queda sustituido por
`market_balance.py`. Se conserva el historial del prototipo en Git.

Resultados y capturas actuales en [hard_mode](../artifacts/market/hard_mode/):
[campaña completa](../artifacts/market/hard_mode/campaign_verification.json),
[fuego cruzado](../artifacts/market/hard_mode/market_crossfire.png),
[escolta](../artifacts/market/hard_mode/market_escort.png),
[pista](../artifacts/market/hard_mode/market_clue.png) y
[cierre](../artifacts/market/hard_mode/market_victory.png).
El piloto confirma una ruta viable con estadísticas base, sin mejoras, reinicios,
teletransportes, bajas concedidas ni curaciones artificiales. La dificultad humana
requiere una partida con teclado: revisar especialmente lectura de flechas a dos
alturas, ventanas del Conejo y pelea final con recursos bajos.

## Ejecutar

```powershell
.\.venv\Scripts\python.exe main.py --level market
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools/verify_market.py --from-forest
```

El piloto y la revisión de capturas no sustituyen una partida humana para valorar
la dificultad y las sensaciones. El audio se prueba con SDL dummy y dispositivo
no disponible; la mezcla en altavoces físicos queda fuera de esta verificación.
