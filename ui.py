"""HUD, instrucciones contextuales, pausa y leyenda de depuración."""
import pygame

import settings as cfg


def render_outlined_text(font, text, color=cfg.COLORS["text"]):
    """Texto pixelado: ocho vecinos negros a 1 px y sombra a (2,2)."""
    glyph = font.render(text, False, color)
    ink = font.render(text, False, (0, 0, 0))
    image = pygame.Surface((glyph.get_width() + 4, glyph.get_height() + 4), pygame.SRCALPHA)
    shadow = ink.copy()
    shadow.set_alpha(155)
    image.blit(shadow, (3, 3))
    for dx, dy in ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0),
                   (-1, 1), (0, 1), (1, 1)):
        image.blit(ink, (1 + dx, 1 + dy))
    image.blit(glyph, (1, 1))
    return image


class UI:
    def __init__(self, assets):
        self.assets = assets
        self.small = pygame.font.Font(None, 16)
        self.normal = pygame.font.Font(None, 20)
        self.title = pygame.font.Font(None, 32)
        self.banner_font = pygame.font.Font(None, 24)
        self.tiny = pygame.font.Font(None, 12)
        self.buttons = []

    def text(self, surface, text, point, color=None, font=None, center=False):
        image = render_outlined_text(font or self.small, text, color or cfg.COLORS["text"])
        rect = image.get_rect(center=point) if center else image.get_rect(topleft=point)
        surface.blit(image, rect)
        return rect

    def panel(self, surface, rect, alpha=225):
        image = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        image.fill((18, 33, 39, alpha))
        surface.blit(image, rect[:2])
        pygame.draw.rect(surface, (173, 145, 87), rect, 1)

    def draw(self, surface, player, level, paused=False, debug=False, fps=0, shake_enabled=True):
        self.buttons = []
        for i in range(player.max_health):
            key = "ui.health_full" if i < player.health else "ui.health_empty"
            surface.blit(self.assets.image(key), (12 + i * 15, 12))
        surface.blit(self.assets.image("ui.chi_frame"), (12, 30))
        fill = self.assets.image("ui.chi_fill")
        width = max(0, min(100, round(player.chi / cfg.CHI_MAX * 100)))
        if width:
            surface.blit(fill, (14, 32), (0, 0, width, 6))
        self.text(surface, f"CHI {int(player.chi):03}", (64, 35), font=self.tiny, center=True)
        dash = "DASH LISTO" if player.dash_ready else ("DASH AL ATERRIZAR" if player.air_dash_used else f"DASH {player.dash_cooldown:.1f}s")
        self.text(surface, dash, (12, 45), cfg.COLORS["jade"] if player.dash_ready else cfg.COLORS["text"], self.tiny)
        if player.empty_chi_time > 0 or player.chi < cfg.CHI_COST:
            self.text(surface, "SIN CHI · USA ESPADA", (12, 57), cfg.COLORS["red"], self.tiny)
        self.panel(surface, (403, 10, 227, 35), 185)
        self.text(surface, "Sendero de Bambú", (411, 14), cfg.COLORS["gold"])
        self.text(surface, f"{level.kills}/{len(level.enemies)}", (588, 13), font=self.normal)
        self.text(surface, "SOLDADOS DERROTADOS", (411, 30), font=self.tiny)
        self.text(surface, "[F1] Debug  [ESC] Pausa  [R] Reiniciar", (411, 48), font=self.tiny)
        self.text(surface, "[F2] Sacudida: " + ("SI" if shake_enabled else "NO"), (411, 59), font=self.tiny)
        self.draw_banner(surface, level)
        if level.message_time > 0 and not level.finished:
            image = render_outlined_text(self.small, level.message, cfg.COLORS["gold"])
            width = image.get_width() + 18
            self.panel(surface, ((640 - width) // 2, 120, width, 23), 220)
            surface.blit(image, image.get_rect(center=(320, 131)))
        guardian = level.guardian
        if guardian.alive and guardian.alerted and level.camera.view.colliderect(guardian.rect):
            self.panel(surface, (176, 10, 208, 41), 225)
            self.text(surface, f"GUARDIÁN DEL SELLO · FASE {guardian.phase}", (280, 20), cfg.COLORS["gold"], self.small, True)
            pygame.draw.rect(surface, (49, 49, 54), (184, 35, 192, 6))
            pygame.draw.rect(surface, cfg.COLORS["red"], (184, 35, round(192 * guardian.health / guardian.max_health), 6))
        if player.health > 0 and not level.finished:
            self.draw_hints(surface, level)
        if debug:
            self.panel(surface, (12, 84, 294, 75), 225)
            self.text(surface, f"F1 DEPURACIÓN   {fps:.0f} FPS   {player.rect.centerx}, {player.rect.bottom}", (20, 91), cfg.COLORS["gold"])
            self.text(surface, "Verde: cuerpo / suelo   Azul: lienzo / plataforma", (20, 107))
            self.text(surface, "Rojo: ataque   Naranja: proyectil / enemigo", (20, 122))
            self.text(surface, "Punto amarillo: anclaje en los pies", (20, 137))
        if paused or player.health <= 0 or level.finished:
            self.overlay(surface, player, level, paused)

    def draw_banner(self, surface, level):
        age = level.banner_age
        if not 0 <= age < 2.5:
            return
        alpha = round(255 * min(1, age / .35, (2.5 - age) / .5))
        banner = pygame.Surface((344, 38), pygame.SRCALPHA)
        pygame.draw.polygon(banner, (24, 40, 37, 225),
                            [(0, 3), (344, 3), (337, 19), (344, 35), (0, 35), (7, 19)])
        pygame.draw.line(banner, (178, 147, 85), (12, 3), (331, 3))
        pygame.draw.line(banner, (178, 147, 85), (12, 34), (331, 34))
        for x in (15, 328):
            pygame.draw.rect(banner, (229, 193, 112), (x, 16, 3, 5))
        self.text(banner, level.banner_title, (172, 19), cfg.COLORS["gold"],
                  self.banner_font, True)
        banner.set_alpha(alpha)
        surface.blit(banner, (148, 76))

    def draw_hints(self, surface, level):
        for hint in level.hints.values():
            if hint.alpha <= 0:
                continue
            key_image = render_outlined_text(self.small, hint.key)
            label = render_outlined_text(self.small, hint.action)
            key_width = max(16, key_image.get_width() + 4)
            width = key_width + label.get_width() + 13
            chip = pygame.Surface((width, 24), pygame.SRCALPHA)
            self.panel(chip, (0, 0, width, 21), 185)
            cap = pygame.transform.scale(self.assets.image("ui.keycap"), (key_width, 16))
            chip.blit(cap, (4, 2))
            chip.blit(key_image, key_image.get_rect(center=(4 + key_width // 2, 10)))
            chip.blit(label, (key_width + 8, 4))
            pygame.draw.polygon(chip, (173, 145, 87, 200),
                                [(width // 2 - 3, 21), (width // 2 + 3, 21), (width // 2, 24)])
            chip.set_alpha(round(255 * min(1, hint.alpha)))
            x, y = level.camera.point(hint.point)
            if -48 < x < cfg.INTERNAL_WIDTH + 48:
                surface.blit(chip, (max(4, min(636 - width, x - width // 2)), max(116, y - 24)))

    def overlay(self, surface, player, level, paused):
        veil = pygame.Surface(cfg.INTERNAL_SIZE, pygame.SRCALPHA)
        veil.fill((8, 18, 26, 170))
        surface.blit(veil, (0, 0))
        self.panel(surface, (150, 91, 340, 192), 250)
        if level.finished:
            title, subtitle = "SELLO RESTAURADO", "Yun devuelve la luz. El bosque vuelve a respirar."
        elif player.health <= 0:
            title, subtitle = "EL CAMINO CONTINÚA", "R: vuelve al último checkpoint con vida y Chi."
        else:
            title, subtitle = "PAUSA", "A/D mover · Espacio saltar · Shift dash · J espada · K Chi"
        self.text(surface, title, (320, 116), cfg.COLORS["gold"], self.title, True)
        self.text(surface, subtitle, (320, 143), center=True)
        actions = []
        if paused and player.health > 0 and not level.finished:
            actions.append(("CONTINUAR  [Esc]", "resume"))
        actions.extend((("REINICIAR CHECKPOINT  [R]", "restart"), ("SALIR", "quit")))
        for index, (label, action) in enumerate(actions):
            box = pygame.Rect(202, 163 + index * 33, 236, 27)
            pygame.draw.rect(surface, (42, 75, 73), box)
            pygame.draw.rect(surface, (120, 150, 125), box, 1)
            self.text(surface, label, box.center, center=True)
            self.buttons.append((box, action))

    def click(self, point):
        return next((action for box, action in self.buttons if box.collidepoint(point)), None)
