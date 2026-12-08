"""Sendero de Bambú, geometría, cámara, parallax y checkpoints del Bloque 1."""
from dataclasses import dataclass
import copy
import math
import random

import pygame

import settings as cfg
from enemies import BasicEnemy, ForestGuardian


@dataclass
class Camera:
    x: float = 0.0
    y: float = cfg.CAMERA_Y
    offset: tuple = (0, 0)

    @property
    def view(self):
        return pygame.Rect(round(self.x), round(self.y), *cfg.INTERNAL_SIZE)

    def point(self, point):
        return (round(point[0]) - round(self.x) + self.offset[0],
                round(point[1]) - round(self.y) + self.offset[1])

    def rect(self, rect):
        return rect.move(-round(self.x) + self.offset[0], -round(self.y) + self.offset[1])

    def follow(self, player, dt, immediate=False):
        target = max(0, min(cfg.BLOCK1_WIDTH - cfg.INTERNAL_WIDTH,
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
    def __init__(self, assets):
        self.assets = assets
        self.camera = Camera()
        self.use_panorama = assets.is_real("bg.forest.panorama") and not all(
            assets.is_real(f"bg.forest.{layer}")
            for layer in ("sky", "far", "mid", "foreground"))
        self.ground = [pygame.Rect(0, 320, 512, 64), pygame.Rect(576, 320, 960, 64),
                       pygame.Rect(224, 304, 32, 16), pygame.Rect(704, 304, 32, 16)]
        self.platforms = [pygame.Rect(352, 272, 96, 16), pygame.Rect(848, 272, 112, 16),
                          pygame.Rect(1088, 272, 96, 16)]
        self.checkpoint_feet = (72, cfg.GROUND_Y)
        self.checkpoint_index = 0
        # Frame 48x64, activador local (8,8,32,56), anclaje (24,64).
        self.checkpoint_trigger = pygame.Rect(824 - 24 + 8, 320 - 64 + 8, 32, 56)
        self.finished = False
        self.time = 0.0
        self.kills = 0
        self.banner_title = "EL SENDERO DESPIERTA"
        self.banner_age = 0.0
        self.seen_headings = {self.banner_title}
        self.hints = {}
        self.tutorial_done = set()
        self.checkpoint_burst_age = 10.0
        self.message = "Yun, restaura el sello del bosque. El guardián custodia su luz."
        self.message_time = 6.0
        self.restoration_age = -1.0
        self.bonus_rect = pygame.Rect(380, 245, 16, 20)
        self.bonus_collected = False
        self.grass_cache = {}
        self.lantern_glow = pygame.Surface((64, 64), pygame.SRCALPHA)
        for radius, alpha in ((28, 10), (22, 16), (16, 23), (10, 32)):
            pygame.draw.circle(self.lantern_glow, (255, 177, 72, alpha), (32, 32), radius)
        self._make_encounters()
        self.checkpoint_state = self._snapshot()
        rng = random.Random(48)
        self.leaves = [[rng.uniform(0, 1536), rng.uniform(30, 370),
                       rng.uniform(8, 20), rng.uniform(10, 22)] for _ in range(24)]
        leaf = assets.image("bg.forest.particle")
        self.leaf_images = [pygame.transform.rotate(leaf, angle) for angle in (-25, 0, 25)]

    def _make_encounters(self):
        self.bamboos = [Bamboo(self.assets, (176, 320)), Bamboo(self.assets, (1008, 320))]
        self.enemies = [BasicEnemy(self.assets, "lancer", (432, 320)),
                        BasicEnemy(self.assets, "archer", (752, 320)),
                        BasicEnemy(self.assets, "lancer", (1056, 320)),
                        BasicEnemy(self.assets, "archer", (1160, 272)),
                        ForestGuardian(self.assets)]
        self.guardian = self.enemies[-1]

    def _snapshot(self):
        def state(actor):
            return copy.deepcopy({k: v for k, v in vars(actor).items() if k != "assets"})
        return dict(enemies=[state(e) for e in self.enemies],
                    bamboos=[state(b) for b in self.bamboos],
                    bonus=self.bonus_collected, tutorial=self.tutorial_done.copy())

    def all_solids(self):
        return self.ground + self.platforms + [b.rect for b in self.bamboos if b.alive]

    def projectile_solids(self):
        # Bambú recibe daño antes de la colisión; plataformas dejan pasar flechas y Chi.
        return self.ground

    def damageable_targets(self):
        return self.bamboos + self.enemies

    def move_actor(self, actor, dx, dy):
        """Barrido por subpasos <= 4 px, con plataformas de un solo sentido."""
        walls = self.ground + [b.rect for b in self.bamboos if b.alive]
        # Límites laterales de esta entrega; el hueco del arroyo permanece abierto.
        walls += [pygame.Rect(-32, -512, 32, 2048), pygame.Rect(cfg.BLOCK1_WIDTH, -512, 32, 2048)]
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
                   and s.right >= player.rect.right + 4 for s in self.ground + self.platforms)

    def update(self, dt, player, combat):
        self.time += dt
        self.banner_age += dt
        self.checkpoint_burst_age += dt
        self.message_time = max(0, self.message_time - dt)
        self.camera.follow(player, dt)
        for bamboo in self.bamboos:
            if not bamboo.alive:
                bamboo.break_age += dt
        for enemy in self.enemies:
            enemy.update(dt, self, player, combat)
        self.kills = sum(not e.alive for e in self.enemies)
        if combat.reflections:
            self.tutorial_done.add("reflect")
        if not self.bonus_collected and player.health > 0 and player.rect.colliderect(self.bonus_rect):
            self.bonus_collected = True
            player.max_health = cfg.PLAYER_HEALTH + 1
            player.health = min(player.max_health, player.health + 1)
            player.chi = min(cfg.CHI_MAX, player.chi + 30)
            self.message, self.message_time = "Brote de jade: +1 vida máxima y +30 Chi.", 3.0
            combat.burst(self.bonus_rect.center, "restore", 18)
            self.assets.play("pickup")
        if (player.health > 0 and self.checkpoint_index == 0 and player.on_ground
                and self.checkpoint_trigger.colliderect(player.rect)):
            self.checkpoint_index = 1
            self.checkpoint_feet = (824, 320)
            self.checkpoint_burst_age = 0.0
            player.health = player.max_health
            player.chi = cfg.CHI_MAX
            self.assets.play("checkpoint")
            self.message, self.message_time = "El farol recuerda tu camino. Vida y Chi restaurados.", 4.0
            self.checkpoint_state = self._snapshot()
        if player.health > 0 and not self.guardian.alive:
            if self.restoration_age < 0:
                self.restoration_age = 0.0
                self.message, self.message_time = "El sello despierta. Acércate a su luz.", 4.0
                combat.projectiles.clear()
                combat.burst((1496, 270), "restore", 64)
                self.assets.play("restore")
            self.restoration_age += dt
            if player.rect.centerx >= 1480 and self.restoration_age >= 1.4:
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
        if x > 604:
            self.tutorial_done.add("stream")
        if player.dash_time > 0:
            self.tutorial_done.add("dash")
        if player.cast_time > 0:
            self.tutorial_done.add("chi")
        desired = {}
        # Un consejo a la vez, anclado al personaje o al obstáculo cercano.
        bamboo = next((b for b in self.bamboos if b.alive and abs(b.feet[0] - x) < 100), None)
        guardian_near = self.guardian.alive and abs(self.guardian.rect.centerx - x) < 210
        if not self.guardian.alive or x > 1450:
            desired["exit"] = ("J" if self.guardian.alive else "A/D",
                               "Vence al guardián" if self.guardian.alive else "Restaura el sello",
                               (1496, 234))
        elif player.empty_chi_time > 0 or player.chi < cfg.CHI_COST:
            desired["empty"] = ("J", "Sin Chi: espada o devolución para recuperar", (x, player.rect.top - 30))
        elif guardian_near:
            if self.guardian.vulnerable:
                key, action = "J", "¡Ataca! El tercer golpe rompe el escudo"
            elif self.guardian.state in ("ranged_prepare", "volley"):
                key, action = "J", "Devuelve las flechas al escudo"
            else:
                key, action = "SHIFT", "Esquiva la embestida; ataca después"
            desired["guardian"] = (key, action, (x, player.rect.bottom - 70))
        elif 570 < x < 810 and self.enemies[1].alive and "reflect" not in self.tutorial_done:
            desired["reflect"] = ("J", "Golpea la flecha al llegar: devuelve y gana Chi", (x, player.rect.bottom - 70))
        elif "move" not in self.tutorial_done:
            desired["move"] = ("A/D", "Moverse", (x, player.rect.bottom - 64))
        elif bamboo:
            desired[f"bamboo.{bamboo.feet[0]}"] = ("J", "Cortar", (bamboo.feet[0], bamboo.rect.top - 8))
        elif 180 < x < 265 and "root" not in self.tutorial_done:
            desired["root"] = ("ESP", "Saltar", (240, 283))
        elif 420 < x < 605 and "stream" not in self.tutorial_done:
            desired["stream"] = ("ESP", "Mantener salto", (544, 274))
        elif 275 < x < 430 and "chi" not in self.tutorial_done:
            desired["chi"] = ("J/K", "Espada recupera Chi; K lo consume", (x, player.rect.bottom - 64))
        elif 315 < x < 450 and not self.bonus_collected:
            desired["bonus"] = ("ESP", "Brote: vida máxima + Chi", (388, 238))
        elif x > 660 and "dash" not in self.tutorial_done:
            desired["dash"] = ("SHIFT", "Esquivar", (x, player.rect.bottom - 64))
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
        self._make_encounters()
        for key in ("enemies", "bamboos"):
            for actor, state in zip(getattr(self, key), self.checkpoint_state[key]):
                actor.__dict__.update(copy.deepcopy(state))
        self.bonus_collected = self.checkpoint_state["bonus"]
        self.tutorial_done = self.checkpoint_state["tutorial"].copy()
        player.restore(self.checkpoint_feet)
        if self.bonus_collected:
            player.max_health = player.health = cfg.PLAYER_HEALTH + 1
        combat.reset()
        self.finished = False
        self.restoration_age = -1.0
        self.message = ("El farol recuerda tu camino. Restaura el sello."
                        if self.checkpoint_index else "Yun, restaura el sello del bosque. El guardián custodia su luz.")
        self.message_time = 4.0 if self.checkpoint_index else 6.0
        self.camera.follow(player, 0, immediate=True)
        self.kills = sum(not enemy.alive for enemy in self.enemies)
        self.hints.clear()
        self.checkpoint_burst_age = 10.0
        self.banner_title = self.lesson(player)[0]
        self.banner_age = 0.0
        self.seen_headings.add(self.banner_title)

    def lesson(self, player):
        x = player.rect.centerx
        if self.guardian.alive and self.guardian.alerted and x >= 1100:
            return "EL GUARDIÁN DEL SELLO", "Esquiva, castiga su recuperación y devuelve sus flechas."
        if x < 215:
            return "EL SENDERO DESPIERTA", "A / D  moverse     J  cortar el bambú"
        if x < 510:
            return "EL FILO Y EL CHI", "J encadena tres golpes. La espada recupera Chi; K lo consume."
        if x < 824:
            return "DEVUELVE LA TORMENTA", "J intercepta y devuelve las flechas. Cada devolución restaura Chi."
        if x < 1200:
            return "EL CLARO DE LA PRUEBA", "Combina salto, dash, espada y devolución."
        return "EL GUARDIÁN DEL SELLO", "Esquiva, castiga su recuperación y devuelve sus flechas."

    def draw_background(self, surface):
        if self.use_panorama:
            self._draw_layer(surface, "panorama", .30)
            return
        for layer, factor in (("sky", 0), ("far", .15), ("mid", .45)):
            self._draw_layer(surface, layer, factor)

    def _draw_layer(self, surface, layer, factor):
        image = self.assets.image(f"bg.forest.{layer}")
        width = image.get_width()
        offset = round(self.camera.x * factor) % width
        surface.blit(image, (-offset, 0))
        if offset:
            surface.blit(image, (width - offset, 0))

    def draw_world(self, surface, debug=False):
        real_tiles = self.assets.is_real("tiles.forest")
        for solid in self.ground + self.platforms:
            if not self.camera.view.colliderect(solid):
                continue
            for y in range(solid.top, solid.bottom, 16):
                for x in range(solid.left, solid.right, 16):
                    top = y == solid.top
                    if real_tiles:
                        index = 4 if solid in self.platforms else (0 if top else 1)
                        if top and solid not in self.platforms:
                            index = 2 if x == solid.left else 3 if x + 16 == solid.right else 0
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
        for number, feet in enumerate(((80, 320), (824, 320))):
            active = number == 0 or self.checkpoint_index == 1
            self._draw_checkpoint(surface, feet, active, number == 1)
        # El sello es decoración: su geometría visual no altera las colisiones.
        x, y = self.camera.point((1496, 320))
        pygame.draw.rect(surface, (68, 64, 61), (x - 3, y - 76, 6, 76))
        pygame.draw.rect(surface, (136, 57, 56), (x - 19, y - 76, 32, 5))
        pygame.draw.rect(surface, (240, 183, 98), (x - 17, y - 68, 14, 20))
        pygame.draw.line(surface, (196, 102, 74), (x - 10, y - 68), (x - 10, y - 48), 2)
        self._draw_seal(surface)
        if not self.bonus_collected:
            bx, by = self.camera.point(self.bonus_rect.center)
            by += round(math.sin(self.time * 4) * 3)
            pygame.draw.circle(surface, (22, 43, 35), (bx, by), 12)
            pygame.draw.circle(surface, cfg.COLORS["gold"], (bx, by), 11, 1)
            pygame.draw.line(surface, cfg.COLORS["jade"], (bx - 5, by), (bx + 5, by), 3)
            pygame.draw.line(surface, cfg.COLORS["jade"], (bx, by - 5), (bx, by + 5), 3)
        for bamboo in self.bamboos:
            bamboo.draw(surface, self.camera, debug)
        for enemy in self.enemies:
            enemy.draw(surface, self.camera, debug)
        if debug:
            pygame.draw.rect(surface, (209, 141, 248), self.camera.rect(self.checkpoint_trigger), 1)
            for solid in self.ground:
                pygame.draw.rect(surface, (106, 222, 158), self.camera.rect(solid), 1)
            for platform in self.platforms:
                pygame.draw.rect(surface, (103, 196, 241), self.camera.rect(platform), 1)

    def _draw_seal(self, surface):
        x, y = self.camera.point((1496, 247))
        restored = self.restoration_age >= 0
        color = cfg.COLORS["jade"] if restored else (157, 93, 106)
        glow = pygame.Surface((112, 112), pygame.SRCALPHA)
        if restored:
            intensity = min(1, self.restoration_age / .8)
            for radius, alpha in ((52, 15), (40, 24), (30, 36)):
                pygame.draw.circle(glow, (*color, round(alpha * intensity)), (56, 56), radius)
            surface.blit(glow, (x - 56, y - 56))
        pygame.draw.circle(surface, (20, 32, 36), (x, y), 25)
        pygame.draw.circle(surface, color, (x, y), 24, 2)
        for i in range(4):
            angle = i * math.tau / 4 + (self.time * .3 if restored else .35)
            px, py = x + round(math.cos(angle) * 16), y + round(math.sin(angle) * 16)
            pygame.draw.rect(surface, color, (px - 3, py - 3, 6, 6), 1)
        if restored:
            for i in range(20):
                phase = (self.restoration_age * .4 + i / 20) % 1
                angle = i * 2.4 + self.restoration_age * .4
                radius = 25 + phase * 36
                px = x + round(math.cos(angle) * radius)
                py = y + round(math.sin(angle) * radius - phase * 12)
                pygame.draw.rect(surface, color, (px, py, 2, 2))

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
        if not self.use_panorama:
            self._draw_layer(surface, "foreground", 1.15)
        for i, (x, y, _, _) in enumerate(self.leaves):
            sway = math.sin(self.time * 1.7 + i * 2.1)
            point = self.camera.point((x + sway * 9, y + math.cos(self.time + i) * 2))
            if -8 < point[0] < 648:
                leaf = self.leaf_images[0 if sway < -.35 else 2 if sway > .35 else 1]
                surface.blit(leaf, leaf.get_rect(center=point))
