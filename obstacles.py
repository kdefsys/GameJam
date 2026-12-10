"""Obstáculos del mercado importados del prototipo remoto."""
import pygame
import settings as cfg


class Cart:
    is_enemy = False

    def __init__(self, assets, feet):
        self.assets = assets
        self.rect = pygame.Rect(feet[0] - 32, feet[1] - 48, 64, 48)
        self.health = 1
        self.break_age = 0.0

    @property
    def alive(self):
        return self.health > 0

    def receive_hit(self, damage, source_x, **kwargs):
        if not self.alive:
            return False
        self.health = 0
        self.assets.play("break")
        return True

    def draw(self, surface, camera, debug=False):
        index = 0 if self.alive else 1
        surface.blit(self.assets.image("prop.cart", index),
                 camera.point((self.rect.left, self.rect.top)))
        if debug and self.alive:
            pygame.draw.rect(surface, (245, 205, 103), camera.rect(self.rect), 1)


class StoneWall:
    is_enemy = False

    def __init__(self, assets, x):
        self.assets = assets
        self.rect = pygame.Rect(x, cfg.GROUND_Y - 128, 64, 128)
        self.health = 2
        self.break_age = 0.0

    @property
    def alive(self):
        return self.health > 0

    def receive_hit(self, damage, source_x, *, charged=False, **kwargs):
        if not self.alive or not charged:
            return False
        self.health = max(0, self.health - damage)
        if not self.alive:
            self.assets.play("break")
        return True

    def draw(self, surface, camera, debug=False):
        index = 0 if self.health == 2 else 1 if self.alive else 2
        surface.blit(self.assets.image("prop.wall", index),
                 camera.point((self.rect.left, self.rect.top)))
        if debug and self.alive:
            pygame.draw.rect(surface, (245, 205, 103), camera.rect(self.rect), 1)
