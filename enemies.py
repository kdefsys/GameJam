"""Enemigos básicos del Bloque 1; comparten el contrato gráfico del blueprint."""
import pygame

import settings as cfg
from forest_balance import COMMON, SOLDIER, ARCHER, CAPTAIN, LEVEL


class BasicEnemy:
    is_enemy = True

    def __init__(self, assets, kind, feet, squad=None, *, common=None, soldier=None, archer=None, profile=None):
        self.common = COMMON if common is None else common
        self.archer = ARCHER if archer is None else archer
        self.assets, self.kind = assets, kind
        width, height = {"lancer": (20, 34), "archer": (18, 34), "shield_guard": (24, 38), "dragon_knight": (24, 38)}[kind]
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.midbottom = feet
        self.position = pygame.Vector2(self.rect.topleft)
        self.velocity = pygame.Vector2()
        self.health = profile["health"] if profile else self.common["health"][kind]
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
        self.last_hit = None
        self.squad = squad
        self.home_x = feet[0]
        self.cooldown = 0.0
        self.role = "pressure"
        self.aim = pygame.Vector2(-1, 0)
        self.ai = profile or (self.archer if kind == "archer" else (SOLDIER if soldier is None else soldier))
        self.attack_damage = profile.get("damage", self.common["damage"]) if profile else self.common["damage"]

    @property
    def alive(self):
        return self.health > 0

    def receive_hit(self, damage, source_x, *, attack_kind="sword", finisher=False):
        self.last_hit = "immune"
        if not self.alive:
            return False
        self.alerted = True
        if self.kind == "shield_guard" and (source_x - self.rect.centerx) * self.facing > 0:
            if not finisher and attack_kind != "reflected":
                self.last_hit = "block"
                return False
        self.last_hit = "damage"
        self.health = max(0, self.health - damage)
        self.hurt_time = self.common["hurt"]
        self.state = "hurt" if self.alive else "death"
        self.timer = 0
        self.attack_rect = None
        return True

    def enter(self, state):
        self.state, self.timer = state, 0.0
        if state == "prepare":
            self.assets.play("bow_draw" if self.kind == "archer" else "melee_warning")

    def aim_at(self, player):
        origin = pygame.Vector2(self.rect.centerx + self.facing * 15,
                                self.rect.bottom - self.common["aim_height"])
        delta = pygame.Vector2(player.rect.centerx,
                               player.rect.bottom - self.common["aim_height"]) - origin
        self.aim = delta.normalize() if delta.length_squared() else pygame.Vector2(self.facing, 0)

    def walk(self, dt, world, speed):
        """No empujar aliados, cruzar bambú ni caer de una plataforma al retirarse."""
        if dt > 0 and not getattr(self, "is_guardian", False):
            limit = self.ai["leash"]
            next_x = max(self.home_x - limit, min(self.home_x + limit, self.rect.centerx + speed * dt))
            speed = (next_x - self.rect.centerx) / dt
        direction = 1 if speed > 0 else -1
        ahead = pygame.Rect(0, self.rect.bottom, 4, 8)
        ahead.centerx = self.rect.centerx + direction * (self.rect.width / 2 + abs(speed * dt) + 4)
        if speed and not any(ahead.colliderect(s) for s in world.all_solids()):
            speed = 0
        for ally in world.enemies:
            if ally is self or not ally.alive or abs(ally.rect.bottom - self.rect.bottom) > 20:
                continue
            gap = (ally.rect.centerx - self.rect.centerx) * direction
            if speed and 0 <= gap < self.common["separation"] + abs(speed * dt):
                speed = 0
        self.velocity.x = speed
        world.move_actor(self, speed * dt, self.velocity.y * dt)

    def update(self, dt, world, player, combat):
        self.age += dt
        self.timer += dt
        self.cooldown = max(0, self.cooldown - dt)
        self.hurt_time = max(0, self.hurt_time - dt)
        self.attack_rect = None
        if not self.alive:
            return
        self.velocity.update(0, min(cfg.MAX_FALL_SPEED, self.velocity.y + cfg.GRAVITY * dt))
        active = getattr(world, "active_squad", None)
        if self.squad is not None and active is not None and self.squad != active:
            if self.state != "idle":
                self.enter("idle")
            self.walk(dt, world, 0)
            return
        dx = player.rect.centerx - self.rect.centerx
        distance = abs(dx)
        if distance < self.ai["detect"]:
            self.alerted = True
        if self.alerted and self.squad is not None:
            # La pareja entra junta, aunque el segundo aún esté fuera de detección.
            for ally in world.enemies:
                if (ally.alive and ally.squad == self.squad
                        and abs(ally.rect.centerx - self.rect.centerx) < self.ai["leash"]):
                    ally.alerted = True
        if player.health <= 0 or not self.alerted:
            self.state = "idle"  # vigilancia, antes de detectar a Yun
            self.walk(dt, world, 0)
            return
        if self.state == "hurt":
            if self.hurt_time <= 0:
                self.enter("recover")
        elif self.kind == "archer":
            self.update_archer(dt, world, player, combat, dx)
        else:
            self.update_soldier(dt, world, player, combat, dx)
        self.walk(dt, world, self.velocity.x)

    def update_soldier(self, dt, world, player, combat, dx):
        ai = self.ai
        if self.state == "prepare":
            # Dirección fijada al anunciar: esquivar al otro lado tiene recompensa.
            if self.timer >= ai["windup"]:
                self.enter("strike")
                self.hit_player = False
        elif self.state == "strike":
            reach = ai["reach"]
            x = self.rect.right - 2 if self.facing > 0 else self.rect.left - reach + 2
            self.attack_rect = pygame.Rect(x, self.rect.bottom - 28, reach, 22)
            if not self.hit_player and self.attack_rect.colliderect(player.rect):
                combat.damage_player(player, self.attack_damage, self.rect.centerx)
                self.hit_player = True
            if self.timer >= self.common["strike"]:
                self.enter("recover")
                self.cooldown = ai["recovery"] / ai["aggression"]
                world.release_attack(self)
        elif self.state == "recover":
            if self.timer >= ai["recovery"] / ai["aggression"]:
                self.enter("idle")
        else:
            self.facing = 1 if dx >= 0 else -1
            allies = [e for e in world.enemies if e.alive and e.kind != "archer"
                      and not getattr(e, "is_guardian", False) and e.squad == self.squad
                      and abs(e.rect.centerx - self.rect.centerx) < ai["leash"]]
            lead = min(allies, key=lambda e: (abs(e.rect.centerx - player.rect.centerx), e.home_x), default=self)
            self.role = "pressure" if lead is self else "retreat"
            same_height = abs(player.rect.bottom - self.rect.bottom) < self.common["vertical_tolerance"]
            if (abs(dx) < ai["attack_range"] and same_height and self.cooldown <= 0
                    and world.claim_attack(self)):
                self.enter("prepare")
            else:
                # El segundo mantiene un hueco: si Yun lo sobrepasa, cierra su retirada.
                stop = ai["attack_range"] - ai["pressure_margin"] if self.role == "pressure" else ai["retreat_slot"]
                if lead is not self and lead.state in ("prepare", "strike", "recover", "hurt"):
                    stop = ai["support_slot"]
                cycle = ai["step"] + ai["pause"] / ai["aggression"]
                stepping = self.age % cycle < ai["step"]
                if abs(dx) > stop and stepping:
                    self.velocity.x = self.facing * ai["speed"]
                    self.state = "advance"
                elif self.role == "retreat" and abs(dx) < stop - ai["retreat_margin"]:
                    self.velocity.x = -self.facing * ai["speed"] * ai["retreat_speed_factor"]
                    self.state = "advance"
                else:
                    self.state = "watch"

    def update_archer(self, dt, world, player, combat, dx):
        ai = self.archer
        distance = abs(dx)
        # Detectar proximidad cancela tensado/recuperación, incluso tras un dash.
        # Una flecha que ya salió no desaparece ni cambia su trayectoria.
        if distance < ai["minimum"] and self.state != "strike":
            if self.state != "reposition":
                self.enter("reposition")
            self.facing = 1 if dx >= 0 else -1
            self.velocity.x = -self.facing * ai["retreat_speed"]
            return
        if self.state == "reposition" and self.timer < ai["reposition"]:
            return
        if self.state == "prepare":
            if self.timer < ai["windup"] - ai["aim_lock"]:
                self.aim_at(player)
            if self.timer >= ai["windup"]:
                combat.spawn_arrow(self)
                self.enter("strike")
                self.cooldown = ai["recovery"] / ai["aggression"]
        elif self.state == "strike":
            if self.timer >= self.common["strike"]:
                self.enter("recover")
        elif self.state == "recover":
            self.facing = 1 if dx >= 0 else -1
            if distance > ai["optimal"] + ai["comfort"]:
                self.velocity.x = self.facing * ai["approach_speed"]
            if self.cooldown <= 0:
                self.enter("watch")
        else:
            self.facing = 1 if dx >= 0 else -1
            # Los tiros de altura apuntan al torso. La devolución invierte el vector.
            if (ai["minimum"] <= distance <= ai["maximum"] and self.cooldown <= 0
                    and (self.state != "reposition" or self.timer >= ai["reposition"])
                    and world.camera.view.colliderect(self.rect) and world.claim_attack(self)):
                self.aim_at(player)
                self.enter("prepare")
            elif distance > ai["optimal"]:
                self.velocity.x = self.facing * ai["approach_speed"]
                self.state = "reposition"
            else:
                self.state = "watch"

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
                    index = min(4, int(self.timer / self.archer["windup"] * 5))
                elif self.state == "strike":
                    index = 5
                else:
                    index = 6 if self.timer < .12 else 7
            else:
                index = min(3, int(self.timer * 5)) if self.state == "prepare" else (4 if self.state == "strike" else 7)
        elif self.state in ("run", "advance", "reposition"):
            state, index = "run", int(self.age * 12) % 8
        else:
            state, index = "idle", int(self.age * 8) % 6
        return state, index

    def draw(self, surface, camera, *, fortress_art=False):
        if not self.alive and self.timer > .7:
            return
        state, index = self.animation()
        image = self.assets.image(f"enemy.{self.kind}", index, state, self.facing)
        if self.alive and self.hurt_time > .09:
            image = image.copy()
            image.fill((200, 200, 160), special_flags=pygame.BLEND_RGB_ADD)
        surface.blit(image, camera.point((self.rect.centerx - 32, self.rect.bottom - 56)))
        if (self.alive and self.kind != "archer" and not getattr(self, "is_guardian", False)
                and self.state in ("prepare", "strike")):
            # Mostrar todo el alcance físico evita golpes fuera de la señal visible.
            y = self.rect.bottom - (20 if self.state == "strike" else 3)
            origin = (self.rect.centerx, y)
            end = (self.rect.centerx + self.facing * (self.rect.width // 2 - 2 + self.ai["reach"]), y)
            if fortress_art:
                width = abs(origin[0] - end[0]) + 1
                strip = self.assets.image("fortress.soldier_reach", int(self.state == "strike"),
                                          facing=self.facing)
                crop = (0 if self.facing > 0 else strip.get_width() - width, 0, width, strip.get_height())
                surface.blit(strip, camera.point((min(origin[0], end[0]), y - 3)), crop)
            else:
                pygame.draw.line(surface, cfg.COLORS["ink"], camera.point(origin), camera.point(end), 4)
                pygame.draw.line(surface, cfg.COLORS["red"] if self.state == "prepare" else cfg.COLORS["gold"],
                                 camera.point(origin), camera.point(end), 1 if self.state == "prepare" else 2)
        if self.alive and self.health < self.max_health and not getattr(self, "is_guardian", False):
            bar = pygame.Rect(*camera.point((self.rect.centerx - 13, self.rect.top - 8)), 26, 3)
            pygame.draw.rect(surface, (36, 41, 49), bar)
            pygame.draw.rect(surface, (235, 146, 113), (bar.x, bar.y, round(26 * self.health / self.max_health), 3))
        if self.state == "prepare":
            x, y = camera.point((self.rect.centerx, self.rect.top - 15))
            if fortress_art:
                marker = self.assets.image("fortress.trap_warning", int(self.timer * 12) % 2)
                surface.blit(marker, marker.get_rect(center=(x, y)))
            else:
                pygame.draw.polygon(surface, (251, 207, 115), [(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)])
                pygame.draw.line(surface, (255, 235, 162), (x, y - 2), (x, y + 1))
            if self.kind == "archer":
                origin = pygame.Vector2(self.rect.centerx + self.facing * 15,
                                        self.rect.bottom - self.common["aim_height"])
                if fortress_art:
                    strip = self.assets.image("fortress.trap_aim").subsurface((0, 0, 110, 8))
                    ray = pygame.transform.rotate(strip, -pygame.Vector2(1, 0).angle_to(self.aim))
                    surface.blit(ray, ray.get_rect(center=camera.point(origin + self.aim * 55)))
                else:
                    pygame.draw.line(surface, cfg.COLORS["gold"], camera.point(origin),
                                     camera.point(origin + self.aim * 110), 1)


class ForestCaptain(BasicEnemy):
    """Mini-jefe del paso al mercado: embestida, guardia, ráfaga retornable."""
    is_guardian = True  # contrato de feedback/checkpoint conservado

    def __init__(self, assets, feet=None):
        super().__init__(assets, "shield_guard", feet or (LEVEL["captain_x"], cfg.GROUND_Y), "capitan")
        self.health = self.max_health = CAPTAIN["health"]
        self.guard_break = 0.0
        self.volley_count = 0
        self.phase = 1
        self.pattern_index = 0
        self.arena = (LEVEL["arena_left"], LEVEL["arena_right"]) if feet is None else None

    @property
    def vulnerable(self):
        return self.state in ("recover", "hurt") or self.guard_break > 0

    def receive_hit(self, damage, source_x, *, attack_kind="sword", finisher=False):
        self.last_hit = "immune"
        if not self.alive:
            return False
        self.alerted = True
        frontal = (source_x - self.rect.centerx) * self.facing >= 0
        committed = self.state in ("prepare", "strike", "ranged_prepare", "volley")
        if (not self.vulnerable and attack_kind != "reflected"
                and (committed or (frontal and not finisher))):
            self.last_hit = "block"
            return False
        breaks_posture = attack_kind == "reflected" or (finisher and self.guard_break <= 0)
        if breaks_posture:
            self.guard_break = CAPTAIN["guard_break"]
        self.last_hit = "damage"
        self.health = max(0, self.health - damage)
        self.hurt_time = self.common["hurt"]
        if not self.alive:
            self.enter("death")
            self.attack_rect = None
        elif breaks_posture:
            self.enter("hurt")
            self.attack_rect = None
        # Golpes normales conservan el reloj de recuperación y el patrón anunciado.
        # Evita inmovilizar al capitán indefinidamente con ataques de espada rápidos.
        return True

    def update(self, dt, world, player, combat):
        ai = CAPTAIN
        self.age += dt
        self.timer += dt
        self.hurt_time = max(0, self.hurt_time - dt)
        self.guard_break = max(0, self.guard_break - dt)
        self.attack_rect = None
        if not self.alive:
            return
        self.phase = 2 if self.health <= self.max_health / 2 else 1
        dx = player.rect.centerx - self.rect.centerx
        if abs(dx) < ai["detect"]:
            self.alerted = True
        self.velocity.update(0, min(cfg.MAX_FALL_SPEED, self.velocity.y + cfg.GRAVITY * dt))
        if not self.alerted or player.health <= 0:
            self.walk(dt, world, 0)
            return
        if self.state == "hurt":
            if self.hurt_time <= 0:
                self.enter("recover")
        elif self.state == "prepare":
            if self.timer >= ai["windup"]:
                self.enter("strike")
                self.hit_player = False
        elif self.state == "strike":
            self.velocity.x = ai["charge_speed"] * self.facing
            if self.timer >= ai["charge_duration"]:
                self.enter("recover")
                self.velocity.x = 0
        elif self.state == "guard":
            # Guardia breve, orientación bloqueada: saltar/dash permite tomar la espalda.
            if self.timer >= ai["guard_duration"]:
                self.enter("recover")
        elif self.state == "ranged_prepare":
            if self.timer < ai["ranged_windup"] - ai["aim_lock"]:
                self.aim_at(player)
            if self.timer >= ai["ranged_windup"]:
                self.enter("volley")
                self.volley_count = 1
                combat.spawn_arrow(self)
        elif self.state == "volley":
            count = ai["volley_count"] if self.phase == 2 else ai["phase1_volley"]
            if self.volley_count < count and self.timer >= self.volley_count * ai["volley_interval"]:
                combat.spawn_arrow(self)
                self.volley_count += 1
            if self.timer >= count * ai["volley_interval"]:
                self.enter("recover")
        elif self.state == "recover":
            recovery = ai["phase2_recovery"] if self.phase == 2 else ai["recovery"]
            if self.timer >= recovery / ai["aggression"]:
                self.enter("idle")
        else:
            self.facing = 1 if dx >= 0 else -1
            if abs(dx) > self.archer["maximum"]:
                # Yun puede retirarse: no hay disparos invisibles a lo largo del mapa.
                self.state = "watch"
            elif abs(dx) > ai["charge_range"]:
                self.velocity.x = self.facing * ai["speed"]
                self.state = "advance"
            else:
                pattern = ("prepare", "guard", "ranged_prepare")[self.pattern_index % 3]
                self.pattern_index += 1
                self.enter(pattern)
                self.aim_at(player)
                if pattern == "ranged_prepare":
                    self.assets.play("bow_draw")
        self.walk(dt, world, self.velocity.x)
        if self.arena:
            old_x = self.rect.x
            self.rect.clamp_ip(pygame.Rect(self.arena[0], -512,
                                         self.arena[1] - self.arena[0], 2048))
            if self.rect.x != old_x:
                self.position.x = self.rect.x
        if self.state == "strike":
            reach = ai["reach"]
            x = self.rect.right - 2 if self.facing > 0 else self.rect.left - reach + 2
            self.attack_rect = pygame.Rect(x, self.rect.bottom - 32, reach, 28)
            if not self.hit_player and self.attack_rect.colliderect(player.rect):
                combat.damage_player(player, self.common["damage"], self.rect.centerx)
                self.hit_player = True
        # Solo el capitán asignado a este nivel está limitado por la arena.
        if self is getattr(world, "guardian", None):
            self.rect.centerx = max(LEVEL["arena_left"], min(LEVEL["arena_right"], self.rect.centerx))
            self.position.x = self.rect.x

    def animation(self):
        if self.state == "ranged_prepare":
            return "attack", min(3, int(self.timer / CAPTAIN["ranged_windup"] * 4))
        if self.state == "volley":
            return "attack", 4
        if self.state == "guard":
            return "idle", 0
        return super().animation()

    def draw(self, surface, camera):
        super().draw(surface, camera)
        if not self.alive:
            return
        if self.state in ("prepare", "ranged_prepare"):
            color = cfg.COLORS["red"] if self.state == "prepare" else cfg.COLORS["jade"]
            origin = self.rect.midbottom
            end = (origin[0] + self.facing * (CAPTAIN["charge_speed"] * CAPTAIN["charge_duration"] + CAPTAIN["reach"]
                                           if self.state == "prepare" else 180), origin[1] - 2)
            pygame.draw.line(surface, (24, 32, 39), camera.point(origin), camera.point(end), 5)
            pygame.draw.line(surface, color, camera.point(origin), camera.point(end), 2)
        if self.state == "guard":
            pygame.draw.circle(surface, cfg.COLORS["gold"], camera.point(self.rect.center), 27, 2)
        if self.vulnerable:
            pygame.draw.circle(surface, cfg.COLORS["jade"], camera.point((self.rect.centerx, self.rect.top - 15)), 5, 1)


# Alias para consumidores anteriores; el encuentro del bosque es ahora el capitán.
ForestGuardian = ForestCaptain
