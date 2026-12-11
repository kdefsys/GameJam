"""Verifica la fortaleza mediante eventos de teclado y pasos fijos de Game."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame

import fortress_balance as balance
from main import Game
import settings as cfg


class Pilot:
    def __init__(self, style="close", *, bait_leap=False):
        self.keys = set()
        self.style = style
        self.bait_leap = bait_leap

    def input(self, game, horizontal=0, *, chi=False, sword=False, jump=False, dash=False, interact=False):
        desired = set()
        if horizontal:
            desired.add(pygame.K_d if horizontal > 0 else pygame.K_a)
        if chi:
            desired.add(pygame.K_k)
        if jump or (pygame.K_w in self.keys and not game.player.on_ground):
            desired.add(pygame.K_w)
        pulses = {key for key, active in ((pygame.K_j, sword), (pygame.K_LSHIFT, dash),
                                         (pygame.K_e, interact)) if active}
        up = [pygame.event.Event(pygame.KEYUP, key=key) for key in sorted(self.keys - desired)]
        down = [pygame.event.Event(pygame.KEYDOWN, key=key) for key in sorted(desired - self.keys | pulses)]
        release = [pygame.event.Event(pygame.KEYUP, key=key) for key in sorted(pulses)]
        game.handle_events(up + down + release)
        self.keys = desired

    def tick(self, game):
        player, world = game.player, game.level
        if world.cinematic:
            self.input(game)
            return
        boss = world.guardian
        if world.throne is not None:
            self.fight_masters(game)
            return
        if boss.active:
            self.fight(game)
            return
        x = player.rect.centerx
        goal = balance.LEVEL["exit_x"]
        interact = False
        raised_seal = False
        if not world.puzzle_gate_open:
            seal = world.seals[world.seal_index]
            goal = seal.rect.centerx
            interact = abs(x - goal) < 30 and seal.rect.inflate(60, 4).colliderect(player.rect)
            raised_seal = seal.rect.bottom < cfg.GROUND_Y and abs(goal - x) <= 63 and not interact
        elif world.key_available and not world.key_collected:
            goal = world.key_x
            interact = abs(x - goal) < 56
        elif world.key_collected and not world.prison_gate_open:
            goal = balance.LEVEL["prison_gate_x"] - 25
            interact = abs(x - goal) < 30
        horizontal = (1 if goal > x else -1) if abs(goal - x) > 4 and not interact else 0
        ahead = [enemy for enemy in world.enemies if enemy.alive and enemy is not boss
                 and 0 < (enemy.rect.centerx - x) * horizontal < 190
                 and enemy.rect.bottom >= 297]
        sword = any(abs(enemy.rect.centerx - x) < 64 for enemy in ahead)
        chi = bool(ahead and not sword and any(enemy.kind != "shield_guard" for enemy in ahead))
        gap = next(((left, right) for left, right in balance.GAPS if left - 45 < x < right + 45), None)
        jump = raised_seal or any(26 < (cover.centerx - x) * horizontal < 56 for cover in world.covers)
        dash = False
        if gap and horizontal:
            near, far = gap if horizontal > 0 else gap[::-1]
            before = (near - x) * horizontal
            wide = abs(far - near) > 125
            if wide and not player.dash_ready and player.on_ground and 10 < before < 30:
                horizontal = 0
            else:
                jump |= 0 < before < (13 if abs(far - near) >= 112 else 24)
            dash = (wide and -100 < before < -36 and not player.on_ground
                    and player.velocity.y > -45 and player.dash_ready)
        jump |= any(t["kind"] == "spikes" and 21 < (t["x"] - x) * horizontal < 47 for t in world.traps)
        jump |= any(enemy.kind == "shield_guard" and 30 < abs(enemy.rect.centerx - x) < 60
                    for enemy in ahead)
        self.input(game, horizontal, chi=chi, sword=(sword or self.incoming(game)) and self.can_swing(player),
                   jump=jump and player.on_ground, dash=dash, interact=interact)

    def fight_masters(self, game):
        p = game.player
        bout = game.level.throne
        attacker = bout.attacker
        target = attacker or min(bout.masters, key=lambda master: abs(master.x - p.rect.centerx))
        dx = target.x - p.rect.centerx
        toward = 1 if dx > 0 else -1
        distance = abs(dx)
        incoming = self.incoming(game)
        jump = False
        horizontal = toward if distance > 43 else (toward if p.facing != toward else 0)
        if attacker and attacker.state in ("warn", "strike"):
            area = attacker.area(warning=attacker.state == "warn")
            if attacker.name == "shen":
                horizontal = toward if distance > 86 and attacker.state == "warn" else 0
            elif area.inflate(16, 0).colliderect(p.rect):
                horizontal = 0
                jump = p.on_ground and attacker.time >= attacker.rules["windup"] - .20
        sword = (incoming or (distance < 53 and p.facing == toward)) and self.can_swing(p)
        chi = bool(attacker is None or attacker.state == "recover") and 68 < distance < 210
        self.input(game, horizontal, sword=sword, chi=chi and p.facing == toward, jump=jump)

    @staticmethod
    def can_swing(player):
        return player.combo < 0 or player.attack_time > cfg.SWORD_DURATION[player.combo] - .10

    @staticmethod
    def incoming(game):
        p = game.player
        return any(shot.team == "enemy" and (shot.velocity.x * p.facing < 0)
                   and 28 < (shot.position.x - p.rect.centerx) * p.facing < 63
                   and p.rect.bottom - 44 < shot.position.y < p.rect.bottom + 4
                   for shot in game.combat.projectiles)

    def fight(self, game):
        p, boss = game.player, game.level.guardian
        x = p.rect.centerx
        dx = boss.rect.centerx - x
        toward = 1 if dx >= 0 else -1
        distance = abs(dx)
        move, state = boss.move_name, boss.state
        ranged = self.style == "ranged"
        desired_range = 190 if ranged else 56
        horizontal = toward if distance > desired_range + 12 else 0
        if ranged and distance < desired_range - 12:
            horizontal = -toward
        jump = sword = chi = dash = False
        if state in ("idle", "walk", "link", "feint") and self.style == "repeat":
            # Repite el mismo dash hasta que la pared obliga a volver a abrir espacio.
            if p.dash_ready and p.on_ground and x < boss.arena[1] - 90:
                horizontal, dash = 1, True
            elif p.on_ground:
                jump = True
        if state == "recover":
            if ranged and distance <= 250:
                horizontal = 0
            if horizontal == 0 and p.facing != toward:
                horizontal = toward
            sword = not ranged and distance < 78 and p.facing == toward
            chi = (ranged or distance >= 78) and p.facing == toward
            chi &= boss.timer + distance / cfg.CHI_SPEED < boss.recovery_duration
            if (self.style == "repeat" and p.dash_ready and p.on_ground
                    and x < boss.arena[1] - 90 and .32 <= boss.timer <= .48):
                horizontal, dash = 1, True
        elif move == "leap" and state in ("telegraph", "leap", "impact"):
            self.bait_leap = False
            left, right = boss.arena
            goals = [goal for goal in (boss.aim_x - 112, boss.aim_x + 112) if left + 12 < goal < right - 12]
            goal = min(goals, key=lambda spot: abs(x - spot))
            side = 1 if goal > boss.aim_x else -1
            horizontal = (1 if goal > x else -1) if abs(x - goal) > 8 else 0
            if not horizontal and p.facing == side:
                horizontal = -side
            dash = (abs(x - boss.aim_x) < 70 and abs(x - goal) > 90 and p.dash_ready)
            jump = (ranged and p.on_ground and not p.dash_time and state == "leap"
                    and boss.timer >= balance.BOSS["leap_flight"] - .17)
        elif state in ("telegraph", "attack"):
            area = boss.attack_area()
            half = p.rect.width // 2
            margin = half + 5
            if area.left - margin < x < area.right + margin:
                exits = [goal for goal in (area.left - margin, area.right + margin)
                         if boss.arena[0] + half <= goal <= boss.arena[1] - half]
                goal = min(exits, key=lambda spot: abs(x - spot))
                horizontal = 1 if goal > x else -1
                dash = move == "claw" and abs(x - goal) > 22 and p.dash_ready
                jump = (move == "breath" and p.on_ground and p.dash_time == 0
                        and (state == "attack" or boss.timer >= boss.windup - .18))
            else:
                horizontal = 0
        incoming = self.incoming(game)
        if self.bait_leap and state in ("arrival", "idle", "walk", "recover"):
            # Open a gap beyond breath range to exercise the leap and its reflected wave.
            horizontal = -toward if distance < 275 else 0
            sword = chi = False
        sword |= incoming
        self.input(game, horizontal, sword=sword and self.can_swing(p), chi=chi and not incoming,
                   jump=jump, dash=dash)


def run_route(game, output=None, *, visible=False):
    pilot = Pilot(bait_leap=True)
    game.level.guardian.rng.seed(36)
    captured, checkpoints, patterns, phases = set(), set(), set(), set()
    attack_log = []
    stage_entries, stage_damage = {}, {}
    first_attack = death_tick = None
    min_health = game.player.health
    entry = dict(health=game.player.health, chi=game.player.chi, upgrades=game.progression.levels.copy())
    dashes, jumps, deaths, damage, reflections, wave_reflections = 0, 0, 0, 0, 0, 0

    def capture(name):
        if output and name not in captured:
            game.draw()
            pygame.image.save(game.window.subsurface(game.viewport), output / f"after-{name}.png")
            captured.add(name)

    capture("start")
    for tick in range(18000):
        if visible:
            game.handle_events(pygame.event.get())
            if not game.running:
                raise RuntimeError("Ventana cerrada antes de la salida")
        if not game.paused and game.combat.hitstop <= 0:
            pilot.tick(game)
        p, w, c = game.player, game.level, game.combat
        old_dash, old_jumps, old_boss_state = p.dash_time, p.jumps, w.guardian.state
        old_damage, old_reflect = c.damage_received, c.reflections
        enemy_waves = [shot for shot in c.projectiles if shot.team == "enemy" and shot.kind == "wave"]
        game.step()
        dashes += old_dash <= 0 < p.dash_time
        jumps += p.jumps - old_jumps
        hit = c.damage_received - old_damage
        damage += hit
        reflections += c.reflections - old_reflect
        wave_reflections += sum(shot.reflected for shot in enemy_waves)
        min_health = min(min_health, p.health)
        x = p.rect.centerx
        for index, (left, right, _, title) in enumerate(balance.STAGES):
            if left <= x < right:
                stage_damage[title] = stage_damage.get(title, 0) + hit
                stage_entries.setdefault(title, tick)
                if (index > 0 and x >= left + (48 if index in (3, 4) else 280)):
                    capture(("entry", "gallery", "seals", "approach", "arena", "escape")[index])
                break
        if any(t["warning_phase"] for t in w.traps if abs(t["x"] - x) < 150):
            capture("trap")
        if w.checkpoint_index:
            checkpoints.add(w.checkpoint_index)
        if 1330 < x < 1560:
            capture("entry")
        if 4150 < x < 4235:
            capture("dragon")
        if not w.supplies_collected and 85 < w.supplies_rect.centerx - x < 115:
            capture("supplies")
        if w.lian_rescued and 45 < balance.LEVEL["exit_x"] - x < 75:
            capture("exit")
        if w.seal_index == 3 and x < 6380:
            capture("seal-complete")
        if w.cinematic_state:
            if w.cinematic_time > .55:
                capture(w.cinematic_state)
        if w.throne and w.throne.attacker:
            a = w.throne.attacker
            if a.state == "warn" and a.time >= .25:
                capture(f"master-{a.name}")
        if w.key_available and not w.key_collected:
            capture("key")
        if w.guardian.active:
            phases.add(w.guardian.phase)
            if w.guardian.state == "telegraph":
                attack = f"{w.guardian.phase}-{w.guardian.move_name}"
                patterns.add(attack)
                if old_boss_state != "telegraph":
                    attack_log.append(dict(pattern=attack, second=round(tick * cfg.FIXED_DT, 2),
                                           boss_health=w.guardian.health))
                if w.guardian.timer > .30:
                    capture(attack)
                if first_attack is None:
                    first_attack = tick
            if w.guardian.attack_rect:
                capture(f"active-{w.guardian.move_name}")
        if death_tick is None and not w.guardian.alive:
            death_tick = tick
        if reflections:
            capture("reflection")
        if p.health <= 0:
            deaths += 1
            if deaths > 3:
                break
            pilot.input(game)
            game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r),
                                pygame.event.Event(pygame.KEYUP, key=pygame.K_r)])
        if visible:
            game.draw()
            game.clock.tick(cfg.TARGET_FPS * 2)
        if w.finished:
            capture("victory")
            break

    def seconds(frame):
        return round(frame * cfg.FIXED_DT, 2)

    milestones = list(stage_entries.items())
    stages = {}
    for index, (title, start) in enumerate(milestones):
        end = milestones[index + 1][1] if index + 1 < len(milestones) else tick + 1
        stages[title] = {"entrada_s": seconds(start), "hasta_siguiente_s": seconds(end - start),
                         "daño": stage_damage[title]}
    result = dict(victory=w.finished, steps=tick + 1, seconds=seconds(tick + 1), entry=entry,
                  stages=stages, boss_seconds=(seconds(death_tick - first_attack)
                                               if first_attack is not None and death_tick is not None else None),
                  min_health=min_health, final_health=p.health, damage=damage, deaths=deaths,
                  restarts=min(deaths, 3), jumps=jumps, dashes=dashes, reflections=reflections,
                  wave_reflections=wave_reflections, phases=sorted(phases),
                  patterns=sorted(patterns), attack_log=attack_log, checkpoints=sorted(checkpoints), seals=w.seal_index,
                  key=w.key_collected, lian=w.lian_rescued, last_x=p.rect.centerx,
                  boss_remaining=w.guardian.health)
    if output:
        (output / "route.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def run_boss_trials(output=None):
    results = {}
    for style, offset in (("close", 55), ("ranged", 212), ("repeat", 110)):
        game = Game(headless=True, level="fortress")
        try:
            world, player, combat = game.level, game.player, game.combat
            boss = world.guardian
            boss.rng.seed(36)
            pilot = Pilot(style)
            for seal in world.seals:
                world.activate_seal(seal)
            world.skip_intro()
            player.teleport((boss.rect.centerx + offset, cfg.GROUND_Y))
            world.boss_intro_started = True
            boss.enter_arena()
            phases, captured = set(), set()
            attacks, dashes, counters = Counter(), Counter(), Counter()
            feints = links = peak_dash_bias = peak_jumps = 0
            committed = None

            def capture(name):
                if output and name not in captured:
                    game.draw()
                    pygame.image.save(game.window.subsurface(game.viewport), output / f"{style}-{name}.png")
                    captured.add(name)

            for _ in range(120 * 90):
                state, dash_time, health = boss.state, player.dash_time, boss.health
                if not world.cinematic and combat.hitstop <= 0:
                    pilot.fight(game)
                game.step()
                phases.add(boss.phase)
                if dash_time <= 0 < player.dash_time:
                    dashes[player.facing] += 1
                peak_dash_bias = max(peak_dash_bias, abs(boss._dash_bias()))
                peak_jumps = max(peak_jumps, len(boss.jumps))
                if state != boss.state:
                    if boss.state == "telegraph":
                        attacks[f"{boss.phase}-{boss.move_name}"] += 1
                        committed = boss.facing, boss.attack_area()
                    feints += boss.state == "feint"
                    links += boss.state == "link"
                if boss.state in ("telegraph", "attack", "leap", "impact"):
                    assert (boss.facing, boss.attack_area()) == committed
                if boss.attack_rect is not None:
                    assert boss.attack_rect == committed[1]
                    capture(f"active-{boss.move_name}")
                elif boss.state == "telegraph" and boss.timer >= .23:
                    capture(f"tell-{boss.move_name}")
                if state == "recover" and health > boss.health:
                    counters[str(boss.phase)] += health - boss.health
                if boss.vulnerable and boss.exhausted and boss.animation()[1] == 5:
                    capture("kneeling")
                if boss.state == "death" and boss.timer >= balance.BOSS["death_fade_start"]:
                    capture("death-fade")
                if world.key_available or player.health <= 0:
                    break

            game.draw()
            results[style] = dict(phases=sorted(phases), won=world.key_available, health=player.health,
                                  attacks=dict(attacks), dashes=dict(dashes), jumps=player.jumps,
                                  peak_dash_bias=peak_dash_bias, peak_jumps=peak_jumps,
                                  feints=feints, links=links, counter_damage=dict(counters))
        finally:
            pygame.quit()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--no-captures", action="store_true")
    parser.add_argument("--campaign", action="store_true", help="Llega por campaña con mejoras obtenidas al jugar.")
    parser.add_argument("--boss-trials", action="store_true", help="Prueba las tres fases con tres estilos de jugador.")
    args = parser.parse_args()
    output = ROOT / "artifacts/fortress"
    output.mkdir(parents=True, exist_ok=True)
    if args.boss_trials:
        results = run_boss_trials(None if args.no_captures else output)
        print(json.dumps(results, indent=2))
        for result in results.values():
            assert result["won"] and result["phases"] == [1, 2, 3], result
            assert set(result["counter_damage"]) == {"1", "2", "3"}, result
        assert results["repeat"]["peak_dash_bias"] > 0 and results["repeat"]["peak_jumps"] > 1, results["repeat"]
        return
    game = Game(headless=not args.visible, menu=not args.campaign,
                level="forest" if args.campaign else "fortress")
    try:
        def tap(key):
            game.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                pygame.event.Event(pygame.KEYUP, key=key)])

        if args.campaign:
            from verify_demo import run_route as forest_route
            from verify_market import run_route as market_route
            from progression_balance import RECIPES

            def advance():
                for key in sorted(game.held_keys):
                    game.handle_events([pygame.event.Event(pygame.KEYUP, key=key)])
                tap(pygame.K_RETURN)

            forest = forest_route(game, visible=args.visible)
            advance()
            assert game.level.definition.id == "market"
            market = market_route(game, visible=args.visible)
            tap(pygame.K_i)
            for recipe in RECIPES:
                box = next(box for box, action in game.ui.buttons if action == f"craft.{recipe}")
                pos = (box.centerx + game.offset[0], box.centery + game.offset[1])
                game.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos),
                                    pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos)])
            snapshot = game.progression.snapshot()
            max_health = game.player.max_health
            tap(pygame.K_ESCAPE)
            advance()
            assert game.level.definition.id == "fortress" and game.player.max_health == max_health
            assert game.progression.snapshot() == snapshot and any(game.progression.levels.values())
            result = run_route(game, visible=args.visible)
            result["campaign"] = dict(forest_seconds=forest["simulated_seconds"],
                                      market_seconds=market["simulated_seconds"],
                                      retained_inventory=snapshot)
            (output / "campaign.json").write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")
            print(json.dumps(result, ensure_ascii=True, indent=2))
            assert result["victory"], result
            return
        if not args.no_captures:
            game.draw()
            pygame.image.save(game.window.subsurface(game.viewport), output / "after-menu.png")
        for key in (pygame.K_DOWN, pygame.K_RETURN, pygame.K_DOWN, pygame.K_DOWN, pygame.K_RETURN):
            tap(key)
        if not args.no_captures:
            game.draw()
            pygame.image.save(game.window.subsurface(game.viewport), output / "after-selector.png")
        tap(pygame.K_RETURN)
        result = run_route(game, None if args.no_captures else output, visible=args.visible)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        assert result["victory"], result
        assert result["seals"] == 3 and result["key"] and result["lian"]
        assert result["checkpoints"] == [1, 2] and result["phases"] == [1, 2, 3]
        assert {pattern.split("-")[1] for pattern in result["patterns"]} == set(balance.BOSS_ATTACKS)
        assert result["dashes"] and result["wave_reflections"]
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
