"""Ejecutar: python main.py. F1 muestra colisiones y áreas de ataque."""
import argparse
import logging
import os
from pathlib import Path

import pygame

import settings as cfg
from assets_loader import AssetLoader, CATALOG
from combat import Combat
from levels import Level
from player import Player
from ui import UI


class Game:
    def __init__(self, *, fullscreen=False, headless=False, menu=None):
        if headless:
            os.environ["SDL_VIDEODRIVER"] = "dummy"
            os.environ["SDL_AUDIODRIVER"] = "dummy"
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption("El Paso de los Cuatro Sellos · El sello del bosque")
        self.fullscreen = fullscreen
        desktop = pygame.display.get_desktop_sizes()[0]
        if fullscreen:
            self.window = pygame.display.set_mode(desktop, pygame.FULLSCREEN)
        else:
            factor = min(2, max(1, min(desktop[0] // 640, (desktop[1] - 64) // 360)))
            self.window = pygame.display.set_mode((640 * factor, 360 * factor), pygame.RESIZABLE)
        self.canvas = pygame.Surface(cfg.INTERNAL_SIZE).convert()
        self.assets = AssetLoader()
        self.player = Player(self.assets)
        self.level = Level(self.assets)
        self.combat = Combat(self.assets)
        self.ui = UI(self.assets)
        self.running = True
        self.menu = not headless if menu is None else menu
        self.menu_selection = 0
        self.menu_time = 0.0
        self.paused = False
        self.debug = False
        self.held_keys = set()
        self.pending = set()
        self.clock = pygame.time.Clock()
        self.scale = 1
        self.offset = (0, 0)
        self.assets.music("forest")

    def restart(self):
        self.level.restart(self.player, self.combat)
        self.paused = False
        self.pending.clear()
        self.held_keys.clear()

    def perform_ui(self, action):
        if action == "quit":
            self.running = False
        elif action == "start":
            self.menu = False
            self.menu_selection = 0
            self.pending.clear()
            self.held_keys.clear()
        elif action == "restart":
            self.restart()
        elif action == "resume":
            self.paused = False

    def handle_events(self, events):
        key_actions = {pygame.K_w: "jump", pygame.K_SPACE: "jump", pygame.K_j: "sword",
                       pygame.K_LSHIFT: "dash", pygame.K_RSHIFT: "dash"}
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.held_keys.clear()
                self.pending.clear()
                self.paused = True
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                size = (max(640, event.w), max(360, event.h))
                self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
            elif event.type == pygame.KEYDOWN:
                fresh = event.key not in self.held_keys
                self.held_keys.add(event.key)
                if not fresh:
                    continue
                if self.menu:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_selection = (self.menu_selection - 1) % 2
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_selection = (self.menu_selection + 1) % 2
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.perform_ui("start" if self.menu_selection == 0 else "quit")
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                elif event.key == pygame.K_F1:
                    self.debug = not self.debug
                elif event.key == pygame.K_F2:
                    self.combat.shake_enabled = not self.combat.shake_enabled
                elif event.key == pygame.K_ESCAPE:
                    self.paused = not self.paused
                    self.pending.clear()
                elif event.key == pygame.K_r:
                    self.restart()
                elif not self.paused and self.player.health > 0 and not self.level.finished:
                    if event.key in key_actions:
                        # W y Espacio son una sola acción, incluso al mantener ambos.
                        other_jump = pygame.K_SPACE if event.key == pygame.K_w else pygame.K_w
                        if key_actions[event.key] != "jump" or other_jump not in self.held_keys:
                            self.pending.add(key_actions[event.key])
            elif event.type == pygame.KEYUP:
                self.held_keys.discard(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                x = (event.pos[0] - self.offset[0]) // self.scale
                y = (event.pos[1] - self.offset[1]) // self.scale
                self.perform_ui(self.ui.click((x, y)))

    def step(self, dt=cfg.FIXED_DT):
        if self.menu:
            self.menu_time += dt
            self.level.time += dt
            self.pending.clear()
            return
        if self.paused:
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
        held = {"left": pygame.K_a in self.held_keys, "right": pygame.K_d in self.held_keys,
                "jump": bool({pygame.K_w, pygame.K_SPACE} & self.held_keys),
                "chi": pygame.K_k in self.held_keys}
        pressed = self.pending.copy()
        self.pending.clear()
        self.player.update(dt, held, pressed, self.level, self.combat)
        self.level.update(dt, self.player, self.combat)
        self.combat.update(dt, self.level, self.player)

    def draw(self):
        self.level.camera.offset = self.combat.shake_offset
        self.level.draw_background(self.canvas)
        self.level.draw_world(self.canvas, self.debug)
        self.combat.draw_trails(self.canvas, self.level.camera)
        self.player.draw(self.canvas, self.level.camera, self.debug)
        self.combat.draw(self.canvas, self.level.camera, self.debug)
        self.level.draw_foreground(self.canvas)
        self.level.camera.offset = (0, 0)
        if self.menu:
            self.ui.draw_main_menu(self.canvas, self.menu_selection, self.menu_time)
        else:
            self.ui.draw(self.canvas, self.player, self.level, self.paused, self.debug,
                         self.clock.get_fps(), self.combat.shake_enabled)
        w, h = self.window.get_size()
        self.scale = max(1, min(w // 640, h // 360))
        size = (640 * self.scale, 360 * self.scale)
        self.offset = ((w - size[0]) // 2, (h - size[1]) // 2)
        self.window.fill((10, 17, 23))
        pygame.transform.scale(self.canvas, size, self.window.subsurface((*self.offset, *size)))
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
            pygame.image.save(self.canvas, str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fullscreen", action="store_true", help="Escala entera y bandas centradas.")
    parser.add_argument("--headless", action="store_true", help="SDL dummy para comprobaciones sin ventana.")
    parser.add_argument("--frames", type=int, help="Finalizar tras N frames (smoke test).")
    parser.add_argument("--screenshot", help="Guardar el último frame interno como PNG.")
    parser.add_argument("--list-assets", action="store_true", help="Mostrar rutas y tamaños del catálogo.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    if args.list_assets:
        for key, spec in CATALOG.items():
            print(f"{key:25} {spec.sheet_size[0]:4}x{spec.sheet_size[1]:<4} {spec.path}")
        return
    try:
        game = Game(fullscreen=args.fullscreen, headless=args.headless)
        game.run(max_frames=args.frames, screenshot=args.screenshot)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
