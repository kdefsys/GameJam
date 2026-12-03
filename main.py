import math
import sys

import pygame


SCREEN_W = 1000
SCREEN_H = 650
HUD_H = 94
FPS = 60
TIME_LIMIT = 5 * 60

INK = (35, 38, 42)
PAPER = (242, 226, 190)
GOLD = (238, 183, 77)
VERMILION = (190, 60, 48)
JADE = (83, 151, 119)

STAGES = (
    {
        "name": "Mercado de los faroles",
        "subtitle": "Los guías conocen cada rincón... demasiado bien.",
        "kind": "macaque",
        "enemy_name": "Macaque",
        "enemy_pos": (590, 350),
        "hazards": (
            {"rect": (310, 285, 142, 128), "period": 3.2, "active": 1.15, "offset": 0.3, "guide": 0},
            {"rect": (648, 165, 118, 112), "period": 4.1, "active": 1.1, "offset": 2.0, "guide": 1},
        ),
    },
    {
        "name": "Paso del bosque de bambú",
        "subtitle": "El camino se mueve. Observa los pinchos antes de cruzar.",
        "kind": "guardian",
        "enemy_name": "Guardian de piedra",
        "enemy_pos": (600, 360),
        "hazards": (
            {"rect": (380, 185, 112, 145), "period": 3.5, "active": 1.2, "offset": 1.2, "guide": 1},
            {"rect": (605, 385, 148, 122), "period": 4.4, "active": 1.3, "offset": 0.5, "guide": 2},
        ),
    },
    {
        "name": "Templo de la última campana",
        "subtitle": "Una puerta, un mecanismo y tres sonrisas falsas.",
        "kind": "fox",
        "enemy_name": "Zorro espiritual",
        "enemy_pos": (720, 340),
        "hazards": (
            {"rect": (302, 388, 150, 128), "period": 3.4, "active": 1.15, "offset": 1.6, "guide": 0},
            {"rect": (528, 195, 138, 126), "period": 4.0, "active": 1.25, "offset": 0.2, "guide": 2},
            {"rect": (748, 392, 110, 125), "period": 3.8, "active": 1.1, "offset": 2.2, "guide": 1},
        ),
    },
)

GUIDE_COLORS = ((75, 120, 173), (173, 79, 68), (118, 91, 158))
GUIDE_NAMES = ("Guia azul", "Guia rojo", "Guia violeta")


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
        self.total_time = 0.0
        self.reset_game()
        self.state = "menu"

    def reset_game(self):
        self.total_time = 0.0
        self.health = 5
        self.stage_index = 0
        self.player = pygame.Rect(62, 341, 30, 36)
        self.facing = pygame.Vector2(1, 0)
        self.invulnerable = 0.0
        self.attack_cooldown = 0.0
        self.attack_flash = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.boss = None
        self.start_stage(0)
        self.state = "playing"

    def start_stage(self, index):
        self.stage_index = index
        self.stage_time = 0.0
        self.reveal_timer = 0.0
        self.player.topleft = (62, 341)
        self.guides = [
            pygame.Rect(224, 222, 30, 38),
            pygame.Rect(493, 500, 30, 38),
            pygame.Rect(792, 224, 30, 38),
        ]
        self.hazards = []
        self.enemy = None
        self.exit_rect = pygame.Rect(910, 315, 58, 112)
        self.boss = None

        if index < len(STAGES):
            stage = STAGES[index]
            self.enemy = {
                "kind": stage["kind"],
                "name": stage["enemy_name"],
                "rect": pygame.Rect(stage["enemy_pos"][0], stage["enemy_pos"][1], 42, 42),
                "health": 2 if stage["kind"] != "macaque" else 1,
                "speed": 82 if stage["kind"] == "guardian" else 103,
                "contact_cooldown": 0.0,
            }
            for hazard in stage["hazards"]:
                self.hazards.append(
                    {
                        **hazard,
                        "rect": pygame.Rect(hazard["rect"]),
                        "was_active": False,
                    }
                )
            self.show_message(stage["subtitle"], 3.4)
        else:
            self.exit_rect = None
            self.boss = {
                "rect": pygame.Rect(472, 322, 74, 62),
                "health": 3,
                "speed": 105,
                "contact_cooldown": 0.0,
                "stun": 0.0,
            }
            self.guides = [
                pygame.Rect(442, 332, 30, 38),
                pygame.Rect(497, 305, 30, 38),
                pygame.Rect(552, 332, 30, 38),
            ]
            self.reveal_timer = 2.8
            self.traps = [
                {"pos": (305, 232), "active": 0.0, "cooldown": 0.0, "used": False},
                {"pos": (500, 500), "active": 0.0, "cooldown": 0.0, "used": False},
                {"pos": (738, 230), "active": 0.0, "cooldown": 0.0, "used": False},
            ]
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
        if key == pygame.K_SPACE:
            self.attack()
        elif key == pygame.K_e and self.boss is not None:
            self.activate_nearby_trap()

    def attack(self):
        if self.attack_cooldown > 0:
            return
        self.attack_cooldown = 0.36
        self.attack_flash = 0.18
        if self.enemy is not None:
            target = self.enemy["rect"]
            attack_rect = pygame.Rect(self.player)
            attack_rect.inflate_ip(74, 42)
            if self.facing.x > 0:
                attack_rect.left = self.player.centerx
            elif self.facing.x < 0:
                attack_rect.right = self.player.centerx
            elif self.facing.y > 0:
                attack_rect.top = self.player.centery
            else:
                attack_rect.bottom = self.player.centery
            if attack_rect.colliderect(target):
                self.enemy["health"] -= 1
                if self.enemy["health"] <= 0:
                    name = self.enemy["name"]
                    self.enemy = None
                    self.show_message(name + " derrotado. Busca la salida dorada.")
                else:
                    self.show_message("Buen golpe. Acercate y vuelve a atacar.", 1.5)
        elif self.boss is not None:
            attack_rect = pygame.Rect(self.player)
            attack_rect.inflate_ip(86, 54)
            if attack_rect.colliderect(self.boss["rect"]):
                self.boss["stun"] = 0.55
                self.show_message("El tigre se tambalea, pero solo las trampas lo hieren.", 2.0)

    def activate_nearby_trap(self):
        for trap in self.traps:
            if trap["cooldown"] > 0:
                continue
            if pygame.Vector2(self.player.center).distance_to(pygame.Vector2(trap["pos"])) <= 72:
                trap["active"] = 1.35
                trap["cooldown"] = 3.1
                trap["used"] = False
                self.show_message("Trampa activada. Atrae al tigre hacia los pinchos.", 2.0)
                return
        self.show_message("Acercate a una palanca dorada para activar una trampa.", 1.7)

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
            self.show_message("Se agoto el tiempo. Intentalo otra vez.", 8.0)
            return

        move = pygame.Vector2(
            int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a]),
            int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(keys[pygame.K_UP] or keys[pygame.K_w]),
        )
        if move.length_squared() > 0:
            move = move.normalize()
            self.facing = move
            self.player.x += round(move.x * 220 * dt)
            self.player.y += round(move.y * 220 * dt)
        self.player.left = clamp(self.player.left, 24, SCREEN_W - self.player.width - 22)
        self.player.top = clamp(self.player.top, HUD_H + 12, SCREEN_H - self.player.height - 18)

        if self.stage_index < len(STAGES):
            self.update_regular_stage(dt)
        else:
            self.update_boss_stage(dt)

    def update_regular_stage(self, dt):
        for hazard in self.hazards:
            phase = (self.stage_time + hazard["offset"]) % hazard["period"]
            active = phase < hazard["active"]
            if active and not hazard["was_active"]:
                guide_name = GUIDE_NAMES[hazard["guide"]]
                self.show_message(guide_name + ": \"Uy, se activo la trampa...\"", 1.8)
            hazard["was_active"] = active
            if active and self.player.colliderect(hazard["rect"]):
                self.damage_player()

        if self.enemy is not None:
            enemy = self.enemy
            enemy["contact_cooldown"] = max(0.0, enemy["contact_cooldown"] - dt)
            direction = pygame.Vector2(self.player.center) - pygame.Vector2(enemy["rect"].center)
            if direction.length_squared() > 1:
                direction = direction.normalize()
                enemy["rect"].x += round(direction.x * enemy["speed"] * dt)
                enemy["rect"].y += round(direction.y * enemy["speed"] * dt)
            enemy["rect"].clamp_ip(pygame.Rect(24, HUD_H + 10, SCREEN_W - 48, SCREEN_H - HUD_H - 28))
            if self.player.colliderect(enemy["rect"]) and enemy["contact_cooldown"] <= 0:
                enemy["contact_cooldown"] = 1.1
                self.damage_player()

        if self.enemy is None and self.player.colliderect(self.exit_rect):
            self.start_stage(self.stage_index + 1)

    def update_boss_stage(self, dt):
        if self.reveal_timer > 0:
            self.reveal_timer = max(0.0, self.reveal_timer - dt)
            if self.reveal_timer == 0:
                self.show_message("Atrae al tigre a una trampa y pulsa E.", 3.0)
            return
        boss = self.boss
        boss["contact_cooldown"] = max(0.0, boss["contact_cooldown"] - dt)
        boss["stun"] = max(0.0, boss["stun"] - dt)
        for trap in self.traps:
            trap["cooldown"] = max(0.0, trap["cooldown"] - dt)
            trap["active"] = max(0.0, trap["active"] - dt)

        if boss["stun"] <= 0:
            direction = pygame.Vector2(self.player.center) - pygame.Vector2(boss["rect"].center)
            if direction.length_squared() > 1:
                direction = direction.normalize()
                boss["rect"].x += round(direction.x * boss["speed"] * dt)
                boss["rect"].y += round(direction.y * boss["speed"] * dt)
        boss["rect"].clamp_ip(pygame.Rect(28, HUD_H + 12, SCREEN_W - 56, SCREEN_H - HUD_H - 28))

        for trap in self.traps:
            trap_rect = pygame.Rect(0, 0, 102, 82)
            trap_rect.center = trap["pos"]
            if trap["active"] > 0 and not trap["used"] and boss["rect"].colliderect(trap_rect):
                trap["used"] = True
                boss["health"] -= 1
                boss["stun"] = 0.65
                self.show_message("Los pinchos alcanzan al tigre. Le quedan {} vida(s).".format(boss["health"]), 2.2)
                if boss["health"] <= 0:
                    self.state = "victory"
                    self.show_message("Mei está a salvo. Los tres brujos quedan derrotados.", 8.0)
                    return

        if self.player.colliderect(boss["rect"]) and boss["contact_cooldown"] <= 0:
            boss["contact_cooldown"] = 1.2
            self.damage_player()

    def damage_player(self):
        if self.invulnerable > 0:
            return
        self.health -= 1
        self.invulnerable = 1.0
        self.show_message("Cuidado: perdiste una vida.", 1.3)
        if self.health <= 0:
            self.state = "defeat"
            self.show_message("Te alcanzaron. Pulsa ENTER para volver al menu.", 8.0)

    def draw(self):
        self.draw_background()
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "playing":
            self.draw_game()
        else:
            self.draw_end_screen()
        pygame.display.flip()

    def draw_background(self):
        palettes = (
            ((227, 196, 146), (183, 112, 71), (113, 69, 54)),
            ((165, 190, 135), (101, 135, 91), (59, 91, 71)),
            ((210, 192, 154), (164, 130, 91), (102, 83, 70)),
            ((203, 181, 139), (145, 105, 75), (74, 58, 54)),
        )
        palette = palettes[min(self.stage_index, 3)]
        sky, floor, dark = palette
        self.screen.fill(sky)
        pygame.draw.rect(self.screen, floor, (0, HUD_H, SCREEN_W, SCREEN_H - HUD_H))
        pygame.draw.rect(self.screen, dark, (0, HUD_H, SCREEN_W, 10))
        pygame.draw.rect(self.screen, dark, (0, SCREEN_H - 12, SCREEN_W, 12))

        for x in range(18, SCREEN_W, 90):
            pygame.draw.line(self.screen, (255, 239, 205), (x, HUD_H + 10), (x, SCREEN_H - 14), 1)
        for y in range(HUD_H + 46, SCREEN_H, 74):
            pygame.draw.line(self.screen, (255, 239, 205), (14, y), (SCREEN_W - 14, y), 1)

        if self.stage_index == 0:
            self.draw_market()
        elif self.stage_index == 1:
            self.draw_bamboo()
        else:
            self.draw_temple()
        self.draw_hud()

    def draw_market(self):
        for x in (80, 890):
            roof = [(x - 52, HUD_H + 37), (x - 40, HUD_H + 12), (x, HUD_H + 25), (x + 40, HUD_H + 12), (x + 53, HUD_H + 37)]
            pygame.draw.polygon(self.screen, VERMILION, roof)
            pygame.draw.line(self.screen, GOLD, (x - 43, HUD_H + 36), (x + 43, HUD_H + 36), 4)
        for x in range(150, SCREEN_W, 230):
            self.draw_lantern(x, HUD_H + 59)

    def draw_bamboo(self):
        for x in (48, 112, 882, 946):
            pygame.draw.line(self.screen, (57, 91, 62), (x, HUD_H + 18), (x + 12, SCREEN_H - 20), 8)
            for y in range(HUD_H + 65, SCREEN_H - 25, 82):
                pygame.draw.line(self.screen, (198, 215, 147), (x - 4, y), (x + 17, y + 2), 3)
                pygame.draw.line(self.screen, (57, 91, 62), (x + 4, y + 4), (x - 22, y - 11), 3)

    def draw_temple(self):
        for x in (90, 910):
            pygame.draw.rect(self.screen, (153, 74, 55), (x - 12, HUD_H + 18, 24, 84))
            pygame.draw.polygon(self.screen, GOLD, [(x - 34, HUD_H + 26), (x - 23, HUD_H + 7), (x, HUD_H + 15), (x + 23, HUD_H + 7), (x + 34, HUD_H + 26)])
        for x in range(190, SCREEN_W, 250):
            pygame.draw.circle(self.screen, (229, 207, 165), (x, SCREEN_H - 45), 25, 2)

    def draw_lantern(self, x, y):
        pygame.draw.line(self.screen, INK, (x, y - 20), (x, y - 10), 2)
        pygame.draw.ellipse(self.screen, (188, 55, 44), (x - 11, y - 10, 22, 27))
        pygame.draw.line(self.screen, GOLD, (x - 8, y + 17), (x + 8, y + 17), 2)

    def draw_hud(self):
        pygame.draw.rect(self.screen, INK, (0, 0, SCREEN_W, HUD_H))
        if self.stage_index < len(STAGES):
            title = "NIVEL {} - {}".format(self.stage_index + 1, STAGES[self.stage_index]["name"])
        else:
            title = "JEFE FINAL - Los tres brujos"
        self.blit_text(title, 22, 10, GOLD, self.font)
        self.blit_text("Vidas:", 22, 49, PAPER, self.small_font)
        for i in range(5):
            color = VERMILION if i < self.health else (88, 83, 79)
            pygame.draw.circle(self.screen, color, (86 + i * 22, 60), 8)
            pygame.draw.circle(self.screen, GOLD, (86 + i * 22, 60), 8, 1)
        remaining = max(0, TIME_LIMIT - int(self.total_time))
        self.blit_text("Tiempo {:02d}:{:02d}".format(remaining // 60, remaining % 60), 810, 12, PAPER, self.font)
        if self.boss is not None:
            self.blit_text("Tigre:", 810, 50, PAPER, self.small_font)
            for i in range(3):
                color = VERMILION if i < self.boss["health"] else (88, 83, 79)
                pygame.draw.rect(self.screen, color, (860 + i * 30, 52, 23, 16), border_radius=4)
        else:
            objective = "Derrota a la criatura y llega a la puerta dorada."
            self.blit_text(objective, 230, 53, (218, 210, 187), self.small_font)

    def draw_game(self):
        if self.stage_index < len(STAGES):
            self.draw_regular_stage()
        else:
            self.draw_boss_stage()
        self.draw_player()
        if self.message_timer > 0 and self.message:
            self.draw_message(self.message)

    def draw_regular_stage(self):
        for hazard in self.hazards:
            self.draw_spikes(hazard["rect"], hazard["was_active"])
        for index, guide in enumerate(self.guides):
            self.draw_person(guide, GUIDE_COLORS[index], hood=True)
        if self.enemy is not None:
            self.draw_creature(self.enemy)
        if self.exit_rect is not None:
            color = GOLD if self.enemy is None else (106, 96, 78)
            pygame.draw.rect(self.screen, color, self.exit_rect, border_radius=20)
            pygame.draw.rect(self.screen, INK, self.exit_rect.inflate(-16, -16), border_radius=16)
            pygame.draw.circle(self.screen, (246, 220, 156), (self.exit_rect.centerx, self.exit_rect.centery), 7)
            label = "SALIDA" if self.enemy is None else "CERRADA"
            self.blit_text(label, self.exit_rect.left - 4, self.exit_rect.bottom + 5, PAPER, self.small_font)

    def draw_boss_stage(self):
        if self.reveal_timer > 0:
            progress = 2.8 - self.reveal_timer
            for index, guide in enumerate(self.guides):
                self.draw_person(guide, GUIDE_COLORS[index], hood=True)
            radius = round(24 + progress * 24)
            pygame.draw.circle(self.screen, GOLD, (512, 350), radius, 4)
            pygame.draw.circle(self.screen, (255, 239, 195), (512, 350), max(8, radius // 2), 2)
            self.blit_text("¡Los tres se convierten en un tigre!", 356, 430, INK, self.font)
            return
        for trap in self.traps:
            area = pygame.Rect(0, 0, 102, 82)
            area.center = trap["pos"]
            self.draw_spikes(area, trap["active"] > 0)
            pygame.draw.circle(self.screen, GOLD, trap["pos"], 13)
            pygame.draw.circle(self.screen, INK, trap["pos"], 13, 2)
            label = "E" if trap["cooldown"] <= 0 else str(int(trap["cooldown"]) + 1)
            text = self.small_font.render(label, True, INK)
            self.screen.blit(text, text.get_rect(center=trap["pos"]))
        self.draw_tiger(self.boss["rect"])
        self.blit_text("Acerca al tigre a los pinchos para herirlo.", 290, SCREEN_H - 38, INK, self.small_font)

    def draw_spikes(self, rect, active):
        base = (179, 55, 46) if active else (117, 101, 77)
        pygame.draw.rect(self.screen, base, rect, border_radius=7)
        pygame.draw.rect(self.screen, GOLD if active else (202, 177, 129), rect, 2, border_radius=7)
        count = max(2, rect.width // 22)
        for i in range(count):
            x = rect.left + 10 + i * max(1, (rect.width - 20) // count)
            tip_y = rect.centery
            points = [(x - 7, tip_y + 15), (x, tip_y - 15), (x + 7, tip_y + 15)]
            pygame.draw.polygon(self.screen, (247, 224, 181) if active else (177, 164, 139), points)

    def draw_player(self):
        if self.invulnerable > 0 and int(self.invulnerable * 12) % 2:
            return
        self.draw_person(self.player, JADE, hood=False)
        if self.attack_flash > 0:
            center = pygame.Vector2(self.player.center) + self.facing * 38
            pygame.draw.circle(self.screen, GOLD, (round(center.x), round(center.y)), 28, 4)

    def draw_person(self, rect, color, hood=False):
        pygame.draw.ellipse(self.screen, (77, 65, 53), (rect.left + 2, rect.bottom - 8, rect.width - 4, 12))
        pygame.draw.polygon(
            self.screen,
            color,
            [(rect.centerx, rect.top + 13), (rect.left + 2, rect.bottom - 4), (rect.right - 2, rect.bottom - 4)],
        )
        pygame.draw.circle(self.screen, (238, 202, 157), (rect.centerx, rect.top + 9), 9)
        if hood:
            pygame.draw.arc(self.screen, INK, (rect.centerx - 11, rect.top, 22, 18), math.pi, 2 * math.pi, 3)
        else:
            pygame.draw.line(self.screen, (246, 231, 205), (rect.left + 7, rect.centery + 3), (rect.right - 7, rect.centery + 3), 2)

    def draw_injured_person(self, center, color):
        x, y = center
        pygame.draw.ellipse(self.screen, (77, 65, 53), (x - 26, y + 9, 52, 12))
        pygame.draw.ellipse(self.screen, color, (x - 17, y - 5, 37, 19))
        pygame.draw.circle(self.screen, (238, 202, 157), (x - 19, y + 1), 9)

    def draw_creature(self, enemy):
        rect = enemy["rect"]
        if enemy["kind"] == "macaque":
            pygame.draw.circle(self.screen, (113, 72, 49), rect.center, 21)
            pygame.draw.circle(self.screen, (197, 138, 101), (rect.centerx, rect.centery + 4), 12)
            pygame.draw.circle(self.screen, (250, 229, 192), (rect.centerx - 5, rect.centery - 2), 2)
            pygame.draw.circle(self.screen, (250, 229, 192), (rect.centerx + 5, rect.centery - 2), 2)
        elif enemy["kind"] == "guardian":
            pygame.draw.ellipse(self.screen, (134, 139, 122), rect)
            pygame.draw.circle(self.screen, GOLD, (rect.centerx - 7, rect.centery - 3), 3)
            pygame.draw.circle(self.screen, GOLD, (rect.centerx + 7, rect.centery - 3), 3)
            pygame.draw.arc(self.screen, INK, (rect.left + 9, rect.top + 9, 24, 24), 0, math.pi, 2)
        else:
            pygame.draw.ellipse(self.screen, (185, 105, 54), rect)
            pygame.draw.circle(self.screen, (244, 215, 154), (rect.centerx, rect.centery + 5), 10)
            pygame.draw.polygon(self.screen, (185, 105, 54), [(rect.left + 4, rect.top + 13), (rect.left + 10, rect.top - 3), (rect.left + 17, rect.top + 10)])
            pygame.draw.polygon(self.screen, (185, 105, 54), [(rect.right - 4, rect.top + 13), (rect.right - 10, rect.top - 3), (rect.right - 17, rect.top + 10)])
        for i in range(enemy["health"]):
            pygame.draw.circle(self.screen, VERMILION, (rect.centerx - 7 + i * 14, rect.top - 8), 4)

    def draw_tiger(self, rect):
        pygame.draw.ellipse(self.screen, (226, 151, 65), rect)
        pygame.draw.circle(self.screen, (242, 219, 180), (rect.centerx, rect.centery + 12), 19)
        pygame.draw.polygon(self.screen, (226, 151, 65), [(rect.left + 9, rect.top + 18), (rect.left + 13, rect.top - 5), (rect.left + 27, rect.top + 10)])
        pygame.draw.polygon(self.screen, (226, 151, 65), [(rect.right - 9, rect.top + 18), (rect.right - 13, rect.top - 5), (rect.right - 27, rect.top + 10)])
        for offset in (-19, 0, 19):
            pygame.draw.line(self.screen, INK, (rect.centerx + offset, rect.top + 17), (rect.centerx + offset // 2, rect.centery + 2), 5)
        pygame.draw.circle(self.screen, INK, (rect.centerx - 8, rect.centery + 3), 3)
        pygame.draw.circle(self.screen, INK, (rect.centerx + 8, rect.centery + 3), 3)

    def draw_menu(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((24, 29, 34, 210))
        self.screen.blit(overlay, (0, 0))
        title = self.title_font.render("Tres personas hacen un tigre", True, GOLD)
        self.screen.blit(title, title.get_rect(center=(SCREEN_W // 2, 112)))
        lines = (
            "Mei ha desaparecido en un reino inspirado en China.",
            "Tres guías ofrecen ayudarte a cruzar sus trampas.",
            "Pero... puedes confiar en ellos?",
            "",
            "Mover: WASD o flechas     Golpear: ESPACIO",
            "En el jefe final: acércate a una palanca y pulsa E.",
            "Derrota a las criaturas, sobrevive y escapa del tigre.",
            "",
            "Pulsa ENTER o ESPACIO para comenzar",
        )
        for i, line in enumerate(lines):
            color = GOLD if i == len(lines) - 1 else PAPER
            text = self.font.render(line, True, color)
            self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 202 + i * 39)))

    def draw_end_screen(self):
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((24, 29, 34, 222))
        self.screen.blit(overlay, (0, 0))
        if self.state == "victory":
            title = "Mei está a salvo"
            detail = "Los tres brujos, heridos, vuelven a su forma humana."
            color = GOLD
            for i, x in enumerate((SCREEN_W // 2 - 70, SCREEN_W // 2, SCREEN_W // 2 + 70)):
                self.draw_injured_person((x, 366), GUIDE_COLORS[i])
            self.draw_person(pygame.Rect(SCREEN_W // 2 + 122, 343, 30, 40), (214, 91, 117), hood=False)
        else:
            title = "Fin del camino"
            detail = "No te rindas: aprende el ritmo de las trampas e inténtalo de nuevo."
            color = (226, 123, 94)
        text = self.title_font.render(title, True, color)
        self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 210)))
        text = self.font.render(detail, True, PAPER)
        self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 285)))
        text = self.font.render("Pulsa ENTER o ESPACIO para volver al menu", True, GOLD)
        self.screen.blit(text, text.get_rect(center=(SCREEN_W // 2, 500)))

    def draw_message(self, text):
        box = pygame.Rect(100, SCREEN_H - 80, SCREEN_W - 200, 42)
        pygame.draw.rect(self.screen, INK, box, border_radius=8)
        pygame.draw.rect(self.screen, GOLD, box, 2, border_radius=8)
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
