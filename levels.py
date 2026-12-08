"""Sendero de Bambú, geometría, cámara, parallax y checkpoints del Bloque 1."""
from dataclasses import dataclass
import math
import random

import pygame

import settings as cfg
from enemies import BasicEnemy


@dataclass
class Camera:
    x: float = 0.0
    y: float = cfg.CAMERA_Y

    @property
    def view(self):
        return pygame.Rect(round(self.x), round(self.y), *cfg.INTERNAL_SIZE)

    def point(self, point):
        return round(point[0]) - round(self.x), round(point[1]) - round(self.y)

    def rect(self, rect):
        return rect.move(-round(self.x), -round(self.y))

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

    def receive_hit(self, damage, source_x):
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
                       pygame.Rect(224, 304, 32, 16), pygame.Rect(704, 288, 32, 32)]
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
        self.grass_cache = {}
        self.lantern_glow = pygame.Surface((64, 64), pygame.SRCALPHA)
        for radius, alpha in ((28, 10), (22, 16), (16, 23), (10, 32)):
            pygame.draw.circle(self.lantern_glow, (255, 177, 72, alpha), (32, 32), radius)
        self._make_encounters()
        rng = random.Random(48)
        self.leaves = [[rng.uniform(0, 1536), rng.uniform(30, 370),
                       rng.uniform(8, 20), rng.uniform(10, 22)] for _ in range(24)]
        leaf = assets.image("bg.forest.particle")
        self.leaf_images = [pygame.transform.rotate(leaf, angle) for angle in (-25, 0, 25)]

    def _make_encounters(self):
        self.bamboos = [Bamboo(self.assets, (176, 320)), Bamboo(self.assets, (640, 320)),
                        Bamboo(self.assets, (1120, 320))]
        self.enemies = [BasicEnemy(self.assets, "lancer", (432, 320)),
                        BasicEnemy(self.assets, "lancer", (768, 320)),
                        BasicEnemy(self.assets, "archer", (912, 272)),
                        BasicEnemy(self.assets, "lancer", (1248, 320)),
                        BasicEnemy(self.assets, "archer", (1400, 320))]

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
        self.camera.follow(player, dt)
        for bamboo in self.bamboos:
            if not bamboo.alive:
                bamboo.break_age += dt
        for enemy in self.enemies:
            enemy.update(dt, self, player, combat)
        self.kills = sum(not e.alive for e in self.enemies)
        if (player.health > 0 and self.checkpoint_index == 0 and player.on_ground
                and self.checkpoint_trigger.colliderect(player.rect)):
            self.checkpoint_index = 1
            self.checkpoint_feet = (824, 320)
            self.checkpoint_burst_age = 0.0
            player.health = cfg.PLAYER_HEALTH
            player.chi = cfg.CHI_MAX
            self.assets.play("checkpoint")
        if player.health > 0 and player.rect.centerx >= 1480 and all(not e.alive for e in self.enemies):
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
        if "move" not in self.tutorial_done:
            desired["move"] = ("A/D", "Moverse", (x, player.rect.bottom - 64))
        elif bamboo:
            desired[f"bamboo.{bamboo.feet[0]}"] = ("J", "Cortar", (bamboo.feet[0], bamboo.rect.top - 8))
        elif 180 < x < 265 and "root" not in self.tutorial_done:
            desired["root"] = ("ESP", "Saltar", (240, 283))
        elif 420 < x < 605 and "stream" not in self.tutorial_done:
            desired["stream"] = ("ESP", "Mantener salto", (544, 274))
        elif 275 < x < 430 and "chi" not in self.tutorial_done:
            desired["chi"] = ("K", "Disparar Chi", (x, player.rect.bottom - 64))
        elif x > 660 and "dash" not in self.tutorial_done:
            desired["dash"] = ("SHIFT", "Esquivar", (x, player.rect.bottom - 64))
        elif x > 1450:
            remaining = self.kills < len(self.enemies)
            desired["exit"] = ("J/K" if remaining else "A/D", "Despejar salida" if remaining else "Avanzar",
                               (1496, 234))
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
        # El tramo anterior queda resuelto al reanudar desde el segundo checkpoint.
        if self.checkpoint_index:
            for target in self.bamboos + self.enemies:
                if target.rect.centerx < self.checkpoint_feet[0]:
                    target.health = 0
                    if hasattr(target, "timer"):
                        target.timer = 2
        player.restore(self.checkpoint_feet)
        combat.projectiles.clear()
        combat.sparks.clear()
        self.finished = False
        self.camera.follow(player, 0, immediate=True)
        self.kills = sum(not enemy.alive for enemy in self.enemies)
        self.hints.clear()
        self.checkpoint_burst_age = 10.0
        self.banner_title = self.lesson(player)[0]
        self.banner_age = 0.0
        self.seen_headings.add(self.banner_title)

    def lesson(self, player):
        x = player.rect.centerx
        if x < 215:
            return "EL SENDERO DESPIERTA", "A / D  moverse     J  cortar el bambú"
        if x < 510:
            return "RAÍCES Y ARROYO", "W / ESPACIO  saltar     K  disparar Chi"
        if x < 710:
            return "CRUZA EL ARROYO", "Mantén salto para ganar altura. Shift: dash también en el aire."
        if x < 1070:
            return "LA EMBOSCADA", "El destello anuncia el ataque. Shift: esquiva; J: corta flechas."
        if x < 1470:
            return "CLARO DE LOS RECLUTAS", "Combina espada y Chi. Al atacar de cerca recuperas energía."
        return "SALIDA DEL BOSQUE", "Derrota a los soldados del sendero y alcanza el farol de salida."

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
        # Farol de salida y portal hechos con decoración provisional; no colisionan.
        x, y = self.camera.point((1496, 320))
        pygame.draw.rect(surface, (68, 64, 61), (x - 3, y - 76, 6, 76))
        pygame.draw.rect(surface, (136, 57, 56), (x - 19, y - 76, 32, 5))
        pygame.draw.rect(surface, (240, 183, 98), (x - 17, y - 68, 14, 20))
        pygame.draw.line(surface, (196, 102, 74), (x - 10, y - 68), (x - 10, y - 48), 2)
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
