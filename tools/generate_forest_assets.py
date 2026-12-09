"""Arte procedural exclusivo del bosque. Ejecutar con el entorno del juego.

Píxeles enteros, RGBA sin suavizado y paleta muestreada visualmente del panorama.
No modifica conceptos, personajes ni recursos de otros niveles.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
import wave
from array import array

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pygame
from assets_loader import AssetLoader, CATALOG


def generate():
    pygame.init()
    pygame.display.set_mode((1, 1))
    outputs = {}

    def save(key, surface):
        path = ROOT / "assets" / CATALOG[key].path
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surface, str(path))
        outputs[CATALOG[key].path] = dict(size=list(surface.get_size()),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(), placeholder=False)

    def canvas(size):
        return pygame.Surface(size, pygame.SRCALPHA)

    far = canvas((1280, 360))
    for x in (60, 480, 900):
        pygame.draw.polygon(far, (255, 227, 159, 14),
                            ((x, 0), (x + 24, 0), (x + 174, 290), (x + 76, 290)))
    for y in range(178, 290):
        alpha = round(10 * math.sin((y - 178) / 112 * math.pi))
        pygame.draw.line(far, (200, 219, 174, alpha), (0, y), (1279, y))
    save("bg.forest.far", far)

    rng = random.Random(91)
    mid = canvas((1280, 360))
    for x in (180, 504, 1064):
        for dx, top in ((0, 92), (12, 117), (-9, 136)):
            pygame.draw.line(mid, (45, 78, 53, 40), (x + dx, 260), (x + dx - 9, top), 5)
            for y in range(top + 10, 250, 19):
                pygame.draw.line(mid, (151, 168, 93, 48), (x + dx - 4, y), (x + dx + 1, y))
                pygame.draw.polygon(mid, (61, 99, 57, 45),
                                    ((x + dx, y), (x + dx + 23, y - 14), (x + dx + 7, y - 3)))
    save("bg.forest.mid", mid)

    foreground = canvas((1280, 360))
    for x in (22, 1250):
        for i in range(12):
            dx, rise = rng.randint(-34, 34), rng.randint(12, 60)
            pygame.draw.polygon(foreground, (25, 56, 39, 145),
                                ((x, 360), (x + dx, 360 - rise), (x + dx // 3 + 3, 355)))
    save("bg.forest.foreground", foreground)

    # El suelo conserva el patrón de tierra existente y ahora es un PNG real.
    tiles = canvas((256, 256))
    assets = AssetLoader()
    for index in range(256):
        tile = canvas((16, 16))
        assets._terrain(tile, "tiles.forest", index)
        if index == 4:
            tile.fill((0, 0, 0, 0))
            for y in (1, 6, 11):
                pygame.draw.rect(tile, (55, 80, 43), (0, y, 16, 5))
                pygame.draw.line(tile, (151, 166, 83), (0, y), (15, y))
            pygame.draw.line(tile, (214, 181, 113), (4, 0), (4, 15))
        tiles.blit(tile, ((index % 16) * 16, (index // 16) * 16))
    save("tiles.forest", tiles)

    cover = canvas((32, 48))
    cover.fill((38, 49, 35))
    for x in (1, 9, 17, 25):
        pygame.draw.rect(cover, (76, 102, 49), (x, 2, 6, 45))
        pygame.draw.line(cover, (146, 159, 77), (x + 1, 3), (x + 1, 45))
        for y in (12, 29, 45):
            pygame.draw.line(cover, (177, 171, 102), (x, y), (x + 5, y))
    for y in (7, 38):
        pygame.draw.rect(cover, (87, 66, 42), (0, y, 32, 3))
        pygame.draw.line(cover, (205, 175, 105), (0, y), (31, y))
    pygame.draw.line(cover, (235, 210, 132), (0, 0), (31, 0), 2)
    save("prop.forest_cover", cover)

    def cart(surface, x, y):
        for wx in (x + 16, x + 55):
            pygame.draw.circle(surface, (29, 38, 32), (wx, y + 32), 10)
            pygame.draw.circle(surface, (145, 124, 73), (wx, y + 32), 8, 2)
            pygame.draw.line(surface, (145, 124, 73), (wx - 6, y + 26), (wx + 6, y + 38))
        pygame.draw.polygon(surface, (94, 72, 46), ((x, y + 6), (x + 64, y + 6), (x + 60, y + 28), (x + 7, y + 28)))
        for yy in (7, 14, 23):
            pygame.draw.line(surface, (184, 150, 88), (x + 5, y + yy), (x + 61, y + yy))
        pygame.draw.line(surface, (99, 82, 47), (x + 62, y + 26), (x + 87, y + 18), 3)
        pygame.draw.polygon(surface, (178, 76, 60), ((x + 42, y + 3), (x + 50, y + 3), (x + 54, y + 19), (x + 46, y + 16)))

    props = canvas((384, 48))
    pygame.draw.ellipse(props, (48, 62, 46), (4, 35, 56, 12))
    pygame.draw.polygon(props, (100, 112, 75), ((8, 43), (17, 25), (37, 22), (56, 38), (53, 44)))
    pygame.draw.lines(props, (154, 162, 108), False, ((13, 37), (24, 27), (36, 26)), 2)
    pygame.draw.polygon(props, (178, 76, 60), ((35, 20), (43, 20), (54, 30), (47, 29), (48, 37), (40, 32)))
    pygame.draw.rect(props, (78, 67, 40), (112, 27, 26, 18))
    pygame.draw.ellipse(props, (174, 146, 82), (108, 23, 34, 10))
    pygame.draw.ellipse(props, (96, 90, 48), (116, 25, 16, 5), 1)
    pygame.draw.line(props, (51, 62, 38), (131, 32), (135, 44), 3)
    pygame.draw.rect(props, (69, 67, 45), (216, 26, 6, 20))
    pygame.draw.polygon(props, (140, 112, 63), ((206, 23), (218, 16), (234, 27), (214, 29)))
    pygame.draw.polygon(props, (153, 65, 50), ((217, 29), (227, 32), (225, 42), (215, 38)))
    cart(props, 289, 3)
    save("prop.forest_story", props)

    outro = canvas((256, 64))
    outro.fill((28, 49, 43))
    pygame.draw.circle(outro, (187, 172, 103), (194, 23), 17)
    for x, height in ((171, 27), (208, 38), (239, 25)):
        pygame.draw.rect(outro, (53, 76, 56), (x, height, 16, 64 - height))
        pygame.draw.polygon(outro, (93, 112, 72), ((x - 7, height), (x + 8, height - 7), (x + 23, height)))
    pygame.draw.polygon(outro, (100, 107, 65), ((65, 64), (158, 40), (177, 40), (127, 64)))
    cart(outro, 31, 12)
    pygame.draw.line(outro, (229, 196, 113), (129, 31), (153, 31), 2)
    pygame.draw.polygon(outro, (229, 196, 113), ((153, 31), (147, 27), (147, 35)))
    save("ui.forest_outro", outro)

    # Ambiente discreto: drones pentatónicos y viento filtrado, bucle sin saltos.
    rate, duration = 22050, 12
    samples, noise = array("h"), 0.0
    for i in range(rate * duration):
        t = i / rate
        noise = .97 * noise + .03 * rng.uniform(-1, 1)
        fade = min(1, t / .35, (duration - t) / .35)
        tone = sum(math.sin(math.tau * frequency * t) * amplitude
                   for frequency, amplitude in ((110, 100), (165, 45), (220, 32)))
        samples.append(round(fade * (tone + noise * 850)))
    path = ROOT / "assets/audio/music/forest_ambience.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())
    outputs[str(path.relative_to(ROOT / "assets")).replace("\\", "/")] = dict(
        seconds=duration, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), placeholder=False)
    (ROOT / "assets/forest_manifest.json").write_text(json.dumps(dict(
        generator="tools/generate_forest_assets.py", outputs=outputs), indent=2), encoding="utf-8")
    pygame.quit()
    print(f"Generados {len(outputs)} recursos exclusivos del bosque.")


if __name__ == "__main__":
    generate()
