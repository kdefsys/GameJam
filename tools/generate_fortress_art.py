"""Exporta los atlas de prototipo a artifacts/fortress/legacy-art."""
import argparse
from pathlib import Path
from array import array
import math
import random
import sys
import wave

import pygame

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/fortress/legacy-art"
INK = (20, 21, 29)
GOLD = (197, 148, 81)
LIGHT = (241, 206, 128)
JADE = (105, 226, 179)
SIZES = {
    "seal": (56, 72), "gate": (64, 192), "throne": (192, 144),
    "key": (32, 24), "cover": (32, 48), "lian": (48, 64),
    "banner": (72, 104), "hall": (320, 288),
}


def rect(image, color, box, width=0):
    pygame.draw.rect(image, color, box, width)


def line(image, color, start, finish, width=1):
    pygame.draw.line(image, color, start, finish, width)


def poly(image, color, points):
    pygame.draw.polygon(image, color, points)


def seal(image, index):
    name, lit = index % 3, index >= 3
    accent = ((115, 189, 165), (236, 159, 91), (227, 143, 181))[name]
    rock = (70, 61, 64)
    poly(image, INK, ((9, 70), (9, 27), (17, 17), (28, 9), (39, 17), (47, 27), (47, 70)))
    poly(image, rock, ((12, 66), (12, 29), (28, 14), (44, 29), (44, 66)))
    poly(image, (114, 89, 76), ((12, 29), (28, 14), (44, 29), (40, 30), (28, 20), (16, 32)))
    rect(image, (45, 40, 50), (16, 33, 24, 31))
    rect(image, GOLD, (16, 32, 24, 27), 1)
    for y in (27, 62):
        pygame.draw.circle(image, LIGHT, (28, y), 2 if lit else 1)
    rect(image, INK, (6, 66, 44, 6))
    rect(image, GOLD, (8, 67, 40, 2))
    if lit:
        pygame.draw.circle(image, (44, 116, 88), (28, 44), 15)
        pygame.draw.circle(image, JADE, (28, 44), 15, 1)
    if name == 0:
        poly(image, accent, ((19, 46), (26, 40), (23, 31), (27, 30), (31, 39),
                            (33, 31), (37, 31), (34, 43), (37, 48), (31, 53), (23, 52)))
        rect(image, INK, (28, 44, 2, 2))
    elif name == 1:
        pygame.draw.lines(image, accent, False, ((22, 51), (18, 45), (22, 40), (30, 44),
                                                   (35, 41), (32, 35), (25, 37)), 3)
        poly(image, accent, ((28, 35), (35, 32), (33, 36), (38, 38), (30, 40)))
    else:
        poly(image, accent, ((19, 35), (24, 39), (32, 39), (37, 35), (39, 47),
                            (34, 53), (22, 53), (17, 47)))
        for x in (22, 31):
            line(image, INK, (x, 44), (x + 2, 45), 2)
        line(image, INK, (27, 41), (29, 41), 2)
        rect(image, INK, (26, 48, 4, 2))


def gate(image, index):
    poly(image, (56, 44, 52), ((4, 192), (4, 29), (13, 15), (32, 5), (51, 15),
                               (60, 29), (60, 192), (50, 192), (50, 34),
                               (43, 24), (32, 18), (21, 24), (14, 34), (14, 192)))
    for x in (6, 51):
        rect(image, (108, 68, 54), (x, 34, 7, 155))
        line(image, GOLD, (x + 1, 34), (x + 1, 183))
        for y in range(44, 184, 23):
            rect(image, (76, 55, 53), (x, y, 8, 3))
    if index < 4:
        end = 192 - index * 43
        for x in range(16, 51, 8):
            rect(image, INK, (x, 31, 5, end - 31))
            line(image, GOLD, (x, 32), (x, end - 3))
        rect(image, (132, 81, 57), (14, end - 8, 36, 8))
        if index == 0:
            rect(image, INK, (25, 103, 14, 20))
            rect(image, LIGHT, (26, 104, 12, 18), 2)
            pygame.draw.circle(image, LIGHT, (32, 112), 2)
    pygame.draw.circle(image, GOLD, (32, 15), 4)


def throne(image, index):
    poly(image, INK, ((13, 144), (13, 129), (36, 119), (44, 83), (51, 45), (47, 27),
                      (67, 17), (84, 18), (96, 2), (108, 18), (125, 17), (145, 27),
                      (141, 45), (148, 83), (156, 119), (179, 129), (179, 144)))
    poly(image, (142, 81, 59), ((52, 31), (68, 22), (87, 22), (96, 8), (105, 22),
                               (124, 22), (140, 31), (132, 83), (60, 83)))
    rect(image, GOLD, (62, 37, 68, 55), 2)
    rect(image, (101, 37, 46), (65, 40, 62, 62))
    pygame.draw.circle(image, GOLD, (96, 60), 15, 2)
    for x in (-1, 1):
        poly(image, LIGHT, ((96, 51), (96 + x * 13, 46), (96 + x * 10, 59),
                            (96 + x * 18, 64), (96 + x * 9, 69), (96, 76)))
        rect(image, (150, 92, 57), (42 if x < 0 else 130, 87, 20, 32))
    rect(image, (135, 64, 52), (58, 99, 76, 20))
    for x, y, w in ((41, 118, 110), (29, 127, 134), (16, 136, 160)):
        rect(image, (76, 52, 55), (x, y, w, 8))
        line(image, GOLD, (x, y), (x + w - 1, y), 2)


def key(image, index):
    pygame.draw.circle(image, (85, 61, 35), (10, 11), 8)
    pygame.draw.circle(image, LIGHT, (10, 11), 7, 2)
    rect(image, GOLD, (15, 10, 14, 5))
    rect(image, LIGHT, (15, 10, 14, 2))
    for x in (21, 27):
        rect(image, GOLD, (x, 14, 3, 5))
    if index:
        line(image, LIGHT, (27, 1), (27, 7))
        line(image, LIGHT, (24, 4), (30, 4))


def cover(image, index):
    rect(image, INK, (0, 0, 32, 48))
    rect(image, (90, 66, 56), (2, 4, 28, 44))
    for x in (4, 11, 20, 27):
        line(image, (60, 45, 50), (x, 7), (x, 46))
    for y in (4, 19, 43):
        rect(image, GOLD, (1, y, 30, 3))
        for x in (4, 27):
            rect(image, LIGHT, (x, y, 2, 2))
    poly(image, (99, 41, 49), ((1, 4), (31, 4), (31, 14), (15, 10), (1, 17)))


def lian(image, index):
    bound = index == 0
    walking = index >= 5
    phase = (index - 5) * math.tau / 6 if walking else 0
    crouch = (8, 6, 3, 0, 0)[min(index, 4)]
    bob = crouch + (round(2 * abs(math.sin(phase))) if walking else 0)
    stride = round(8 * math.sin(phase))
    # La cinta, la silueta y las botas se desplazan dentro del marco de pies fijo.
    poly(image, (174, 51, 62), ((21, 16 + bob), (14, 16 + bob), (4 + abs(stride), 23 + bob),
                                (13, 25 + bob), (23, 18 + bob)))
    for x in (21 + stride, 26 - stride):
        poly(image, INK, ((x - 4, 50), (x + 3, 50), (x + 3, 59), (x + 7, 62), (x - 4, 63)))
    poly(image, INK, ((15, 25 + bob), (29, 25 + bob), (35, 52 + bob // 2),
                      (31, 56), (12, 56), (10, 52 + bob // 2)))
    poly(image, (105, 42, 63), ((16, 26 + bob), (28, 26 + bob), (33, 52), (12, 54)))
    poly(image, (190, 75, 77), ((17, 28 + bob), (25, 29 + bob), (27, 50), (15, 53)))
    poly(image, (236, 211, 161), ((19, 27 + bob), (26, 29 + bob), (21, 43), (17, 46)))
    line(image, GOLD, (15, 42), (30, 40), 2)
    poly(image, INK, ((15, 13 + bob), (20, 6 + bob), (28, 7 + bob), (33, 13 + bob),
                      (34, 23 + bob), (29, 28 + bob), (18, 27 + bob), (11, 32 + bob)))
    poly(image, (230, 169, 123), ((23, 13 + bob), (30, 14 + bob),
                                  (33, 20 + bob), (30, 25 + bob), (22, 24 + bob)))
    rect(image, LIGHT, (26, 15 + bob, 2, 2))
    rect(image, INK, (29, 18 + bob, 2, 1))
    wing = 4 - stride // 2
    line(image, (174, 67, 76), (16, 30 + bob), (16 + wing, 43 + bob // 2), 5)
    line(image, (225, 159, 122), (16 + wing, 42 + bob // 2), (18 + wing, 45 + bob // 2), 3)
    if bound:
        for y in (35, 39, 43):
            line(image, GOLD, (13, y + bob), (32, y + bob - 1), 2)


def banner(image, index):
    accent = ((141, 53, 62), (132, 66, 53), (78, 112, 106),
              (163, 105, 56), (110, 50, 67), (83, 128, 110))[index]
    poly(image, INK, ((7, 7), (65, 7), (65, 91), (36, 103), (7, 91)))
    poly(image, accent, ((10, 10), (62, 10), (62, 87), (36, 99), (10, 87)))
    rect(image, GOLD, (5, 6, 62, 5))
    line(image, LIGHT, (12, 15), (12, 86))
    line(image, LIGHT, (59, 15), (59, 86))
    pygame.draw.circle(image, GOLD, (36, 48), 17, 1)
    for dx in (-1, 1):
        pygame.draw.lines(image, LIGHT, False, ((36, 39), (36 + 8 * dx, 47),
                                                (36, 54), (36 + 8 * dx, 63)), 2)


def hall(image, index):
    palettes = (
        ((47, 37, 44), (96, 55, 52), (105, 82, 62)),
        ((36, 41, 48), (64, 67, 60), (80, 110, 98)),
        ((48, 38, 47), (98, 53, 59), (112, 79, 61)),
        ((46, 29, 46), (102, 49, 62), (116, 68, 75)),
    )
    wall, pillar, window = palettes[index]
    rng = random.Random(index)
    image.fill(wall)
    for row in range(0, 288, 16):
        line(image, tuple(v - 5 for v in wall), (0, row), (319, row))
        for x in range(-48 + (row // 16 % 2) * 24, 320, 48):
            line(image, tuple(v - 6 for v in wall), (x, row), (x, row + 15))
            if rng.random() < .25:
                rect(image, tuple(v + 3 for v in wall), (x + 3, row + 2, 40, 10))
    poly(image, (26, 28, 38), ((68, 229), (68, 88), (84, 58), (160, 30),
                              (236, 58), (252, 88), (252, 229)))
    for x in range(80, 249, 21):
        line(image, window, (x, 88 - min(x - 68, 252 - x) // 2), (x, 206), 2)
    for y in range(88, 210, 22):
        line(image, window, (73, y), (247, y), 2)
    rect(image, pillar, (62, 207, 196, 9))
    for x in (0, 294):
        rect(image, pillar, (x, 0, 26, 288))
        rect(image, window, (x + 3, 2, 3, 282))
        for y in (2, 26, 257, 276):
            rect(image, window, (x, y, 26, 4))
    for y in (2, 17, 251, 270):
        rect(image, pillar, (0, y, 320, 4))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for painter, count in ((seal, 6), (gate, 5), (throne, 1), (key, 2), (cover, 1),
                           (lian, 11), (banner, 6), (hall, 4)):
        name = painter.__name__
        width, height = SIZES[name]
        sheet = pygame.Surface((width * count, height), pygame.SRCALPHA)
        for index in range(count):
            painter(sheet.subsurface((index * width, 0, width, height)), index)
        pygame.image.save(sheet, OUT / f"{name}.png")


def score(name, beat, notes, *, intense=False):
    """Bucle original con pedal grave, flauta, cuerda pulsada y golpe de madera."""
    rate = 22050
    samples = []
    for frame in range(round(rate * beat * len(notes))):
        time = frame / rate
        index = min(len(notes) - 1, int(time / beat))
        pulse = time - index * beat
        envelope = min(1, pulse * 85) * (1 - pulse / beat) ** 2
        frequency = 220 * 2 ** (notes[index] / 12)
        melody = math.sin(math.tau * frequency * pulse)
        melody += .34 * math.sin(math.tau * frequency * 2 * pulse)
        bass_frequency = 55 * 2 ** ((0 if index % 8 < 4 else 5) / 12)
        bass = math.sin(math.tau * bass_frequency * pulse)
        drum = math.sin(math.tau * (84 * pulse - 72 * pulse * pulse)) * math.exp(-26 * pulse)
        volume = .17 if intense else .12
        signal = envelope * (volume * melody + .09 * bass + (.13 if intense else .05) * drum)
        samples.append(round(32767 * signal))
    data = array("h", samples)
    if sys.byteorder != "little":
        data.byteswap()
    path = ROOT / "assets/audio/music" / f"{name}.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(data.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--music", action="store_true", help="Regenera los dos WAV del juego.")
    args = parser.parse_args()
    if args.music:
        score("fortress", .78, (0, 3, 7, 5, 0, -2, 3, -5, 0, 5, 10, 7, 3, 5, 3, -2))
        score("boss", .46, (0, 0, 7, 3, 0, 10, 7, 5, 0, 0, 8, 7, 5, 3, -2, -5), intense=True)
    else:
        build()
