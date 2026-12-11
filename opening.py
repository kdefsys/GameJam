"""Real-time cinematography for the New Game prologue."""
from dataclasses import dataclass
import math
from random import Random

import pygame

from assets_loader import ui_font
import settings as cfg


PLATE = (1152, 648)
MAX_FILM_WIDTH = 960
INK = (8, 13, 17)
PAPER = (252, 237, 206)
GOLD = (237, 194, 116)


@dataclass(frozen=True)
class Shot:
    file: str
    seconds: float
    camera_from: tuple[float, float, float]
    camera_to: tuple[float, float, float]
    effect: str
    caption: str = ""
    blend: float = 0.0
    shake: float = 0.0
    # Normalized bounds and the sway in source pixels at its strongest.
    motions: tuple = ()


SHOTS = (
    Shot("Escena1.jpeg", 4.45, (.454, .467, 1.06), (.554, .477, 1.16), "petals",
         "Yun y Lian volvían a la aldea.",
         motions=((.0, .0, .23, .30, 10), (.72, .0, .28, .34, -8))),
    Shot("Escena2.jpeg", 2.65, (.478, .478, 1.105), (.519, .474, 1.26), "gust",
         "Los soldados imperiales les cortaron el paso.", shake=9,
         motions=((.70, .46, .22, .50, 11),)),
    Shot("Escena3.jpeg", 2.20, (.505, .554, 1.16), (.503, .563, 1.15), "dust", shake=17),
    Shot("Escena4.jpeg", 3.25, (.54, .504, 1.12), (.548, .491, 1.20), "dust",
         "«¡Lian!»",
         motions=((.105, .665, .346, .335, -15), (.657, .665, .285, .335, 18),
                  (.541, .422, .18, .334, 8))),
    Shot("Escena5.jpeg", 4.10, (.498, .504, 1.035), (.534, .491, 1.13), "incense",
         "«Perdón por quebrantar el código».",
         motions=((.49, .01, .32, .62, 5),)),
    Shot("Escena7.jpeg", 4.35, (.519, .459, 1.14), (.561, .456, 1.26), "jade",
         "«Lian, iré por ti».", blend=.48,
         motions=((.52, .645, .20, .32, 8), (.62, .02, .26, .58, 5))),
    Shot("Sendero.png", 4.55, (.505, .493, 1.04), (.536, .493, 1.11), "forest",
         blend=.62, motions=((.0, .0, .14, .92, 9), (.81, .0, .19, .84, -9),
                             (.116, .51, .173, .22, -14))),
)
OPENING_DURATION = round(sum(shot.seconds for shot in SHOTS), 2)


def ease(low, high, value):
    t = max(0.0, min(1.0, (value - low) / (high - low)))
    return t * t * (3.0 - 2.0 * t)


def camera_crop(shot, time):
    t = ease(0, shot.seconds, time)
    if shot.shake:
        t = .64 * ease(0, .48, time) + .36 * t
    cx, cy, zoom = (a + (b - a) * t for a, b in zip(shot.camera_from, shot.camera_to))
    intensity = shot.shake * math.exp(-time * 9)
    width = min(PLATE[0], round(PLATE[0] / zoom))
    height = round(width * PLATE[1] / PLATE[0])
    x = round(PLATE[0] * cx - width / 2 + math.sin(time * 68) * intensity)
    y = round(PLATE[1] * cy - height / 2 + math.cos(time * 59) * intensity * .56)
    return pygame.Rect(x, y, width, height).clamp(pygame.Rect((0, 0), PLATE))


class MotionPatch:
    """Feathered strips of the original painting keep the moving edges anchored."""

    def __init__(self, paint, bounds):
        self.bounds = pygame.Rect(*(round(value * PLATE[i % 2]) for i, value in enumerate(bounds[:4])))
        self.bounds.clamp_ip(paint.get_rect())
        self.amplitude = bounds[4]
        w, h = self.bounds.size
        self.frame = pygame.Surface((w, h), pygame.SRCALPHA)
        self.source = paint.subsurface(self.bounds)
        self.mask = pygame.Surface((w, h), pygame.SRCALPHA)
        # Widen the feather where a displaced strip might otherwise show a join.
        feather = min(44, w // 5, h // 5)
        self.mask.fill((255, 255, 255, 0))
        for i in range(feather):
            opacity = round(255 * ease(0, feather - 1, i))
            pygame.draw.rect(self.mask, (255, 255, 255, opacity),
                             (i, i, w - i * 2, h - i * 2))

    def draw(self, target, time):
        w, h = self.bounds.size
        self.frame.blit(self.source, (0, 0))
        for y in range(0, h, 8):
            phase = time * 2.65 + y / 91
            shift = round(self.amplitude * math.sin(phase) * (.22 + .78 * y / h))
            self.frame.blit(self.source, (shift, y), (0, y, w, min(8, h - y)))
        self.frame.blit(self.mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        target.blit(self.frame, self.bounds)


def soft_sprite(size, color, opacity):
    surface = pygame.Surface(size, pygame.SRCALPHA)
    w, h = size
    for y in range(h):
        for x in range(w):
            distance = math.hypot((x + .5) * 2 / w - 1, (y + .5) * 2 / h - 1)
            alpha = round(opacity * max(0, 1 - distance * distance) ** 2.7)
            surface.set_at((x, y), (*color, alpha))
    return surface


class Opening:
    def __init__(self, assets):
        self.assets = assets
        folder = cfg.ROOT / "animacion"
        self.plates = tuple(pygame.transform.smoothscale(pygame.image.load(folder / shot.file).convert(), PLATE)
                            for shot in SHOTS)
        self.patches = tuple(tuple(MotionPatch(plate, bounds) for bounds in shot.motions)
                             for plate, shot in zip(self.plates, SHOTS))
        self.work = pygame.Surface(PLATE).convert()
        self.active = False
        self.index = 0
        self.time = 0.0
        self.film_size = None
        self.text_width = None
        rng = Random(437)
        self.motes = [(rng.random(), rng.random(), rng.uniform(.58, 1.55), rng.random())
                      for _ in range(38)]
        self.sprites = {
            "mist": soft_sprite((96, 30), (138, 184, 181), 65),
            "dust": soft_sprite((96, 42), (195, 154, 111), 95),
            "glow": soft_sprite((80, 80), (167, 238, 162), 140),
            "flame": soft_sprite((32, 32), (250, 171, 72), 120),
            "smoke": soft_sprite((36, 36), (222, 211, 190), 55),
        }
        petal = pygame.Surface((12, 8), pygame.SRCALPHA)
        pygame.draw.polygon(petal, (248, 172, 157, 230), ((1, 5), (4, 2), (8, 1), (11, 3), (8, 6), (4, 7)))
        pygame.draw.line(petal, (255, 218, 196, 240), (3, 5), (8, 2), 1)
        self.petals = [pygame.transform.rotate(petal, angle) for angle in range(0, 360, 30)]

    def start(self):
        self.active = True
        self.index = 0
        self.time = 0.0
        self.assets.music("opening", loops=0)

    def stop(self):
        self.active = False

    @staticmethod
    def pause(paused):
        if pygame.mixer.get_init():
            (pygame.mixer.music.pause if paused else pygame.mixer.music.unpause)()

    def advance(self, dt):
        self.time += dt
        while self.time + 1e-9 >= SHOTS[self.index].seconds:
            if self.index == len(SHOTS) - 1:
                return True
            self.time = max(0.0, self.time - SHOTS[self.index].seconds)
            self.index += 1
        if self.index == len(SHOTS) - 1:
            self.assets.music_volume(.82 * (1 - ease(3.62, SHOTS[-1].seconds, self.time)))
        return False

    def setup_film(self, width):
        w = min(width, MAX_FILM_WIDTH)
        size = (w, round(w * 9 / 16))
        if size == self.film_size:
            return
        self.film_size = size
        self.primary = pygame.Surface(size).convert()
        self.outgoing = pygame.Surface(size).convert()
        self.veil = pygame.Surface(size).convert()
        self.veil.fill(INK)
        vignette = pygame.Surface((96, 54), pygame.SRCALPHA)
        for y in range(54):
            for x in range(96):
                radius = math.hypot((x - 47.5) / 47.5, (y - 26.5) / 26.5)
                shade = 114 * ease(.6, 1.41, radius) + 140 * ease(33, 54, y)
                vignette.set_at((x, y), (*INK, round(shade)))
        self.vignette = pygame.transform.smoothscale(vignette, size)
        self.stamps = {}

    def stamp(self, target, key, center, w, h, alpha):
        unit = target.get_width() / 640
        token = (key, max(1, round(w * unit)), max(1, round(h * unit)))
        if token not in self.stamps:
            self.stamps[token] = pygame.transform.smoothscale(self.sprites[key], token[1:])
        image = self.stamps[token]
        image.set_alpha(max(0, min(255, round(alpha))))
        target.blit(image, image.get_rect(center=(round(center[0] * unit), round(center[1] * unit))))

    @staticmethod
    def place(crop, x, y):
        return ((x * PLATE[0] - crop.left) * 640 / crop.width,
                (y * PLATE[1] - crop.top) * 360 / crop.height)

    def draw_effect(self, target, shot, crop, time):
        effect = shot.effect
        unit = target.get_width() / 640
        if effect in ("petals", "gust", "forest"):
            wind = {"petals": 27, "gust": 142, "forest": 39}[effect]
            for u, v, depth, seed in self.motes:
                x = ((u * 716 - wind * time * depth + 18 * math.sin(time * 1.7 + seed * 13)) % 716) - 38
                y = ((v * 416 + (35 if effect == "gust" else 19) * depth * time) % 416) - 28
                if effect == "forest":
                    glow = .32 + .68 * math.sin(time * 1.4 + seed * 17) ** 2
                    diameter = 4 + round(depth * 4)
                    self.stamp(target, "glow", (x, y), diameter, diameter, glow * 200)
                else:
                    image = self.petals[int(seed * 36 + time * 4 * depth) % len(self.petals)]
                    width = max(2, round(image.get_width() * unit * .57 * depth))
                    height = max(1, round(image.get_height() * unit * .57 * depth))
                    image = pygame.transform.scale(image, (width, height))
                    image.set_alpha(round(117 + 91 * seed))
                    target.blit(image, (round(x * unit), round(y * unit)))
            if effect == "forest":
                for i in range(5):
                    x = ((time * (15 + 2 * i) + i * 168) % 855) - 100
                    self.stamp(target, "mist", (x, 177 + i * 31), 332, 56, 166)
        elif effect == "dust":
            for i in range(7):
                dx = (i - 3) * (54 + 18 * time)
                rise = (i % 3) * 14 + 23 * time
                self.stamp(target, "dust", (310 + dx, 279 - rise), 128 + i * 12, 36 + i * 3,
                           (165 - abs(i - 3) * 14) * (1 - .45 * ease(0, 2.2, time)))
        else:
            if effect == "jade":
                cx, cy = self.place(crop, .588, .491)
                pulse = .5 + .5 * math.sin(time * 3.4 - 1)
                self.stamp(target, "glow", (cx, cy), 142, 127, 155 + pulse * 95)
                for u, v, depth, seed in self.motes[:22]:
                    phase = (time * .61 + v) % 1
                    angle = u * math.tau + phase * 2
                    radius = 16 + phase * 61 * depth
                    x, y = cx + math.cos(angle) * radius, cy + math.sin(angle) * radius * .69 - phase * 36
                    intensity = math.sin(phase * math.pi)
                    self.stamp(target, "glow", (x, y), 6 + int(seed * 10), 6 + int(seed * 10), intensity * 245)
                incense_origin, candles = (.738, .575), ((.822, .563),)
            else:
                incense_origin, candles = (.627, .569), ((.551, .558), (.714, .549))
            for i in range(13):
                p = (time * .40 + i / 13) % 1
                cx, cy = self.place(crop, *incense_origin)
                x = cx + p * (18 + 27 * math.sin(time * 1.1 + p * 7))
                self.stamp(target, "smoke", (x, cy - p * 135),
                           10 + i * 3, 14 + i * 4, 136 * math.sin(math.pi * p))
            for x, y in candles:
                strength = 128 + 61 * math.sin(time * 8 + x * 12)
                self.stamp(target, "flame", self.place(crop, x, y), 76, 76, strength)

    def paint(self, target, index, time):
        shot = SHOTS[index]
        source = self.plates[index]
        if self.patches[index]:
            self.work.blit(source, (0, 0))
            for patch in self.patches[index]:
                patch.draw(self.work, time)
            source = self.work
        crop = camera_crop(shot, time)
        pygame.transform.smoothscale(source.subsurface(crop), self.film_size, target)
        self.draw_effect(target, shot, crop, time)

    def prepare_text(self, width):
        if self.text_width == width:
            return
        self.text_width = width
        unit = width / 640
        regular = ui_font(max(14, round(unit * 18)), root=self.assets.root)
        small = ui_font(max(10, round(unit * 10)), root=self.assets.root)
        self.captions = {shot.caption: (regular.render(shot.caption, True, PAPER),
                                        regular.render(shot.caption, True, INK))
                         for shot in SHOTS if shot.caption}
        self.controls = (
            small.render("Esc  ·  Pausa     Espacio  ·  Omitir", True, PAPER),
            small.render("Esc  ·  Continuar     Espacio  ·  Omitir", True, PAPER),
        )
        title = ui_font(round(unit * 66), title=True, root=self.assets.root)
        sub = ui_font(round(unit * 17), title=True, root=self.assets.root)
        self.title = (title.render("YUN", True, PAPER), sub.render("LOS CUATRO TALISMANES", True, GOLD))
        self.pause_label = regular.render("En pausa", True, PAPER)

    def draw(self, area, paused):
        width, height = area.get_size()
        self.setup_film(width)
        self.prepare_text(width)
        shot = SHOTS[self.index]
        time = self.time
        self.paint(self.primary, self.index, time)
        if shot.blend and time < shot.blend:
            self.paint(self.outgoing, self.index - 1, SHOTS[self.index - 1].seconds)
            self.outgoing.set_alpha(round(255 * (1 - ease(0, shot.blend, time))))
            self.primary.blit(self.outgoing, (0, 0))
        self.primary.blit(self.vignette, (0, 0))
        shade = 0.0
        if self.index == 0:
            shade = 1 - ease(0, .64, time)
        elif self.index == 3:
            shade = ease(2.73, shot.seconds, time)
        elif self.index == 4:
            shade = 1 - ease(0, .54, time)
        elif self.index == len(SHOTS) - 1:
            shade = ease(3.91, shot.seconds, time)
        if shade:
            self.veil.set_alpha(round(255 * shade))
            self.primary.blit(self.veil, (0, 0))
        if area.get_size() == self.film_size:
            area.blit(self.primary, (0, 0))
        else:
            pygame.transform.smoothscale(self.primary, area.get_size(), area)

        unit = width / 640
        bar = max(9, round(height * .043))
        pygame.draw.rect(area, INK, (0, 0, width, bar))
        pygame.draw.rect(area, INK, (0, height - bar, width, bar))
        if shot.caption:
            label, shadow = self.captions[shot.caption]
            opacity = round(255 * ease(.23, .62, time) * (1 - ease(shot.seconds - .42, shot.seconds, time)))
            label.set_alpha(opacity)
            shadow.set_alpha(opacity)
            feet = round(height * .889)
            area.blit(shadow, shadow.get_rect(midbottom=(width // 2 + 1, feet + 2)))
            area.blit(label, label.get_rect(midbottom=(width // 2, feet)))
        if self.index == len(SHOTS) - 1:
            opacity = round(255 * ease(.62, 1.7, time) * (1 - shade))
            x = round(width * .715)
            title, subtitle = self.title
            title.set_alpha(opacity)
            subtitle.set_alpha(opacity)
            area.blit(title, title.get_rect(center=(x, round(height * .407))))
            area.blit(subtitle, subtitle.get_rect(center=(x, round(height * .546))))
        if paused:
            self.veil.set_alpha(140)
            if area.get_size() == self.film_size:
                area.blit(self.veil, (0, 0))
            else:
                area.blit(pygame.transform.scale(self.veil, area.get_size()), (0, 0))
            area.blit(self.pause_label, self.pause_label.get_rect(center=area.get_rect().center))
        hint = self.controls[paused]
        area.blit(hint, hint.get_rect(midright=(width - round(16 * unit), height - bar // 2)))
