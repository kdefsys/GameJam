"""Dificultad alta: coordinación real, avisos, coberturas y reinicios."""
import copy
import logging
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
import forest_balance as forest
import market_balance as market
from main import Game


class MarketDifficultyTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True, level="market")
        self.world, self.player = self.game.level, self.game.player
        self.addCleanup(pygame.quit)

    def place(self, x, y=320):
        self.player.teleport((x, y))
        self.player.on_ground = True
        self.world.camera.follow(self.player, 0, immediate=True)

    def test_archer_and_melee_can_prepare_together_but_not_two_melee(self):
        squad = [e for e in self.world.enemies if e.squad == "market.entry2"]
        knight, guard, archer = squad
        self.assertTrue(self.world.claim_attack(knight))
        knight.enter("prepare")
        self.assertFalse(self.world.claim_attack(archer))  # Respetar desfase.
        self.world.squad_cooldowns.clear()
        self.assertTrue(self.world.claim_attack(archer))
        archer.enter("prepare")
        self.world.squad_cooldowns.clear()
        self.assertFalse(self.world.claim_attack(guard))
        # Incluso con hueco global, el segundo corte debe esperar.
        archer.enter("recover")
        self.assertFalse(self.world.claim_attack(guard))
        knight.enter("recover")
        self.assertTrue(self.world.claim_attack(guard))

    def test_two_archers_share_limit_and_stagger_without_a_third_attack(self):
        squad = [e for e in self.world.enemies if e.squad == "market.escort"]
        archers = [e for e in squad if e.kind == "archer"]
        for archer in archers:
            self.assertTrue(self.world.claim_attack(archer))
            archer.enter("prepare")
            self.world.squad_cooldowns.clear()
        self.assertFalse(self.world.claim_attack(squad[0]))

    def test_real_updates_produce_crossfire_with_full_warning_and_locked_aim(self):
        lancer, archer = self.world.enemies[:2]
        self.place(lancer.home_x - 60)
        entries, previous = {}, {}
        mixed, locked_aim, saw_shot = False, None, False
        for _ in range(240):
            self.world.update(cfg.FIXED_DT, self.player, self.game.combat)
            if locked_aim is not None and archer.state == "prepare":
                self.assertEqual(locked_aim, archer.aim)
            for enemy in (lancer, archer):
                if enemy.state == "prepare" and previous.get(enemy.kind) != "prepare":
                    entries[enemy.kind] = self.world.time
                if enemy.state == "strike" and previous.get(enemy.kind) == "prepare":
                    self.assertGreaterEqual(self.world.time - entries[enemy.kind] + 1e-8,
                                            enemy.ai["windup"])
                previous[enemy.kind] = enemy.state
            mixed |= lancer.state == archer.state == "prepare"
            if (locked_aim is None and archer.state == "prepare"
                    and archer.timer > market.ARCHER["windup"] - market.ARCHER["aim_lock"]):
                locked_aim = archer.aim.copy()
                self.player.rect.y -= 20
            if self.game.combat.projectiles:
                saw_shot = True
                break
        self.assertTrue(mixed)
        self.assertIsNotNone(locked_aim)
        self.assertTrue(saw_shot)
        self.assertGreaterEqual(abs(entries["lancer"] - entries["archer"]), market.COMMON["attack_stagger"] - cfg.FIXED_DT)

    def test_archer_does_not_start_warning_offscreen(self):
        archer = self.world.enemies[1]
        self.place(archer.home_x - 250)
        self.world.enemies = [archer]
        self.world.camera.x = 0
        archer.alerted = True
        for _ in range(120):
            archer.update(cfg.FIXED_DT, self.world, self.player, self.game.combat)
        self.assertNotIn(archer.state, ("prepare", "strike"))
        self.assertFalse(self.game.combat.projectiles)

    def test_checkpoints_before_long_streets_restore_partial_encounters(self):
        self.assertLess(market.CHECKPOINTS[0], 6000)
        self.assertLess(market.CHECKPOINTS[1], 12000)
        for index, x in enumerate(market.CHECKPOINTS[:-1], 1):
            self.place(x)
            self.player.health = 1
            self.world.update(cfg.FIXED_DT, self.player, self.game.combat)
            self.assertEqual(self.world.checkpoint_index, index)
            self.assertFalse(self.world.lian_clue_seen)
            enemy = next(e for e in self.world.enemies if e.squad == "market.escort")
            saved = copy.deepcopy(self.world.checkpoint_state)
            enemy.health = 0
            self.player.health = 0
            self.game.restart()
            self.assertEqual(self.player.rect.midbottom, (x, cfg.GROUND_Y))
            self.assertEqual(self.player.health, self.player.max_health)
            self.assertEqual(self.world.checkpoint_state, saved)
            self.assertTrue(all(e.alive for e in self.world.enemies if e.squad == "market.escort"))

    def test_all_elevated_archers_have_support_and_lanes_have_approach_cover(self):
        for enemy in self.world.enemies:
            if enemy.kind == "archer" and enemy.rect.bottom < cfg.GROUND_Y:
                self.assertTrue(any(s.left < enemy.rect.centerx < s.right and s.top == enemy.rect.bottom
                                    for s in self.world.platforms))
        escort = [e for e in self.world.enemies if e.squad == "market.escort"]
        self.assertEqual(len(escort), 6)
        self.assertTrue(any(12000 < c.centerx < min(e.home_x for e in escort) for c in self.world.covers))

    def test_supplies_are_limited_and_cannot_be_farmed(self):
        self.place(self.world.supplies_rect.centerx)
        self.player.health, self.player.chi = 1, 0
        self.world.update(cfg.FIXED_DT, self.player, self.game.combat)
        self.assertEqual(self.player.health, 1 + market.SUPPLIES_HEALTH)
        self.assertEqual(self.player.chi, market.SUPPLIES_CHI)
        self.world.update(cfg.FIXED_DT, self.player, self.game.combat)
        self.assertEqual(self.player.health, 1 + market.SUPPLIES_HEALTH)
        self.assertEqual(self.player.chi, market.SUPPLIES_CHI)

    def test_difficulty_keeps_damage_health_and_forest_profiles(self):
        from levels import Level
        world = Level(self.game.assets)
        self.assertEqual(world.balance.COMMON["max_attackers"], 1)
        self.assertEqual(world.balance.COMMON["arrow_speed"], 310)
        self.assertEqual(market.COMMON["health"], forest.COMMON["health"])
        self.assertEqual(market.COMMON["damage"], forest.COMMON["damage"])
        self.assertIsNot(market.SOLDIER, forest.SOLDIER)
        self.assertTrue(all(e.attack_damage == 1 for e in self.world.enemies))


if __name__ == "__main__":
    unittest.main()
