"""Modelo, integración de fabricación, recarga y rollback conjunto del mundo."""
import logging
import os
import unittest
from collections import Counter

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import settings as cfg
from main import Game
from enemies import BasicEnemy
from combat import Projectile
from progression import Progression
from progression_balance import MATERIALS, RECIPES, COSTS, EFFECTS, PILL_LIMIT
from forest_balance import MATERIAL_PICKUPS, MATERIAL_REWARDS, ENCOUNTERS, BAMBOO_FEET, CHECKPOINTS


class ModelTests(unittest.TestCase):
    def test_pill_cost_stock_cap_and_legacy_snapshot(self):
        p = Progression()
        old = p.snapshot()
        del old["pill_count"]
        p.add("bamboo_fiber", 9)
        before = p.snapshot()
        self.assertFalse(p.craft("pill"))
        self.assertEqual(p.snapshot(), before)
        p.add("jade_dust", 9)
        for _ in range(PILL_LIMIT):
            self.assertTrue(p.craft("pill"))
        full = p.snapshot()
        self.assertEqual(p.count("bamboo_fiber"), 9 - PILL_LIMIT)
        self.assertEqual(p.count("jade_dust"), 9 - PILL_LIMIT)
        self.assertFalse(p.craft("pill"))
        self.assertEqual(p.snapshot(), full)
        self.assertTrue(p.consume_pill())
        p.restore(full)
        self.assertEqual(p.pill_count, PILL_LIMIT)
        p.restore(old)
        self.assertEqual(p.pill_count, 0)

    def test_stack_partial_unknown_rejection_and_stable_holes(self):
        p = Progression()
        for material in MATERIALS:
            self.assertEqual(p.add(material, 10), 1)
        self.assertEqual(p.add("future_material", 4), 4)
        self.assertEqual(p.add("jade_dust", 3), 3)
        self.assertEqual(len(p.slots), 4)
        p = Progression()
        p.add("bamboo_fiber", 2)
        p.add("spirit_ink", 1)
        p.add("jade_dust", 1)
        self.assertTrue(p.craft("rabbit"))
        self.assertEqual(p.slots, [None, ("spirit_ink", 1), None, None])
        p.add("bronze_fragment", 1)
        self.assertEqual(p.slots[0], ("bronze_fragment", 1))

    def test_every_recipe_all_levels_exact_cost_and_atomic_failure(self):
        for recipe, (_, a, b) in RECIPES.items():
            p = Progression()
            before = p.snapshot()
            self.assertFalse(p.craft(recipe))
            self.assertEqual(p.snapshot(), before)
            p.add(a, 9)
            p.add(b, 9)
            for level, (qa, qb) in enumerate(COSTS, 1):
                na, nb = p.count(a), p.count(b)
                self.assertTrue(p.craft(recipe))
                self.assertEqual((p.count(a), p.count(b)), (na-qa, nb-qb))
                self.assertEqual(p.effect(recipe), EFFECTS[recipe][level])
            before = p.snapshot()
            self.assertFalse(p.craft(recipe))
            self.assertEqual(p.snapshot(), before)

    def test_example_and_independent_snapshot(self):
        p = Progression()
        p.add("bamboo_fiber", 4)
        p.add("jade_dust", 2)
        self.assertTrue(p.craft("rabbit"))
        self.assertEqual((p.count("bamboo_fiber"), p.count("jade_dust")), (2, 1))
        self.assertEqual(p.dash_cooldown, 3.5)
        state = p.snapshot()
        p.add("bamboo_fiber", 7)
        p.restore(state)
        p.restore(state)
        self.assertEqual(p.dash_cooldown, 3.5)
        p.slots[0] = None
        self.assertEqual(state["slots"][0], ["bamboo_fiber", 2])
        state["levels"]["rabbit"] = 4
        with self.assertRaises(ValueError):
            p.restore(state)

    def test_material_budget_per_stage(self):
        budgets = [Counter() for _ in range(3)]
        for _, material, quantity, feet in MATERIAL_PICKUPS:
            budgets[int(feet[0] // 4096)][material] += quantity
        for emitter, material, quantity in MATERIAL_REWARDS:
            kind, index = emitter.split(".")
            x = BAMBOO_FEET[int(index)][0] if kind == "bamboo" else ENCOUNTERS[int(index)][1][0]
            budgets[int(x // 4096)][material] += quantity
        self.assertEqual([tuple(b[m] for m in MATERIALS) for b in budgets],
                         [(4, 2, 0, 0), (3, 3, 4, 2), (2, 4, 5, 5)])


class InventoryIntegrationTests(unittest.TestCase):
    def setUp(self):
        logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
        self.game = Game(headless=True)
        self.addCleanup(pygame.quit)

    def key(self, key):
        self.game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                 pygame.event.Event(pygame.KEYUP, key=key)])

    def supply(self):
        self.game.progression.add("bamboo_fiber", 4)
        self.game.progression.add("jade_dust", 2)

    def test_combine_pills_in_inventory_and_use_on_live_gameplay(self):
        g = self.game
        self.supply()
        self.key(pygame.K_i)
        for _ in RECIPES:
            self.key(pygame.K_DOWN)
        self.key(pygame.K_RETURN)
        self.key(pygame.K_RETURN)
        self.assertEqual(g.progression.pill_count, 2)
        g.player.health -= 2
        self.key(pygame.K_l)
        g.step()
        self.assertEqual(g.progression.pill_count, 2)
        self.key(pygame.K_i)
        self.key(pygame.K_l)
        g.step()
        self.assertEqual(g.player.health, g.player.max_health - 1)
        self.assertEqual(g.progression.pill_count, 1)
        self.assertTrue(g.combat.particles)

        for health in (g.player.max_health, 0):
            g.player.health = health
            self.key(pygame.K_l)
            g.step()
            self.assertEqual(g.player.health, health)
            self.assertEqual(g.progression.pill_count, 1)

    def test_open_craft_draw_pause_and_no_input_leak(self):
        g = self.game
        self.supply()
        self.key(pygame.K_i)
        self.assertTrue(g.inventory_open)
        self.key(pygame.K_RETURN)
        self.assertEqual(g.progression.levels["rabbit"], 1)
        before = (g.player.age, g.level.time)
        g.step()
        self.assertEqual((g.player.age, g.level.time), before)
        for width, height in ((640, 360), (1280, 720), (1920, 1080), (1400, 900)):
            g.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=width, h=height)])
            g.draw()
            self.assertTrue(all(g.ui.rect((0, 0, 640, 360)).contains(b) for b, _ in g.ui.buttons))
        g.toggle_fullscreen()
        g.draw()
        g.toggle_fullscreen()
        g.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_k)])
        self.key(pygame.K_i)
        g.step()
        self.assertFalse(g.pending)
        self.assertFalse(g.combat.projectiles)
        self.assertEqual(g.player.combo, -1)
        self.key(pygame.K_ESCAPE)
        g.perform_ui("inventory")
        self.key(pygame.K_ESCAPE)
        self.assertTrue(g.paused)
        g.perform_ui("help")
        self.key(pygame.K_i)
        self.assertFalse(g.help_open)
        self.assertTrue(g.inventory_open)
        self.key(pygame.K_i)
        self.assertTrue(g.paused)

    def test_cooldown_denominator_rejected_inputs_draw_and_freezes(self):
        g = self.game
        g.step()
        g.pending.add("dash")
        g.step()
        self.assertEqual(g.player.dash_cooldown, 4)
        self.supply()
        g.progression.craft("rabbit")
        self.assertEqual(g.player.dash_cooldown_duration, 4)
        g.pending.add("dash")
        g.step()
        self.assertAlmostEqual(g.player.dash_cooldown, 4-cfg.FIXED_DT)
        for modal in ("paused", "help_open", "inventory_open"):
            setattr(g, modal, True)
            before = g.player.dash_cooldown
            g.step()
            g.draw()
            g.draw()
            self.assertEqual(g.player.dash_cooldown, before)
            setattr(g, modal, False)
        g.combat.hitstop = .1
        before = g.player.dash_cooldown
        g.step()
        self.assertEqual(g.player.dash_cooldown, before)
        g.restart()
        self.assertTrue(g.player.dash_ready)

    def test_partial_pickup_and_rewards_rollback_together(self):
        g = self.game
        p, w = g.progression, g.level
        p.add("bamboo_fiber", 8)
        pickup = w.pickups[3]
        g.player.teleport(pickup["feet"])
        w.update_materials(g.player)
        self.assertEqual(p.count("bamboo_fiber"), 9)
        self.assertEqual(pickup["quantity"], 1)
        w.bamboos[0].health = 0
        w.update_materials(g.player)
        self.assertIn("bamboo.0", w.emitted_rewards)
        g.player.teleport((CHECKPOINTS[0], 320))
        g.player.on_ground = True
        w.update(cfg.FIXED_DT, g.player, g.combat)
        state = p.snapshot()
        objects = [dict(obj) for obj in w.pickups]
        p.add("jade_dust", 9)
        p.craft("rabbit")
        w.pickups[3]["quantity"] = 0
        g.player.health = 0
        g.restart()
        self.assertEqual(p.snapshot(), state)
        self.assertEqual(w.pickups, objects)
        self.assertFalse(w.bamboos[0].alive)
        w.update_materials(g.player)
        self.assertEqual(sum(obj["id"] == "reward.bamboo.0" for obj in w.pickups), 1)
        self.assertTrue(g.player.dash_ready)

    def test_checkpoint_crafted_level_and_initial_restart(self):
        g = self.game
        self.supply()
        g.progression.craft("rabbit")
        g.player.teleport((CHECKPOINTS[0], 320))
        g.player.on_ground = True
        g.level.update(cfg.FIXED_DT, g.player, g.combat)
        saved = g.progression.snapshot()
        g.progression.add("bamboo_fiber", 9)
        g.progression.add("jade_dust", 9)
        g.progression.craft("rabbit")
        self.key(pygame.K_r)
        self.assertEqual(g.progression.snapshot(), saved)
        self.assertEqual(g.player.progression.dash_cooldown, 3.5)
        self.assertEqual(g.player.dash_cooldown, 0)

    def test_combat_effects_once_per_target_no_bamboo_or_block_bonus(self):
        g = self.game
        p, w, combat = g.player, g.level, g.combat
        g.progression.levels["return"] = 3
        w.bamboos.clear()
        enemy = BasicEnemy(g.assets, "lancer", (105, 320))
        w.enemies = [enemy]
        p.chi = 40
        p.start_sword()
        p.attack_time = .1
        combat.update(cfg.FIXED_DT, w, p)
        combat.update(cfg.FIXED_DT, w, p)
        self.assertEqual(p.chi, 46)
        shield = BasicEnemy(g.assets, "shield_guard", (105, 320))
        shield.facing = -1
        w.enemies = [shield]
        p.start_sword()
        p.attack_time = .1
        combat.update(cfg.FIXED_DT, w, p)
        self.assertEqual(p.chi, 46)
        arrow = Projectile(pygame.Vector2(110, 300), pygame.Vector2(-310, 0), "enemy", 1, "arrow")
        combat.reflect(arrow, p)
        self.assertEqual(p.chi, 54)
        p.chi = 99
        combat.reflect(Projectile(pygame.Vector2(110, 300), pygame.Vector2(-310, 0), "enemy", 1, "arrow"), p)
        self.assertEqual(p.chi, cfg.CHI_MAX)
        g.progression.levels["channel"] = 3
        p.combo, p.shot_cooldown, p.chi_wait, p.chi = -1, 0, 10, 40
        p.update(cfg.FIXED_DT, {"chi": True}, set(), w, combat)
        self.assertEqual(p.chi, 35.5)

    def test_nonlethal_fall_preserves_progression_initial_restart_clears_it(self):
        g = self.game
        self.supply()
        g.progression.craft("rabbit")
        saved = g.progression.snapshot()
        g.player.teleport((100, cfg.WORLD_HEIGHT + 200))
        g.player.update(cfg.FIXED_DT, {}, set(), g.level, g.combat)
        self.assertEqual(g.progression.snapshot(), saved)
        self.assertEqual(g.player.health, cfg.PLAYER_HEALTH - 1)
        g.restart()
        self.assertEqual(g.progression.snapshot(), Progression().snapshot())

    def test_repeated_keys_clicks_and_buffered_attacks(self):
        g = self.game
        g.progression.add("bamboo_fiber", 9)
        g.progression.add("jade_dust", 9)
        g.player.sword_buffer = g.player.jump_buffer = .1
        self.key(pygame.K_i)
        self.assertEqual((g.player.sword_buffer, g.player.jump_buffer), (0, 0))
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
        g.handle_events([event, event])
        self.assertEqual(g.progression.levels["rabbit"], 1)
        box = g.ui.buttons[0][0]
        pos = (box.centerx + g.offset[0], box.centery + g.offset[1])
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)
        g.handle_events([click, click])
        self.assertEqual(g.progression.levels["rabbit"], 2)

    def test_half_icon_fill_keeps_asset_unchanged(self):
        g = self.game
        p = g.player
        g.ui.configure((640, 360))
        original = g.assets.image("ui.talisman_rabbit")
        unchanged = pygame.image.tobytes(original, "RGBA")
        p.dash_cooldown_duration, p.dash_cooldown = 4, 2
        area = pygame.Surface((640, 360))
        g.ui.draw_inventory_hud(area, p)
        full, dark = g.ui.icons[("rabbit_cooldown", (28, 28))]
        for y in range(28):
            expected = dark if y < 14 else full
            for x in range(28):
                if expected.get_at((x, y)).a == 255:
                    self.assertEqual(area.get_at((16+x, 62+y))[:3], expected.get_at((x, y))[:3])
        self.assertEqual(pygame.image.tobytes(original, "RGBA"), unchanged)


if __name__ == "__main__":
    unittest.main()
