# Mini inventario y mejoras de habilidades

Especificación propuesta · 9 de diciembre de 2026.

Este documento define lo que se debe implementar. Los nombres, recetas y cifras
completan la idea del jugador con decisiones de diseño propuestas. En esta entrega
solo se crea el documento; las mecánicas descritas todavía no están programadas.

## 1. Experiencia buscada

Yun empieza con el Talismán del Conejo disponible. Su icono permite reconocer de un
vistazo cuándo puede usarlo. Durante el recorrido recoge materiales que se apilan
en un mini inventario de **cuatro espacios**. Puede combinarlos para mejorar el
Conejo, la canalización de Chi y la recuperación de Chi con la espada.

Las mejoras se aplican al fabricarlas y se acumulan hasta un límite. El jugador
elige entre especializar una habilidad o repartir los recursos. El bosque debe
poder completarse sin fabricar ninguna mejora.

Decisiones de alcance:

- Los cuatro espacios contienen **objetos/materiales**, no cuatro talismanes.
- El icono del Conejo aparece al lado del inventario, sin ocupar un espacio.
- Los materiales se recogen automáticamente al tocarlos y se combinan manualmente.
- Los materiales sin combinar no dan bonificaciones; así no se cuentan dos veces.
- El resultado de una combinación es un nivel de mejora aplicado a la habilidad.
  Se registra en la progresión y no necesita un quinto espacio de inventario.
- La primera versión mejora habilidades existentes. Buey, Gallo y Dragón siguen
  reservados para los siguientes bloques.

## 2. Lo que existe hoy y condiciona la implementación

| Área | Estado actual observado | Consecuencia |
|---|---|---|
| Conejo | `Shift` activa el dash de `player.py`; cooldown de 0,65 s, velocidad de 360 px/s y duración de 0,16 s. | El indicador debe representar este dash real. |
| Uso aéreo | Solo hay un dash aéreo antes de aterrizar. | Completar el cooldown en el aire no concede otro impulso. |
| Configuración reservada | `TALISMAN_SETTINGS["rabbit"]` contiene otros valores para bloques futuros. | No usar esos valores para cambiar accidentalmente el Conejo actual. |
| Chi | Un proyectil cuesta 6; un impacto válido de espada en enemigo recupera 3; devolver una flecha recupera 8. | Las mejoras propuestas parten de estas cantidades. |
| Renderizado | Mundo a 640×360; UI a resolución nativa dentro del viewport. | Inventario, iconos y textos pertenecen a la capa de UI. |
| Checkpoints | `Level._snapshot()` guarda el mundo; `Level.restart()` lo restaura y llama a `Player.restore()`, que reconstruye al jugador. | Se debe guardar y reaplicar la progresión expresamente. |
| Temporización | Simulación con `FIXED_DT`; pausa, guía e hitstop detienen la actualización del jugador. | El cooldown conserva esa misma política temporal. |

Pasar de **0,65 s a 4 s** multiplica el cooldown base por aproximadamente 6,15.
Es un cambio de balance solicitado, no un ajuste puramente visual. Hay que probar
los cuatro huecos del bosque, los encuentros y el capitán con la habilidad sin
mejorar. No modificar salto, geometría ni colisiones para ocultar un problema de ritmo.

## 3. Indicador del Talismán del Conejo

### Presentación

Usar `ui.talisman_rabbit` dentro de un marco de madera/bronce con detalles jade.
Mostrar `SHIFT` y el nivel de mejora, por ejemplo `Conejo II`. Mantener el estilo
de la UI y la tipografía actual. No añadir una barra horizontal independiente:
**el propio icono será la barra de recarga**.

Al activar un impulso válido:

1. El icono se convierte en una silueta casi negra, conservando su transparencia.
2. Recupera su color original desde abajo hacia arriba según el tiempo restante.
3. Al completarse, muestra un destello jade breve, sin tapar el mundo.

Usar una copia oscurecida del sprite y superponer una región del sprite original.
No modificar las superficies originales que comparte la caché de assets.

### Cálculo y estados

Guardar la duración efectiva al iniciar cada uso:

```text
duración_del_uso = cooldown_efectivo_del_Conejo
restante = duración_del_uso
progreso = clamp(1 - restante / duración_del_uso, 0, 1)
```

El decremento ocurre en `update`, nunca en `draw`. Mientras está recargando se puede
mostrar una cifra con un decimal. Al comenzar la partida y después de reaparecer,
el icono empieza completo y el cooldown en cero.

| Situación | Indicador |
|---|---|
| Listo y con impulso aéreo disponible | Color completo, marco jade y `SHIFT`. |
| Cooldown pendiente | Silueta con relleno progresivo y segundos restantes. |
| Cooldown completo pero dash aéreo ya gastado | Icono completo, marco apagado y `AL ATERRIZAR`; no mostrar `LISTO`. |
| Cooldown pendiente y dash aéreo gastado | Mostrar la recarga y una pequeña marca de aterrizaje requerido. |
| Bloqueo temporal por daño o un ataque no cancelable | Conservar el progreso; no ejecutar ni consumir otro uso. |

Solo un dash aceptado inicia la recarga. Pulsar Shift cuando no se puede usar no
reinicia el contador. Aterrizar restablece el permiso aéreo, pero no borra un
cooldown pendiente. Un impulso sigue sin consumir Chi.

Si se fabrica una mejora durante una recarga, la recarga actual mantiene su
duración original. La reducción se aplica al siguiente uso. Así el relleno no salta
ni se puede reiniciar el cooldown abriendo el inventario.

## 4. Inventario de cuatro espacios

### Materiales propuestos

| ID estable | Objeto | Identidad visual | Uso |
|---|---|---|---|
| `bamboo_fiber` | Fibra de bambú | Haz de fibras verde claro | Mejorar la recarga del Conejo. |
| `jade_dust` | Polvo de jade | Bolsita o fragmentos luminosos | Conejo y eficiencia de Chi. |
| `bronze_fragment` | Fragmento de bronce | Pieza de arma rota, tono cobrizo | Recuperar más Chi con la espada. |
| `spirit_ink` | Tinta espiritual | Frasco oscuro con sello dorado | Eficiencia y recuperación de Chi. |

Reglas exactas:

- Cuatro espacios, una pila por tipo, máximo **9 unidades por pila**.
- Si ya existe ese material, se apila en su espacio. Si no existe, usa el primer
  espacio vacío. El orden se mantiene durante el intento.
- Al gastar la última unidad, el espacio queda vacío; no desplazar las otras pilas.
- Cada espacio muestra icono y cantidad legible, incluso cuando hay una unidad.
- Si una recogida excede el límite, recoger solo lo que cabe y dejar el resto en el
  mundo. Si no cabe nada, conservar el objeto y dar un aviso breve sin repetirlo
  cada frame; rearmar el aviso al salir del área de recogida.
- Nunca sustituir ni eliminar materiales automáticamente.
- En esta versión solo existen estos cuatro tipos. Mantener igualmente la regla
  de rechazo cuando un tipo nuevo no cabe, para que el modelo no pierda objetos.

La mochila es compacta, cerca del HUD izquierdo, con un icono de Conejo separado y
una fila de cuatro espacios debajo. Como propuesta de disposición, usar el área
de diseño aproximada X12–124, Y74–124; adaptar la franja narrativa y la depuración
para evitar solapamientos. Mantener libre la parte inferior y el centro del juego.
No mostrar descripciones extensas mientras el jugador se mueve.

## 5. Combinaciones y mejoras acumulables

### Recetas

Cada habilidad tiene niveles 0–III. El nivel 0 es la habilidad base. Una combinación
sube exactamente un nivel y consume los materiales de la siguiente tabla.

| Mejora | Material principal | Material secundario | I | II | III |
|---|---|---|---|---|---|
| Nudo del Conejo | Fibra de bambú | Polvo de jade | 2 + 1 | 3 + 2 | 4 + 3 |
| Sello de canalización | Polvo de jade | Tinta espiritual | 2 + 1 | 3 + 2 | 4 + 3 |
| Filo de retorno | Fragmento de bronce | Tinta espiritual | 2 + 1 | 3 + 2 | 4 + 3 |

Las cifras de las columnas son unidades de material principal + secundario.
Por ejemplo, Conejo II requiere haber fabricado Conejo I y gastar **3 fibras y
2 polvos de jade adicionales**. No permite saltarse niveles.

### Efectos y límites iniciales

| Parámetro | Nivel 0 | I | II | III |
|---|---:|---:|---:|---:|
| Cooldown del Conejo | 4,0 s | 3,5 s | 3,0 s | 2,5 s |
| Coste de cada proyectil de Chi | 6 | 5,5 | 5 | 4,5 |
| Chi recuperado por impacto válido de espada en enemigo | 3 | 4 | 5 | 6 |

Aplicar los valores por nivel desde los datos de balance. No ir restando una
cantidad sobre una estadística ya modificada, porque eso acumularía errores al
restaurar checkpoints. El Chi actual sigue limitado por `CHI_MAX`.

Las bonificaciones son automáticas y permanentes hasta restaurar un checkpoint
anterior o comenzar una partida nueva. Los materiales se consumen una sola vez.
La espada conserva su regla de un impacto por objetivo y ataque; golpear bambú o
un escudo que bloquea no concede Chi adicional. La devolución de flechas mantiene
su recuperación actual de 8.

En el nivel III, la receta queda marcada como `MÁXIMO` y no vuelve a consumir
materiales. No hay desmontaje, reembolso ni cambio de especialización en la
primera versión. El panel comunica el efecto antes de confirmar la combinación.

### Flujo de combinación

- `I` abre/cierra el inventario detallado y pausa la simulación.
- Añadir `INVENTARIO Y MEJORAS` al menú de pausa, reorganizando su altura para que
  siga cabiendo a 640×360.
- Al abrirlo desde el juego, Esc/I regresa al juego. Desde Pausa, vuelve a Pausa.
  No apilarlo sobre Cómo jugar: reemplazar el panel y conservar el destino de regreso.
- Mostrar las cuatro pilas y tres tarjetas de receta. Cada tarjeta incluye nivel,
  materiales disponibles/requeridos y efecto actual → siguiente efecto.
- Arriba/Abajo selecciona una receta; Enter o el botón `COMBINAR` la ejecuta.
  Permitir también seleccionar y combinar con ratón.
- Las recetas sin materiales muestran lo que falta. Enter o un clic no consume
  nada y da feedback breve. Una receta al máximo tampoco produce cambios.
- Validar requisitos, descontar ambas pilas y subir de nivel como una operación
  única. Cerrar el panel o un evento repetido no debe repetir la fabricación.
- Vaciar acciones de juego pendientes al entrar/salir. I, Enter y los clics del
  panel no disparan espada, Chi ni dash al volver.

Ejemplo: con 4 fibras y 2 polvos, fabricar Conejo I deja 2 fibras y 1 polvo,
aplica 3,5 s para el próximo uso y muestra `Conejo I · 4,0 → 3,5 s`.
Conejo II aparece todavía inaccesible: le faltan 1 fibra y 1 polvo.

## 6. Obtención y ritmo del bosque

Usar recogidas predeterminadas y recompensas únicas con IDs estables. Evitar
generación aleatoria en esta versión para poder reproducir y probar el recorrido.
Los objetos no son sólidos y no modifican las colisiones del jugador.

Primera lección propuesta: fibras sobre terreno seguro cerca de X160 y X320;
primer polvo de jade cerca de X704. Se puede fabricar Conejo I antes del segundo
hueco. Mostrar una sola vez `I: combina materiales para mejorar el Conejo`, sin
obligar a abrir un modal. Se puede continuar con los materiales sin gastar.

Presupuesto inicial de materiales disponibles en el nivel, incluidos esos objetos:

| Tramo | Fibras | Polvo de jade | Bronce | Tinta |
|---|---:|---:|---:|---:|
| Movilidad, X0–4096 | 4 | 2 | 0 | 0 |
| Espada, X4096–8192 | 3 | 3 | 4 | 2 |
| Arqueros, X8192–12288 | 2 | 4 | 5 | 5 |
| Total | 9 | 9 | 9 | 7 |

Este presupuesto permite llevar cualquiera de las tres mejoras hasta III si se
prioriza, pero no maximizar las tres simultáneamente. Es una propuesta de balance
para validar, no una garantía de duración de partida.

Repartir el presupuesto entre objetos visibles, recompensas asignadas a ciertos
bambúes y enemigos concretos. La suma debe coincidir con la tabla. No entregar la
misma recompensa cada vez que se golpea un objetivo: solo una vez al destruirlo o
derrotarlo. No esconder recursos necesarios para la primera receta tras ese mismo
tipo de mejora. Ningún objeto debe requerir un impulso aéreo adicional.

Conservar el brote de vida y las provisiones actuales como recompensas separadas;
no consumen uno de los cuatro espacios. El capitán no requiere fabricación previa.

## 7. Checkpoints, muerte y persistencia

El farol guarda juntos el mundo y la progresión:

- Contenido y orden de los cuatro espacios, con sus cantidades.
- Niveles de las tres mejoras.
- IDs y cantidades restantes de recogidas, incluidas recogidas parciales.
- Recompensas ya emitidas por enemigos/bambúes y estado de los emisores.

La fabricación es provisional hasta activar un farol. Al morir y reintentar, o
presionar R, se restaura exactamente el inventario, mejoras y objetos del último
checkpoint. Mostrar esta regla en el panel: `Los faroles guardan tus materiales y mejoras`.
Antes del primer farol se restaura el estado inicial, sin materiales ni mejoras.

El reinicio restaura vida/Chi según las reglas actuales y deja el Conejo listo.
Reaplicar las mejoras después de `Player.restore()` para que su reconstrucción no
las borre. Los snapshots deben ser copias independientes, sin compartir listas
mutables con el estado de la partida.

Una caída que solo causa daño y devuelve a `safe_feet` conserva materiales y
mejoras. Solo el reinicio real del checkpoint provoca la restauración anterior.
No puede duplicarse una recompensa recogiendo, fabricando y reiniciando: la
restauración debe revertir a la vez gasto, mejora y disponibilidad del objeto.

La primera versión guarda durante la sesión. Cerrar el programa no crea una
partida persistente en disco; esa función queda para una ampliación posterior.

## 8. Organización técnica propuesta

| Archivo | Trabajo que debe realizarse |
|---|---|
| `progression.py` — nuevo | Modelo sin dependencia de Pygame: cuatro pilas, añadir con sobrante, fabricar, niveles, estadísticas derivadas y serialización del snapshot. |
| `progression_balance.py` — nuevo | Catálogo de materiales, límites de pila, recetas, costes por nivel y tablas de efectos. |
| `forest_balance.py` | Ubicaciones/IDs de recogidas y asignación de recompensas a encuentros. Mantener aquí el balance espacial del bosque. |
| `settings.py` | Conectar el cooldown base del Conejo a los nuevos datos; conservar las constantes físicas y separar la configuración reservada de talismanes futuros. |
| `player.py` | Leer el cooldown y coste de Chi efectivos; guardar duración inicial de cada recarga. Mantener dash aéreo único, cancelaciones, daño y movimiento actuales. |
| `combat.py` | Usar la recuperación efectiva de Chi en impactos válidos de espada, respetando `CHI_MAX` y las reglas de impacto. |
| `levels.py` | Recogidas no sólidas, recompensas únicas y guardado/restauración conjunta del mundo y la progresión. |
| `main.py` | Poseer el estado de progresión, inyectarlo donde corresponda, gestionar I y el regreso entre paneles sin filtrar entradas al juego. |
| `ui.py` | Icono con recarga, cuatro espacios, cantidades y panel de recetas; mantener coordenadas nativas de UI y navegación por teclado/ratón. |
| `assets_loader.py` | Registrar cuatro iconos de materiales en `CATALOG` y sus sprites de recogida si son distintos; reutilizar `ui.talisman_rabbit`. Añadir fallbacks legibles. |
| `tests/` | Regresiones del modelo, integración, recarga, UI y checkpoints. |
| `README.md` | Documentar I, recetas, recarga y persistencia en faroles. |

Mantener la progresión separada de `Player.restore()` y suministrar los valores
efectivos mediante una interfaz común. UI, jugador y combate deben leer el mismo
estado. Evitar modificar constantes globales al recoger o fabricar un objeto.

Los iconos oscuros y rellenos se generan para presentación, con caché por escala.
No necesitan una secuencia de PNG para cada porcentaje de cooldown. Los sprites
de objetos del mundo conservan coordenadas y resolución internas.

## 9. Orden recomendado de implementación

1. Crear el modelo y los datos de balance, con pruebas de apilado, límites y recetas.
2. Integrar estadísticas efectivas en jugador/combate y verificar el cooldown base
   de 4 s en una ruta sin mejoras antes de distribuir materiales.
3. Dibujar el icono del Conejo con sus estados, temporizador y relleno progresivo.
4. Implementar recogidas y los cuatro espacios del HUD.
5. Añadir el panel de combinación y sus controles.
6. Integrar snapshots, restauración, recompensas únicas y anti-duplicación.
7. Distribuir materiales, actualizar la guía y ajustar el ritmo tras una partida.
8. Ejecutar la suite completa y las comprobaciones visuales y de recorrido.

## 10. Criterios de aceptación y verificación

### Inventario y fabricación

- Siempre hay exactamente cuatro espacios; cada pila admite 0–9 unidades y no
  existen dos pilas del mismo material.
- La recogida parcial conserva el sobrante en el mundo. Las cantidades y los
  snapshots no pueden hacerse negativos ni exceder los límites.
- Cada receta consume cantidades exactas y produce un solo nivel. Probar los tres
  niveles de cada receta, materiales insuficientes y nivel máximo.
- Verificar el ejemplo 4 fibras + 2 polvos → Conejo I + 2 fibras + 1 polvo.
- El estado restaurado produce las mismas estadísticas derivadas sin aplicar dos
  veces una bonificación.

### Conejo, física y combate

- El icono empieza completo; un uso válido lo oscurece y se rellena durante el
  cooldown efectivo. Al 50 % de tiempo debe verse aproximadamente medio icono.
- No se permite otro uso hasta completar el tiempo; intentos rechazados no lo
  reinician. La UI no anuncia disponibilidad aérea si ya se gastó el impulso.
- Pausa, Cómo jugar, Inventario e hitstop congelan el contador de acuerdo con la
  política actual; dos llamadas a `draw()` no cambian ningún tiempo de juego.
- Fabricar durante la recarga no altera el progreso del uso en curso.
- Conservar aproximadamente 57,6 px de recorrido nominal, barrido contra paredes,
  salto variable, coyote time, plataformas y un dash aéreo por aterrizaje.
- El Chi descuenta el coste efectivo de cada disparo y la espada devuelve la
  cantidad efectiva por impacto válido; no superar `CHI_MAX` ni multiplicar ganancias.
- Completar el bosque con nivel 0 de mejoras. Revisar especialmente los huecos
  sucesivos y el capitán con 4 s de cooldown.

### Checkpoints y entradas

- Probar recoger → fabricar → farol → recoger/fabricar más → R: se recuperan
  exactamente el inventario y mejoras del farol, con sus objetos correspondientes.
- Repetir esa secuencia con una muerte, una recogida parcial y una recompensa de
  enemigo/bambú. Ninguna secuencia produce materiales adicionales.
- Una caída no letal conserva la progresión; iniciar una partida nueva la vacía.
- I/Esc conserva el estado previo de pausa. Teclado, ratón y cambios de resolución
  no dejan clics o ataques pendientes al cerrar el inventario.

### Suite de pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Conservar las regresiones de físicas y colisiones. Revisar las pruebas y el piloto
de `tools/verify_demo.py` que dependen de la frecuencia antigua del dash. Si una
expectativa cambia por el nuevo balance, actualizar solo esa expectativa de forma
explícita; no mantener un cooldown distinto para tests ni eliminar aserciones de
seguridad. El piloto debe aprender a esperar disponibilidad en terreno seguro.

### Smoke test

```powershell
.\.venv\Scripts\python.exe main.py --headless --frames 10
.\.venv\Scripts\python.exe main.py --headless --frames 10 --screenshot artifacts/inventory.png
```

Añadir una prueba de integración que abra Inventario, realice una combinación
válida y dibuje el resultado: el arranque de diez frames no verifica por sí solo
esa funcionalidad. Probar también fullscreen y redimensionado con bandas.

### Partida y revisión visual

Revisar a 640×360, 1280×720 y una resolución mayor: texto nítido, cantidades
legibles, cuatro espacios dentro del viewport, relleno correcto del sprite y
ausencia de solapamientos con historia, consejos y depuración. Una partida manual
debe valorar si los 4 s aportan decisiones interesantes sin convertir los saltos
y la pelea en esperas repetidas. Los valores de las tablas se ajustan con esa
evidencia, manteniendo el alcance y las reglas del sistema.
