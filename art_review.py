"""Banco visual de desarrollo: no añade niveles ni actores a la partida."""
import math
import random
import pygame
from zone_visuals import ZoneVisuals
from assets_loader import ui_font


class ArtReview:
    def __init__(self, assets, zone):
        self.assets = assets
        self.zone = ZoneVisuals(assets, zone)
        self.camera_x = 0.0
        self.age = 0.0
        self.auto = True
        self.candidate = zone == "forest"
        self.atlas = True
        self.layer = None
        self.font = ui_font(11, root=assets.root)
        self.particles = {}
        self.atlases = {}
        rng = random.Random(48)
        self.motes = [(rng.uniform(0, 680), rng.uniform(0, 380),
                       rng.uniform(9, 14), rng.uniform(14, 21)) for _ in range(42)]

    def key(self, key):
        if key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.zone = ZoneVisuals(self.assets, ZoneVisuals.ZONES[key-pygame.K_1])
        elif key == pygame.K_SPACE:
            self.auto = not self.auto
        elif key == pygame.K_c and self.zone.zone == "forest":
            self.candidate = not self.candidate
        elif key == pygame.K_t:
            self.atlas = not self.atlas
        elif key == pygame.K_l:
            layers = [None, "sky", "far", "mid", "foreground", "particle"]
            self.layer = layers[(layers.index(self.layer)+1) % len(layers)]

    def update(self, dt, held):
        self.age += dt
        direction = int(pygame.K_d in held or pygame.K_RIGHT in held) - int(
            pygame.K_a in held or pygame.K_LEFT in held)
        self.camera_x += dt * (direction * 240 if direction else 70 if self.auto else 0)

    def draw(self, surface):
        forest = self.zone.zone == "forest"
        panorama = forest and not self.candidate
        surface.fill((23, 30, 36))
        if self.layer is None:
            self.zone.draw_background(surface, self.camera_x, panorama=panorama, candidate=self.candidate)
            self.zone.draw_foreground(surface, self.camera_x, panorama=panorama)
        elif self.layer != "particle":
            factor = dict(ZoneVisuals.LAYERS)[self.layer]
            layer = self.layer
            if forest and layer == "sky":
                layer = "candidate" if self.candidate else "panorama"
                factor = 0 if self.candidate else .30
            self.zone.draw_layer(surface, layer, self.camera_x, factor)
        if self.layer in (None, "particle"):
            key = f"bg.{self.zone.zone}.particle"
            if key not in self.particles:
                self.particles[key] = self.assets.image(key)
            image = self.particles[key]
            for i, (start_x, start_y, vx, vy) in enumerate(self.motes):
                x = (start_x-self.camera_x*.7-self.age*vx+math.sin(self.age+i)*9) % 680-20
                y = (start_y+self.age*vy) % 380-10
                surface.blit(image, (round(x), round(y)))
        if self.atlas:
            self.draw_atlas(surface)
        label = self.zone.zone.upper()
        if forest:
            label += " · CIELO CANDIDATO" if self.candidate else " · PANORAMA ORIGINAL"
        self.label(surface, f"REVISIÓN · {label} · x={self.camera_x:.1f}", (8, 5))
        self.label(surface, "1/2/3 Zona · A/D Cámara · Espacio Auto · T Atlas · L Capas · C Cielo · Esc Salir", (8, 21))
        self.label(surface, "Capas: " + (self.layer or "composición") + (" · AUTO" if self.auto else " · MANUAL"), (8, 37))

    def draw_atlas(self, surface):
        key = "tiles." + self.zone.zone
        if key not in self.atlases:
            sheet = pygame.Surface((256, 256))
            for i in range(256):
                sheet.blit(self.assets.image(key, i), (i%16*16, i//16*16))
            self.atlases[key] = sheet
        pygame.draw.rect(surface, (15, 24, 27), (6, 58, 268, 296))
        surface.blit(self.atlases[key], (12, 64))
        self.label(surface, "Atlas 16×16 · celdas 16 px · índices 0–255", (12, 323))
        self.label(surface, "Muestra visual · sin colisiones ni nivel", (12, 338))
        # La onda está entregada, pero no tiene evento jugable en esta demo.
        frame = self.assets.image("projectile.wave", int(self.age*12))
        surface.blit(frame, (292, 316))
        self.label(surface, "Onda · muestra", (282, 341))

    def label(self, surface, text, point):
        glyph = self.font.render(text, False, (241, 228, 192))
        pygame.draw.rect(surface, (15, 24, 27), (*point, glyph.get_width()+2, glyph.get_height()))
        surface.blit(glyph, point)
