"""Pruebas de integración de las reglas jugables y del contrato de assets."""
import logging
import json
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
from combat import Combat, Projectile
from enemies import BasicEnemy, ForestGuardian
from levels import Level
from player import Player


class GameplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(cfg.INTERNAL_SIZE)
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.assets = AssetLoader(Path(self.temp.name))
        self.level = Level(self.assets)
        self.player = Player(self.assets)
        self.combat = Combat(self.assets)

    def ticks(self, count, held=None, pressed=None):
        for i in range(count):
            actions = (pressed or set()) if i == 0 else set()
            self.player.update(cfg.FIXED_DT, held or {}, actions,
                               self.level, self.combat)
            self.level.update(cfg.FIXED_DT, self.player, self.combat)
            self.combat.update(cfg.FIXED_DT, self.level, self.player)

    def settle(self, feet=(72, 320)):
        self.player.teleport(feet)
        self.ticks(3)

    def test_every_catalog_animation_has_exact_frame_size(self):
        for key, spec in CATALOG.items():
            for name, _, count in spec.animations:
                with self.subTest(asset=key, animation=name):
                    frames = self.assets.frames(key, name)
                    self.assertEqual(len(frames), count)
                    self.assertTrue(all(frame.get_size() == spec.frame for frame in frames))
                    self.assertTrue(all(frame.get_flags() & pygame.SRCALPHA for frame in frames))
                    self.assertEqual(self.assets.frames(key, name, -1)[0].get_size(), spec.frame)

    def test_real_png_is_sliced_and_cached_without_resizing(self):
        path = Path(self.temp.name) / "sprites/player/yun/run.png"
        path.parent.mkdir(parents=True)
        sheet = pygame.Surface((512, 64), pygame.SRCALPHA)
        for i in range(8):
            sheet.fill((i * 25, 100, 150, 200), (i * 64, 0, 64, 64))
        pygame.image.save(sheet, str(path))
        frames = self.assets.frames("yun.run")
        self.assertEqual(frames[3].get_at((0, 0)), (75, 100, 150, 200))
        self.assertIs(self.assets.frames("yun.run"), frames)
        self.assertEqual(self.player.rect.size, (20, 34))

    def test_invalid_png_falls_back_and_other_states_still_load(self):
        path = Path(self.temp.name) / "sprites/player/yun/idle.png"
        path.parent.mkdir(parents=True)
        pygame.image.save(pygame.Surface((10, 10)), str(path))
        self.assertEqual(self.assets.image("yun.idle").get_size(), (64, 64))
        self.assertIn("yun.idle", self.assets.warned)
        self.assertEqual(len(self.assets.frames("yun.run")), 8)

    def test_running_speed(self):
        self.settle()
        start = self.player.position.x
        self.ticks(36, {"right": True})
        self.assertAlmostEqual(self.player.position.x - start, 48, places=4)

    def jump_peak(self, held_ticks):
        self.player = Player(self.assets, (300, 320))
        self.settle((300, 320))
        top = 320
        for i in range(110):
            self.ticks(1, {"jump": i < held_ticks}, {"jump"} if i == 0 else set())
            top = min(top, self.player.rect.bottom)
        return 320 - top

    def test_full_and_short_jump(self):
        full = self.jump_peak(110)
        short = self.jump_peak(8)
        self.assertGreaterEqual(full, 63)
        self.assertLessEqual(full, 65)
        self.assertLess(short, full - 15)
        self.assertTrue(self.player.on_ground)

    def test_coyote_and_jump_buffer(self):
        self.settle((510, 320))
        self.ticks(12, {"right": True})
        self.assertFalse(self.player.on_ground)
        self.ticks(1, {"jump": True}, {"jump"})
        self.assertLess(self.player.velocity.y, -250)
        self.player = Player(self.assets, (300, 316))
        self.player.velocity.y = 100
        self.ticks(1, {"jump": True}, {"jump"})
        self.ticks(12, {"jump": True})
        self.assertLess(self.player.velocity.y, 0)

    def test_dash_distance_and_wall_sweep(self):
        self.settle((80, 320))
        start = self.player.rect.centerx
        self.ticks(20, {}, {"dash"})
        self.assertAlmostEqual(self.player.rect.centerx - start, 57.6, delta=1)
        self.player.dash_cooldown = 0
        self.ticks(20, {}, {"dash"})
        self.assertEqual(self.player.rect.right, self.level.bamboos[0].rect.left)

    def test_only_one_air_dash_before_landing(self):
        self.player.teleport((300, 240))
        self.ticks(20, {}, {"dash"})
        self.assertTrue(self.player.air_dash_used)
        self.assertFalse(self.player.on_ground)
        x = self.player.rect.centerx
        self.player.dash_cooldown = 0
        self.ticks(1, {}, {"dash"})
        self.assertEqual(self.player.rect.centerx, x)
        self.ticks(80)
        self.assertFalse(self.player.air_dash_used)

    def test_sword_hits_once_and_recovers_chi(self):
        self.settle((80, 320))
        target = BasicEnemy(self.assets, "lancer", (120, 320))
        self.level.enemies = [target]
        self.player.chi, self.player.chi_wait = 50, 100
        self.ticks(28, {}, {"sword"})
        self.assertEqual(target.health, 18)
        self.assertEqual(self.player.chi, 53)

    def test_three_sword_hits_chain(self):
        self.settle((80, 320))
        target = BasicEnemy(self.assets, "lancer", (120, 320))
        target.health = target.max_health = 100
        self.level.enemies = [target]
        for i in range(95):
            self.ticks(1, {}, {"sword"} if i in (0, 18, 39) else set())
        self.assertEqual(target.health, 34)

    def test_chi_cost_collision_regeneration_and_empty_resource(self):
        self.settle((80, 320))
        target = BasicEnemy(self.assets, "lancer", (130, 320))
        self.level.enemies = [target]
        self.ticks(1, {"chi": True})
        self.assertEqual(self.player.chi, 94)
        self.ticks(12)
        self.assertEqual(target.health, 26)
        self.ticks(160)
        self.assertGreater(self.player.chi, 94)
        self.player.chi, self.player.chi_wait = 0, 100
        self.combat.projectiles.clear()
        self.ticks(10, {"chi": True})
        self.assertFalse(self.combat.projectiles)

    def test_bamboo_is_destroyed_and_unblocks_the_path(self):
        self.settle((145, 320))
        self.ticks(28, {}, {"sword"})
        self.assertFalse(self.level.bamboos[0].alive)
        self.ticks(40, {"right": True})
        self.assertGreater(self.player.rect.centerx, 176)

    def test_high_speed_projectile_does_not_tunnel(self):
        self.combat.projectiles.append(Projectile(pygame.Vector2(140, 280),
            pygame.Vector2(12000, 0), "player", 18))
        self.combat.update(cfg.FIXED_DT, self.level, self.player)
        self.assertFalse(self.level.bamboos[0].alive)
        self.assertFalse(self.combat.projectiles)

    def test_arrows_can_be_parried_and_damage_has_immunity(self):
        self.settle((80, 320))
        self.player.start_sword()
        self.player.attack_time = .10
        self.combat.projectiles.append(Projectile(pygame.Vector2(110, 300),
            pygame.Vector2(-260, 0), "enemy", 1, "arrow"))
        self.combat.update(cfg.FIXED_DT, self.level, self.player)
        self.assertEqual(self.player.health, 5)
        self.assertEqual(len(self.combat.projectiles), 1)
        self.assertTrue(self.combat.projectiles[0].reflected)
        self.assertEqual(self.combat.projectiles[0].team, "player")
        self.assertGreater(self.combat.projectiles[0].velocity.x, 0)
        self.assertTrue(self.player.receive_hit(1, 120))
        self.assertFalse(self.player.receive_hit(2, 120))
        self.assertEqual(self.player.health, 4)

    def test_checkpoint_restart_clears_combat(self):
        self.player.teleport((824, 320))
        self.player.on_ground = True
        self.player.health, self.player.chi = 1, 10
        self.level.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.level.checkpoint_index, 1)
        self.assertEqual(self.player.health, 5)
        self.assertEqual(self.player.chi, 100)
        self.combat.spawn_chi(self.player)
        self.player.health = 0
        self.level.restart(self.player, self.combat)
        self.assertEqual(self.player.rect.midbottom, (824, 320))
        self.assertEqual(self.player.health, 5)
        self.assertFalse(self.combat.projectiles)

    def test_void_costs_one_segment_and_returns_to_safe_ground(self):
        self.player.safe_feet = (480, 320)
        self.player.teleport((544, 600))
        self.player.invulnerable = 10
        self.ticks(1)
        self.assertEqual(self.player.health, 4)
        self.assertEqual(self.player.rect.midbottom, (480, 320))

    def test_victory_requires_guardian_restoration_and_exit(self):
        self.player.teleport((1490, 320))
        self.level.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertFalse(self.level.finished)
        self.level.guardian.health = 0
        self.level.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertFalse(self.level.finished, "La restauración tiene una animación antes del cierre")
        for _ in range(180):
            self.level.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertTrue(self.level.finished)

    def test_complete_trail_with_normal_actions(self):
        """Recorre y vence sin teletransportar, alterar vida ni eliminar enemigos."""
        previous_x, blocked = 0, 0
        for tick in range(3600):
            player = self.player
            x = player.rect.centerx
            targets = [t for t in self.level.damageable_targets() if t.alive]
            target = min(targets, key=lambda t: abs(t.rect.centerx - x)) if targets else None
            goal = target.rect.centerx if target else 1490
            direction = 1 if goal > x else -1
            distance = abs(goal - x)
            held, pressed = {"jump": True}, set()
            if target and distance < 400:
                held["chi"] = True
            overlap = (target and player.rect.bottom - 32 < target.rect.bottom
                       and player.rect.bottom - 4 > target.rect.top)
            stop = target and distance < 40 and overlap and player.facing == direction
            if not stop:
                held["right" if direction > 0 else "left"] = True
            if target and distance < 62 and tick % 18 == 0 and player.facing == direction:
                pressed.add("sword")
            blocked = blocked + 1 if x == previous_x and not stop else 0
            jump = ((direction > 0 and 465 < x < 505)
                    or (direction < 0 and 586 < x < 625) or blocked > 15)
            if target and target.rect.bottom < player.rect.bottom - 20 and distance < 100:
                jump = True
            if player.on_ground and jump:
                pressed.add("jump")
                blocked = 0
            previous_x = x
            self.ticks(1, held, pressed)
            self.assertGreater(player.health, 0, "El recorrido no debe requerir revivir.")
            if self.level.finished:
                break
        self.assertTrue(self.level.finished, "El recorrido debe alcanzar la salida.")
        self.assertEqual(self.level.kills, 5)

    def test_f1_pause_restart_and_integer_presentation(self):
        from main import Game
        game = Game(headless=True)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1)])
        self.assertTrue(game.debug)
        game.handle_events([pygame.event.Event(pygame.KEYUP, key=pygame.K_F1),
                            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1)])
        self.assertFalse(game.debug)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)])
        age = game.player.age
        game.step()
        self.assertEqual(game.player.age, age)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r)])
        self.assertFalse(game.paused)
        game.draw()
        self.assertEqual(game.canvas.get_size(), (640, 360))
        self.assertIsInstance(game.scale, int)


class ArtIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(cfg.INTERNAL_SIZE)
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_processed_pngs_match_catalog_and_have_real_transparency(self):
        manifest = json.loads((cfg.ASSETS_DIR / "processed_manifest.json").read_text(encoding="utf-8"))
        by_path = {s.path: (k, s) for k, s in CATALOG.items()}
        assets = AssetLoader()
        for path, metadata in manifest["outputs"].items():
            with self.subTest(path=path):
                key, spec = by_path[path]
                raw = (cfg.ASSETS_DIR / path).read_bytes()
                self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(raw[25], 6, "PNG truecolor RGBA, no solo convert_alpha")
                self.assertEqual(tuple(metadata["size"]), spec.sheet_size)
                self.assertTrue(assets.is_real(key))
                for name, _, count in spec.animations:
                    frames = assets.frames(key, name)
                    self.assertEqual(len(frames), count)
                    self.assertTrue(all(f.get_size() == spec.frame for f in frames))
                if not key.startswith("bg."):
                    image = pygame.image.load(str(cfg.ASSETS_DIR / path))
                    occupied = pygame.mask.from_surface(image).count()
                    self.assertGreater(occupied, 0)
                    self.assertLess(occupied, image.get_width() * image.get_height())
        self.assertFalse(assets.is_real("yun.dash"))

    def test_archer_releases_visual_frame_at_projectile_spawn(self):
        assets = AssetLoader()
        world, combat = Level(assets), Combat(assets)
        player = Player(assets, (80, 320))
        enemy = BasicEnemy(assets, "archer", (300, 320))
        enemy.alerted = True
        enemy.state, enemy.timer = "prepare", .75 - cfg.FIXED_DT / 2
        self.assertLess(enemy.animation()[1], 5)
        enemy.update(cfg.FIXED_DT, world, player, combat)
        self.assertEqual(enemy.animation(), ("attack", 5))
        self.assertEqual(len(combat.projectiles), 1)
        enemy.update(cfg.FIXED_DT, world, player, combat)
        self.assertEqual(len(combat.projectiles), 1)

    def test_sword_overlay_only_with_procedural_character(self):
        surface = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        with tempfile.TemporaryDirectory() as directory:
            for assets, expected in ((AssetLoader(), False), (AssetLoader(Path(directory)), True)):
                player = Player(assets)
                player.combo, player.attack_time = 0, .10
                world = Level(assets)
                with patch.object(assets, "image", wraps=assets.image) as calls:
                    player.draw(surface, world.camera)
                self.assertEqual(any(c.args[0] == "fx.sword" for c in calls.call_args_list), expected)

    def test_panorama_yields_to_all_four_real_layers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for key in ("bg.forest.panorama", "bg.forest.sky", "bg.forest.far",
                        "bg.forest.mid", "bg.forest.foreground"):
                spec = CATALOG[key]
                path = root / spec.path
                path.parent.mkdir(parents=True, exist_ok=True)
                pygame.image.save(pygame.Surface(spec.sheet_size, pygame.SRCALPHA), str(path))
            self.assertFalse(Level(AssetLoader(root)).use_panorama)
            (root / CATALOG["bg.forest.mid"].path).unlink()
            self.assertTrue(Level(AssetLoader(root)).use_panorama)

    def test_bipedal_tiger_boxes_share_foot_anchor_when_flipped(self):
        spec = CATALOG["boss.tiger"]
        self.assertEqual(tuple(spec.local_rect("body")), cfg.TIGER_BODY)
        self.assertEqual(tuple(spec.local_rect("hurtbox")), cfg.TIGER_HURTBOX)
        self.assertEqual(tuple(spec.local_rect("core", 1)), (124, 82, 32, 36))
        self.assertEqual(tuple(spec.local_rect("core", -1)), (100, 82, 32, 36))
        for facing in (1, -1):
            body = spec.world_rect((400, 320), "body", facing)
            hurt = spec.world_rect((400, 320), "hurtbox", facing)
            self.assertEqual(body.midbottom, (400, 320))
            self.assertEqual(hurt.bottom, 320)
        assets = AssetLoader()
        a, b = assets.frames("boss.tiger", "death")[-2:]
        self.assertEqual(pygame.image.tobytes(a, "RGBA"), pygame.image.tobytes(b, "RGBA"))
        self.assertGreater(a.get_bounding_rect().width, 0)


class VisualPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(cfg.INTERNAL_SIZE)
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.assets = AssetLoader(Path(self.temp.name))
        self.level = Level(self.assets)
        self.player = Player(self.assets)
        self.combat = Combat(self.assets)
        from ui import UI
        self.ui = UI(self.assets)

    def test_outline_has_black_border_and_translucent_offset_shadow(self):
        from ui import render_outlined_text
        color = (255, 210, 120)
        image = render_outlined_text(self.ui.normal, "Yun", color)
        pixels = [image.get_at((x, y)) for y in range(image.get_height())
                  for x in range(image.get_width())]
        self.assertTrue(any(p[:3] == color and p.a == 255 for p in pixels))
        self.assertTrue(any(p[:3] == (0, 0, 0) and p.a == 255 for p in pixels))
        self.assertTrue(any(p[:3] == (0, 0, 0) and 0 < p.a < 255 for p in pixels))
        # Cada pixel de la silueta original tiene tinta en sus ocho vecinos.
        glyph = self.ui.normal.render("Yun", False, color)
        mask = pygame.mask.from_surface(glyph)
        for y in range(glyph.get_height()):
            for x in range(glyph.get_width()):
                if mask.get_at((x, y)):
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1),
                                   (-1, -1), (1, -1), (-1, 1), (1, 1)):
                        self.assertEqual(image.get_at((x + 1 + dx, y + 1 + dy)).a, 255)

    def test_hud_leaves_top_center_and_entire_bottom_uncovered(self):
        surface = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        self.level.banner_age = 3
        self.ui.draw(surface, self.player, self.level)
        self.assertEqual(pygame.mask.from_surface(surface.subsurface((130, 0, 265, 65))).count(), 0)
        self.assertEqual(pygame.mask.from_surface(surface.subsurface((0, 326, 640, 34))).count(), 0)

    def test_zone_banner_fades_and_does_not_retrigger_on_backtracking(self):
        def opacity(age):
            surface = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
            self.level.banner_age = age
            self.ui.draw_banner(surface, self.level)
            return max(surface.get_at((320, y)).a for y in range(76, 114))
        self.assertEqual(opacity(0), 0)
        peak = opacity(1)
        self.assertGreater(peak, opacity(.1))
        self.assertGreater(peak, opacity(2.4))
        self.assertEqual(opacity(2.5), 0)
        self.player.teleport((300, 320))
        self.level._update_guidance(.1, self.player)
        self.assertEqual(self.level.banner_title, "EL FILO Y EL CHI")
        self.assertEqual(self.level.banner_age, 0)
        self.level.banner_age = 3
        self.player.teleport((80, 320))
        self.level._update_guidance(.1, self.player)
        self.assertEqual(self.level.banner_age, 3)

    def test_bamboo_hint_fades_after_cut_and_learned_action_stays_hidden(self):
        self.player.teleport((145, 320))
        self.level._update_guidance(.25, self.player)
        name = "bamboo.176"
        self.assertEqual(self.level.hints[name].key, "J")
        self.assertEqual(self.level.hints[name].point, (176, 224))
        self.assertEqual(self.level.hints[name].alpha, 1)
        self.level.bamboos[0].receive_hit(18, 145)
        self.level._update_guidance(.125, self.player)
        self.assertAlmostEqual(self.level.hints[name].alpha, .5)
        self.level._update_guidance(.125, self.player)
        self.assertNotIn(name, self.level.hints)
        self.player.teleport((72, 320))
        self.level._update_guidance(.25, self.player)
        self.assertNotIn("move", self.level.hints)
        self.player.teleport((700, 320))
        self.player.dash_time = .1
        self.level._update_guidance(.25, self.player)
        self.player.dash_time = 0
        self.level._update_guidance(.25, self.player)
        self.assertNotIn("dash", self.level.hints)

    def test_checkpoint_uses_unlit_frame_then_flame_and_activation_burst(self):
        surface = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        self.level.camera.x = 500
        with patch.object(self.assets, "image", wraps=self.assets.image) as calls:
            self.level.draw_world(surface)
            frames = [c.args[1] for c in calls.call_args_list if c.args[0] == "prop.checkpoint"]
        self.assertEqual(frames, [0])
        self.player.teleport((824, 320))
        self.player.on_ground = True
        self.level.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.level.checkpoint_burst_age, 0)
        with patch.object(self.assets, "image", wraps=self.assets.image) as calls:
            self.level.draw_world(surface)
            frames = [c.args[1] for c in calls.call_args_list if c.args[0] == "prop.checkpoint"]
        self.assertTrue(all(1 <= frame <= 5 for frame in frames))
        self.level.restart(self.player, self.combat)
        self.assertEqual(self.level.checkpoint_index, 1)
        self.assertGreater(self.level.checkpoint_burst_age, 1.1)
        self.assertEqual(self.level.banner_age, 0)

    def test_draw_does_not_advance_timers_and_pause_freezes_visuals(self):
        from main import Game
        game = Game(headless=True)
        game.step()
        game.paused = True
        state = (game.level.time, game.level.banner_age,
                 game.level.checkpoint_burst_age, [leaf[:] for leaf in game.level.leaves])
        game.step()
        game.draw()
        game.draw()
        self.assertEqual(state, (game.level.time, game.level.banner_age,
                                game.level.checkpoint_burst_age, game.level.leaves))
        self.assertEqual(game.ui.click((320, 176)), "resume")

    def test_main_menu_starts_and_quits(self):
        from main import Game
        game = Game(headless=True, menu=True)
        game.draw()
        self.assertTrue(game.menu)
        self.assertEqual(game.ui.click((320, 195)), "start")
        self.assertEqual(game.ui.click((320, 246)), "quit")
        game.perform_ui(game.ui.click((320, 195)))
        self.assertFalse(game.menu)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)])
        self.assertFalse(game.menu)


if __name__ == "__main__":
    unittest.main()
