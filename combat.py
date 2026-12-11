"""Ataques y feedback independientes del arte, con barrido de proyectiles."""
from dataclasses import dataclass
import math
import random

import pygame

import settings as cfg
from forest_balance import COMMON


@dataclass
class Projectile:
    position: pygame.Vector2
    velocity: pygame.Vector2
    team: str
    damage: int
    kind: str = "chi"
    lifetime: float = cfg.CHI_LIFETIME
    age: float = 0.0
    reflected: bool = False

    @property
    def rect(self):
        size = (10, 6) if self.kind == "chi" else ((28, 18) if self.kind == "wave" else (12, 4))
        box = pygame.Rect(0, 0, *size)
        box.center = (round(self.position.x), round(self.position.y))
        return box


@dataclass
class Spark:
    position: tuple
    age: float = 0.0
    kind: str = "hit"


@dataclass
class RabbitTrail:
    position: tuple
    facing: int
    age: float = 0.0


@dataclass
class Particle:
    position: pygame.Vector2
    velocity: pygame.Vector2
    color: tuple
    life: float
    size: int = 2


class Combat:
    def __init__(self, assets):
        self.assets = assets
        self.projectiles: list[Projectile] = []
        self.sparks: list[Spark] = []
        self.particles: list[Particle] = []
        self.trails = []
        self.hitstop = 0.0
        self.shake_time = 0.0
        self.shake_power = 0
        self.shake_enabled = True
        self.reflections = 0
        self.damage_received = 0
        self.feedback_age = 0.0
        self.rng = random.Random(723)

    def reset(self):
        self.projectiles.clear()
        self.sparks.clear()
        self.particles.clear()
        self.trails.clear()
        self.hitstop = self.shake_time = 0.0
        self.reflections = 0
        self.damage_received = 0

    def freeze(self, duration, shake=0):
        # Máximo, no suma: varios objetivos nunca acumulan una pausa larga.
        self.hitstop = max(self.hitstop, duration)
        if shake:
            self.shake_time = max(self.shake_time, .13)
            self.shake_power = shake

    def spawn_chi(self, player):
        origin = (player.rect.centerx + player.facing * 14, player.rect.bottom - 23)
        self.projectiles.append(Projectile(pygame.Vector2(origin),
            pygame.Vector2(cfg.CHI_SPEED * player.facing, 0), "player", cfg.CHI_DAMAGE))
        self.assets.play("chi")

    def spawn_arrow(self, enemy):
        common = getattr(enemy, "common", COMMON)
        origin = (enemy.rect.centerx + enemy.facing * 15, enemy.rect.bottom - common["aim_height"])
        direction = getattr(enemy, "aim", pygame.Vector2(enemy.facing, 0))
        self.projectiles.append(Projectile(pygame.Vector2(origin),
            direction * common["arrow_speed"], "enemy", common["damage"], "arrow", common["arrow_lifetime"]))

    def burst(self, position, kind="hit", count=10):
        color = {"hit": (255, 220, 132), "reflect": (120, 255, 231),
                 "dust": (171, 155, 116), "hurt": (255, 124, 109),
                 "restore": (145, 255, 190), "block": (149, 172, 200)}[kind]
        for _ in range(count):
            angle = self.rng.uniform(0, math.tau)
            speed = self.rng.uniform(25, 110) if kind != "restore" else self.rng.uniform(40, 165)
            velocity = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed - 20)
            self.particles.append(Particle(pygame.Vector2(position), velocity, color,
                                           self.rng.uniform(.15, .42), self.rng.choice((1, 2, 2))))

    def dash_trail(self, player):
        # Una secuencia por impulso: crece durante el dash y se disipa al terminar.
        if not self.trails or self.trails[-1].age >= cfg.DASH_DURATION:
            self.trails.append(RabbitTrail(player.rect.midbottom, player.facing))
        self.trails[-1].position = player.rect.midbottom

    def hit_effect(self, position, kind="hit", *, finisher=False):
        self.sparks.append(Spark(tuple(position), kind=kind))
        # El PNG ya incluye la dispersión del impacto; conservar partículas solo
        # como fallback y para los eventos con otro lenguaje visual.
        if kind != "hit" or not self.assets.is_real("fx.hit"):
            self.burst(position, kind, 16 if finisher else 8)
        self.assets.play(kind)
        if kind == "hit":
            self.freeze(cfg.FINISHER_HITSTOP if finisher else cfg.HITSTOP, 2 if finisher else 0)
        elif kind == "reflect":
            self.freeze(.04, 1)
        elif kind == "hurt":
            self.freeze(.04, 2)

    def damage_player(self, player, damage, source_x):
        previous_health = player.health
        if player.receive_hit(damage, source_x):
            self.damage_received += previous_health - player.health
            self.hit_effect(player.rect.center, "hurt")
            return True
        self.sparks.append(Spark(player.rect.center, kind="immune"))
        return False

    def damage_target(self, target, damage, source_x, *, kind="sword", finisher=False):
        damaged = target.receive_hit(damage, source_x, attack_kind=kind, finisher=finisher)
        if damaged:
            self.hit_effect(target.rect.center, finisher=finisher)
            if getattr(target, "is_guardian", False) and not target.alive:
                self.freeze(.09, 3)
        elif getattr(target, "last_hit", None) == "block":
            self.hit_effect(target.rect.center, "block")
        return damaged

    def reflect(self, projectile, player):
        projectile.reflected = True
        projectile.team = "player"
        projectile.damage = cfg.REFLECT_DAMAGE
        projectile.lifetime = max(projectile.lifetime, 2.0)
        # Conservar la pendiente permite devolver al tirador elevado su propia flecha.
        direction = -projectile.velocity.normalize()
        projectile.velocity = direction * cfg.REFLECT_SPEED
        player.chi = min(cfg.CHI_MAX, player.chi + cfg.REFLECT_CHI_GAIN)
        self.reflections += 1
        self.hit_effect(projectile.position, "reflect")

    def update(self, dt, world, player):
        attack = player.attack_rect
        targets = world.damageable_targets()
        if attack is not None:
            for target in targets:
                if target.alive and id(target) not in player.attack_hits and attack.colliderect(target.rect):
                    player.attack_hits.add(id(target))
                    if self.damage_target(target, cfg.SWORD_DAMAGE[player.combo], player.rect.centerx,
                                          finisher=player.combo == 2):
                        if getattr(target, "is_enemy", False):
                            player.chi = min(cfg.CHI_MAX, player.chi + player.progression.sword_chi_gain)

        for projectile in self.projectiles[:]:
            projectile.age += dt
            projectile.lifetime -= dt
            removed = projectile.lifetime <= 0
            displacement = projectile.velocity * dt
            steps = max(1, math.ceil(max(abs(displacement.x), abs(displacement.y)) / 4))
            for _ in range(steps):
                if removed:
                    break
                projectile.position += projectile.velocity * dt / steps
                box = projectile.rect
                if projectile.team == "enemy":
                    if not projectile.reflected and attack is not None and attack.colliderect(box):
                        self.reflect(projectile, player)
                    elif box.colliderect(player.rect) and player.health > 0:
                        self.damage_player(player, projectile.damage, projectile.position.x)
                        removed = True
                else:
                    for target in targets:
                        if target.alive and box.colliderect(target.rect):
                            self.damage_target(target, projectile.damage, projectile.position.x,
                                               kind="reflected" if projectile.reflected else "chi")
                            removed = True
                            break
                if not removed and any(box.colliderect(solid) for solid in world.projectile_solids()):
                    self.burst(box.center, "dust", 4)
                    removed = True
            if removed:
                self.projectiles.remove(projectile)
        self.update_feedback(dt)

    def update_feedback(self, dt):
        self.feedback_age += dt
        self.shake_time = max(0, self.shake_time - dt)
        for spark in self.sparks[:]:
            spark.age += dt
            if spark.age >= .20:
                self.sparks.remove(spark)
        for particle in self.particles[:]:
            particle.life -= dt
            particle.position += particle.velocity * dt
            particle.velocity.y += 190 * dt
            if particle.life <= 0:
                self.particles.remove(particle)
        for trail in self.trails:
            trail.age += dt
        self.trails = [trail for trail in self.trails if trail.age < cfg.RABBIT_VFX_DURATION]

    @property
    def shake_offset(self):
        if not self.shake_enabled or self.shake_time <= 0:
            return (0, 0)
        strength = self.shake_power * min(1, self.shake_time / .13)
        return (round(math.sin(self.feedback_age * 135) * strength),
                round(math.cos(self.feedback_age * 97) * strength))

    def draw_trails(self, surface, camera):
        for trail in self.trails:
            progress = trail.age / cfg.RABBIT_VFX_DURATION
            frame = self.assets.image("fx.rabbit", min(5, int(progress * 6)), facing=trail.facing)
            anchor_x = 88 if trail.facing > 0 else 8
            point = (trail.position[0] - anchor_x,
                     trail.position[1] - cfg.RABBIT_VFX_BODY_OFFSET - 32)
            surface.blit(frame, camera.point(point))

    def draw(self, surface, camera, *, fortress_art=False):
        for projectile in self.projectiles:
            key = {"chi": "projectile.chi", "wave": "projectile.wave"}.get(
                projectile.kind, "projectile.arrow")
            index = int(projectile.age * 20)
            facing = 1 if projectile.velocity.x > 0 else -1
            frame = self.assets.image(key, index, facing=facing)
            point = camera.point(projectile.position)
            if projectile.reflected:
                if fortress_art:
                    sheen = self.assets.image("fortress.reflection", index, facing=facing)
                    surface.blit(sheen, sheen.get_rect(center=point))
                else:
                    pygame.draw.line(surface, (20, 40, 40), (point[0] - 10, point[1]), (point[0] + 10, point[1]), 7)
                    pygame.draw.line(surface, cfg.COLORS["jade"], (point[0] - 10, point[1]), (point[0] + 10, point[1]), 4)
            surface.blit(frame, frame.get_rect(center=point))
        for spark in self.sparks:
            point = camera.point(spark.position)
            if spark.kind == "hit":
                image = self.assets.image("fx.hit", min(3, int(spark.age * 20)))
                surface.blit(image, image.get_rect(center=point))
            elif fortress_art:
                group = ("reflect", "block", "hurt", "immune").index(spark.kind)
                image = self.assets.image("fortress.combat_flash", group * 4 + min(3, int(spark.age * 20)))
                surface.blit(image, image.get_rect(center=point))
            else:
                color = {"reflect": cfg.COLORS["jade"], "block": (160, 190, 220),
                         "hurt": cfg.COLORS["red"], "immune": (125, 156, 170)}[spark.kind]
                pygame.draw.circle(surface, color, point, 4 + round(spark.age * 50), 1 if spark.kind == "immune" else 2)
        for particle in self.particles:
            x, y = camera.point(particle.position)
            pygame.draw.rect(surface, particle.color, (x, y, particle.size, particle.size))
