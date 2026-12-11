"""Contratos de ataque del Tigre: aviso, compromiso, ejecución y respuesta."""
from collections import deque
from random import Random

import pygame

import settings as cfg
from fortress_balance import BOSS, BOSS_ATTACKS, BOSS_PHASES, FUSION


class SpiritTiger:
    is_enemy = True
    is_guardian = True
    kind = "tiger"
    squad = None
    phase_count = len(BOSS_PHASES)

    def __init__(self, assets, feet, arena):
        self.assets = assets
        self.arena = arena
        self.rect = pygame.Rect(0, 0, *cfg.TIGER_BODY[2:])
        self.rect.midbottom = feet
        self.position = pygame.Vector2(self.rect.topleft)
        self.velocity = pygame.Vector2()
        self.material_emitter = "boss.tiger"
        self.health = self.max_health = BOSS["health"]
        self.facing = -1
        self.state = "hidden"
        self.move_name = "claw"
        self.timer = self.age = 0.0
        self.attack_contact = self.attack_hit = False
        self.attack_rect = None
        self.alerted = self.active = False
        self.on_ground = True
        self.phase = 1
        self.last_hit = None
        self.aim_x = self.launch_x = feet[0]
        self.windup = self.recovery_duration = self.recovery_bonus = 0.0
        self.feint_duration = 0.0
        self.chain_length = 0
        self.exhausted = False
        self.rng = Random()
        self.ready_at = dict.fromkeys(BOSS_ATTACKS, 0.0)
        self.feint_ready_at = 0.0
        self.recent_attacks = deque(maxlen=BOSS["history_size"])
        self.dashes = deque()
        self.jumps = deque()
        self.player_x = None
        self.player_speed = 0.0
        self.player_jumps = 0
        self.player_dashing = False

    @property
    def alive(self):
        return self.health > 0

    @property
    def vulnerable(self):
        return self.active and self.state == "recover"

    @property
    def move(self):
        return BOSS_ATTACKS[self.move_name]

    @property
    def tactics(self):
        return BOSS_PHASES[self.phase - 1]

    def enter(self, state):
        self.state = state
        self.timer = 0.0

    def appear(self):
        self.active = self.alerted = True
        self.enter("appear")

    def enter_arena(self):
        self.active = self.alerted = True
        self.enter("arrival")

    def receive_hit(self, damage, source_x, *, attack_kind="sword", finisher=False):
        self.last_hit = "immune"
        if not self.alive or not self.active or self.state in ("appear", "arrival"):
            return False
        reflected = attack_kind == "reflected"
        if not self.vulnerable and not reflected:
            self.last_hit = "block"
            return False
        self.health = max(0, self.health - damage)
        self.last_hit = "damage"
        phase = 1 + sum(self.health <= self.max_health * threshold
                        for threshold in BOSS["phase_thresholds"])
        if not self.alive:
            self.active = False
            self.attack_rect = None
            self.enter("death")
        else:
            if phase > self.phase:
                self.phase = phase
                self.assets.play("tiger_roar")
            if reflected and self.vulnerable:
                self.recovery_bonus = BOSS["reflect_bonus"]
        return True

    def _observe_player(self, dt, player):
        x = player.rect.centerx
        dashing = player.dash_time > 0
        if self.player_x is not None and dt > 0:
            speed = (x - self.player_x) / dt
            speed = max(-cfg.DASH_SPEED, min(cfg.DASH_SPEED, speed))
            self.player_speed += (speed - self.player_speed) * min(1, dt / BOSS["movement_sample"])
            if dashing and not self.player_dashing:
                self.dashes.append((self.age, player.facing))
            if player.jumps > self.player_jumps:
                self.jumps.append(self.age)
        self.player_x, self.player_dashing, self.player_jumps = x, dashing, player.jumps
        oldest = self.age - BOSS["memory_seconds"]
        while self.dashes and self.dashes[0][0] < oldest:
            self.dashes.popleft()
        while self.jumps and self.jumps[0] < oldest:
            self.jumps.popleft()

    def _dash_bias(self):
        directions = sum(direction for _, direction in self.dashes)
        return max(0, directions - 1) + min(0, directions + 1)

    def _attack_weights(self, player):
        dx = player.rect.centerx - self.rect.centerx
        side = 1 if dx >= 0 else -1
        distance = abs(dx)
        retreat = max(0, side * self.player_speed / cfg.RUN_SPEED)
        dash_bias = side * self._dash_bias()
        retreat_wall = self.arena[1] if side > 0 else self.arena[0]
        near_edge = abs(retreat_wall - player.rect.centerx) < BOSS["edge_space"]
        jump_tendency = max(0, len(self.jumps) - 1)
        adaptation = self.tactics["adaptation"]

        # La garra cubre la entrada. El aliento bloquea la salida baja y el salto corta la retirada.
        mid_range = min(1, distance / BOSS_ATTACKS["claw"]["trigger"])
        scores = {
            "claw": 5 - 2 * mid_range + adaptation * max(0, -dash_bias),
            "breath": (1 + 4 * mid_range + 2 * near_edge) / (1 + adaptation * .38 * jump_tendency),
            "leap": .6 + 2 * mid_range + adaptation * (retreat + max(0, dash_bias) + jump_tendency),
        }
        if not player.on_ground:
            scores["breath"] *= .55
        if near_edge:
            scores["leap"] *= .55
        return {attack: scores[attack] * BOSS["repeat_weight"] ** self.recent_attacks.count(attack)
                for attack, move in BOSS_ATTACKS.items()
                if self.age >= self.ready_at[attack] and distance <= move["trigger"]
                and (attack != "leap" or distance >= BOSS["min_leap_gap"])
                and (attack != "breath" or distance + player.rect.width // 2 > move["offset"])}

    def _choose_attack(self, player, *, exclude=None):
        weights = self._attack_weights(player)
        weights.pop(exclude, None)
        if not weights:
            return None
        return self.rng.choices(tuple(weights), tuple(weights.values()))[0]

    def attack_area(self):
        move = self.move
        if self.move_name == "leap":
            x = self.aim_x - move["reach"]
            width = move["reach"] * 2
        else:
            width = move["reach"]
            start = self.rect.centerx + self.facing * move["offset"]
            x = start if self.facing > 0 else start - width
        return pygame.Rect(x, cfg.GROUND_Y - move["top"], width, move["height"])

    def _damage_once(self, player, combat):
        self.attack_rect = self.attack_area()
        if not self.attack_contact and self.attack_rect.colliderect(player.rect):
            self.attack_contact = True
            self.attack_hit = combat.damage_player(player, BOSS["damage"], self.rect.centerx)

    def _begin_attack(self, player, attack):
        self.move_name = attack
        self.chain_length += 1
        self.recent_attacks.append(attack)
        self.ready_at[attack] = self.age + self.move["reuse"]
        self.windup = self.move["windup"] * self.tactics["windup"]
        self.launch_x = self.rect.centerx
        target = player.rect.centerx
        self.aim_x = self.launch_x
        if attack == "leap":
            half = self.rect.width // 2
            limit = BOSS["leap_distance"]
            lead = self.player_speed * self.tactics["lead"] + self._dash_bias() * BOSS["dash_lead"]
            lead = max(-BOSS["max_lead"], min(BOSS["max_lead"], lead))
            self.aim_x = round(min(self.arena[1] - half, self.launch_x + limit,
                                   max(self.arena[0] + half, self.launch_x - limit, target + lead)))
            target = self.aim_x
        self.facing = 1 if target >= self.launch_x else -1
        self.attack_contact = self.attack_hit = False
        self.recovery_bonus = 0.0
        self.velocity.x = 0
        self.enter("telegraph")
        self.assets.play(self.move["sound"])

    def _finish_attack(self):
        missed_leap = self.move_name == "leap" and not self.attack_hit
        if (not missed_leap and self.chain_length < self.tactics["chain_limit"]
                and self.rng.random() < self.tactics["chain_chance"]):
            self.enter("link")
        else:
            self._start_recovery(missed_leap)

    def _start_recovery(self, missed_leap=False):
        self.exhausted = missed_leap or self.chain_length > 1
        self.recovery_duration = self.move["recover"] * self.tactics["recovery"]
        if missed_leap:
            self.recovery_duration = BOSS["missed_leap_recover"]
        elif self.exhausted:
            self.recovery_duration = BOSS["chain_recover"]
        self.chain_length = 0
        self.enter("recover")

    def _approach(self, dt, world, player):
        self.state = "walk"
        self.facing = 1 if player.rect.centerx >= self.rect.centerx else -1
        self.velocity.x = self.facing * self.tactics["speed"]
        world.move_actor(self, self.velocity.x * dt, 0)
        # Conserva la fracción de movimiento mientras los límites no lo bloqueen.
        x = min(self.arena[1] - self.rect.width, max(self.arena[0], self.position.x))
        self.position.x = x
        self.rect.x = round(x)

    def update(self, dt, world, player, combat):
        self.age += dt
        self.timer += dt
        self.attack_rect = None
        if not self.active:
            return
        self._observe_player(dt, player)
        if self.state == "appear":
            if self.timer >= BOSS["appear"]:
                self.enter("idle")
        elif self.state == "arrival":
            if self.timer >= FUSION["grace"]:
                self.enter("idle")
        elif self.state == "feint":
            if self.timer >= self.feint_duration:
                attack = self._choose_attack(player, exclude=self.move_name)
                if attack:
                    self._begin_attack(player, attack)
                else:
                    self.enter("idle")
        elif self.state == "telegraph":
            if self.timer >= self.windup:
                self.enter("leap" if self.move_name == "leap" else "attack")
        elif self.state in ("attack", "impact"):
            if self.move["start"] <= self.timer < self.move["end"]:
                self._damage_once(player, combat)
            if self.timer >= self.move["duration"]:
                self._finish_attack()
        elif self.state == "leap":
            progress = min(1, self.timer / BOSS["leap_flight"])
            x = round(self.launch_x + (self.aim_x - self.launch_x) * progress)
            y = round(cfg.GROUND_Y - BOSS["leap_height"] * 4 * progress * (1 - progress))
            self.rect.midbottom = (x, y)
            self.position.update(self.rect.topleft)
            self.on_ground = progress >= 1
            if self.on_ground:
                self.enter("impact")
                for direction in (-1, 1):
                    world.spawn_tiger_wave(combat, x + direction * self.move["reach"], y - 11, direction)
                combat.burst(self.rect.midbottom, "dust", 12)
                self.assets.play("trap")
                self._damage_once(player, combat)
        elif self.state == "recover":
            if self.timer >= self.recovery_duration + self.recovery_bonus:
                self.enter("idle")
        elif self.state == "link":
            if self.timer >= self.tactics["link"]:
                attack = self._choose_attack(player, exclude=self.move_name)
                if attack:
                    self._begin_attack(player, attack)
                else:
                    self._start_recovery()
        else:
            attack = self._choose_attack(player)
            feint = "claw" if attack == "breath" else "breath"
            if (attack and self.age >= self.feint_ready_at
                    and abs(player.rect.centerx - self.rect.centerx) <= BOSS_ATTACKS[feint]["trigger"]
                    and self.rng.random() < self.tactics["feint_chance"]):
                self.move_name = feint
                self.facing = 1 if player.rect.centerx >= self.rect.centerx else -1
                self.feint_duration = self.tactics["feint"]
                self.feint_ready_at = self.age + BOSS["feint_reuse"]
                self.velocity.x = 0
                self.enter("feint")
            elif attack:
                self._begin_attack(player, attack)
            elif abs(player.rect.centerx - self.rect.centerx) > self.rect.width // 2:
                self._approach(dt, world, player)
            else:
                self.velocity.x = 0
                self.state = "idle"

    def animation(self):
        if self.state == "death":
            return "death", min(11, int(self.timer / BOSS["death_collapse"] * 12))
        if self.state == "appear":
            return "appear", min(11, int(self.timer / BOSS["appear"] * 12))
        if self.state == "arrival":
            return "idle", 0
        if self.state == "leap":
            return "leap", min(6, 2 + int(self.timer / BOSS["leap_flight"] * 5))
        if self.state == "impact":
            return "leap", 7
        if self.state == "telegraph":
            poses = 2 if self.move_name == "leap" else 5
            return self.move_name, min(poses - 1, int(self.timer / self.windup * poses))
        if self.state == "feint":
            progress = self.timer / self.feint_duration
            return self.move_name, min(3, int(8 * min(progress, 1 - progress)))
        if self.state == "attack":
            start, end = self.move["start"], self.move["end"]
            if self.timer < start:
                return self.move_name, 4
            if self.timer < end:
                return self.move_name, min(9, 5 + int(5 * (self.timer - start) / (end - start)))
            return self.move_name, min(11, 10 + int(2 * (self.timer - end) / (self.move["duration"] - end)))
        if self.state == "recover":
            return "stagger", min(5 if self.exhausted else 2, int(self.timer * 15))
        if self.state == "walk":
            return "walk", int(self.age * 10) % 8
        return "idle", int(self.age * 8) % 6

    def draw(self, surface, camera):
        if self.state == "hidden" or (self.state == "death" and self.timer >= BOSS["death_duration"]):
            return
        warning_on = self.state in ("telegraph", "leap") or (self.state == "attack" and self.timer < self.move["start"])
        if self.attack_rect or warning_on:
            region = camera.rect(self.attack_rect or self.attack_area())
            warning, charge, active = self.assets.frames(f"fortress.tiger_{self.move_name}")
            surface.blit(active if self.attack_rect else warning, region)
            if not self.attack_rect:
                progress = self.timer / self.windup if self.state == "telegraph" else 1
                width = round(region.width * progress)
                left = region.width - width if self.facing < 0 and self.move_name != "leap" else 0
                surface.blit(charge, region.move(left, 0), (left, 0, width, region.height))
        if self.active and self.state != "appear":
            x, y = camera.point((self.rect.centerx, self.rect.bottom - 2))
            stance = self.assets.image("fortress.tiger_stance", int(self.vulnerable))
            surface.blit(stance, (x - 38, y - 22))
        animation, frame_index = self.animation()
        image = self.assets.image("boss.tiger", frame_index, animation, self.facing)
        if self.state == "death":
            image = image.copy()
            fade = (self.timer - BOSS["death_fade_start"]) / (BOSS["death_duration"] - BOSS["death_fade_start"])
            image.set_alpha(round(255 * (1 - max(0, fade))))
        point = camera.point((self.rect.centerx - cfg.TIGER_ANCHOR[0],
                              self.rect.bottom - cfg.TIGER_ANCHOR[1]))
        surface.blit(image, point)
