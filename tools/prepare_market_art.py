"""Preparación determinista de derivados; conserva todos los originales del mercado.

No genera arte con servicios ni toca los manifiestos de otros niveles.
"""
from pathlib import Path
import json
import os
import random
import sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ORIGINALS = ASSETS / "market" / "originals"


def fit_sprite(image, size, *, bottom=None):
    # Quitar solo márgenes; mantener proporciones y alfa generado.
    image = image.subsurface(image.get_bounding_rect(min_alpha=100)).copy()
    ratio = min(size[0] / image.get_width(), size[1] / image.get_height())
    scaled = pygame.transform.scale(image, (max(1, round(image.get_width()*ratio)),
                                            max(1, round(image.get_height()*ratio))))
    result = pygame.Surface(size, pygame.SRCALPHA)
    result.blit(scaled, ((size[0]-scaled.get_width())//2,
                         (bottom or size[1])-scaled.get_height()))
    return result


def cover_crop(image, size):
    ratio = max(size[0]/image.get_width(), size[1]/image.get_height())
    scaled = pygame.transform.scale(image, (round(image.get_width()*ratio), round(image.get_height()*ratio)))
    crop = pygame.Rect(0, 0, *size)
    crop.center = scaled.get_rect().center
    return scaled.subsurface(crop).copy()


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    manifest = {"source": "built-in image_gen; prompts: assets/market/production-prompts.json",
                "adaptation": "recorte y escala nearest con proporciones conservadas; originales intactos",
                "assets": {}}

    def save(image, path, **metadata):
        target = ASSETS / path
        target.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(image, target)
        manifest["assets"][path] = dict(size=list(image.get_size()), **metadata)

    backdrop = pygame.image.load(ORIGINALS / "backdrop.png").convert()
    sky = cover_crop(backdrop.subsurface((0, 0, backdrop.get_width(), 420)), (640, 360))
    save(sky, "backgrounds/market/sky.png", layer="sky", opaque=True)
    for name, source in (("far", backdrop), ("mid", pygame.image.load(ORIGINALS / "facades.png").convert_alpha())):
        half = cover_crop(source, (640, 360))
        layer = pygame.Surface((1280, 360), pygame.SRCALPHA)
        layer.blit(half, (0, 0))
        layer.blit(pygame.transform.flip(half, True, False), (640, 0))
        # La reflexión garantiza que ambas uniones usan las mismas columnas.
        save(layer, f"backgrounds/market/{name}.png", loop="horizontal, mirrored seamless pair")

    props = pygame.image.load(ORIGINALS / "props.png").convert_alpha()
    stalls = pygame.Surface((288, 96), pygame.SRCALPHA)
    for i in range(3):
        stalls.blit(fit_sprite(props.subsurface((i*512, 0, 512, 512)), (96, 96)), (i*96, 0))
    save(stalls, "sprites/props/market_stalls.png", cell=[96, 96], grid=[3, 1], anchor=[48, 96], collision="none; platform rectangles separate")
    save(fit_sprite(props.subsurface((0, 512, 512, 512)), (32, 32)),
         "sprites/props/market_cover.png", cell=[32, 32], anchor=[16, 32], collision="world rectangle 32x32, blocks player and projectiles")
    save(fit_sprite(props.subsurface((512, 512, 592, 512)), (128, 96), bottom=88),
         "sprites/props/market_prison_cart.png", anchor=[64, 88], collision="none", animated=False)
    save(fit_sprite(props.subsurface((1120, 640, 360, 300)), (24, 32)),
         "sprites/props/lian_ribbon.png", anchor=[4, 14], collision="none", animated=False)

    # Pavimento final de geometría simple: patrón propio de adoquines, no fallback.
    tiles = pygame.Surface((256, 256), pygame.SRCALPHA)
    for i in range(256):
        tile = pygame.Surface((16, 16))
        rng = random.Random(4200 + i)
        fill = (88 + i%4*3, 80 + i%4*3, 66 + i%4*2)
        tile.fill((41, 42, 37))
        for y in (0, 8):
            offset = -8 if y else 0
            for x in range(offset, 16, 16):
                pygame.draw.rect(tile, fill, (x+1, y+1, 14, 6))
                pygame.draw.line(tile, (130, 119, 94), (x+2, y+1), (x+13, y+1))
        for _ in range(9):
            tile.set_at((rng.randrange(16), rng.randrange(16)), (72, 67, 56))
        if i in (5, 6, 7, 8):
            pygame.draw.line(tile, (183, 162, 119), (0, 0), (15, 0), 2)
        if i == 4:
            tile.fill((69, 47, 32))
            for y in (0, 6, 13):
                pygame.draw.line(tile, (184, 139, 78), (0, y), (15, y), 2)
            pygame.draw.circle(tile, (222, 186, 116), (3, 4), 1)
        tiles.blit(tile, (i%16*16, i//16*16))
    save(tiles, "sprites/tiles/market_tiles.png", cell=[16, 16], grid=[16, 16],
         indices={"4": "wooden platform", "5-8": "pavement top", "9-12": "pavement fill", "others": "reserved pavers"},
         collision="defined by world rectangles, never by alpha", source="deterministic authored paver pattern")
    (ASSETS / "market" / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    pygame.quit()
    print("Market art prepared; originals preserved.")


if __name__ == "__main__":
    main()
