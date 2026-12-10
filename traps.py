"""Lanzador fijo anticipado. Dibujar no modifica el ciclo ni emite flechas."""
import pygame
import settings as cfg


class ArrowLauncher:
    def __init__(self, assets, key, mouth, facing, balance):
        self.assets, self.id = assets, key
        self.mouth, self.facing, self.balance = mouth, facing, dict(balance)
        self.rect = pygame.Rect(mouth[0] - 16, mouth[1] - 16, 32, 32)
        self.phase, self.timer, self.activated, self.shots = "idle", 0.0, False, 0

    def snapshot(self):
        return dict(id=self.id, phase=self.phase, timer=self.timer,
                    activated=self.activated, shots=self.shots)

    def restore(self, state):
        if state["id"] != self.id:
            raise ValueError("Lanzador distinto al checkpoint")
        for key in ("phase", "timer", "activated", "shots"):
            setattr(self, key, state[key])

    def update(self, dt, world, player, combat):
        if player.health <= 0 or world.finished:
            return
        visible = world.camera.view.contains(self.rect)
        busy = any(e.alive and e.alerted and abs(e.rect.centerx - player.rect.centerx) < 440
                   for e in world.enemies)
        if self.phase == "idle":
            if visible and not busy:
                self.phase, self.timer, self.activated = "warning", 0.0, True
                self.assets.play("bow_draw")
                world.complete_tutorial("launcher")
            return
        self.timer += dt
        if self.phase == "warning" and self.timer + 1e-9 >= self.balance["warning"]:
            combat.emit_arrow(self.mouth, (self.facing, 0), speed=self.balance["speed"],
                              damage=self.balance["damage"], lifetime=self.balance["lifetime"])
            self.phase, self.timer = "fire", 0.0
            self.shots += 1
        elif self.phase == "fire":
            self.phase, self.timer = "rest", 0.0
        elif self.phase == "rest" and self.timer + 1e-9 >= self.balance["rest"]:
            self.phase, self.timer = "idle", 0.0

    def draw(self, surface, camera):
        index = {"idle": 0, "warning": 1, "fire": 2, "rest": 3}[self.phase]
        surface.blit(self.assets.image("trap.launcher", index, facing=self.facing),
                     camera.point(self.rect.topleft))
        if self.phase == "warning":
            x, y = camera.point(self.mouth)
            # El carril y el reloj siguen visibles al abandonar el encuadre.
            x = max(16, min(cfg.INTERNAL_WIDTH - 16, x))
            pygame.draw.circle(surface, cfg.COLORS["gold"], (x, y), 19, 2)
            pygame.draw.line(surface, cfg.COLORS["red"], (x, y), (x + self.facing * 105, y), 2)
            width = round(32 * min(1, self.timer / self.balance["warning"]))
            pygame.draw.rect(surface, cfg.COLORS["gold"], (x - 16, y - 26, width, 3))
