"""Progression, boss, rescue and checkpoint contracts for the Fortress."""
import logging
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

import settings as cfg
from combat import Projectile
from fortress_balance import SEAL_SEQUENCE
from main import Game


class FortressTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True, level="fortress")
        self.world = self.game.level
        self.player = self.game.player
        self.combat = self.game.combat
        self.addCleanup(pygame.quit)

    def test_seals_must_be_activated_in_order_to_open_throne_gate(self):
        wrong_seal = next(seal for seal in self.world.seals
                          if seal.name != SEAL_SEQUENCE[0])
        self.assertFalse(self.world.activate_seal(wrong_seal))
        self.assertEqual(self.world.seal_index, 0)
        self.assertFalse(self.world.puzzle_gate_open)

        for expected in SEAL_SEQUENCE:
            seal = next(seal for seal in self.world.seals if seal.name == expected)
            self.assertTrue(self.world.activate_seal(seal))

        self.assertTrue(self.world.puzzle_gate_open)
        self.assertFalse(any(solid.left == self.world.balance.LEVEL["puzzle_gate_x"]
                             for solid in self.world.obstacle_solids()))

    def test_throne_entry_runs_transformation_and_activates_tiger(self):
        self.player.teleport((self.world.balance.LEVEL["throne_trigger_x"], 320))
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "masters")
        boss_screen_x = self.world.balance.LEVEL["boss_x"] - self.world.camera.x
        self.assertGreaterEqual(boss_screen_x, 0)
        self.assertLess(boss_screen_x, cfg.INTERNAL_WIDTH)

        self.world.update(2.2, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "transformation")
        self.world.update(1.8, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "tiger_appears")
        self.world.update(1.0, self.player, self.combat)

        self.assertFalse(self.world.cinematic)
        self.assertTrue(self.world.guardian.active)
        self.assertEqual(self.world.guardian.state, "appear")

    def test_defeat_key_gate_and_lian_rescue_complete_campaign(self):
        self.world.boss_intro_started = True
        self.world.guardian.health = 0
        self.world.guardian.enter("death")
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "tiger_falls")
        self.world.update(1.5, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "masters_fall")
        self.world.update(1.2, self.player, self.combat)
        self.assertTrue(self.world.key_available)
        lian_screen_x = self.world.balance.LEVEL["lian_x"] - self.world.camera.x
        self.assertGreaterEqual(lian_screen_x, 0)
        self.assertLess(lian_screen_x, cfg.INTERNAL_WIDTH)

        self.player.teleport((self.world.balance.LEVEL["boss_x"], 320))
        self.world.interact(self.player)
        self.assertTrue(self.world.key_collected)
        self.player.teleport((self.world.balance.LEVEL["prison_gate_x"], 320))
        self.world.interact(self.player)
        self.assertEqual(self.world.cinematic_state, "rescue")
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        lian_screen_x = self.world.balance.LEVEL["lian_x"] - self.world.camera.x
        self.assertGreaterEqual(lian_screen_x, 0)
        self.assertLess(lian_screen_x, cfg.INTERNAL_WIDTH)
        self.world.skip_cinematic()
        self.assertTrue(self.world.prison_gate_open)
        self.assertTrue(self.world.lian_rescued)

        self.player.teleport((self.world.balance.LEVEL["exit_x"], 320))
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertTrue(self.world.finished)

    def test_restart_restores_checkpoint_boss_and_trap_state(self):
        self.player.teleport((self.world.balance.CHECKPOINTS[0], 320))
        self.player.on_ground = True
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.world.checkpoint_index, 1)

        self.world.seals[0].active = True
        self.world.puzzle_gate_open = True
        self.world.guardian.health = 0
        self.world.key_collected = True
        self.combat.projectiles.append(
            Projectile(pygame.Vector2(100, 100), pygame.Vector2(20, 0), "enemy", 1)
        )
        self.player.health = 0
        self.game.restart()

        self.assertEqual(self.world.checkpoint_index, 1)
        self.assertFalse(self.world.seals[0].active)
        self.assertFalse(self.world.puzzle_gate_open)
        self.assertTrue(self.world.guardian.alive)
        self.assertFalse(self.world.key_collected)
        self.assertFalse(self.combat.projectiles)
        self.assertTrue(all("warning_phase" in trap for trap in self.world.traps))

    def test_draw_works_with_prisoner_at_the_throne(self):
        self.assertLessEqual(abs(self.world.balance.LEVEL["lian_x"]
                                 - self.world.balance.LEVEL["throne_x"]), 256)
        self.game.draw()


if __name__ == "__main__":
    unittest.main()
