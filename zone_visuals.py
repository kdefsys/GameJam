"""Capas visuales de zonas; sin geometría ni reglas de juego."""
import pygame


class ZoneVisuals:
    ZONES = ("forest", "market", "temple", "fortress")
    LAYERS = (("sky", 0), ("far", .15), ("mid", .45), ("foreground", 1.15))

    def __init__(self, assets, zone):
        if zone not in self.ZONES:
            raise ValueError(zone)
        self.assets, self.zone = assets, zone

    def draw_layer(self, surface, layer, camera_x, factor):
        image = self.assets.image(f"bg.{self.zone}.{layer}")
        width = image.get_width()
        offset = round(camera_x * factor) % width
        # Una misma cuantización en ambas copias evita huecos al cruzar la unión.
        for x in range(-offset, surface.get_width(), width):
            surface.blit(image, (x, 0))

    def draw_background(self, surface, camera_x, *, panorama=False, candidate=False):
        surface.fill((18, 27, 32))
        if self.zone == "forest" and panorama:
            self.draw_layer(surface, "panorama", camera_x, .30)
            for layer, factor in (("far", .12), ("mid", .55)):
                if self.assets.is_real(f"bg.forest.{layer}"):
                    self.draw_layer(surface, layer, camera_x, factor)
        else:
            for layer, factor in self.LAYERS[:-1]:
                key = "candidate" if self.zone == "forest" and candidate and layer == "sky" else layer
                self.draw_layer(surface, key, camera_x, factor)

    def draw_foreground(self, surface, camera_x, *, panorama=False):
        if self.zone == "market":
            return  # La calle permanece despejada; no requiere capa opcional.
        if not panorama or self.assets.is_real(f"bg.{self.zone}.foreground"):
            self.draw_layer(surface, "foreground", camera_x, 1.15)
