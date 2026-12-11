"""Yun: Los Cuatro Talismanes."""
import argparse
import logging
import os
from pathlib import Path
import sys

import pygame

import settings as cfg
from assets_loader import AssetLoader, CATALOG
from combat import Combat
from fortress_level import FortressLevel
from levels import Level
from level_data import LEVELS
from market_level import MarketLevel
from opening import Opening
from player import Player
from progression_balance import PILL_HEAL, PILL_LIMIT, PILL_NAME, RECIPES, ROMAN
from ui import UI
from progression import Progression


GAME_TITLE = "Yun: Los Cuatro Talismanes"


class Game:
    GAME_REVEAL_DURATION = .55

    def __init__(self, *, fullscreen=False, headless=False, menu=None, art_review=None, level="forest"):
        if headless:
            os.environ["SDL_VIDEODRIVER"] = "dummy"
            os.environ["SDL_AUDIODRIVER"] = "dummy"
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        definition = LEVELS[level]
        pygame.display.set_caption(f"{GAME_TITLE} · {definition.title}")
        self.fullscreen = fullscreen
        desktop = pygame.display.get_desktop_sizes()[0]
        factor = max(1, min(desktop[0] // cfg.INTERNAL_WIDTH,
                            (desktop[1] - 64) // cfg.INTERNAL_HEIGHT))
        self.windowed_size = (cfg.INTERNAL_WIDTH * factor, cfg.INTERNAL_HEIGHT * factor)
        if fullscreen:
            self.window = self.open_fullscreen()
        else:
            self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self.canvas = pygame.Surface(cfg.INTERNAL_SIZE).convert()
        self.assets = AssetLoader()
        icon = "ui.yun_icon" if self.assets.is_real("ui.yun_icon") else "ui.talisman_rabbit"
        pygame.display.set_icon(self.assets.image(icon))
        self.progression = Progression()
        self.load_level(level)
        self.combat = Combat(self.assets)
        self.ui = UI(self.assets)
        if art_review:
            from art_review import ArtReview
            self.art_review = ArtReview(self.assets, art_review)
        else:
            self.art_review = None
        self.running = True
        self.menu = not headless if menu is None else menu
        self.level_selector = False
        self.menu_selection = 0
        self.menu_time = 0.0
        self.opening = None
        self.game_reveal = 0.0
        self.paused = False
        self.help_open = False
        self.inventory_open = False
        self.mouse_down = False
        self.held_keys = set()
        self.suppressed_keys = set()
        self.pending = set()
        self.clock = pygame.time.Clock()
        self.scale = 1
        self.offset = (0, 0)
        self.update_viewport()
        if self.menu:
            pygame.display.set_caption(GAME_TITLE)
        self.assets.music(level)
        self.sync_menu()

    def load_level(self, level_id, max_health=cfg.PLAYER_HEALTH):
        definition = LEVELS[level_id]
        factory = {"market": MarketLevel, "fortress": FortressLevel}.get(level_id)
        if factory:
            self.level = factory(self.assets, self.progression, max_health=max_health)
        else:
            self.level = Level(self.assets, self.progression, definition, max_health=max_health)
        self.player = Player(self.assets, definition.spawn, self.progression)
        self.player.max_health = self.player.health = max_health

    def clear_level_input(self):
        self.suppressed_keys.update(self.held_keys)
        self.held_keys.clear()
        self.pending.clear()
        self.player.jump_buffer = self.player.sword_buffer = 0.0
        self.player.combo = -1
        self.player.dash_time = self.player.cast_time = 0.0
        self.player.cancel_charge()

    def start_level(self, level_id, *, story=False):
        self.progression = Progression()
        self.load_level(level_id)
        self.menu = self.level_selector = False
        self.menu_selection = 0
        self.finish_level_transition(play_music=not story)
        if story:
            self.start_story()
        self.sync_menu()

    def continue_level(self):
        """La confirmación de victoria es la única transición de campaña."""
        if not self.level.finished or self.player.health <= 0:
            return
        following = self.level.definition.next_level
        if following is None:
            self.return_to_title()
            return
        self.load_level(following, self.player.max_health)
        self.finish_level_transition()

    def finish_level_transition(self, *, play_music=True):
        self.combat.reset()
        self.combat.feedback_age = 0.0
        self.clear_level_input()
        self.paused = self.help_open = self.inventory_open = False
        self.ui.inventory_feedback = ""
        self.ui.menu, self.ui.buttons, self.ui.actions = None, [], []
        if play_music:
            self.assets.music(self.level.definition.id)
        pygame.display.set_caption(f"{GAME_TITLE} · {self.level.definition.title}")
        self.sync_menu()

    def return_to_title(self):
        self.clear_level_input()
        self.combat.reset()
        self.paused = self.help_open = self.inventory_open = False
        self.menu, self.level_selector = True, False
        self.menu_selection = 0
        self.menu_time = self.game_reveal = 0.0
        pygame.display.set_caption(GAME_TITLE)
        self.assets.music("forest", fade_ms=450)
        self.sync_menu()

    def restart(self):
        self.level.restart(self.player, self.combat)
        self.paused = False
        self.help_open = False
        self.inventory_open = False
        self.clear_level_input()
        self.sync_menu()

    def update_viewport(self):
        """Escala entera del mundo; la UI usa píxeles nativos dentro del viewport."""
        w, h = self.window.get_size()
        self.scale = max(1, min(w // cfg.INTERNAL_WIDTH, h // cfg.INTERNAL_HEIGHT))
        size = (cfg.INTERNAL_WIDTH * self.scale, cfg.INTERNAL_HEIGHT * self.scale)
        self.offset = ((w - size[0]) // 2, (h - size[1]) // 2)
        self.viewport = pygame.Rect(*self.offset, *size)
        self.ui.configure(size)

    def open_fullscreen(self):
        if pygame.display.get_driver() == "windows":
            from pygame._sdl2.video import Window

            if pygame.display.get_surface() is None:
                pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            # Desktop fullscreen also works when the monitor disallows a mode switch.
            Window.from_display_module().set_fullscreen(desktop=True)
            return pygame.display.get_surface()
        return pygame.display.set_mode(pygame.display.get_desktop_sizes()[0], pygame.FULLSCREEN)

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            # SDL puede aplicar primero el tamaño de salida de fullscreen (dummy
            # incluido). Reafirmar el tamaño guardado tras abandonar ese modo.
            if self.window.get_size() != self.windowed_size:
                self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        else:
            self.windowed_size = self.window.get_size()
            self.window = self.open_fullscreen()
        self.fullscreen = not self.fullscreen
        self.update_viewport()
        self.sync_menu()

    def sync_menu(self):
        if self.menu:
            self.ui.set_start_menu(self.level_selector, self.menu_selection)
            return
        if self.story_active:
            return
        if self.paused or self.help_open or self.inventory_open:
            self.player.cancel_charge()
        self.ui.set_menu(self.player, self.level, self.paused, self.help_open, self.fullscreen,
                         self.inventory_open, shake_enabled=self.combat.shake_enabled)

    @property
    def story_active(self):
        return self.opening is not None and self.opening.active

    def start_story(self):
        if self.opening is None:
            try:
                self.opening = Opening(self.assets)
            except (OSError, pygame.error) as error:
                logging.warning("No se pudo abrir la introducción: %s", error)
                self.assets.music(self.level.definition.id, fade_ms=450)
                return
        self.opening.start()
        self.paused = False
        self.game_reveal = 0.0
        self.level.time = 0.0

    def finish_story(self):
        if not self.story_active:
            return
        self.opening.stop()
        self.assets.music(self.level.definition.id, fade_ms=450)
        self.game_reveal = self.GAME_REVEAL_DURATION
        self.paused = False
        self.clear_level_input()

    def perform_ui(self, action):
        if action == "craft.pill":
            if self.progression.craft("pill"):
                self.ui.inventory_feedback = f"{PILL_NAME} preparada · L para usar"
                self.assets.play("pickup")
            else:
                self.ui.inventory_feedback = ("Reserva llena de píldoras"
                                              if self.progression.pill_count >= PILL_LIMIT
                                              else "Faltan materiales")
        elif action and action.startswith("craft."):
            recipe = action.split(".")[1]
            before = self.progression.effect(recipe)
            if self.progression.craft(recipe):
                self.ui.inventory_feedback = (f"{RECIPES[recipe][0]} {ROMAN[self.progression.levels[recipe]]} · "
                                              f"{before:g} → {self.progression.effect(recipe):g}")
                self.assets.play("pickup")
            else:
                self.ui.inventory_feedback = "MÁXIMO" if self.progression.levels[recipe] == 3 else "Faltan materiales"
        elif action == "inventory":
            self.inventory_open = True
            self.help_open = False
            self.ui.inventory_feedback = ""
        elif action == "quit":
            self.running = False
        elif action == "title_screen":
            self.return_to_title()
        elif action == "start":
            self.start_level("forest", story=True)
        elif action == "select_level":
            self.level_selector = True
            self.menu_selection = tuple(LEVELS).index(self.ui.level_choice)
        elif action == "main_menu":
            self.level_selector = False
            self.menu_selection = next(index for index, (_, item) in enumerate(self.ui.MAIN_ACTIONS)
                                       if item == "select_level")
        elif action == "start_level":
            self.start_level(self.ui.level_choice)
        elif action and action.startswith("choose."):
            self.ui.level_choice = action.split(".", 1)[1]
            self.menu_selection = len(LEVELS)
        elif action == "restart":
            self.restart()
        elif action == "resume":
            self.paused = False
            self.help_open = False
            self.inventory_open = False
        elif action == "help":
            self.help_open = True
            self.inventory_open = False
        elif action == "back":
            self.help_open = False
            self.inventory_open = False
        elif action == "fullscreen":
            self.toggle_fullscreen()
        elif action == "toggle_shake":
            self.combat.shake_enabled = not self.combat.shake_enabled
        elif action == "skip_outro":
            self.continue_level()
            self.paused = False
        if action:
            self.pending.clear()
            self.player.jump_buffer = self.player.sword_buffer = 0.0
            self.held_keys.difference_update({pygame.K_w, pygame.K_SPACE, pygame.K_j,
                                             pygame.K_k, pygame.K_LSHIFT, pygame.K_RSHIFT})
            self.sync_menu()

    def handle_events(self, events):
        key_actions = {pygame.K_RETURN: "skip_intro", pygame.K_w: "jump", pygame.K_SPACE: "jump", pygame.K_j: "sword",
                       pygame.K_LSHIFT: "dash", pygame.K_RSHIFT: "dash", pygame.K_l: "use_pill"}
        transitioned = False
        for event in events:
            if transitioned:
                # Descartar acciones del cierre, conservando las liberaciones físicas.
                if event.type == pygame.KEYUP:
                    self.held_keys.discard(event.key)
                    self.suppressed_keys.discard(event.key)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.mouse_down = False
                elif event.type == pygame.QUIT:
                    self.running = False
                continue
            previous_level = self.level
            previous_menu = self.menu
            previous_selector = self.level_selector
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.mouse_down = False
                self.held_keys.clear()
                self.suppressed_keys.clear()
                self.pending.clear()
                self.player.jump_buffer = self.player.sword_buffer = 0.0
                self.paused = True
                if self.story_active:
                    self.opening.pause(True)
                self.sync_menu()
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                size = (max(640, event.w), max(360, event.h))
                self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
                self.windowed_size = size
                self.update_viewport()
            elif event.type == pygame.KEYDOWN:
                if event.key in self.suppressed_keys:
                    continue
                fresh = event.key not in self.held_keys
                self.held_keys.add(event.key)
                if not fresh:
                    continue
                if self.art_review:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                    else:
                        self.art_review.key(event.key)
                elif self.story_active:
                    if event.key == pygame.K_SPACE:
                        self.finish_story()
                        transitioned = True
                    elif event.key == pygame.K_ESCAPE:
                        self.paused = not self.paused
                        self.opening.pause(self.paused)
                    elif event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                elif self.menu:
                    self.sync_menu()
                    if event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                    elif event.key == pygame.K_ESCAPE:
                        if self.level_selector:
                            self.perform_ui("main_menu")
                        else:
                            self.running = False
                    else:
                        key = {pygame.K_w: pygame.K_UP, pygame.K_s: pygame.K_DOWN,
                               pygame.K_SPACE: pygame.K_RETURN}.get(event.key, event.key)
                        action = self.ui.navigate(key)
                        self.menu_selection = self.ui.selected
                        self.perform_ui(action)
                elif event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif event.key in (pygame.K_h, pygame.K_F3):
                    self.perform_ui("back" if self.help_open else "help")
                elif event.key == pygame.K_i and self.player.health > 0:
                    self.perform_ui("back" if self.inventory_open else "inventory")
                elif event.key == pygame.K_ESCAPE:
                    if self.help_open or self.inventory_open:
                        self.perform_ui("back")
                    elif self.paused:
                        self.perform_ui("resume")
                    else:
                        self.paused = True
                    self.pending.clear()
                    self.player.jump_buffer = self.player.sword_buffer = 0.0
                    self.sync_menu()
                elif event.key == pygame.K_r:
                    self.restart()
                elif self.inventory_open or self.help_open or self.paused or self.player.health <= 0 or (self.level.finished and not self.level.outro_skipped):
                    self.sync_menu()
                    self.perform_ui(self.ui.navigate(event.key))
                elif getattr(self.level, "cinematic", False):
                    if event.key == pygame.K_SPACE:
                        self.level.skip_cinematic()
                        self.clear_level_input()
                        transitioned = True
                elif (event.key == pygame.K_e
                      and getattr(self.level, "supports_interact", False)):
                    self.level.interact(self.player)
                    self.pending.clear()
                    if self.level.cinematic:
                        self.clear_level_input()
                        transitioned = True
                elif not self.paused and self.player.health > 0 and not self.level.finished:
                    if event.key in key_actions:
                        # W y Espacio son una sola acción, incluso al mantener ambos.
                        other_jump = pygame.K_SPACE if event.key == pygame.K_w else pygame.K_w
                        if key_actions[event.key] != "jump" or other_jump not in self.held_keys:
                            self.pending.add(key_actions[event.key])
            elif event.type == pygame.KEYUP:
                was_held = event.key in self.held_keys
                self.held_keys.discard(event.key)
                self.suppressed_keys.discard(event.key)
                if (event.key == pygame.K_j and was_held and not self.menu
                        and not (self.story_active or self.paused or self.help_open or self.inventory_open)):
                    self.pending.add("sword_release")
            elif event.type == pygame.MOUSEMOTION and not self.story_active:
                if self.menu:
                    self.sync_menu()
                self.ui.hover((event.pos[0] - self.offset[0], event.pos[1] - self.offset[1]))
                if self.menu:
                    self.menu_selection = self.ui.selected
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not self.story_active:
                if self.mouse_down:
                    continue
                self.mouse_down = True
                x = event.pos[0] - self.offset[0]
                y = event.pos[1] - self.offset[1]
                self.sync_menu()
                self.perform_ui(self.ui.click((x, y)))
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.mouse_down = False
            if (self.level is not previous_level or self.menu != previous_menu
                    or self.level_selector != previous_selector):
                transitioned = True

    def step(self, dt=cfg.FIXED_DT):
        if self.art_review:
            self.pending.clear()
            self.art_review.update(dt, self.held_keys)
            return
        if self.story_active:
            self.pending.clear()
            if not self.paused and self.opening.advance(dt):
                self.finish_story()
            return
        if self.game_reveal > 0:
            self.game_reveal = max(0.0, self.game_reveal - dt)
            self.pending.clear()
            return
        if self.menu:
            self.menu_time += dt
            self.pending.clear()
            return
        if self.paused or self.help_open or self.inventory_open:
            self.pending.clear()
            return
        if self.combat.hitstop > 0:
            self.combat.hitstop = max(0, self.combat.hitstop - dt)
            # Conserva las pulsaciones recibidas durante la pausa de impacto.
            return
        if self.level.finished:
            self.pending.clear()
            self.level.time += dt
            self.level.restoration_age += dt
            self.combat.update_feedback(dt)
            return
        if getattr(self.level, "cinematic", False):
            self.pending.clear()
            self.level.update(dt, self.player, self.combat)
            if not self.level.cinematic:
                self.clear_level_input()
            self.combat.update_feedback(dt)
            return
        held = {"left": pygame.K_a in self.held_keys, "right": pygame.K_d in self.held_keys,
                "jump": bool({pygame.K_w, pygame.K_SPACE} & self.held_keys),
                "chi": pygame.K_k in self.held_keys,
                "sword": pygame.K_j in self.held_keys}
        pressed = self.pending.copy()
        self.pending.clear()
        if "skip_intro" in pressed:
            self.level.skip_intro()
        if ("use_pill" in pressed and 0 < self.player.health < self.player.max_health
                and self.progression.consume_pill()):
            self.player.health = min(self.player.max_health, self.player.health + PILL_HEAL)
            self.combat.burst(self.player.rect.center, "restore", 14)
            self.assets.play("restore")
        self.player.update(dt, held, pressed, self.level, self.combat)
        self.level.update(dt, self.player, self.combat)
        if getattr(self.level, "cinematic", False):
            self.clear_level_input()
        else:
            self.combat.update(dt, self.level, self.player)

    def draw_story(self):
        self.update_viewport()
        self.window.fill((0, 0, 0))
        self.opening.draw(self.window.subsurface(self.viewport), self.paused)
        pygame.display.flip()

    def draw(self):
        if self.art_review:
            self.art_review.draw(self.canvas)
            self.update_viewport()
            self.window.fill((10, 17, 23))
            pygame.transform.scale(self.canvas, self.viewport.size,
                                   self.window.subsurface(self.viewport))
            pygame.display.flip()
            return
        if self.story_active:
            self.draw_story()
            return
        if self.menu:
            self.update_viewport()
            self.window.fill((10, 17, 23))
            self.sync_menu()
            area = self.window.subsurface(self.viewport)
            if self.level_selector:
                self.ui.draw_level_selector(area)
            else:
                self.ui.draw_main_menu(area, self.menu_selection, self.menu_time)
            pygame.display.flip()
            return
        self.level.camera.offset = self.combat.shake_offset
        self.level.draw_background(self.canvas)
        self.level.draw_world(self.canvas)
        self.combat.draw_trails(self.canvas, self.level.camera)
        self.player.draw(self.canvas, self.level.camera)
        self.combat.draw(self.canvas, self.level.camera,
                         fortress_art=self.level.definition.id == "fortress")
        self.level.draw_foreground(self.canvas)
        self.level.camera.offset = (0, 0)
        self.update_viewport()
        self.window.fill((10, 17, 23))
        area = self.window.subsurface(self.viewport)
        pygame.transform.scale(self.canvas, self.viewport.size, area)
        self.ui.draw(area, self.player, self.level, self.paused, help_open=self.help_open,
                     fullscreen=self.fullscreen, inventory_open=self.inventory_open,
                     shake_enabled=self.combat.shake_enabled)
        if self.game_reveal > 0:
            black = pygame.Surface(area.get_size())
            black.fill((0, 0, 0))
            black.set_alpha(round(255 * self.game_reveal / self.GAME_REVEAL_DURATION))
            area.blit(black, (0, 0))
        pygame.display.flip()

    def run(self, max_frames=None, screenshot=None):
        accumulator = 0.0
        frames = 0
        while self.running:
            elapsed = self.clock.tick(cfg.TARGET_FPS) / 1000
            playing_story = self.story_active and not self.paused
            self.handle_events(pygame.event.get())
            if not self.running:
                break
            if self.story_active:
                # Match the music clock even if an occasional film frame takes longer to render.
                self.step(elapsed if playing_story else 0.0)
                accumulator = 0.0
            else:
                accumulator += min(.10, elapsed)
                while accumulator >= cfg.FIXED_DT:
                    self.step()
                    accumulator -= cfg.FIXED_DT
            self.draw()
            frames += 1
            if max_frames and frames >= max_frames:
                break
        if screenshot:
            path = Path(screenshot).resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(self.window, str(path))


def run_game(*, fullscreen=False, headless=False, art_review=None, level=None, frames=None, screenshot=None):
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    try:
        game = Game(fullscreen=fullscreen, headless=headless, art_review=art_review,
                    level=level or "forest", menu=False if level else None)
        game.run(max_frames=frames, screenshot=screenshot)
    finally:
        pygame.quit()


def main():
    if getattr(sys, "frozen", False):
        run_game()
        return

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fullscreen", action="store_true", help="Escala entera y bandas centradas.")
    parser.add_argument("--headless", action="store_true", help="SDL dummy para comprobaciones sin ventana.")
    parser.add_argument("--frames", type=int, help="Finalizar tras N frames (smoke test).")
    parser.add_argument("--screenshot", help="Guardar el último frame compuesto (mundo y UI) como PNG.")
    parser.add_argument("--list-assets", action="store_true", help="Mostrar rutas y tamaños del catálogo.")
    parser.add_argument("--level", choices=tuple(LEVELS), help="Comenzar directamente en el nivel.")
    parser.add_argument("--art-review", choices=("forest", "temple", "fortress"),
                        help="Escena de desarrollo: capas, atlas y partículas; sin nivel jugable.")
    args = parser.parse_args()
    if args.list_assets:
        for key, spec in CATALOG.items():
            print(f"{key:25} {spec.sheet_size[0]:4}x{spec.sheet_size[1]:<4} {spec.path}")
        return
    run_game(fullscreen=args.fullscreen, headless=args.headless, art_review=args.art_review,
             level=args.level, frames=args.frames, screenshot=args.screenshot)


if __name__ == "__main__":
    main()
