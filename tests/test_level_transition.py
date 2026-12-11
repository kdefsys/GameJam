"""Transición de campaña por teclado/ratón y continuidad de progreso."""
import logging
import os
import unittest
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
import settings as cfg
import forest_balance as forest
from main import Game
from combat import Projectile


class TransitionTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True)
        self.addCleanup(pygame.quit)

    def victory_fixture(self):
        g = self.game
        g.level.guardian.health = 0
        g.player.teleport((forest.LEVEL["exit_x"], 320))
        g.level.update(2, g.player, g.combat)
        self.assertTrue(g.level.finished)

    def test_cannot_continue_before_real_forest_victory(self):
        self.game.continue_level()
        self.game.perform_ui("skip_outro")
        self.assertEqual(self.game.level.definition.id, "forest")
        self.assertTrue(self.game.level.guardian.alive)

    def test_keyboard_transitions_once_preserving_progress_health_screen_and_shake(self):
        g = self.game
        g.progression.add("spirit_ink", 9)
        g.progression.add("jade_dust", 8)
        g.progression.add("bamboo_fiber", 9)
        g.progression.add("bronze_fragment", 7)
        g.progression.craft("rabbit")
        g.progression.craft("channel")
        before = g.progression.snapshot()
        g.player.max_health = 6
        self.victory_fixture()
        g.player.health, g.player.chi = 1, 2
        g.player.combo, g.player.sword_buffer, g.player.jump_buffer = 1, .1, .1
        g.combat.freeze(.1, 2)
        g.combat.burst((100,200))
        g.combat.projectiles.append(Projectile(pygame.Vector2(100,200), pygame.Vector2(50,0), "enemy",1))
        g.combat.shake_enabled = False
        screen = g.window
        g.held_keys.update((pygame.K_d, pygame.K_j))
        g.pending.update(("sword", "dash"))
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
        g.handle_events([event, event, pygame.event.Event(pygame.KEYDOWN,key=pygame.K_j)])
        market = g.level
        self.assertEqual(market.definition.id, "market")
        self.assertEqual(g.progression.snapshot(), before)
        self.assertIs(g.progression, market.progression)
        self.assertIs(g.progression, g.player.progression)
        self.assertIs(g.window, screen)
        self.assertFalse(g.combat.shake_enabled)
        self.assertEqual((g.player.health,g.player.max_health,g.player.chi), (6,6,cfg.CHI_MAX))
        self.assertEqual((g.player.combo,g.player.sword_buffer,g.player.jump_buffer),(-1,0,0))
        self.assertEqual(g.player.dash_cooldown,0)
        self.assertFalse(g.combat.projectiles or g.combat.trails or g.combat.particles or g.combat.sparks)
        self.assertEqual(g.combat.hitstop,0)
        self.assertFalse(g.held_keys or g.pending)
        self.assertTrue(market.rabbit_owned and g.player.rabbit_owned)
        self.assertFalse(pygame.mixer.music.get_busy())
        g.handle_events([event,event])
        self.assertIs(g.level,market)
        x = g.player.rect.centerx
        g.step()
        self.assertEqual(g.player.rect.centerx,x)
        g.progression.add("jade_dust", 1)
        g.player.health=0
        g.restart()
        self.assertEqual(g.level.definition.id,"market")
        self.assertEqual(g.progression.snapshot(),before)
        self.assertEqual((g.player.max_health,g.player.health),(6,6))
        g.handle_events([pygame.event.Event(pygame.KEYUP,key=pygame.K_d),
                         pygame.event.Event(pygame.KEYDOWN,key=pygame.K_d)])
        g.step()
        self.assertGreater(g.player.rect.centerx,x)

    def test_mouse_transition_repeated_clicks_are_not_replayed(self):
        self.victory_fixture()
        g=self.game
        g.draw()
        box=g.ui.buttons[0][0]
        pos=(box.centerx+g.offset[0],box.centery+g.offset[1])
        click=pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=pos,button=1)
        g.handle_events([click,click])
        market=g.level
        g.handle_events([click,click])
        self.assertEqual(market.definition.id,"market")
        self.assertIs(g.level,market)
        self.assertFalse(g.pending)
        self.assertFalse(g.inventory_open or g.help_open or g.paused)

    def test_transition_keeps_key_and_mouse_releases_in_the_same_event_batch(self):
        self.victory_fixture()
        g = self.game
        g.held_keys.add(pygame.K_d)
        g.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN),
                         pygame.event.Event(pygame.KEYUP,key=pygame.K_RETURN),
                         pygame.event.Event(pygame.KEYUP,key=pygame.K_d),
                         pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=(0,0))])
        self.assertFalse(g.suppressed_keys)
        self.assertFalse(g.mouse_down)
        g.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_d)])
        before=g.player.rect.centerx
        g.step()
        self.assertGreater(g.player.rect.centerx,before)

    def test_market_outro_transitions_once_to_fortress(self):
        g=self.game
        self.victory_fixture()
        g.continue_level()
        market=g.level
        market.lian_clue_seen=True
        for enemy in market.enemies:
            enemy.health=0
        g.player.teleport((market.balance.LEVEL["exit_x"],320))
        market.update(2,g.player,g.combat)
        self.assertTrue(market.finished)
        g.perform_ui("skip_outro")
        fortress=g.level
        self.assertEqual(fortress.definition.id, "fortress")
        self.assertEqual(fortress.definition.number, 3)
        g.perform_ui("skip_outro")
        self.assertIs(g.level, fortress)
        self.assertFalse(fortress.finished)
        g.draw()

    def test_final_victory_returns_to_title_and_can_start_again(self):
        g = self.game
        g.start_level("fortress")
        g.level.finished = True
        g.progression.add("jade_dust", 2)
        enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
        release = pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN)
        g.handle_events([enter, enter, release])
        self.assertTrue(g.menu)
        self.assertFalse(g.story_active)
        g.handle_events([enter, release])
        self.assertFalse(g.menu)
        self.assertTrue(g.story_active)
        self.assertEqual(g.level.definition.id, "forest")
        self.assertFalse(any(g.progression.slots))


if __name__ == "__main__":
    unittest.main()
