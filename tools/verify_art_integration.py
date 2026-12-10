"""Capturas reproducibles de integración; fixtures visuales, sin editar el arte.

La prueba de recorrido normal sigue estando en tools/verify_demo.py.
"""
import hashlib
import json
import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from assets_loader import CATALOG
from forest_balance import CHECKPOINTS
from main import Game
from art_review import ArtReview

OUT = ROOT / "artifacts/yun-art-integration"


def main():
    logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((cfg.ASSETS_DIR/"generated_art_manifest.json").read_text(encoding="utf-8"))
    before = {item["path"]: hashlib.sha256((cfg.ASSETS_DIR/item["path"]).read_bytes()).hexdigest()
              for item in manifest["outputs"]}
    game = Game(headless=True)
    game.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=1280, h=720)])
    assets = game.assets
    by_path = {spec.path: key for key, spec in CATALOG.items()}
    loaded = []
    for item in manifest["outputs"]:
        if item["path"].startswith("candidates/"):
            continue
        key = by_path[item["path"]]
        assert assets.is_real(key), key
        loaded.append(key)
    assert len(loaded) == 35
    assert ("bg.forest.candidate", "default") not in assets.cache
    shots = []

    def capture(name):
        game.draw()
        pygame.image.save(game.window, str(OUT/(name+".png")))
        shots.append(name)

    def position(feet):
        game.player.restore(feet)
        game.player.on_ground = True
        game.level.camera.follow(game.player, 0, immediate=True)
        game.combat.reset()
        game.level.message_time = 0
        game.level.banner_age = 10
        game.level.hints.clear()
        game.level.tutorial_feedback_time = 0
        game.pending.clear()
        game.held_keys.clear()

    capture("normal")
    for facing, name in ((1, "right"), (-1, "left")):
        position((1320, 320))
        game.player.facing = facing
        game.pending.add("dash")
        for frame in range(4):
            for _ in range(4 if frame == 0 else 5):
                game.step()
            assert len(game.combat.trails) == 1
            capture(f"dash-{name}-{frame}")
        for _ in range(13):
            game.step()
        capture(f"trail-{name}-dissipating")

    position((4130, 320))
    game.player.start_sword()
    game.player.attack_time = .1
    game.combat.update(cfg.FIXED_DT, game.level, game.player)
    assert game.combat.sparks and not game.combat.particles
    for frame in range(4):
        capture(f"hit-{frame}")
        game.combat.update_feedback(.05)

    position((CHECKPOINTS[0]-64, 320))
    capture("checkpoint-off")
    game.player.teleport((CHECKPOINTS[0], 320))
    game.player.on_ground = True
    game.level.update(cfg.FIXED_DT, game.player, game.combat)
    assert game.level.checkpoint_index == 1
    game.player.teleport((CHECKPOINTS[0]-64, 320))
    for frame in range(5):
        game.level.time = frame/8
        capture(f"checkpoint-on-{frame+1}")
    position((9050, 320))
    capture("terrain-cover")
    position((game.level.guardian.rect.centerx-140, 320))
    game.level.guardian.alerted = True
    game.level.guardian.health = round(game.level.guardian.max_health*.37)
    game.level.guardian.update(cfg.FIXED_DT, game.level, game.player, game.combat)
    game.player.health, game.player.chi = 3, 37
    assert game.level.camera.view.colliderect(game.level.guardian.rect)
    capture("boss-hud")
    for material in ("bamboo_fiber", "jade_dust", "bronze_fragment", "spirit_ink"):
        game.progression.add(material, 9)
    game.inventory_open = True
    capture("inventory")
    for size in ((640, 360), (1920, 1080), (2560, 1440), (1400, 900)):
        game.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=size[0], h=size[1])])
        capture(f"inventory-{size[0]}x{size[1]}")
        assert all(game.viewport.move(-game.offset[0], -game.offset[1]).contains(box)
                   for box, _ in game.ui.buttons)
    game.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=1280, h=720)])
    game.inventory_open = False
    game.level.finished = True
    capture("outro")
    for zone in ("forest", "temple", "fortress"):
        review = ArtReview(assets, zone)
        game.art_review = review
        review.age = 2
        capture(zone+"-atlas")
        review.atlas = False
        # Composición completa al atravesar cada unión desplazable.
        for layer, factor in (("far", .15), ("mid", .45), ("foreground", 1.15)):
            for side, offset in (("before", 1279), ("after", 1280)):
                review.camera_x = offset/factor
                capture(f"{zone}-{layer}-seam-{side}")
        if zone == "forest":
            review.candidate = False
            capture("forest-review-panorama")
    assert not (cfg.ASSETS_DIR/"backgrounds/forest/sky.png").exists()
    for path, digest in before.items():
        assert hashlib.sha256((cfg.ASSETS_DIR/path).read_bytes()).hexdigest() == digest, path
    report = dict(real_final_assets=len(loaded), loaded=loaded, pngs_unchanged=True,
                  forest_candidate="review only", captures=shots,
                  fixtures="Teleport/health/material values only in this capture tool, not gameplay")
    (OUT/"verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    html = '<!doctype html><meta charset="utf-8"><title>Yun · integración</title>'
    html += '<style>body{background:#152022;color:#efe1c0;font:16px system-ui}img{max-width:100%;image-rendering:pixelated}article{margin:24px}</style>'
    html += '<h1>Yun · integración en Pygame</h1><p>Fixtures visuales; recorrido jugable verificado por separado.</p>'
    for name in shots:
        html += f'<article><h2>{name}</h2><img src="{name}.png" alt="{name}"></article>'
    (OUT/"gallery.html").write_text(html, encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("loaded", "captures")}))
    print(f"Capturas: {len(shots)} · {OUT.relative_to(ROOT)}")
    pygame.quit()


if __name__ == "__main__":
    main()
