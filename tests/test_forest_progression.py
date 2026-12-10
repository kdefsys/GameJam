"""Regresiones del recorrido, coberturas y checkpoint anterior al capitán."""
import logging
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from combat import Combat, Projectile
from forest_balance import CAPTAIN, CHECKPOINTS, STAGES, ENCOUNTERS, LEVEL
from enemies import BasicEnemy
from main import Game
from player import Player


class ForestProgressionTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True)
        self.addCleanup(pygame.quit)

    def test_tutorial_is_safe_and_sword_starts_after_rabbit(self):
        world = self.game.level
        self.assertTrue(all(e.home_x - e.ai.get("detect", CAPTAIN["detect"]) >= STAGES[1][0]
                            for e in world.enemies))
        self.assertTrue(all(b.rect.left >= STAGES[1][0] for b in world.bamboos))
        self.game.player.teleport((4000, 320))
        for _ in range(120):
            self.game.step()
        self.assertEqual(self.game.player.health, cfg.PLAYER_HEALTH)
        self.assertFalse(self.game.combat.projectiles)

    def test_more_enemies_do_not_accumulate_multiple_attacking_squads(self):
        self.assertGreater(len(ENCOUNTERS) + 1, 31)
        world, player = self.game.level, self.game.player
        world.bamboos.clear()
        player.teleport((6000, 320))
        first = [BasicEnemy(self.game.assets, "lancer", (6100 + i * 40, 320), "first") for i in range(3)]
        second = [BasicEnemy(self.game.assets, "archer", (6240 + i * 40, 320), "second") for i in range(3)]
        world.enemies = first + second
        for _ in range(120):
            world.update(cfg.FIXED_DT, player, self.game.combat)
        self.assertTrue(all(e.state == "idle" for e in second))
        self.assertFalse(self.game.combat.projectiles)
        for enemy in first:
            enemy.health = 0
        for _ in range(240):
            world.update(cfg.FIXED_DT, player, self.game.combat)
        self.assertTrue(self.game.combat.projectiles)

    def test_wide_gap_can_be_crossed_with_rabbit_but_not_plain_jump(self):
        game = self.game
        for use_dash in (False, True):
            game.player = Player(game.assets, (2283, 320))
            player = game.player
            player.on_ground = True
            for tick in range(190):
                pressed = {"jump"} if tick == 0 else set()
                if use_dash and not player.on_ground and player.velocity.y > -100 and player.dash_ready:
                    pressed.add("dash")
                player.update(cfg.FIXED_DT, {"right": True, "jump": True}, pressed,
                              game.level, game.combat)
                game.combat.update(cfg.FIXED_DT, game.level, player)
                if player.health < cfg.PLAYER_HEALTH:
                    break
            if use_dash:
                self.assertEqual(player.health, cfg.PLAYER_HEALTH)
                self.assertGreater(player.rect.centerx, 2448)
                self.assertTrue(player.on_ground)
            else:
                self.assertEqual(player.health, cfg.PLAYER_HEALTH - 1)

    def test_cover_stops_fast_arrow_and_can_be_jumped(self):
        world, combat = self.game.level, self.game.combat
        cover = world.covers[0]
        player = Player(self.game.assets, (cover.left - 36, 320))
        combat.projectiles.append(Projectile(pygame.Vector2(cover.right + 30, 297),
            pygame.Vector2(-12000, 0), "enemy", 1, "arrow"))
        combat.update(cfg.FIXED_DT, world, player)
        self.assertEqual(player.health, cfg.PLAYER_HEALTH)
        self.assertFalse(combat.projectiles)
        player.on_ground = True
        for tick in range(110):
            player.update(cfg.FIXED_DT, {"right": True, "jump": True},
                          {"jump"} if tick == 0 else set(), world, combat)
        self.assertGreater(player.rect.left, cover.right)
        self.assertEqual(player.rect.bottom, 320)

    def test_second_checkpoint_restores_boss_and_clears_projectiles(self):
        game = self.game
        for x in CHECKPOINTS:
            game.player.teleport((x, 320))
            game.player.on_ground = True
            game.level.update(cfg.FIXED_DT, game.player, game.combat)
        self.assertEqual(game.level.checkpoint_index, 2)
        game.level.guardian.health = 0
        game.player.health = 0
        game.combat.projectiles.append(Projectile(pygame.Vector2(12300, 290),
                                                pygame.Vector2(-310, 0), "enemy", 1, "arrow"))
        game.restart()
        self.assertEqual(game.player.rect.midbottom, (CHECKPOINTS[1], 320))
        self.assertEqual(game.level.guardian.health, CAPTAIN["health"])
        self.assertEqual(game.player.health, cfg.PLAYER_HEALTH)
        self.assertFalse(game.combat.projectiles)
        self.assertFalse(game.level.finished)

    def test_supplies_heal_once_and_follow_checkpoint_rollback(self):
        game = self.game
        game.player.teleport(game.level.supplies_rect.midbottom)
        game.player.health, game.player.chi = 2, 10
        game.level.update(cfg.FIXED_DT, game.player, game.combat)
        self.assertEqual((game.player.health, game.player.chi), (5, 40))
        game.level.update(cfg.FIXED_DT, game.player, game.combat)
        self.assertEqual((game.player.health, game.player.chi), (5, 40))
        game.restart()
        self.assertFalse(game.level.supplies_collected)

    def test_phase_two_changes_volley_and_keeps_warning(self):
        game = self.game
        boss = game.level.guardian
        game.player.teleport((boss.rect.centerx - 225, 320))
        for health, count in ((CAPTAIN["health"], 1), (CAPTAIN["health"] // 2, 3)):
            boss.health, boss.alerted = health, True
            boss.enter("ranged_prepare")
            boss.aim_at(game.player)
            game.combat.projectiles.clear()
            boss.update(CAPTAIN["ranged_windup"] - .01, game.level, game.player, game.combat)
            self.assertFalse(game.combat.projectiles)
            for _ in range(100):
                boss.update(cfg.FIXED_DT, game.level, game.player, game.combat)
            self.assertEqual(len(game.combat.projectiles), count)

    def test_outro_advances_to_temple_and_cannot_skip_captain(self):
        from levels import TempleLevel
        game = self.game
        game.player.teleport((LEVEL["exit_x"], 320))
        game.level.update(2, game.player, game.combat)
        self.assertFalse(game.level.finished)
        game.level.guardian.health = 0
        game.level.update(2, game.player, game.combat)
        self.assertTrue(game.level.finished)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])
        self.assertIsInstance(game.level, TempleLevel)
        self.assertFalse(game.level.finished)
        self.assertEqual(game.player.rect.midbottom, (72, 320))
        game.draw()


if __name__ == "__main__":
    unittest.main()
