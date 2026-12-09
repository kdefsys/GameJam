"""Regresiones de composición nativa, menús y aprendizaje por acciones reales."""
import logging
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'

import pygame
import settings as cfg
from combat import Projectile
from forest_balance import GAPS
from main import Game


class NativeUITests(unittest.TestCase):
    def setUp(self):
        logging.getLogger('assets_loader').setLevel(logging.CRITICAL)
        self.game = Game(headless=True)
        self.addCleanup(pygame.quit)

    def key(self, key):
        self.game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                 pygame.event.Event(pygame.KEYUP, key=key)])

    def resize(self, width, height):
        self.game.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=width, h=height)])

    def test_ui_draws_only_after_world_is_scaled(self):
        self.resize(1280, 720)
        ink = (246, 31, 178)
        with patch.object(self.game.ui, 'draw', side_effect=lambda area, *a: area.fill(ink)) as draw:
            self.game.draw()
        area = draw.call_args.args[0]
        self.assertIs(area.get_parent(), self.game.window)
        self.assertEqual(area.get_size(), (1280, 720))
        self.assertEqual(self.game.window.get_at((200, 200))[:3], ink)
        self.assertNotEqual(self.game.canvas.get_at((100, 100))[:3], ink)
        self.assertEqual(self.game.canvas.get_size(), cfg.INTERNAL_SIZE)

    def test_large_desktop_has_no_two_times_cap(self):
        with patch('pygame.display.get_desktop_sizes', return_value=[(2560, 1600)]):
            game = Game(headless=True)
        self.assertEqual(game.window.get_size(), (2560, 1440))
        self.assertEqual(game.scale, 4)

    def test_click_and_hover_use_native_pixels_with_letterboxing(self):
        self.resize(1400, 900)
        self.key(pygame.K_ESCAPE)
        self.assertEqual(self.game.offset, (60, 90))
        help_box = next(box for box, action in self.game.ui.buttons if action == 'help')
        point = (help_box.centerx+60, help_box.centery+90)
        self.game.handle_events([pygame.event.Event(pygame.MOUSEMOTION, pos=point)])
        self.assertEqual(self.game.ui.selected, 1)
        self.game.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=point, button=1)])
        self.assertTrue(self.game.help_open)
        self.assertTrue(self.game.paused)
        self.assertIsNone(self.game.ui.click((-1, -1)))

    def test_keyboard_menu_and_guide_restore_previous_pause(self):
        self.key(pygame.K_ESCAPE)
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RETURN)
        self.assertTrue(self.game.help_open)
        self.game.combat.freeze(.1)
        state = (self.game.level.time, self.game.player.age, self.game.combat.hitstop)
        self.game.step()
        self.assertEqual(state, (self.game.level.time, self.game.player.age, self.game.combat.hitstop))
        self.key(pygame.K_RETURN)
        self.assertFalse(self.game.help_open)
        self.assertTrue(self.game.paused)
        self.key(pygame.K_ESCAPE)
        self.key(pygame.K_F3)
        self.assertTrue(self.game.help_open)
        self.assertFalse(self.game.paused)
        self.key(pygame.K_h)
        self.assertFalse(self.game.help_open)
        self.assertFalse(self.game.paused)

    def test_menu_input_does_not_queue_attacks_or_leave_stale_buttons(self):
        self.key(pygame.K_h)
        self.game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_k),
                                 pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j)])
        self.key(pygame.K_ESCAPE)
        self.game.step()
        self.assertFalse(self.game.pending)
        self.assertEqual(self.game.player.combo, -1)
        self.assertFalse(self.game.combat.projectiles)
        self.assertEqual(self.game.ui.buttons, [])

    def test_fullscreen_roundtrip_restores_window_and_menu(self):
        self.resize(1280, 720)
        self.key(pygame.K_ESCAPE)
        self.key(pygame.K_F11)
        self.assertTrue(self.game.fullscreen)
        self.game.draw()
        self.assertTrue(any('MODO VENTANA' in label for label, _ in self.game.ui.actions))
        # El mismo cambio está disponible desde el botón de Pausa.
        self.game.perform_ui('fullscreen')
        self.assertFalse(self.game.fullscreen)
        self.assertEqual(self.game.window.get_size(), (1280, 720))
        self.assertTrue(self.game.paused)
        self.assertEqual(self.game.viewport.size, (1280, 720))

    def test_native_fonts_and_all_modals_at_multiple_resolutions(self):
        ui, level, player = self.game.ui, self.game.level, self.game.player
        initial_height = ui.normal.get_height()
        for size in ((640, 360), (1280, 720), (1920, 1080), (2560, 1440)):
            surface = pygame.Surface(size)
            for mode in ('pause', 'help', 'defeat', 'victory'):
                with self.subTest(size=size, mode=mode):
                    player.health = 0 if mode == 'defeat' else 5
                    level.finished = mode == 'victory'
                    ui.draw(surface, player, level, paused=mode == 'pause', help_open=mode == 'help')
                    self.assertEqual(ui.menu, mode)
                    self.assertTrue(all(surface.get_rect().contains(box) for box, _ in ui.buttons))
            self.assertGreaterEqual(ui.normal.get_height(), initial_height*(size[0]//640)-3)

    def test_screenshot_is_final_composed_window(self):
        self.resize(1280, 720)
        self.game.help_open = True
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'frame.png'
            self.game.run(max_frames=1, screenshot=path)
            frame = pygame.image.load(path)
            self.assertEqual(frame.get_size(), self.game.window.get_size())
            self.assertEqual(pygame.image.tobytes(frame, 'RGB'), pygame.image.tobytes(self.game.window, 'RGB'))

    def test_jump_records_success_not_rejected_air_input(self):
        player, level = self.game.player, self.game.level
        player.teleport((72, 200))
        self.game.pending.add('jump')
        self.game.step()
        self.assertNotIn('jump', level.tutorial_done)
        player.teleport((72, 320))
        self.game.step()
        self.game.pending.add('jump')
        self.game.step()
        self.assertIn('jump', level.tutorial_done)
        self.game.step()
        self.assertEqual(level.tutorial_feedback, 'Salto aprendido')
        self.assertGreater(level.tutorial_feedback_time, 0)
        self.game.restart()
        self.assertIn('jump', level.tutorial_done)
        self.assertFalse(level.tutorial_feedback_queue)

    def test_first_successes_are_recorded_once(self):
        player, level, combat = self.game.player, self.game.level, self.game.combat
        player.dash_cooldown = 1
        self.game.pending.add('dash')
        self.game.step()
        self.assertNotIn('dash', level.tutorial_done)
        player.dash_cooldown = 0
        self.game.pending.add('dash')
        self.game.step()
        self.assertIn('dash', level.tutorial_done)
        player.dash_time = 0
        self.game.held_keys.add(pygame.K_k)
        player.chi = 0
        self.game.step()
        self.assertNotIn('chi', level.tutorial_done)
        player.chi, player.shot_cooldown = cfg.CHI_MAX, 0
        self.game.step()
        self.assertIn('chi', level.tutorial_done)
        self.game.held_keys.clear()
        level.bamboos[0].receive_hit(18, player.rect.centerx)
        arrow = Projectile(pygame.Vector2(player.rect.center), pygame.Vector2(-310, 0), 'enemy', 1, 'arrow')
        combat.reflect(arrow, player)
        level.update(cfg.FIXED_DT, player, combat)
        learned = {'dash', 'chi', 'bamboo', 'reflect'}
        self.assertTrue(learned <= level.tutorial_done)
        queued = list(level.tutorial_feedback_queue)
        level._update_guidance(.01, player)
        level.complete_tutorial('reflect')
        self.assertEqual(level.tutorial_feedback_queue, queued)

    def test_every_gap_overrides_generic_tips_and_can_show_low_chi(self):
        player, level = self.game.player, self.game.level
        for left, right in GAPS:
            with self.subTest(gap=left):
                level.hints.clear()
                player.teleport((left-30, 320))
                player.chi = 0
                level._update_guidance(.25, player)
                self.assertEqual(set(level.hints), {f'gap.{left}', 'empty'})
                key = level.hints[f'gap.{left}'].key
                self.assertIn('ESPACIO', key)
                self.assertEqual('SHIFT' in key, right-left > 96)
        level.hints.clear()
        bamboo = level.bamboos[0]
        player.teleport((bamboo.feet[0]-31, 320))
        level._update_guidance(.25, player)
        self.assertIn(f'bamboo.{bamboo.feet[0]}', level.hints)
        self.assertIn('empty', level.hints)


if __name__ == '__main__':
    unittest.main()
