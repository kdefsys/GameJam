"""Interfaz nativa sobre el mundo escalado; medidas de diseño de 640×360."""
import math
import pygame
import settings as cfg
from assets_loader import ui_font
from forest_balance import INTRO
from progression_balance import MATERIALS, RECIPES, COSTS, EFFECTS, ROMAN


def render_outlined_text(font, text, color=cfg.COLORS["text"]):
    """Contorno pixel-art, conservado para herramientas de baja resolución."""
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
    GOLD = (185, 149, 83)
    JADE = (113, 216, 166)
    PAPER = (230, 213, 171)

    def __init__(self, assets):
        self.assets = assets
        self.menu_background = assets.image("ui.main_menu_background")
        self.menu_kicker_font = pygame.font.SysFont("georgia", 20, bold=True)
        self.menu_title_font = pygame.font.SysFont("georgia", 62, bold=True)
        self.menu_subtitle_font = pygame.font.SysFont("georgia", 27, bold=True)
        self.menu_button_font = pygame.font.SysFont("georgia", 26, bold=True)
        self.menu_hint_font = pygame.font.SysFont("arial", 14)
        self.size = None
        self.buttons, self.actions = [], []
        self.menu, self.selected = None, 0
        self.frames, self.icons = {}, {}
        self.inventory_feedback = ""
        self.configure(cfg.INTERNAL_SIZE)

    def configure(self, size):
        if self.size == size:
            return
        self.size = size
        self.unit = min(size[0] / 640, size[1] / 360)
        self.small = ui_font(self.px(12), root=self.assets.root)
        self.normal = ui_font(self.px(14), root=self.assets.root)
        self.title = ui_font(self.px(25), title=True, root=self.assets.root)
        self.banner_font = ui_font(self.px(17), title=True, root=self.assets.root)
        self.tiny = ui_font(self.px(10), root=self.assets.root)
        self.frames.clear()
        self.icons.clear()
        self.layout_buttons()

    def px(self, value):
        return max(1, round(value * self.unit))

    def point(self, point):
        return tuple(round(v * self.unit) for v in point)

    def rect(self, rect):
        return pygame.Rect(*self.point(rect[:2]), *self.point(rect[2:]))

    def text(self, surface, text, point, color=None, font=None, center=False):
        # Rasterizar a resolución final; el texto nunca se amplía como un bitmap.
        font = font or self.small
        image = font.render(text, True, color or cfg.COLORS["text"])
        rect = image.get_rect(center=self.point(point)) if center else image.get_rect(topleft=self.point(point))
        surface.blit(font.render(text, True, (9, 16, 15)), rect.move(self.px(.6), self.px(.6)))
        surface.blit(image, rect)
        return rect

    def wrap(self, text, width, font=None):
        font = font or self.small
        lines, line = [], ""
        for word in text.split():
            candidate = (line + " " + word).strip()
            if line and font.size(candidate)[0] > self.px(width):
                lines.append(line)
                line = word
            else:
                line = candidate
        return lines + [line]

    def draw_main_menu(self, surface, selection=0, age=0.0):
        """Portada nocturna de Yun con las acciones principales del juego."""
        target = surface
        design_size = (cfg.INTERNAL_WIDTH * 2, cfg.INTERNAL_HEIGHT * 2)
        surface = pygame.Surface(design_size)
        self.buttons = []
        surface.blit(self.menu_background, (0, 0))

        def menu_text(text, point, font, color):
            image = font.render(text, True, color)
            shadow = font.render(text, True, (10, 10, 17))
            rect = image.get_rect(center=point)
            surface.blit(shadow, rect.move(1, 2))
            surface.blit(image, rect)

        menu_text("YUN", (1003, 108), self.menu_kicker_font, (250, 208, 150))
        menu_text("EL PASO", (1003, 177), self.menu_title_font, (255, 228, 188))
        menu_text("DE LOS CUATRO", (1003, 230),
                  self.menu_subtitle_font, (240, 218, 189))
        menu_text("TALISMANES", (1003, 284),
                  self.menu_title_font, (173, 49, 57))
        pygame.draw.line(surface, (232, 190, 133), (843, 324), (1163, 324), 2)

        actions = (("NUEVA PARTIDA", "start"), ("SALIR", "quit"))
        for index, (label, action) in enumerate(actions):
            box = pygame.Rect(840, 390 + index * 92, 326, 64)
            selected = index == selection
            border = (246, 202, 139) if selected else (177, 142, 108)
            pygame.draw.rect(surface, (5, 5, 10), box.move(0, 5), border_radius=4)
            pygame.draw.rect(surface, (124, 34, 44) if selected else (25, 20, 25),
                             box, border_radius=4)
            pygame.draw.rect(surface, border, box, 2, border_radius=4)
            for x in (box.left + 12, box.right - 12):
                for y in (box.top + 12, box.bottom - 12):
                    pygame.draw.rect(surface, border, (x - 4, y - 4, 8, 8), 1)
            pygame.draw.line(surface, border, (box.left + 22, box.top + 7),
                             (box.left + 53, box.top + 7), 1)
            pygame.draw.line(surface, border, (box.right - 53, box.bottom - 7),
                             (box.right - 22, box.bottom - 7), 1)
            menu_text(label, box.center, self.menu_button_font,
                      (255, 236, 204) if selected else (226, 208, 183))
            self.buttons.append((box, action))

        menu_text("FLECHAS - ENTER PARA SELECCIONAR",
                  (1003, 604), self.menu_hint_font, (218, 201, 174))

        petals = pygame.Surface(design_size, pygame.SRCALPHA)
        for i in range(8):
            x = round((i * 167 + math.sin(age * .6 + i) * 16) % design_size[0])
            y = round((i * 89 + age * (10 + i % 3)) % design_size[1])
            if (x < 360 or x > 760) and not (820 <= x <= 1180 and 370 <= y <= 560):
                pygame.draw.ellipse(petals, (238, 143, 159, 180), (x, y, 8, 4))
        surface.blit(petals, (0, 0))

        pygame.transform.smoothscale(surface, target.get_size(), target)
        scale_x = target.get_width() / design_size[0]
        scale_y = target.get_height() / design_size[1]
        self.buttons = [
            (pygame.Rect(round(box.x * scale_x), round(box.y * scale_y),
                         round(box.width * scale_x), round(box.height * scale_y)),
             action)
            for box, action in self.buttons
        ]

    def panel(self, surface, rect, alpha=235, style="wood"):
        """Madera biselada, doble filete, vetas y clavos de bronce."""
        box = self.rect(rect)
        token = (box.size, alpha, style)
        if token not in self.frames:
            if len(self.frames) > 256:
                self.frames.clear()
            image = pygame.Surface(box.size, pygame.SRCALPHA)
            w, h = box.size
            cut, inset = self.px(4), self.px(3)
            shape = [(cut, 0), (w-cut-1, 0), (w-1, cut), (w-1, h-cut-1),
                     (w-cut-1, h-1), (cut, h-1), (0, h-cut-1), (0, cut)]
            base = {"wood": (32, 35, 27), "jade": (29, 65, 52),
                    "loss": (54, 31, 29), "paper": (68, 57, 37)}[style]
            pygame.draw.polygon(image, (*base, alpha), shape)
            for y in range(self.px(7), h-inset, self.px(7)):
                pygame.draw.line(image, (*[c+7 for c in base], alpha), (inset+1, y), (w-inset-2, y))
            pygame.draw.polygon(image, (*self.GOLD, alpha), shape, self.px(1))
            inner = image.get_rect().inflate(-inset*2, -inset*2)
            pygame.draw.rect(image, (100, 91, 59, alpha), inner, self.px(.5))
            pygame.draw.line(image, (13, 23, 18, alpha), inner.bottomleft, inner.bottomright, self.px(2))
            if w > self.px(80) and h > self.px(25):
                for x in (self.px(7), w-self.px(7)):
                    for y in (self.px(7), h-self.px(7)):
                        pygame.draw.circle(image, (211, 175, 99, alpha), (x, y), self.px(1))
            self.frames[token] = image
        surface.blit(self.frames[token], box)

    def icon(self, surface, key, point, size=None, index=0):
        image = self.assets.image(key, index)
        target = self.point(size or image.get_size())
        token = (key, index, target)
        if token not in self.icons:
            self.icons[token] = pygame.transform.scale(image, target)
        surface.blit(self.icons[token], self.point(point))

    def number(self, surface, value, point, *, center=False):
        """Dígitos del atlas, con contorno para leerlos sobre cualquier fondo."""
        value = str(value)
        x, y = point
        if center:
            x -= len(value) * 4
            y -= 4
        for char in value:
            if char.isdigit() and char.isascii():
                token = ("digit", int(char), self.px(8))
                if token not in self.icons:
                    glyph = pygame.transform.scale(self.assets.image("ui.digits", int(char)),
                                                   self.point((8, 8)))
                    outline = pygame.Surface((glyph.get_width()+2, glyph.get_height()+2), pygame.SRCALPHA)
                    mask = pygame.mask.from_surface(glyph).to_surface(
                        setcolor=(9, 16, 15), unsetcolor=(0, 0, 0, 0))
                    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
                        outline.blit(mask, (dx, dy))
                    outline.blit(glyph, (1, 1))
                    self.icons[token] = outline
                px, py = self.point((x, y))
                surface.blit(self.icons[token], (px-1, py-1))
            else:
                self.text(surface, char, (x+4, y+4), font=self.tiny, center=True)
            x += 8

    def meter(self, surface, name, point, ratio):
        """Recortar los píxeles originales antes del escalado de resolución."""
        self.icon(surface, "ui." + name + "_frame", point)
        fill = self.assets.image("ui." + name + "_fill")
        width = round(fill.get_width() * max(0, min(1, ratio)))
        if width:
            token = ("meter", name, width, self.size)
            if token not in self.icons:
                cropped = fill.subsurface((0, 0, width, fill.get_height()))
                self.icons[token] = pygame.transform.scale(cropped, self.point(cropped.get_size()))
            surface.blit(self.icons[token], self.point((point[0]+2, point[1]+2)))

    def keycap(self, surface, key, point, width=None):
        width = width or max(20, self.small.size(key)[0]/self.unit+10)
        self.icon(surface, "ui.keycap", point, (width, 20))
        self.text(surface, key, (point[0]+width/2, point[1]+9), self.PAPER, center=True)
        return width

    def set_menu(self, player, level, paused, help_open=False, fullscreen=False, inventory_open=False):
        if inventory_open:
            mode = "inventory"
            actions = [("COMBINAR", "craft." + recipe) for recipe in RECIPES] + [("VOLVER  [I / Esc]", "back")]
        elif help_open:
            mode, actions = "help", [("VOLVER  [Esc / H]", "back")]
        elif level.finished and not level.outro_skipped:
            mode = "victory"
            next_labels = {"market": "SEGUIR AL MERCADO  [Enter]",
                           "fortress": "SEGUIR A LA FORTALEZA  [Enter]"}
            label = next_labels.get(level.definition.next_level, "CERRAR RELATO  [Enter]")
            actions = [(label, "skip_outro"), ("CÓMO JUGAR", "help"),
                       ("REINICIAR  [R]", "restart"), ("SALIR", "quit")]
        elif player.health <= 0:
            mode = "defeat"
            actions = [("REINTENTAR CHECKPOINT  [R]", "restart"), ("CÓMO JUGAR", "help"), ("SALIR", "quit")]
        elif paused:
            mode = "pause"
            actions = [("CONTINUAR  [Esc]", "resume"), ("CÓMO JUGAR  [H]", "help"),
                       ("INVENTARIO Y MEJORAS  [I]", "inventory"),
                       ("REINICIAR  [R]", "restart"),
                       (("MODO VENTANA" if fullscreen else "PANTALLA COMPLETA")+"  [F11]", "fullscreen"),
                       ("SALIR", "quit")]
        else:
            mode, actions = None, []
        if mode != self.menu:
            self.selected = 0
        self.menu, self.actions = mode, actions
        self.layout_buttons()

    def layout_buttons(self):
        if self.menu == "inventory":
            boxes = [(30, 119 + i*58, 580, 54) for i in range(3)] + [(204, 316, 232, 26)]
        elif self.menu == "help":
            boxes = [(204, 316, 232, 26)]
        else:
            start = 184 if self.menu == "victory" else (150 if self.menu == "pause" else 164)
            spacing = 27 if self.menu == "pause" else 29
            boxes = [(193, start+index*spacing, 254, 25) for index in range(len(self.actions))]
        self.buttons = [(self.rect(box), action) for box, (_, action) in zip(boxes, self.actions)]

    def navigate(self, key):
        if not self.actions:
            return None
        if key in (pygame.K_UP, pygame.K_DOWN):
            self.selected = (self.selected+(-1 if key == pygame.K_UP else 1)) % len(self.actions)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self.actions[self.selected][1]
        return None

    def hover(self, point):
        for index, (box, _) in enumerate(self.buttons):
            if box.collidepoint(point):
                self.selected = index
                return

    def click(self, point):
        """Píxeles de UI/viewport; Game sólo resta las bandas de la ventana."""
        self.hover(point)
        return next((action for box, action in self.buttons if box.collidepoint(point)), None)

    def draw_buttons(self, surface):
        for index, ((box, _), (label, _)) in enumerate(zip(self.buttons, self.actions)):
            logical = tuple(v/self.unit for v in box)
            chosen = index == self.selected
            self.panel(surface, logical, 255, "jade" if chosen else "wood")
            self.text(surface, label, (box.centerx/self.unit+4, box.centery/self.unit),
                      self.JADE if chosen else self.PAPER, center=True)
            if chosen:
                self.icon(surface, "ui.talisman_rabbit", (logical[0]+5, logical[1]+4), (17, 17))

    def draw(self, surface, player, level, paused=False, debug=False, fps=0,
             shake_enabled=True, help_open=False, fullscreen=False, inventory_open=False):
        self.configure(surface.get_size())
        self.set_menu(player, level, paused, help_open, fullscreen, inventory_open)
        for i in range(player.max_health):
            self.icon(surface, "ui.health_full" if i < player.health else "ui.health_empty", (12+i*15, 12))
        self.meter(surface, "chi", (12, 30), player.chi/cfg.CHI_MAX)
        self.number(surface, f"{int(player.chi):03}", (64, 35), center=True)
        self.draw_inventory_hud(surface, player)
        if player.empty_chi_time > 0 or player.chi < player.progression.chi_cost:
            self.text(surface, "SIN CHI · USA ESPADA", (12, 43), cfg.COLORS["red"], self.tiny)
        self.panel(surface, (403, 10, 227, 43), 220)
        self.text(surface, level.definition.title, (414, 16), self.PAPER, self.normal)
        self.number(surface, f"{level.kills}/{len(level.enemies)}", (586, 19))
        self.text(surface, "PISTA DE LIAN ENCONTRADA" if getattr(level, "lian_clue_seen", False) else "SOLDADOS DERROTADOS", (414, 36), font=self.tiny)
        if not player.sword_charging:
            if level.message_time > 0 and not level.finished:
                self.draw_message(surface, level)
            else:
                self.draw_banner(surface, level)
        guardian = level.guardian
        if guardian is not None and guardian.alive and guardian.alerted and level.camera.view.colliderect(guardian.rect):
            self.panel(surface, (150, 314, 340, 36))
            self.text(surface, f"{level.definition.boss_title} · {guardian.phase}/2", (320, 325), self.PAPER, self.small, True)
            self.meter(surface, "boss_bar", (158, 336), guardian.health/guardian.max_health)
        if player.health > 0 and not level.finished and not self.menu:
            self.draw_hints(surface, level)
            if player.sword_charging:
                self.draw_charge_bar(surface, player)
            if level.tutorial_feedback_time > 0:
                self.text(surface, level.tutorial_feedback, (320, 309), self.JADE, self.small, True)
        if debug:
            self.panel(surface, (12, 128, 355, 75))
            self.text(surface, f"F1 DEPURACIÓN · {fps:.0f} FPS · {player.rect.centerx}, {player.rect.bottom}", (22, 137), self.PAPER)
            self.text(surface, "Verde: cuerpo / suelo · Azul: lienzo / plataforma", (22, 154))
            self.text(surface, "Rojo: ataque · Naranja: proyectil / enemigo", (22, 170))
            self.text(surface, "F2 Sacudida: "+("SÍ" if shake_enabled else "NO"), (22, 187), self.JADE)
        if level.finished and level.outro_skipped and not paused and not help_open:
            for i, line in enumerate(self.wrap(level.definition.exit_message + " [R] Checkpoint · [Esc] Menú", 460)):
                self.text(surface, line, (320, 135+i*16), self.PAPER, center=True)
        if self.menu:
            self.overlay(surface, player, level, paused, shake_enabled)

    def draw_slots(self, surface, progression, origin=(12, 98), detailed=False):
        for index, slot in enumerate(progression.slots):
            x, y = origin[0] + index * (145 if detailed else 28), origin[1]
            self.panel(surface, (x, y, 26, 26), 245)
            if slot:
                self.icon(surface, "material." + slot[0], (x+2, y+2), (20, 20))
                self.number(surface, slot[1], (x+18, y+20), center=True)
                if detailed:
                    for row, line in enumerate(self.wrap(MATERIALS.get(slot[0], (slot[0],))[0], 110, self.tiny)):
                        self.text(surface, line, (x+30, y+3+row*11), font=self.tiny)
            elif detailed:
                self.text(surface, "Vacío", (x+30, y+6), font=self.tiny)

    def draw_inventory_hud(self, surface, player):
        self.panel(surface, (12, 58, 112, 38), 235, "jade" if player.dash_ready else "wood")
        target = self.point((28, 28))
        token = ("rabbit_cooldown", target)
        if token not in self.icons:
            original = pygame.transform.scale(self.assets.image("ui.talisman_rabbit"), target)
            dark = original.copy()
            dark.fill((22, 26, 24, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self.icons[token] = (original, dark)
        original, dark = self.icons[token]
        position = self.point((16, 62))
        surface.blit(dark, position)
        progress = max(0, min(1, 1-player.dash_cooldown/player.dash_cooldown_duration))
        height = round(target[1] * progress)
        if height:
            source = pygame.Rect(0, target[1]-height, target[0], height)
            surface.blit(original, (position[0], position[1]+source.y), source)
        self.icon(surface, "ui.selection_frame", (14, 60), (32, 32))
        self.text(surface, "Conejo " + ROMAN[player.progression.levels["rabbit"]], (48, 61), self.PAPER, self.tiny)
        status = f"{player.dash_cooldown:.1f}s" if player.dash_cooldown > 0 else (
            "SHIFT" if player.dash_ready else "AL ATERRIZAR")
        self.text(surface, status, (48, 76), self.JADE if player.dash_ready else self.PAPER, self.tiny)
        if player.dash_cooldown > 0 and player.air_dash_used and not player.on_ground:
            self.text(surface, "↓", (112, 78), self.PAPER, self.tiny)
        self.draw_slots(surface, player.progression)

    def draw_inventory_panel(self, surface, progression):
        self.panel(surface, (16, 12, 608, 338), 255)
        self.text(surface, "INVENTARIO Y MEJORAS", (320, 32), self.PAPER, self.banner_font, True)
        self.text(surface, "Los faroles guardan tus materiales y mejoras", (320, 55), self.JADE, self.small, True)
        self.draw_slots(surface, progression, (30, 77), detailed=True)
        for index, (recipe, (name, primary, secondary)) in enumerate(RECIPES.items()):
            y = 119 + index*58
            chosen = self.selected == index
            self.panel(surface, (30, y, 580, 54), 255, "jade" if chosen else "wood")
            level = progression.levels[recipe]
            self.text(surface, name + " · " + ROMAN[level], (40, y+5), self.JADE, self.small)
            current = EFFECTS[recipe][level]
            unit = "s de recarga" if recipe == "rabbit" else ("Chi / disparo" if recipe == "channel" else "Chi / impacto")
            effect = f"{current:g} → {EFFECTS[recipe][min(3, level+1)]:g} {unit}"
            self.text(surface, effect, (40, y+22), font=self.tiny)
            if level == 3:
                self.text(surface, "MÁXIMO", (545, y+26), self.JADE, self.small, True)
            else:
                costs = COSTS[level]
                for row, (material, cost) in enumerate(zip((primary, secondary), costs)):
                    available = progression.count(material)
                    self.icon(surface, "material."+material, (270, y+4+row*23), (17, 17))
                    self.text(surface, f"{MATERIALS[material][0]} {available}/{cost}", (290, y+6+row*23),
                              self.PAPER if available >= cost else cfg.COLORS["red"], self.tiny)
                enough = all(progression.count(m) >= q for m, q in zip((primary, secondary), costs))
                self.text(surface, "COMBINAR" if enough else "FALTAN", (552, y+27),
                          self.JADE if enough else self.PAPER, self.small, True)
        self.text(surface, self.inventory_feedback or "↑ / ↓ Seleccionar · Enter o clic: combinar · I / Esc: volver",
                  (320, 304), self.JADE, self.tiny, True)
        self.panel(surface, (204, 316, 232, 26), 255, "jade" if self.selected == 3 else "wood")
        self.text(surface, "VOLVER  [I / Esc]", (320, 329), center=True)

    def draw_message(self, surface, level):
        # Franja alta fuera de la silueta del personaje; no captura controles.
        lines = self.wrap(level.message, 452)
        height = 16+len(lines)*15+14
        self.panel(surface, (142, 76, 488, height), 220, "paper")
        for index, line in enumerate(lines):
            self.text(surface, line, (386, 91+index*15), self.PAPER, center=True)
        self.text(surface, "[Enter] Omitir · [H / F3] Guía · Puedes moverte", (386, 91+len(lines)*15),
                  self.JADE, self.tiny, True)

    def draw_charge_bar(self, surface, player):
        progress = min(1.0, player.sword_charge/player.sword_charge_duration)
        self.panel(surface, (210, 52, 220, 42), 245, "jade")
        self.text(surface, "CARGA DE MURALLA", (320, 60), self.PAPER, self.tiny, True)
        pygame.draw.rect(surface, (35, 40, 37), self.rect((220, 75, 200, 8)))
        if progress:
            pygame.draw.rect(surface, self.JADE, self.rect((220, 75, 200*progress, 8)))
        self.text(surface, "SUELTA J" if progress >= 1 else "MANTÉN J",
                  (320, 89), self.JADE if progress >= 1 else self.PAPER,
                  self.tiny, True)

    def draw_banner(self, surface, level):
        age = level.banner_age
        if not 0 <= age < 2.5:
            return
        alpha = round(255*min(1, age/.35, (2.5-age)/.5))
        banner = pygame.Surface(self.point((344, 38)), pygame.SRCALPHA)
        self.panel(banner, (0, 0, 344, 38), 235, "jade")
        self.text(banner, level.banner_title, (172, 19), self.PAPER, self.banner_font, True)
        banner.set_alpha(alpha)
        surface.blit(banner, self.point((148, 76)))

    def draw_hints(self, surface, level):
        for index, hint in enumerate(level.hints.values()):
            if hint.alpha <= 0:
                continue
            key_width = max(24, self.small.size(hint.key)[0]/self.unit+10)
            label_width = self.small.size(hint.action)[0]/self.unit
            width = min(624, key_width+label_width+20)
            chip = pygame.Surface(self.point((width, 30)), pygame.SRCALPHA)
            self.panel(chip, (0, 0, width, 27), 245)
            self.keycap(chip, hint.key, (5, 3), key_width)
            self.text(chip, hint.action, (key_width+11, 5), self.PAPER)
            pygame.draw.polygon(chip, self.JADE,
                                [self.point(p) for p in ((width/2-3, 27), (width/2+3, 27), (width/2, 30))])
            pulse = .94+.06*math.sin(level.time*3)
            chip.set_alpha(round(255*min(1, hint.alpha)*pulse))
            x, y = level.camera.point(hint.point)
            if -48 < x < cfg.INTERNAL_WIDTH+48:
                top = max(130, min(276, y-32+math.sin(level.time*2.8)*2))-index*31
                surface.blit(chip, self.point((max(8, min(632-width, x-width/2)), top)))

    def overlay(self, surface, player, level, paused, shake_enabled=True):
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((8, 18, 19, 188))
        surface.blit(veil, (0, 0))
        if self.menu == "inventory":
            self.draw_inventory_panel(surface, player.progression)
            return
        if self.menu == "help":
            self.draw_guide(surface, level)
            return
        if self.menu == "victory":
            self.panel(surface, (100, 32, 440, 285), 253, "jade")
            self.text(surface, level.definition.outro_title, (320, 59), self.PAPER, self.title, True)
            for i, line in enumerate(self.wrap(level.definition.outro_text, 416)):
                self.text(surface, line, (320, 85+i*15), center=True)
            if level.definition.id == "forest":
                self.icon(surface, "ui.forest_outro", (192, 104))
            else:
                self.icon(surface, "ui.talisman_rabbit", (264, 129), (32, 32))
                self.icon(surface, "prop.lian_ribbon", (331, 126))
                self.text(surface, "La búsqueda de Lian continúa", (320, 170), self.JADE, self.tiny, True)
        elif self.menu == "defeat":
            self.panel(surface, (130, 73, 380, 209), 253, "loss")
            self.icon(surface, "ui.health_empty", (302, 82), (36, 36))
            self.text(surface, "EL CAMINO TE ESPERA", (320, 130), cfg.COLORS["red"], self.banner_font, True)
            self.text(surface, "El farol guarda tu último paso. Vuelve con vida y Chi.", (320, 151), font=self.tiny, center=True)
        else:
            self.panel(surface, (135, 79, 370, 262), 253)
            self.text(surface, "PAUSA · " + level.definition.title.upper(), (320, 108), self.PAPER, self.banner_font, True)
            self.text(surface, "El camino puede esperar.", (320, 137), self.JADE, center=True)
            self.text(surface, "F1 Debug · F2 Sacudida: "+("SÍ" if shake_enabled else "NO"),
                      (320, 323), font=self.tiny, center=True)
        self.draw_buttons(surface)

    def draw_guide(self, surface, level):
        self.panel(surface, (16, 12, 608, 338), 255, "paper")
        self.icon(surface, "ui.talisman_rabbit", (34, 26), (30, 30))
        self.text(surface, "EL CUADERNO DEL CAMINANTE", (330, 35), self.PAPER, self.banner_font, True)
        self.text(surface, "Practica a tu ritmo. El mundo está en pausa.", (320, 59), self.JADE, center=True)
        cards = [
            ("A / D", "Moverse", "Busca apoyo firme antes de saltar.", "yun.run", "move"),
            ("ESPACIO / W", "Salto variable", "Mantén para subir más; suelta para un salto corto.", "yun.jump", "jump"),
            ("SHIFT", "Impulso del Conejo", "Recarga base de 4 s. Un uso aéreo por aterrizaje. I permite mejorarlo.", "ui.talisman_rabbit", "dash"),
            ("J", "Espada · combo de 3", ("Carretilla: un golpe. Muralla: mantén J y suelta al llenar la barra."
                if getattr(level, "supports_wall_charge", False) else
                "Encadena tres pulsaciones. Recupera Chi; el tercer golpe rompe escudos."), "fx.sword", "bamboo"),
            ("K", "Proyectil de Chi", "Consume Chi. Usa la espada para recuperarlo.", "projectile.chi", "chi"),
            ("J", "Devolver flechas", "Golpea justo al llegar la flecha: la devuelves y ganas Chi.", "projectile.arrow", "reflect"),
            ("R", "Checkpoint / reinicio", "El farol guarda el progreso. R restaura vida y Chi en el checkpoint.", "prop.checkpoint", None),
            ("I", "Inventario y mejoras", "Combina materiales. Los faroles guardan materiales y mejoras. H: guía.", "ui.health_full", None),
        ]
        for index, (key, title, description, sprite, lesson) in enumerate(cards):
            x, y = 29+(index%2)*294, 78+(index//2)*57
            self.panel(surface, (x, y, 287, 54), 255, "wood")
            source = self.assets.image(sprite)
            ratio = min(23/source.get_width(), 27/source.get_height())
            self.icon(surface, sprite, (x+8, y+18), (source.get_width()*ratio, source.get_height()*ratio),
                      index=2 if sprite == "fx.sword" else 0)
            if lesson == "chi":
                self.icon(surface, "ui.chi_frame", (x+6, y+40), (25, 4))
            cap_width = max(22, self.tiny.size(key)[0]/self.unit+9)
            self.icon(surface, "ui.keycap", (x+37, y+5), (cap_width, 17))
            self.text(surface, key, (x+37+cap_width/2, y+13), self.PAPER, self.tiny, True)
            self.text(surface, title, (x+43+cap_width, y+7), self.JADE, self.tiny)
            for row, line in enumerate(self.wrap(description, 239, self.tiny)):
                self.text(surface, line, (x+37, y+26+row*11), font=self.tiny)
            if lesson and lesson in level.tutorial_done:
                self.text(surface, "OK", (x+271, y+8), self.JADE, self.tiny, True)
        self.draw_buttons(surface)
