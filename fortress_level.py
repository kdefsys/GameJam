"""Fortress route, seal puzzle, throne cinematics, and Lian rescue."""
import copy
import math

import pygame

import fortress_balance as balance
import settings as cfg
from assets_loader import CATALOG, ui_font
from combat import Projectile
from enemies import BasicEnemy
from level_data import FORTRESS_DEFINITION
from levels import Level, TutorialHint
from throne_encounter import ThroneEncounter, ease, progress
from tiger_boss import SpiritTiger


class FortressSeal:
    def __init__(self, world, name, feet):
        self.assets = world.assets
        self.name = name
        self.index = balance.SEAL_SEQUENCE.index(name)
        self.rect = pygame.Rect(0, 0, 28, 48)
        self.rect.midbottom = feet
        self.active = False
        font = ui_font(12, root=self.assets.root)
        self.label = font.render(f"{self.index + 1}  {balance.SEAL_NAMES[name]}", True, (247, 224, 174))

    @property
    def alive(self):
        return not self.active

    def draw(self, surface, camera):
        x, y = camera.point((self.rect.centerx, self.rect.bottom))
        frame = self.assets.image("fortress.seal", self.index + (3 if self.active else 0))
        surface.blit(frame, (x - 28, y - 72))
        plaque = self.assets.image("fortress.seal_plaque")
        surface.blit(plaque, plaque.get_rect(midbottom=(x, y - 58)))
        surface.blit(self.label, self.label.get_rect(center=(x, y - 67)))


class FortressLevel(Level):
    supports_interact = True
    SEAL_RADIUS = 48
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
        self.throne = None
        self.fusion_complete = False
        self.boss_defeat_started = False
        self.key_x = balance.LEVEL["boss_x"]
        self.lian_x = float(balance.LIAN_X)
        self.lian_stride = 0.0
        self.lian_moving = False
        self.lian_facing = -1
        self.traps = self._make_traps()
        self.checkpoint_state = self._fortress_snapshot()
        self.veil = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        self.boss_intro_seen = False
        self.fallen_masters = []
        for name, angle in zip(balance.MASTERS, (90, -90, 90)):
            image = pygame.transform.rotate(assets.image(f"boss.{name}", 0, "hurt"), angle)
            self.fallen_masters.append(image.subsurface(image.get_bounding_rect()))
        for key in ("tiles.fortress", "prop.checkpoint", "trap.spikes", "trap.launcher",
                    "projectile.wave", "projectile.arrow", "projectile.chi", "fx.hit", "fx.rabbit"):
            assets.is_real(key)
        for key in CATALOG:
            if key.startswith(("fortress.", "bg.fortress.", "yun.", "enemy.", "boss.", "material.")):
                assets.is_real(key)

    def _make_traps(self):
        return [
            dict(kind=kind, x=x, y=y, warning=warning, active_time=active_time,
                 interval=interval, direction=direction, age=0.0, armed=False,
                 was_active=False, warning_phase=False)
            for kind, x, y, warning, active_time, interval, direction in balance.TRAPS
        ]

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
        self.hints.clear()
        self.message = message
        self.message_time = 20.0

    def _focus_cinematic_camera(self, player, dt):
        state = self.cinematic_state
        subjects = [player.rect.centerx]
        if state == "fusion":
            center = self.throne.center
            subjects.extend((center - 136, center + 136))
        elif state in ("tiger_falls", "masters_fall"):
            subjects.append(self.guardian.rect.centerx)
        elif state == "rescue":
            subjects.append(self.lian_x)
        else:
            return
        self._focus_camera(subjects, dt)

    def _focus_camera(self, subjects, dt):
        target = (min(subjects) + max(subjects) - cfg.INTERNAL_WIDTH) / 2
        delta = (target - self.camera.x) * min(1, dt * 7)
        self.camera.x = max(0, min(self.width - cfg.INTERNAL_WIDTH, self.camera.x + delta))

    def _start_throne_bout(self, player, combat):
        if self.checkpoint_index < len(balance.CHECKPOINTS):
            self.checkpoint_index = len(balance.CHECKPOINTS)
            self.checkpoint_feet = (balance.CHECKPOINTS[-1], cfg.GROUND_Y)
            self.checkpoint_trigger = pygame.Rect(self.checkpoint_feet[0] - 20, 264, 40, 56)
            self._fortress_snapshot_at_checkpoint(player)
        self.boss_intro_started = True
        combat.projectiles.clear()
        self.throne = ThroneEncounter(self.assets, self.guardian.rect.centerx)
        self.message_time = 0.0

    def _start_fusion(self, player, combat):
        self.throne.begin_fusion(player, combat)
        self.start_cinematic("fusion", "Los Cuatro Talismanes")

    def _finish_boss_intro(self):
        if self.fusion_complete:
            return
        self.fusion_complete = True
        self.guardian.facing = self.throne.facing
        self.throne.stop_charge()
        self.throne = None
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.guardian.enter_arena()
        self.assets.music("boss")
        if not self.boss_intro_seen:
            self.message = balance.BOSS_GUIDANCE
            self.message_time = 7.0
            self.boss_intro_seen = True

    def _start_boss_defeat(self, combat):
        self.boss_defeat_started = True
        self.key_x = self.guardian.rect.centerx
        self.start_cinematic("tiger_falls", "La bestia se disuelve; las tres figuras vuelven a su forma humana.")
        combat.projectiles.clear()
        self.assets.music("fortress")

    def _finish_boss_defeat(self):
        self.guardian.timer = balance.BOSS["death_duration"]
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.key_available = True
        self.message = "Pulsa E junto a la llave imperial para recogerla."
        self.message_time = 7.0
        self.assets.play("pickup")

    def _finish_rescue(self):
        self.prison_gate_open = True
        self.lian_rescued = True
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.message = "Lian está libre. Ve a la salida con ella."
        self.message_time = 6.0
        self.assets.play("restore")

    def skip_cinematic(self):
        if self.cinematic_state == "fusion":
            self._finish_boss_intro()
        elif self.cinematic_state in ("tiger_falls", "masters_fall"):
            self._finish_boss_defeat()
        elif self.cinematic_state == "rescue":
            self._finish_rescue()

    def update_cinematic(self, dt, player, combat):
        previous = self.cinematic_time
        self.cinematic_time += dt
        if self.cinematic_state == "fusion":
            self.throne.stage_player(dt, self.cinematic_time, player, self, combat)
            self.throne.update_fusion(previous + 1e-9, self.cinematic_time + 1e-9, combat)
            if self.cinematic_time + 1e-9 >= balance.FUSION["duration"]:
                self._finish_boss_intro()
        elif self.cinematic_state == "tiger_falls":
            self.guardian.timer += dt
            if self.cinematic_time >= balance.BOSS["death_duration"]:
                self.start_cinematic("masters_fall", "La llave imperial abre la reja de Lian.")
        elif self.cinematic_state == "masters_fall" and self.cinematic_time >= 1.2:
            self._finish_boss_defeat()
        elif self.cinematic_state == "rescue" and self.cinematic_time >= 1.5:
            self._finish_rescue()

    def activate_seal(self, seal):
        if seal.active or self.puzzle_gate_open:
            return False
        expected = balance.SEAL_SEQUENCE[self.seal_index]
        if seal.name != expected:
            self.message = f"Activa primero el sello del {balance.SEAL_NAMES[expected]}."
            self.message_time = 3.2
            self.assets.play("block")
            return False
        seal.active = True
        self.seal_index += 1
        if self.seal_index == len(balance.SEAL_SEQUENCE):
            self.puzzle_gate_open = True
            self.message = "Se abrió el salón del trono."
            self.message_time = 4.0
            self.assets.play("checkpoint")
        else:
            following = balance.SEAL_SEQUENCE[self.seal_index]
            self.message = f"{balance.SEAL_NAMES[seal.name]} activado. Activa el sello del {balance.SEAL_NAMES[following]}."
            self.message_time = 3.0
            self.assets.play("pickup")
        return True

    def interact(self, player):
        if self.cinematic or player.health <= 0:
            return
        x = player.rect.centerx
        seal = next((item for item in self.seals if item.alive
                     and item.rect.inflate(self.SEAL_RADIUS * 2, 4).colliderect(player.rect)), None)
        if seal:
            self.activate_seal(seal)
            return
        if (self.key_available and not self.key_collected
                and abs(x - self.key_x) <= self.INTERACT_RADIUS and player.rect.bottom >= 282):
            self.key_collected = True
            self.message = "Llave obtenida. Abre la reja de Lian con E."
            self.message_time = 4.0
            self.assets.play("pickup")
        elif (self.key_collected and not self.prison_gate_open
              and abs(x - self.balance.LEVEL["prison_gate_x"]) <= self.INTERACT_RADIUS
              and player.rect.bottom >= 282):
            self.start_cinematic("rescue", "Yun abre la reja. Lian se pone de pie.")
        elif not self.key_collected and abs(x - self.balance.LEVEL["prison_gate_x"]) <= self.INTERACT_RADIUS:
            self.message = "Derrota al Tigre para conseguir la llave."
            self.message_time = 3.0

    def spawn_tiger_wave(self, combat, x, y, direction):
        speed = balance.BOSS["wave_speed"] * direction
        combat.projectiles.append(
            Projectile(pygame.Vector2(x, y), pygame.Vector2(speed, 0),
                       "enemy", balance.BOSS["damage"], "wave", balance.BOSS["wave_life"])
        )

    def obstacle_solids(self):
        solids = []
        if not self.puzzle_gate_open:
            solids.append(pygame.Rect(self.balance.LEVEL["puzzle_gate_x"], 128, 18, 192))
        if not self.prison_gate_open:
            solids.append(pygame.Rect(self.balance.LEVEL["prison_gate_x"], 128, 18, 192))
        if self.boss_intro_started and self.guardian.alive:
            left, right = self.throne_bounds()
            solids.extend((pygame.Rect(left - 12, 128, 12, 192),
                           pygame.Rect(right, 128, 12, 192)))
        return solids

    def projectile_solids(self):
        return self.ground + self.covers + self.obstacle_solids()

    def damageable_targets(self):
        targets = self.enemies if self.guardian.active else self.enemies[:-1]
        if self.throne is not None and not self.cinematic:
            return [*targets, *self.throne.masters]
        return targets

    def throne_bounds(self):
        return balance.MASTERS_BOUT["arena"] if self.throne is not None else self.guardian.arena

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
            x, y = trap["x"], trap["y"]
            nearby = abs(x - player.rect.centerx) <= balance.TRAP_RADIUS
            visible = self.camera.view.contains(pygame.Rect(x - 16, y - 32, 32, 32))
            if not (nearby and visible):
                trap.update(armed=False, age=0.0, was_active=False, warning_phase=False)
                continue
            if not trap["armed"] or trap["age"] >= trap["interval"]:
                trap.update(armed=True, age=0.0, was_active=False, warning_phase=True)
                self.assets.play("bow_draw" if trap["direction"] else "trap")
            trap["age"] += dt
            warning_phase = trap["age"] < trap["warning"]
            active = trap["warning"] <= trap["age"] < trap["warning"] + trap["active_time"]
            if trap["kind"] == "spikes":
                hitbox = pygame.Rect(x - 15, y - 25, 30, 25)
                if active and player.invulnerable <= 0 and hitbox.colliderect(player.rect):
                    combat.damage_player(player, 1, x)
            elif active and not trap["was_active"]:
                direction = trap["direction"]
                origin = pygame.Vector2(x + direction * 16, y)
                velocity = pygame.Vector2(direction * self.balance.COMMON["arrow_speed"], 0)
                combat.projectiles.append(
                    Projectile(origin, velocity, "enemy", 1, "arrow", balance.TRAP_ARROW_LIFETIME))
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
            key_x=self.key_x,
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
        if self.throne is not None:
            self.throne.stop_charge()
        self.throne = None
        state = copy.deepcopy(self.checkpoint_state)
        self.progression.restore(state["progression"])
        player.progression = self.progression
        self._make_encounters()
        for enemy, saved in zip(self.enemies, state["enemies"]):
            enemy.__dict__.update(saved)
            if enemy is not self.guardian and enemy.alive:
                enemy.enter("idle")
                enemy.attack_rect = None
                enemy.alerted = False
                enemy.cooldown = max(.35, enemy.cooldown)
        self.pickups = copy.deepcopy(state["pickups"])
        self.emitted_rewards = state["emitted_rewards"].copy()
        self.pickup_notices.clear()
        self.material_tip_seen = state["material_tip"]
        self.checkpoint_index = state["checkpoint_index"]
        self.checkpoint_feet = state["checkpoint_feet"]
        self.checkpoint_trigger = pygame.Rect(self.checkpoint_feet[0] - 20, 264, 40, 56)
        self.seal_index = state["seal_index"]
        for seal, active in zip(self.seals, state["seals"]):
            seal.active = active
        for key in ("puzzle_gate_open", "key_available", "key_collected", "key_x",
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
        self.cinematic_state = None
        self.cinematic_time = 0.0
        self.message = ("El farol guarda la ruta hacia la sala del trono."
                        if self.checkpoint_index else self.balance.INTRO)
        self.message_time = 4.0
        self.time = self.banner_age = 0.0
        self.tutorial_feedback_time = 0.0
        self.kills = sum(not enemy.alive for enemy in self.enemies)
        self.hints.clear()
        self.traps = self._make_traps()
        self.lian_x, self.lian_stride = float(balance.LIAN_X), 0.0
        self.lian_moving, self.lian_facing = False, -1
        self.banner_title = self.lesson(player)[0]
        if self.fusion_complete:
            self.boss_intro_started = True
            self.boss_defeat_started = False
            player.teleport((balance.LEVEL["throne_trigger_x"], cfg.GROUND_Y))
            self.guardian.enter_arena()
            self.message_time = 0.0
        self.camera.follow(player, 0, immediate=True)
        self.assets.music("boss" if self.fusion_complete else "fortress")

    def skip_intro(self):
        if self.finished:
            self.outro_skipped = True
        self.message_time = 0.0
        self.intro_skipped = True

    def lesson(self, player):
        x = player.rect.centerx
        for left, right, _, title in self.balance.STAGES:
            if left <= x < right:
                return title, balance.LESSONS[title]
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
            hint = TutorialHint("E", f"Sello del {balance.SEAL_NAMES[seal.name]}", seal.rect.midtop, 1.0)
        elif self.key_available and not self.key_collected:
            hint = TutorialHint("E", "Recoge la llave imperial", (self.key_x, 250), 1.0)
        elif self.key_collected and not self.prison_gate_open:
            hint = TutorialHint("E", "Abre la reja y libera a Lian", (self.balance.LEVEL["prison_gate_x"], 230), 1.0)
        elif self.lian_rescued:
            hint = TutorialHint("A/D", "Escapa de la fortaleza con Lian →",
                                (self.balance.LEVEL["exit_x"], 238), 1.0)
        elif not self.puzzle_gate_open and abs(x - balance.LEVEL["puzzle_gate_x"]) < 130:
            name = balance.SEAL_NAMES[balance.SEAL_SEQUENCE[self.seal_index]]
            hint = TutorialHint("←", f"Puerta cerrada. Falta el sello del {name}.",
                                (balance.LEVEL["puzzle_gate_x"], 230), 1.0)
        if hint:
            self.hints["fortress"] = hint

    def update(self, dt, player, combat):
        self.time += dt
        self.banner_age += dt
        self.message_time = max(0, self.message_time - dt)
        self.tutorial_feedback_time = max(0, self.tutorial_feedback_time - dt)
        self.checkpoint_burst_age += dt
        if self.cinematic:
            self._focus_cinematic_camera(player, dt)
        elif self.throne is not None:
            self._focus_camera(self.throne_bounds(), dt)
        elif self.guardian.active:
            x = player.rect.centerx
            span = cfg.INTERNAL_WIDTH - cfg.TIGER_FRAME[0]
            boss_x = max(x - span, min(x + span, self.guardian.rect.centerx))
            self._focus_camera((x, boss_x), dt)
        else:
            self.camera.follow(player, dt)
        if self.cinematic:
            if self.cinematic_state == "fusion" and player.health <= 0:
                self.throne.stop_charge()
                return
            self.update_cinematic(dt, player, combat)
            if self.cinematic_state is None:
                self._update_guidance(player)
            return
        if self.finished:
            return
        if player.health <= 0:
            return
        if self.throne is not None:
            complete = self.throne.update_bout(dt, player, combat)
            if complete and player.health > 0:
                self._start_fusion(player, combat)
            return
        if self.guardian.state == "death" and not self.boss_defeat_started:
            self._start_boss_defeat(combat)
            return
        heading = self.lesson(player)[0]
        if heading not in self.seen_headings:
            self.seen_headings.add(heading)
            self.banner_title, self.banner_age = heading, 0.0
        self.squad_cooldowns = {key: max(0, timer - dt)
                                for key, timer in self.squad_cooldowns.items()}
        troops = [enemy for enemy in self.enemies if enemy is not self.guardian]
        nearest = min((enemy for enemy in troops if enemy.alive),
                      key=lambda enemy: abs(enemy.rect.centerx - player.rect.centerx),
                      default=None)
        self.active_squad = nearest.squad if nearest else None
        for enemy in troops:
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
        if (self.puzzle_gate_open and not self.boss_intro_started
                and player.rect.centerx >= self.balance.LEVEL["throne_trigger_x"]):
            self._start_throne_bout(player, combat)
            return
        if self.lian_rescued:
            self._update_lian(dt, player)
        if (self.lian_rescued and self.key_collected and self.puzzle_gate_open and not self.guardian.alive
                and player.rect.centerx >= balance.LEVEL["exit_x"] - 24
                and self.lian_x >= balance.LEVEL["exit_x"] - balance.ESCAPE_DISTANCE):
            self.finished = True
            self.restoration_age = 0.0
            self.message = self.definition.exit_message
            self.message_time = 8.0
            self.assets.play("restore")
        if player.health > 0:
            self._update_guidance(player)

    def _update_lian(self, dt, player):
        target = max(balance.LIAN_X, player.rect.centerx - 36)
        distance = target - self.lian_x
        self.lian_moving = abs(distance) > 1 and player.rect.centerx > balance.LEVEL["prison_gate_x"]
        if self.lian_moving:
            self.lian_facing = 1 if distance > 0 else -1
            movement = min(balance.LIAN_SPEED * dt, abs(distance))
            self.lian_x += self.lian_facing * movement
            self.lian_stride += movement

    def draw_background(self, surface):
        super().draw_background(surface)
        view = self.camera.view
        previous_clip = surface.get_clip()
        for index, (left, right, _, _) in enumerate(balance.STAGES[1:5]):
            if view.left >= right or view.right <= left:
                continue
            surface.set_clip(previous_clip.clip(self.camera.rect(pygame.Rect(left, 32, right - left, 288))))
            start = left + max(0, (view.left - left) // 320) * 320
            frame = self.assets.image("fortress.hall", index)
            for x in range(start, min(view.right + 16, right), 320):
                surface.blit(frame, self.camera.point((x, 32)))
        surface.set_clip(previous_clip)
        for index, (left, _, _, _) in enumerate(balance.STAGES[1:]):
            self._draw_prop(surface, "jamb", (left, 32), min(index, 3))
        for index, (left, _, _, _) in enumerate(balance.STAGES):
            x = left + (304 if index == 0 else 96)
            if self.cinematic_state == "fusion" and index == 4:
                self._draw_fusion_banner(surface, x, index)
            else:
                self._draw_prop(surface, "banner", (x, 90), index)

    def _draw_fusion_banner(self, surface, x, index):
        image = self.assets.image("fortress.banner", index)
        t = self.cinematic_time
        gust = (ease(progress(t, .60, 1.8)) - ease(progress(t, 2.72, 4.0))) * 9
        left, top = self.camera.point((x - 36, 90))
        for y in range(0, image.get_height(), 4):
            shift = round(math.sin(y / 19 - t * 16) * y / image.get_height() * gust)
            surface.blit(image, (left + shift, top + y), (0, y, image.get_width(), 4))

    def _draw_prop(self, surface, name, anchor, index=0, facing=1):
        key = f"fortress.{name}"
        offset_x, offset_y = CATALOG[key].anchor
        width, height = CATALOG[key].frame
        bounds = pygame.Rect(anchor[0] - offset_x, anchor[1] - offset_y, width, height)
        if self.camera.view.colliderect(bounds):
            surface.blit(self.assets.image(key, index, facing=facing), self.camera.point(bounds.topleft))

    def _draw_terrain(self, surface):
        visible = self.camera.view
        tiles = self.assets.frames("tiles.fortress")
        masonry = self.assets.frames("fortress.masonry")
        reflected = self.assets.frames("fortress.masonry", facing=-1)
        gap_starts, gap_ends = zip(*balance.GAPS)
        for solid in self.ground + self.platforms:
            if not visible.colliderect(solid):
                continue
            start = solid.left + max(0, (visible.left - solid.left) // 16) * 16
            end = min(solid.right, visible.right + 16)
            platform = solid in self.platforms
            for y in range(solid.top, solid.bottom, 16):
                for x in range(start, end, 16):
                    variant = ((x * 19 ^ (x // 16) * 127 ^ y * 53) >> 5) % 4
                    point = self.camera.point((x, y))
                    if platform:
                        if x == solid.left:
                            tile = masonry[2]
                        elif x + 16 == solid.right:
                            tile = reflected[2]
                        else:
                            tile = masonry[variant % 2]
                        surface.blit(tile, point)
                        continue
                    top = y == solid.top
                    surface.blit(tiles[(5 if top else 9) + variant], point)
                    if x == solid.left and solid.left in gap_ends:
                        surface.blit(masonry[3 if top else 4], point)
                    elif x + 16 == solid.right and solid.right in gap_starts:
                        surface.blit(reflected[3 if top else 4], point)

    def _draw_gate(self, surface, x, frame):
        self._draw_prop(surface, "gate", (x + 9, cfg.GROUND_Y), frame)

    def _draw_lian(self, surface):
        if self.cinematic_state == "rescue":
            frame = min(4, int(self.cinematic_time * 4))
        elif not self.lian_rescued:
            frame = 0
        elif self.lian_moving:
            frame = 5 + int(self.lian_stride / 8) % 6
        else:
            frame = 4
        self._draw_prop(surface, "lian", (round(self.lian_x), cfg.GROUND_Y),
                        frame, self.lian_facing)
        if self.cinematic_state == "rescue" and self.cinematic_time < .6:
            self._draw_prop(surface, "dust", (round(self.lian_x), cfg.GROUND_Y),
                            int(self.cinematic_time * 6))

    def _draw_fallen_masters(self, surface):
        for image, offset in zip(self.fallen_masters, (-120, -57, 85)):
            x = self.key_x + offset
            point = self.camera.point((x - image.get_width() // 2, cfg.GROUND_Y - image.get_height()))
            surface.blit(image, point)
            if self.cinematic_state == "masters_fall" and self.cinematic_time < .65:
                self._draw_prop(surface, "dust", (x, cfg.GROUND_Y), int(self.cinematic_time * 6))

    def _draw_traps(self, surface):
        for trap in self.traps:
            if not self.camera.view.inflate(272, 0).collidepoint(trap["x"], trap["y"] - 10):
                continue
            index = 2 if trap["was_active"] else (1 if trap["warning_phase"] else 0)
            direction = trap["direction"]
            x, y = self.camera.point((trap["x"], trap["y"]))
            if not direction:
                surface.blit(self.assets.image("trap.spikes", index), (x - 16, y - 32))
            else:
                surface.blit(self.assets.image("trap.launcher", index, facing=direction), (x - 16, y - 16))
            if trap["warning_phase"]:
                progress = min(1.0, trap["age"] / trap["warning"])
                if direction:
                    aim = self.assets.image("fortress.trap_aim", facing=direction)
                    edge = x + direction * 16
                    surface.blit(aim, (edge if direction > 0 else edge - aim.get_width(), y - 4))
                self._draw_prop(surface, "trap_warning", (trap["x"], trap["y"] - 39),
                                int(progress * 6) % 2)
                self._draw_prop(surface, "trap_charge", (trap["x"], trap["y"] - 28))
                charge = self.assets.image("fortress.trap_charge", 1)
                surface.blit(charge, (x - 14, y - 30), (0, 0, round(progress * 28), 4))

    def _draw_key(self, surface):
        y = cfg.GROUND_Y - 22 + round(math.sin(self.time * 4) * 3)
        self._draw_prop(surface, "key", (self.key_x, y), int(self.time * 3) % 2)

    def draw_world(self, surface):
        self._draw_terrain(surface)
        for cover in self.covers:
            self._draw_prop(surface, "cover", cover.midbottom)
        for index, checkpoint_x in enumerate(balance.CHECKPOINTS, 1):
            if self.camera.view.left - 32 <= checkpoint_x <= self.camera.view.right + 32:
                self._draw_checkpoint(surface, (checkpoint_x, cfg.GROUND_Y),
                                      index <= self.checkpoint_index, index == self.checkpoint_index)
        self._draw_gate(surface, balance.LEVEL["puzzle_gate_x"], 4 if self.puzzle_gate_open else 0)
        if self.boss_intro_started and self.guardian.alive:
            for x, facing in zip(self.throne_bounds(), (1, -1)):
                self._draw_prop(surface, "barrier", (x, cfg.GROUND_Y), int(self.time * 8) % 4, facing)
        gate_frame = 4 if self.prison_gate_open else 0
        if self.cinematic_state == "rescue":
            gate_frame = min(4, int(self.cinematic_time * 5))
        self._draw_prop(surface, "throne", (balance.THRONE_X, cfg.GROUND_Y))
        self._draw_gate(surface, balance.LEVEL["prison_gate_x"], gate_frame)
        if not self.supplies_collected:
            self._draw_prop(surface, "supplies", (self.supplies_rect.centerx, cfg.GROUND_Y))
        for pickup in self.pickups:
            x, y = pickup["feet"]
            if pickup["quantity"] and self.camera.view.collidepoint(x, y - 16):
                surface.blit(self.assets.image(f"material.{pickup['material']}"),
                             self.camera.point((x - 10, y - 23)))
        for seal in self.seals:
            if self.camera.view.inflate(60, 60).colliderect(seal.rect):
                seal.draw(surface, self.camera)
        self._draw_traps(surface)
        if self.cinematic:
            shade = 48
            if self.cinematic_state == "fusion":
                shade = round(104 - 74 * ease(progress(self.cinematic_time, 2.10, 3.32)))
            self.veil.fill((12, 8, 16, shade))
            surface.blit(self.veil, (0, 0))
        if (self.key_available and not self.key_collected) or self.cinematic_state == "masters_fall":
            self._draw_key(surface)
        self._draw_lian(surface)
        if self.cinematic_state == "fusion":
            self.throne.draw_fusion(surface, self.camera, self.cinematic_time)
        elif self.throne is not None:
            self.throne.draw_bout(surface, self.camera)
        elif self.cinematic_state == "masters_fall" or self.key_available:
            self._draw_fallen_masters(surface)
        for enemy in self.enemies:
            if self.camera.view.inflate(280, 160).colliderect(enemy.rect):
                if enemy is self.guardian:
                    enemy.draw(surface, self.camera)
                else:
                    enemy.draw(surface, self.camera, fortress_art=True)
        self._draw_exit(surface)

    def _draw_exit(self, surface):
        self._draw_prop(surface, "exit", (balance.LEVEL["exit_x"], cfg.GROUND_Y),
                        int(self.lian_rescued))

    def draw_foreground(self, surface):
        # Las brasas quedan arriba y no compiten con proyectiles ni bordes.
        ember = self.assets.image("bg.fortress.particle")
        for index in range(7):
            phase = (self.time * .18 + index / 7) % 1
            x = round((index * 97 + self.time * (7 + index % 3)) % cfg.INTERNAL_WIDTH)
            y = round(124 + phase * 108)
            surface.blit(ember, (x, y))

    def _fortress_snapshot_at_checkpoint(self, player):
        self.checkpoint_state = self._fortress_snapshot()
        self.entry_max_health = player.max_health
        self.checkpoint_state["max_health"] = player.max_health

