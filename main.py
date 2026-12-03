import math
import sys

import pygame


SCREEN_W = 1100
SCREEN_H = 650
HUD_H = 78
FPS = 60
TIME_LIMIT = 5 * 60
GROUND_Y = 560
GRAVITY = 1450
RUN_SPEED = 285
JUMP_SPEED = -560

INK = (31, 31, 35)
PAPER = (244, 225, 184)
GOLD = (238, 181, 74)
RED = (190, 53, 47)
JADE = (70, 145, 110)
GUIDE_COLORS = ((69, 116, 167), (174, 76, 62), (125, 87, 157))

LEVELS = (
    {
        "name": "Bosque de bambú",
        "subtitle": "Salta los pinchos y cruza el bosque hasta llegar al reino.",
        "width": 3300,
        "theme": "bamboo",
        "exit_label": "AL REINO",
        "grounds": ((0, 800), (920, 1640), (1760, 2440), (2540, 3300)),
        "platforms": (
            (280, 465, 150), (560, 405, 145), (1050, 470, 180),
            (1390, 410, 165), (1900, 465, 170), (2220, 410, 170),
            (2760, 465, 160),
        ),
        "hazards": (
            {"x": 630, "width": 100, "period": 3.2, "active": 1.15, "offset": 0.4, "guide": 0},
            {"x": 1250, "width": 115, "period": 3.8, "active": 1.2, "offset": 1.3, "guide": 1},
            {"x": 2080, "width": 110, "period": 3.5, "active": 1.1, "offset": 0.8, "guide": 2},
        ),
        "guides": (500, 1510, 2510),
        "enemy": {"kind": "macaque", "name": "Macaque del bosque", "x": 2820},
    },
    {
        "name": "Calles del mercado",
        "subtitle": "Cruza el mercado y entra al palacio. Los guías siguen cerca.",
        "width": 3650,
        "theme": "market",
        "exit_label": "AL PALACIO",
        "grounds": ((0, 850), (970, 1770), (1880, 2750), (2860, 3650)),
        "platforms": (
            (320, 455, 180), (650, 395, 160), (1080, 460, 175),
            (1450, 400, 180), (1980, 455, 160), (2310, 395, 175),
            (2940, 460, 160), (3220, 410, 180),
        ),
        "hazards": (
            {"x": 690, "width": 105, "period": 3.5, "active": 1.2, "offset": 1.0, "guide": 1},
            {"x": 1550, "width": 115, "period": 4.0, "active": 1.15, "offset": 0.2, "guide": 2},
            {"x": 2380, "width": 110, "period": 3.6, "active": 1.1, "offset": 1.7, "guide": 0},
        ),
        "guides": (600, 1830, 2820),
        "enemy": {"kind": "guardian", "name": "León guardián de piedra", "x": 3140},
    },
    {
        "name": "Palacio de los tres brujos",
        "subtitle": "En el palacio descubres quiénes son tus guías.",
        "width": 2800,
        "theme": "palace",
        "grounds": ((0, 2800),),
        "platforms": (
            (390, 455, 180), (770, 395, 170), (1220, 455, 180),
            (1640, 395, 180), (2110, 455, 180),
        ),
        "guides": (1030, 1070, 1110),
        "boss_traps": (760, 1390, 2050),
    },
)


def clamp(value, lower, upper):
    return max(lower, min(value, upper))


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Tres personas hacen un tigre")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 20)
        self.small_font = pygame.font.SysFont("segoeui", 15)
        self.title_font = pygame.font.SysFont("segoeui", 44, bold=True)
        self.state = "menu"
        self.message = ""
        self.message_timer = 0.0
        self.reset_game()
        self.state = "menu"

    def reset_game(self):
        self.total_time = 0.0
        self.health = 5
        self.stage_index = 0
        self.player = pygame.Rect(72, GROUND_Y - 46, 30, 46)
        self.velocity = pygame.Vector2(0, 0)
        self.facing = 1
        self.on_ground = True
        self.invulnerable = 0.0
        self.attack_cooldown = 0.0
        self.attack_flash = 0.0
        self.show_message("", 0)
        self.start_stage(0)
        self.state = "playing"

    def start_stage(self, index):
        self.stage_index = index
        self.stage = LEVELS[index]
        self.stage_time = 0.0
        self.camera_x = 0.0
        self.checkpoint_x = 72
        self.player.topleft = (72, GROUND_Y - self.player.height)
        self.velocity.update(0, 0)
        self.on_ground = True
        self.platforms = [pygame.Rect(x, GROUND_Y, end - x, 120) for x, end in self.stage["grounds"]]
        self.platforms.extend(
            pygame.Rect(x, y, width, 20)
            for x, y, width in self.stage["platforms"]
        )
        self.guides = self.stage["guides"]
        self.regular_hazards = []
        self.boss_traps = []
        self.boss = None
        self.enemy = None
        self.exit_x = self.stage["width"] - 110
        self.reveal_timer = 0.0

        if index < 2:
            enemy = self.stage["enemy"]
            self.enemy = {
                "kind": enemy["kind"],
                "name": enemy["name"],
                "rect": pygame.Rect(enemy["x"], GROUND_Y - 44, 42, 44),
                "health": 2,
                "speed": 108 if enemy["kind"] == "macaque" else 83,
                "cooldown": 0.0,
            }
            for hazard in self.stage["hazards"]:
                self.regular_hazards.append(
                    {
                        **hazard,
                        "rect": pygame.Rect(hazard["x"], GROUND_Y - 38, hazard["width"], 38),
                        "was_active": False,
                    }
                )
            self.show_message(self.stage["subtitle"], 3.4)
        else:
            self.boss = {
                "rect": pygame.Rect(1150, GROUND_Y - 68, 76, 68),
                "health": 3,
                "speed": 170,
                "cooldown": 0.0,
                "stun": 0.0,
            }
            for x in self.stage["boss_traps"]:
                self.boss_traps.append(
                    {
                        "x": x,
                        "rect": pygame.Rect(x - 58, GROUND_Y - 38, 116, 38),
                        "lever": pygame.Vector2(x - 92, GROUND_Y - 54),
                        "active": 0.0,
                        "cooldown": 0.0,
                        "used": False,
                    }
                )
            self.reveal_timer = 2.8
            self.show_message("Los tres guías revelan su forma: ¡un tigre!", 2.8)

    def show_message(self, text, duration=2.2):
        self.message = text
        self.message_timer = duration

    def handle_key(self, key):
        if self.state == "menu":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.reset_game()
            return
        if self.state in ("victory", "defeat"):
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.state = "menu"
            return
        if key in (pygame.K_w, pygame.K_UP):
            if self.on_ground or self.player_supported():
                self.velocity.y = JUMP_SPEED
                self.on_ground = False
        elif key == pygame.K_SPACE:
            self.attack()
        elif key == pygame.K_e and self.boss is not None and self.reveal_timer <= 0:
            self.activate_nearby_trap()

    def player_supported(self):
        return any(
            self.player.bottom == platform.top
            and self.player.right > platform.left
            and self.player.left < platform.right
            for platform in self.platforms
        )

    def attack(self):
        if self.attack_cooldown > 0:
            return
        self.attack_cooldown = 0.38
        self.attack_flash = 0.22
        target = self.boss["rect"] if self.boss is not None else (
            self.enemy["rect"] if self.enemy is not None else None
        )
        if target is None:
            return
        attack_rect = pygame.Rect(self.player)
        attack_rect.width = 70
        attack_rect.height = 48
        attack_rect.centery = self.player.centery
        if self.facing > 0:
            attack_rect.left = self.player.right - 4
        else:
            attack_rect.right = self.player.left + 4
        if not attack_rect.colliderect(target):
            return
        if self.boss is not None:
            self.boss["stun"] = 0.5
            self.show_message("El tigre retrocede. Solo las trampas pueden herirlo.", 1.8)
        else:
            self.enemy["health"] -= 1
            if self.enemy["health"] <= 0:
                name = self.enemy["name"]
                self.enemy = None
                self.show_message(name + " derrotado. ¡La salida está abierta!")
            else:
                self.show_message("Buen golpe. Ataca otra vez.", 1.4)

    def activate_nearby_trap(self):
        for trap in self.boss_traps:
            if trap["cooldown"] > 0:
                continue
            if pygame.Vector2(self.player.center).distance_to(trap["lever"]) <= 78:
                trap["active"] = 2.6
                trap["cooldown"] = 3.8
                trap["used"] = False
                self.show_message("¡Trampa activada! Atrae al tigre hacia los pinchos.", 2.0)
                return
        self.show_message("Acércate a una palanca dorada y pulsa E.", 1.7)

    def update(self, dt, keys):
        if self.state != "playing":
            return
        self.total_time += dt
        self.stage_time += dt
        self.message_timer = max(0.0, self.message_timer - dt)
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.attack_flash = max(0.0, self.attack_flash - dt)
        if self.total_time >= TIME_LIMIT:
            self.state = "defeat"
            self.show_message("Se acabó el tiempo. Inténtalo otra vez.", 8.0)
            return

        self.move_player(dt, keys)
        self.camera_x = clamp(
            self.player.centerx - SCREEN_W * 0.4,
            0,
            self.stage["width"] - SCREEN_W,
        )
        if self.stage_index < 2:
            self.update_regular_stage(dt)
        else:
            self.update_boss_stage(dt)
        if self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - dt)

    def move_player(self, dt, keys):
        move_x = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )
        self.velocity.x = move_x * RUN_SPEED
        if move_x:
            self.facing = 1 if move_x > 0 else -1

        self.player.x += round(self.velocity.x * dt)
        for platform in self.platforms:
            if self.player.colliderect(platform):
                if move_x > 0:
                    self.player.right = platform.left
                elif move_x < 0:
                    self.player.left = platform.right

        self.velocity.y = min(self.velocity.y + GRAVITY * dt, 850)
        self.player.y += round(self.velocity.y * dt)
        self.on_ground = False
        for platform in self.platforms:
            if self.player.colliderect(platform):
                if self.velocity.y > 0:
                    self.player.bottom = platform.top
                    self.velocity.y = 0
                    self.on_ground = True
                elif self.velocity.y < 0:
                    self.player.top = platform.bottom
                    self.velocity.y = 0

        self.player.left = max(0, self.player.left)
        if self.player.top > SCREEN_H + 80:
            self.damage_player()
            self.player.topleft = (self.checkpoint_x, GROUND_Y - self.player.height)
            self.velocity.update(0, 0)
            self.on_ground = True

        if self.player.x > self.stage["width"] * 0.52:
            self.checkpoint_x = max(self.checkpoint_x, self.player.x - 100)

    def update_regular_stage(self, dt):
        for hazard in self.regular_hazards:
            phase = (self.stage_time + hazard["offset"]) % hazard["period"]
            active = phase < hazard["active"]
            if active and not hazard["was_active"]:
                name = ("Guía azul", "Guía rojo", "Guía violeta")[hazard["guide"]]
                self.show_message(name + ': "Uy, se activó la trampa..."', 1.5)
            hazard["was_active"] = active
            if active and self.player.colliderect(hazard["rect"]):
                self.damage_player()

        if self.enemy is not None:
            enemy = self.enemy
            enemy["cooldown"] = max(0.0, enemy["cooldown"] - dt)
            distance = self.player.centerx - enemy["rect"].centerx
            if abs(distance) < 510:
                enemy["rect"].x += round(math.copysign(enemy["speed"] * dt, distance))
                enemy["rect"].x = clamp(
                    enemy["rect"].x,
                    0,
                    self.stage["width"] - enemy["rect"].width,
                )
            if self.player.colliderect(enemy["rect"]) and enemy["cooldown"] <= 0:
                enemy["cooldown"] = 1.0
                self.damage_player()

        if self.enemy is None and self.player.right >= self.exit_x:
            self.start_stage(self.stage_index + 1)

    def update_boss_stage(self, dt):
        if self.reveal_timer > 0:
            self.reveal_timer = max(0.0, self.reveal_timer - dt)
            if self.reveal_timer == 0:
                self.show_message("Atrae al tigre a los pinchos y pulsa E junto a una palanca.", 3.0)
            return

        boss = self.boss
        boss["cooldown"] = max(0.0, boss["cooldown"] - dt)
        boss["stun"] = max(0.0, boss["stun"] - dt)
        for trap in self.boss_traps:
            trap["cooldown"] = max(0.0, trap["cooldown"] - dt)
            trap["active"] = max(0.0, trap["active"] - dt)

        distance = self.player.centerx - boss["rect"].centerx
        if boss["stun"] <= 0 and abs(distance) < 700:
            boss["rect"].x += round(math.copysign(boss["speed"] * dt, distance))
            boss["rect"].x = clamp(boss["rect"].x, 0, self.stage["width"] - boss["rect"].width)

        for trap in self.boss_traps:
            if trap["active"] > 0 and not trap["used"] and boss["rect"].colliderect(trap["rect"]):
                trap["used"] = True
                boss["health"] -= 1
                boss["stun"] = 0.7
                self.show_message("¡Los pinchos alcanzan al tigre! Le quedan {} vidas.".format(boss["health"]), 2.0)
                if boss["health"] <= 0:
                    self.state = "victory"
                    self.show_message("Mei está a salvo. Los tres brujos vuelven a su forma humana.", 8.0)
                    return

        if self.player.colliderect(boss["rect"]) and boss["cooldown"] <= 0:
            boss["cooldown"] = 1.1
            self.damage_player()

    def damage_player(self):
        if self.invulnerable > 0:
            return
        self.health -= 1
        self.invulnerable = 1.0
        self.velocity.y = JUMP_SPEED * 0.45
        self.velocity.x = -self.facing * 155
        self.on_ground = False
        self.show_message("Cuidado: perdiste una vida.", 1.2)
        if self.health <= 0:
            self.state = "defeat"
            self.show_message("Te alcanzaron. Pulsa ENTER para volver al menú.", 8.0)

    def draw(self):
        self.draw_background()
        self.draw_world()
        if self.state == "playing":
            self.draw_player()
        self.draw_hud()
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "victory":
            self.draw_end_screen(True)
        elif self.state == "defeat":
            self.draw_end_screen(False)
        elif self.message_timer > 0 and self.message:
            self.draw_message(self.message)
        pygame.display.flip()

    def draw_background(self):
        themes = {
            "bamboo": ((137, 186, 157), (209, 218, 164), (58, 103, 72)),
            "market": ((196, 123, 86), (239, 191, 131), (111, 58, 47)),
            "palace": ((101, 111, 147), (213, 179, 126), (68, 47, 56)),
        }
        sky, distant, dark = themes[self.stage["theme"]]
        self.screen.fill(sky)
        pygame.draw.rect(self.screen, distant, (0, HUD_H, SCREEN_W, SCREEN_H - HUD_H))
        camera = self.camera_x

        for i in range(-1, 7):
            cloud_x = round(i * 215 - camera * 0.12)
            cloud_y = 120 + (i % 3) * 32
            cloud_color = (225, 228, 198) if self.stage["theme"] == "bamboo" else (227, 185, 143)
            pygame.draw.ellipse(self.screen, cloud_color, (cloud_x, cloud_y, 76, 19))
            pygame.draw.ellipse(self.screen, cloud_color, (cloud_x + 20, cloud_y - 9, 47, 28))

        for i in range(-1, 8):
            world_x = i * 230
            x = round(world_x - camera * 0.22)
            if self.stage["theme"] == "bamboo":
                pygame.draw.polygon(
                    self.screen,
                    (102, 149, 115),
                    [(x - 130, 365), (x + 80, 175), (x + 290, 365)],
                )
                self.draw_bamboo_clump(x + 95, 335, dark, 0.55)
            elif self.stage["theme"] == "market":
                self.draw_building(x, 245, dark, 0.72)
            else:
                self.draw_palace_silhouette(x, dark, 0.72)

        for i in range(-1, 7):
            world_x = i * 290
            x = round(world_x - camera * 0.42)
            if self.stage["theme"] == "bamboo":
                self.draw_bamboo_clump(x + 75, 455, (49, 103, 68), 1.0)
            elif self.stage["theme"] == "market":
                self.draw_lantern(x + 145, 246, 0.82)
                self.draw_market_stall(x + 45, 545, 0.82)
            else:
                pygame.draw.rect(self.screen, (125, 74, 59), (x + 85, 180, 34, 300))
                pygame.draw.polygon(
                    self.screen,
                    (160, 57, 48),
                    [(x + 48, 190), (x + 75, 153), (x + 103, 168), (x + 131, 153), (x + 158, 190)],
                )

    def draw_bamboo_clump(self, x, bottom, color, scale):
        for offset, height in ((0, 175), (32, 215), (66, 165)):
            stalk_x = round(x + offset * scale)
            top = round(bottom - height * scale)
            width = max(4, round(9 * scale))
            pygame.draw.rect(self.screen, color, (stalk_x, top, width, bottom - top))
            for y in range(top + 30, bottom - 10, max(24, round(48 * scale))):
                pygame.draw.line(self.screen, (202, 205, 133), (stalk_x - 4, y), (stalk_x + width + 5, y), 2)
                pygame.draw.line(self.screen, color, (stalk_x + 2, y + 3), (stalk_x - 20, y - 10), 3)
                pygame.draw.line(self.screen, color, (stalk_x + width - 2, y + 1), (stalk_x + 23, y - 14), 3)

    def draw_building(self, x, y, color, scale):
        width = round(220 * scale)
        height = round(225 * scale)
        pygame.draw.rect(self.screen, color, (x, y, width, height))
        pygame.draw.polygon(
            self.screen,
            (126, 54, 48),
            [(x - 18, y + 12), (x + width // 3, y - 25), (x + width * 2 // 3, y - 25), (x + width + 18, y + 12)],
        )
        for window_x in range(x + 24, x + width - 14, 53):
            pygame.draw.rect(self.screen, (56, 49, 48), (window_x, y + 48, 28, 54))

    def draw_market_stall(self, x, bottom, scale):
        width = round(128 * scale)
        height = round(48 * scale)
        top = bottom - height
        pygame.draw.rect(self.screen, (91, 56, 43), (x + 8, top + 18, width - 16, height - 12))
        pygame.draw.rect(self.screen, (211, 166, 100), (x, top + 14, width, 10))
        segment_width = max(8, width // 6)
        for i in range(6):
            color = RED if i % 2 == 0 else (238, 213, 164)
            segment_x = x + i * segment_width
            pygame.draw.polygon(
                self.screen,
                color,
                [(segment_x, top + 15), (segment_x + segment_width // 2, top), (segment_x + segment_width, top + 15)],
            )
        pygame.draw.rect(self.screen, (236, 199, 157), (x + 18, top + 30, width - 36, 5))
        for support_x in (x + 11, x + width - 17):
            pygame.draw.rect(self.screen, (74, 49, 39), (support_x, top + 20, 6, height - 20))

    def draw_palace_silhouette(self, x, color, scale):
        base_y = round(452 * scale)
        building_y = round(245 * scale)
        pygame.draw.rect(self.screen, color, (x + round(45 * scale), building_y, round(180 * scale), base_y - building_y))
        roof = [
            (x + round(20 * scale), round(260 * scale)),
            (x + round(54 * scale), round(220 * scale)),
            (x + round(130 * scale), round(238 * scale)),
            (x + round(214 * scale), round(220 * scale)),
            (x + round(250 * scale), round(260 * scale)),
        ]
        pygame.draw.polygon(self.screen, (117, 52, 48), roof)
        door_y = round(330 * scale)
        pygame.draw.rect(
            self.screen,
            (65, 50, 49),
            (x + round(113 * scale), door_y, round(48 * scale), base_y - door_y),
        )
        pygame.draw.line(self.screen, GOLD, (x + round(57 * scale), round(305 * scale)), (x + round(213 * scale), round(305 * scale)), 2)
        for window_x in (x + round(75 * scale), x + round(185 * scale)):
            pygame.draw.rect(self.screen, (215, 164, 83), (window_x, round(330 * scale), round(14 * scale), round(27 * scale)))

    def draw_lantern(self, x, y, scale=1.0):
        width = max(8, round(20 * scale))
        height = max(13, round(30 * scale))
        pygame.draw.line(self.screen, INK, (x, y - height), (x, y - height // 2), 2)
        pygame.draw.ellipse(self.screen, (195, 53, 46), (x - width // 2, y - height // 2, width, height))
        pygame.draw.line(self.screen, GOLD, (x - width // 2, y + height // 2), (x + width // 2, y + height // 2), 2)

    def draw_world(self):
        camera = round(self.camera_x)
        for platform in self.platforms:
            screen_rect = platform.move(-camera, 0)
            if screen_rect.right < 0 or screen_rect.left > SCREEN_W:
                continue
            if platform.top >= GROUND_Y:
                self.draw_ground(screen_rect)
            else:
                self.draw_ledge(screen_rect)

        for hazard in self.regular_hazards:
            if hazard["rect"].right - camera >= 0 and hazard["rect"].left - camera <= SCREEN_W:
                self.draw_spikes(hazard["rect"].move(-camera, 0), hazard["was_active"])

        if self.boss is None:
            for index, x in enumerate(self.guides):
                screen_x = round(x - camera)
                if -50 < screen_x < SCREEN_W + 50:
                    self.draw_guide(screen_x, GROUND_Y - 46, GUIDE_COLORS[index])

        if self.enemy is not None:
            self.draw_enemy(self.enemy, camera)
        if self.boss is not None:
            if self.reveal_timer > 0:
                for i, guide_x in enumerate(self.guides):
                    self.draw_guide(round(guide_x - camera), GROUND_Y - 46, GUIDE_COLORS[i])
                center_x = round(self.boss["rect"].centerx - camera)
                radius = round(25 + (2.8 - self.reveal_timer) * 22)
                pygame.draw.circle(self.screen, GOLD, (center_x, GROUND_Y - 58), radius, 4)
                self.blit_text("¡Los tres se convierten en un tigre!", center_x - 170, GROUND_Y - 150, INK, self.font)
            else:
                self.draw_boss(self.boss, camera)
                for trap in self.boss_traps:
                    self.draw_boss_trap(trap, camera)
        elif self.stage_index < 2:
            gate_x = round(self.exit_x - camera)
            gate_color = GOLD if self.enemy is None else (103, 89, 74)
            pygame.draw.rect(self.screen, gate_color, (gate_x, GROUND_Y - 112, 62, 112), border_radius=18)
            pygame.draw.rect(self.screen, INK, (gate_x + 12, GROUND_Y - 98, 38, 98), border_radius=15)
            if self.enemy is None:
                self.blit_text(self.stage["exit_label"], gate_x - 25, GROUND_Y - 140, PAPER, self.small_font)
            else:
                self.blit_text("CERRADA", gate_x - 17, GROUND_Y - 140, PAPER, self.small_font)

    def draw_ground(self, rect):
        materials = {
            "bamboo": ((91, 77, 54), (117, 135, 77)),
            "market": ((133, 87, 64), (188, 130, 79)),
            "palace": ((111, 83, 68), (190, 151, 87)),
        }
        base, top = materials[self.stage["theme"]]
        pygame.draw.rect(self.screen, base, rect)
        pygame.draw.rect(self.screen, top, (rect.left, rect.top, rect.width, 12))
        first_tile = rect.left - (rect.left % 32)
        for x in range(first_tile, rect.right, 32):
            pygame.draw.line(self.screen, (49, 47, 42), (x, rect.top + 13), (x, rect.bottom), 2)
        for y in range(rect.top + 34, rect.bottom, 34):
            pygame.draw.line(self.screen, (71, 62, 51), (rect.left, y), (rect.right, y), 1)

    def draw_ledge(self, rect):
        pygame.draw.rect(self.screen, (83, 61, 48), rect)
        pygame.draw.rect(self.screen, GOLD, (rect.left, rect.top, rect.width, 5))
        pygame.draw.line(self.screen, (190, 141, 87), (rect.left + 5, rect.top + 10), (rect.right - 5, rect.top + 10), 3)
        for x in range(rect.left + 8, rect.right, 28):
            pygame.draw.line(self.screen, (48, 43, 40), (x, rect.top + 7), (x, rect.bottom), 2)
        for support_x in (rect.left + 15, rect.right - 21):
            pygame.draw.rect(self.screen, (89, 61, 43), (support_x, rect.bottom, 8, 42))
            pygame.draw.line(self.screen, GOLD, (support_x - 8, rect.bottom + 27), (support_x + 16, rect.bottom + 8), 3)

    def draw_spikes(self, rect, active):
        color = RED if active else (117, 100, 79)
        pygame.draw.rect(self.screen, color, rect)
        count = max(2, rect.width // 19)
        for i in range(count):
            x = rect.left + 4 + i * max(1, (rect.width - 8) // count)
            points = [(x, rect.bottom), (x + 9, rect.top + 2), (x + 18, rect.bottom)]
            pygame.draw.polygon(self.screen, (248, 220, 170) if active else (181, 166, 140), points)

    def draw_guide(self, x, y, color):
        pygame.draw.rect(self.screen, color, (x + 5, y + 17, 22, 24))
        pygame.draw.rect(self.screen, (236, 199, 157), (x + 9, y + 3, 15, 15))
        pygame.draw.rect(self.screen, INK, (x + 7, y, 19, 7))
        pygame.draw.rect(self.screen, (236, 199, 157), (x + 7, y + 40, 7, 6))
        pygame.draw.rect(self.screen, (236, 199, 157), (x + 20, y + 40, 7, 6))

    def draw_player(self):
        if self.invulnerable > 0 and int(self.invulnerable * 12) % 2:
            return
        x = round(self.player.x - self.camera_x)
        y = self.player.y
        step = int(self.stage_time * 12) % 2 if abs(self.velocity.x) > 0 else 0
        pygame.draw.rect(self.screen, INK, (x + 4, y + 1, 23, 16))
        pygame.draw.rect(self.screen, (239, 201, 157), (x + 8, y + 5, 16, 14))
        pygame.draw.rect(self.screen, (30, 29, 34), (x + 5, y + 1, 22, 7))
        pygame.draw.rect(self.screen, RED, (x + 5, y + 8, 23, 3))
        eye_x = x + 20 if self.facing > 0 else x + 10
        pygame.draw.rect(self.screen, INK, (eye_x, y + 11, 3, 3))
        pygame.draw.rect(self.screen, INK, (x + 2, y + 18, 27, 21))
        pygame.draw.rect(self.screen, (54, 116, 148), (x + 4, y + 19, 23, 18))
        pygame.draw.polygon(self.screen, (236, 220, 184), [(x + 15, y + 20), (x + 19, y + 20), (x + 13, y + 31)])
        pygame.draw.rect(self.screen, (239, 201, 157), (x, y + 22, 6, 12))
        pygame.draw.rect(self.screen, (239, 201, 157), (x + 27, y + 22, 5, 12))
        pygame.draw.rect(self.screen, INK, (x + 5, y + 36, 10, 10 - step * 3))
        pygame.draw.rect(self.screen, INK, (x + 18, y + 36, 10, 7 + step * 3))
        pygame.draw.rect(self.screen, (107, 67, 45), (x + 4, y + 43 - step * 3, 12, 3))
        pygame.draw.rect(self.screen, (107, 67, 45), (x + 17, y + 40 + step * 3, 12, 3))
        pygame.draw.rect(self.screen, GOLD, (x + 6, y + 17, 19, 3))
        if self.attack_flash > 0:
            sword_x = x + 32 if self.facing > 0 else x - 24
            pygame.draw.rect(self.screen, (224, 225, 208), (sword_x, y + 22, 25, 4))
            pygame.draw.rect(self.screen, GOLD, (sword_x + (19 if self.facing > 0 else 0), y + 18, 4, 12))

    def draw_enemy(self, enemy, camera):
        rect = enemy["rect"].move(-round(camera), 0)
        if enemy["kind"] == "macaque":
            pygame.draw.rect(self.screen, (115, 77, 53), (rect.x + 5, rect.y + 12, 32, 27))
            pygame.draw.rect(self.screen, (178, 126, 91), (rect.x + 11, rect.y + 5, 22, 19))
            pygame.draw.rect(self.screen, INK, (rect.x + 13, rect.y + 11, 4, 4))
            pygame.draw.rect(self.screen, INK, (rect.x + 27, rect.y + 11, 4, 4))
            pygame.draw.rect(self.screen, (115, 77, 53), (rect.x + 29, rect.y + 32, 12, 5))
        else:
            pygame.draw.rect(self.screen, (132, 139, 125), (rect.x + 2, rect.y + 13, 39, 28))
            pygame.draw.rect(self.screen, (162, 166, 145), (rect.x + 7, rect.y + 3, 29, 25))
            pygame.draw.polygon(self.screen, (162, 166, 145), [(rect.x + 8, rect.y + 5), (rect.x + 10, rect.y - 5), (rect.x + 18, rect.y + 5)])
            pygame.draw.rect(self.screen, GOLD, (rect.x + 12, rect.y + 12, 4, 4))
            pygame.draw.rect(self.screen, GOLD, (rect.x + 27, rect.y + 12, 4, 4))
        for i in range(enemy["health"]):
            pygame.draw.rect(self.screen, RED, (rect.centerx - 8 + i * 11, rect.top - 9, 7, 5))

    def draw_boss(self, boss, camera):
        rect = boss["rect"].move(-round(camera), 0)
        pygame.draw.rect(self.screen, (226, 151, 65), (rect.x + 4, rect.y + 13, 67, 47))
        pygame.draw.rect(self.screen, (244, 219, 180), (rect.x + 21, rect.y + 34, 38, 25))
        pygame.draw.polygon(self.screen, (226, 151, 65), [(rect.x + 8, rect.y + 19), (rect.x + 11, rect.y - 4), (rect.x + 27, rect.y + 14)])
        pygame.draw.polygon(self.screen, (226, 151, 65), [(rect.x + 48, rect.y + 14), (rect.x + 63, rect.y - 4), (rect.x + 68, rect.y + 20)])
        for offset in (17, 34, 51):
            pygame.draw.line(self.screen, INK, (rect.x + offset, rect.y + 16), (rect.x + offset - 5, rect.y + 36), 5)
        pygame.draw.rect(self.screen, INK, (rect.x + 25, rect.y + 28, 5, 4))
        pygame.draw.rect(self.screen, INK, (rect.x + 48, rect.y + 28, 5, 4))

    def draw_boss_trap(self, trap, camera):
        rect = trap["rect"].move(-round(camera), 0)
        self.draw_spikes(rect, trap["active"] > 0)
        lever_x = round(trap["lever"].x - camera)
        lever_y = round(trap["lever"].y)
        pygame.draw.rect(self.screen, GOLD, (lever_x - 8, lever_y - 9, 16, 18))
        pygame.draw.rect(self.screen, INK, (lever_x - 3, lever_y - 5, 6, 10))
        label = "E" if trap["cooldown"] <= 0 else str(int(trap["cooldown"]) + 1)
        self.blit_text(label, lever_x - 5, lever_y - 30, PAPER, self.small_font)

    def draw_hud(self):
        pygame.draw.rect(self.screen, INK, (0, 0, SCREEN_W, HUD_H))
        if self.stage_index < 2:
            title = "NIVEL {} - {}".format(self.stage_index + 1, self.stage["name"])
        else:
            title = "NIVEL FINAL - Palacio de los brujos"
        self.blit_text(title, 18, 9, GOLD, self.font)
        for i in range(5):
            color = RED if i < self.health else (82, 77, 73)
            pygame.draw.rect(self.screen, color, (20 + i * 23, 45, 17, 14), border_radius=4)
        remaining = max(0, TIME_LIMIT - int(self.total_time))
        self.blit_text("Tiempo {:02d}:{:02d}".format(remaining // 60, remaining % 60), 870, 10, PAPER, self.font)
        if self.boss is not None:
            self.blit_text("Tigre:", 870, 43, PAPER, self.small_font)
            for i in range(3):
                color = RED if i < self.boss["health"] else (82, 77, 73)
                pygame.draw.rect(self.screen, color, (920 + i * 33, 45, 25, 15), border_radius=4)
        elif self.enemy is not None:
            self.blit_text("Derrota a la criatura para abrir el camino.", 330, 48, PAPER, self.small_font)
        else:
            self.blit_text("¡Camino abierto! Avanza hacia la derecha.", 330, 48, PAPER, self.small_font)

    def draw_menu(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((24, 27, 33, 208))
        self.screen.blit(overlay, (0, 0))
        title = self.title_font.render("Tres personas hacen un tigre", True, GOLD)
        self.screen.blit(title, title.get_rect(center=(SCREEN_W // 2, 112)))
        lines = (
            "Atraviesa el bosque de bambú, cruza el mercado y llega al palacio.",
            "Tres guías prometen ayudarte, pero conocen demasiado bien las trampas.",
            "Mover: A/D o flechas     Saltar: W o flecha arriba     Atacar: ESPACIO",
            "En el nivel final, usa E junto a las palancas para activar las trampas.",
            "",
            "Pulsa ENTER o ESPACIO para comenzar",
        )
        for i, line in enumerate(lines):
            color = GOLD if i == len(lines) - 1 else PAPER
            text = self.font.render(line, True, color)
            self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 244 + i * 48)))

    def draw_end_screen(self, victory):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((24, 27, 33, 220))
        self.screen.blit(overlay, (0, 0))
        if victory:
            title = "¡Mei está a salvo!"
            detail = "Los tres brujos vuelven a su forma humana, derrotados."
            for i, x in enumerate((SCREEN_W // 2 - 88, SCREEN_W // 2 - 2, SCREEN_W // 2 + 84)):
                pygame.draw.ellipse(self.screen, GUIDE_COLORS[i], (x - 20, 378, 42, 17))
                pygame.draw.circle(self.screen, (237, 199, 157), (x - 18, 378), 9)
            self.draw_guide(SCREEN_W // 2 + 125, 350, (211, 88, 119))
        else:
            title = "Fin del camino"
            detail = "Aprende el ritmo de los saltos y las trampas, e inténtalo otra vez."
        text = self.title_font.render(title, True, GOLD if victory else (227, 119, 90))
        self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 210)))
        text = self.font.render(detail, True, PAPER)
        self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 292)))
        text = self.font.render("Pulsa ENTER o ESPACIO para volver al menú", True, GOLD)
        self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 520)))

    def draw_message(self, text):
        box = pygame.Rect(115, SCREEN_H - 58, SCREEN_W - 230, 40)
        pygame.draw.rect(self.screen, INK, box, border_radius=7)
        pygame.draw.rect(self.screen, GOLD, box, 2, border_radius=7)
        rendered = self.small_font.render(text, True, PAPER)
        self.screen.blit(rendered, rendered.get_rect(center=box.center))

    def blit_text(self, text, x, y, color, font):
        self.screen.blit(font.render(text, True, color), (x, y))

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)
            self.update(dt, pygame.key.get_pressed())
            self.draw()


def main():
    Game().run()


if __name__ == "__main__":
    main()
