"""Fortress route, seal puzzle, throne cinematics, and Lian rescue."""
import copy
import math

import pygame

import fortress_balance as balance
import settings as cfg
from combat import Projectile
from enemies import BasicEnemy
from level_data import FORTRESS_DEFINITION
from levels import Level, TutorialHint
from tiger_boss import SpiritTiger


_SEAL_COLORS = {
    "rabbit": (116, 228, 185),
    "dragon": (244, 139, 75),
    "tiger": (222, 107, 182),
}
_MASTER_POSITIONS = (8176, 8384, 8592)
_MASTER_NAMES = ("mei", "shen", "bao")


class FortressSeal:
    is_enemy = False

    def __init__(self, world, name, feet):
        self.world = world
        self.name = name
        self.rect = pygame.Rect(0, 0, 28, 48)
        self.rect.midbottom = feet
        self.active = False
        self.last_hit = None

    @property
    def alive(self):
        return not self.active

    def receive_hit(self, damage, source_x, **kwargs):
        self.last_hit = "immune"
        if self.active:
            return False
        if self.world.activate_seal(self):
            self.last_hit = "damage"
            return True
        self.last_hit = "block"
        return False

    def draw(self, surface, camera, time):
        x, y = camera.point((self.rect.centerx, self.rect.bottom))
        color = _SEAL_COLORS[self.name]
        pygame.draw.rect(surface, (28, 26, 34), (x - 15, y - 48, 30, 48))
        pygame.draw.rect(surface, (143, 111, 73), (x - 13, y - 46, 26, 44), 2)
        pygame.draw.polygon(surface, (75, 58, 52),
                            ((x - 15, y - 48), (x, y - 60), (x + 15, y - 48)))
        glow = 115 if self.active else round(155 + 45 * math.sin(time * 3))
        pygame.draw.circle(surface, color, (x, y - 30), 7 if self.active else 6, 2)
        pygame.draw.circle(surface, (*color, glow), (x, y - 30), 11, 1)
        if self.active:
            pygame.draw.line(surface, color, (x - 5, y - 30), (x + 5, y - 30), 2)


class FortressLevel(Level):
    supports_interact = True
    SEAL_RADIUS = 88
    INTERACT_RADIUS = 72

    def __init__(self, assets, progression=None, *, max_health=cfg.PLAYER_HEALTH):
        super().__init__(assets, progression, FORTRESS_DEFINITION, max_health=max_health)
        self.seals = [FortressSeal(self, name, feet) for name, feet in balance.SEALS]
        self.seal_index = 0
        self.puzzle_gate_open = False
        self.prison_gate_open = False
        self.key_available = False
        self.key_collected = False
        self.lian_rescued = False
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.boss_intro_started = False
        self.boss_defeat_started = False
        self.player_x = FORTRESS_DEFINITION.spawn[0]
        self.traps = [
            dict(kind=kind, x=x, y=y, warning=warning, active_time=active_time,
                 interval=interval, age=index * .47, was_active=False, fired=False,
                 warning_phase=False)
            for index, (kind, x, y, warning, active_time, interval)
            in enumerate(balance.TRAPS)
        ]
        self.checkpoint_state = self._fortress_snapshot()

    def _make_encounters(self):
        self.bamboos = []
        self.enemies = [
            BasicEnemy(
                self.assets, kind, feet, squad, common=self.balance.COMMON,
                soldier=self.balance.SOLDIER, archer=self.balance.ARCHER,
                profile=self.balance.DRAGON_KNIGHT if kind == "dragon_knight" else None,
            )
            for kind, feet, squad in self.balance.ENCOUNTERS
        ]
        self.guardian = SpiritTiger(
            self.assets, (self.balance.LEVEL["boss_x"], cfg.GROUND_Y),
            (self.balance.LEVEL["arena_left"], self.balance.LEVEL["arena_right"]),
        )
        self.enemies.append(self.guardian)
        for index, enemy in enumerate(self.enemies):
            enemy.material_emitter = f"enemy.{index}"

    @property
    def cinematic(self):
        return self.cinematic_state is not None

    def start_cinematic(self, state, message):
        self.cinematic_state = state
        self.cinematic_time = 0.0
        self.message = message
        self.message_time = 20.0

    def _focus_cinematic_camera(self, player):
        state = self.cinematic_state
        if state in ("masters", "transformation", "tiger_appears"):
            left = player.rect.centerx - 48
        elif state in ("tiger_falls", "masters_fall"):
            left = self.balance.LEVEL["boss_x"] - 120
        elif state == "rescue":
            center = (self.balance.LEVEL["lian_x"] + player.rect.centerx) / 2
            left = center - cfg.INTERNAL_WIDTH / 2
        else:
            return
        self.camera.x = max(0, min(self.width - cfg.INTERNAL_WIDTH, round(left)))

    def _start_boss_intro(self):
        self.boss_intro_started = True
        self.combat_projectiles_clear = True
        self.start_cinematic(
            "masters",
            "Mei, Shen y Bao te cierran el paso. «La fortaleza no verá otro amanecer».",
        )
        self.assets.music("boss")

    def _finish_boss_intro(self):
        self.guardian.appear()
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.message = "¡El Tigre Espiritual ha despertado! Esquiva sus señales y ataca durante la recuperación."
        self.message_time = 5.0
        self.assets.play("tiger_roar")

    def _start_boss_defeat(self):
        self.boss_defeat_started = True
        self.start_cinematic("tiger_falls", "La bestia se disuelve; las tres figuras vuelven a su forma humana.")
        self.combat_projectiles_clear = True
        self.assets.music("fortress")

    def _finish_boss_defeat(self):
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.key_available = True
        self.message = "La llave imperial yace junto a los maestros. Acércate y pulsa E."
        self.message_time = 7.0
        self.assets.play("pickup")

    def _finish_rescue(self):
        self.prison_gate_open = True
        self.lian_rescued = True
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.message = "Lian está libre. ¡Escapen juntos por la salida!"
        self.message_time = 6.0
        self.assets.play("restore")

    def skip_cinematic(self):
        if self.cinematic_state in ("masters", "transformation", "tiger_appears"):
            self._finish_boss_intro()
        elif self.cinematic_state in ("tiger_falls", "masters_fall"):
            self._finish_boss_defeat()
        elif self.cinematic_state == "rescue":
            self._finish_rescue()

    def update_cinematic(self, dt):
        self.cinematic_time += dt
        if self.cinematic_state == "masters" and self.cinematic_time >= 2.2:
            self.start_cinematic("transformation", "Los tres maestros canalizan su poder en una sola forma.")
        elif self.cinematic_state == "transformation" and self.cinematic_time >= 1.8:
            self.guardian.appear()
            self.start_cinematic("tiger_appears", "El poder de los tres despierta al Tigre Espiritual.")
            self.assets.play("tiger_roar")
        elif self.cinematic_state == "tiger_appears":
            self.guardian.timer += dt
            if self.cinematic_time >= .96:
                self._finish_boss_intro()
        elif self.cinematic_state == "tiger_falls":
            self.guardian.timer += dt
            if self.cinematic_time >= 1.5:
                self.start_cinematic("masters_fall", "La llave de la reja quedó entre los tres maestros.")
        elif self.cinematic_state == "masters_fall" and self.cinematic_time >= 1.2:
            self._finish_boss_defeat()
        elif self.cinematic_state == "rescue" and self.cinematic_time >= 1.5:
            self._finish_rescue()

    def activate_seal(self, seal):
        expected = balance.SEAL_SEQUENCE[self.seal_index]
        if seal.name != expected:
            self.message = "El sello rechaza el golpe. Sigue el orden de la inscripción: liebre, dragón, tigre."
            self.message_time = 3.2
            for item in self.seals:
                item.active = False
            self.seal_index = 0
            return False
        seal.active = True
        self.seal_index += 1
        if self.seal_index == len(balance.SEAL_SEQUENCE):
            self.puzzle_gate_open = True
            self.message = "Los tres sellos responden. La puerta del salón del trono se abre."
            self.message_time = 4.0
            self.assets.play("checkpoint")
        else:
            self.message = f"Sello {self.seal_index}/{len(balance.SEAL_SEQUENCE)} activado. Continúa por las plataformas."
            self.message_time = 2.6
            self.assets.play("pickup")
        return True

    def interact(self, player):
        if self.cinematic or player.health <= 0:
            return
        x = player.rect.centerx
        key_x = self.balance.LEVEL["boss_x"]
        if (self.key_available and not self.key_collected
                and abs(x - key_x) <= self.INTERACT_RADIUS):
            self.key_collected = True
            self.message = "Llave imperial obtenida. Úsala en la reja junto a Lian."
            self.message_time = 4.0
            self.assets.play("pickup")
        elif (self.key_collected and not self.prison_gate_open
              and abs(x - self.balance.LEVEL["prison_gate_x"]) <= self.INTERACT_RADIUS):
            self.prison_gate_open = True
            self.start_cinematic("rescue", "Yun abre la reja y corre a liberar a Lian.")
        elif not self.key_collected and abs(x - self.balance.LEVEL["prison_gate_x"]) <= self.INTERACT_RADIUS:
            self.message = "La reja está cerrada. La llave debe estar con el Tigre."
            self.message_time = 3.0
        elif self.prison_gate_open and not self.lian_rescued:
            self._finish_rescue()

    def spawn_tiger_wave(self, x, y, direction):
        speed = cfg.BOSS_SETTINGS["wave_speed"] * direction
        self._active_combat.projectiles.append(
            Projectile(pygame.Vector2(x, y), pygame.Vector2(speed, 0),
                       "enemy", 1, "wave", 2.8)
        )

    def obstacle_solids(self):
        solids = []
        if not self.puzzle_gate_open:
            solids.append(pygame.Rect(self.balance.LEVEL["puzzle_gate_x"], 128, 18, 192))
        if not self.prison_gate_open:
            solids.append(pygame.Rect(self.balance.LEVEL["prison_gate_x"], 128, 18, 192))
        return solids

    def projectile_solids(self):
        return self.ground + self.covers + self.obstacle_solids()

    def damageable_targets(self):
        return self.seals + self.enemies

    def claim_attack(self, enemy):
        if enemy is self.guardian or enemy.squad is None:
            return True
        if self.squad_cooldowns.get(enemy.squad, 0) > 0:
            return False
        attacking = sum(
            other is not enemy and other.alive and other.state in ("prepare", "strike")
            for other in self.enemies if not getattr(other, "is_guardian", False)
        )
        if attacking >= self.balance.COMMON["max_attackers"]:
            return False
        self.squad_cooldowns[enemy.squad] = self.balance.COMMON["attack_stagger"]
        return True

    def release_attack(self, enemy):
        if enemy.squad is not None:
            self.squad_cooldowns[enemy.squad] = self.balance.COMMON["squad_cooldown"]

    def _update_traps(self, dt, player, combat):
        for trap in self.traps:
            trap["age"] = (trap["age"] + dt) % trap["interval"]
            cycle_time = trap["warning"] + trap["active_time"]
            warning_phase = trap["age"] < trap["warning"]
            active = trap["warning"] <= trap["age"] < cycle_time
            x, y = trap["x"], trap["y"]
            if trap["kind"] == "spikes":
                hitbox = pygame.Rect(x - 15, y - 25, 30, 25)
                if active and hitbox.colliderect(player.rect):
                    combat.damage_player(player, 1, x)
            elif active and not trap["fired"]:
                direction = 1 if x < player.rect.centerx else -1
                origin = pygame.Vector2(x, y - 12)
                velocity = pygame.Vector2(direction * self.balance.COMMON["arrow_speed"], 0)
                combat.projectiles.append(
                    Projectile(origin, velocity, "enemy", 1, "arrow", 2.4))
                trap["fired"] = True
            if trap["age"] < dt:
                trap["fired"] = False
            trap["was_active"] = active
            trap["warning_phase"] = warning_phase

    def _fortress_snapshot(self):
        return dict(
            enemies=[copy.deepcopy({key: value for key, value in vars(enemy).items()
                                    if key != "assets"}) for enemy in self.enemies],
            progression=self.progression.snapshot(),
            pickups=copy.deepcopy(self.pickups),
            checkpoint_index=self.checkpoint_index,
            checkpoint_feet=self.checkpoint_feet,
            seal_index=self.seal_index,
            seals=[seal.active for seal in self.seals],
            puzzle_gate_open=self.puzzle_gate_open,
            key_available=self.key_available,
            key_collected=self.key_collected,
            prison_gate_open=self.prison_gate_open,
            lian_rescued=self.lian_rescued,
            supplies_collected=self.supplies_collected,
            emitted_rewards=self.emitted_rewards.copy(),
            material_tip=self.material_tip_seen,
            boss_intro_started=self.boss_intro_started,
            boss_defeat_started=self.boss_defeat_started,
            max_health=self.entry_max_health,
            squad_cooldowns=self.squad_cooldowns.copy(),
        )

    def restart(self, player, combat):
        state = copy.deepcopy(self.checkpoint_state)
        self.progression.restore(state["progression"])
        player.progression = self.progression
        self._make_encounters()
        for enemy, saved in zip(self.enemies, state["enemies"]):
            enemy.__dict__.update(saved)
        self.pickups = copy.deepcopy(state["pickups"])
        self.emitted_rewards = state["emitted_rewards"].copy()
        self.pickup_notices.clear()
        self.material_tip_seen = state["material_tip"]
        self.checkpoint_index = state["checkpoint_index"]
        self.checkpoint_feet = state["checkpoint_feet"]
        self.seal_index = state["seal_index"]
        for seal, active in zip(self.seals, state["seals"]):
            seal.active = active
        for key in ("puzzle_gate_open", "key_available", "key_collected",
                    "prison_gate_open", "lian_rescued", "supplies_collected",
                    "boss_intro_started", "boss_defeat_started"):
            setattr(self, key, state[key])
        self.squad_cooldowns = state["squad_cooldowns"].copy()
        self.entry_max_health = state["max_health"]
        player.restore(self.checkpoint_feet)
        player.max_health = player.health = state["max_health"]
        player.chi = cfg.CHI_MAX
        combat.reset()
        self.finished = self.outro_skipped = False
        self.restoration_age = -1.0
        self.combat_projectiles_clear = False
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.message = ("El farol guarda la ruta hacia la sala del trono."
                        if self.checkpoint_index else self.balance.INTRO)
        self.message_time = 4.0
        self.time = self.banner_age = 0.0
        self.kills = sum(not enemy.alive for enemy in self.enemies)
        self.hints.clear()
        self.traps = [
            dict(kind=kind, x=x, y=y, warning=warning, active_time=active_time,
                 interval=interval, age=index * .47, was_active=False,
                 fired=False, warning_phase=False)
            for index, (kind, x, y, warning, active_time, interval)
            in enumerate(balance.TRAPS)
        ]
        self.camera.follow(player, 0, immediate=True)
        self.assets.music("fortress")

    def skip_intro(self):
        if self.finished:
            self.outro_skipped = True
        self.message_time = 0.0
        self.intro_skipped = True

    def lesson(self, player):
        x = player.rect.centerx
        for left, right, _, title in self.balance.STAGES:
            if left <= x < right:
                return title, self.balance.INTRO
        return self.balance.STAGES[-1][3], self.balance.INTRO

    def _update_guidance(self, player):
        self.hints.clear()
        if self.cinematic:
            return
        x = player.rect.centerx
        hint = None
        seal = next((item for item in self.seals
                     if item.alive and abs(item.rect.centerx - x) < 112), None)
        if seal:
            hint = TutorialHint("J", f"Activa el sello {seal.name.upper()}", seal.rect.midtop, 1.0)
        elif self.key_available and not self.key_collected:
            hint = TutorialHint("E", "Recoge la llave junto a los maestros", (self.guardian.rect.centerx, 240), 1.0)
        elif self.key_collected and not self.prison_gate_open:
            hint = TutorialHint("E", "Abre la reja y libera a Lian", (self.balance.LEVEL["prison_gate_x"], 230), 1.0)
        elif self.lian_rescued:
            hint = TutorialHint("A/D", "Escapa de la fortaleza con Lian →",
                                (self.balance.LEVEL["exit_x"], 238), 1.0)
        elif self.guardian.active and self.guardian.alive:
            if self.guardian.state == "telegraph":
                action = "¡Esquiva! " + self.guardian.move_name.upper()
                key = "SHIFT"
            elif self.guardian.vulnerable:
                action, key = "Ataca durante la recuperación", "J"
            else:
                action, key = "Espera la señal; devuelve el ataque con J", "J"
            hint = TutorialHint(key, action, (self.guardian.rect.centerx, self.guardian.rect.top - 24), 1.0)
        elif not self.puzzle_gate_open:
            hint = TutorialHint("J", "Sigue el orden de sellos de la inscripción",
                                (x, player.rect.top - 24), 1.0)
        if hint:
            self.hints["fortress"] = hint

    def update(self, dt, player, combat):
        self.time += dt
        self.banner_age += dt
        self.message_time = max(0, self.message_time - dt)
        self.checkpoint_burst_age += dt
        self.player_x = player.rect.centerx
        if self.cinematic:
            self._focus_cinematic_camera(player)
        else:
            self.camera.follow(player, dt)
        self._active_combat = combat
        if getattr(self, "combat_projectiles_clear", False):
            combat.projectiles.clear()
            self.combat_projectiles_clear = False
        if self.cinematic:
            self.update_cinematic(dt)
            if self.cinematic_state is None:
                self._update_guidance(player)
            return
        if self.finished:
            return
        if self.guardian.state == "death" and not self.boss_defeat_started:
            self._start_boss_defeat()
            return
        if player.health <= 0:
            return
        live_troops = [enemy for enemy in self.enemies
                       if enemy is not self.guardian and enemy.alive]
        nearest = min(live_troops,
                      key=lambda enemy: abs(enemy.rect.centerx - player.rect.centerx),
                      default=None)
        self.active_squad = nearest.squad if nearest else None
        for enemy in live_troops:
            enemy.update(dt, self, player, combat)
        self.update_materials(player)
        if self.guardian.active and self.guardian.alive:
            self.guardian.update(dt, self, player, combat)
        self.kills = sum(not enemy.alive for enemy in self.enemies)
        self._update_traps(dt, player, combat)
        if not self.supplies_collected and player.rect.colliderect(self.supplies_rect):
            self.supplies_collected = True
            player.health = min(player.max_health, player.health + self.balance.SUPPLIES_HEALTH)
            player.chi = min(cfg.CHI_MAX, player.chi + self.balance.SUPPLIES_CHI)
            self.message, self.message_time = "Provisiones imperiales: vida y Chi restaurados.", 3.0
            combat.burst(self.supplies_rect.center, "restore", 14)
            self.assets.play("pickup")
        for index, checkpoint_x in enumerate(self.balance.CHECKPOINTS, 1):
            trigger = pygame.Rect(checkpoint_x - 20, 264, 40, 56)
            if (self.checkpoint_index < index and player.on_ground
                    and trigger.colliderect(player.rect)):
                self.checkpoint_index = index
                self.checkpoint_trigger = trigger
                self.checkpoint_feet = (checkpoint_x, cfg.GROUND_Y)
                self.checkpoint_burst_age = 0.0
                player.health, player.chi = player.max_health, cfg.CHI_MAX
                self._fortress_snapshot_at_checkpoint(player)
                self.message, self.message_time = "Farol imperial activado. Vida y Chi restaurados.", 3.5
                self.assets.play("checkpoint")
        if not self.boss_intro_started and player.rect.centerx >= self.balance.LEVEL["throne_trigger_x"]:
            self._start_boss_intro()
            self._focus_cinematic_camera(player)
            return
        if self.lian_rescued and player.rect.centerx >= self.balance.LEVEL["exit_x"] - 24:
            self.finished = True
            self.restoration_age = 0.0
            self.message = self.definition.exit_message
            self.message_time = 8.0
            self.assets.play("restore")
        if player.health > 0:
            self._update_guidance(player)

    def draw_background(self, surface):
        super().draw_background(surface)
        left = self.balance.LEVEL["throne_trigger_x"]
        right = self.balance.LEVEL["width"]
        view = self.camera.view
        if view.right <= left:
            return
        rect = pygame.Rect(max(left, view.left), 24, min(right, view.right) - max(left, view.left), 296)
        rect = self.camera.rect(rect)
        pygame.draw.rect(surface, (47, 22, 27), rect)
        pygame.draw.rect(surface, (76, 33, 35), rect, 8)
        for x in range(max(left + 48, view.left), min(right, view.right), 160):
            px, py = self.camera.point((x, 32))
            pygame.draw.rect(surface, (88, 39, 38), (px, py, 22, 282))
            pygame.draw.rect(surface, (183, 122, 64), (px + 18, py, 4, 282))
            pygame.draw.rect(surface, (35, 29, 34), (px + 46, py + 30, 56, 88))
            for wy in range(py + 36, py + 108, 12):
                pygame.draw.line(surface, (193, 149, 99), (px + 46, wy), (px + 102, wy), 2)
            for wx in range(px + 50, px + 102, 14):
                pygame.draw.line(surface, (193, 149, 99), (wx, py + 30), (wx, py + 118), 2)
        for x in (left + 64, right - 80):
            px, py = self.camera.point((x, 318))
            pygame.draw.rect(surface, (28, 23, 28), (px, py - 250, 38, 250))
            pygame.draw.rect(surface, (168, 115, 59), (px + 4, py - 250, 5, 250))
            pygame.draw.rect(surface, (100, 42, 37), (px - 8, py - 258, 54, 14))

    def _draw_terrain(self, surface):
        tiles_key = "tiles.fortress"
        real_tiles = self.assets.is_real(tiles_key)
        visible = self.camera.view
        for solid in self.ground + self.platforms:
            if not visible.colliderect(solid):
                continue
            start_x = max(solid.left, int(self.camera.x) // 16 * 16)
            end_x = min(solid.right, int(self.camera.x) + cfg.INTERNAL_WIDTH + 16)
            for y in range(solid.top, solid.bottom, 16):
                for x in range(start_x, end_x, 16):
                    if real_tiles:
                        index = 4 if solid in self.platforms else (
                            5 if y == solid.top else 9
                        ) + ((x // 16 + y // 16) % 4)
                    else:
                        index = 4 if solid in self.platforms else (5 if y == solid.top else 9)
                    surface.blit(self.assets.image(tiles_key, index), self.camera.point((x, y)))

    def _draw_gate(self, surface, x, label, opened):
        px, py = self.camera.point((x, cfg.GROUND_Y))
        width, top = 36, 124
        color = (92, 176, 128) if opened else (183, 94, 58)
        pygame.draw.rect(surface, (36, 26, 29), (px - width // 2, py - top, width, top))
        pygame.draw.rect(surface, (167, 120, 71), (px - width // 2, py - top, width, top), 3)
        if opened:
            for bar_x in range(px - 13, px - 2, 9):
                pygame.draw.line(surface, color, (bar_x, py - top + 8),
                                 (bar_x + 8, py - 4), 3)
        else:
            for bar_x in range(px - 13, px + 14, 9):
                pygame.draw.line(surface, color, (bar_x, py - top + 5), (bar_x, py - 2), 3)
        if not opened:
            pygame.draw.rect(surface, (236, 192, 106), (px - 5, py - 69, 10, 15), 2)
        if label:
            pygame.draw.line(surface, color, (px - 18, py - top), (px + 18, py - top), 4)

    def _draw_throne(self, surface):
        x, y = self.camera.point((self.balance.LEVEL["throne_x"], 320))
        pygame.draw.rect(surface, (62, 31, 33), (x - 50, y - 104, 100, 104))
        pygame.draw.rect(surface, (187, 129, 59), (x - 50, y - 104, 100, 104), 4)
        pygame.draw.rect(surface, (104, 49, 40), (x - 37, y - 87, 74, 84))
        pygame.draw.rect(surface, (217, 171, 92), (x - 26, y - 74, 52, 60), 3)
        pygame.draw.polygon(surface, (208, 155, 74),
                            ((x - 54, y - 101), (x - 38, y - 132), (x - 19, y - 101),
                             (x, y - 139), (x + 18, y - 101), (x + 39, y - 132),
                             (x + 55, y - 101)))
        pygame.draw.rect(surface, (143, 91, 47), (x - 68, y - 10, 136, 10))
        pygame.draw.rect(surface, (212, 169, 91), (x - 78, y - 18, 156, 8))

    def _draw_lian(self, surface, x, tied):
        px, py = self.camera.point((x, cfg.GROUND_Y))
        pygame.draw.ellipse(surface, (18, 17, 21), (px - 13, py - 9, 26, 8))
        pygame.draw.polygon(surface, (152, 49, 60),
                            ((px - 12, py - 43), (px + 11, py - 43),
                             (px + 20, py - 4), (px - 19, py - 4)))
        pygame.draw.polygon(surface, (234, 213, 176),
                            ((px - 5, py - 42), (px + 4, py - 42),
                             (px + 8, py - 12), (px - 10, py - 12)))
        pygame.draw.ellipse(surface, (226, 190, 151), (px - 9, py - 61, 18, 20))
        pygame.draw.ellipse(surface, (37, 28, 30), (px - 12, py - 66, 24, 18))
        pygame.draw.rect(surface, (40, 28, 32), (px - 12, py - 54, 5, 17))
        pygame.draw.line(surface, (200, 46, 56), (px + 7, py - 58), (px + 23, py - 48), 3)
        pygame.draw.circle(surface, (239, 199, 100), (px + 5, py - 52), 3)
        if tied:
            pygame.draw.line(surface, (181, 152, 98), (px - 16, py - 37), (px + 16, py - 37), 3)
            pygame.draw.line(surface, (181, 152, 98), (px - 13, py - 36), (px - 7, py - 19), 2)
            pygame.draw.line(surface, (181, 152, 98), (px + 13, py - 36), (px + 7, py - 19), 2)

    def _draw_masters(self, surface, fallen=False):
        for index, (name, x) in enumerate(zip(_MASTER_NAMES, _MASTER_POSITIONS)):
            image = self.assets.image(f"boss.{name}", 0, "idle")
            if fallen:
                image = pygame.transform.rotate(image, 90 if index % 2 == 0 else -90)
            point = self.camera.point((x - image.get_width() // 2,
                                       cfg.GROUND_Y - image.get_height() + (12 if fallen else 0)))
            surface.blit(image, point)

    def _draw_traps(self, surface):
        for trap in self.traps:
            if abs(trap["x"] - self.camera.x) > cfg.INTERNAL_WIDTH + 64:
                continue
            if trap["kind"] == "spikes":
                index = 2 if trap["was_active"] else (1 if trap["warning_phase"] else 0)
                frame = self.assets.image("trap.spikes", index)
                surface.blit(frame, self.camera.point((trap["x"] - 16, trap["y"] - 32)))
            else:
                frame = self.assets.image("trap.launcher", 2 if trap["was_active"] else 0)
                surface.blit(frame, self.camera.point((trap["x"] - 16, trap["y"] - 20)))
            if trap["warning_phase"]:
                x, y = self.camera.point((trap["x"], trap["y"] - 44))
                pygame.draw.polygon(surface, (255, 207, 113),
                                    ((x, y - 5), (x + 5, y), (x, y + 5), (x - 5, y)))

    def _draw_key(self, surface):
        x, y = self.camera.point((self.balance.LEVEL["boss_x"], cfg.GROUND_Y - 28))
        y += round(math.sin(self.time * 4) * 3)
        pygame.draw.circle(surface, (255, 216, 111), (x, y), 8, 2)
        pygame.draw.line(surface, (255, 216, 111), (x + 7, y), (x + 21, y), 3)
        pygame.draw.line(surface, (255, 216, 111), (x + 16, y), (x + 16, y + 6), 2)
        pygame.draw.line(surface, (255, 216, 111), (x + 21, y), (x + 21, y + 5), 2)

    def _draw_cinematic(self, surface):
        if self.cinematic_state in ("masters", "transformation"):
            self._draw_masters(surface)
            if self.cinematic_state == "transformation":
                for index, x in enumerate(_MASTER_POSITIONS):
                    px, py = self.camera.point((x, 276))
                    radius = 20 + round(5 * math.sin(self.cinematic_time * 7 + index))
                    pygame.draw.circle(surface, (177, 80, 219), (px, py), radius, 2)
                    pygame.draw.circle(surface, (246, 187, 99), (px, py), radius + 7, 1)
        elif self.cinematic_state == "tiger_appears":
            self.guardian.draw(surface, self.camera)
        elif self.cinematic_state == "tiger_falls":
            self.guardian.draw(surface, self.camera)
        elif self.cinematic_state == "masters_fall":
            self._draw_masters(surface, fallen=True)
            self._draw_key(surface)
        elif self.cinematic_state == "rescue":
            self._draw_throne(surface)
            self._draw_lian(surface, self.balance.LEVEL["lian_x"], False)
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        alpha = round(95 + 24 * math.sin(self.cinematic_time * 2))
        veil.fill((12, 8, 16, alpha))
        surface.blit(veil, (0, 0))

    def draw_world(self, surface, debug=False):
        self._draw_terrain(surface)
        for cover in self.covers:
            if self.camera.view.colliderect(cover):
                x, y = self.camera.point(cover.topleft)
                pygame.draw.rect(surface, (66, 48, 39), (x, y, cover.width, cover.height))
                pygame.draw.rect(surface, (181, 122, 66), (x, y, cover.width, cover.height), 2)
        for index, checkpoint_x in enumerate(self.balance.CHECKPOINTS, 1):
            self._draw_checkpoint(
                surface, (checkpoint_x, cfg.GROUND_Y), index <= self.checkpoint_index,
                index == self.checkpoint_index and index > 0,
            )
        if not self.puzzle_gate_open:
            self._draw_gate(surface, self.balance.LEVEL["puzzle_gate_x"], "SELLOS", False)
        self._draw_gate(surface, self.balance.LEVEL["prison_gate_x"], "LLAVE", self.prison_gate_open)
        self._draw_throne(surface)
        for seal in self.seals:
            if self.camera.view.inflate(60, 60).colliderect(seal.rect):
                seal.draw(surface, self.camera, self.time)
        self._draw_traps(surface)
        if self.key_available and not self.key_collected:
            self._draw_key(surface)
        lian_x = (max(self.balance.LEVEL["lian_x"], self.player_x - 44)
                  if self.lian_rescued else self.balance.LEVEL["lian_x"])
        self._draw_lian(surface, lian_x, not self.lian_rescued)
        if self.cinematic_state in ("masters", "transformation"):
            self._draw_masters(surface)
        elif self.cinematic_state == "masters_fall" or (self.boss_defeat_started and self.key_available):
            self._draw_masters(surface, fallen=True)
        for enemy in self.enemies:
            if self.camera.view.inflate(280, 160).colliderect(enemy.rect):
                enemy.draw(surface, self.camera, debug)
        self._draw_exit(surface)
        if debug:
            for solid in self.ground + self.platforms + self.obstacle_solids():
                pygame.draw.rect(surface, (255, 90, 90), self.camera.rect(solid), 1)
            for seal in self.seals:
                pygame.draw.rect(surface, (230, 240, 150), self.camera.rect(seal.rect), 1)
        if self.cinematic:
            self._draw_cinematic(surface)

    def _draw_exit(self, surface):
        x, y = self.camera.point((self.balance.LEVEL["exit_x"], cfg.GROUND_Y - 72))
        color = (119, 234, 174) if self.lian_rescued else (204, 89, 61)
        pygame.draw.rect(surface, (30, 27, 31), (x - 7, y, 14, 72))
        pygame.draw.rect(surface, color, (x - 15, y - 8, 30, 8))
        pygame.draw.line(surface, color, (x, y), (x, y + 65), 2)

    def draw_foreground(self, surface):
        super().draw_foreground(surface)
        for index in range(8):
            phase = (self.time * .24 + index / 8) % 1
            x = round((index * 97 + self.time * (7 + index % 3)) % cfg.INTERNAL_WIDTH)
            y = round(90 + phase * 260)
            alpha = round(210 * (1 - phase))
            ember = pygame.Surface((3, 3), pygame.SRCALPHA)
            ember.fill((255, 139, 72, alpha))
            surface.blit(ember, (x, y))

    def _fortress_snapshot_at_checkpoint(self, player):
        self.checkpoint_state = self._fortress_snapshot()
        self.entry_max_health = player.max_health
        self.checkpoint_state["max_health"] = player.max_health

