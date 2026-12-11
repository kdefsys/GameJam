"""Eventos y presentación del mercado; comparte física, combate e inventario."""
import copy
import pygame
import settings as cfg
from levels import Level, TutorialHint
from level_data import MARKET_DEFINITION
from assets_loader import CATALOG
from obstacles import Cart, StoneWall


class MarketLevel(Level):
    supports_wall_charge = True

    @property
    def charge_duration(self):
        return self.balance.CHARGE_DURATION

    def _make_encounters(self):
        super()._make_encounters()
        self.carts = [Cart(self.assets, (x, cfg.GROUND_Y)) for x in self.balance.CART_FEET]
        self.stone_walls = [StoneWall(self.assets, x) for x in self.balance.STONE_WALL_X]
        self.escort = [enemy for enemy in self.enemies if enemy.squad == "market.escort"]
        self.escort_gate = pygame.Rect(self.balance.ESCORT_GATE_X, 192, 16, 128)

    @property
    def guards_remaining(self):
        return sum(enemy.alive for enemy in self.escort)

    def obstacle_solids(self):
        solids = super().obstacle_solids() + [o.rect for o in self.carts + self.stone_walls if o.alive]
        if self.guards_remaining:
            solids.append(self.escort_gate)
        return solids

    def projectile_solids(self):
        return super().projectile_solids() + self.obstacle_solids()

    def damageable_targets(self):
        return super().damageable_targets() + self.carts

    def charge_target(self, player):
        if player.health <= 0:
            return None
        for wall in self.stone_walls:
            if not wall.alive or not (player.rect.top < wall.rect.bottom and player.rect.bottom > wall.rect.top):
                continue
            distance = (wall.rect.left - player.rect.right if player.facing > 0
                        else player.rect.left - wall.rect.right)
            if -2 <= distance <= 54:
                return wall
        return None

    def release_charge(self, player, wall, charge):
        if wall is None or wall is not self.charge_target(player):
            return False
        if charge + 1e-9 < self.charge_duration:
            self.message, self.message_time = "Mantén J hasta llenar la barra y suéltalo.", 2.0
            self.assets.play("empty")
            return False
        if wall.receive_hit(2, player.rect.centerx, charged=True):
            self.complete_tutorial("stone_wall")
            self.message, self.message_time = "Muralla rota. Sigue avanzando.", 2.2
            return True
        return False

    def claim_attack(self, enemy):
        # Combinar arco/espada sin superponer dos cortes sobre Yun.
        if enemy.kind != "archer":
            melee = sum(e is not enemy and e.alive and e.kind != "archer"
                        and e.state in ("prepare", "strike") for e in self.enemies)
            if melee >= self.balance.MAX_MELEE_ATTACKERS:
                return False
        return super().claim_attack(enemy)

    def __init__(self, assets, progression=None, *, max_health=cfg.PLAYER_HEALTH):
        self.lian_clue_seen = False
        self.event_times = {}
        super().__init__(assets, progression, MARKET_DEFINITION, max_health=max_health)
        self.clue_trigger = pygame.Rect(self.balance.CLUE_X - 56, 224, 128, 96)
        self.checkpoint_state = self._snapshot()

    @property
    def objective(self):
        if self.lian_clue_seen:
            return "Sigue el camino a la Fortaleza del Tigre"
        if self.guards_remaining:
            return "Vence a la escolta del transporte"
        return "Busca la cinta roja en el carro"

    def _snapshot(self):
        state = super()._snapshot()
        state.update(lian_clue_seen=self.lian_clue_seen,
                     event_times=self.event_times.copy(), time=self.time,
                     seen_headings=self.seen_headings.copy(),
                     obstacles=[(o.health, o.break_age) for o in self.carts + self.stone_walls])
        return state

    def skip_intro(self):
        # Omitir cualquier texto solo cambia su presentación.
        if self.finished:
            self.outro_skipped = True
        self.message_time = 0.0
        self.intro_skipped = True

    def lesson(self, player):
        for left, right, _, title in self.balance.STAGES:
            if left <= player.rect.centerx < right:
                return title, self.objective
        return self.balance.STAGES[-1][3], self.objective

    def update(self, dt, player, combat):
        if self.finished:
            return
        self.time += dt
        self.banner_age += dt
        self.checkpoint_burst_age += dt
        self.message_time = max(0, self.message_time - dt)
        self.tutorial_feedback_time = max(0, self.tutorial_feedback_time - dt)
        self.squad_cooldowns = {k: max(0, v - dt) for k, v in self.squad_cooldowns.items()}
        self.camera.follow(player, dt)
        self.update_materials(player)
        for obstacle in self.carts + self.stone_walls:
            if not obstacle.alive:
                obstacle.break_age += dt
        troops = [e for e in self.enemies if e.alive]
        nearest = min(troops, key=lambda e: abs(e.rect.centerx - player.rect.centerx), default=None)
        self.active_squad = nearest.squad if nearest else None
        for enemy in self.enemies:
            enemy.update(dt, self, player, combat)
        self.kills = sum(not e.alive for e in self.enemies)
        if player.health <= 0:
            return
        if (not self.supplies_collected and player.rect.colliderect(self.supplies_rect)):
            self.supplies_collected = True
            heal, chi = self.balance.SUPPLIES_HEALTH, self.balance.SUPPLIES_CHI
            player.health = min(player.max_health, player.health + heal)
            player.chi = min(cfg.CHI_MAX, player.chi + chi)
            self.assets.play("pickup")
            combat.burst(self.supplies_rect.center, "restore", 12)
            self.message, self.message_time = f"Provisiones: +{heal} vida y +{chi} Chi.", 2.5
        if (not self.guards_remaining and not self.lian_clue_seen
                and self.clue_trigger.colliderect(player.rect)):
            self.lian_clue_seen = True
            self.event_times["clue"] = self.time
            self.message, self.message_time = self.balance.CLUE_TEXT, 4.0
            self.assets.play("pickup")
            combat.burst((self.balance.CLUE_X, 270), "restore", 12)
        for index, x in enumerate(self.balance.CHECKPOINTS, 1):
            trigger = pygame.Rect(x - 16, 224, 32, 96)
            if index == len(self.balance.CHECKPOINTS):
                # Cruzar la zona de salida guarda la pista incluso durante un salto.
                reached = self.lian_clue_seen and player.rect.right > trigger.left
            else:
                reached = trigger.colliderect(player.rect)
            if self.checkpoint_index >= index or not reached:
                continue
            self.checkpoint_index, self.checkpoint_trigger = index, trigger
            self.checkpoint_feet = (x, cfg.GROUND_Y)
            self.checkpoint_burst_age = 0.0
            player.health, player.chi = player.max_health, cfg.CHI_MAX
            self.entry_max_health = player.max_health
            self.event_times[f"checkpoint{index}"] = self.time
            self.checkpoint_state = self._snapshot()
            self.assets.play("checkpoint")
            # Mantener el texto de la pista si todavía está visible.
            if self.message_time <= 0:
                self.message, self.message_time = "El farol guarda tu progreso. Vida y Chi restaurados.", 3.0
        if player.rect.centerx >= self.balance.LEVEL["exit_x"] - 16:
            if self.lian_clue_seen:
                self.finished, self.restoration_age = True, 0.0
                self.event_times["exit"] = self.time
                combat.projectiles.clear()
                combat.burst((self.balance.LEVEL["exit_x"], 270), "restore", 32)
                self.assets.play("restore")
            elif self.message_time <= 0:
                self.message, self.message_time = self.objective + ". Puedes volver por la calle.", 3.0
        self._update_guidance(dt, player)

    def _update_guidance(self, dt, player):
        title, _ = self.lesson(player)
        if title not in self.seen_headings:
            self.seen_headings.add(title)
            self.banner_title, self.banner_age = title, 0.0
        point = (player.rect.centerx, player.rect.top - 36)
        remaining = self.guards_remaining
        if remaining:
            if player.rect.centerx < self.balance.STAGES[-2][0]:
                key, text = "A/D", "Sigue el rastro del transporte →"
            else:
                nearest = min((enemy for enemy in self.escort if enemy.alive),
                              key=lambda enemy: abs(enemy.rect.centerx - player.rect.centerx))
                direction = "←" if nearest.rect.centerx < player.rect.centerx else "→"
                if nearest.kind == "archer" and nearest.rect.bottom < cfg.GROUND_Y:
                    key, text = "W", f"Arquero en el tejado {direction}"
                else:
                    key, text = "J", f"Guardia más cercano {direction}"
        elif not self.lian_clue_seen:
            direction = "←" if self.clue_trigger.right < player.rect.centerx else "→"
            key, text = "A/D", f"Busca la cinta roja en el carro {direction}"
        else:
            key, text = "A/D", "Hacia la Fortaleza del Tigre →"
        self.hints = {"objective": TutorialHint(key, text, point, 1.0)}
        wall = next((o for o in self.stone_walls if o.alive
                     and abs(o.rect.centerx - player.rect.centerx) < 150), None)
        cart = next((o for o in self.carts if o.alive
                     and abs(o.rect.centerx - player.rect.centerx) < 110), None)
        if wall or cart:
            obstacle = wall or cart
            text = "Despeja la calle; mantén J y suelta con barra llena" if wall else "Un golpe de espada para romperla"
            self.hints = {"obstacle": TutorialHint("J", text,
                          (obstacle.rect.centerx, obstacle.rect.top - 10), 1.0)}

    def restart(self, player, combat):
        state = self.checkpoint_state
        super().restart(player, combat)
        for obstacle, (health, age) in zip(self.carts + self.stone_walls, state["obstacles"]):
            obstacle.health, obstacle.break_age = health, age
        self.lian_clue_seen = state["lian_clue_seen"]
        self.event_times = copy.deepcopy(state["event_times"])
        self.time, self.seen_headings = state["time"], state["seen_headings"].copy()
        self.kills = sum(not e.alive for e in self.enemies)
        self.message, self.message_time = self.objective, 3.0
        self.hints.clear()
        self.tutorial_feedback = ""
        self.camera.follow(player, 0, immediate=True)

    def draw_world(self, surface):
        # Puestos decorativos; las plataformas transitables llevan un borde visible.
        for x, y, variant in self.balance.STALLS:
            if self.camera.view.inflate(192, 0).collidepoint(x, y):
                surface.blit(self.assets.image("prop.market_stalls", variant), self.camera.point((x - 48, y - 96)))
        for solid in self.ground + self.platforms:
            if not self.camera.view.colliderect(solid):
                continue
            for y in range(solid.top, solid.bottom, 16):
                for x in range(max(solid.left, int(self.camera.x) // 16 * 16),
                               min(solid.right, int(self.camera.x) + 656), 16):
                    index = 4 if solid in self.platforms else (5 if y == solid.top else 9) + (x // 16) % 4
                    surface.blit(self.assets.image("tiles.market", index), self.camera.point((x, y)))
        # Huellas de ruedas: decoración, sin simulación durante draw().
        for x in range(int(self.camera.x) // 96 * 96, min(self.width, int(self.camera.x) + 736), 96):
            for y in (314, 318):
                pygame.draw.line(surface, (99, 84, 64), self.camera.point((x, y)), self.camera.point((x + 60, y)))
        for cover in self.covers:
            if self.camera.view.colliderect(cover):
                surface.blit(self.assets.image("prop.market_cover"), self.camera.point(cover.topleft))
        for number, x in enumerate((80, *self.balance.CHECKPOINTS)):
            self._draw_checkpoint(surface, (x, 320), number <= self.checkpoint_index,
                                  number == self.checkpoint_index and number > 0)
        self._draw_escort_gate(surface)
        if self.camera.view.colliderect(self.clue_trigger):
            x = self.balance.CLUE_X
            surface.blit(self.assets.image("prop.prison_cart"), self.camera.point((x - 64, 232)))
            ax, ay = CATALOG["prop.lian_ribbon"].anchor
            surface.blit(self.assets.image("prop.lian_ribbon"), self.camera.point((x + 30 - ax, 259 - ay)))
            if not self.guards_remaining and not self.lian_clue_seen:
                cx, cy = self.camera.point((x + 30, 241 - int(self.time * 9) % 5))
                pygame.draw.polygon(surface, (251, 208, 130),
                                    ((cx - 5, cy - 4), (cx + 5, cy - 4), (cx, cy + 3)))
        if not self.supplies_collected:
            box = self.camera.rect(self.supplies_rect)
            pygame.draw.rect(surface, (128, 98, 63), box)
            pygame.draw.line(surface, cfg.COLORS["jade"], (box.centerx, box.top+5), (box.centerx, box.bottom-5), 3)
            pygame.draw.line(surface, cfg.COLORS["jade"], (box.left+4, box.centery), (box.right-4, box.centery), 3)
        for pickup in self.pickups:
            if pickup["quantity"]:
                surface.blit(self.assets.image("material." + pickup["material"]), self.camera.point(self.pickup_rect(pickup).topleft))
        self._draw_sign(surface, 224, False)
        self._draw_sign(surface, self.balance.LEVEL["exit_x"], True)
        for enemy in self.enemies:
            if self.camera.view.inflate(160, 100).colliderect(enemy.rect):
                enemy.draw(surface, self.camera)
        for obstacle in self.carts + self.stone_walls:
            if self.camera.view.inflate(128, 128).colliderect(obstacle.rect):
                obstacle.draw(surface, self.camera)

    def _draw_sign(self, surface, x, exit_sign):
        px, py = self.camera.point((x, 320))
        pygame.draw.rect(surface, (83, 58, 39), (px - 3, py - 75, 6, 75))
        pygame.draw.rect(surface, (37, 46, 41), (px - 28, py - 76, 56, 26))
        color = cfg.COLORS["jade"] if exit_sign and self.lian_clue_seen else cfg.COLORS["gold"]
        pygame.draw.line(surface, color, (px - 18, py - 63), (px + 18, py - 63), 3)
        pygame.draw.polygon(surface, color, ((px+19, py-63), (px+9, py-70), (px+9, py-56)))

    def _draw_escort_gate(self, surface):
        if not self.camera.view.colliderect(self.escort_gate):
            return
        x, y = self.camera.point(self.escort_gate.topleft)
        for side in (-8, 16):
            pygame.draw.rect(surface, (79, 56, 41), (x + side, y - 8, 8, 136))
            pygame.draw.line(surface, (141, 107, 72), (x + side + 1, y - 6),
                             (x + side + 1, y + 127))
        pygame.draw.rect(surface, (91, 61, 43), (x - 10, y - 12, 36, 12))
        if self.guards_remaining:
            for slat in (0, 6, 12):
                pygame.draw.rect(surface, (115, 72, 50), (x + slat, y, 4, 128))
            for height in (17, 64, 110):
                pygame.draw.rect(surface, (163, 108, 65), (x, y + height, 16, 5))
                pygame.draw.line(surface, (244, 195, 109), (x + 2, y + height + 1),
                                 (x + 13, y + height + 1))

    def draw_foreground(self, surface):
        pass  # Capa opcional omitida para no tapar ataques, cinta ni plataformas.
