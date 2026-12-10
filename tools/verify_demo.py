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
from forest_balance import LEVEL, STAGES, GAPS, CAPTAIN


class DemoPilot:
    def __init__(self):
        self.previous_x = 0
        self.blocked = 0
        self.captain_ranged_seen = False
        self.captain_reflections_start = None

    def actions(self, game):
        player, world = game.player, game.level
        x = player.rect.centerx
        targets = [t for t in world.damageable_targets() if t.alive]
        target = min(targets, key=lambda t: abs(t.rect.centerx - x)) if targets else None
        goal = target.rect.centerx if target else LEVEL["exit_x"]
        direction = 1 if goal > x else -1
        distance = abs(goal - x)
        held, pressed = {"jump": True}, set()
        archer = next((e for e in world.enemies if e.alive and e.kind == "archer"
                       and target and e.squad == getattr(target, "squad", None)
                       and abs(e.rect.centerx - x) < 550), None)
        captain = target is world.guardian
        if captain:
            if self.captain_reflections_start is None:
                self.captain_reflections_start = game.combat.reflections
            self.captain_ranged_seen = game.combat.reflections > self.captain_reflections_start
        ranged = captain and (target.state in ("guard", "ranged_prepare", "volley")
                              or any(p.team == "enemy" for p in game.combat.projectiles))
        if archer or ranged:
            shooter = archer or target
            goal = shooter.rect.centerx - 225
            if abs(x - goal) > 8:
                held["right" if goal > x else "left"] = True
            elif player.facing < 0:
                held["right"] = True
            for arrow in game.combat.projectiles:
                if (arrow.team == "enemy" and arrow.velocity.x < 0
                        and 22 < arrow.position.x - x < 68):
                    if player.facing < 0:
                        held.pop("left", None)
                        held["right"] = True
                    elif player.combo < 0 or player.attack_time > cfg.SWORD_DURATION[player.combo] - .11:
                        pressed.add("sword")
            if target is not shooter and distance < 70 and player.facing == direction:
                if player.combo < 0 or player.attack_time >= cfg.SWORD_DURATION[player.combo] - .10:
                    pressed.add("sword")
        else:
            if target and target is not world.guardian and distance < 320:
                # El tramo de acero se verifica con espada y posición.
                held["chi"] = not (STAGES[1][0] <= x < STAGES[1][1])
            overlap = (target and player.rect.bottom - 32 < target.rect.bottom
                       and player.rect.bottom - 4 > target.rect.top)
            stop = target and distance < 38 and overlap and player.facing == direction
            if not stop:
                held["right" if direction > 0 else "left"] = True
            if target and distance < 62 and player.facing == direction:
                if player.combo < 0 or player.attack_time >= cfg.SWORD_DURATION[player.combo] - .10:
                    pressed.add("sword")
            if captain and target.state in ("prepare", "strike"):
                held.pop("right", None)
                held.pop("left", None)
                held["left" if direction > 0 else "right"] = True
                if (target.state == "prepare" and target.timer > CAPTAIN["windup"] - .18
                        and distance < 190 and player.dash_ready):
                    pressed.add("dash")
                pressed.discard("sword")

        # Observar el ciclo completo antes de matar al capitán, usando solo movimiento.
        if captain and not self.captain_ranged_seen and not ranged:
            pressed.discard("sword")
            if target.state not in ("prepare", "strike"):
                held.pop("right", None)
                held.pop("left", None)
                if abs(distance - 160) > 4:
                    held["right" if distance > 160 else "left"] = True

        self.blocked = self.blocked + 1 if x == self.previous_x and (held.get("left") or held.get("right")) else 0
        jump = any((direction > 0 and left - (22 if right - left > 120 else 55) < x < left - 7)
                   or (direction < 0 and right + 7 < x < right + (22 if right - left > 120 else 55))
                   for left, right in GAPS) or self.blocked > 15
        if target and target.rect.bottom < player.rect.bottom - 20 and distance < 100:
            jump = True
        if player.on_ground and jump:
            # Esperar en terreno seguro cuando el siguiente hueco exige Conejo.
            needs_dash = any(right-left > 96 and left-55 < x < left for left, right in GAPS)
            if needs_dash and not player.dash_ready:
                held.pop("right", None)
                held.pop("left", None)
            else:
                pressed.add("jump")
            self.blocked = 0
        if (not player.on_ground and player.velocity.y > -100 and player.dash_ready
                and any(right-left > 96 and left - 8 < x < right for left, right in GAPS)):
            pressed.add("dash")
        self.previous_x = x
        return held, pressed


def apply_actions(game, held, pressed):
    keys = {"left": pygame.K_a, "right": pygame.K_d, "jump": pygame.K_SPACE,
            "chi": pygame.K_k, "sword": pygame.K_j}
    game.held_keys = {key for action, key in keys.items() if held.get(action)}
    game.pending.update(pressed)


def run_route(game, *, output=None, visible=False):
    pilot = DemoPilot()
    captured = set()
    phases = set()
    guardian_reflections = 0
    last_reflections = 0
    min_health = cfg.PLAYER_HEALTH
    stage_times = {}
    patterns = set()
    dashes = 0
    captain_start = None
    captain_end = None
    checkpoints = set()

    def capture(name):
        if output and name not in captured:
            game.draw()
            pygame.image.save(game.canvas, str(output / f"demo_{name}.png"))
            captured.add(name)

    capture("inicio")
    for tick in range(30000):
        if visible:
            game.handle_events(pygame.event.get())
            if not game.running:
                raise RuntimeError("Recorrido cerrado antes de terminar")
        if not game.paused and game.combat.hitstop <= 0:
            held, pressed = pilot.actions(game)
            dashes += "dash" in pressed
            apply_actions(game, held, pressed)
        game.step()
        min_health = min(min_health, game.player.health)
        assert game.player.health > 0, f"Derrota en tick {tick}, x={game.player.rect.centerx}"
        if any(.10 <= trail.age < .16 for trail in game.combat.trails):
            capture("conejo")
            if 2304 < game.player.rect.centerx < 2460:
                capture("salto_conejo")
        if game.player.combo >= 0 and STAGES[1][0] < game.player.rect.centerx < STAGES[1][1]:
            capture("combate")
        if any(e.alive and e.kind == "archer" and e.rect.bottom < cfg.GROUND_Y
               and abs(e.rect.centerx - game.player.rect.centerx) < 400 for e in game.level.enemies):
            capture("arquero_altura")
        if game.combat.reflections > last_reflections:
            if game.level.guardian.alerted:
                guardian_reflections += game.combat.reflections - last_reflections
            capture("devolucion")
        last_reflections = game.combat.reflections
        if game.level.checkpoint_index:
            capture("checkpoint")
            checkpoints.add(game.level.checkpoint_index)
            if game.level.checkpoint_index == 2:
                capture("checkpoint_capitan")
        for index, (left, right, _, _) in enumerate(STAGES):
            if left <= game.player.rect.centerx < right and index not in stage_times:
                stage_times[index] = round((tick + 1) * cfg.FIXED_DT, 2)
        guardian = game.level.guardian
        if guardian.state in ("prepare", "guard", "ranged_prepare"):
            patterns.add(guardian.state)
        if guardian.alerted and guardian.alive:
            if captain_start is None:
                captain_start = tick
            phases.add(guardian.phase)
            if guardian.state == "prepare":
                capture("guardian")
            if guardian.state == "guard":
                capture("capitan_guardia")
            if guardian.phase == 2 and guardian.state in ("ranged_prepare", "volley"):
                capture("guardian_fase2")
        if game.level.restoration_age >= .5:
            capture("salida")
        if not guardian.alive and captain_end is None:
            captain_end = tick
        if visible:
            game.draw()
            game.clock.tick(cfg.TARGET_FPS * 2)
        if game.level.finished:
            capture("victoria")
            break
    assert game.level.finished, f"No llegó a la salida: x={game.player.rect.centerx}, guardian={guardian.health}, state={guardian.state}"
    assert phases == {1, 2}, phases
    assert patterns == {"prepare", "guard", "ranged_prepare"}, patterns
    assert guardian_reflections > 0, "El capitán debe recibir al menos una devolución"
    result = dict(steps=tick + 1, simulated_seconds=round((tick + 1) * cfg.FIXED_DT, 2),
                  kills=game.level.kills, health=game.player.health, min_health=min_health,
                  reflections=game.combat.reflections, guardian_reflections=guardian_reflections,
                  guardian_phases=sorted(phases), checkpoint=game.level.checkpoint_index,
                  victory=game.level.finished, captures=sorted(captured),
                  stage_entry_seconds=stage_times, captain_patterns=sorted(patterns), dashes=dashes)
    result["checkpoints_reached"] = sorted(checkpoints)
    result["captain_seconds"] = round((captain_end - captain_start) * cfg.FIXED_DT, 2)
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
