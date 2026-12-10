"""Ejecutar: python main.py. F1 muestra colisiones y áreas de ataque."""
import argparse
import logging
import os
from pathlib import Path

import pygame

import settings as cfg
from assets_loader import AssetLoader, CATALOG
from combat import Combat
from fortress_level import FortressLevel
from levels import Level
from level_data import LEVELS
from market_level import MarketLevel
from player import Player
from ui import UI
from progression import Progression


class Game:
    STORY_SCENES = (
        "Escena1.jpeg",
        "Escena2.jpeg",
        "Escena3.jpeg",
        "Escena4.jpeg",
        "Escena5.jpeg",
        "Escena6.jpeg",
        "Escena7.jpeg",
    )
    STORY_LABELS = (
        "UN DÍA TRANQUILO",
        "LA EMBOSCADA",
        "SIN PODER AYUDAR",
        "LIAN ES RAPTADA",
        "EL JURAMENTO",
        "UNA PROMESA ROTA",
        "LA BÚSQUEDA COMIENZA",
    )
    STORY_SCENE_DURATION = 4.2
    STORY_FADE_DURATION = .45
    GAME_REVEAL_DURATION = .35

    def __init__(self, *, fullscreen=False, headless=False, menu=None, art_review=None, level="forest"):
        if headless:
            os.environ["SDL_VIDEODRIVER"] = "dummy"
            os.environ["SDL_AUDIODRIVER"] = "dummy"
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        definition = LEVELS[level]
        pygame.display.set_caption("Yun: Los Cuatro Talismanes · " + definition.title)
        self.fullscreen = fullscreen
        desktop = pygame.display.get_desktop_sizes()[0]
        factor = max(1, min(desktop[0] // cfg.INTERNAL_WIDTH,
                            (desktop[1] - 64) // cfg.INTERNAL_HEIGHT))
        self.windowed_size = (cfg.INTERNAL_WIDTH * factor, cfg.INTERNAL_HEIGHT * factor)
        if fullscreen:
            self.window = pygame.display.set_mode(desktop, pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self.canvas = pygame.Surface(cfg.INTERNAL_SIZE).convert()
        self.assets = AssetLoader()
        self.progression = Progression()
        self.player = Player(self.assets, progression=self.progression)
        if level == "market":
            self.level = MarketLevel(self.assets, self.progression)
        elif level == "fortress":
            self.level = FortressLevel(self.assets, self.progression)
        else:
            self.level = Level(self.assets, self.progression)
        self.player.teleport(definition.spawn)
        self.combat = Combat(self.assets)
        self.ui = UI(self.assets)
        if art_review:
            from art_review import ArtReview
            self.art_review = ArtReview(self.assets, art_review)
        else:
            self.art_review = None
        self.running = True
        self.menu = not headless if menu is None else menu
        self.menu_selection = 0
        self.menu_time = 0.0
        self.story_scenes = ()
        self.story_active = False
        self.story_index = 0
        self.story_time = 0.0
        self.game_reveal = 0.0
        self.story_font_size = None
        self.paused = False
        self.help_open = False
        self.inventory_open = False
        self.mouse_down = False
        self.debug = False
        self.held_keys = set()
        self.suppressed_keys = set()
        self.pending = set()
        self.clock = pygame.time.Clock()
        self.scale = 1
        self.offset = (0, 0)
        self.update_viewport()
        self.assets.music(level)

    def continue_level(self):
        """La confirmación de victoria es la única transición de campaña."""
        if not self.level.finished or self.player.health <= 0:
            return
        following = self.level.definition.next_level
        if following is None:
            self.level.skip_intro()
            return
        max_health = self.player.max_health
        self.suppressed_keys.update(self.held_keys)
        self.player = Player(self.assets, LEVELS[following].spawn, self.progression)
        self.player.max_health = self.player.health = max_health
        if following == "market":
            self.level = MarketLevel(self.assets, self.progression, max_health=max_health)
        elif following == "fortress":
            self.level = FortressLevel(self.assets, self.progression, max_health=max_health)
        else:
            self.level = Level(self.assets, self.progression, LEVELS[following],
                               max_health=max_health)
        self.combat.reset()
        self.combat.feedback_age = 0.0
        self.pending.clear()
        self.held_keys.clear()
        self.paused = self.help_open = self.inventory_open = False
        self.ui.inventory_feedback = ""
        self.ui.menu, self.ui.buttons, self.ui.actions = None, [], []
        self.assets.music(following)
        pygame.display.set_caption("Yun: Los Cuatro Talismanes · " + self.level.definition.title)
        self.sync_menu()

    def restart(self):
        self.level.restart(self.player, self.combat)
        self.paused = False
        self.help_open = False
        self.inventory_open = False
        self.pending.clear()
        self.held_keys.clear()
        self.sync_menu()

    def update_viewport(self):
        """Escala entera del mundo; la UI usa píxeles nativos dentro del viewport."""
        w, h = self.window.get_size()
        self.scale = max(1, min(w // cfg.INTERNAL_WIDTH, h // cfg.INTERNAL_HEIGHT))
        size = (cfg.INTERNAL_WIDTH * self.scale, cfg.INTERNAL_HEIGHT * self.scale)
        self.offset = ((w - size[0]) // 2, (h - size[1]) // 2)
        self.viewport = pygame.Rect(*self.offset, *size)
        self.ui.configure(size)

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            # SDL puede aplicar primero el tamaño de salida de fullscreen (dummy
            # incluido). Reafirmar el tamaño guardado tras abandonar ese modo.
            if self.window.get_size() != self.windowed_size:
                self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        else:
            self.windowed_size = self.window.get_size()
            self.window = pygame.display.set_mode(pygame.display.get_desktop_sizes()[0], pygame.FULLSCREEN)
        self.fullscreen = not self.fullscreen
        self.update_viewport()
        self.sync_menu()

    def sync_menu(self):
        if self.menu:
            self.ui.menu = "main"
            self.ui.selected = self.menu_selection
            return
        if self.paused or self.help_open or self.inventory_open:
            self.player.cancel_charge()
        self.ui.set_menu(self.player, self.level, self.paused, self.help_open, self.fullscreen, self.inventory_open)

    def start_story(self):
        if not self.story_scenes:
            folder = Path(__file__).resolve().parent / "animacion"
            self.story_scenes = tuple(
                pygame.image.load(str(folder / filename)).convert()
                for filename in self.STORY_SCENES
            )
        self.story_active = True
        self.story_index = 0
        self.story_time = 0.0
        self.game_reveal = 0.0
        self.level.time = 0.0

    def finish_story(self):
        if not self.story_active:
            return
        self.story_active = False
        self.story_time = 0.0
        self.game_reveal = self.GAME_REVEAL_DURATION
        self.paused = False
        self.pending.clear()
        self.held_keys.clear()
        self.player.jump_buffer = self.player.sword_buffer = 0.0

    def perform_ui(self, action):
        if action and action.startswith("craft."):
            recipe = action.split(".")[1]
            before = self.progression.effect(recipe)
            if self.progression.craft(recipe):
                from progression_balance import RECIPES, ROMAN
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
        elif action == "start":
            self.menu = False
            self.paused = False
            self.menu_selection = 0
            self.pending.clear()
            self.held_keys.clear()
            self.start_story()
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
                       pygame.K_LSHIFT: "dash", pygame.K_RSHIFT: "dash"}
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
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.mouse_down = False
                self.held_keys.clear()
                self.suppressed_keys.clear()
                self.pending.clear()
                self.player.jump_buffer = self.player.sword_buffer = 0.0
                self.paused = True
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
                    elif event.key == pygame.K_ESCAPE and self.paused:
                        self.paused = False
                    elif event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                elif getattr(self.level, "cinematic", False):
                    if event.key == pygame.K_SPACE:
                        self.level.skip_cinematic()
                        self.held_keys.clear()
                        transitioned = True
                    elif event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                elif self.menu:
                    if event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_selection = (self.menu_selection - 1) % 2
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_selection = (self.menu_selection + 1) % 2
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.perform_ui("start" if self.menu_selection == 0 else "quit")
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                    self.ui.selected = self.menu_selection
                elif event.key == pygame.K_F1:
                    self.debug = not self.debug
                elif event.key == pygame.K_F2:
                    self.combat.shake_enabled = not self.combat.shake_enabled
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
                elif (event.key == pygame.K_e
                      and getattr(self.level, "supports_interact", False)):
                    self.level.interact(self.player)
                    self.pending.clear()
                    if self.level.cinematic:
                        self.held_keys.clear()
                        transitioned = True
                elif self.inventory_open or self.help_open or self.paused or self.player.health <= 0 or (self.level.finished and not self.level.outro_skipped):
                    self.sync_menu()
                    self.perform_ui(self.ui.navigate(event.key))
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
            elif event.type == pygame.MOUSEMOTION:
                self.ui.hover((event.pos[0] - self.offset[0], event.pos[1] - self.offset[1]))
                if self.menu:
                    self.menu_selection = self.ui.selected
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.mouse_down:
                    continue
                self.mouse_down = True
                x = event.pos[0] - self.offset[0]
                y = event.pos[1] - self.offset[1]
                self.sync_menu()
                self.perform_ui(self.ui.click((x, y)))
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.mouse_down = False
            if self.level is not previous_level:
                transitioned = True

    def step(self, dt=cfg.FIXED_DT):
        if self.art_review:
            self.pending.clear()
            self.art_review.update(dt, self.held_keys)
            return
        if self.story_active:
            self.pending.clear()
            if not self.paused:
                self.story_time += dt
                if self.story_time >= self.STORY_SCENE_DURATION:
                    self.story_time -= self.STORY_SCENE_DURATION
                    self.story_index += 1
                    if self.story_index >= len(self.story_scenes):
                        self.finish_story()
            return
        if self.game_reveal > 0:
            self.game_reveal = max(0.0, self.game_reveal - dt)
            self.pending.clear()
            return
        if self.menu:
            self.menu_time += dt
            self.level.time += dt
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
        self.player.update(dt, held, pressed, self.level, self.combat)
        self.level.update(dt, self.player, self.combat)
        self.combat.update(dt, self.level, self.player)

    def draw_story(self):
        self.update_viewport()
        self.window.fill((0, 0, 0))
        area = self.window.subsurface(self.viewport)
        scene = self.story_scenes[self.story_index]
        width, height = area.get_size()
        progress = min(1.0, self.story_time / self.STORY_SCENE_DURATION)
        eased = progress * progress * (3 - 2 * progress)
        zoom = 1.015 + .065 * eased
        cover = max(width / scene.get_width(), height / scene.get_height()) * zoom
        scaled_size = (round(scene.get_width() * cover), round(scene.get_height() * cover))
        frame = pygame.transform.smoothscale(scene, scaled_size)
        horizontal_room = max(0, frame.get_width() - width)
        vertical_room = max(0, frame.get_height() - height)
        pan = eased if self.story_index % 2 == 0 else 1 - eased
        offset_x = round(horizontal_room * pan)
        offset_y = round(vertical_room * (.35 + .3 * eased))
        area.blit(frame, (-offset_x, -offset_y))

        bar_height = max(26, round(height * .075))
        pygame.draw.rect(area, (5, 6, 8), (0, 0, width, bar_height))
        pygame.draw.rect(area, (5, 6, 8), (0, height - bar_height, width, bar_height))
        if self.story_font_size != width:
            self.story_title_font = pygame.font.SysFont("georgia", max(11, round(width * .012)), bold=True)
            self.story_hint_font = pygame.font.SysFont("arial", max(10, round(width * .011)))
            self.story_font_size = width
        gold = (231, 197, 138)
        title = self.story_title_font.render(
            self.STORY_LABELS[self.story_index], True, gold)
        title.set_alpha(235)
        area.blit(title, (round(width * .035), (bar_height - title.get_height()) // 2))
        hint = self.story_hint_font.render("ESPACIO  ·  OMITIR", True, (225, 222, 214))
        hint.set_alpha(210)
        area.blit(hint, (width - hint.get_width() - round(width * .035),
                         height - (bar_height + hint.get_height()) // 2))

        total_progress = (self.story_index + progress) / len(self.story_scenes)
        pygame.draw.line(area, (70, 61, 50), (0, height - 2), (width, height - 2), 2)
        pygame.draw.line(area, gold, (0, height - 2),
                         (round(width * total_progress), height - 2), 2)
        fade = max(
            1 - min(1, self.story_time / self.STORY_FADE_DURATION),
            min(1, max(0, (self.story_time - (self.STORY_SCENE_DURATION - self.STORY_FADE_DURATION))
                       / self.STORY_FADE_DURATION)),
        )
        if fade:
            black = pygame.Surface(area.get_size())
            black.fill((0, 0, 0))
            black.set_alpha(round(255 * fade))
            area.blit(black, (0, 0))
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
        self.level.camera.offset = self.combat.shake_offset
        self.level.draw_background(self.canvas)
        self.level.draw_world(self.canvas, self.debug)
        self.combat.draw_trails(self.canvas, self.level.camera)
        self.player.draw(self.canvas, self.level.camera, self.debug)
        self.combat.draw(self.canvas, self.level.camera, self.debug)
        self.level.draw_foreground(self.canvas)
        self.level.camera.offset = (0, 0)
        self.update_viewport()
        self.window.fill((10, 17, 23))
        area = self.window.subsurface(self.viewport)
        pygame.transform.scale(self.canvas, self.viewport.size, area)
        if self.menu:
            self.ui.draw_main_menu(area, self.menu_selection, self.menu_time)
        else:
            self.ui.draw(area, self.player, self.level, self.paused, self.debug,
                         self.clock.get_fps(), self.combat.shake_enabled, self.help_open, self.fullscreen, self.inventory_open)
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
            elapsed = min(.10, self.clock.tick(cfg.TARGET_FPS) / 1000)
            self.handle_events(pygame.event.get())
            accumulator += elapsed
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fullscreen", action="store_true", help="Escala entera y bandas centradas.")
    parser.add_argument("--headless", action="store_true", help="SDL dummy para comprobaciones sin ventana.")
    parser.add_argument("--frames", type=int, help="Finalizar tras N frames (smoke test).")
    parser.add_argument("--screenshot", help="Guardar el último frame compuesto (mundo y UI) como PNG.")
    parser.add_argument("--list-assets", action="store_true", help="Mostrar rutas y tamaños del catálogo.")
    parser.add_argument("--level", choices=tuple(LEVELS), default="forest", help="Acceso de desarrollo por nivel.")
    parser.add_argument("--art-review", choices=("forest", "temple", "fortress"),
                        help="Escena de desarrollo: capas, atlas y partículas; sin nivel jugable.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    if args.list_assets:
        for key, spec in CATALOG.items():
            print(f"{key:25} {spec.sheet_size[0]:4}x{spec.sheet_size[1]:<4} {spec.path}")
        return
    try:
        game = Game(fullscreen=args.fullscreen, headless=args.headless, art_review=args.art_review, level=args.level)
        game.run(max_frames=args.frames, screenshot=args.screenshot)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
