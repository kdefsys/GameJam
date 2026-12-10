"""Control de Yun. La física y las zonas de ataque no dependen del dibujo."""
import pygame

import settings as cfg
from progression import Progression


class Player:
    def __init__(self, assets, feet=(72, cfg.GROUND_Y), progression=None):
        self.progression = progression if progression is not None else Progression()
        self.assets = assets
        self.rect = pygame.Rect(0, 0, *cfg.PLAYER_BODY[2:])
        self.position = pygame.Vector2()
        self.velocity = pygame.Vector2()
        self.health = cfg.PLAYER_HEALTH
        self.max_health = cfg.PLAYER_HEALTH
        self.chi = cfg.CHI_MAX
        self.facing = 1
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.jump_cut = False
        self.jumps = 0  # Telemetría del tutorial; sólo cuenta despegues aceptados.
        self.air_dash_used = False
        self.rabbit_owned = True
        self.dash_time = 0.0
        self.dash_cooldown = 0.0
        self.dash_cooldown_duration = self.progression.dash_cooldown
        self.dash_ready_flash = 0.0
        self.invulnerable = 0.0
        self.hurt_time = 0.0
        self.combo = -1
        self.attack_time = 0.0
        self.sword_buffer = 0.0
        self.sword_charging = False
        self.sword_charge = 0.0
        self.sword_charge_duration = 1.2
        self.charge_target = None
        self.attack_hits = set()
        self.shot_cooldown = 0.0
        self.cast_time = 0.0
        self.chi_wait = 0.0
        self.age = 0.0
        self.death_age = 0.0
        self.landing_time = 0.0
        self.empty_chi_time = 0.0
        self.safe_feet = feet
        self.teleport(feet)

    def teleport(self, feet):
        self.rect.midbottom = (round(feet[0]), round(feet[1]))
        self.position.update(self.rect.topleft)
        self.velocity.update(0, 0)
        self.on_ground = False

    def restore(self, feet):
        self.__init__(self.assets, feet, self.progression)

    @property
    def attack_rect(self):
        if self.combo < 0 or self.health <= 0:
            return None
        duration = cfg.SWORD_DURATION[self.combo]
        progress = self.attack_time / duration
        if cfg.SWORD_ACTIVE[0] <= progress <= cfg.SWORD_ACTIVE[1]:
            x = self.rect.right - 4 if self.facing > 0 else self.rect.left - 36
            return pygame.Rect(x, self.rect.bottom - 32, 40, 28)
        return None

    def start_sword(self, combo=0):
        self.combo = combo
        self.attack_time = 0.0
        self.sword_buffer = 0.0
        self.attack_hits.clear()
        self.assets.play("sword")

    @property
    def dash_ready(self):
        return self.dash_cooldown <= 0 and (self.on_ground or not self.air_dash_used)

    def update(self, dt, held, pressed, world, combat):
        self.age += dt
        if self.health <= 0:
            self.death_age += dt
            return
        self.invulnerable = max(0, self.invulnerable - dt)
        self.hurt_time = max(0, self.hurt_time - dt)
        self.dash_ready_flash = max(0, self.dash_ready_flash - dt)
        previous_cooldown = self.dash_cooldown
        self.dash_cooldown = max(0, self.dash_cooldown - dt)
        if previous_cooldown > 0 and self.dash_cooldown == 0:
            self.dash_ready_flash = .3
        self.shot_cooldown = max(0, self.shot_cooldown - dt)
        self.cast_time = max(0, self.cast_time - dt)
        self.landing_time = max(0, self.landing_time - dt)
        self.empty_chi_time = max(0, self.empty_chi_time - dt)
        self.sword_buffer = max(0, self.sword_buffer - dt)
        self.jump_buffer = max(0, self.jump_buffer - dt)
        self.coyote = cfg.COYOTE_TIME if self.on_ground else max(0, self.coyote - dt)
        self.chi_wait = max(0, self.chi_wait - dt)
        if self.chi_wait == 0:
            self.chi = min(cfg.CHI_MAX, self.chi + cfg.CHI_REGEN * dt)
        if "jump" in pressed:
            self.jump_buffer = cfg.JUMP_BUFFER
        if "sword" in pressed:
            target = world.charge_target(self) if getattr(world, "supports_wall_charge", False) else None
            if target is not None and self.combo < 0 and self.dash_time <= 0 and self.hurt_time <= 0:
                self.sword_charging = True
                self.sword_charge = 0.0
                self.sword_charge_duration = world.charge_duration
                self.charge_target = target
                self.sword_buffer = 0.0
            else:
                self.sword_buffer = cfg.SWORD_BUFFER
        if self.sword_charging and world.charge_target(self) is not self.charge_target:
            self.cancel_charge()
        if self.sword_charging:
            if held.get("sword", False):
                self.sword_charge = min(self.sword_charge_duration, self.sword_charge + dt)
                if self.sword_charge + 1e-9 >= self.sword_charge_duration:
                    self.sword_charge = self.sword_charge_duration
            elif "sword_release" in pressed:
                world.release_charge(self, self.charge_target, self.sword_charge)
                self.cancel_charge()
            else:
                self.cancel_charge()

        if self.combo >= 0:
            self.attack_time += dt
            if self.attack_time >= cfg.SWORD_DURATION[self.combo]:
                next_combo = self.combo + 1
                if self.sword_buffer > 0 and next_combo < len(cfg.SWORD_DAMAGE):
                    self.start_sword(next_combo)
                else:
                    self.combo = -1
        if self.sword_buffer > 0 and self.combo < 0 and self.dash_time <= 0 and self.hurt_time <= 0 and not self.sword_charging:
            self.start_sword()

        can_cancel = self.combo < 0 or self.attack_time >= cfg.SWORD_DURATION[self.combo] * cfg.SWORD_ACTIVE[1]
        horizontal = int(held.get("right", False)) - int(held.get("left", False))
        if self.sword_charging:
            horizontal = 0
            self.velocity.x = 0
        if "dash" in pressed and self.dash_cooldown <= 0 and can_cancel and self.hurt_time <= 0 and not self.sword_charging:
            if self.on_ground or not self.air_dash_used:
                if horizontal:
                    self.facing = horizontal
                if not self.on_ground:
                    self.air_dash_used = True
                self.dash_time = cfg.DASH_DURATION
                self.dash_cooldown_duration = self.progression.dash_cooldown
                self.dash_cooldown = self.dash_cooldown_duration
                self.invulnerable = max(self.invulnerable, cfg.DASH_INVULNERABILITY)
                self.combo = -1
                self.assets.play("dash")

        if self.dash_time > 0:
            # El último paso consume solo el tiempo restante: recorrido nominal exacto.
            duration = min(dt, self.dash_time)
            self.velocity.update(cfg.DASH_SPEED * self.facing, 0)
            world.move_actor(self, self.velocity.x * duration, 0)
            combat.dash_trail(self)
            self.dash_time = max(0, self.dash_time - dt)
            if self.dash_time == 0:
                self.velocity.update(0, 0)
        else:
            if self.hurt_time <= 0:
                self.velocity.x = horizontal * cfg.RUN_SPEED
            if horizontal and self.combo < 0 and self.hurt_time <= 0:
                self.facing = horizontal
            if self.jump_buffer > 0 and self.coyote > 0 and self.hurt_time <= 0 and not self.sword_charging:
                self.velocity.y = cfg.JUMP_VELOCITY
                self.jumps += 1
                self.jump_buffer = self.coyote = 0
                self.on_ground = False
                self.jump_cut = False
            if not held.get("jump", False) and self.velocity.y < 0 and not self.jump_cut:
                self.velocity.y *= cfg.JUMP_RELEASE_FACTOR
                self.jump_cut = True
            previous_ground = self.on_ground
            old_vy = self.velocity.y
            self.velocity.y = min(cfg.MAX_FALL_SPEED, old_vy + cfg.GRAVITY * dt)
            # Integración con velocidad media: conserva el ápice de 64,2 px del blueprint.
            vertical_distance = (old_vy + self.velocity.y) * .5 * dt
            world.move_actor(self, self.velocity.x * dt, vertical_distance)
            if self.on_ground and not previous_ground:
                self.landing_time = .08
                combat.burst(self.rect.midbottom, "dust", 7)

        if self.on_ground:
            self.air_dash_used = False
            if world.is_safe_ground(self):
                self.safe_feet = self.rect.midbottom
        if held.get("chi") and self.combo < 0 and self.dash_time <= 0 and self.hurt_time <= 0 and not self.sword_charging:
            if self.shot_cooldown <= 0 and self.chi >= self.progression.chi_cost:
                self.chi -= self.progression.chi_cost
                self.chi_wait = cfg.CHI_REGEN_DELAY
                self.shot_cooldown = cfg.CHI_INTERVAL
                self.cast_time = cfg.CHI_INTERVAL
                combat.spawn_chi(self)
            elif self.shot_cooldown <= 0 and self.chi < self.progression.chi_cost:
                self.empty_chi_time = .7
                self.shot_cooldown = .35
                self.assets.play("empty")
        if self.rect.top > getattr(world, "height", cfg.WORLD_HEIGHT) + 80:
            # El vacío siempre cobra un segmento; no se puede encadenar invulnerabilidad.
            self.invulnerable = 0
            combat.damage_player(self, 1, self.rect.centerx)
            if self.health > 0:
                self.teleport(self.safe_feet)
                self.invulnerable = cfg.DAMAGE_INVULNERABILITY
                self.air_dash_used = False

    def cancel_charge(self):
        self.sword_charging = False
        self.sword_charge = 0.0
        self.charge_target = None

    def receive_hit(self, damage, source_x):
        if self.invulnerable > 0 or self.health <= 0:
            return False
        self.health = max(0, self.health - damage)
        self.invulnerable = cfg.DAMAGE_INVULNERABILITY
        self.hurt_time = .18
        self.cancel_charge()
        self.combo = -1
        self.dash_time = 0
        self.velocity.x = -110 if source_x >= self.rect.centerx else 110
        self.velocity.y = -100
        return True

    def animation(self):
        if self.health <= 0:
            return "death", min(5, int(self.death_age * 10))
        if self.hurt_time > 0:
            return "hurt", int(self.age * 12) % 2
        if self.dash_time > 0:
            return "dash", min(3, int((cfg.DASH_DURATION - self.dash_time) * 25))
        if self.combo >= 0:
            frame = min(5, int(self.attack_time / cfg.SWORD_DURATION[self.combo] * 6))
            return "attack_sword", self.combo * 6 + frame
        if self.cast_time > 0:
            return "cast_chi", min(3, int((cfg.CHI_INTERVAL - self.cast_time) * 20))
        if not self.on_ground:
            return "jump", 0 if self.velocity.y < -65 else (1 if self.velocity.y < 65 else 2)
        if self.landing_time > 0:
            return "jump", 3
        return ("run", int(self.age * 12) % 8) if abs(self.velocity.x) > 1 else ("idle", int(self.age * 8) % 6)

    def draw(self, surface, camera, debug=False):
        state, index = self.animation()
        key = f"yun.{state}"
        if state == "dash" and not self.assets.is_real(key):
            key = "yun.run"
        frame = self.assets.image(key, index, facing=self.facing)
        if self.hurt_time > .09:
            frame = frame.copy()
            frame.fill((255, 170, 150), special_flags=pygame.BLEND_RGB_ADD)
        anchor_x = cfg.PLAYER_ANCHOR[0] if self.facing > 0 else cfg.PLAYER_FRAME[0] - cfg.PLAYER_ANCHOR[0]
        x, y = camera.point((self.rect.centerx - anchor_x, self.rect.bottom - cfg.PLAYER_ANCHOR[1]))
        if self.invulnerable <= 0 or int(self.age * 20) % 2 == 0 or self.dash_time > 0:
            surface.blit(frame, (x, y))
        if self.combo >= 0 and not self.assets.is_real("yun.attack_sword"):
            progress = self.attack_time / cfg.SWORD_DURATION[self.combo]
            if .20 <= progress <= .80:
                fx = self.assets.image("fx.sword", min(5, int(progress * 6)), facing=self.facing)
                origin_x = self.rect.right - 4 if self.facing > 0 else self.rect.left - 60
                surface.blit(fx, camera.point((origin_x, self.rect.bottom - 44)))
        if debug:
            pygame.draw.rect(surface, (118, 193, 255), (x, y, 64, 64), 1)
            pygame.draw.rect(surface, (88, 255, 155), camera.rect(self.rect), 1)
            pygame.draw.circle(surface, (255, 236, 137), camera.point(self.rect.midbottom), 2)
            if self.attack_rect:
                pygame.draw.rect(surface, (255, 106, 100), camera.rect(self.attack_rect), 1)
