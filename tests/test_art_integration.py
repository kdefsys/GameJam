"""Contratos de renderizado que no detecta la validación de tamaños PNG."""
import json
import logging
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from assets_loader import AssetLoader, CATALOG
from combat import Combat
from main import Game
from zone_visuals import ZoneVisuals


class ArtIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        cls.game = Game(headless=True)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_manifest_final_assets_are_real_and_candidate_is_review_only(self):
        assets = AssetLoader()
        manifest = json.loads((cfg.ASSETS_DIR/"generated_art_manifest.json").read_text(encoding="utf-8"))
        by_path = {spec.path: key for key, spec in CATALOG.items()}
        final = [item for item in manifest["outputs"] if not item["path"].startswith("candidates/")]
        self.assertEqual(len(final), 35)
        self.assertTrue(all(assets.is_real(by_path[item["path"]]) for item in final))
        self.game.draw()
        self.assertTrue(self.game.level.use_panorama)
        self.assertNotIn(("bg.forest.candidate", "default"), self.game.assets.cache)
        self.assertFalse((cfg.ASSETS_DIR/"backgrounds/forest/sky.png").exists())

    def test_meters_crop_source_pixels_at_every_resolution(self):
        ui = self.game.ui
        for scale in (1, 2, 3, 4):
            ui.configure((640*scale, 360*scale))
            for name in ("chi", "boss_bar"):
                fill = self.game.assets.image("ui."+name+"_fill")
                for ratio in (0, .37, 1):
                    with self.subTest(scale=scale, name=name, ratio=ratio):
                        surface = pygame.Surface(ui.size)
                        surface.fill((7, 13, 29))
                        ui.meter(surface, name, (0, 0), ratio)
                        width = round(fill.get_width()*ratio)
                        for x in range(fill.get_width()):
                            expected = fill.get_at((x, 0))[:3] if x < width else (7, 13, 29)
                            self.assertEqual(surface.get_at(((x+2)*scale, 2*scale))[:3], expected)

    def test_layers_cross_repeat_boundaries_without_jumps(self):
        for zone in ("temple", "fortress"):
            visuals = ZoneVisuals(self.game.assets, zone)
            for layer, factor in ZoneVisuals.LAYERS[1:]:
                with self.subTest(zone=zone, layer=layer):
                    before = pygame.Surface((1600, 360), pygame.SRCALPHA)
                    after = pygame.Surface((1600, 360), pygame.SRCALPHA)
                    visuals.draw_layer(before, layer, 1279/factor, factor)
                    visuals.draw_layer(after, layer, 1280/factor, factor)
                    self.assertEqual(pygame.image.tobytes(before.subsurface((1, 0, 1599, 360)), "RGBA"),
                                     pygame.image.tobytes(after.subsurface((0, 0, 1599, 360)), "RGBA"))

    def test_hit_uses_one_visual_and_retains_missing_png_fallback(self):
        combat = Combat(self.game.assets)
        combat.hit_effect((300, 200))
        self.assertEqual(len(combat.sparks), 1)
        self.assertFalse(combat.particles)
        with tempfile.TemporaryDirectory() as directory:
            fallback = Combat(AssetLoader(Path(directory)))
            fallback.hit_effect((300, 200))
            self.assertTrue(fallback.particles)

    def test_checkpoint_off_and_active_frames_and_drawing_do_not_advance_time(self):
        level = self.game.level
        surface = pygame.Surface(cfg.INTERNAL_SIZE)
        level.time = .5
        with patch.object(level.assets, "image", wraps=level.assets.image) as calls:
            level._draw_checkpoint(surface, (100, 320), False, False)
            self.assertEqual(calls.call_args.args, ("prop.checkpoint", 0))
            level._draw_checkpoint(surface, (100, 320), True, False)
            self.assertEqual(calls.call_args.args, ("prop.checkpoint", 5))
        self.assertEqual(level.time, .5)

    def test_review_controls_and_updates_leave_gameplay_frozen(self):
        game = Game(headless=True, art_review="temple")
        state = (game.player.rect.copy(), game.player.chi, game.level.time)
        for _ in range(120):
            game.step()
        self.assertAlmostEqual(game.art_review.camera_x, 70)
        self.assertEqual(state, (game.player.rect, game.player.chi, game.level.time))
        for key in (pygame.K_1, pygame.K_c, pygame.K_l, pygame.K_t, pygame.K_SPACE):
            game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                pygame.event.Event(pygame.KEYUP, key=key)])
        self.assertEqual(game.art_review.zone.zone, "forest")
        self.assertTrue(game.art_review.candidate)
        self.assertEqual(game.art_review.layer, "sky")
        self.assertFalse(game.art_review.atlas)
        self.assertFalse(game.art_review.auto)
        game.draw()
        self.assertTrue(game.assets.is_real("bg.forest.candidate"))
        game.art_review.key(pygame.K_c)
        with patch.object(game.assets, "image", wraps=game.assets.image) as calls:
            game.draw()
        self.assertTrue(any(call.args[0] == "bg.forest.panorama" for call in calls.call_args_list))
        self.assertFalse((cfg.ASSETS_DIR/"backgrounds/forest/sky.png").exists())
