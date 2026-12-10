"""Regresiones de decisiones tácticas del Bosque de bambú, con SDL dummy."""
import logging
import os
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from assets_loader import AssetLoader
from combat import Combat
from enemies import BasicEnemy, ForestCaptain
from forest_balance import COMMON, SOLDIER, ARCHER, CAPTAIN, LEVEL, INTRO, PLATFORMS
from levels import Level
from main import Game
from player import Player


class ForestTacticsTests(unittest.TestCase):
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
        self.world = Level(self.assets)
        self.world.bamboos.clear()
        self.player = Player(self.assets, (4100, 320))
        self.combat = Combat(self.assets)

    def tick(self, held=None, pressed=None):
        self.player.update(cfg.FIXED_DT, held or {}, pressed or set(), self.world, self.combat)
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.combat.update(cfg.FIXED_DT, self.world, self.player)

    def test_squad_spacing_roles_and_single_announced_attack(self):
        a = BasicEnemy(self.assets, "lancer", (4300, 320), "test")
        b = BasicEnemy(self.assets, "lancer", (4350, 320), "test")
        self.world.enemies = [a, b]
        seen = set()
        roles = set()
        for _ in range(600):
            self.tick()
            seen.update(e.state for e in (a, b))
            roles.update(e.role for e in (a, b))
            self.assertGreaterEqual(abs(a.rect.centerx - b.rect.centerx), COMMON["separation"] - 1)
            self.assertLessEqual(sum(e.state in ("prepare", "strike") for e in (a, b)), COMMON["max_attackers"])
        self.assertTrue({"advance", "watch", "prepare", "strike", "recover"} <= seen)
        self.assertEqual(roles, {"pressure", "retreat"})

    def test_soldier_commits_direction_and_warns_once(self):
        enemy = BasicEnemy(self.assets, "lancer", (4145, 320), "test")
        self.world.enemies = [enemy]
        with patch.object(self.assets, "play") as sound:
            enemy.update(cfg.FIXED_DT, self.world, self.player, self.combat)
            self.assertEqual(enemy.state, "prepare")
            self.player.teleport((4190, 320))
            enemy.update(SOLDIER["windup"] / 2, self.world, self.player, self.combat)
            self.assertEqual(enemy.facing, -1)
            self.assertIsNone(enemy.attack_rect)
            self.assertEqual(sum(c.args == ("melee_warning",) for c in sound.call_args_list), 1)

    def test_dash_closes_distance_and_cancels_archer_windup(self):
        self.player.teleport((4390, 320))
        self.world.camera.follow(self.player, 0, immediate=True)
        self.player.on_ground = True
        enemy = BasicEnemy(self.assets, "archer", (4600, 320), "test")
        self.world.enemies = [enemy]
        self.tick()
        self.assertEqual(enemy.state, "prepare")
        for index in range(20):
            self.tick({"right": True}, {"dash"} if index == 0 else set())
        self.assertEqual(enemy.state, "reposition")
        self.assertGreater(enemy.rect.centerx, 4600)
        self.assertFalse(self.combat.projectiles)
        # No puede acortar la señal al retomar distancia.
        elapsed = 0
        while not self.combat.projectiles and elapsed < 2:
            self.tick()
            elapsed += cfg.FIXED_DT
        self.assertTrue(self.combat.projectiles)
        self.assertGreaterEqual(elapsed, ARCHER["windup"])

    def test_archer_retreat_stops_at_perch_edge(self):
        perch = next(rect for rect in PLATFORMS if rect[0] == 9216)
        self.player.teleport((perch[0] + perch[2] - 108, 320))
        enemy = BasicEnemy(self.assets, "archer", (perch[0] + perch[2] - 22, 272), "test")
        self.world.enemies = [enemy]
        for _ in range(240):
            self.tick()
        self.assertEqual(enemy.rect.bottom, 272)
        self.assertLessEqual(enemy.rect.right, perch[0] + perch[2])
        self.assertFalse(self.combat.projectiles)

    def test_archer_locks_aim_before_release_and_does_not_duplicate_arrow(self):
        self.player.teleport((4345, 320))
        self.world.camera.follow(self.player, 0, immediate=True)
        enemy = BasicEnemy(self.assets, "archer", (4600, 320), "test")
        self.world.enemies = [enemy]
        with patch.object(self.assets, "play") as sound:
            enemy.update(cfg.FIXED_DT, self.world, self.player, self.combat)
            enemy.update(ARCHER["windup"] - ARCHER["aim_lock"] + .01,
                         self.world, self.player, self.combat)
            locked = enemy.aim.copy()
            self.player.teleport((4345, 272))
            for _ in range(28):
                enemy.update(cfg.FIXED_DT, self.world, self.player, self.combat)
            self.assertEqual(len(self.combat.projectiles), 1)
            self.assertEqual(enemy.aim, locked)
            self.assertAlmostEqual(self.combat.projectiles[0].velocity.length(), COMMON["arrow_speed"])
            self.assertEqual(sum(c.args == ("bow_draw",) for c in sound.call_args_list), 1)

    def test_archer_does_not_start_unseen_windup(self):
        self.player.teleport((4300, 320))
        self.world.camera.follow(self.player, 0, immediate=True)
        enemy = BasicEnemy(self.assets, "archer", (4730, 320), "test")
        self.world.enemies = [enemy]
        enemy.update(cfg.FIXED_DT, self.world, self.player, self.combat)
        self.assertTrue(enemy.alerted)
        self.assertNotEqual(enemy.state, "prepare")
        self.assertFalse(self.combat.projectiles)

    def test_soldier_alerts_partner_outside_detection_range(self):
        a = BasicEnemy(self.assets, "lancer", (4300, 320), "test")
        b = BasicEnemy(self.assets, "lancer", (4600, 320), "test")
        self.world.enemies = [a, b]
        self.assertGreater(4600 - self.player.rect.centerx, SOLDIER["detect"])
        a.update(cfg.FIXED_DT, self.world, self.player, self.combat)
        self.assertTrue(b.alerted)

    def test_elevated_arrow_returns_to_its_shooter_with_sword(self):
        self.player.teleport((9112, 320))
        enemy = BasicEnemy(self.assets, "archer", (9344, 272), "test")
        self.world.enemies = [enemy]
        enemy.aim_at(self.player)
        self.combat.spawn_arrow(enemy)
        incoming = self.combat.projectiles[0].velocity.copy()
        self.assertGreater(incoming.y, 0)
        for _ in range(240):
            pressed = set()
            if self.combat.projectiles:
                arrow = self.combat.projectiles[0]
                if arrow.team == "enemy" and 22 < arrow.position.x - self.player.rect.centerx < 68:
                    pressed.add("sword")
            self.player.update(cfg.FIXED_DT, {}, pressed, self.world, self.combat)
            self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(self.combat.reflections, 1)
        self.assertFalse(enemy.alive)
        self.assertEqual(self.player.health, cfg.PLAYER_HEALTH)

    def test_reflection_opens_front_line_without_enemy_friendly_fire(self):
        self.player.teleport((4300, 320))
        soldier = BasicEnemy(self.assets, "lancer", (4400, 320), "test")
        archer = BasicEnemy(self.assets, "archer", (4590, 320), "test")
        self.world.enemies = [soldier, archer]
        archer.aim_at(self.player)
        self.combat.spawn_arrow(archer)
        for _ in range(180):
            pressed = set()
            if self.combat.projectiles:
                arrow = self.combat.projectiles[0]
                if arrow.team == "enemy" and 22 < arrow.position.x - self.player.rect.centerx < 68:
                    pressed.add("sword")
            self.player.update(cfg.FIXED_DT, {}, pressed, self.world, self.combat)
            self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertEqual(soldier.health, COMMON["health"]["lancer"] - cfg.REFLECT_DAMAGE)
        self.assertEqual(archer.health, COMMON["health"]["archer"])
        self.assertEqual(self.combat.reflections, 1)

    def test_captain_offers_all_patterns_at_full_health(self):
        captain = self.world.guardian
        self.player.teleport((captain.rect.centerx - 210, 320))
        seen = set()
        for _ in range(1200):
            captain.update(cfg.FIXED_DT, self.world, self.player, self.combat)
            seen.add(captain.state)
        self.assertTrue({"prepare", "strike", "guard", "ranged_prepare", "volley", "recover"} <= seen)
        self.assertEqual(captain.health, CAPTAIN["health"])
        self.assertTrue(captain.receive_hit(cfg.REFLECT_DAMAGE, self.player.rect.centerx, attack_kind="reflected"))
        self.assertTrue(captain.vulnerable)
        self.assertEqual(captain.state, "hurt")
        self.assertEqual(captain.guard_break, CAPTAIN["guard_break"])

    def test_sword_cannot_restart_captain_recovery_forever(self):
        captain = self.world.guardian
        captain.state, captain.timer = "recover", .60
        captain.alerted = True
        self.player.teleport((captain.rect.centerx - 50, 320))
        self.assertTrue(captain.receive_hit(18, self.player.rect.centerx))
        self.assertEqual(captain.state, "recover")
        self.assertEqual(captain.timer, .60)
        self.assertEqual(captain.health, CAPTAIN["health"] - 18)
        captain.update(CAPTAIN["recovery"] - .60 + .01, self.world, self.player, self.combat)
        self.assertEqual(captain.state, "idle")
        captain.state, captain.guard_break = "recover", .50
        self.assertTrue(captain.receive_hit(30, self.player.rect.centerx, finisher=True))
        self.assertEqual(captain.guard_break, .50)
        self.assertEqual(captain.state, "recover")

    def test_enemy_can_return_toward_post_after_reaching_leash(self):
        enemy = BasicEnemy(self.assets, "archer", (4300, 320), "test")
        enemy.rect.centerx += ARCHER["leash"]
        enemy.position.update(enemy.rect.topleft)
        enemy.alerted = True
        self.world.enemies = [enemy]
        before = enemy.position.x
        enemy.update(cfg.FIXED_DT, self.world, self.player, self.combat)
        self.assertLess(enemy.position.x, before)

    def test_rabbit_uses_real_wind_frames_and_one_animation_per_dash(self):
        self.assertTrue(self.assets.is_real("fx.rabbit"))
        frames = self.assets.frames("fx.rabbit")
        self.assertEqual(len(frames), 6)
        # Seis poses diferentes y transparencia real, no la silueta de carrera.
        self.assertEqual(len({pygame.image.tobytes(f, "RGBA") for f in frames}), 6)
        self.assertTrue(all(f.get_size() == (96, 64) for f in frames))
        self.assertTrue(all(0 < pygame.mask.from_surface(f).count() < 96 * 64 for f in frames))
        self.world.enemies.clear()
        self.player.teleport((300, 320))
        self.player.on_ground = True
        before_chi = self.player.chi
        for index in range(20):
            self.tick({"left": True}, {"dash"} if index == 0 else set())
        self.assertEqual(len(self.combat.trails), 1)
        self.assertEqual(self.combat.trails[0].facing, -1)
        self.assertEqual(self.player.chi, before_chi)
        self.assertGreater(self.player.dash_cooldown, 0)
        surface = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        age = self.combat.trails[0].age
        with patch.object(self.assets, "image", wraps=self.assets.image) as drawn:
            self.combat.draw_trails(surface, self.world.camera)
            self.assertEqual(drawn.call_args.args[0], "fx.rabbit")
            self.assertEqual(drawn.call_args.kwargs["facing"], -1)
        self.assertEqual(self.combat.trails[0].age, age, "Dibujar no adelanta la animación")
        for _ in range(20):
            self.tick()
        self.assertFalse(self.combat.trails)

    def test_rabbit_evades_charge_and_allows_sword_punish(self):
        captain = self.world.guardian
        self.world.enemies = [captain]
        self.player.teleport((captain.rect.centerx - 104, 320))
        self.player.on_ground = True
        captain.alerted = True
        captain.state, captain.timer = "prepare", CAPTAIN["windup"] - .08
        for index in range(60):
            self.tick({"left": True}, {"dash"} if index == 0 else set())
        self.assertEqual(self.player.health, cfg.PLAYER_HEALTH)
        self.assertEqual(captain.state, "recover")
        for _ in range(100):
            close = captain.rect.centerx - self.player.rect.centerx < 45
            self.tick({"right": not close}, {"sword"} if close else set())
            if captain.health < captain.max_health:
                break
        self.assertLess(captain.health, captain.max_health)

    def test_checkpoint_restores_tactical_cooldowns_and_pattern_index(self):
        self.player.teleport((LEVEL["checkpoint_x"], 320))
        self.player.on_ground = True
        self.world.squad_cooldowns["acero_a"] = .25
        self.world.guardian.pattern_index = 2
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        saved = self.world.squad_cooldowns.copy()
        self.world.squad_cooldowns.clear()
        self.world.guardian.pattern_index = 99
        self.world.restart(self.player, self.combat)
        self.assertEqual(self.world.squad_cooldowns, saved)
        self.assertEqual(self.world.guardian.pattern_index, 2)

    def test_intro_can_be_skipped_while_moving_and_rabbit_is_owned(self):
        game = Game(headless=True)
        self.assertTrue(game.level.rabbit_owned and game.player.rabbit_owned)
        self.assertEqual(game.level.message, INTRO)
        self.assertGreater(game.level.message_time, 0)
        game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d)])
        game.step()
        self.assertEqual(game.level.message_time, 0)
        self.assertGreater(game.player.rect.centerx, 72)
        self.assertTrue(game.player.dash_ready)


if __name__ == "__main__":
    unittest.main()
