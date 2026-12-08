"""Enemigos básicos del Bloque 1; comparten el contrato gráfico del blueprint."""
import pygame

import settings as cfg


class BasicEnemy:
    is_enemy = True

    def __init__(self, assets, kind, feet):
        self.assets, self.kind = assets, kind
        width, height = {"lancer": (20, 34), "archer": (18, 34), "shield_guard": (24, 38)}[kind]
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.midbottom = feet
        self.position = pygame.Vector2(self.rect.topleft)
        self.velocity = pygame.Vector2()
        self.health = {"lancer": 36, "archer": 24, "shield_guard": 90}[kind]
        self.max_health = self.health
        self.facing = -1
        self.on_ground = False
        self.state = "idle"
        self.timer = 0.0
        self.age = 0.0
        self.hurt_time = 0.0
        self.hit_player = False
        self.attack_rect = None
        self.alerted = False

    @property
    def alive(self):
        return self.health > 0

    def receive_hit(self, damage, source_x):
        if not self.alive:
            return False
        if self.kind == "shield_guard" and (source_x - self.rect.centerx) * self.facing > 0:
            damage = max(1, round(damage * .25))
        self.health = max(0, self.health - damage)
        self.hurt_time = .18
        self.state = "hurt" if self.alive else "death"
        self.timer = 0
        self.attack_rect = None
        return True

    def update(self, dt, world, player, combat):
        self.age += dt
        self.timer += dt
        self.hurt_time = max(0, self.hurt_time - dt)
        self.attack_rect = None
        if not self.alive:
            return
        self.velocity.update(0, min(cfg.MAX_FALL_SPEED, self.velocity.y + cfg.GRAVITY * dt))
        dx = player.rect.centerx - self.rect.centerx
        visible = world.camera.view.colliderect(self.rect)
        if visible and abs(dx) < 340:
            self.alerted = True
        if player.health <= 0 or not visible or not self.alerted:
            self.state = "idle"
            world.move_actor(self, 0, self.velocity.y * dt)
            return
        if self.state == "hurt":
            if self.hurt_time <= 0:
                self.state, self.timer = "recover", 0
        elif self.state == "prepare":
            warning = .75 if self.kind == "archer" else .65
            if self.timer >= warning:
                self.state, self.timer = "strike", 0
                self.hit_player = False
                if self.kind == "archer":
                    combat.spawn_arrow(self)
        elif self.state == "strike":
            if self.kind != "archer":
                x = self.rect.right - 2 if self.facing > 0 else self.rect.left - 38
                self.attack_rect = pygame.Rect(x, self.rect.bottom - 25, 40, 12)
                if not self.hit_player and self.attack_rect.colliderect(player.rect):
                    player.receive_hit(1, self.rect.centerx)
                    self.hit_player = True
            if self.timer >= .18:
                self.state, self.timer = "recover", 0
        elif self.state == "recover":
            if self.timer >= (1.2 if self.kind == "archer" else .8):
                self.state, self.timer = "idle", 0
        else:
            self.facing = 1 if dx >= 0 else -1
            same_height = abs(player.rect.bottom - self.rect.bottom) < 44
            in_range = abs(dx) < (320 if self.kind == "archer" else 65)
            if in_range and same_height:
                self.state, self.timer = "prepare", 0
            elif self.kind != "archer":
                ahead = pygame.Rect(self.rect.centerx + self.facing * 20 - 2, self.rect.bottom, 4, 8)
                if any(ahead.colliderect(solid) for solid in world.all_solids()):
                    self.velocity.x = self.facing * 52
                    self.state = "run"
                else:
                    self.state = "idle"
        world.move_actor(self, self.velocity.x * dt, self.velocity.y * dt)

    def animation(self):
        if not self.alive:
            state, index = "death", min(5, int(self.timer * 10))
        elif self.state == "hurt":
            state, index = "hurt", int(self.age * 12) % 2
        elif self.state in ("prepare", "strike", "recover"):
            state = "attack"
            if self.kind == "archer":
                # El índice 5 suelta la cuerda en el mismo paso que spawn_arrow.
                if self.state == "prepare":
                    index = min(4, int(self.timer / .75 * 5))
                elif self.state == "strike":
                    index = 5
                else:
                    index = 6 if self.timer < .12 else 7
            else:
                index = min(3, int(self.timer * 5)) if self.state == "prepare" else (4 if self.state == "strike" else 7)
        elif self.state == "run":
            state, index = "run", int(self.age * 12) % 8
        else:
            state, index = "idle", int(self.age * 8) % 6
        return state, index

    def draw(self, surface, camera, debug=False):
        if not self.alive and self.timer > .7:
            return
        state, index = self.animation()
        image = self.assets.image(f"enemy.{self.kind}", index, state, self.facing)
        surface.blit(image, camera.point((self.rect.centerx - 32, self.rect.bottom - 56)))
        if self.alive and self.health < self.max_health:
            bar = pygame.Rect(*camera.point((self.rect.centerx - 13, self.rect.top - 8)), 26, 3)
            pygame.draw.rect(surface, (36, 41, 49), bar)
            pygame.draw.rect(surface, (235, 146, 113), (bar.x, bar.y, round(26 * self.health / self.max_health), 3))
        if self.state == "prepare":
            x, y = camera.point((self.rect.centerx, self.rect.top - 15))
            pygame.draw.polygon(surface, (251, 207, 115), [(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)])
            pygame.draw.line(surface, (255, 235, 162), (x, y - 2), (x, y + 1))
        if debug and self.alive:
            pygame.draw.rect(surface, (109, 184, 255), camera.rect(pygame.Rect(self.rect.centerx - 32, self.rect.bottom - 56, 64, 64)), 1)
            pygame.draw.rect(surface, (255, 211, 111), camera.rect(self.rect), 1)
            if self.attack_rect:
                pygame.draw.rect(surface, (255, 97, 97), camera.rect(self.attack_rect), 1)
