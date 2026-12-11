"""PNG opcionales, catálogo cerrado y sustitutos pixel-art sin archivos generados."""
from dataclasses import dataclass
import logging
import math
import random
from array import array

import pygame
import settings as cfg

from settings import (ASSETS_DIR, TIGER_ATLAS, TIGER_ANIMATIONS, TIGER_FRAME, TIGER_ANCHOR, TIGER_BODY,
                      TIGER_HURTBOX, TIGER_CORE, FOREST_PANORAMA_SIZE)

log = logging.getLogger(__name__)


def ui_font(size, *, title=False, root=ASSETS_DIR):
    """Fuente nativa a cada resolución, con assets opcionales y fallback portable."""
    from pathlib import Path
    directory = Path(root) / "fonts"
    preferred = directory / ("title.ttf" if title else "body.ttf")
    bundled = sorted(directory.glob("*.ttf")) + sorted(directory.glob("*.otf"))
    path = str(preferred) if preferred.is_file() else (str(bundled[0]) if bundled else None)
    if path is None:
        families = cfg.UI_TITLE_FONT_FAMILIES if title else cfg.UI_FONT_FAMILIES
        path = pygame.font.match_font(",".join(families))
    return pygame.font.Font(path, size)


@dataclass(frozen=True)
class AssetSpec:
    path: str
    frame: tuple[int, int]
    grid: tuple[int, int] = (1, 1)
    # (nombre, fila, cantidad de frames)
    animations: tuple = (("default", 0, 1),)
    anchor: tuple[int, int] = (0, 0)
    body: tuple[int, int, int, int] | None = None
    hurtbox: tuple[int, int, int, int] | None = None
    core: tuple[int, int, int, int] | None = None

    @property
    def sheet_size(self):
        return self.frame[0] * self.grid[0], self.frame[1] * self.grid[1]

    def local_rect(self, kind="body", facing=1):
        """Cajas en coordenadas del lienzo; mismo reflejo que el PNG."""
        value = getattr(self, kind)
        if value is None:
            return None
        box = pygame.Rect(value)
        if facing < 0:
            box.x = self.frame[0] - box.x - box.width
        return box

    def world_rect(self, feet, kind="body", facing=1):
        box = self.local_rect(kind, facing)
        if box is None:
            return None
        ax = self.anchor[0] if facing > 0 else self.frame[0] - self.anchor[0]
        return box.move(round(feet[0]) - ax, round(feet[1]) - self.anchor[1])


CATALOG: dict[str, AssetSpec] = {}


def _register(key, path, size, count=1, *, rows=1, animations=None, anchor=(0, 0),
              body=None, hurtbox=None, core=None):
    CATALOG[key] = AssetSpec(path, size, (count, rows),
                             animations or (("default", 0, count),), anchor, body,
                             hurtbox, core)


for _state, _count in (("idle", 6), ("run", 8), ("jump", 4), ("dash", 4),
                       ("attack_sword", 18), ("cast_chi", 4), ("talisman", 6),
                       ("hurt", 2), ("death", 6)):
    _register(f"yun.{_state}", f"sprites/player/yun/{_state}.png", (64, 64), _count,
              anchor=(32, 56), body=(22, 22, 20, 34))

_enemy_anims = (("idle", 0, 6), ("run", 1, 8), ("attack", 2, 8),
                ("hurt", 3, 2), ("death", 4, 6))
for _name, _body in (("lancer", (22, 22, 20, 34)), ("archer", (23, 22, 18, 34)),
                     ("shield_guard", (20, 18, 24, 38))):
    _register(f"enemy.{_name}", f"sprites/enemies/{_name}.png", (64, 64), 8,
              rows=5, animations=_enemy_anims, anchor=(32, 56), body=_body)

_register("enemy.dragon_knight", "sprites/enemies/dragon_knight.png", (64, 64), 8,
          rows=5, animations=_enemy_anims, anchor=(32, 56), body=(20, 18, 24, 38))

_master_anims = (("idle", 0, 6), ("move", 1, 8), ("attack", 2, 12),
                 ("hurt", 3, 2), ("channel", 4, 8))
for _name, _body in (("mei", (28, 32, 24, 40)), ("shen", (29, 32, 22, 40)),
                     ("bao", (24, 24, 32, 48))):
    _register(f"boss.{_name}", f"sprites/bosses/{_name}.png", (80, 80), 12,
              rows=5, animations=_master_anims, anchor=(40, 72), body=_body)
_register("boss.tiger", TIGER_ATLAS, TIGER_FRAME, 12, rows=8, animations=TIGER_ANIMATIONS,
          anchor=TIGER_ANCHOR, body=TIGER_BODY, hurtbox=TIGER_HURTBOX, core=TIGER_CORE)

for _key, _path, _size, _count, _anchor, _body in (
    ("prop.bamboo", "props/bamboo", (32, 96), 4, (16, 96), (10, 8, 12, 88)),
    ("prop.cart", "props/cart", (64, 48), 2, (32, 48), (4, 18, 56, 28)),
    ("prop.wall", "props/cracked_wall", (64, 128), 3, (32, 128), (0, 0, 64, 128)),
    ("prop.checkpoint", "props/checkpoint", (48, 64), 6, (24, 64), None),
    ("prop.talismans", "props/talisman_pickups", (24, 24), 4, (12, 12), None),
    ("trap.spikes", "traps/spikes", (32, 32), 4, (16, 32), None),
    ("trap.launcher", "traps/arrow_launcher", (32, 32), 4, (16, 16), (0, 0, 32, 32)),
    ("trap.platform", "traps/crumbling_platform", (64, 16), 4, (32, 0), (0, 0, 64, 12)),
    ("projectile.chi", "projectiles/chi_bolt", (16, 16), 4, (8, 8), (3, 5, 10, 6)),
    ("projectile.arrow", "projectiles/arrow", (16, 8), 1, (8, 4), (2, 2, 12, 4)),
    ("projectile.wave", "projectiles/ground_wave", (32, 32), 4, (16, 32), (0, 8, 32, 24)),
    ("fx.sword", "effects/sword_slash", (64, 64), 6, (0, 44), None),
    ("fx.rabbit", "effects/rabbit_trail", (96, 64), 6, (88, 32), None),
    ("fx.ox", "effects/ox_impact", (96, 64), 6, (48, 56), None),
    ("fx.rooster", "effects/rooster_aura", (64, 96), 6, (32, 88), None),
    ("fx.dragon", "effects/dragon_flame", (96, 48), 6, (0, 36), (8, 10, 80, 28)),
    ("fx.hit", "effects/hit_spark", (24, 24), 4, (12, 12), None),
):
    _register(_key, f"sprites/{_path}.png", _size, _count, anchor=_anchor, body=_body)

for _zone in ("forest", "market", "temple", "fortress"):
    _register(f"tiles.{_zone}", f"sprites/tiles/{_zone}_tiles.png", (16, 16), 16,
              rows=16, animations=(("default", 0, 256),))
    for _layer in ("sky", "far", "mid", "foreground"):
        if _zone == "market" and _layer == "foreground":
            continue  # Capa opcional omitida; no declarar una ruta inexistente.
        _register(f"bg.{_zone}.{_layer}", f"backgrounds/{_zone}/{_layer}.png",
                  (640 if _layer == "sky" else 1280, 360))
for _zone, _particle, _size in (("forest", "leaf", (8, 8)),
                                ("temple", "petal", (8, 8)),
                                ("fortress", "ember", (4, 4))):
    _register(f"bg.{_zone}.particle", f"backgrounds/{_zone}/{_particle}.png", _size)
_register("bg.forest.panorama", "backgrounds/forest/panorama.png", FOREST_PANORAMA_SIZE)
# Solo se solicita desde la escena de desarrollo; nunca sustituye el panorama.
_register("bg.forest.candidate", "candidates/backgrounds/forest/sky.png", (640, 360))
_register("prop.forest_cover", "sprites/props/forest_cover.png", (32, 48))
_register("prop.forest_story", "sprites/props/forest_story.png", (96, 48), 4)
_register("ui.forest_outro", "ui/forest_outro.png", (256, 64))
_register("prop.market_stalls", "sprites/props/market_stalls.png", (96, 96), 3, anchor=(48, 96))
_register("prop.market_cover", "sprites/props/market_cover.png", (32, 32), anchor=(16, 32))
_register("prop.prison_cart", "sprites/props/market_prison_cart.png", (128, 96), anchor=(64, 88))
_register("prop.lian_ribbon", "sprites/props/lian_ribbon.png", (24, 32), anchor=(4, 14))
for _name, _size, _count, _anchor in (
    ("seal", (56, 72), 6, (28, 72)), ("gate", (64, 192), 5, (32, 192)),
    ("throne", (192, 144), 1, (96, 144)), ("key", (32, 24), 2, (16, 12)),
    ("cover", (32, 48), 1, (16, 48)), ("lian", (48, 64), 11, (24, 64)),
    ("banner", (72, 104), 6, (36, 0)), ("hall", (320, 288), 4, (0, 0)),
    ("exit", (64, 96), 2, (32, 96)), ("supplies", (40, 42), 1, (20, 42)),
    ("barrier", (24, 176), 4, (12, 176)), ("jamb", (32, 288), 4, (16, 0)),
    ("masonry", (16, 16), 5, (0, 0)), ("seal_plaque", (88, 18), 1, (44, 18)),
    ("channel", (20, 20), 12, (10, 10)), ("dust", (52, 20), 4, (26, 20)),
    ("trap_warning", (20, 18), 2, (10, 9)), ("trap_charge", (28, 4), 2, (14, 2)),
    ("trap_aim", (120, 8), 1, (0, 4)),
    ("soldier_reach", (80, 6), 2, (0, 3)),
    ("combat_flash", (36, 36), 16, (18, 18)), ("reflection", (28, 20), 4, (14, 10)),
    ("tiger_claw", (112, 48), 3, (0, 0)), ("tiger_breath", (224, 26), 3, (0, 0)),
    ("tiger_leap", (128, 32), 3, (0, 0)), ("tiger_stance", (76, 24), 2, (38, 22)),
):
    _register(f"fortress.{_name}", f"sprites/fortress/{_name}.png", _size, _count, anchor=_anchor)
_throne_poses = tuple((name, row, 4) for row, name in
                       enumerate(("warn", "strike", "recover", "retreat", "channel")))
for _name in ("mei", "shen", "bao"):
    _register(f"fortress.master_{_name}", f"sprites/fortress/throne/{_name}.png",
              (80, 80), 4, rows=5, animations=_throne_poses, anchor=(40, 72))
_register("fortress.fusion_tiger", "sprites/fortress/throne/tiger_fusion.png",
          TIGER_FRAME, 6, rows=4, animations=(("default", 0, 22),), anchor=TIGER_ANCHOR)
for _name, _size, _count, _anchor in (
    ("mark_mei", (176, 12), 1, (88, 9)),
    ("mark_bao", (104, 20), 1, (52, 15)),
    ("fusion_stream_0", (24, 20), 4, (12, 10)),
    ("fusion_stream_1", (24, 20), 4, (12, 10)),
    ("fusion_stream_2", (24, 20), 4, (12, 10)),
    ("fusion_seal", (192, 48), 8, (96, 33)),
    ("fusion_sparks", (16, 16), 5, (8, 8)),
    ("fusion_wave", (384, 52), 8, (192, 34)),
    ("fusion_dust", (96, 40), 8, (48, 34)),
    ("fusion_glow", (256, 176), 1, (128, 144)),
):
    _register(f"fortress.{_name}", f"sprites/fortress/throne/{_name}.png",
              _size, _count, anchor=_anchor)
for _name, _size in (
    ("health_full", (12, 12)), ("health_empty", (12, 12)),
    ("chi_frame", (104, 10)), ("chi_fill", (100, 6)),
    ("talisman_rabbit", (24, 24)), ("talisman_ox", (24, 24)),
    ("talisman_rooster", (24, 24)), ("talisman_dragon", (24, 24)),
    ("selection_frame", (28, 28)), ("boss_bar_frame", (324, 12)),
    ("boss_bar_fill", (320, 8)), ("keycap", (16, 16)), ("jade_pill", (20, 20)),
):
    _register(f"ui.{_name}", f"ui/{_name}.png", _size)
_register("ui.digits", "ui/digits.png", (8, 8), 10)
_register("ui.main_menu_background", "ui/main_menu_background.png", (1280, 720))
_register("ui.yun_logo", "ui/yun_logo.png", (1279, 874))
_register("ui.yun_icon", "ui/yun_icon.png", (256, 256))
for _material in ("bamboo_fiber", "jade_dust", "bronze_fragment", "spirit_ink"):
    _register("material." + _material, "ui/materials/" + _material + ".png", (20, 20))

AUDIO_CATALOG = {f"music.{name}": f"audio/music/{name}.ogg"
                 for name in ("forest", "temple")}
AUDIO_CATALOG.update({f"music.{name}": f"audio/music/{name}.wav"
                      for name in ("fortress", "boss", "opening")})
AUDIO_CATALOG.update({f"sfx.{name}": f"audio/sfx/{name}.wav" for name in (
    "sword", "chi", "dash", "hit", "pickup", "break", "bow_draw", "melee_warning", "rabbit", "ox", "rooster",
    "dragon", "trap", "tiger_roar", "checkpoint", "reflect", "hurt", "block",
    "empty", "restore", "throne_charge", "throne_land")})


class AssetLoader:
    def __init__(self, root=ASSETS_DIR):
        if pygame.display.get_surface() is None:
            raise RuntimeError("Crear la pantalla antes de cargar imágenes (convert_alpha).")
        self.root = root
        self.cache = {}
        self.flipped = {}
        self.sounds = {}
        self.warned = set()
        self.real = set()
        self.font = pygame.font.Font(None, 12)

    def _warn(self, key, message):
        if key not in self.warned:
            log.warning("%s: %s; usando placeholder", key, message)
            self.warned.add(key)

    def frames(self, key, animation="default", facing=1):
        token = (key, animation)
        if token not in self.cache:
            self._load(key)
        if token not in self.cache:
            raise KeyError(f"Animación no declarada: {token}")
        if facing < 0:
            if token not in self.flipped:
                self.flipped[token] = [pygame.transform.flip(f, True, False)
                                       for f in self.cache[token]]
            return self.flipped[token]
        return self.cache[token]

    def image(self, key, index=0, animation="default", facing=1):
        frames = self.frames(key, animation, facing)
        return frames[index % len(frames)]

    def is_real(self, key):
        """Consulta el resultado validado de la carga, no solo si existe la ruta."""
        if not any(token[0] == key for token in self.cache):
            self._load(key)
        return key in self.real

    def _load(self, key):
        spec = CATALOG[key]
        path = self.root / spec.path
        sheet = None
        # Compatibilidad con el panorama original antes de ejecutar el pipeline.
        if key == "bg.forest.panorama" and not path.is_file():
            source = self.root / "backgrounds/forest/forest-background.png"
            if source.is_file():
                try:
                    image = pygame.image.load(str(source)).convert_alpha()
                    half = pygame.transform.scale(image, (FOREST_PANORAMA_SIZE[0] // 2, 360))
                    sheet = pygame.Surface(FOREST_PANORAMA_SIZE, pygame.SRCALPHA)
                    sheet.blit(half, (0, 0))
                    sheet.blit(pygame.transform.flip(half, True, False), (half.get_width(), 0))
                except (pygame.error, OSError):
                    pass
        if path.is_file():
            try:
                sheet = pygame.image.load(str(path)).convert_alpha()
                if sheet.get_size() != spec.sheet_size:
                    self._warn(key, f"tamaño recibido {sheet.get_size()}, esperado {spec.sheet_size}")
                    sheet = None
            except (pygame.error, OSError) as exc:
                self._warn(key, f"PNG ilegible ({exc})")
        elif sheet is None:
            self._warn(key, f"falta {spec.path}")
        if sheet is not None:
            self.real.add(key)
        else:
            self.real.discard(key)
        w, h = spec.frame
        for name, row, count in spec.animations:
            frames = []
            for index in range(count):
                if sheet is not None:
                    # Los atlas de tiles recorren filas; las animaciones usan su fila declarada.
                    col = index % spec.grid[0]
                    actual_row = row + index // spec.grid[0]
                    frames.append(sheet.subsurface((col * w, actual_row * h, w, h)).copy())
                else:
                    frames.append(self._placeholder(key, spec, name, index).convert_alpha())
            self.cache[(key, name)] = frames

    def sound(self, key):
        if key not in self.sounds:
            path = self.root / AUDIO_CATALOG[key]
            result = None
            if pygame.mixer.get_init() and path.is_file():
                try:
                    result = pygame.mixer.Sound(str(path))
                except (pygame.error, OSError):
                    log.warning("Audio ilegible: %s", path)
            if pygame.mixer.get_init() and result is None:
                result = self._synth_sound(key.split(".")[-1])
            self.sounds[key] = result
        return self.sounds[key]

    @staticmethod
    def _synth_sound(name):
        """Síntesis local en memoria: no instala paquetes ni escribe sobre recursos."""
        notes = {
            "sword": (620, 180, .09), "hit": (190, 75, .08),
            "chi": (400, 900, .14), "reflect": (850, 1700, .23),
            "hurt": (150, 55, .20), "block": (320, 260, .07),
            "checkpoint": (520, 1040, .45), "restore": (390, 1560, 1.2),
            "dash": (280, 100, .12), "empty": (100, 80, .08),
            "pickup": (660, 1320, .3), "break": (170, 60, .12),
            "bow_draw": (520, 1100, .30), "melee_warning": (250, 450, .16),
            "trap": (225, 122, .19), "tiger_roar": (120, 45, .52),
        }
        if name not in notes:
            return None
        rate, fmt, channels = pygame.mixer.get_init()
        if fmt != -16:
            return None
        start, end, duration = notes[name]
        samples, phase = array("h"), 0.0
        rng = random.Random(name)
        for i in range(round(rate * duration)):
            t = i / rate / duration
            phase += math.tau * (start + (end - start) * t) / rate
            envelope = min(1, t * 30) * (1 - t) ** 2
            wave = math.sin(phase) + .25 * math.sin(phase * 2)
            if name in ("sword", "hit", "hurt", "break", "dash", "tiger_roar"):
                wave = wave * .35 + rng.uniform(-.6, .6)
            value = round(6200 * envelope * wave)
            samples.extend([value] * channels)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play(self, name):
        if not pygame.mixer.get_init():
            return
        sound = self.sound(f"sfx.{name}")
        if sound:
            return sound.play()

    @staticmethod
    def music_volume(gain):
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(gain)

    def music(self, name, *, loops=-1, fade_ms=0):
        if name == "market":
            # Silencio elegido: nunca arrastrar por accidente la pista del bosque.
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
            return
        path = self.root / AUDIO_CATALOG[f"music.{name}"]
        if name == "forest" and not path.is_file():
            path = self.root / "audio/music/forest_ambience.wav"
        if pygame.mixer.get_init() and path.is_file():
            try:
                pygame.mixer.music.load(str(path))
                gain = {"fortress": .65, "boss": .65, "opening": .82}.get(name, 1.0)
                pygame.mixer.music.set_volume(gain)
                pygame.mixer.music.play(loops=loops, fade_ms=fade_ms)
            except pygame.error:
                log.warning("Música ilegible: %s", path)
        elif pygame.mixer.get_init():
            pygame.mixer.music.stop()

    def _placeholder(self, key, spec, state, index):
        surface = pygame.Surface(spec.frame, pygame.SRCALPHA)
        w, h = spec.frame
        if key.startswith("material."):
            from progression_balance import MATERIALS
            material = key.split(".")[1]
            color = MATERIALS[material][1]
            if material == "bamboo_fiber":
                for x in (5, 9, 13):
                    pygame.draw.line(surface, color, (x, 17), (x + 2, 3), 3)
                pygame.draw.line(surface, (206, 174, 100), (3, 11), (17, 11), 2)
            elif material == "jade_dust":
                for x, y in ((7, 7), (13, 11), (7, 15)):
                    pygame.draw.polygon(surface, color, ((x, y-4), (x+4, y), (x, y+3), (x-3, y)))
            elif material == "bronze_fragment":
                pygame.draw.polygon(surface, color, ((3, 15), (6, 4), (17, 3), (13, 10), (16, 16), (8, 18)))
                pygame.draw.line(surface, (255, 213, 140), (7, 6), (13, 5), 2)
            else:
                pygame.draw.rect(surface, (49, 35, 66), (4, 6, 12, 12), border_radius=3)
                pygame.draw.rect(surface, color, (4, 6, 12, 12), 1, border_radius=3)
                pygame.draw.rect(surface, (210, 175, 91), (7, 2, 6, 5))
                pygame.draw.circle(surface, (210, 175, 91), (10, 12), 2)
        elif key.startswith("bg."):
            self._background(surface, key)
        elif key.startswith("tiles."):
            self._terrain(surface, key, index)
        elif key == "boss.tiger":
            pygame.draw.ellipse(surface, (45, 67, 76), (40, 64, 176, 96))
            for x in (52, 92, 154, 188):
                pygame.draw.rect(surface, (54, 84, 87), (x, 128, 18, 48))
            pygame.draw.polygon(surface, (92, 176, 151), [(190, 68), (180, 42), (206, 50), (226, 84)])
            pygame.draw.rect(surface, (57, 101, 107), (170, 72, 62, 52))
            for x in (76, 112, 148):
                pygame.draw.polygon(surface, (224, 196, 107), [(x, 67), (x + 16, 72), (x + 6, 126)])
            pygame.draw.rect(surface, (251, 223, 128), (204, 83, 12, 5))
        elif key.startswith(("yun.", "enemy.", "boss.")):
            self._person(surface, key, spec, state, index)
        elif key == "prop.bamboo":
            for x, top in ((7, 8), (15, 0), (23, 18)):
                if index >= 2:
                    top += (index - 1) * 28
                pygame.draw.rect(surface, (39, 75, 55), (x, top, 5, h - top))
                pygame.draw.rect(surface, (106, 151, 83), (x + 1, top, 2, h - top))
                for y in range(top + 12, h, 17):
                    pygame.draw.line(surface, (172, 186, 114), (x, y), (x + 4, y))
                    pygame.draw.polygon(surface, (70, 115, 65), [(x, y), (x - 7, y - 6), (x - 2, y - 5)])
        elif key == "prop.cart":
            if index == 0:
                pygame.draw.line(surface, (40, 31, 28), (10, 17), (56, 17), 4)
                pygame.draw.rect(surface, (107, 62, 38), (11, 19, 42, 17))
                pygame.draw.rect(surface, (191, 130, 65), (13, 20, 38, 4))
                pygame.draw.circle(surface, (43, 36, 34), (19, 40), 6)
                pygame.draw.circle(surface, (43, 36, 34), (46, 40), 6)
                pygame.draw.circle(surface, (185, 143, 82), (19, 40), 2)
                pygame.draw.circle(surface, (185, 143, 82), (46, 40), 2)
            else:
                pygame.draw.line(surface, (75, 43, 33), (9, 36), (49, 26), 4)
                pygame.draw.line(surface, (143, 91, 48), (15, 20), (49, 35), 4)
                pygame.draw.circle(surface, (43, 36, 34), (16, 40), 5)
                pygame.draw.circle(surface, (43, 36, 34), (47, 39), 5)
        elif key == "prop.wall":
            surface.fill((91, 97, 99))
            for y in range(0, h, 16):
                pygame.draw.line(surface, (49, 62, 68), (0, y), (w, y))
            pygame.draw.lines(surface, (24, 36, 48), False, [(30, 0), (21, 30), (40, 55), (25, 86), (33, 128)], 3)
        elif key == "prop.checkpoint":
            self._lantern(surface, index)
        elif key.startswith("ui.") or key == "prop.talismans":
            self._icon(surface, key, index)
        elif key.startswith("projectile."):
            if key.endswith("arrow"):
                pygame.draw.line(surface, (216, 185, 124), (1, 4), (13, 4), 2)
                pygame.draw.polygon(surface, (238, 230, 195), [(15, 4), (10, 1), (10, 7)])
            else:
                pygame.draw.ellipse(surface, (48, 146, 149), (1, h // 2 - 5, w - 2, 10))
                pygame.draw.rect(surface, (159, 255, 220), (4, h // 2 - 2, max(2, w - 8), 4))
        elif key.startswith("fx."):
            color = (137, 255, 213) if key != "fx.hit" else (255, 225, 143)
            if key == "fx.sword":
                pygame.draw.arc(surface, color, (1, 4, 46 + index * 2, 52), -1.1, 1.1, 3)
                pygame.draw.arc(surface, (244, 255, 235), (3, 8, 40 + index * 2, 44), -0.9, 0.9, 2)
            else:
                for ray in range(7):
                    angle = ray * math.tau / 7 + index * .2
                    cx, cy = w // 2, h // 2
                    radius = min(w, h) * (0.18 + index * .04)
                    pygame.draw.line(surface, color, (cx, cy),
                                     (round(cx + math.cos(angle) * radius), round(cy + math.sin(angle) * radius)), 2)
        elif key == "trap.spikes":
            pygame.draw.rect(surface, (83, 94, 106), (0, 27, 32, 5))
            for x in range(4, 28, 8):
                pygame.draw.polygon(surface, (211, 221, 218), [(x, 31), (x + 4, 30 - index * 6), (x + 8, 31)])
        elif key == "trap.platform":
            pygame.draw.rect(surface, (137, 137, 119), (0, 0, w, 12))
            pygame.draw.lines(surface, (59, 67, 69), False, [(20, 0), (28, 7), (25, 12)], 2)
        else:
            pygame.draw.rect(surface, (91, 111, 117), (1, 1, w - 2, h - 2))
            pygame.draw.rect(surface, (219, 185, 108), (w // 3, h // 3, w // 3, h // 3), 2)
        return surface

    def _terrain(self, surface, key, index):
        """Celdas 0..4 contractuales; 5..12 variantes exclusivas del fallback."""
        rng = random.Random(730 + index)
        forest = key == "tiles.forest"
        top = index in (0, 2, 3, 4, 5, 6, 7, 8)
        soil = ((70, 55, 43), (62, 47, 38), (52, 42, 36), (45, 38, 34))
        if not forest:
            soil = ((87, 87, 79), (74, 76, 71), (62, 65, 64), (51, 56, 58))
        for band, color in enumerate(soil):
            pygame.draw.rect(surface, color, (0, band * 4, 16, 4))
        for _ in range(13):
            x, y = rng.randrange(16), rng.randrange(4, 16)
            pygame.draw.rect(surface, rng.choice(((91, 71, 50), (39, 35, 31), (110, 89, 64))),
                             (x, y, rng.randrange(1, 4), 1))
        for _ in range(2):
            x, y = rng.randrange(1, 12), rng.randrange(6, 13)
            pygame.draw.rect(surface, (36, 36, 32), (x, y, 4, 3))
            pygame.draw.line(surface, (115, 113, 89), (x, y), (x + 2, y))
            pygame.draw.line(surface, (78, 81, 67), (x, y + 1), (x + 3, y + 1))
        if top:
            pygame.draw.line(surface, (33, 53, 36), (0, 0), (15, 0), 2)
            for x in range(0, 16, 2):
                depth = rng.randrange(2, 5)
                pygame.draw.rect(surface, (61, 87, 46), (x, 0, 2, depth))
                pygame.draw.line(surface, (126, 145, 73), (x, 0), (x + 1, 0))
            pygame.draw.lines(surface, (106, 79, 50), False,
                              [(3, 4), (4, 7), (7, 8), (8, 11)])
        if index in (2, 3):
            x = 0 if index == 2 else 15
            pygame.draw.line(surface, (32, 36, 30), (x, 4), (x, 15))
        if index == 4:
            pygame.draw.line(surface, (27, 32, 29), (0, 15), (15, 15))

    def _lantern(self, surface, index):
        """Farol de piedra: 0 apagado, 1..5 llama; anclaje de pies (24,64)."""
        ink, stone, light = (29, 40, 39), (88, 101, 86), (151, 156, 119)
        pygame.draw.rect(surface, ink, (8, 59, 32, 5))
        pygame.draw.rect(surface, stone, (10, 58, 28, 4))
        pygame.draw.line(surface, light, (11, 58), (36, 58))
        pygame.draw.polygon(surface, ink, [(14, 58), (18, 52), (20, 39), (28, 39), (30, 52), (34, 58)])
        pygame.draw.rect(surface, stone, (21, 39, 6, 17))
        pygame.draw.line(surface, light, (21, 42), (21, 54))
        pygame.draw.rect(surface, (52, 66, 54), (23, 46, 2, 5))
        pygame.draw.rect(surface, ink, (14, 23, 20, 18))
        pygame.draw.rect(surface, (40, 50, 39), (18, 25, 12, 12))
        if index:
            pygame.draw.rect(surface, (126, 83, 39), (18, 25, 12, 12))
            pygame.draw.polygon(surface, (242, 155, 60),
                                [(20, 35), (19, 30), (23 + index % 2, 25 - index % 3),
                                 (25, 29), (28, 32), (27, 36)])
            pygame.draw.polygon(surface, (255, 229, 148), [(22, 35), (23, 29), (26, 35)])
        for x in (14, 31):
            pygame.draw.rect(surface, stone, (x, 24, 3, 16))
            pygame.draw.line(surface, light, (x, 25), (x, 36))
        pygame.draw.rect(surface, stone, (12, 38, 24, 4))
        pygame.draw.line(surface, light, (13, 38), (34, 38))
        # Aleros elevados, cumbrera y remate de piedra tallada.
        pygame.draw.polygon(surface, ink, [(4, 18), (10, 20), (20, 14), (24, 10),
                                          (28, 14), (38, 20), (44, 18), (40, 25), (8, 25)])
        pygame.draw.lines(surface, stone, False, [(7, 20), (13, 22), (24, 14), (35, 22), (41, 20)], 2)
        pygame.draw.line(surface, light, (15, 20), (23, 15))
        pygame.draw.rect(surface, stone, (22, 7, 4, 5))
        pygame.draw.rect(surface, light, (23, 6, 2, 2))
        for x, y in ((12, 59), (16, 40), (29, 24)):
            pygame.draw.rect(surface, (69, 98, 58), (x, y, 4, 2))

    def _person(self, surface, key, spec, state, index):
        cx, feet = spec.anchor
        state = key.split(".")[-1] if key.startswith("yun.") else state
        bob = (index % 2) if state in ("run", "move") else 0
        skin, ink = (226, 183, 133), (23, 36, 43)
        robe = (57, 151, 139) if key.startswith("yun.") else (164, 73, 64)
        if "archer" in key or "shen" in key:
            robe = (133, 110, 160)
        if "shield" in key or "bao" in key:
            robe = (100, 121, 147)
        tall = spec.frame[0] == 80
        top = feet - (46 if tall else 38) + bob
        if state == "death":
            pygame.draw.rect(surface, robe, (cx - 17, feet - 9, 30, 8))
            pygame.draw.rect(surface, skin, (cx + 12, feet - 12, 9, 9))
            return
        leg = (-3 if index % 4 < 2 else 3) if state in ("run", "move") else 0
        pygame.draw.rect(surface, ink, (cx - 8 + leg, feet - 13, 6, 13))
        pygame.draw.rect(surface, ink, (cx + 2 - leg, feet - 13, 6, 13))
        pygame.draw.rect(surface, (178, 147, 100), (cx - 10 + leg, feet - 3, 9, 3))
        pygame.draw.rect(surface, (178, 147, 100), (cx + 1 - leg, feet - 3, 9, 3))
        pygame.draw.polygon(surface, robe, [(cx - 8, top + 13), (cx + 8, top + 13),
                                         (cx + 12, feet - 12), (cx - 12, feet - 12)])
        pygame.draw.rect(surface, (231, 191, 100), (cx - 9, feet - 22, 18, 3))
        pygame.draw.rect(surface, skin, (cx - 6, top + 2, 12, 12))
        pygame.draw.rect(surface, ink, (cx - 7, top, 14, 5))
        pygame.draw.rect(surface, ink, (cx - 2, top - 4, 6, 5))
        pygame.draw.rect(surface, (213, 83, 68), (cx - 7, top + 4, 15, 2))
        pygame.draw.line(surface, (213, 83, 68), (cx - 7, top + 5), (cx - 16 - bob * 3, top + 9), 2)
        pygame.draw.rect(surface, ink, (cx + 3, top + 8, 2, 2))
        pygame.draw.line(surface, skin, (cx + 7, top + 17), (cx + 13, top + 23), 4)
        if state in ("attack", "attack_sword"):
            pygame.draw.line(surface, (247, 239, 201), (cx + 12, feet - 26), (min(surface.get_width() - 2, cx + 30), feet - 34 + index % 3 * 8), 3)
        elif "archer" in key or "shen" in key:
            pygame.draw.arc(surface, (207, 170, 102), (cx + 7, top + 10, 16, 28), -1.5, 1.5, 2)
            pygame.draw.line(surface, (235, 217, 178), (cx + 15, top + 10), (cx + 15, top + 36))
        elif "lancer" in key:
            pygame.draw.line(surface, (183, 147, 95), (cx + 13, feet - 46), (cx + 13, feet - 4), 2)
            pygame.draw.polygon(surface, (227, 236, 214), [(cx + 10, feet - 45), (cx + 13, feet - 53), (cx + 16, feet - 45)])
        else:
            pygame.draw.line(surface, (210, 221, 211), (cx + 12, feet - 25), (cx + 19, feet - 44), 2)
        if "shield" in key or "bao" in key:
            pygame.draw.rect(surface, (187, 151, 94), (cx + 8, feet - 30, 12, 24))
            pygame.draw.rect(surface, (78, 91, 100), (cx + 10, feet - 27, 8, 18))

    def _background(self, surface, key):
        _, zone, layer = key.split(".")
        w, h = surface.get_size()
        if layer == "particle":
            if zone == "forest":
                pygame.draw.polygon(surface, (51, 83, 49, 225),
                                    [(0, 7), (2, 3), (5, 1), (7, 0), (5, 5)])
                pygame.draw.line(surface, (113, 142, 72, 240), (1, 6), (6, 1))
                pygame.draw.line(surface, (72, 116, 73, 235), (3, 5), (5, 3))
            elif zone == "temple":
                pygame.draw.ellipse(surface, (211, 146, 160, 210), (1, 1, 5, 6))
                pygame.draw.line(surface, (244, 198, 195), (3, 2), (4, 5))
            else:
                pygame.draw.rect(surface, (219, 110, 47, 160), (0, 0, 4, 4))
                pygame.draw.rect(surface, (255, 220, 120), (1, 1, 2, 2))
            return
        if layer == "sky":
            top, bottom = ((32, 68, 84), (180, 194, 154)) if zone == "forest" else ((29, 38, 66), (104, 113, 121))
            for y in range(0, h, 4):
                t = y / h
                color = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
                pygame.draw.rect(surface, color, (0, y, w, 4))
            pygame.draw.circle(surface, (224, 213, 160), (490, 69), 22)
            return
        rng = random.Random(sum(ord(c) for c in key))
        if layer == "far":
            for shift, color in ((0, (91, 133, 127, 230)), (45, (69, 111, 108, 240))):
                points = [(0, h)]
                points += [(x, 150 + shift + rng.randrange(-65, 40)) for x in range(0, w + 1, 80)]
                points += [(w, h)]
                pygame.draw.polygon(surface, color, points)
            for y in (220, 265):
                pygame.draw.rect(surface, (161, 190, 164, 30), (0, y, w, 16))
        elif layer == "mid":
            for x in range(0, w, 38):
                top = rng.randrange(80, 210)
                pygame.draw.rect(surface, (43, 91, 77, 160), (x, top, 5, h - top))
                for y in range(top + 12, h, 36):
                    pygame.draw.line(surface, (85, 132, 94, 170), (x, y), (x + 4, y))
                    pygame.draw.polygon(surface, (48, 101, 79, 175), [(x + 2, y), (x - 25, y - 12), (x - 9, y - 10)])
            if zone != "forest":
                pygame.draw.rect(surface, (78, 81, 94), (300, 175, 220, 185))
                pygame.draw.polygon(surface, (46, 56, 73), [(270, 178), (410, 135), (550, 178)])
        else:
            # Transparencia en el centro jugable; vegetación solo en extremos y suelo.
            for x in range(0, w, 51):
                height = rng.randrange(8, 24)
                pygame.draw.polygon(surface, (22, 58, 48, 215), [(x, h), (x + 9, h - height), (x + 18, h)])

    def _icon(self, surface, key, index):
        w, h = surface.get_size()
        if "health" in key:
            full = key.endswith("full")
            pygame.draw.circle(surface, (17, 30, 29), (6, 6), 6)
            pygame.draw.circle(surface, (183, 156, 94), (6, 6), 5)
            pygame.draw.circle(surface, (37, 105, 79) if full else (39, 53, 49), (6, 6), 4)
            if full:
                pygame.draw.circle(surface, (76, 196, 140), (5, 5), 3)
                pygame.draw.rect(surface, (205, 247, 193), (4, 3, 2, 2))
                pygame.draw.rect(surface, (33, 124, 94), (7, 7, 2, 2))
            else:
                pygame.draw.line(surface, (93, 110, 89), (4, 8), (8, 4))
        elif key.endswith("fill"):
            surface.fill((86, 216, 172) if "chi" in key else (223, 127, 100))
            pygame.draw.line(surface, (208, 236, 184), (0, 0), (w, 0))
        elif "frame" in key or "keycap" in key:
            pygame.draw.rect(surface, (24, 38, 45, 235), (0, 0, w, h))
            pygame.draw.rect(surface, (180, 167, 117), (0, 0, w, h), 1)
            if key.endswith("selection_frame"):
                surface.fill((0, 0, 0, 0))
                pygame.draw.rect(surface, (248, 213, 128), (0, 0, w, h), 2)
        elif key.endswith("digits"):
            surface.blit(self.font.render(str(index), False, (240, 234, 210)), (1, -1))
        else:
            pygame.draw.circle(surface, (171, 158, 110), (w // 2, h // 2), min(w, h) // 2 - 1)
            pygame.draw.circle(surface, (56, 100, 89), (w // 2, h // 2), min(w, h) // 2 - 4)
            letter = str(index + 1) if key == "prop.talismans" else key.split("_")[-1][0].upper()
            label = self.font.render(letter, False, (249, 231, 175))
            surface.blit(label, label.get_rect(center=(w // 2, h // 2)))
