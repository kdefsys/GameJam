"""Contratos de objetivos, rollback, arte y física del Mercado ocupado."""
import copy
import logging
import os
import unittest
from unittest.mock import patch
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
import settings as cfg
import forest_balance as forest
import market_balance as market
from assets_loader import AssetLoader, CATALOG
from combat import Combat
from main import Game
from player import Player


class MarketTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True, level="market")
        self.world, self.player, self.combat = self.game.level, self.game.player, self.game.combat
        self.addCleanup(pygame.quit)

    def touch(self, x):
        self.player.teleport((x, 320))
        self.player.on_ground = True
        self.world.update(cfg.FIXED_DT, self.player, self.combat)

    def clear_escort(self):
        for enemy in self.world.enemies:
            if enemy.squad == "market.escort":
                enemy.health = 0  # Fixture unitaria; el piloto obtiene sus bajas en combate.

    def test_exit_requires_clue_and_living_player_with_conejo_always_owned(self):
        for clue, health in ((False, 5), (True, 0), (True, 5)):
            with self.subTest(clue=clue, health=health):
                self.world.finished = False
                self.world.lian_clue_seen = clue
                self.player.health = health
                self.touch(market.LEVEL["exit_x"])
                self.assertEqual(self.world.finished, clue and health > 0)
                self.assertTrue(self.world.rabbit_owned and self.player.rabbit_owned)
        self.assertIsNone(self.world.guardian)
        self.assertEqual(self.world.definition.next_level, "fortress")

    def test_escort_guards_clue_and_skip_never_completes_an_objective(self):
        self.world.skip_intro()
        self.assertTrue(self.world.rabbit_owned and self.player.rabbit_owned)
        self.touch(market.CLUE_X)
        self.assertFalse(self.world.lian_clue_seen)
        self.world.skip_intro()
        self.assertFalse(self.world.lian_clue_seen)
        self.assertEqual(self.world.message_time, 0)

    def test_clearing_gate_has_no_talisman_pickup_and_does_not_change_resources(self):
        for material in ("spirit_ink", "bronze_fragment", "bamboo_fiber", "jade_dust"):
            self.game.progression.add(material, 9)
        self.game.progression.levels["rabbit"] = 2
        before = self.game.progression.snapshot()
        self.player.chi, self.player.dash_cooldown, self.player.air_dash_used = 40, 2, True
        self.clear_escort()
        self.touch(market.ESCORT_GATE_X)
        self.assertTrue(self.world.rabbit_owned and self.player.rabbit_owned)
        self.assertNotIn("rabbit", self.world.event_times)
        self.assertEqual(self.player.chi, 40)
        self.assertEqual(self.player.dash_cooldown, 2)
        self.assertTrue(self.player.air_dash_used)
        self.assertEqual(before, self.game.progression.snapshot())
        events = self.world.event_times.copy()
        particles = len(self.combat.particles)
        self.world.skip_intro()
        for _ in range(3):
            self.touch(market.ESCORT_GATE_X)
            self.game.draw()
        self.assertEqual(events, self.world.event_times)
        self.assertEqual(particles, len(self.combat.particles))
        self.assertEqual(before, self.game.progression.snapshot())

    def test_clue_is_spatial_after_escort_and_happens_once(self):
        self.touch(market.CLUE_X)
        self.assertFalse(self.world.lian_clue_seen)
        self.clear_escort()
        self.assertFalse(self.world.lian_clue_seen)
        self.touch(market.CLUE_X)
        self.assertTrue(self.world.lian_clue_seen)
        events = self.world.event_times.copy()
        self.world.skip_intro()
        self.touch(market.CLUE_X)
        self.assertEqual(events, self.world.event_times)
        self.assertEqual(self.world.message_time, 0)

    def test_gate_blocks_the_final_street_until_the_last_guard_falls(self):
        gate = self.world.escort_gate
        self.player.teleport((gate.left - 40, 320))
        self.world.move_actor(self.player, 100, 0)
        self.assertEqual(self.player.rect.right, gate.left)
        for guard in self.world.escort[:-1]:
            guard.health = 0
        self.assertIn(gate, self.world.projectile_solids())
        self.world.escort[-1].health = 0
        self.world.move_actor(self.player, 100, 0)
        self.assertGreater(self.player.rect.left, gate.right)
        self.assertFalse(self.world.lian_clue_seen)

    def test_jumping_over_final_lantern_saves_clue_before_landing(self):
        self.touch(market.CHECKPOINTS[1])
        self.clear_escort()
        self.touch(market.CLUE_X)
        self.touch(market.CHECKPOINTS[-1] - 69)
        for key in (pygame.K_d, pygame.K_w):
            self.game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])
        for _ in range(100):
            self.game.step()
            if self.world.checkpoint_index == 3:
                break
        self.assertEqual(self.world.checkpoint_index, 3)
        self.assertFalse(self.player.on_ground)
        self.game.restart()
        self.assertTrue(self.world.lian_clue_seen)
        self.assertEqual(self.world.guards_remaining, 0)
        self.assertEqual(self.player.rect.midbottom, (market.CHECKPOINTS[-1], cfg.GROUND_Y))

    def test_clue_before_checkpoint_rolls_back_world_and_inventory_but_keeps_conejo(self):
        self.touch(market.CHECKPOINTS[0])
        self.game.progression.add("jade_dust", 2)
        self.clear_escort()
        self.touch(market.CLUE_X)
        self.assertTrue(self.world.lian_clue_seen)
        self.player.health = 0
        self.game.restart()
        self.assertTrue(self.world.rabbit_owned and self.player.rabbit_owned)
        self.assertFalse(self.world.lian_clue_seen)
        self.assertEqual(self.game.progression.count("jade_dust"), 0)
        self.assertTrue(any(e.alive and e.squad == "market.escort" for e in self.world.enemies))
        self.assertNotIn("clue", self.world.event_times)
        self.assertEqual(self.player.rect.midbottom, (market.CHECKPOINTS[0], 320))
        self.assertFalse(self.combat.trails)
        self.clear_escort()
        self.touch(market.CLUE_X)
        self.assertTrue(self.world.lian_clue_seen)

    def test_initial_restart_restores_entry_snapshot_and_keeps_conejo(self):
        self.clear_escort()
        self.touch(market.CLUE_X)
        self.game.restart()
        self.assertTrue(self.world.rabbit_owned and self.player.rabbit_owned)
        self.assertFalse(self.world.lian_clue_seen)
        self.assertEqual(self.world.checkpoint_index, 0)
        self.assertEqual(self.player.rect.midbottom, self.world.definition.spawn)
        self.assertTrue(all(e.alive for e in self.world.enemies))

    def test_checkpoint_after_clue_keeps_flags_health_progress_and_independent_snapshots(self):
        self.game.progression.add("spirit_ink", 8)
        self.game.progression.add("jade_dust", 9)
        self.game.progression.add("bamboo_fiber", 9)
        self.game.progression.craft("rabbit")
        self.player.max_health = 6
        self.clear_escort()
        self.touch(market.CLUE_X)
        self.touch(market.CHECKPOINTS[-1])
        saved = copy.deepcopy(self.world.checkpoint_state)
        progress = self.game.progression.snapshot()
        self.game.progression.craft("rabbit")
        self.world.pickups[0]["quantity"] = 0
        self.world.enemies[0].rect.x += 30
        self.world.event_times["clue"] = -1
        self.player.health = 0
        self.game.restart()
        self.assertEqual(self.world.checkpoint_state, saved)
        self.assertEqual(self.game.progression.snapshot(), progress)
        self.assertEqual((self.player.health, self.player.max_health), (6, 6))
        self.assertTrue(self.world.rabbit_owned and self.world.lian_clue_seen)
        self.assertTrue(self.player.rabbit_owned)
        self.assertEqual(self.world.pickups, saved["pickups"])
        self.assertEqual(self.world.event_times, saved["event_times"])
        self.assertEqual(self.player.dash_cooldown, 0)
        self.touch(market.LEVEL["exit_x"])
        self.assertTrue(self.world.finished)

    def test_final_checkpoint_does_not_save_unrecognized_clue(self):
        self.touch(market.CHECKPOINTS[-1])
        self.assertEqual(self.world.checkpoint_index, 0)
        self.assertFalse(self.world.finished)

    def test_conejo_dash_and_full_trail_are_available_from_start_in_both_levels(self):
        from levels import Level
        data = pygame.image.tobytes(self.game.assets.image("fx.rabbit"), "RGBA")
        results, visuals = [], []
        for world in (Level(self.game.assets, self.game.progression), self.world):
            p = Player(self.game.assets, (80, 320), self.game.progression)
            p.on_ground = True
            self.assertTrue(world.rabbit_owned and p.rabbit_owned)
            combat = Combat(self.game.assets)
            for tick in range(20):
                p.update(cfg.FIXED_DT, {"right": True}, {"dash"} if tick == 0 else set(), world, combat)
                combat.update_feedback(cfg.FIXED_DT)
            results.append((p.rect.copy(), p.dash_cooldown, p.dash_cooldown_duration, p.invulnerable,
                            p.chi, p.health, p.air_dash_used))
            canvas = pygame.Surface((640, 360), pygame.SRCALPHA)
            combat.draw_trails(canvas, world.camera)
            self.assertGreater(pygame.mask.from_surface(canvas).count(), 0)
            visuals.append(pygame.image.tobytes(canvas, "RGBA"))
        self.assertEqual(results[0], results[1])
        self.assertEqual(visuals[0], visuals[1])
        self.assertEqual(data, pygame.image.tobytes(self.game.assets.image("fx.rabbit"), "RGBA"))

    def test_market_arrow_balance_is_per_enemy_and_does_not_mutate_forest(self):
        before = copy.deepcopy(forest.COMMON)
        archer = next(e for e in self.world.enemies if e.kind == "archer")
        archer.common = dict(archer.common, arrow_speed=777, damage=3)
        self.combat.spawn_arrow(archer)
        arrow = self.combat.projectiles[-1]
        self.assertAlmostEqual(arrow.velocity.length(), 777)
        self.assertEqual(arrow.damage, 3)
        self.assertEqual(forest.COMMON, before)
        self.assertIsNot(market.COMMON, forest.COMMON)
        self.assertEqual(cfg.BLOCK1_WIDTH, forest.LEVEL["width"])

    def test_drawing_and_modals_do_not_advance_events_or_time(self):
        self.clear_escort()
        self.touch(market.CLUE_X)
        snapshot = self.world._snapshot()
        for mode in ("pause", "help", "inventory"):
            self.game.paused = mode == "pause"
            self.game.help_open = mode == "help"
            self.game.inventory_open = mode == "inventory"
            self.game.step()
            self.game.draw()
            self.game.draw()
            self.assertEqual(snapshot, self.world._snapshot())
        self.game.paused = self.game.help_open = self.game.inventory_open = False
        self.combat.hitstop = .1
        self.game.step()
        self.assertEqual(snapshot, self.world._snapshot())

    def test_market_assets_are_real_frames_nonempty_and_parallax_seams_match(self):
        keys = ("tiles.market", "bg.market.sky", "bg.market.far", "bg.market.mid", "prop.market_stalls",
                "prop.market_cover", "prop.prison_cart", "prop.lian_ribbon")
        for key in keys:
            self.assertTrue(self.game.assets.is_real(key), key)
            self.assertTrue(all(pygame.mask.from_surface(f).count() for f in self.game.assets.frames(key)))
        for layer in ("far", "mid"):
            frame = self.game.assets.image("bg.market."+layer)
            self.assertEqual(pygame.image.tobytes(frame.subsurface((0,0,1,360)), "RGBA"),
                             pygame.image.tobytes(frame.subsurface((1279,0,1,360)), "RGBA"))
        self.assertLess(pygame.mask.from_surface(self.game.assets.image("bg.market.mid")).count(), 1280*360)
        self.game.draw()
        self.assertFalse(self.game.assets.warned)
        self.assertNotIn(("bg.market.foreground", "default"), self.game.assets.cache)

    def test_silence_stops_previous_music_and_game_works_without_audio(self):
        self.game.assets.music("forest")
        self.assertTrue(pygame.mixer.music.get_busy())
        self.game.assets.music("market")
        self.assertFalse(pygame.mixer.music.get_busy())
        pygame.mixer.quit()
        self.game.assets = AssetLoader()
        self.game.assets.music("market")
        self.assertIsNone(self.game.assets.sound("sfx.pickup"))
        self.game.step()
        self.game.draw()

    def test_startup_and_clue_with_unavailable_audio_device(self):
        pygame.quit()
        with patch.dict(os.environ, {"SDL_AUDIODRIVER": "unavailable_market_test"}):
            game = Game(level="market", menu=False)
            self.assertIsNone(pygame.mixer.get_init())
            for enemy in game.level.enemies:
                if enemy.squad == "market.escort":
                    enemy.health = 0
            game.player.teleport((market.CLUE_X, 320))
            game.step()
            game.draw()
            self.assertTrue(game.level.rabbit_owned and game.player.rabbit_owned)
            self.assertTrue(game.level.lian_clue_seen)

    def test_all_modals_scale_and_clicks_follow_letterboxed_viewport(self):
        for size in ((640,360), (1280,720), (1920,1080), (1400,900)):
            self.game.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=size[0], h=size[1])])
            for mode in ("normal", "pause", "help", "inventory", "victory", "defeat"):
                self.game.paused = mode == "pause"
                self.game.help_open = mode == "help"
                self.game.inventory_open = mode == "inventory"
                self.world.finished = mode == "victory"
                self.player.health = 0 if mode == "defeat" else 5
                self.game.draw()
                for box, _ in self.game.ui.buttons:
                    self.assertTrue(self.game.ui.rect((0,0,640,360)).contains(box))
            self.player.health, self.world.finished, self.game.paused = 5, False, True
            self.game.draw()
            button = self.game.ui.buttons[0][0]
            position = (button.centerx+self.game.offset[0], button.centery+self.game.offset[1])
            self.game.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1),
                                     pygame.event.Event(pygame.MOUSEBUTTONUP, pos=position, button=1)])
            self.assertFalse(self.game.paused)
        self.game.toggle_fullscreen()
        self.game.draw()
        self.game.toggle_fullscreen()
        self.assertEqual(self.game.window.get_size(), (1400,900))


if __name__ == "__main__":
    unittest.main()
