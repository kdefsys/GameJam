"""Sendero de Bambú, geometría, cámara, parallax y checkpoints del Bloque 1."""
from dataclasses import dataclass
import copy
import math
import random

import pygame

import settings as cfg
from enemies import BasicEnemy, ForestCaptain
from progression import Progression
from zone_visuals import ZoneVisuals
from progression_balance import MATERIALS
from level_data import FOREST_DEFINITION
from forest_balance import MATERIAL_PICKUPS, MATERIAL_REWARDS
from forest_balance import (LEVEL, INTRO, STAGES, COMMON, CAPTAIN, ARCHER, ENCOUNTERS, BAMBOO_FEET,
                            GAPS, PLATFORMS, COVERS, CHECKPOINTS)


@dataclass
class Camera:
    x: float = 0.0
    y: float = cfg.CAMERA_Y
    offset: tuple = (0, 0)
    world_width: int = cfg.BLOCK1_WIDTH

    @property
    def view(self):
        return pygame.Rect(round(self.x), round(self.y), *cfg.INTERNAL_SIZE)

    def point(self, point):
        return (round(point[0]) - round(self.x) + self.offset[0],
                round(point[1]) - round(self.y) + self.offset[1])

    def rect(self, rect):
        return rect.move(-round(self.x) + self.offset[0], -round(self.y) + self.offset[1])

    def follow(self, player, dt, immediate=False):
        target = max(0, min(self.world_width - cfg.INTERNAL_WIDTH,
                            player.rect.centerx - cfg.INTERNAL_WIDTH * .40))
        self.x = target if immediate else self.x + (target - self.x) * (1 - math.exp(-7 * dt))


@dataclass
class TutorialHint:
    key: str
    action: str
    point: tuple[float, float]
    alpha: float = 0.0


class Bamboo:
    is_enemy = False

    def __init__(self, assets, feet):
        self.assets = assets
        self.feet = feet
        self.rect = pygame.Rect(feet[0] - 6, feet[1] - 88, 12, 88)
        self.health = 18
        self.break_age = 0.0

    @property
    def alive(self):
        return self.health > 0

    def receive_hit(self, damage, source_x, **kwargs):
        if not self.alive:
            return False
        self.health = max(0, self.health - damage)
        if not self.alive:
            self.assets.play("break")
        return True

    def draw(self, surface, camera, debug=False):
        if not self.alive and self.break_age > .25:
            return
        index = 0 if self.alive else min(3, 2 + int(self.break_age * 12))
        image = self.assets.image("prop.bamboo", index)
        surface.blit(image, camera.point((self.feet[0] - 16, self.feet[1] - 96)))
        if debug and self.alive:
            pygame.draw.rect(surface, (245, 205, 103), camera.rect(self.rect), 1)


class Level:
    def __init__(self, assets, progression=None, definition=FOREST_DEFINITION, *, max_health=cfg.PLAYER_HEALTH):
        self.definition, self.balance = definition, definition.balance
        self.width, self.height = self.balance.LEVEL["width"], definition.height
        self.entry_max_health = max_health
        self.rabbit_owned = True
        self.progression = progression if progression is not None else Progression()
        self.assets = assets
        self.camera = Camera(world_width=self.width)
        self.visuals = ZoneVisuals(assets, definition.visual_zone)
        self.use_panorama = definition.id == "forest" and assets.is_real("bg.forest.panorama") and not all(
            assets.is_real(f"bg.forest.{layer}")
            for layer in ("sky", "far", "mid", "foreground"))
        edges = [0] + [x for gap in self.balance.GAPS for x in gap] + [self.width]
        self.ground = [pygame.Rect(left, cfg.GROUND_Y, right - left, 64)
                       for left, right in zip(edges[::2], edges[1::2])]
        self.ground += [pygame.Rect(x, 304, 32, 16) for x in definition.stumps]
        self.platforms = [pygame.Rect(*rect) for rect in self.balance.PLATFORMS]
        self.covers = [pygame.Rect(*rect) for rect in self.balance.COVERS]
        self.checkpoint_feet = definition.spawn
        self.checkpoint_index = 0
        # Frame 48x64, activador local (8,8,32,56), anclaje (24,64).
        self.checkpoint_trigger = pygame.Rect(self.balance.CHECKPOINTS[0] - 16, 264, 32, 56)
        self.finished = False
        self.outro_skipped = False
        self.time = 0.0
        self.kills = 0
        self.banner_title = self.balance.STAGES[0][3]
        self.banner_age = 0.0
        self.seen_headings = {self.banner_title}
        self.hints = {}
        self.tutorial_done = set()
        self.tutorial_feedback = ""
        self.tutorial_feedback_time = 0.0
        self.tutorial_feedback_queue = []
        self.checkpoint_burst_age = 10.0
        self.message = self.balance.INTRO
        self.message_time = self.balance.LEVEL["intro_seconds"]
        self.intro_skipped = False
        self.squad_cooldowns = {}
        self.active_squad = None
        self.restoration_age = -1.0
        self.bonus_rect = pygame.Rect(380, 245, 16, 20)
        self.bonus_collected = False
        self.supplies_rect = pygame.Rect(*definition.supplies)
        self.supplies_collected = False
        self.grass_cache = {}
        self.lantern_glow = pygame.Surface((64, 64), pygame.SRCALPHA)
        for radius, alpha in ((28, 10), (22, 16), (16, 23), (10, 32)):
            pygame.draw.circle(self.lantern_glow, (255, 177, 72, alpha), (32, 32), radius)
        self._make_encounters()
        self.pickups = [dict(id=key, material=material, quantity=quantity, feet=feet)
                        for key, material, quantity, feet in self.balance.MATERIAL_PICKUPS]
        self.emitted_rewards = set()
        self.pickup_notices = set()
        self.material_tip_seen = False
        self.checkpoint_state = self._snapshot()
        rng = random.Random(48)
        self.leaves = [[rng.uniform(0, self.width), rng.uniform(30, 370),
                       rng.uniform(8, 20), rng.uniform(10, 22)] for _ in range(180)]
        if definition.id == "forest":
            leaf = assets.image("bg.forest.particle")
            self.leaf_images = [pygame.transform.rotate(leaf, angle) for angle in (-25, 0, 25)]
        else:
            self.leaves, self.leaf_images = [], []

    def _make_encounters(self):
        self.bamboos = [Bamboo(self.assets, feet) for feet in self.balance.BAMBOO_FEET]
        self.enemies = [BasicEnemy(self.assets, kind, feet, squad, common=self.balance.COMMON,
                                  soldier=self.balance.SOLDIER, archer=self.balance.ARCHER,
                                  profile=getattr(self.balance, "DRAGON_KNIGHT", None) if kind == "dragon_knight" else None)
                        for kind, feet, squad in self.balance.ENCOUNTERS]
        for enemy in self.enemies:
            if enemy.squad == "acero_solo":
                enemy.ai = dict(enemy.ai, speed=80, windup=.60, recovery=.70)
            elif enemy.kind == "shield_guard":
                enemy.ai = dict(enemy.ai, speed=72, windup=.62, recovery=.72)
            if enemy.squad == "flechas_pareja" and enemy.home_x == 10432:
                enemy.cooldown = .60
        self.guardian = None
        if self.definition.boss_title:
            self.enemies.append(ForestCaptain(self.assets))
            self.guardian = self.enemies[-1]
        for kind, actors in (("bamboo", self.bamboos), ("enemy", self.enemies)):
            for index, actor in enumerate(actors):
                actor.material_emitter = f"{kind}.{index}"

    def skip_intro(self):
        if self.finished:
            self.outro_skipped = True
        if self.message == self.balance.INTRO:
            self.message_time = 0.0
            self.intro_skipped = True

    def claim_attack(self, enemy):
        if enemy.squad is None:
            return True
        if self.squad_cooldowns.get(enemy.squad, 0) > 0:
            return False
        attacking = sum(e is not enemy and e.alive
                        and e.state in ("prepare", "strike") for e in self.enemies)
        if attacking >= self.balance.COMMON["max_attackers"]:
            return False
        self.squad_cooldowns[enemy.squad] = self.balance.COMMON["attack_stagger"]
        return True

    def release_attack(self, enemy):
        if enemy.squad is not None:
            self.squad_cooldowns[enemy.squad] = self.balance.COMMON["squad_cooldown"]

    def _snapshot(self):
        def state(actor):
            return copy.deepcopy({k: v for k, v in vars(actor).items() if k != "assets"})
        return dict(enemies=[state(e) for e in self.enemies],
                    progression=self.progression.snapshot(), pickups=copy.deepcopy(self.pickups),
                    emitted_rewards=self.emitted_rewards.copy(), material_tip=self.material_tip_seen,
                    bamboos=[state(b) for b in self.bamboos],
                    bonus=self.bonus_collected, supplies=self.supplies_collected,
                    tutorial=self.tutorial_done.copy(),
                    squad_cooldowns=self.squad_cooldowns.copy(),
                    max_health=self.entry_max_health + int(self.bonus_collected))

    def obstacle_solids(self):
        return [b.rect for b in self.bamboos if b.alive]

    def all_solids(self):
        return self.ground + self.platforms + self.covers + self.obstacle_solids()

    def projectile_solids(self):
        # Bambú recibe daño antes de la colisión; plataformas dejan pasar flechas y Chi.
        return self.ground + self.covers

    def damageable_targets(self):
        return self.bamboos + self.enemies

    def move_actor(self, actor, dx, dy):
        """Barrido por subpasos <= 4 px, con plataformas de un solo sentido."""
        walls = self.ground + self.covers + self.obstacle_solids()
        # Límites laterales de esta entrega; el hueco del arroyo permanece abierto.
        walls += [pygame.Rect(-32, -512, 32, 2048), pygame.Rect(self.width, -512, 32, 2048)]
        for axis, amount in ((0, dx), (1, dy)):
            if amount == 0:
                continue
            steps = max(1, math.ceil(abs(amount) / 4))
            delta = amount / steps
            for _ in range(steps):
                old = actor.rect.copy()
                actor.position[axis] += delta
                if axis == 0:
                    actor.rect.x = round(actor.position.x)
                else:
                    actor.rect.y = round(actor.position.y)
                candidates = list(walls)
                if axis == 1 and delta > 0:
                    candidates += [p for p in self.platforms if old.bottom <= p.top]
                collided = False
                for solid in candidates:
                    if not actor.rect.colliderect(solid):
                        continue
                    if axis == 0:
                        if delta > 0:
                            actor.rect.right = solid.left
                        else:
                            actor.rect.left = solid.right
                    else:
                        if delta > 0:
                            actor.rect.bottom = solid.top
                        else:
                            actor.rect.top = solid.bottom
                    actor.position[axis] = actor.rect[axis]
                    actor.velocity[axis] = 0
                    collided = True
                if collided:
                    break
        probe = pygame.Rect(actor.rect.x + 1, actor.rect.bottom, actor.rect.width - 2, 1)
        actor.on_ground = actor.velocity.y >= 0 and any(probe.colliderect(s) for s in self.all_solids())

    def is_safe_ground(self, player):
        # El apoyo completo evita reaparecer sobre el filo de un abismo.
        return any(s.top == player.rect.bottom and s.left <= player.rect.left - 4
                   and s.right >= player.rect.right + 4 for s in self.ground + self.platforms + self.covers)

    def update(self, dt, player, combat):
        self.time += dt
        self.squad_cooldowns = {key: max(0, value - dt) for key, value in self.squad_cooldowns.items()}
        self.banner_age += dt
        self.checkpoint_burst_age += dt
        self.message_time = max(0, self.message_time - dt)
        self.tutorial_feedback_time = max(0, self.tutorial_feedback_time - dt)
        if not self.tutorial_feedback_time and self.tutorial_feedback_queue:
            self.tutorial_feedback = self.tutorial_feedback_queue.pop(0)
            self.tutorial_feedback_time = 2.0
        self.camera.follow(player, dt)
        self.update_materials(player)
        for bamboo in self.bamboos:
            if not bamboo.alive:
                bamboo.break_age += dt
        # Una escuadra (hasta tres tropas) ejerce presión a la vez. Las demás
        # vigilan: atravesar encuentros no acumula perseguidores sin límite.
        troops = [e for e in self.enemies if e.alive and not getattr(e, "is_guardian", False)]
        nearest = min(troops, key=lambda e: abs(e.rect.centerx - player.rect.centerx), default=None)
        self.active_squad = nearest.squad if nearest else None
        for enemy in self.enemies:
            enemy.update(dt, self, player, combat)
        self.kills = sum(not e.alive for e in self.enemies)
        if combat.reflections:
            self.complete_tutorial("reflect")
        if not self.bonus_collected and player.health > 0 and player.rect.colliderect(self.bonus_rect):
            self.bonus_collected = True
            player.max_health = cfg.PLAYER_HEALTH + 1
            player.health = min(player.max_health, player.health + 1)
            player.chi = min(cfg.CHI_MAX, player.chi + 30)
            self.message, self.message_time = "Brote de jade: +1 vida máxima y +30 Chi.", 3.0
            combat.burst(self.bonus_rect.center, "restore", 18)
            self.assets.play("pickup")
        if not self.supplies_collected and player.health > 0 and player.rect.colliderect(self.supplies_rect):
            self.supplies_collected = True
            player.health = min(player.max_health, player.health + 3)
            player.chi = min(cfg.CHI_MAX, player.chi + 30)
            self.message, self.message_time = "Provisiones de la escolta: +3 vida y +30 Chi.", 2.5
            combat.burst(self.supplies_rect.center, "restore", 12)
            self.assets.play("pickup")
        for index, checkpoint_x in enumerate(CHECKPOINTS, 1):
            trigger = pygame.Rect(checkpoint_x - 16, 264, 32, 56)
            if not (player.health > 0 and self.checkpoint_index < index and player.on_ground
                    and trigger.colliderect(player.rect)):
                continue
            self.checkpoint_index = index
            self.checkpoint_trigger = trigger
            self.checkpoint_feet = (checkpoint_x, 320)
            self.checkpoint_burst_age = 0.0
            player.health = player.max_health
            player.chi = cfg.CHI_MAX
            self.assets.play("checkpoint")
            self.message, self.message_time = "El farol recuerda tu camino. Vida y Chi restaurados.", 4.0
            self.checkpoint_state = self._snapshot()
        if player.health > 0 and not self.guardian.alive:
            if self.restoration_age < 0:
                self.restoration_age = 0.0
                self.message, self.message_time = "El transporte va al mercado. ¡Tras Lian!", 4.0
                combat.projectiles.clear()
                combat.burst((LEVEL["exit_x"], 270), "restore", 64)
                self.assets.play("restore")
            self.restoration_age += dt
            if player.rect.centerx >= LEVEL["exit_x"] - 16 and self.restoration_age >= LEVEL["exit_delay"]:
                self.finished = True
        for leaf in self.leaves:
            leaf[0] -= leaf[2] * dt
            leaf[1] += leaf[3] * dt
            if leaf[1] > 384:
                leaf[1] = 25
            if leaf[0] < 0:
                leaf[0] += cfg.BLOCK1_WIDTH
        if player.health > 0:
            self._update_guidance(dt, player)

    @staticmethod
    def pickup_rect(pickup):
        x, y = pickup["feet"]
        return pygame.Rect(x - 10, y - 22, 20, 20)

    def update_materials(self, player):
        if player.health <= 0:
            return
        for emitter, material, quantity in self.balance.MATERIAL_REWARDS:
            actor = next((a for a in self.bamboos + self.enemies
                          if getattr(a, "material_emitter", None) == emitter), None)
            if actor is not None and not actor.alive and emitter not in self.emitted_rewards:
                self.emitted_rewards.add(emitter)
                feet = actor.feet if emitter.startswith("bamboo.") else actor.rect.midbottom
                self.pickups.append(dict(id="reward." + emitter, material=material,
                                         quantity=quantity, feet=feet))
        for pickup in self.pickups:
            key = pickup["id"]
            touching = player.rect.colliderect(self.pickup_rect(pickup))
            if not touching:
                self.pickup_notices.discard(key)
                continue
            quantity = pickup["quantity"]
            if not quantity:
                continue
            remaining = self.progression.add(pickup["material"], quantity)
            pickup["quantity"] = remaining
            if remaining < quantity:
                self.assets.play("pickup")
                self.tutorial_feedback = "+" + str(quantity - remaining) + " " + MATERIALS[pickup["material"]][0]
                self.tutorial_feedback_time = 2.0
            if remaining and key not in self.pickup_notices:
                self.pickup_notices.add(key)
                self.tutorial_feedback = "Pila llena · el sobrante permanece aquí"
                self.tutorial_feedback_time = 2.0
        if (not self.material_tip_seen and self.progression.count("bamboo_fiber") >= 2
                and self.progression.count("jade_dust") >= 1):
            self.material_tip_seen = True
            self.message = "I: combina materiales para mejorar el Conejo"
            self.message_time = 4.0

    def complete_tutorial(self, name):
        """Registrar éxitos una sola vez sin cambiar la simulación ni sus tiempos."""
        if name in self.tutorial_done:
            return
        self.tutorial_done.add(name)
        feedback = {"jump": "Salto aprendido", "dash": "Impulso del Conejo aprendido",
                    "bamboo": "Bambú cortado", "chi": "Chi canalizado", "reflect": "Flecha devuelta"}
        if name in feedback:
            self.tutorial_feedback_queue.append(feedback[name])

    def _update_guidance(self, dt, player):
        heading, _ = self.lesson(player)
        if heading not in self.seen_headings:
            self.seen_headings.add(heading)
            self.banner_title, self.banner_age = heading, 0.0
        x = player.rect.centerx
        if x > 110:
            self.tutorial_done.add("move")
        if x > 264:
            self.tutorial_done.add("root")
        if x > GAPS[-1][1]:
            self.tutorial_done.add("stream")
        if player.dash_time > 0:
            self.complete_tutorial("dash")
        if player.cast_time > 0:
            self.complete_tutorial("chi")
        if player.jumps:
            self.complete_tutorial("jump")
        if any(not b.alive for b in self.bamboos):
            self.complete_tutorial("bamboo")
        desired = {}
        # Los obstáculos tienen prioridad sobre lecciones genéricas; una necesidad
        # inmediata puede acompañarlos sin sustituir el consejo del entorno.
        bamboo = next((b for b in self.bamboos if b.alive and abs(b.feet[0] - x) < 100), None)
        gap = next(((left, right) for left, right in GAPS
                    if left - (130 if right-left > 96 else 100) < x < right+24), None)
        guardian_near = self.guardian.alive and abs(self.guardian.rect.centerx - x) < CAPTAIN["detect"]
        if not self.guardian.alive or x > LEVEL["arena_right"]:
            desired["exit"] = ("J" if self.guardian.alive else "A/D",
                               "Vence al capitán" if self.guardian.alive else "Cruza hacia el mercado",
                               (LEVEL["exit_x"], 234))
        elif guardian_near:
            if self.guardian.vulnerable:
                key, action = "J", "¡Ataca! El tercer golpe rompe el escudo"
            elif self.guardian.state in ("ranged_prepare", "volley"):
                key, action = "J", "Devuelve las flechas al escudo"
            elif self.guardian.state == "guard":
                key, action = "SHIFT", "Rodea la guardia; espera su recuperación"
            else:
                key, action = "SHIFT", "Esquiva la embestida; ataca después"
            desired["guardian"] = (key, action, (x, player.rect.bottom - 70))
        elif (STAGES[2][0] <= x < STAGES[2][1] and "reflect" not in self.tutorial_done
              and any(e.alive and e.kind == "archer" and abs(e.rect.centerx - x) < ARCHER["maximum"]
                      for e in self.enemies)):
            desired["reflect"] = ("J", "Golpea la flecha al llegar: devuelve y gana Chi", (x, player.rect.bottom - 70))
        elif gap:
            left, right = gap
            wide = right-left > 96
            desired[f"gap.{left}"] = ("ESPACIO + SHIFT" if wide else "ESPACIO",
                                     "Salta al borde; Conejo en el aire" if wide else "Mantén el salto para cruzar",
                                     ((left+right)/2, 252 if wide else 274))
        elif bamboo:
            if "bamboo" not in self.tutorial_done:
                desired[f"bamboo.{bamboo.feet[0]}"] = ("J", "Cortar", (bamboo.feet[0], bamboo.rect.top - 8))
        elif 180 < x < 265 and "root" not in self.tutorial_done:
            desired["root"] = ("ESPACIO", "Saltar", (240, 283))
        elif 315 < x < 450 and not self.bonus_collected:
            desired["bonus"] = ("ESPACIO", "Brote: vida máxima + Chi", (388, 238))
        if "exit" not in desired and "guardian" not in desired:
            if player.empty_chi_time > 0 or player.chi < player.progression.chi_cost:
                desired["empty"] = ("J", "Sin Chi: espada o devolución para recuperar", (x, player.rect.top - 30))
            elif not desired and not bamboo:
                if "move" not in self.tutorial_done:
                    desired["move"] = ("A/D", "Moverse", (x, player.rect.bottom - 64))
                elif STAGES[1][0] < x < STAGES[1][1] and "chi" not in self.tutorial_done:
                    desired["chi"] = ("K", "Consume Chi; la espada lo recupera", (x, player.rect.bottom - 64))
                elif x > 270 and "dash" not in self.tutorial_done:
                    desired["dash"] = ("SHIFT", "Conejo: salto + impulso para cruzar", (x, player.rect.bottom - 64))
        for name, (key, action, point) in desired.items():
            if name not in self.hints:
                self.hints[name] = TutorialHint(key, action, point)
            hint = self.hints[name]
            hint.key, hint.point, hint.action = key, point, action
        for name, hint in list(self.hints.items()):
            hint.alpha = max(0, min(1, hint.alpha + dt * (4 if name in desired else -4)))
            if hint.alpha == 0 and name not in desired:
                del self.hints[name]

    def restart(self, player, combat):
        self.progression.restore(self.checkpoint_state["progression"])
        player.progression = self.progression
        self.pickups = copy.deepcopy(self.checkpoint_state["pickups"])
        self.emitted_rewards = self.checkpoint_state["emitted_rewards"].copy()
        self.material_tip_seen = self.checkpoint_state["material_tip"]
        self.pickup_notices.clear()
        self._make_encounters()
        for key in ("enemies", "bamboos"):
            for actor, state in zip(getattr(self, key), self.checkpoint_state[key]):
                actor.__dict__.update(copy.deepcopy(state))
        self.squad_cooldowns = self.checkpoint_state["squad_cooldowns"].copy()
        self.bonus_collected = self.checkpoint_state["bonus"]
        self.supplies_collected = self.checkpoint_state["supplies"]
        self.tutorial_done.update(self.checkpoint_state["tutorial"])
        self.tutorial_feedback_time = 0.0
        self.tutorial_feedback_queue.clear()
        player.restore(self.checkpoint_feet)
        player.max_health = player.health = self.checkpoint_state["max_health"]
        combat.reset()
        self.finished = False
        self.outro_skipped = False
        self.restoration_age = -1.0
        self.message = ("El farol recuerda tu camino. Lian te espera más allá del mercado."
                        if self.checkpoint_index else INTRO)
        self.message_time = 4.0 if self.checkpoint_index else LEVEL["intro_seconds"]
        self.intro_skipped = False
        self.camera.follow(player, 0, immediate=True)
        self.kills = sum(not enemy.alive for enemy in self.enemies)
        self.hints.clear()
        self.checkpoint_burst_age = 10.0
        self.banner_title = self.lesson(player)[0]
        self.banner_age = 0.0
        self.seen_headings.add(self.banner_title)

    def lesson(self, player):
        x = player.rect.centerx
        tips = ("El Conejo te acompaña: salta y usa Shift para cruzar y esquivar.",
                "Espada, posición y dash: busca la recuperación del soldado.",
                "J devuelve flechas: abre la primera línea y recupera Chi.",
                "Capitán: esquiva el rojo, rodea el oro y devuelve el jade.")
        for index, (left, right, _, title) in enumerate(STAGES):
            if left <= x < right:
                return title, tips[index]
        return STAGES[-1][3], tips[-1]

    def draw_background(self, surface):
        self.visuals.draw_background(surface, self.camera.x, panorama=self.use_panorama)

    def _draw_layer(self, surface, layer, factor):
        self.visuals.draw_layer(surface, layer, self.camera.x, factor)

    def draw_world(self, surface, debug=False):
        real_tiles = self.assets.is_real("tiles.forest")
        for solid in self.ground + self.platforms:
            if not self.camera.view.colliderect(solid):
                continue
            for y in range(solid.top, solid.bottom, 16):
                for x in range(max(solid.left, int(self.camera.x) // 16 * 16),
                               min(solid.right, int(self.camera.x) + cfg.INTERNAL_WIDTH + 16), 16):
                    top = y == solid.top
                    if real_tiles:
                        variant = ((x // 16) * 7 + (y // 16) * 3) % 4
                        index = 4 if solid in self.platforms else ((5 if top else 9) + variant)
                        if top and solid not in self.platforms:
                            index = 2 if x == solid.left else 3 if x + 16 == solid.right else 5 + variant
                    else:
                        variant = ((x // 16) * 7 + (y // 16) * 3) % 4
                        index = (5 if top else 9) + variant
                        if top and x in (solid.left, solid.right - 16):
                            index = 2 if x == solid.left else 3
                    surface.blit(self.assets.image("tiles.forest", index), self.camera.point((x, y)))
            if not real_tiles:
                self._draw_grass(surface, solid)
                if solid in self.platforms:
                    pygame.draw.line(surface, (29, 35, 29),
                                     self.camera.point((solid.left, solid.bottom - 1)),
                                     self.camera.point((solid.right - 1, solid.bottom - 1)))
        self._draw_scenery(surface)
        for cover in self.covers:
            if self.camera.view.colliderect(cover):
                surface.blit(self.assets.image("prop.forest_cover"), self.camera.point(cover.topleft))
        for number, feet in enumerate(((80, 320), *((x, 320) for x in CHECKPOINTS))):
            active = number <= self.checkpoint_index
            self._draw_checkpoint(surface, feet, active, number == self.checkpoint_index and number > 0)
        # Paso al mercado: decoración sin colisión; el capitán es la condición de salida.
        x, y = self.camera.point((LEVEL["exit_x"], 320))
        pygame.draw.rect(surface, (68, 64, 61), (x - 3, y - 76, 6, 76))
        pygame.draw.rect(surface, (136, 57, 56), (x - 19, y - 76, 32, 5))
        pygame.draw.rect(surface, (240, 183, 98), (x - 17, y - 68, 14, 20))
        pygame.draw.line(surface, (196, 102, 74), (x - 10, y - 68), (x - 10, y - 48), 2)
        self._draw_exit(surface)
        if not self.bonus_collected:
            bx, by = self.camera.point(self.bonus_rect.center)
            by += round(math.sin(self.time * 4) * 3)
            pygame.draw.circle(surface, (22, 43, 35), (bx, by), 12)
            pygame.draw.circle(surface, cfg.COLORS["gold"], (bx, by), 11, 1)
            pygame.draw.line(surface, cfg.COLORS["jade"], (bx - 5, by), (bx + 5, by), 3)
            pygame.draw.line(surface, cfg.COLORS["jade"], (bx, by - 5), (bx, by + 5), 3)
        if not self.supplies_collected and self.camera.view.colliderect(self.supplies_rect):
            x, y = self.camera.point(self.supplies_rect.topleft)
            pygame.draw.rect(surface, cfg.COLORS["ink"], (x - 2, y - 2, 24, 26))
            pygame.draw.rect(surface, (159, 133, 80), (x, y, 20, 24))
            pygame.draw.rect(surface, cfg.COLORS["jade"], (x + 3, y + 10, 14, 4))
            pygame.draw.rect(surface, cfg.COLORS["jade"], (x + 8, y + 5, 4, 14))
        for pickup in self.pickups:
            rect = self.pickup_rect(pickup)
            if pickup["quantity"] > 0 and self.camera.view.colliderect(rect):
                surface.blit(self.assets.image("material." + pickup["material"]),
                             self.camera.point(rect.topleft))
        for bamboo in self.bamboos:
            if self.camera.view.colliderect(bamboo.rect):
                bamboo.draw(surface, self.camera, debug)
        for enemy in self.enemies:
            if self.camera.view.inflate(160, 100).colliderect(enemy.rect):
                enemy.draw(surface, self.camera, debug)
        if debug:
            pygame.draw.rect(surface, (209, 141, 248), self.camera.rect(self.checkpoint_trigger), 1)
            for solid in self.ground:
                pygame.draw.rect(surface, (106, 222, 158), self.camera.rect(solid), 1)
            for platform in self.platforms:
                pygame.draw.rect(surface, (103, 196, 241), self.camera.rect(platform), 1)
            for cover in self.covers:
                pygame.draw.rect(surface, cfg.COLORS["gold"], self.camera.rect(cover), 1)

    def _draw_scenery(self, surface):
        # Huellas y ruedas convergen hacia la salida; no alteran las colisiones.
        left = max(0, int(self.camera.x) // 192 * 192)
        for x in range(left, min(cfg.BLOCK1_WIDTH, left + 832), 192):
            for dx, dy in ((0, 0), (9, -3), (28, -1), (37, -4)):
                pygame.draw.ellipse(surface, (99, 101, 64), (*self.camera.point((x + dx, 310 + dy)), 5, 2))
            for y in (315, 318):
                pygame.draw.line(surface, (112, 111, 70), self.camera.point((x + 50, y)),
                                 self.camera.point((x + 120, y)), 1)
        for x, frame in ((1376, 0), (2784, 1), (3856, 2), (5920, 0),
                         (7120, 1), (8960, 2), (10848, 0), (12480, 3)):
            if self.camera.view.left - 96 < x < self.camera.view.right + 96:
                image = self.assets.image("prop.forest_story", frame)
                # Las celdas tienen margen transparente inferior: apoyar los píxeles
                # visibles en el mismo suelo, sin cambiar la geometría.
                top = cfg.GROUND_Y - image.get_bounding_rect().bottom
                surface.blit(image, self.camera.point((x, top)))

    def _draw_exit(self, surface):
        x, y = self.camera.point((LEVEL["exit_x"], 247))
        color = cfg.COLORS["jade"] if not self.guardian.alive else cfg.COLORS["red"]
        pygame.draw.rect(surface, (25, 35, 36), (x - 27, y - 18, 54, 24))
        pygame.draw.line(surface, color, (x - 20, y - 5), (x + 20, y - 5), 3)
        pygame.draw.polygon(surface, color, ((x + 20, y - 5), (x + 9, y - 12), (x + 9, y + 2)))
        if self.guardian.alive:
            pygame.draw.line(surface, color, (x, y + 12), (x, y + 72), 2)

    def _draw_grass(self, surface, solid):
        token = tuple(solid)
        if token not in self.grass_cache:
            grass = pygame.Surface((solid.width, 8), pygame.SRCALPHA)
            rng = random.Random(solid.x * 31 + solid.y)
            for x in range(3, solid.width - 3, 7):
                height = rng.randrange(2, 7)
                pygame.draw.line(grass, (47, 74, 42), (x, 7), (x - 2, 7 - height))
                pygame.draw.line(grass, (94, 125, 62), (x, 7), (x + 1, 6 - height))
                pygame.draw.line(grass, (135, 149, 77), (x + 1, 6), (x + 3, 4))
            self.grass_cache[token] = grass
        surface.blit(self.grass_cache[token], self.camera.point((solid.x, solid.y - 6)))

    def _draw_checkpoint(self, surface, feet, active, burst):
        x, y = self.camera.point(feet)
        if not -48 < x < cfg.INTERNAL_WIDTH + 48:
            return
        if active:
            surface.blit(self.lantern_glow, (x - 32, y - 65))
        index = 1 + int(self.time * 8) % 5 if active else 0
        surface.blit(self.assets.image("prop.checkpoint", index), (x - 24, y - 64))
        if active:
            for i in range(7):
                phase = (self.time * .55 + i / 7) % 1
                px = x + round(math.sin(self.time * 1.4 + i * 2.4) * (5 + phase * 9))
                py = y - 32 - round(phase * 30)
                color = (255, 224, 140) if phase < .6 else (179, 147, 75)
                pygame.draw.rect(surface, color, (px, py, 1 + (i % 3 == 0), 1))
        if burst and self.checkpoint_burst_age < 1.1:
            age = self.checkpoint_burst_age
            sparks = pygame.Surface((112, 112), pygame.SRCALPHA)
            for i in range(16):
                angle = i * math.tau / 16
                radius = 9 + age * (20 + i % 4 * 6)
                px = 56 + round(math.cos(angle) * radius)
                py = 56 + round(math.sin(angle) * radius - age * 15)
                pygame.draw.rect(sparks, (255, 213, 112, round(255 * (1 - age / 1.1))),
                                 (px, py, 2, 2))
            surface.blit(sparks, (x - 56, y - 89))

    def draw_foreground(self, surface):
        self.visuals.draw_foreground(surface, self.camera.x, panorama=self.use_panorama)
        for i, (x, y, _, _) in enumerate(self.leaves):
            sway = math.sin(self.time * 1.7 + i * 2.1)
            point = self.camera.point((x + sway * 9, y + math.cos(self.time + i) * 2))
            if -8 < point[0] < 648:
                leaf = self.leaf_images[0 if sway < -.35 else 2 if sway > .35 else 1]
                surface.blit(leaf, leaf.get_rect(center=point))
