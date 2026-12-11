"""Regresiones de la demo jam. No duplicar los tests de assets existentes."""
import logging
import os
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from forest_balance import LEVEL, STAGES, CAPTAIN, ENCOUNTERS
from assets_loader import AssetLoader
from combat import Combat, Projectile
from enemies import BasicEnemy, ForestGuardian
from levels import Level
from main import Game
from opening import SHOTS
from player import Player


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode(cfg.INTERNAL_SIZE)
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.assets = AssetLoader()
        self.world = Level(self.assets)
        self.player = Player(self.assets, (80, 320))
        self.combat = Combat(self.assets)

    def arrow(self, x=110, speed=-260):
        arrow = Projectile(pygame.Vector2(x, 300), pygame.Vector2(speed, 0), "enemy", 1, "arrow")
        self.combat.projectiles.append(arrow)
        return arrow

    def test_reflection_rewards_once_and_hits_enemy_not_player(self):
        self.world.bamboos.clear()
        enemy = BasicEnemy(self.assets, "lancer", (150, 320))
        self.world.enemies = [enemy]
        self.player.chi = 40
        self.player.start_sword()
        self.player.attack_time = .1
        arrow = self.arrow()
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(self.player.chi, 48)
        self.assertEqual(self.combat.reflections, 1)
        # Vuelve a atravesar el área activa: no hay segunda recompensa.
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(self.player.chi, 48)
        self.assertTrue(arrow.reflected)
        for _ in range(30):
            self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(enemy.health, 6)
        self.assertEqual(self.player.health, cfg.PLAYER_HEALTH)
        self.assertFalse(self.combat.projectiles)
        self.assertTrue(enemy.alerted)

    def test_inactive_sword_does_not_reflect_and_high_speed_arrow_is_swept(self):
        self.player.start_sword()
        self.player.attack_time = .01
        self.arrow(130, -12000)
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(self.player.health, 4)
        self.assertEqual(self.combat.reflections, 0)
        self.assertFalse(self.combat.projectiles)

    def test_reflection_to_left_and_chi_cap(self):
        self.player.facing = -1
        self.player.chi = 99
        self.player.start_sword()
        self.player.attack_time = .1
        arrow = self.arrow(48, 260)
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertLess(arrow.velocity.x, 0)
        self.assertEqual(self.player.chi, cfg.CHI_MAX)

    def test_dash_uses_new_direction_before_first_displacement(self):
        self.player.on_ground = True
        self.player.facing = 1
        before = self.player.rect.centerx
        self.player.update(cfg.FIXED_DT, {"left": True}, {"dash"}, self.world, self.combat)
        self.assertEqual(self.player.facing, -1)
        self.assertLess(self.player.rect.centerx, before)
        # Cambiar las teclas durante el dash conserva su dirección inicial.
        self.player.update(cfg.FIXED_DT, {"right": True}, set(), self.world, self.combat)
        self.assertEqual(self.player.facing, -1)

    def test_damage_alerts_offscreen_enemy_and_camera_cannot_reset_windup(self):
        enemy = BasicEnemy(self.assets, "archer", (700, 320))
        self.world.camera.x = 0
        self.assertFalse(enemy.alerted)
        enemy.receive_hit(10, 80, attack_kind="chi")
        self.assertTrue(enemy.alerted)
        enemy.state, enemy.timer, enemy.hurt_time = "prepare", .74, 0
        enemy.update(.02, self.world, self.player, self.combat)
        self.assertEqual(enemy.state, "strike")
        self.assertEqual(len(self.combat.projectiles), 1)

    def test_checkpoint_rolls_back_real_health_positions_and_optional_reward(self):
        self.world.enemies[0].receive_hit(18, 350)
        original_health = self.world.enemies[0].health
        self.world.bonus_collected = True
        self.player.teleport((LEVEL["checkpoint_x"], 320))
        self.player.on_ground = True
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        saved = self.world.enemies[0].rect.copy()
        self.world.enemies[0].health = 0
        self.world.guardian.health = 0
        self.world.bamboos[0].health = 0
        self.combat.freeze(.2, 3)
        self.combat.burst((100, 200))
        self.world.restart(self.player, self.combat)
        self.assertEqual(self.world.enemies[0].health, original_health)
        self.assertEqual(self.world.enemies[0].rect, saved)
        self.assertEqual(self.world.kills, 0, "Atravesar el checkpoint no concede bajas")
        self.assertTrue(self.world.bamboos[0].alive)
        self.assertTrue(self.world.guardian.alive)
        self.assertTrue(self.world.bonus_collected)
        self.assertFalse(self.combat.particles)
        self.assertEqual(self.combat.hitstop, 0)

    def test_guardian_blocks_opens_after_lunge_and_finisher_breaks_guard(self):
        guardian = ForestGuardian(self.assets, (200, 320))
        self.assertFalse(guardian.receive_hit(18, 100))
        self.assertEqual(guardian.last_hit, "block")
        self.assertEqual(guardian.health, cfg.GUARDIAN_HEALTH)
        self.assertTrue(guardian.alerted)
        guardian.state, guardian.timer = "prepare", .79
        guardian.update(.02, self.world, self.player, self.combat)
        self.assertEqual(guardian.state, "strike")
        guardian.update(CAPTAIN["charge_duration"] + .01, self.world, self.player, self.combat)
        self.assertEqual(guardian.state, "recover")
        self.assertTrue(guardian.receive_hit(18, 100))
        guardian.state, guardian.guard_break = "guard", 0
        self.assertTrue(guardian.receive_hit(30, 100, finisher=True))
        self.assertGreater(guardian.guard_break, 1)

    def test_guardian_second_phase_volley_can_be_returned_through_shield(self):
        guardian = ForestGuardian(self.assets, (200, 320))
        guardian.health = 60
        guardian.pattern_index = 2
        guardian.alerted = True
        guardian.update(cfg.FIXED_DT, self.world, self.player, self.combat)
        self.assertEqual(guardian.state, "ranged_prepare")
        self.assertEqual(guardian.phase, 2)
        for _ in range(190):
            guardian.update(cfg.FIXED_DT, self.world, self.player, self.combat)
        self.assertEqual(len(self.combat.projectiles), 3)
        guardian.state, guardian.guard_break = "ranged_prepare", 0
        self.assertFalse(guardian.receive_hit(10, 80, attack_kind="chi"))
        self.assertTrue(guardian.receive_hit(cfg.REFLECT_DAMAGE, 80, attack_kind="reflected"))
        self.assertEqual(guardian.health, 30)

    def test_damage_block_and_invulnerability_have_distinct_feedback(self):
        with patch.object(self.assets, "play") as sound:
            self.combat.damage_player(self.player, 1, 120)
            sound.assert_called_with("hurt")
            sound.reset_mock()
            self.combat.damage_player(self.player, 1, 120)
            sound.assert_not_called()
            self.assertEqual(self.combat.sparks[-1].kind, "immune")
            guardian = ForestGuardian(self.assets, (200, 320))
            self.combat.damage_target(guardian, 18, 80)
            sound.assert_called_with("block")
        self.assertEqual(self.player.health, 4)

    def test_pause_freezes_hitstop_buffers_input_and_restart_clears_it(self):
        game = Game(headless=True)
        game.step()
        game.combat.freeze(.06, 2)
        before = game.player.rect.copy()
        game.paused = True
        game.step()
        self.assertEqual(game.combat.hitstop, .06)
        game.paused = False
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j)])
        for _ in range(8):
            game.step()
        self.assertEqual(game.player.rect, before)
        self.assertIn("sword", game.pending)
        game.step()
        self.assertEqual(game.player.combo, 0)
        game.combat.freeze(.2)
        game.restart()
        self.assertEqual(game.combat.hitstop, 0)
        self.assertFalse(game.pending)
        self.assertFalse(game.paused)

    def test_new_game_plays_story_and_space_skips_without_jumping(self):
        game = Game(headless=True, menu=True)
        game.perform_ui("start")
        self.assertTrue(game.story_active)
        self.assertEqual(len(game.opening.plates), 7)
        self.assertEqual(game.opening.index, 0)

        game.step(SHOTS[0].seconds)
        self.assertEqual(game.opening.index, 1)
        game.draw()

        player_position = game.player.rect.copy()
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)])
        self.assertFalse(game.story_active)
        self.assertGreater(game.game_reveal, 0)
        self.assertNotIn(pygame.K_SPACE, game.held_keys)
        self.assertFalse(game.pending)
        game.step(game.GAME_REVEAL_DURATION)
        self.assertEqual(game.player.rect, player_position)

    def test_story_automatically_starts_game_after_last_scene(self):
        game = Game(headless=True, menu=True)
        game.perform_ui("start")
        game.opening.index = len(SHOTS) - 1
        game.opening.time = SHOTS[-1].seconds - cfg.FIXED_DT

        game.step()

        self.assertFalse(game.story_active)
        self.assertFalse(game.menu)
        self.assertGreater(game.game_reveal, 0)

    def test_multi_target_hitstop_uses_max_and_shake_option_is_preserved(self):
        self.world.bamboos.clear()
        self.world.enemies = [BasicEnemy(self.assets, "lancer", (115, 320)) for _ in range(4)]
        self.player.start_sword(2)
        self.player.attack_time = .12
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(self.combat.hitstop, cfg.FINISHER_HITSTOP)
        game = Game(headless=True)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)])
        shake = next(box for box, action in game.ui.buttons if action == "toggle_shake")
        point = shake.centerx + game.offset[0], shake.centery + game.offset[1]
        game.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point)])
        self.assertFalse(game.combat.shake_enabled)
        game.combat.freeze(.06, 3)
        self.assertEqual(game.combat.shake_offset, (0, 0))
        game.restart()
        self.assertFalse(game.combat.shake_enabled)
        game.start_level("market")
        self.assertFalse(game.combat.shake_enabled)

    def test_exit_and_immediate_needs_override_optional_tips(self):
        self.player.teleport((LEVEL["exit_x"], 320))
        self.player.empty_chi_time = .6
        self.world._update_guidance(.25, self.player)
        self.assertEqual(set(self.world.hints), {"exit"})
        self.world.hints.clear()
        self.player.teleport((700, 320))
        self.world._update_guidance(.25, self.player)
        self.assertEqual(set(self.world.hints), {"empty"})
        self.world.hints.clear()
        self.world.guardian.health = 0
        self.player.teleport((1250, 320))
        self.world._update_guidance(.25, self.player)
        self.assertEqual(set(self.world.hints), {"exit"})
        self.assertEqual(self.world.hints["exit"].action, "Cruza hacia el mercado")

    def test_optional_reward_is_useful_and_consumed_once(self):
        self.player.teleport((388, 272))
        self.player.health, self.player.chi, self.player.chi_wait = 3, 20, 10
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertTrue(self.world.bonus_collected)
        self.assertEqual((self.player.health, self.player.chi), (4, 50))
        self.assertEqual(self.player.max_health, 6)
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual((self.player.health, self.player.chi), (4, 50))

    def test_reflected_arrow_kills_guardian_and_unlocks_restoration(self):
        self.player.teleport((LEVEL["captain_x"] - 60, 320))
        self.world.bamboos.clear()
        guardian = self.world.guardian
        self.world.enemies = [guardian]
        guardian.health = cfg.REFLECT_DAMAGE
        guardian.state = "ranged_prepare"
        self.player.start_sword()
        self.player.attack_time = .1
        self.arrow(LEVEL["captain_x"] - 30)
        for _ in range(25):
            self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertFalse(guardian.alive)
        self.assertEqual(self.player.health, cfg.PLAYER_HEALTH)
        self.player.teleport((LEVEL["exit_x"], 320))
        with patch.object(self.assets, "play") as sound:
            for _ in range(180):
                self.world.update(cfg.FIXED_DT, self.player, self.combat)
            self.assertEqual(sum(call.args == ("restore",) for call in sound.call_args_list), 1)
        self.assertTrue(self.world.finished)

    def test_complete_demo_with_hitstop_and_returns_in_both_lessons(self):
        from tools.verify_demo import run_route
        result = run_route(Game(headless=True))
        self.assertTrue(result["victory"])
        self.assertEqual(result["kills"], len(ENCOUNTERS) + 1)
        self.assertEqual(result["guardian_phases"], [1, 2])
        self.assertGreater(result["reflections"], result["guardian_reflections"])
        self.assertGreater(result["min_health"], 0)

    def test_collected_upgrade_survives_checkpoint_but_not_initial_restart(self):
        self.player.teleport((388, 272))
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual((self.player.health, self.player.max_health), (6, 6))
        self.world.restart(self.player, self.combat)
        self.assertFalse(self.world.bonus_collected)
        self.assertEqual(self.player.max_health, 5)
        self.player.teleport((388, 272))
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.player.teleport((LEVEL["checkpoint_x"], 320))
        self.player.on_ground = True
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.world.restart(self.player, self.combat)
        self.assertTrue(self.world.bonus_collected)
        self.assertEqual((self.player.health, self.player.max_health), (6, 6))

    def test_synthesized_audio_exists_for_required_feedback(self):
        for name in ("sword", "hit", "chi", "reflect", "hurt", "checkpoint", "restore", "block", "empty", "bow_draw", "melee_warning"):
            sound = self.assets.sound("sfx." + name)
            self.assertIsNotNone(sound, name)
            self.assertGreater(sound.get_length(), .04)


if __name__ == "__main__":
    unittest.main()
