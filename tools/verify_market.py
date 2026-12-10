"""Recorrido con teclas normales y Game.step(), sin alterar física ni conceder bajas."""
import argparse
import json
import logging
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
import settings as cfg
import market_balance as market
from main import Game
from tools.verify_demo import apply_actions
from tools.verify_demo import run_route as run_forest_route


class MarketPilot:
    def __init__(self):
        self.previous_x, self.blocked = 0, 0

    def actions(self, game):
        p, world = game.player, game.level
        x = p.rect.centerx
        target = min((e for e in world.enemies if e.alive),
                     key=lambda e: abs(e.rect.centerx-x), default=None)
        held, pressed = {"jump": True}, set()
        # Resolver los obstáculos con las mismas entradas que un jugador.
        if p.sword_charging:
            if p.sword_charge + 1e-9 >= world.charge_duration:
                return {}, {"sword_release"}
            return {"sword": True}, set()
        obstacle = next((o for o in sorted(world.carts + world.stone_walls, key=lambda o: o.rect.left)
                         if o.alive and -2 <= o.rect.left - p.rect.right <= 54), None)
        if obstacle is not None and p.on_ground:
            if p.facing < 0:
                return {"right": True}, set()
            if world.charge_target(p) is obstacle:
                return {"sword": True}, {"sword"} if p.combo < 0 else set()
            if obstacle.rect.left - p.rect.right > 28:
                return {"right": True}, set()
            return {}, {"sword"} if p.combo < 0 else set()
        if target:
            goal = target.rect.centerx
            distance = abs(goal-x)
            direction = 1 if goal > x else -1
            archer = next((e for e in world.enemies if e.alive and e.kind == "archer"
                           and e.squad == target.squad and abs(e.rect.centerx-x) < 550), None)
            clear_shot = archer and not any(box.clipline((x, p.rect.centery), archer.rect.center)
                                           for box in world.covers)
            if target.kind != "archer" and distance < 110:
                clear_shot = False
            if archer and clear_shot:
                goal = archer.rect.centerx - 220
                if abs(x-goal) > 8:
                    held["right" if goal > x else "left"] = True
                elif p.facing < 0:
                    held["right"] = True
                for arrow in game.combat.projectiles:
                    if arrow.team == "enemy" and arrow.velocity.x < 0 and 22 < arrow.position.x-x < 68:
                        if p.facing < 0:
                            held.pop("left", None)
                            held["right"] = True
                        elif p.combo < 0 or p.attack_time > cfg.SWORD_DURATION[p.combo]-.11:
                            pressed.add("sword")
                if target is not archer and distance < 70 and p.facing == direction:
                    if p.combo < 0 or p.attack_time >= cfg.SWORD_DURATION[p.combo]-.10:
                        pressed.add("sword")
            else:
                held["chi"] = distance < 300
                overlap = p.rect.bottom-32 < target.rect.bottom and p.rect.bottom-4 > target.rect.top
                if not (distance < 38 and overlap and p.facing == direction):
                    held["right" if direction > 0 else "left"] = True
                if distance < 62 and p.facing == direction:
                    if p.combo < 0 or p.attack_time >= cfg.SWORD_DURATION[p.combo]-.10:
                        pressed.add("sword")
        else:
            goal = market.CLUE_X if not world.lian_clue_seen else market.LEVEL["exit_x"]
            held["right" if goal > x else "left"] = True
        moving = held.get("left") or held.get("right")
        danger = any(e.alive and e.kind != "archer" and abs(e.rect.centerx-x) < 110
                     and e.state == "prepare" and e.timer >= .25 for e in world.enemies)
        if p.on_ground and danger:
            pressed.add("jump")
        self.blocked = self.blocked+1 if moving and x == self.previous_x else 0
        if p.on_ground and (self.blocked > 15 or (target and target.rect.bottom < p.rect.bottom-20
                                                and abs(target.rect.centerx-x) < 100)):
            pressed.add("jump")
            self.blocked = 0
        self.previous_x = x
        return held, pressed


def run_route(game, *, output=None, visible=False):
    pilot = MarketPilot()
    min_health, stage_times, captured = game.player.health, {}, set()
    damage_taken, previous_health, simultaneous, mixed_attacks = 0, game.player.health, 0, False
    encounter_stats = {}
    def capture(name):
        if output and name not in captured:
            output.mkdir(parents=True, exist_ok=True)
            game.draw()
            pygame.image.save(game.window, str(output / f"market_{name}.png"))
            captured.add(name)
    capture("entry")
    for tick in range(30000):
        if visible:
            game.handle_events(pygame.event.get())
            assert game.running, "Ventana cerrada antes de terminar"
        if not game.paused and game.combat.hitstop <= 0:
            apply_actions(game, *pilot.actions(game))
        game.step()
        damage = max(0, previous_health - game.player.health)
        damage_taken += damage
        previous_health = game.player.health
        attacking = [e for e in game.level.enemies if e.alive and e.state in ("prepare", "strike")]
        simultaneous = max(simultaneous, len(attacking))
        mixed_attacks |= (any(e.kind == "archer" for e in attacking)
                          and any(e.kind != "archer" for e in attacking))
        assert len(attacking) <= market.COMMON["max_attackers"], "Exceso de ataques simultáneos"
        assert sum(e.kind != "archer" for e in attacking) <= market.MAX_MELEE_ATTACKERS, "Cortes superpuestos"
        squad = game.level.active_squad
        if any(e.squad == squad and e.alerted and e.alive for e in game.level.enemies):
            stats = encounter_stats.setdefault(squad, dict(min_health=game.player.health, damage_taken=0))
            stats["min_health"] = min(stats["min_health"], game.player.health)
            stats["damage_taken"] += damage
        if attacking:
            capture("crossfire" if mixed_attacks else "combat")
        if squad == "market.escort" and attacking:
            capture("escort")
        assert game.player.rabbit_owned and game.level.rabbit_owned, "Yun conserva el Conejo durante todo el recorrido"
        min_health = min(min_health, game.player.health)
        assert game.player.health > 0, f"Derrota en tick {tick}, x={game.player.rect.centerx}"
        for i, (left, right, _, _) in enumerate(market.STAGES):
            if left <= game.player.rect.centerx < right and i not in stage_times:
                stage_times[i] = round((tick+1)*cfg.FIXED_DT, 2)
                capture(f"sector{i}")
        if game.level.lian_clue_seen:
            capture("clue")
        if visible:
            game.draw()
            game.clock.tick(cfg.TARGET_FPS*2)
        if game.level.finished:
            capture("victory")
            break
    assert game.level.finished, f"Sin salida: x={game.player.rect.centerx}, vivos={[(e.kind,e.rect.centerx,e.health,e.state) for e in game.level.enemies if e.alive]}"
    assert game.level.rabbit_owned and game.level.lian_clue_seen
    assert game.level.checkpoint_index == len(market.CHECKPOINTS)
    assert mixed_attacks, "No se observó presión conjunta de arco y espada"
    return dict(simulated_seconds=round((tick+1)*cfg.FIXED_DT, 2),
                min_health=min_health, health=game.player.health, kills=game.level.kills,
                damage_taken=damage_taken, max_simultaneous_attacks=simultaneous,
                mixed_attacks=mixed_attacks,
                encounters=encounter_stats,
                reflections=game.combat.reflections, stage_entry_seconds=stage_times,
                event_times={k:round(v,2) for k,v in game.level.event_times.items()},
                checkpoint=game.level.checkpoint_index, rabbit_owned=game.level.rabbit_owned,
                lian_clue_seen=game.level.lian_clue_seen, victory=game.level.finished,
                walls_broken=sum(not o.alive for o in game.level.stone_walls),
                carts_broken=sum(not o.alive for o in game.level.carts),
                captures=sorted(captured), base_stats=game.progression.levels.copy())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--from-forest", action="store_true", help="Verificar también la campaña 1 → 2 con victoria real del bosque.")
    args = parser.parse_args()
    logging.getLogger("assets_loader").setLevel(logging.CRITICAL)
    game = Game(headless=not args.visible, level="forest" if args.from_forest else "market")
    try:
        forest_result = None
        if args.from_forest:
            forest_result = run_forest_route(game, visible=args.visible)
            assert game.level.finished and not game.level.guardian.alive
            game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                                pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN)])
            assert game.level.definition.id == "market"
        entry_health = game.player.max_health
        entry_progress = game.progression.snapshot()
        output = ROOT / "artifacts" / "market" / "hard_mode"
        result = run_route(game, output=output, visible=args.visible)
        if forest_result:
            result.update(forest=forest_result, entry_max_health=entry_health, entry_progress=entry_progress)
        filename = "campaign_verification.json" if args.from_forest else "verification.json"
        (output / filename).write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
