"""Recorrido reproducible mediante entradas normales y el bucle real de Game.

python tools/verify_demo.py [--visible]
Sin teletransportes, daño artificial, invulnerabilidad ni bajas concedidas.
"""
import argparse
import json
import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import settings as cfg
from main import Game


class DemoPilot:
    def __init__(self):
        self.previous_x = 0
        self.blocked = 0

    def actions(self, game):
        player, world = game.player, game.level
        x = player.rect.centerx
        targets = [t for t in world.damageable_targets() if t.alive]
        target = min(targets, key=lambda t: abs(t.rect.centerx - x)) if targets else None
        goal = target.rect.centerx if target else 1490
        direction = 1 if goal > x else -1
        distance = abs(goal - x)
        held, pressed = {"jump": True}, set()
        practice = target is world.enemies[1]
        ranged_guardian = target is world.guardian and world.guardian.phase == 2
        if practice or ranged_guardian:
            goal = target.rect.centerx - 115
            if abs(x - goal) > 3:
                held["right" if goal > x else "left"] = True
            elif player.facing < 0:
                held["right"] = True
            for arrow in game.combat.projectiles:
                if arrow.team == "enemy" and arrow.velocity.x < 0 and 20 < arrow.position.x - x < 68:
                    if player.combo < 0 or player.attack_time > cfg.SWORD_DURATION[player.combo] - .11:
                        pressed.add("sword")
        else:
            if target and target is not world.guardian and distance < 400:
                # El arquero de práctica se resuelve exclusivamente devolviendo flechas.
                held["chi"] = not practice
            overlap = (target and player.rect.bottom - 32 < target.rect.bottom
                       and player.rect.bottom - 4 > target.rect.top)
            stop = target and distance < 38 and overlap and player.facing == direction
            if not stop:
                held["right" if direction > 0 else "left"] = True
            if target and distance < 62 and player.facing == direction:
                if player.combo < 0 or player.attack_time >= cfg.SWORD_DURATION[player.combo] - .10:
                    pressed.add("sword")

        self.blocked = self.blocked + 1 if x == self.previous_x and (held.get("left") or held.get("right")) else 0
        jump = ((direction > 0 and 465 < x < 505)
                or (direction < 0 and 586 < x < 625) or self.blocked > 15)
        if target and target.rect.bottom < player.rect.bottom - 20 and distance < 100:
            jump = True
        if player.on_ground and jump:
            pressed.add("jump")
            self.blocked = 0
        self.previous_x = x
        return held, pressed


def apply_actions(game, held, pressed):
    keys = {"left": pygame.K_a, "right": pygame.K_d, "jump": pygame.K_SPACE,
            "chi": pygame.K_k}
    game.held_keys = {key for action, key in keys.items() if held.get(action)}
    game.pending.update(pressed)


def run_route(game, *, output=None, visible=False):
    pilot = DemoPilot()
    captured = set()
    phases = set()
    guardian_reflections = 0
    last_reflections = 0
    min_health = cfg.PLAYER_HEALTH

    def capture(name):
        if output and name not in captured:
            game.draw()
            pygame.image.save(game.canvas, str(output / f"demo_{name}.png"))
            captured.add(name)

    capture("inicio")
    for tick in range(12000):
        if visible:
            game.handle_events(pygame.event.get())
            if not game.running:
                raise RuntimeError("Recorrido cerrado antes de terminar")
        if not game.paused and game.combat.hitstop <= 0:
            held, pressed = pilot.actions(game)
            apply_actions(game, held, pressed)
        game.step()
        min_health = min(min_health, game.player.health)
        assert game.player.health > 0, f"Derrota en tick {tick}, x={game.player.rect.centerx}"
        if game.player.combo >= 0 and 300 < game.player.rect.centerx < 500:
            capture("combate")
        if game.combat.reflections > last_reflections:
            if game.level.guardian.alerted:
                guardian_reflections += game.combat.reflections - last_reflections
            capture("devolucion")
        last_reflections = game.combat.reflections
        if game.level.checkpoint_index:
            capture("checkpoint")
        guardian = game.level.guardian
        if guardian.alerted and guardian.alive:
            phases.add(guardian.phase)
            if guardian.state == "prepare":
                capture("guardian")
            if guardian.state in ("ranged_prepare", "volley"):
                capture("guardian_fase2")
        if game.level.restoration_age >= .5:
            capture("sello")
        if visible:
            game.draw()
            game.clock.tick(cfg.TARGET_FPS * 2)
        if game.level.finished:
            capture("victoria")
            break
    assert game.level.finished, f"No llegó a la salida: x={game.player.rect.centerx}, guardian={guardian.health}, state={guardian.state}"
    assert phases == {1, 2}, phases
    assert guardian_reflections > 0, "La segunda fase debe aprovechar al menos una devolución"
    result = dict(steps=tick + 1, simulated_seconds=round((tick + 1) * cfg.FIXED_DT, 2),
                  kills=game.level.kills, health=game.player.health, min_health=min_health,
                  reflections=game.combat.reflections, guardian_reflections=guardian_reflections,
                  guardian_phases=sorted(phases), checkpoint=game.level.checkpoint_index,
                  victory=game.level.finished, captures=sorted(captured))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visible", action="store_true", help="Muestra el recorrido automático en una ventana")
    args = parser.parse_args()
    logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
    output = ROOT / "artifacts"
    output.mkdir(exist_ok=True)
    game = Game(headless=not args.visible)
    try:
        result = run_route(game, output=output, visible=args.visible)
        (output / "demo_verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
