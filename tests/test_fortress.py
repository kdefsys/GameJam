"""Progression, boss, rescue and checkpoint contracts for the Fortress."""
import logging
import os
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

import settings as cfg
from assets_loader import CATALOG
from combat import Projectile
from fortress_balance import BOSS, BOSS_ATTACKS, BOSS_GUIDANCE, FUSION, MASTERS, MASTERS_BOUT, SEAL_SEQUENCE
from main import Game
from tiger_boss import SpiritTiger


class FortressTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True, level="fortress")
        self.world = self.game.level
        self.player = self.game.player
        self.combat = self.game.combat
        self.addCleanup(pygame.quit)

    def test_defeated_troop_keeps_its_colors_and_finishes_death_animation(self):
        enemy = self.world.enemies[0]
        self.player.teleport((enemy.rect.centerx - 120, cfg.GROUND_Y))
        self.world.camera.follow(self.player, 0, immediate=True)
        self.assertTrue(self.combat.damage_target(enemy, enemy.health, self.player.rect.centerx))

        death_frame = self.world.assets.image(f"enemy.{enemy.kind}", 0, "death", enemy.facing)
        position = self.world.camera.point((enemy.rect.centerx - 32, enemy.rect.bottom - 56))
        expected = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        expected.blit(death_frame, position)
        rendered = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        enemy.draw(rendered, self.world.camera, fortress_art=True)
        self.assertTrue(pygame.image.tobytes(rendered, "RGBA") == pygame.image.tobytes(expected, "RGBA"),
                        "El cuadro de muerte debe conservar los colores del sprite.")

        for _ in range(round(.3 / cfg.FIXED_DT)):
            self.game.step()
        self.assertGreater(enemy.animation()[1], 0)
        for _ in range(round(.5 / cfg.FIXED_DT)):
            self.game.step()
        rendered.fill((0, 0, 0, 0))
        enemy.draw(rendered, self.world.camera, fortress_art=True)
        self.assertFalse(rendered.get_bounding_rect())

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
        self.world.camera.follow(self.player, 0, immediate=True)
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertFalse(self.world.cinematic)
        for seal in self.world.seals:
            self.world.activate_seal(seal)
        self.game.step()
        self.assertFalse(self.world.cinematic)
        self.assertFalse(self.world.guardian.active)
        boss_screen_x = self.world.balance.LEVEL["boss_x"] - self.world.camera.x
        self.assertGreaterEqual(boss_screen_x, 0)
        self.assertLess(boss_screen_x, cfg.INTERNAL_WIDTH)

        bout = self.world.throne
        states = {}
        for _ in range(round(12 / cfg.FIXED_DT)):
            self.game.step()
            for master in bout.masters:
                states.setdefault(master.name, set()).add(master.state)
            if bout.time < MASTERS_BOUT["duration"]:
                self.assertFalse(self.world.cinematic)
            if self.world.cinematic:
                break
        for name in MASTERS:
            self.assertTrue({"warn", "strike", "recover"} <= states[name])
        self.assertGreater(bout.time, MASTERS_BOUT["duration"])
        self.assertIsNone(bout.attacker)
        self.assertEqual(self.world.cinematic_state, "fusion")
        self.assertFalse(self.combat.projectiles)
        self.assertEqual(tuple(bout.formation(0)), tuple(master.rect.midbottom for master in bout.masters))
        self.assertTrue(all(master not in self.world.damageable_targets() for master in bout.masters))
        with patch.object(self.world.guardian, "enter_arena", wraps=self.world.guardian.enter_arena) as enter:
            self.advance_fusion()
            for _ in range(6):
                self.game.step()
            enter.assert_called_once()
        self.assertFalse(self.world.cinematic)
        self.assertTrue(self.world.guardian.active)
        self.assertEqual(self.world.guardian.state, "arrival")
        self.assertIsNone(self.world.guardian.attack_rect)

    def enter_throne(self):
        for seal in self.world.seals:
            if not seal.active:
                self.world.activate_seal(seal)
        self.player.teleport((self.world.balance.LEVEL["throne_trigger_x"], cfg.GROUND_Y))
        self.game.step()
        self.assertIsNotNone(self.world.throne)

    def wait_for_fusion(self):
        for _ in range(round(12.5 / cfg.FIXED_DT)):
            if self.world.cinematic:
                break
            self.game.step()
        self.assertEqual(self.world.cinematic_state, "fusion")

    def advance_fusion(self):
        for _ in range(round(FUSION["duration"] / cfg.FIXED_DT) - 1):
            self.game.step()
        self.assertFalse(self.world.guardian.active)
        self.game.step()

    def test_master_targets_accept_sword_chi_and_shen_arrow_reflects(self):
        self.enter_throne()
        bout = self.world.throne
        mei, shen, bao = bout.masters
        self.player.facing = 1
        self.player.teleport((mei.rect.centerx - 28, cfg.GROUND_Y))
        self.player.start_sword()
        self.player.attack_time = cfg.SWORD_DURATION[0] * cfg.SWORD_ACTIVE[0]
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertGreater(mei.reel, 0)
        self.assertEqual(shen.reel, 0)
        self.player.combo = -1
        self.player.teleport((bao.rect.centerx - 30, cfg.GROUND_Y))
        self.combat.spawn_chi(self.player)
        for _ in range(8):
            self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertGreater(bao.reel, 0)

        self.player.teleport((shen.rect.centerx - 42, cfg.GROUND_Y))
        shen.begin_turn(self.player, self.world.assets)
        shen.update(shen.rules["windup"], self.player, self.combat, False)
        (arrow,) = self.combat.projectiles
        self.player.start_sword()
        self.player.attack_time = cfg.SWORD_DURATION[0] * cfg.SWORD_ACTIVE[0]
        self.combat.update(cfg.FIXED_DT, self.world, self.player)
        self.assertTrue(arrow.reflected)
        self.assertGreater(arrow.velocity.x, 0)

    def test_defeat_key_gate_and_lian_rescue_complete_campaign(self):
        for seal in self.world.seals:
            self.world.activate_seal(seal)
        self.player.teleport(self.world.guardian.rect.midbottom)
        self.world.camera.follow(self.player, 0, immediate=True)
        self.world.boss_intro_started = True
        self.world.guardian.health = 0
        self.world.guardian.enter("death")
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "tiger_falls")
        self.world.update(1.5, self.player, self.combat)
        self.assertEqual(self.world.cinematic_state, "masters_fall")
        self.world.update(1.2, self.player, self.combat)
        self.assertTrue(self.world.key_available)
        self.assertTrue(self.world.camera.view.collidepoint(self.world.key_x, 300))
        self.assertGreater(self.world.lian_x, self.world.balance.LEVEL["prison_gate_x"])

        self.player.teleport((self.world.balance.LEVEL["boss_x"], 320))
        self.world.interact(self.player)
        self.assertTrue(self.world.key_collected)
        self.player.teleport((self.world.balance.LEVEL["prison_gate_x"], 320))
        self.world.camera.follow(self.player, 0, immediate=True)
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
        self.assertFalse(self.world.finished, "La salida espera también a Lian")
        for _ in range(600):
            self.world.update(cfg.FIXED_DT, self.player, self.combat)
            if self.world.finished:
                break
        self.assertTrue(self.world.finished)

    def test_interaction_error_retains_active_seals_and_sword_ignores_them(self):
        rabbit, dragon, tiger = self.world.seals
        self.assertNotIn(rabbit, self.world.damageable_targets())
        self.player.teleport(rabbit.rect.midbottom)
        self.world.interact(self.player)
        self.player.teleport(tiger.rect.midbottom)
        self.world.interact(self.player)
        self.assertEqual(self.world.seal_index, 1)
        self.assertTrue(rabbit.active)
        self.assertFalse(tiger.active)
        self.assertIn("Dragón", self.world.message)
        self.player.teleport(dragon.rect.midbottom)
        self.world.interact(self.player)
        self.assertEqual(self.world.seal_index, 2)

    def test_launcher_requires_full_visible_warning_and_keeps_direction(self):
        trap = next(trap for trap in self.world.traps if trap["kind"] == "launcher")
        self.player.teleport((trap["x"] - 80, 320))
        self.world._update_traps(.2, self.player, self.combat)
        self.assertFalse(trap["armed"])
        self.world.camera.follow(self.player, 0, immediate=True)
        self.world._update_traps(.2, self.player, self.combat)
        self.assertTrue(trap["warning_phase"])
        self.assertFalse(self.combat.projectiles)
        self.player.teleport((trap["x"] + 80, 320))
        self.world._update_traps(trap["warning"] - .19, self.player, self.combat)
        self.assertEqual(len(self.combat.projectiles), 1)
        self.assertLess(self.combat.projectiles[0].velocity.x, 0)
        self.world._update_traps(.05, self.player, self.combat)
        self.assertEqual(len(self.combat.projectiles), 1)

    def test_leap_lands_at_its_marker_and_damage_does_not_track_player(self):
        tiger = self.world.guardian
        tiger.active = True
        self.player.teleport((tiger.rect.centerx + 185, 320))
        tiger._begin_attack(self.player, "leap")
        marker = tiger.attack_area()
        self.assertEqual(tiger.animation(), ("leap", 0))
        tiger.update(BOSS_ATTACKS["leap"]["windup"], self.world, self.player, self.combat)
        self.assertEqual(tiger.animation(), ("leap", 2))
        self.assertIsNone(tiger.attack_rect)
        self.player.teleport((tiger.aim_x + 160, 320))
        tiger.update(BOSS["leap_flight"], self.world, self.player, self.combat)
        self.assertEqual(tiger.animation(), ("leap", 7))
        self.assertEqual(tiger.rect.centerx, marker.centerx)
        self.assertEqual(tiger.attack_rect, marker)
        self.assertEqual(self.player.health, cfg.PLAYER_HEALTH)
        self.assertEqual([p.kind for p in self.combat.projectiles], ["wave", "wave"])
        self.player.teleport((marker.centerx, 320))
        tiger.update(cfg.FIXED_DT, self.world, self.player, self.combat)
        self.assertEqual(self.player.health, cfg.PLAYER_HEALTH - 1)

    def test_attack_commit_and_recovery_have_fixed_bounds(self):
        for move in ("claw", "breath"):
            for facing in (-1, 1):
                with self.subTest(move=move, facing=facing):
                    guardian = self.world.guardian
                    tiger = SpiritTiger(self.world.assets, guardian.rect.midbottom, guardian.arena)
                    tiger.active = True
                    self.player.restore((tiger.rect.centerx + facing * 70, 320))
                    tiger._begin_attack(self.player, move)
                    marker = tiger.attack_area()
                    self.assertFalse(tiger.receive_hit(18, tiger.rect.centerx))
                    self.assertTrue(tiger.receive_hit(30, tiger.rect.centerx, attack_kind="reflected"))
                    tiger.update(tiger.windup, self.world, self.player, self.combat)
                    self.assertEqual(tiger.animation(), (move, 4))
                    self.assertIsNone(tiger.attack_rect)
                    for _ in range(round(tiger.move["duration"] / cfg.FIXED_DT) + 2):
                        tiger.update(cfg.FIXED_DT, self.world, self.player, self.combat)
                        self.assertEqual(tiger.facing, facing)
                        if tiger.vulnerable:
                            break
                        active_pose = 5 <= tiger.animation()[1] <= 9
                        self.assertEqual(tiger.attack_rect, marker if active_pose else None)
                    self.assertEqual(self.player.health, cfg.PLAYER_HEALTH - 1)
                    self.assertTrue(tiger.vulnerable)
                    recovery = tiger.recovery_duration + BOSS["reflect_bonus"]
                    for _ in range(round(recovery / cfg.FIXED_DT) + 2):
                        tiger.receive_hit(1, tiger.rect.centerx, attack_kind="reflected")
                        tiger.update(cfg.FIXED_DT, self.world, self.player, self.combat)
                    self.assertFalse(tiger.vulnerable)

    def test_phase_thresholds_and_final_phase_punishes_missed_leap_and_long_chain(self):
        tiger = self.world.guardian
        tiger.active = True
        tiger.enter("recover")
        for health, phase in ((337, 1), (336, 2), (169, 2), (168, 3)):
            self.assertTrue(tiger.receive_hit(tiger.health - health, tiger.rect.centerx))
            self.assertEqual(tiger.phase, phase)

        self.player.teleport((tiger.rect.centerx + 175, 320))
        tiger._begin_attack(self.player, "leap")
        tiger.update(tiger.windup, self.world, self.player, self.combat)
        self.player.teleport((tiger.aim_x - 100, 320))
        tiger.update(BOSS["leap_flight"], self.world, self.player, self.combat)
        tiger.update(tiger.move["duration"], self.world, self.player, self.combat)
        self.assertTrue(tiger.vulnerable and tiger.exhausted)
        self.assertEqual(tiger.recovery_duration, BOSS["missed_leap_recover"])
        tiger.update(.4, self.world, self.player, self.combat)
        self.assertEqual(tiger.animation(), ("stagger", 5))

        with patch.object(tiger.rng, "random", return_value=0):
            for move, expected in (("claw", "link"), ("breath", "link"), ("claw", "recover")):
                tiger._begin_attack(self.player, move)
                tiger.update(tiger.windup, self.world, self.player, self.combat)
                tiger.update(tiger.move["duration"], self.world, self.player, self.combat)
                self.assertEqual(tiger.state, expected)
        self.assertTrue(tiger.vulnerable and tiger.exhausted)
        self.assertEqual(tiger.recovery_duration, BOSS["chain_recover"])

    def test_observed_dashes_and_jumps_bias_leap_until_memory_expires(self):
        tiger, player = self.world.guardian, self.player
        tiger.phase = 3
        player.teleport((tiger.rect.centerx + 175, 320))
        player.on_ground = True

        def observe():
            tiger.age += cfg.FIXED_DT
            tiger._observe_player(cfg.FIXED_DT, player)
            return tiger._attack_weights(player)["leap"]

        baseline = observe()
        player.facing = 1
        weight = baseline
        for repeats in range(1, 4):
            player.dash_time = .1
            player.jumps += 1
            current = observe()
            if repeats > 1:
                self.assertGreater(current, weight)
            weight = current
            player.dash_time = 0
            observe()
        tiger._begin_attack(player, "leap")
        self.assertGreater(tiger.aim_x, player.rect.centerx)
        marker = tiger.attack_area()
        player.teleport((tiger.rect.centerx - 170, 320))
        tiger.active = True
        tiger.update(cfg.FIXED_DT, self.world, player, self.combat)
        self.assertEqual((tiger.attack_area(), tiger.facing), (marker, 1))

        tiger.age += BOSS["memory_seconds"]
        observe()
        self.assertFalse(tiger.dashes or tiger.jumps)

    def test_redraw_uses_each_row_mirrored_and_holds_last_death_frame_while_fading(self):
        tiger = self.world.guardian
        atlas = "sprites/bosses/spirit_tiger_redraw.png"
        self.assertEqual(CATALOG["boss.tiger"].path, atlas)
        sheet = pygame.image.load(str(cfg.ASSETS_DIR / atlas)).convert_alpha()
        for name, row, count in cfg.TIGER_ANIMATIONS:
            right = self.world.assets.frames("boss.tiger", name)
            left = self.world.assets.frames("boss.tiger", name, -1)
            self.assertEqual(len(right), count)
            for col, (image, mirrored) in enumerate(zip(right, left)):
                source = sheet.subsurface((256 * col, 192 * row, 256, 192))
                self.assertEqual(pygame.image.tobytes(image, "RGBA"), pygame.image.tobytes(source, "RGBA"))
                expected = pygame.transform.flip(image, True, False)
                self.assertEqual(pygame.image.tobytes(mirrored, "RGBA"), pygame.image.tobytes(expected, "RGBA"))

        tiger.active = True
        tiger.enter("recover")
        self.assertTrue(tiger.receive_hit(tiger.health, tiger.rect.centerx))
        self.world.camera.follow(tiger, 0, immediate=True)
        surface = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        for time in (BOSS["death_collapse"], BOSS["death_fade_start"], BOSS["death_duration"] - .12):
            surface.fill((0, 0, 0, 0))
            tiger.timer = time
            self.assertEqual(tiger.animation(), ("death", 11))
            tiger.draw(surface, self.world.camera)
            self.assertGreater(pygame.mask.from_surface(surface, 0).count(), 0)
        self.assertEqual(pygame.mask.from_surface(surface).count(), 0)
        self.world._start_boss_defeat(self.combat)
        self.world.skip_cinematic()
        surface.fill((0, 0, 0, 0))
        tiger.draw(surface, self.world.camera)
        self.assertEqual(pygame.mask.from_surface(surface, 0).count(), 0)

    def test_pause_and_skip_cinematic_suppress_held_actions(self):
        def key(k, event=pygame.KEYDOWN):
            self.game.handle_events([pygame.event.Event(event, key=k)])

        self.enter_throne()
        key(pygame.K_SPACE)
        self.game.step()
        self.assertFalse(self.world.cinematic or self.world.guardian.active)
        key(pygame.K_SPACE, pygame.KEYUP)
        self.wait_for_fusion()
        jumps = self.player.jumps
        key(pygame.K_ESCAPE)
        self.assertTrue(self.game.paused)
        self.game.step()
        self.assertEqual(self.world.cinematic_time, 0.0)
        key(pygame.K_ESCAPE, pygame.KEYUP)
        key(pygame.K_ESCAPE)
        key(pygame.K_SPACE)
        key(pygame.K_SPACE)
        self.game.step()
        self.assertFalse(self.world.cinematic)
        self.assertEqual(self.player.jumps, jumps)
        self.assertNotIn("jump", self.game.pending)
        self.assertFalse(self.world.key_available)
        self.assertTrue(self.world.guardian.alive)

    def test_throne_checkpoint_replays_bout_before_fusion_and_enters_tiger_after(self):
        for seal in self.world.seals:
            self.world.activate_seal(seal)
        self.player.teleport((self.world.balance.CHECKPOINTS[1], 320))
        self.player.on_ground = True
        self.world.update(cfg.FIXED_DT, self.player, self.combat)
        self.assertEqual(self.world.checkpoint_index, 2)
        self.enter_throne()
        self.player.health = 0
        self.game.restart()
        self.assertEqual(self.player.rect.midbottom, self.world.checkpoint_feet)
        self.assertFalse(self.world.guardian.active)
        self.assertFalse(self.world.fusion_complete)
        self.enter_throne()
        self.wait_for_fusion()
        self.world.skip_cinematic()
        self.assertEqual(self.world.message, BOSS_GUIDANCE)
        self.assertGreater(self.world.message_time, 0)
        self.player.health = 0
        self.game.restart()
        self.assertTrue(self.world.puzzle_gate_open)
        self.assertEqual(self.world.seal_index, 3)
        self.assertEqual(self.player.rect.centerx, self.world.balance.LEVEL["throne_trigger_x"])
        self.assertFalse(self.world.cinematic)
        self.assertTrue(self.world.guardian.active)
        self.assertEqual(self.world.message_time, 0)
        self.assertFalse(self.world.key_available)

    def test_tiger_attack_and_recovery_do_not_show_instructions(self):
        tiger = self.world.guardian
        tiger.appear()
        self.player.teleport((self.world.balance.LEVEL["throne_trigger_x"], 320))
        for state, move in (("telegraph", "claw"), ("telegraph", "breath"),
                            ("telegraph", "leap"), ("recover", "leap")):
            with self.subTest(state=state, move=move):
                tiger.move_name = move
                tiger.enter(state)
                self.world._update_guidance(self.player)
                self.assertFalse(self.world.hints)

    def test_player_can_move_through_tiger_at_arena_boundary(self):
        tiger = self.world.guardian
        self.world.boss_intro_started = True
        left = tiger.arena[0]
        tiger.rect.left = left + 34
        self.player.teleport((left + 11, 320))
        self.world.move_actor(self.player, -100, 0)
        self.assertGreaterEqual(self.player.rect.left, left)
        self.world.move_actor(self.player, 165, 0)
        self.assertGreater(self.player.rect.left, tiger.rect.right)

    def test_catalog_and_silent_mode(self):
        from assets_loader import CATALOG
        for key in CATALOG:
            if key.startswith("fortress."):
                self.assertTrue(self.game.assets.is_real(key), key)
        pygame.mixer.quit()
        self.world.assets.music("boss")
        self.world.assets.play("tiger_roar")
        self.game.draw()

    def test_death_in_each_sector_returns_to_latest_checkpoint(self):
        g = self.game
        for left, right, _, title in self.world.balance.STAGES:
            with self.subTest(sector=title):
                g.start_level("fortress")
                world, player = g.level, g.player
                x = (left + right) // 2
                expected = sum(checkpoint < x for checkpoint in world.balance.CHECKPOINTS)
                for index, checkpoint in enumerate(world.balance.CHECKPOINTS[:expected], 1):
                    required = 1 if index == 1 else len(world.seals)
                    for seal in world.seals[world.seal_index:required]:
                        world.activate_seal(seal)
                    player.teleport((checkpoint, cfg.GROUND_Y))
                    player.on_ground = True
                    world.update(cfg.FIXED_DT, player, g.combat)
                before = world.checkpoint_feet, world.seal_index
                player.teleport((x, cfg.GROUND_Y))
                player.health = 0
                g.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r),
                                 pygame.event.Event(pygame.KEYUP, key=pygame.K_r)])
                self.assertEqual(world.checkpoint_index, expected)
                self.assertEqual((player.rect.midbottom, world.seal_index), before)
                self.assertEqual((player.health, player.chi), (cfg.PLAYER_HEALTH, cfg.CHI_MAX))
                self.assertFalse(any(trap["armed"] for trap in world.traps))
                self.assertTrue(world.guardian.alive)
                self.assertFalse(world.key_collected or world.lian_rescued)

    def test_guide_and_inventory_pause_interaction(self):
        self.player.teleport(self.world.seals[0].rect.midbottom)

        def tap(key):
            self.game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                     pygame.event.Event(pygame.KEYUP, key=key)])

        for key, flag in ((pygame.K_h, "help_open"), (pygame.K_i, "inventory_open")):
            tap(key)
            self.assertTrue(getattr(self.game, flag))
            tap(pygame.K_e)
            self.game.step()
            self.assertEqual(self.world.seal_index, 0)
            tap(key)
        tap(pygame.K_e)
        self.assertEqual(self.world.seal_index, 1)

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
