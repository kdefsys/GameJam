"""Integración del menú y los obstáculos del prototipo remoto con la campaña local."""
import logging
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from main import Game


class RepoIntegrationTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True, level="market")
        self.world, self.player = self.game.level, self.game.player
        self.world.enemies.clear()
        self.addCleanup(pygame.quit)

    def key(self, key, down=True):
        self.game.handle_events([pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=key)])

    def near_wall(self, facing=1):
        wall = self.world.stone_walls[0]
        feet = (wall.rect.left - 10 if facing > 0 else wall.rect.right + 10, cfg.GROUND_Y)
        self.player.teleport(feet)
        self.player.facing = facing
        self.game.step()
        return wall

    def charge(self, ticks=144):
        self.key(pygame.K_j)
        for _ in range(ticks):
            self.game.step()

    def test_full_charge_requires_release_and_works_from_both_sides(self):
        for facing in (1, -1):
            with self.subTest(facing=facing):
                wall = self.near_wall(facing)
                wall.health = 2
                self.charge()
                self.assertTrue(wall.alive)
                self.assertEqual(self.player.sword_charge, self.world.charge_duration)
                self.key(pygame.K_j, False)
                self.game.step()
                self.assertFalse(wall.alive)
                self.assertNotIn(wall.rect, self.world.all_solids())
                self.assertFalse(self.player.sword_charging)

    def test_short_charge_and_ordinary_attacks_cannot_break_wall(self):
        wall = self.near_wall()
        self.assertFalse(wall.receive_hit(100, self.player.rect.centerx))
        self.charge(30)
        self.key(pygame.K_j, False)
        self.game.step()
        self.assertTrue(wall.alive)
        self.assertEqual(wall.health, 2)

    def test_wall_blocks_dash_and_projectiles_until_broken(self):
        wall = self.near_wall()
        self.world.move_actor(self.player, 400, 0)
        self.assertEqual(self.player.rect.right, wall.rect.left)
        self.assertIn(wall.rect, self.world.projectile_solids())
        self.player.facing = 1
        self.charge()
        self.key(pygame.K_j, False)
        self.game.step()
        self.assertNotIn(wall.rect, self.world.projectile_solids())
        self.world.move_actor(self.player, 100, 0)
        self.assertGreater(self.player.rect.left, wall.rect.right)

    def test_cart_breaks_with_one_normal_sword_hit(self):
        cart = self.world.carts[0]
        self.player.teleport((cart.rect.left - 10, cfg.GROUND_Y))
        self.player.facing = 1
        self.key(pygame.K_j)
        for _ in range(32):
            self.game.step()
        self.assertFalse(cart.alive)
        self.assertNotIn(cart.rect, self.world.all_solids())
        self.assertFalse(self.player.sword_charging)

    def test_pause_focus_loss_inventory_and_damage_cancel_charge(self):
        for interruption in ("pause", "focus", "inventory", "damage"):
            with self.subTest(interruption=interruption):
                self.game.paused = self.game.inventory_open = False
                self.game.held_keys.clear()
                wall = self.near_wall()
                self.charge(20)
                self.assertTrue(self.player.sword_charging)
                if interruption == "pause":
                    self.key(pygame.K_ESCAPE)
                elif interruption == "focus":
                    self.game.handle_events([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
                elif interruption == "inventory":
                    self.key(pygame.K_i)
                else:
                    self.player.invulnerable = 0
                    self.player.receive_hit(1, self.player.rect.centerx - 20)
                self.assertFalse(self.player.sword_charging)
                self.key(pygame.K_j, False)
                self.game.step()
                self.assertTrue(wall.alive)
                self.player.hurt_time = 0

    def test_charge_cannot_hit_wall_after_moving_out_of_range(self):
        wall = self.near_wall()
        self.charge()
        self.player.teleport((wall.rect.left - 180, cfg.GROUND_Y))
        self.key(pygame.K_j, False)
        self.game.step()
        self.assertTrue(wall.alive)
        self.assertFalse(self.player.sword_charging)

    def test_checkpoint_preserves_broken_and_unbroken_obstacles(self):
        self.world.carts[0].health = self.world.stone_walls[0].health = 0
        self.player.teleport((self.world.balance.CHECKPOINTS[0], cfg.GROUND_Y))
        self.player.on_ground = True
        self.world.update(cfg.FIXED_DT, self.player, self.game.combat)
        self.assertEqual(self.world.checkpoint_index, 1)
        self.world.carts[-1].health = 0
        self.game.restart()
        self.assertFalse(self.world.carts[0].alive)
        self.assertFalse(self.world.stone_walls[0].alive)
        self.assertTrue(self.world.carts[-1].alive)

    def test_dragon_knights_keep_remote_profile_and_real_art(self):
        self.world._make_encounters()
        knights = [e for e in self.world.enemies if e.kind == "dragon_knight"]
        self.assertEqual(len(knights), 6)
        self.assertTrue(all(e.health == 108 and e.ai["reach"] == 62 for e in knights))
        self.assertTrue(self.game.assets.is_real("enemy.dragon_knight"))
        self.assertTrue(self.game.assets.is_real("prop.cart"))

    def test_menu_hover_keyboard_and_click_work_with_letterboxing(self):
        self.game.menu = True
        self.game.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=1400, h=900)])
        self.game.draw()
        quit_box = next(box for box, action in self.game.ui.buttons if action == "quit")
        pos = (quit_box.centerx + self.game.offset[0], quit_box.centery + self.game.offset[1])
        self.game.handle_events([pygame.event.Event(pygame.MOUSEMOTION, pos=pos)])
        self.assertEqual(self.game.menu_selection, 2)
        self.key(pygame.K_UP)
        self.assertEqual(self.game.ui.actions[self.game.menu_selection][1], "select_level")
        self.key(pygame.K_UP)
        self.assertEqual(self.game.menu_selection, 1)
        self.key(pygame.K_UP, False)
        self.key(pygame.K_UP)
        self.assertEqual(self.game.menu_selection, 0)
        self.game.draw()
        start = next(box for box, action in self.game.ui.buttons if action == "start")
        pos = (start.centerx + self.game.offset[0], start.centery + self.game.offset[1])
        self.game.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)])
        self.assertFalse(self.game.menu)
        self.assertFalse(self.game.pending)
        self.assertFalse(self.game.ui.buttons)
