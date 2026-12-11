"""Interfaz nativa sobre el mundo escalado; medidas de diseño de 640×360."""
import math
import pygame
import settings as cfg
from assets_loader import ui_font
from forest_balance import INTRO
from level_data import LEVELS
from progression_balance import (
    MATERIALS, RECIPES, COSTS, EFFECTS, ROMAN,
    PILL_NAME, PILL_INGREDIENTS, PILL_COSTS, PILL_LIMIT, PILL_HEAL,
)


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
    MAIN_ACTIONS = (("NUEVA PARTIDA", "start"), ("SELECCIONAR NIVEL", "select_level"),
                    ("SALIR", "quit"))

    def __init__(self, assets):
        self.assets = assets
        self.menu_background = assets.image("ui.main_menu_background")
        self.menu_logo = None
        if assets.is_real("ui.yun_logo"):
            logo = assets.image("ui.yun_logo")
            logo_size = logo.get_rect().fit(pygame.Rect(0, 0, 420, 285)).size
            self.menu_logo = pygame.transform.smoothscale(logo, logo_size)
        self.menu_button_font = pygame.font.SysFont("georgia", 26, bold=True)
        self.menu_hint_font = pygame.font.SysFont("arial", 14)
        self.size = None
        self.buttons, self.actions = [], []
        self.menu, self.selected = None, 0
        self.level_choice = next(iter(LEVELS))
        self.frames, self.icons, self.notice_cards = {}, {}, {}
        self.inventory_feedback = ""
        self.message_key = None
        self.message_started = 0.0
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
        self.notice_cards.clear()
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
        surface.blit(self.menu_background, (0, 0))

        def menu_text(text, point, font, color):
            image = font.render(text, True, color)
            shadow = font.render(text, True, (10, 10, 17))
            rect = image.get_rect(center=point)
            surface.blit(shadow, rect.move(1, 2))
            surface.blit(image, rect)

        if self.menu_logo is not None:
            surface.blit(self.menu_logo, self.menu_logo.get_rect(center=(1003, 174)))
        else:
            menu_text("YUN", (1003, 174), self.menu_button_font, (250, 208, 150))
            menu_text("LOS CUATRO TALISMANES", (1003, 213), self.menu_button_font, (240, 218, 189))
        pygame.draw.line(surface, (232, 190, 133), (843, 324), (1163, 324), 2)

        for index, (label, _) in enumerate(self.MAIN_ACTIONS):
            box = pygame.Rect(*(v * 2 for v in self.start_box("main", index)))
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

        menu_text("FLECHAS - ENTER PARA SELECCIONAR",
                  (1003, 630), self.menu_hint_font, (218, 201, 174))

        petals = pygame.Surface(design_size, pygame.SRCALPHA)
        for i in range(8):
            x = round((i * 167 + math.sin(age * .6 + i) * 16) % design_size[0])
            y = round((i * 89 + age * (10 + i % 3)) % design_size[1])
            if (x < 360 or x > 760) and not (820 <= x <= 1180 and 350 <= y <= 610):
                pygame.draw.ellipse(petals, (238, 143, 159, 180), (x, y, 8, 4))
        surface.blit(petals, (0, 0))

        pygame.transform.smoothscale(surface, target.get_size(), target)

    @staticmethod
    def start_box(mode, index):
        if mode == "main":
            return pygame.Rect(420, 183 + index * 42, 163, 32)
        if index < len(LEVELS):
            height = min(54, 172 // len(LEVELS))
            return pygame.Rect(260, 92 + index * height, 348, height - 5)
        return pygame.Rect(260 + (index - len(LEVELS)) * 177, 266, 171, 30)

    def set_start_menu(self, selector, focus):
        self.menu = "levels" if selector else "main"
        self.actions = ([(level.title, f"choose.{level.id}") for level in LEVELS.values()]
                        + [("COMENZAR", "start_level"), ("VOLVER", "main_menu")]
                        if selector else self.MAIN_ACTIONS)
        self.selected = focus
        self.layout_buttons()

    def draw_level_selector(self, surface):
        if "level_menu" not in self.frames:
            self.frames["level_menu"] = pygame.transform.smoothscale(self.menu_background, self.size)
        surface.blit(self.frames["level_menu"], (0, 0))
        self.panel(surface, (246, 41, 376, 286), 249)
        self.text(surface, "Seleccionar nivel", (434, 67), self.PAPER, self.title, True)
        for index, ((_, action), (label, _)) in enumerate(zip(self.buttons, self.actions)):
            bounds = self.start_box("levels", index)
            level = LEVELS.get(action.removeprefix("choose."))
            chosen = level is not None and level.id == self.level_choice
            self.panel(surface, bounds, 255, "jade" if chosen else "wood")
            if index == self.selected:
                pygame.draw.rect(surface, self.PAPER, self.rect(bounds), self.px(1), self.px(3))
            if level:
                self.text(surface, f"{level.number}. {label}", (bounds.x + 12, bounds.y + 6),
                          self.JADE if chosen else self.PAPER, self.normal)
                self.text(surface, level.description, (bounds.x + 12, bounds.y + 27), font=self.small)
                if chosen:
                    self.text(surface, "ELEGIDO", (bounds.right - 56, bounds.y + 10), self.JADE, self.tiny)
            else:
                self.text(surface, label, bounds.center, self.PAPER, center=True)
        self.text(surface, "↑ ↓  Navegar   ·   Enter  Confirmar   ·   Esc  Volver",
                  (434, 311), self.PAPER, self.tiny, True)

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

    def set_menu(self, player, level, paused, help_open=False, fullscreen=False, inventory_open=False,
                 *, shake_enabled=True):
        if inventory_open:
            mode = "inventory"
            actions = [("COMBINAR", "craft." + recipe) for recipe in RECIPES]
            actions.extend((("PREPARAR", "craft.pill"), ("VOLVER  [I / Esc]", "back")))
        elif help_open:
            mode, actions = "help", [("VOLVER  [Esc / H]", "back")]
        elif level.finished and not level.outro_skipped:
            mode = "victory"
            next_labels = {"market": "SEGUIR AL MERCADO  [Enter]",
                           "fortress": "SEGUIR A LA FORTALEZA  [Enter]"}
            label = next_labels.get(level.definition.next_level, "VOLVER AL MENÚ  [Enter]")
            actions = [(label, "skip_outro"), ("CÓMO JUGAR", "help"),
                       ("REINICIAR  [R]", "restart")]
            if level.definition.next_level:
                actions.append(("VOLVER AL MENÚ", "title_screen"))
        elif player.health <= 0:
            mode = "defeat"
            actions = [("REINTENTAR CHECKPOINT  [R]", "restart"), ("CÓMO JUGAR", "help"),
                       ("VOLVER AL MENÚ", "title_screen")]
        elif paused:
            mode = "pause"
            actions = [("CONTINUAR  [Esc]", "resume"), ("CÓMO JUGAR  [H]", "help"),
                       ("INVENTARIO Y MEJORAS  [I]", "inventory"),
                       ("REINICIAR  [R]", "restart"),
                       (("MODO VENTANA" if fullscreen else "PANTALLA COMPLETA")+"  [F11]", "fullscreen"),
                       (f"SACUDIDA DE CÁMARA: {'SÍ' if shake_enabled else 'NO'}", "toggle_shake"),
                       ("VOLVER AL MENÚ", "title_screen")]
        else:
            mode, actions = None, []
        if mode != self.menu:
            self.selected = 0
        self.menu, self.actions = mode, actions
        self.layout_buttons()

    def layout_buttons(self):
        if self.menu in ("main", "levels"):
            boxes = [self.start_box(self.menu, index) for index in range(len(self.actions))]
        elif self.menu == "inventory":
            boxes = [self.inventory_row(i) for i in range(len(RECIPES) + 1)] + [(204, 316, 232, 26)]
        elif self.menu == "help":
            boxes = [(204, 316, 232, 26)]
        else:
            start = 184 if self.menu == "victory" else (150 if self.menu == "pause" else 164)
            spacing = 27 if self.menu == "pause" else 29
            boxes = [(193, start+index*spacing, 254, 25) for index in range(len(self.actions))]
        self.buttons = [(self.rect(box), action) for box, (_, action) in zip(boxes, self.actions)]

    @staticmethod
    def inventory_row(index):
        return (30, 114 + index * 46, 580, 43)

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

    def draw(self, surface, player, level, paused=False, *, help_open=False, fullscreen=False,
             inventory_open=False, shake_enabled=True):
        self.configure(surface.get_size())
        self.set_menu(player, level, paused, help_open, fullscreen, inventory_open,
                      shake_enabled=shake_enabled)
        for i in range(player.max_health):
            self.icon(surface, "ui.health_full" if i < player.health else "ui.health_empty", (12+i*15, 12))
        self.meter(surface, "chi", (12, 30), player.chi/cfg.CHI_MAX)
        self.number(surface, f"{int(player.chi):03}", (64, 35), center=True)
        self.draw_inventory_hud(surface, player)
        if player.empty_chi_time > 0 or player.chi < player.progression.chi_cost:
            self.text(surface, "SIN CHI · USA ESPADA", (12, 43), cfg.COLORS["red"], self.tiny)
        self.panel(surface, (403, 10, 227, 43), 220)
        self.text(surface, level.definition.title, (414, 16), self.PAPER, self.normal)
        if level.definition.id == "fortress":
            if level.lian_rescued:
                objective = "SAL DE LA FORTALEZA CON LIAN"
            elif level.key_collected:
                objective = "ABRE LA REJA DE LIAN"
            elif level.key_available:
                objective = "RECOGE LA LLAVE IMPERIAL"
            elif level.puzzle_gate_open:
                objective = "DERROTA AL TIGRE ESPIRITUAL"
            else:
                sequence = " → ".join(level.balance.SEAL_NAMES[name] for name in level.balance.SEAL_SEQUENCE)
                objective = f"{level.seal_index}/{len(level.balance.SEAL_SEQUENCE)} · {sequence}"
            self.text(surface, objective, (414, 36), self.JADE, self.tiny)
        elif level.definition.id == "market":
            if level.lian_clue_seen:
                objective = "RUMBO A LA FORTALEZA"
            elif not level.guards_remaining:
                objective = "BUSCA LA CINTA ROJA"
            elif player.rect.centerx >= level.balance.STAGES[-2][0]:
                objective = f"ESCOLTA RESTANTE · {level.guards_remaining}"
            else:
                objective = "SIGUE AL TRANSPORTE"
            self.text(surface, objective, (414, 36), self.JADE, self.tiny)
        else:
            self.number(surface, f"{level.kills}/{len(level.enemies)}", (586, 19))
            self.text(surface, "SOLDADOS DERROTADOS", (414, 36), font=self.tiny)
        show_message = level.message_time > 0 and not level.finished
        if not show_message:
            self.message_key = None
        if not self.menu and not level.finished:
            if player.sword_charging:
                self.draw_charge_bar(surface, player)
            elif show_message:
                self.draw_message(surface, level)
            elif level.tutorial_feedback_time > 0:
                alpha = round(255 * min(1, level.tutorial_feedback_time / .24))
                self.draw_notice(surface, level.tutorial_feedback, (320, 64), alpha)
            else:
                self.draw_banner(surface, level)
        guardian = level.guardian
        if (guardian is not None and guardian.alive and guardian.alerted
                and (level.definition.id == "fortress" or level.camera.view.colliderect(guardian.rect))):
            self.panel(surface, (150, 314, 340, 36))
            phases = getattr(guardian, "phase_count", 2)
            self.text(surface, f"{level.definition.boss_title} · {guardian.phase}/{phases}", (320, 325), self.PAPER, self.small, True)
            self.meter(surface, "boss_bar", (158, 336), guardian.health/guardian.max_health)
        if not self.menu and not level.finished and not player.sword_charging:
            self.draw_hints(surface, level)
        if level.finished and level.outro_skipped and not self.menu:
            self.draw_notice(surface, level.definition.exit_message, (320, 64),
                             controls="R · Volver al farol     Esc · Menú")
        if self.menu:
            self.overlay(surface, player, level)

    def draw_slots(self, surface, progression, origin=(12, 98), detailed=False):
        for index, slot in enumerate(progression.slots):
            if slot is None and not detailed:
                continue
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
        rabbit_level = player.progression.levels["rabbit"]
        rabbit_name = f"Conejo {ROMAN[rabbit_level]}" if rabbit_level else "Conejo"
        self.text(surface, rabbit_name, (48, 61), self.PAPER, self.tiny)
        status = f"{player.dash_cooldown:.1f}s" if player.dash_cooldown > 0 else (
            "SHIFT" if player.dash_ready else "AL ATERRIZAR")
        self.text(surface, status, (48, 76), self.JADE if player.dash_ready else self.PAPER, self.tiny)
        if player.dash_cooldown > 0 and player.air_dash_used and not player.on_ground:
            self.text(surface, "↓", (112, 78), self.PAPER, self.tiny)
        self.draw_slots(surface, player.progression)
        if player.progression.pill_count:
            self.panel(surface, (126, 98, 61, 26), 245)
            self.icon(surface, "ui.jade_pill", (128, 100), (20, 20))
            self.text(surface, f"{player.progression.pill_count} · L", (149, 106), self.PAPER, self.tiny)

    def draw_recipe_cost(self, surface, progression, y, materials, costs):
        enough = True
        for row, (material, cost) in enumerate(zip(materials, costs)):
            available = progression.count(material)
            enough &= available >= cost
            self.icon(surface, "material." + material, (270, y + 4 + row * 18), (16, 16))
            self.text(surface, f"{MATERIALS[material][0]} {available}/{cost}", (291, y + 5 + row * 18),
                      self.PAPER if available >= cost else cfg.COLORS["red"], self.tiny)
        return enough

    def draw_inventory_panel(self, surface, progression):
        self.panel(surface, (16, 12, 608, 338), 255)
        self.text(surface, "INVENTARIO Y MEJORAS", (320, 32), self.PAPER, self.banner_font, True)
        self.text(surface, "Los faroles guardan tus materiales, mejoras y píldoras", (320, 55), self.JADE, self.small, True)
        self.draw_slots(surface, progression, (30, 77), detailed=True)
        for index, (recipe, (name, primary, secondary)) in enumerate(RECIPES.items()):
            box = self.inventory_row(index)
            y = box[1]
            chosen = self.selected == index
            self.panel(surface, box, 255, "jade" if chosen else "wood")
            level = progression.levels[recipe]
            self.text(surface, name + " · " + ROMAN[level], (40, y+5), self.JADE, self.small)
            current = EFFECTS[recipe][level]
            unit = "s de recarga" if recipe == "rabbit" else ("Chi / disparo" if recipe == "channel" else "Chi / impacto")
            effect = f"{current:g} → {EFFECTS[recipe][min(3, level+1)]:g} {unit}"
            self.text(surface, effect, (40, y+22), font=self.tiny)
            if level == 3:
                self.text(surface, "MÁXIMO", (552, y+21), self.JADE, self.small, True)
            else:
                enough = self.draw_recipe_cost(surface, progression, y, (primary, secondary), COSTS[level])
                self.text(surface, "COMBINAR" if enough else "FALTAN", (552, y+21),
                          self.JADE if enough else self.PAPER, self.small, True)
        pill_index = len(RECIPES)
        box = self.inventory_row(pill_index)
        y = box[1]
        self.panel(surface, box, 255, "jade" if self.selected == pill_index else "wood")
        self.icon(surface, "ui.jade_pill", (38, y + 9), (23, 23))
        self.text(surface, PILL_NAME, (66, y + 5), self.JADE, self.small)
        self.text(surface, f"+{PILL_HEAL} vida · L · {progression.pill_count}/{PILL_LIMIT}",
                  (66, y + 22), font=self.tiny)
        enough = self.draw_recipe_cost(surface, progression, y, PILL_INGREDIENTS, PILL_COSTS)
        status = "LLENA" if progression.pill_count >= PILL_LIMIT else ("PREPARAR" if enough else "FALTAN")
        self.text(surface, status, (552, y + 21), self.JADE if enough else self.PAPER, self.small, True)
        self.text(surface, self.inventory_feedback or "↑ / ↓ Seleccionar · Enter o clic: combinar · I / Esc: volver",
                  (320, 304), self.JADE, self.tiny, True)
        self.panel(surface, (204, 316, 232, 26), 255, "jade" if self.selected == pill_index + 1 else "wood")
        self.text(surface, "VOLVER  [I / Esc]", (320, 329), center=True)

    def draw_message(self, surface, level):
        controls = ""
        if getattr(level, "cinematic", False):
            controls = "Espacio · Omitir"
        elif level.message == level.balance.INTRO:
            controls = "Enter · Cerrar     H · Guía"

        source = (level, level.message, controls)
        if source != self.message_key or level.time < self.message_started:
            self.message_key = source
            self.message_started = level.time

        opacity = min(1.0, (level.time - self.message_started) / .16,
                      level.message_time / .24)
        self.draw_notice(surface, level.message, (320, 64), round(255 * opacity),
                         controls=controls)

    def draw_notice(self, surface, message, position, alpha=255, *, controls="", key=""):
        token = (message, controls, key)
        if token not in self.notice_cards:
            if len(self.notice_cards) >= 64:
                self.notice_cards.clear()
            self.notice_cards[token] = self.make_notice_card(message, controls, key)
        image = self.notice_cards[token]
        bounds = image.get_rect(midtop=self.point(position))
        bounds.clamp_ip(surface.get_rect().inflate(-self.px(16), 0))
        image.set_alpha(alpha)
        surface.blit(image, bounds)

    def make_notice_card(self, message, controls, key):
        font = self.tiny
        prefix = font.render(key + "  ·  ", True, self.JADE) if key else None
        prefix_width = prefix.get_width() if prefix else 0
        lines = self.wrap(message, 282 - prefix_width / self.unit, font)
        rows = [font.render(line, True, self.PAPER) for line in lines]
        if controls:
            rows.append(font.render(controls, True, (156, 189, 172)))
        padding_x, padding_y = self.point((12, 5))
        line_height = font.get_linesize()
        width = prefix_width + max(row.get_width() for row in rows) + padding_x * 2
        height = line_height * len(rows) + padding_y * 2
        image = pygame.Surface((width, height), pygame.SRCALPHA)
        radius = self.px(4)
        pygame.draw.rect(image, (15, 22, 24, 226), image.get_rect(), border_radius=radius)
        pygame.draw.rect(image, (125, 107, 76, 205), image.get_rect(),
                         width=self.px(.5), border_radius=radius)
        if prefix:
            image.blit(prefix, prefix.get_rect(midleft=(padding_x, padding_y + line_height // 2)))
        for index, row in enumerate(rows):
            y = padding_y + index * line_height + line_height // 2
            bounds = (row.get_rect(midleft=(padding_x + prefix_width, y)) if prefix
                      else row.get_rect(center=(width // 2, y)))
            image.blit(row, bounds)
        return image

    def draw_charge_bar(self, surface, player):
        progress = min(1.0, player.sword_charge/player.sword_charge_duration)
        action = "Suelta para romper la muralla" if progress >= 1 else "Mantén para cargar la espada"
        self.draw_notice(surface, action, (320, 64), key="J")
        pygame.draw.rect(surface, (22, 31, 31), self.rect((260, 89, 120, 4)))
        if progress:
            pygame.draw.rect(surface, self.JADE, self.rect((260, 89, 120 * progress, 4)))

    def draw_banner(self, surface, level):
        age = level.banner_age
        if not 0 <= age < 2.5:
            return
        alpha = round(255*min(1, age/.35, (2.5-age)/.5))
        self.draw_notice(surface, level.banner_title, (320, 64), alpha)

    def draw_hints(self, surface, level):
        for index, hint in enumerate(level.hints.values()):
            if hint.alpha <= 0:
                continue
            x, y = level.camera.point(hint.point)
            if -48 < x < cfg.INTERNAL_WIDTH+48:
                top = max(130, min(276, y - 30)) - index * 36
                self.draw_notice(surface, hint.action, (x, top),
                                 round(255 * min(1, hint.alpha)), key=hint.key)

    def overlay(self, surface, player, level):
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
            elif level.definition.next_level:
                self.icon(surface, "ui.talisman_rabbit", (264, 129), (32, 32))
                self.icon(surface, "prop.lian_ribbon", (331, 126))
                self.text(surface, "La búsqueda de Lian continúa", (320, 170), self.JADE, self.tiny, True)
            else:
                self.icon(surface, "fortress.lian", (301, 111), (38, 50), index=4)
        elif self.menu == "defeat":
            self.panel(surface, (130, 73, 380, 209), 253, "loss")
            self.icon(surface, "ui.health_empty", (302, 82), (36, 36))
            self.text(surface, "EL CAMINO TE ESPERA", (320, 130), cfg.COLORS["red"], self.banner_font, True)
            self.text(surface, "El farol guarda tu último paso. Vuelve con vida y Chi.", (320, 151), font=self.tiny, center=True)
        else:
            self.panel(surface, (135, 79, 370, 262), 253)
            self.text(surface, "PAUSA · " + level.definition.title.upper(), (320, 108), self.PAPER, self.banner_font, True)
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
            ("I / L", "Inventario y píldoras", "Prepara píldoras con I. Usa L para tomar una y recuperar vida.", "ui.jade_pill", None),
        ]
        if level.definition.id == "fortress":
            cards[5] = ("J", "Devolver flechas y ondas",
                        "Golpea al llegar el proyectil. Esquiva la garra y el aliento.",
                        "projectile.wave", "reflect")
            self.text(surface, "E junto a sellos, llave y reja · Conejo → Dragón → Tigre",
                      (320, 308), self.JADE, self.tiny, True)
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
