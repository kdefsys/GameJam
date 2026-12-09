---
name: pygame-gameplay
description: Implementar y ajustar movimiento, combate y enemigos en juegos Pygame.
---

Antes de modificar, revisar los módulos y convenciones existentes.

En este proyecto:
- Mantener la simulación con FIXED_DT y separar update de draw.
- Conservar la independencia entre sprites y colisiones.
- Ajustar el balance del bosque en forest_balance.py.
- Registrar sprites y animaciones en CATALOG de assets_loader.py.
- Mantener anticipación, ataque y recuperación legibles en enemigos.
- Conservar los controles y mecánicas existentes salvo cambios solicitados.

Verificación:
- Ejecutar las pruebas relacionadas con el cambio.
- Para cambios amplios, ejecutar:
  .\.venv\Scripts\python.exe -m unittest discover -s tests
- Para comprobar el arranque y dibujo:
  .\.venv\Scripts\python.exe main.py --headless --frames 10
- Indicar qué aspectos necesitan una partida manual.