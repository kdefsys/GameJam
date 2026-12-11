"""Pack the throne-room poses, layered effects, and audio into game assets."""
from array import array
import math
from pathlib import Path
import random
import sys
import wave

import pygame

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fortress_balance import FUSION, MASTERS

ASSETS = ROOT / "assets"
OUTPUT = ASSETS / "sprites/fortress/throne"
RGBA = pygame.SRCALPHA


def sheet(name, frames, columns):
    width, height = frames[0].get_size()
    atlas = pygame.Surface((width * columns, height * math.ceil(len(frames) / columns)), RGBA)
    for i, frame in enumerate(frames):
        atlas.blit(frame, (i % columns * width, i // columns * height))
    pygame.image.save(atlas, OUTPUT / f"{name}.png")


def cell(atlas, size, row, column):
    w, h = size
    return atlas.subsurface((column * w, row * h, w, h))


def bent_pose(source, lean, squeeze=0, lift=0):
    """Shift the upper body and preserve the foot pixels at (40, 72)."""
    pose = pygame.Surface((80, 80), RGBA)
    if squeeze:
        source = pygame.transform.scale(source, (80, 72 - squeeze))
        feet = round(72 * (72 - squeeze) / 80)
    else:
        feet = 72
    for y in range(feet):
        amount = max(0, (feet - 11 - y) / (feet - 11))
        shift = round(lean * amount)
        ripple = round(lift * amount * math.sin(y / 6))
        pose.blit(source, (shift + ripple, 72 - feet + y), (0, y, 80, 1))
    return pose


def master_sheets():
    choreography = {
        "mei": (((2, 0), (2, 1), (2, 2), (2, 1)),
                ((1, 3), (2, 7), (2, 8), (2, 9)),
                ((2, 9), (2, 10), (2, 11), (0, 0)),
                ((1, 6), (1, 4), (1, 2), (2, 1)),
                ((4, 2), (4, 3), (4, 4), (4, 3))),
        "shen": (((2, 1), (2, 2), (2, 3), (2, 4)),
                 ((2, 5), (2, 6), (2, 7), (2, 8)),
                 ((2, 8), (2, 9), (2, 10), (0, 0)),
                 ((1, 3), (1, 5), (1, 6), (1, 7)),
                 ((4, 1), (4, 2), (4, 3), (4, 4))),
        "bao": (((2, 0), (2, 1), (2, 2), (2, 3)),
                ((2, 4), (2, 5), (1, 5), (2, 7)),
                ((2, 7), (2, 8), (2, 9), (0, 0)),
                ((1, 0), (1, 1), (1, 2), (1, 0)),
                ((4, 1), (4, 2), (4, 3), (4, 2))),
    }
    for name, rows in choreography.items():
        atlas = pygame.image.load(ASSETS / f"sprites/bosses/{name}.png")
        poses = []
        for phase, row in enumerate(rows):
            for i, (y, x) in enumerate(row):
                source = cell(atlas, (80, 80), y, x)
                if phase == 0 and name == "mei":
                    source = bent_pose(source, -2 - i * 3, i * 2)
                if phase == 0 and name == "bao":
                    source = bent_pose(source, -i * 2)
                    if i >= 2:
                        # Lift the visible bronze weapon above Bao's leading shoulder.
                        weapon = source.subsurface((46, 30, 15, 22)).copy()
                        angle = 37 + (i - 2) * 27
                        weapon = pygame.transform.rotate(weapon, angle)
                        source.blit(weapon, weapon.get_rect(midbottom=(48, 36 - i * 2)))
                if phase == 4:
                    source = bent_pose(source, (0, -2, 1, 2)[i], lift=(1, 3, -2, -3)[i])
                poses.append(source)
        sheet(name, poses, 4)


def clean_key(source):
    """Cut the near-transparent matte and keep the hard nearest-neighbour edges."""
    box = source.get_bounding_rect(128)
    pixels = bytearray(pygame.image.tobytes(source.subsurface(box), "RGBA"))
    for index in range(3, len(pixels), 4):
        pixels[index] = 255 if pixels[index] >= 128 else 0
    return pygame.image.frombytes(bytes(pixels), box.size, "RGBA")


def pose_image(key, width, height, lift, offset=0):
    frame = pygame.Surface((256, 192), RGBA)
    pose = pygame.transform.scale(key, (width, height))
    frame.blit(pose, pose.get_rect(midbottom=(128 + offset, 176 - lift)))
    return frame


DITHER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def inbetween(before, after, mix, *, grounded=False):
    """Ordered dissolve between two poses already registered to the same silhouette size."""
    if mix <= 0:
        return before
    if mix >= 1:
        return after
    width, height = before.get_size()
    old = bytearray(pygame.image.tobytes(before, "RGBA"))
    new = pygame.image.tobytes(after, "RGBA")
    for y in range(height):
        for x in range(width):
            if DITHER[y % 4][x % 4] < mix * 16:
                index = (y * width + x) * 4
                if grounded and not (old[index + 3] and new[index + 3]):
                    continue
                old[index:index + 4] = new[index:index + 4]
    if grounded and mix >= .5:
        for index in range(3, len(old), 4):
            if not new[index] or not old[index]:
                old[index - 3:index + 1] = new[index - 3:index + 1]
    return pygame.image.frombytes(bytes(old), (width, height), "RGBA")


def tiger_sheet():
    source = pygame.image.load(ASSETS / "concepts/throne-fusion-keys.png")
    keys = [clean_key(cell(source, (512, 512), index // 3, index % 3))
            for index in range(6)]
    tiger = pygame.image.load(ASSETS / "sprites/bosses/spirit_tiger_redraw.png")
    idle = pygame.transform.flip(cell(tiger, (256, 192), 0, 0), True, False)
    keys.append(clean_key(idle))
    # Widen the shoulders before the feet extend. After the landing the sole line stays put.
    poses = (
        (0, 0, 0, 35, 44, 61), (0, 0, 0, 45, 54, 62), (0, 1, .24, 60, 59, 61),
        (0, 1, .52, 77, 67, 57), (0, 1, .83, 92, 73, 53), (1, 1, 0, 107, 78, 50),
        (1, 2, .31, 118, 88, 44), (1, 2, .63, 133, 99, 41),
        (2, 2, 0, 143, 119, 39), (2, 3, .28, 144, 125, 34),
        (2, 3, .60, 145, 130, 25), (3, 3, 0, 145, 137, 15), (3, 3, 0, 144, 143, 6),
        (3, 4, .30, 151, 134, 0), (4, 4, 0, 153, 119, 0), (4, 4, 0, 152, 122, 0),
        (4, 5, .28, 148, 130, 0), (4, 5, .52, 146, 137, 0),
        (4, 5, .76, 142, 145, 0), (5, 5, 0, 140, 152, 0),
        (5, 6, .28, 136, 151, 0),
    )
    frames = []
    for i, (a, b, blend, w, h, lift) in enumerate(poses):
        before = pose_image(keys[a], w, h, lift)
        after = pose_image(keys[b], w, h, lift)
        frame = inbetween(before, after, blend, grounded=lift == 0)
        if i <= 2:
            frame.fill((94 + i * 39, 50 + i * 42, 112 + i * 30, 255),
                       special_flags=pygame.BLEND_RGBA_MULT)
        frames.append(frame)
    frames.append(idle)
    sheet("tiger_fusion", frames, 6)


def energy_streams():
    for index, master in enumerate(MASTERS.values()):
        color = master["color"]
        poses = []
        for i in range(4):
            image = pygame.Surface((24, 20), RGBA)
            pygame.draw.ellipse(image, (*color, 26), (2, 4, 20, 12))
            pygame.draw.ellipse(image, (*color, 68), (5, 6, 14, 8))
            pygame.draw.line(image, (*color, 174), (4, 10 + i % 2), (19, 8 + i % 3), 2)
            pygame.draw.line(image, (*color, 236), (8, 10 + i % 2), (17, 9), 2)
            image.fill((255, 237, 198, 245), (11, 9, 4, 2))
            poses.append(image)
        sheet(f"fusion_stream_{index}", poses, 4)


def light_layers():
    seals, sparks = [], []
    for i in range(8):
        image = pygame.Surface((192, 48), RGBA)
        pygame.draw.ellipse(image, (139, 57, 68, 65), (5, 16, 182, 30))
        for size in (0, 9):
            pygame.draw.ellipse(image, (244, 155, 103, 170), (5 + size, 16 + size // 2,
                                                             182 - 2 * size, 30 - size), 1)
        vertices = [(round(96 + 73 * math.cos(j * math.tau / 3 + i / 16)),
                     round(31 + 11 * math.sin(j * math.tau / 3 + i / 16))) for j in range(3)]
        pygame.draw.polygon(image, (229, 172, 112, 135), vertices, 1)
        for j in range(12):
            angle = j * math.tau / 12 + i / 18
            x, y = round(96 + 64 * math.cos(angle)), round(31 + 8 * math.sin(angle))
            image.fill((255, 209, 138, 218), (x, y, 2, 2))
        seals.append(image)
    for i in range(5):
        image = pygame.Surface((16, 16), RGBA)
        pygame.draw.polygon(image, (242, 166, 107, 160),
                            ((8, 3 + i % 3), (10, 8), (8, 13 - i % 3), (6, 8)))
        image.fill((255, 232, 168, 248), (7, 7, 2, 2))
        sparks.append(image)
    glow = pygame.Surface((256, 176), RGBA)
    for y in range(176):
        for x in range(256):
            distance = math.hypot((x - 128) / 125, (y - 101) / 74)
            opacity = round(132 * max(0, 1 - distance) ** 1.7)
            if opacity:
                glow.set_at((x, y), (201, 84 + opacity // 2, 92, opacity))
    sheet("fusion_seal", seals, 8)
    sheet("fusion_sparks", sparks, 5)
    sheet("fusion_glow", [glow], 1)


def impact_layers():
    waves, dust = [], []
    rng = random.Random(45)
    grains = [(rng.uniform(-31, 31), rng.uniform(0, 22), rng.randint(2, 7)) for _ in range(34)]
    for i in range(8):
        wave_frame = pygame.Surface((384, 52), RGBA)
        radius = 37 + i * 21
        for j in range(3):
            r = radius - j * 8
            pygame.draw.ellipse(wave_frame, (247, 182 - j * 13, 121, max(0, 239 - i * 29 - j * 39)),
                                (192 - r, 34 - 7 - j * 2, 2 * r, 14 + 4 * j), 2 - (j > 0))
        waves.append(wave_frame)
        dust_frame = pygame.Surface((96, 40), RGBA)
        for x, y, r in grains:
            cx = 48 + x * (.42 + i * .12)
            cy = 33 - y * (.31 + i * .13) + i * .26
            color = (163 + r * 7, 112 + r * 6, 89 + r * 4, 153 - i * 16)
            pygame.draw.ellipse(dust_frame, color, (round(cx), round(cy), r + i, 2 + r // 2))
        dust.append(dust_frame)
    sheet("fusion_wave", waves, 8)
    sheet("fusion_dust", dust, 8)
    for name, size, padding in (("mei", (176, 12), 6), ("bao", (104, 20), 9)):
        image = pygame.Surface(size, RGBA)
        color = MASTERS[name]["color"]
        bounds = image.get_rect().inflate(-2, -padding)
        pygame.draw.ellipse(image, (*color, 75), bounds)
        pygame.draw.ellipse(image, (*color, 205), bounds, 1)
        for x in range(9, size[0] - 7, 13):
            pygame.draw.line(image, (*color, 136), (x, size[1] // 2),
                             (x + 4, size[1] // 2 - 2), 1)
        sheet(f"mark_{name}", [image], 1)


def sound_cues():
    rate = 22050
    audio = ASSETS / "audio/sfx"
    audio.mkdir(parents=True, exist_ok=True)
    rng = random.Random(228)
    for name, duration in (("throne_charge", FUSION["charge_cut"] - FUSION["plant"]), ("throne_land", .44)):
        samples = array("h")
        for i in range(round(rate * duration)):
            t = i / rate
            if name == "throne_charge":
                phase = math.tau * (104 * t + 173 * t ** 2)
                envelope = min(1, t / .15, (duration - t) / .037) * (.38 + t * .65)
                value = envelope * (math.sin(phase) + .38 * math.sin(1.49 * phase) + .24 * math.sin(2.03 * phase))
            else:
                sub = math.sin(math.tau * (84 * t - 62 * t ** 2)) * math.exp(-t * 13)
                grit = rng.uniform(-1, 1) * math.exp(-t * 18)
                paw = math.exp(-abs(t - .038) * 220) + math.exp(-abs(t - .059) * 186)
                value = min(1, t * 350) * (.9 * sub + .36 * grit + .23 * paw)
            samples.append(round(12700 * value))
        with wave.open(str(audio / f"{name}.wav"), "wb") as stream:
            stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            stream.writeframes(samples.tobytes())


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    master_sheets()
    tiger_sheet()
    energy_streams()
    light_layers()
    impact_layers()
    sound_cues()
