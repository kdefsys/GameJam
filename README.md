# Tres personas hacen un tigre

Plataformas 2D de desplazamiento lateral creado con Pygame. La cámara sigue al
jugador y el fondo se desplaza a distintas velocidades para dar profundidad.
El jugador atraviesa tres niveles en un reino de fantasía inspirado en China
para rescatar a Mei: el bosque de bambú, las calles del mercado y el palacio.
Tres guías prometen ayudarlo, pero conocen las trampas demasiado bien. En el
palacio revelan su forma verdadera: un tigre.

Los escenarios usan una paleta de tinta, jade, rojo bermellón y dorado, con
faroles, tejados curvos, bambú, un palacio y leones guardianes. El personaje y
los escenarios usan gráficos originales dibujados con formas de Pygame; no se
requieren archivos de arte adicionales.

## Ejecutar

Requiere Python y las dependencias de `requirements.txt`. En Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Controles y reglas

- **Moverse:** A/D o flechas izquierda/derecha.
- **Saltar:** W o flecha arriba.
- **Atacar:** ESPACIO. Derrota a la criatura de cada nivel para abrir el camino.
- **Trampas del jefe:** atrae al tigre a los pinchos y pulsa **E** junto a una
  palanca dorada. Solo las trampas pueden herir al tigre.
- **Victoria:** derrota al tigre y rescata a Mei.
- **Derrota:** perder las cinco vidas o agotar el límite de cinco minutos.

El menú muestra los controles antes de empezar. Salta sobre los pinchos, cruza
los huecos entre plataformas y presta atención a las trampas de los guías.
