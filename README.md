# Tres personas hacen un tigre

Videojuego de acción 2D creado con Pygame. El jugador llega a un reino de
fantasía inspirado en China para rescatar a Mei. Tres guías prometen ayudarlo,
pero conocen las trampas demasiado bien. El recorrido tiene dos niveles: el
bosque de bambú, que conduce al reino, y las calles de un mercado, que terminan
en la entrada del palacio. Allí ocurre el enfrentamiento final: los tres guías
se transforman en un tigre.

Los escenarios usan una paleta de tinta, jade, rojo bermellón y dorado, con
faroles, tejados curvos, bambú, un palacio y leones guardianes. Los gráficos se
dibujan con formas de Pygame; no hacen falta archivos de arte adicionales.

## Ejecutar

Requiere Python y las dependencias de `requirements.txt`. En Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Controles y reglas

- **Moverse:** WASD o flechas.
- **Atacar:** ESPACIO. Derrota a la criatura de cada nivel para abrir la salida.
- **Trampas del jefe:** atrae al tigre a los pinchos y pulsa **E** junto a una
  palanca dorada. Solo las trampas pueden herir al tigre.
- **Victoria:** derrota al tigre y rescata a Mei.
- **Derrota:** perder las cinco vidas o agotar el límite de cinco minutos.

El menú muestra los controles antes de empezar. Durante los dos niveles,
observa los pinchos y presta atención a los comentarios de los guías.
