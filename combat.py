"""Ataques, proyectiles y efectos: independientes de las imágenes y del mapa."""
from dataclasses import dataclass
import math

import pygame

import settings as cfg


@dataclass
class Projectile:
    position: pygame.Vector2
    velocity: pygame.Vector2
    team: str
    damage: int
    kind: str = "chi"
    lifetime: float = cfg.CHI_LIFETIME
    age: float = 0.0

    @property
    def rect(self):
        size = (10, 6) if self.kind == "chi" else (12, 4)
        box = pygame.Rect(0, 0, *size)
        box.center = (round(self.position.x), round(self.position.y))
        return box


@dataclass
class Spark:
    position: tuple
    age: float = 0.0


class Combat:
    def __init__(self, assets):
        self.assets = assets
        self.projectiles: list[Projectile] = []
        self.sparks: list[Spark] = []

    def spawn_chi(self, player):
        # Cuerpo físico [20x34], origen de emisión independiente del PNG.
        origin = (player.rect.centerx + player.facing * 14, player.rect.bottom - 23)
        self.projectiles.append(Projectile(pygame.Vector2(origin),
            pygame.Vector2(cfg.CHI_SPEED * player.facing, 0), "player", cfg.CHI_DAMAGE))
        self.assets.play("chi")

    def spawn_arrow(self, enemy):
        origin = (enemy.rect.centerx + enemy.facing * 15, enemy.rect.bottom - 23)
        self.projectiles.append(Projectile(pygame.Vector2(origin),
            pygame.Vector2(260 * enemy.facing, 0), "enemy", 1, "arrow", 3.0))

    def hit_effect(self, position):
        self.sparks.append(Spark(tuple(position)))
        self.assets.play("hit")

    def update(self, dt, world, player):
        attack = player.attack_rect
        targets = world.damageable_targets()
        if attack is not None:
            for target in targets:
                if target.alive and id(target) not in player.attack_hits and attack.colliderect(target.rect):
                    player.attack_hits.add(id(target))
                    if target.receive_hit(cfg.SWORD_DAMAGE[player.combo], player.rect.centerx):
                        if getattr(target, "is_enemy", False):
                            player.chi = min(cfg.CHI_MAX, player.chi + cfg.SWORD_CHI_GAIN)
                        self.hit_effect(target.rect.center)

        for projectile in self.projectiles[:]:
            projectile.age += dt
            projectile.lifetime -= dt
            removed = projectile.lifetime <= 0
            displacement = projectile.velocity * dt
            steps = max(1, math.ceil(max(abs(displacement.x), abs(displacement.y)) / 4))
            for _ in range(steps):
                if removed:
                    break
                projectile.position += displacement / steps
                box = projectile.rect
                if projectile.team == "enemy":
                    if attack is not None and attack.colliderect(box):
                        self.hit_effect(box.center)
                        removed = True
                    elif box.colliderect(player.rect) and player.health > 0:
                        player.receive_hit(projectile.damage, projectile.position.x)
                        self.hit_effect(box.center)
                        removed = True
                else:
                    for target in targets:
                        if target.alive and box.colliderect(target.rect):
                            if target.receive_hit(projectile.damage, projectile.position.x):
                                self.hit_effect(box.center)
                            removed = True
                            break
                if not removed and any(box.colliderect(solid) for solid in world.projectile_solids()):
                    self.hit_effect(box.center)
                    removed = True
            if removed:
                self.projectiles.remove(projectile)
        for spark in self.sparks[:]:
            spark.age += dt
            if spark.age >= .20:
                self.sparks.remove(spark)

    def draw(self, surface, camera, debug=False):
        for projectile in self.projectiles:
            key = "projectile.chi" if projectile.kind == "chi" else "projectile.arrow"
            frame = self.assets.image(key, int(projectile.age * 20), facing=1 if projectile.velocity.x > 0 else -1)
            point = camera.point(projectile.position)
            surface.blit(frame, frame.get_rect(center=point))
            if debug:
                pygame.draw.rect(surface, (255, 168, 71), camera.rect(projectile.rect), 1)
        for spark in self.sparks:
            image = self.assets.image("fx.hit", min(3, int(spark.age * 20)))
            surface.blit(image, image.get_rect(center=camera.point(spark.position)))
