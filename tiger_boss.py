"""Spirit Tiger final boss: readable melee, breath and leap patterns."""
import pygame

import settings as cfg
from combat import Projectile


class SpiritTiger:
    is_enemy = True
    is_guardian = True
    kind = "tiger"
    squad = None

    def __init__(self, assets, feet, arena):
        self.assets = assets
        self.arena = arena
        self.rect = pygame.Rect(0, 0, cfg.TIGER_BODY[2], cfg.TIGER_BODY[3])
        self.rect.midbottom = feet
        self.position = pygame.Vector2(self.rect.topleft)
        self.home_x = feet[0]
        self.material_emitter = "boss.tiger"
        self.velocity = pygame.Vector2()
        self.health = self.max_health = cfg.BOSS_SETTINGS["health"]
        self.facing = -1
        self.state = "hidden"
        self.move_name = "claw"
        self.timer = 0.0
        self.age = 0.0
        self.cooldown = 0.0
        self.guard_break = 0.0
        self.attack_hit = False
        self.attack_rect = None
        self.alerted = False
        self.active = False
        self.on_ground = True
        self.phase = 1
        self.pattern_index = 0
        self.last_hit = None
        self.aim_x = feet[0]

    @property
    def alive(self):
        return self.health > 0

    @property
    def vulnerable(self):
        return self.guard_break > 0 or self.state in ("idle", "walk", "recover", "stagger")

    def enter(self, state):
        self.state = state
        self.timer = 0.0

    def appear(self):
        self.active = True
        self.alerted = True
        self.enter("appear")

    def receive_hit(self, damage, source_x, *, attack_kind="sword", finisher=False):
        self.last_hit = "immune"
        if not self.alive or not self.active or self.state == "appear":
            return False
        if not self.vulnerable and attack_kind != "reflected":
            self.last_hit = "block"
            return False
        if attack_kind == "reflected" or finisher:
            self.guard_break = max(self.guard_break, 1.15)
        self.health = max(0, self.health - damage)
        self.last_hit = "damage"
        self.facing = 1 if source_x < self.rect.centerx else -1
        self.phase = 2 if self.health <= self.max_health * .5 else 1
        if not self.alive:
            self.active = False
            self.attack_rect = None
            self.enter("death")
        elif self.guard_break:
            self.attack_rect = None
            self.enter("stagger")
        return True

    def _attack_box(self, player):
        if self.move_name == "claw":
            x = self.rect.right - 8 if self.facing > 0 else self.rect.left - 158
            return pygame.Rect(x, self.rect.bottom - 116, 166, 68)
        if self.move_name == "breath":
            x = self.rect.right if self.facing > 0 else self.rect.left - 260
            return pygame.Rect(x, self.rect.bottom - 112, 260, 62)
        return pygame.Rect(player.rect.left - 18, self.rect.bottom - 42,
                           player.rect.width + 36, 40)

    def _damage_once(self, player, combat, hitbox):
        if not self.attack_hit and hitbox.colliderect(player.rect):
            combat.damage_player(player, 1, self.rect.centerx)
            self.attack_hit = True

    def _begin_attack(self, player):
        distance = abs(player.rect.centerx - self.rect.centerx)
        patterns = ("claw", "breath", "leap") if self.phase == 2 else ("claw", "breath", "claw")
        self.move_name = patterns[self.pattern_index % len(patterns)]
        self.pattern_index += 1
        self.facing = 1 if player.rect.centerx >= self.rect.centerx else -1
        self.aim_x = player.rect.centerx
        if self.move_name == "leap" and distance < 240:
            self.move_name = "claw"
        self.attack_hit = False
        self.attack_rect = None
        self.enter("telegraph")
        self.assets.play("tiger_roar" if self.move_name != "claw" else "melee_warning")

    def _update_motion(self, dt, world):
        old_grounded = self.on_ground
        self.velocity.y = min(cfg.MAX_FALL_SPEED, self.velocity.y + cfg.GRAVITY * dt)
        world.move_actor(self, self.velocity.x * dt, self.velocity.y * dt)
        self.rect.clamp_ip(pygame.Rect(self.arena[0], -256,
                                       self.arena[1] - self.arena[0], 1024))
        self.position.update(self.rect.topleft)
        return old_grounded

    def update(self, dt, world, player, combat):
        self.age += dt
        self.timer += dt
        self.cooldown = max(0, self.cooldown - dt)
        self.guard_break = max(0, self.guard_break - dt)
        self.attack_rect = None
        if self.state == "death":
            return
        if not self.active:
            return
        if self.state == "appear":
            if self.timer >= .96:
                self.enter("idle")
            return
        if self.state == "stagger":
            self.velocity.x = 0
            if self.timer >= .42:
                self.enter("recover")
        elif self.state == "telegraph":
            self.velocity.x = 0
            if self.timer >= (.72 if self.phase == 1 else .58):
                self.attack_hit = False
                if self.move_name == "leap":
                    self.velocity.x = self.facing * 180
                    self.velocity.y = -385
                    self.enter("leap")
                else:
                    self.enter("attack")
        elif self.state == "attack":
            self.velocity.x = 0
            duration = .56 if self.move_name == "claw" else .76
            active = .10 <= self.timer <= (.34 if self.move_name == "claw" else .62)
            if active:
                self.attack_rect = self._attack_box(player)
                self._damage_once(player, combat, self.attack_rect)
            if self.timer >= duration:
                self.cooldown = .62 if self.phase == 1 else .44
                self.enter("recover")
        elif self.state == "leap":
            self.velocity.y = min(cfg.MAX_FALL_SPEED, self.velocity.y + cfg.GRAVITY * dt)
            old_grounded = self.on_ground
            world.move_actor(self, self.velocity.x * dt, self.velocity.y * dt)
            self.rect.clamp_ip(pygame.Rect(self.arena[0], -256,
                                           self.arena[1] - self.arena[0], 1024))
            self.position.update(self.rect.topleft)
            if self.timer > .28 and self.on_ground and not old_grounded:
                y = self.rect.bottom - 14
                world.spawn_tiger_wave(self.rect.left + 18, y, -1)
                world.spawn_tiger_wave(self.rect.right - 18, y, 1)
                self.attack_rect = self._attack_box(player)
                self._damage_once(player, combat, self.attack_rect)
                self.velocity.x = 0
                self.cooldown = .5
                self.enter("recover")
            return
        elif self.state == "recover":
            self.velocity.x = 0
            recovery = 1.02 if self.phase == 1 else .78
            if self.timer >= recovery:
                self.enter("idle")
        else:
            dx = player.rect.centerx - self.rect.centerx
            self.facing = 1 if dx >= 0 else -1
            if abs(dx) > 390:
                self.state = "walk"
                self.velocity.x = self.facing * (104 if self.phase == 1 else 132)
            elif self.cooldown <= 0:
                self._begin_attack(player)
            else:
                self.state = "idle"
                self.velocity.x = 0
        if self.state != "leap":
            self._update_motion(dt, world)

    def animation(self):
        if self.state == "death":
            return "death", min(11, int(self.timer * 8))
        if self.state == "appear":
            return "appear", min(11, int(self.timer * 12))
        if self.state == "leap":
            return "leap", min(7, int(self.timer * 9))
        if self.state == "attack":
            return self.move_name, min(11, int(self.timer * 18))
        if self.state == "stagger":
            return "stagger", min(5, int(self.timer * 12))
        if self.state == "walk":
            return "walk", int(self.age * 10) % 8
        return "idle", int(self.age * 8) % 6

    def draw(self, surface, camera, debug=False):
        if self.state == "hidden" or (self.state == "death" and self.timer > 1.5):
            return
        animation, frame_index = self.animation()
        image = self.assets.image("boss.tiger", frame_index, animation, self.facing)
        if self.state == "death":
            image = image.copy()
            image.set_alpha(max(0, round(255 * (1 - self.timer / 1.5))))
        point = camera.point((self.rect.centerx - cfg.TIGER_ANCHOR[0],
                              self.rect.bottom - cfg.TIGER_ANCHOR[1]))
        surface.blit(image, point)
        if self.state == "telegraph":
            y = self.rect.bottom - (105 if self.move_name == "breath" else 8)
            length = 260 if self.move_name == "breath" else 150
            start = camera.point((self.rect.centerx, y))
            end = camera.point((self.rect.centerx + self.facing * length, y))
            color = (245, 112, 65) if self.move_name != "claw" else (255, 202, 105)
            pygame.draw.line(surface, (28, 20, 23), start, end, 5)
            pygame.draw.line(surface, color, start, end, 2)
        if debug:
            pygame.draw.rect(surface, (246, 85, 84), camera.rect(self.rect), 1)
            if self.attack_rect:
                pygame.draw.rect(surface, (255, 177, 80), camera.rect(self.attack_rect), 1)
