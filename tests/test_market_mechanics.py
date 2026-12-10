"""Regresiones del prototipo remoto adaptadas al Mercado ocupado actual."""
import logging
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

import settings as cfg
from assets_loader import AssetLoader
from combat import Combat
from enemies import BasicEnemy
from market_level import MarketLevel
import market_balance as market
from player import Player


class MarketMechanicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(cfg.INTERNAL_SIZE)
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        cls.assets = AssetLoader()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.level = MarketLevel(self.assets)
        self.level.enemies.clear()
        self.player = Player(self.assets)
        self.combat = Combat(self.assets)

    def ticks(self, count, held=None, pressed=None):
        for index in range(count):
            actions = (pressed or set()) if index == 0 else set()
            self.player.update(cfg.FIXED_DT, held or {}, actions, self.level, self.combat)
            self.level.update(cfg.FIXED_DT, self.player, self.combat)
            self.combat.update(cfg.FIXED_DT, self.level, self.player)

    def test_cart_breaks_with_one_normal_sword_hit(self):
        cart = self.level.carts[0]
        self.player.teleport((cart.rect.left-10, cfg.GROUND_Y))
        self.player.facing = 1
        self.ticks(28, pressed={"sword"})
        self.assertFalse(cart.alive)
        self.assertNotIn(cart.rect, self.level.obstacle_solids())

    def test_stone_wall_requires_a_full_charge_and_release(self):
        wall = self.level.stone_walls[0]
        self.player.teleport((wall.rect.left-10, cfg.GROUND_Y))
        self.player.facing = 1
        self.assertIs(self.level.charge_target(self.player), wall)
        self.ticks(20, {"sword": True}, {"sword"})
        self.ticks(1, pressed={"sword_release"})
        self.assertTrue(wall.alive)
        self.ticks(146, {"sword": True}, {"sword"})
        self.assertTrue(wall.alive)
        self.assertAlmostEqual(self.player.sword_charge, self.level.charge_duration)
        self.ticks(1, pressed={"sword_release"})
        self.assertFalse(wall.alive)
        self.assertNotIn(wall.rect, self.level.obstacle_solids())

    def test_dragon_knight_uses_its_own_profile_and_art(self):
        knight = BasicEnemy(self.assets, "dragon_knight", (2800, cfg.GROUND_Y), "test",
                            profile=market.DRAGON_KNIGHT)
        self.assertEqual(knight.health, 108)
        self.assertEqual(knight.ai["reach"], 62)
        self.assertTrue(self.assets.is_real("enemy.dragon_knight"))

    def test_j_keyup_breaks_wall_and_market_scene_renders(self):
        from main import Game

        game = Game(headless=True, menu=False, level="market")
        game.level.enemies.clear()
        wall = game.level.stone_walls[0]
        game.player.teleport((wall.rect.left-10, cfg.GROUND_Y))
        game.player.facing = 1
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j)])
        for _ in range(146):
            game.step()
        self.assertTrue(wall.alive)
        game.handle_events([pygame.event.Event(pygame.KEYUP, key=pygame.K_j)])
        game.step()
        self.assertFalse(wall.alive)
        game.draw()
        for key in ("tiles.market", "bg.market.sky", "bg.market.far",
                    "bg.market.mid", "prop.market_stalls", "prop.cart"):
            self.assertTrue(game.assets.is_real(key), key)

    def test_checkpoint_restores_world_state_and_refills_player(self):
        self.level.enemies.clear()
        self.level.stone_walls[0].health = 0
        checkpoint_x = market.CHECKPOINTS[0]
        self.player.teleport((checkpoint_x, cfg.GROUND_Y))
        self.player.on_ground = True
        self.player.health, self.player.chi = 1, 10
        self.level.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.level.checkpoint_index, 1)
        self.assertEqual((self.player.health, self.player.chi), (self.player.max_health, cfg.CHI_MAX))
        self.level.stone_walls[1].health = 0
        self.level.restart(self.player, self.combat)
        self.assertFalse(self.level.stone_walls[0].alive)
        self.assertTrue(self.level.stone_walls[1].alive)
        self.assertEqual(self.player.rect.midbottom, (checkpoint_x, cfg.GROUND_Y))
        self.assertEqual(self.player.chi, cfg.CHI_MAX)
