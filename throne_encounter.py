"""Human combat and the fixed-step fusion in the Fortress throne room."""
from bisect import bisect_right
import math

import pygame

from assets_loader import CATALOG
from combat import Projectile
from fortress_balance import FUSION, FUSION_FRAME_ENDS, MASTERS, MASTERS_BOUT
import settings as cfg


def progress(time, start, end):
    return max(0.0, min(1.0, (time - start) / (end - start)))


def ease(t):
    return t * t * (3 - 2 * t)


def draw_at(surface, assets, key, point, index=0, animation="default", facing=1, alpha=255):
    image = assets.image(key, index, animation, facing)
    if alpha != 255:
        image = image.copy()
        image.set_alpha(alpha)
    ax, ay = CATALOG[key].anchor
    surface.blit(image, (point[0] - ax, point[1] - ay))


class Master:
    is_enemy = True

    def __init__(self, name, origin):
        self.name = name
        self.rules = MASTERS[name]
        self.key = f"boss.{name}"
        self.pose_key = f"fortress.master_{name}"
        self.home = origin + self.rules["offset"]
        self.x = float(self.home)
        self.rect = CATALOG[self.key].world_rect((self.home, cfg.GROUND_Y))
        self.alive = True
        self.facing = -1
        self.state = "idle"
        self.age = 0.0
        self.time = 0.0
        self.reel = 0.0
        self.reel_direction = 1
        self.last_hit = None
        self.contact = False
        self.launch_x = self.home
        self.lunge_x = self.home

    def move_toward(self, x, amount):
        left, right = MASTERS_BOUT["arena"]
        x = max(left + 23, min(right - 23, x))
        self.x += max(-amount, min(amount, x - self.x))
        self.rect.midbottom = (round(self.x), cfg.GROUND_Y)

    def receive_hit(self, damage, source_x, *, attack_kind="sword", finisher=False):
        if not self.alive:
            return False
        self.last_hit = "damage"
        self.reel = MASTERS_BOUT["hit_reaction"]
        self.reel_direction = 1 if source_x <= self.x else -1
        # Wounds open a visual stagger while all three remain available for the fusion.
        return True

    def begin_turn(self, player, assets):
        self.state, self.time, self.contact = "warn", 0.0, False
        self.facing = 1 if player.rect.centerx >= self.x else -1
        self.launch_x = self.x
        left, right = MASTERS_BOUT["arena"]
        distance = abs(player.rect.centerx - self.x)
        lunge = min(101, max(27, distance - 21))
        self.lunge_x = max(left + 23, min(right - 23, self.x + self.facing * lunge))
        assets.play("bow_draw" if self.name == "shen" else "melee_warning")

    def area(self, *, warning=False):
        y = cfg.GROUND_Y
        if self.name == "bao":
            return pygame.Rect(round(self.launch_x) - 51, y - 24, 102, 24)
        start = self.launch_x if warning or self.name == "shen" else self.x
        width = self.rules["reach"]
        if warning and self.name == "mei":
            width += abs(self.launch_x - self.lunge_x)
        offset = 8 if self.name == "mei" else 14
        edge = round(start) + offset * self.facing
        return pygame.Rect(edge if self.facing > 0 else edge - round(width),
                           y - (29 if self.name == "shen" else 37),
                           round(width), 7 if self.name == "shen" else 33)

    def update(self, dt, player, combat, next_in_line):
        self.age += dt
        self.reel = max(0.0, self.reel - dt)
        self.time += dt
        rules = self.rules
        if self.state in ("idle", "move"):
            x = player.rect.centerx
            side = -1 if self.x < x else 1
            target = self.home
            if self.name != "bao":
                gap = rules["aim_gap"] + (0 if next_in_line else 58)
                target = x + side * gap
                left, right = MASTERS_BOUT["arena"]
                if next_in_line and not left + 24 <= target <= right - 24:
                    target = x - side * gap if abs(x - self.x) < 45 else self.x
            self.state = "move" if abs(target - self.x) > 3 and not self.reel else "idle"
            if self.state == "move":
                self.move_toward(target, rules["speed"] * dt)
            self.facing = 1 if x >= self.x else -1
        elif self.state == "warn" and self.time >= rules["windup"]:
            self.state, self.time = "strike", 0.0
            combat.assets.play("sword" if self.name == "mei" else
                               "throne_land" if self.name == "bao" else "chi")
            if self.name == "shen":
                combat.projectiles.append(Projectile(
                    pygame.Vector2(self.x + 17 * self.facing, cfg.GROUND_Y - 25),
                    pygame.Vector2(MASTERS_BOUT["arrow_speed"] * self.facing, 0),
                    "enemy", 1, "arrow", MASTERS_BOUT["arrow_lifetime"],
                ))
            elif self.name == "bao":
                combat.burst((self.rect.centerx, cfg.GROUND_Y - 2), "dust", 16)
                combat.freeze(0, 2)
        elif self.state == "strike":
            if self.name == "mei":
                t = progress(self.time, 0, rules["strike"] * .72)
                self.move_toward(self.launch_x + (self.lunge_x - self.launch_x) * t,
                                 abs(self.lunge_x - self.launch_x))
            if self.name != "shen" and not self.contact and self.area().colliderect(player.rect):
                self.contact = combat.damage_player(player, 1, self.x)
            if self.time >= rules["strike"]:
                self.state, self.time = "recover", 0.0
        elif self.state == "recover" and self.time >= rules["recover"]:
            self.state, self.time = "idle", 0.0

    def draw(self, surface, assets, camera):
        point = camera.point(self.rect.midbottom)
        key = self.pose_key
        if self.state == "warn":
            t = progress(self.time, 0, self.rules["windup"])
            region = camera.rect(self.area(warning=True))
            color = self.rules["color"]
            if self.name == "shen":
                pygame.draw.line(surface, color, region.midleft, region.midright)
                tip = region.midright if self.facing > 0 else region.midleft
                pygame.draw.polygon(surface, color, (tip, (tip[0] - 7 * self.facing, tip[1] - 4),
                                                     (tip[0] - 7 * self.facing, tip[1] + 4)))
            else:
                marker_key = f"fortress.mark_{self.name}"
                marker = assets.image(marker_key)
                marker = pygame.transform.scale(marker, (region.width, marker.get_height()))
                marker.set_alpha(round(110 + 145 * t))
                surface.blit(marker, (region.left, point[1] - CATALOG[marker_key].anchor[1]))
                pygame.draw.line(surface, color, (region.left, point[1] - 2),
                                 (region.left + round(region.width * t), point[1] - 2), 2)
            animation, index = "warn", min(3, int(t * 4))
        elif self.state in ("strike", "recover"):
            animation = self.state
            t = progress(self.time, 0, self.rules[self.state])
            index = min(3, int(t * 4))
            if self.state == "recover":
                pygame.draw.line(surface, (132, 223, 172), (point[0] - 14, point[1] - 2),
                                 (point[0] + 14, point[1] - 2), 2)
        else:
            key = self.key
            animation = self.state
            index = int(self.age * 12)
        if self.reel > 0:
            key, animation = self.key, "hurt"
            index = int(self.reel <= MASTERS_BOUT["hit_reaction"] / 2)
            point = point[0] + self.reel_direction * round(self.reel * 32), point[1]
        draw_at(surface, assets, key, point, index, animation, self.facing)


class ThroneEncounter:
    def __init__(self, assets, center):
        self.assets = assets
        self.center = center
        self.masters = tuple(Master(name, center) for name in MASTERS)
        self.time = 0.0
        self.turn = 0
        self.cooldown = MASTERS_BOUT["first_turn"]
        self.attacker = None
        self.origins = ()
        self.charge_channel = None
        self.facing = -1
        self.yun_mark = center

    def update_bout(self, dt, player, combat):
        self.time += dt
        self.cooldown -= dt
        next_master = self.masters[self.turn % len(self.masters)]
        if self.attacker is None and self.cooldown <= 0 and self.time < MASTERS_BOUT["duration"]:
            self.attacker = next_master
            self.attacker.begin_turn(player, self.assets)
            self.turn += 1
        for master in self.masters:
            master.update(dt, player, combat, master is next_master)
        if self.attacker is not None and self.attacker.state == "idle":
            self.attacker = None
            self.cooldown = MASTERS_BOUT["turn_gap"]
        return self.attacker is None and self.time + 1e-9 >= MASTERS_BOUT["duration"]

    def begin_fusion(self, player, combat):
        self.origins = tuple(master.rect.midbottom for master in self.masters)
        self.facing = -1 if player.rect.centerx <= self.center else 1
        distance = max(abs(player.rect.centerx - self.center), FUSION["yun_spacing"])
        self.yun_mark = self.center + self.facing * distance
        for master in self.masters:
            master.alive = False
        combat.projectiles.clear()
        combat.hitstop = 0.0

    def stage_player(self, dt, time, player, world, combat):
        distance = self.yun_mark - player.rect.centerx
        stepping_back = time < FUSION["converge"] and distance * self.facing > 6
        held = {"left": stepping_back and distance < 0, "right": stepping_back and distance > 0}
        player.update(dt, held, set(), world, combat)
        if not stepping_back:
            player.facing = -self.facing

    def update_fusion(self, previous, time, combat):
        t = ease(progress(time, 0, FUSION["plant"]))
        gain = FUSION["music_volume"] + (FUSION["charge_volume"] - FUSION["music_volume"]) * t
        if time >= FUSION["charge_cut"]:
            gain = FUSION["silence"]
        self.assets.music_volume(gain)
        if previous < FUSION["plant"] <= time:
            self.charge_channel = self.assets.play("throne_charge")
        if previous < FUSION["charge_cut"] <= time:
            self.stop_charge()
        if previous < FUSION["land"] <= time:
            self.assets.play("throne_land")
            combat.freeze(0, 4)
        if previous < FUSION["roar"] <= time:
            self.assets.play("tiger_roar")

    def stop_charge(self):
        if self.charge_channel is not None:
            self.charge_channel.stop()
            self.charge_channel = None

    def formation(self, time):
        retreat = ease(progress(time, 0, FUSION["plant"]))
        inward = ease(progress(time, FUSION["converge"], 2.48))
        for origin, (dx, dy) in zip(self.origins, FUSION["formation"]):
            x, y = origin
            x += (self.center + dx - x) * retreat
            y += dy * retreat
            yield (round(x + (self.center - x) * inward),
                   round(y + (cfg.GROUND_Y - 30 - y) * inward))

    def draw_bout(self, surface, camera):
        for master in self.masters:
            master.draw(surface, self.assets, camera)

    def draw_fusion(self, surface, camera, time):
        center = camera.point((self.center, cfg.GROUND_Y))
        channel = progress(time, FUSION["plant"], FUSION["converge"])
        merge = progress(time, FUSION["converge"], FUSION["land"])
        impact = progress(time, FUSION["land"], FUSION["reveal"])
        if time < FUSION["land"]:
            strength = round(74 * progress(time, .18, .70) + channel * 135 - merge * 78)
            draw_at(surface, self.assets, "fortress.fusion_glow", center, alpha=strength)
            draw_at(surface, self.assets, "fortress.fusion_seal", center, int(time * 12), alpha=strength)
        for i, (master, feet) in enumerate(zip(self.masters, self.formation(time))):
            point = camera.point(feet)
            if time < FUSION["plant"]:
                index = min(3, int(time / FUSION["plant"] * 4))
                direction = 1 if feet[0] >= self.origins[i][0] else -1
                draw_at(surface, self.assets, master.pose_key, point, index, "retreat", direction)
            elif merge < .80:
                x, y = point
                facing = 1 if x < center[0] else -1
                alpha = round(255 * (1 - progress(merge, .29, .80)))
                tilt = ((i - 1) or self.facing) * round(merge * 31)
                frame = self.assets.image(master.pose_key, int(time * 11), "channel", facing)
                frame = pygame.transform.rotate(frame, -tilt)
                frame.set_alpha(alpha)
                # pygame rotates about the cell centre. Offset the rotated feet back to the path.
                pivot = pygame.Vector2(0, 32).rotate(tilt)
                rect = frame.get_rect(center=(x - round(pivot.x), y - round(pivot.y)))
                surface.blit(frame, rect)
            if .53 <= time < .95:
                draw_at(surface, self.assets, "fortress.fusion_dust",
                        point, int((time - .53) * 13))
            if 0 < channel and merge < .85:
                self.draw_stream(surface, i, (point[0], point[1] - 34),
                                 (center[0], center[1] - 48 - round(merge * 26)),
                                 time, channel * (1 - merge))
        if time >= FUSION["converge"]:
            frame = min(len(FUSION_FRAME_ENDS) - 1, bisect_right(FUSION_FRAME_ENDS, time))
            draw_at(surface, self.assets, "fortress.fusion_tiger", center, frame, facing=-self.facing)
        if FUSION["land"] <= time < FUSION["reveal"] + .22:
            elapsed = time - FUSION["land"]
            if impact < 1:
                draw_at(surface, self.assets, "fortress.fusion_wave", center, min(7, int(impact * 8)))
            for side in (-1, 1):
                point = center[0] + side * round(28 + elapsed * 124), center[1]
                draw_at(surface, self.assets, "fortress.fusion_dust", point, min(7, int(elapsed * 9)),
                        facing=side, alpha=round(255 * (1 - progress(elapsed, .42, .92))))

    def draw_stream(self, surface, stream, start, end, time, strength):
        for bead in range(16):
            t = (bead / 16 + time * (.96 + stream * .11)) % 1
            arc = math.sin(t * math.pi) * (35 + stream * 13)
            bend = (-.52, .83, .52)[stream]
            x = round(start[0] + (end[0] - start[0]) * t + bend * arc)
            y = round(start[1] + (end[1] - start[1]) * t - arc * (0.64 if stream == 1 else 1))
            alpha = round((65 + 190 * strength) * (.56 + t * .44))
            draw_at(surface, self.assets, f"fortress.fusion_stream_{stream}", (x, y),
                    int(time * 18 + bead), alpha=alpha)
        for mote in range(5):
            phase = (time * 1.4 + mote * .21 + stream * .08) % 1
            x = end[0] + round(math.cos(mote * 2.4 + time * 5) * (18 + phase * 54))
            y = end[1] + round(math.sin(mote * 2.4) * 17 - phase * 28)
            draw_at(surface, self.assets, "fortress.fusion_sparks", (x, y), mote,
                    alpha=round(255 * strength * (1 - phase)))
