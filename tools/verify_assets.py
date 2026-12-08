"""Verificación reproducible de la integración con Pygame/SDL dummy.

    .venv/Scripts/python.exe tools/verify_assets.py

Guarda pruebas visuales en artifacts/ y recorre el Bloque 1 con acciones normales.
No incorpora al jefe al nivel; muestra sus cajas mediante el contrato compartido.
"""
import json
import logging
import os
from pathlib import Path
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame
import settings as cfg
from assets_loader import CATALOG
from main import Game

OUT = ROOT / "artifacts"


def galleries(game):
    assets = game.assets
    font = pygame.font.Font(None, 16)
    rows = []
    for state in ("idle", "run", "jump", "attack_sword", "cast_chi", "talisman", "hurt", "death"):
        frames = assets.frames("yun." + state)
        stride = 6 if state == "attack_sword" else 8
        for i in range(0, len(frames), stride):
            rows.append((state + f" {i}", frames[i:i+stride]))
    image = pygame.Surface((1160, len(rows)*140+20))
    image.fill((42, 48, 58))
    for r, (label, frames) in enumerate(rows):
        y = 20 + r*140
        image.blit(font.render(label, False, "white"), (4, y+16))
        for c, frame in enumerate(frames):
            x = 130+c*128
            image.blit(pygame.transform.scale(frame, (128, 128)), (x, y))
            pygame.draw.line(image, (80, 220, 140), (x, y+112), (x+127, y+112))
    pygame.image.save(image, str(OUT / "assets_yun.png"))

    image = pygame.Surface((1160, 6*175))
    image.fill((42, 48, 58))
    for r, name in enumerate(("lancer", "archer", "shield_guard", "mei", "shen", "bao")):
        key = ("enemy." if r < 3 else "boss.") + name
        image.blit(font.render(name, False, "white"), (4, r*175+10))
        for c, frame in enumerate(assets.frames(key, "idle")):
            image.blit(pygame.transform.scale(frame, (160, 160)), (130+c*166, r*175))
    pygame.image.save(image, str(OUT / "assets_characters.png"))

    keys = ("prop.bamboo", "prop.wall", "prop.talismans", "trap.spikes", "trap.launcher",
            "trap.platform", "projectile.arrow", "projectile.chi", "fx.sword", "fx.dragon", "fx.ox", "fx.rooster")
    image = pygame.Surface((1160, len(keys)*155))
    image.fill((42, 48, 58))
    for r, key in enumerate(keys):
        image.blit(font.render(key, False, "white"), (4, r*155+10))
        for c, frame in enumerate(assets.frames(key)):
            factor = min(3, 135//max(frame.get_size()))
            size = (frame.get_width()*factor, frame.get_height()*factor)
            image.blit(pygame.transform.scale(frame, size), (150+c*160, r*155+5))
    pygame.image.save(image, str(OUT / "assets_props_vfx.png"))

    spec = CATALOG["boss.tiger"]
    image = pygame.Surface((1024, 448))
    image.fill((42, 48, 58))
    for row, state in enumerate(("idle", "stagger")):
        for col, facing in enumerate((1, -1)):
            feet = (256+512*col, 200+224*row)
            origin = (feet[0]-128, feet[1]-176)
            image.blit(assets.image("boss.tiger", animation=state, facing=facing), origin)
            image.blit(font.render(f"{state} facing {facing} / core x1.5", False, "white"), (512*col+12, 224*row+4))
            pygame.draw.rect(image, (100, 180, 255), (*origin, *spec.frame), 1)
            for kind, color in (("body", (90, 255, 155)), ("hurtbox", (255, 140, 80)), ("core", (255, 235, 90))):
                pygame.draw.rect(image, color, spec.world_rect(feet, kind, facing), 1)
            pygame.draw.circle(image, (255, 255, 255), feet, 2)
    pygame.image.save(image, str(OUT / "tiger_hitboxes.png"))


def main():
    logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
    OUT.mkdir(exist_ok=True)
    game = Game(headless=True)
    try:
        manifest = json.loads((cfg.ASSETS_DIR / "processed_manifest.json").read_text(encoding="utf-8"))
        by_path = {s.path: key for key, s in CATALOG.items()}
        for path in manifest["outputs"]:
            assert game.assets.is_real(by_path[path]), path
        assert game.level.use_panorama
        for _ in range(120):
            game.step()
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1)])
        assert game.debug
        game.draw()
        pygame.image.save(game.canvas, str(OUT / "integration_debug.png"))
        galleries(game)

        previous_x, blocked, captured = 0, 0, False
        for tick in range(3600):
            player = game.player
            x = player.rect.centerx
            targets = [t for t in game.level.damageable_targets() if t.alive]
            target = min(targets, key=lambda t: abs(t.rect.centerx-x)) if targets else None
            goal = target.rect.centerx if target else 1490
            direction = 1 if goal > x else -1
            distance = abs(goal-x)
            held, pressed = {"jump": True}, set()
            if target and distance < 400: held["chi"] = True
            overlap = target and player.rect.bottom-32 < target.rect.bottom and player.rect.bottom-4 > target.rect.top
            stop = target and distance < 40 and overlap and player.facing == direction
            if not stop: held["right" if direction > 0 else "left"] = True
            if target and distance < 62 and tick % 18 == 0 and player.facing == direction:
                pressed.add("sword")
            blocked = blocked+1 if x == previous_x and not stop else 0
            jump = (direction > 0 and 465 < x < 505) or (direction < 0 and 586 < x < 625) or blocked > 15
            if target and target.rect.bottom < player.rect.bottom-20 and distance < 100: jump = True
            if player.on_ground and jump:
                pressed.add("jump")
                blocked = 0
            previous_x = x
            player.update(cfg.FIXED_DT, held, pressed, game.level, game.combat)
            game.level.update(cfg.FIXED_DT, player, game.combat)
            game.combat.update(cfg.FIXED_DT, game.level, player)
            assert player.health > 0, "El recorrido debe sobrevivir con las reglas originales"
            if 800 < x < 1100 and not captured and (player.combo >= 0 or game.combat.projectiles):
                game.draw()
                pygame.image.save(game.canvas, str(OUT / "integration_combat.png"))
                captured = True
            if game.level.finished: break
        assert game.level.finished and game.level.kills == 5
        game.draw()
        pygame.image.save(game.canvas, str(OUT / "integration_victory.png"))
        print(json.dumps({"processed_pngs_loaded": len(manifest["outputs"]),
                          "simulation_steps": tick+1, "kills": game.level.kills,
                          "health": game.player.health, "F1": game.debug,
                          "panorama": game.level.use_panorama, "scale": game.scale,
                          "victory": game.level.finished, "artifacts": str(OUT)}, indent=2))
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
