"""Prepara el arte aprobado sin escribir en concepts/.

    python tools/process_assets.py
    python tools/process_assets.py --check

Requiere Pillow (requirements-art.txt), no Pygame. Todas las escalas usan
Image.NEAREST. El manifiesto documenta las calibraciones y los recortes reales.
Las hojas de referencia y revisiones descartadas no se convierten en animaciones.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import statistics
import sys

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from settings import FOREST_PANORAMA_SIZE, TIGER_ANCHOR, TIGER_FRAME

ASSETS = ROOT / "assets"
CONCEPTS = ASSETS / "concepts"
MANIFEST = ASSETS / "processed_manifest.json"
NEAREST = Image.NEAREST
OUTPUTS = {}
REGISTRATION = {}


def components(mask):
    """Componentes 4-conectados mediante runs; incluye piezas desconectadas.

    Evita una cola Python por cada píxel de fondo de las imágenes grandes.
    Cada run es [y, x_inicial, x_final_exclusivo].
    """
    w, h = mask.size
    data = mask.tobytes()
    parents, runs = [], []

    def find(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    previous = []
    for y in range(h):
        line = data[y * w:(y + 1) * w]
        current, start, cursor = [], 0, 0
        while True:
            left = line.find(b"\xff", start)
            if left < 0:
                break
            right = line.find(b"\x00", left)
            if right < 0:
                right = w
            label = len(parents)
            parents.append(label)
            runs.append((y, left, right))
            while cursor < len(previous) and previous[cursor][1] <= left:
                cursor += 1
            other = cursor
            while other < len(previous) and previous[other][0] < right:
                old = find(previous[other][2])
                new = find(label)
                if old != new:
                    parents[new] = old
                other += 1
            current.append((left, right, label))
            start = right
        previous = current
    groups = defaultdict(list)
    for i, run in enumerate(runs):
        groups[find(i)].append(run)
    result = []
    for group in groups.values():
        result.append({
            "runs": group, "area": sum(b - a for _, a, b in group),
            "box": (min(a for _, a, _ in group), group[0][0],
                    max(b for _, _, b in group), group[-1][0] + 1),
        })
    return sorted(result, key=lambda c: c["area"], reverse=True)


def component_mask(size, groups):
    result = Image.new("L", size)
    draw = ImageDraw.Draw(result)
    for group in groups:
        for y, left, right in group["runs"]:
            draw.line((left, y, right - 1, y), fill=255)
    return result


def clean_background(image, key="magenta"):
    """Key tolerante SOLO en regiones conectadas al borde de esta región.

    No elimina colores coincidentes encerrados dentro de trajes o armas. Una
    segunda banda estrecha quita contaminación magenta junto al fondo eliminado.
    No hay desenfoque, interpolación ni atenuación de los colores luminosos.
    """
    image = image.convert("RGBA")
    pixels = list(image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata())
    if key == "black":
        candidates = bytes(255 if max(r, g, b) <= 24 or a == 0 else 0
                           for r, g, b, a in pixels)
    elif key == "gray":
        edge = [image.getpixel(p) for p in ((0, 0), (image.width - 1, 0),
                                           (0, image.height - 1))]
        base = statistics.median(sum(p[:3]) / 3 for p in edge)
        candidates = bytes(255 if (max(r, g, b) - min(r, g, b) < 14
                                  and abs((r + g + b) / 3 - base) < 26) or a == 0 else 0
                           for r, g, b, a in pixels)
    else:
        candidates = bytes(255 if (r >= 210 and b >= 210 and g <= 90
                                  and (255-r)**2 + g*g + (255-b)**2 <= 115**2)
                           or a == 0 else 0 for r, g, b, a in pixels)
    mask = Image.frombytes("L", image.size, candidates)
    edge_groups = [c for c in components(mask) if c["box"][0] == 0 or c["box"][1] == 0
                   or c["box"][2] == image.width or c["box"][3] == image.height]
    removed = component_mask(image.size, edge_groups)
    if key == "black":
        # Los huecos del aura y de las ondas también deben dejar ver el escenario.
        removed = mask
    if key == "magenta":
        # Huecos cerrados (cuerda del arco, entre botas, interior de una estela):
        # solo el mate casi puro, no los morados de la ropa o del ritual.
        enclosed_matte = bytes(255 if r >= 232 and b >= 232 and g <= 48
                               and abs(r-b) <= 18 else 0 for r, g, b, _ in pixels)
        removed = ImageChops.lighter(removed, Image.frombytes("L", image.size, enclosed_matte))
        # Solo un píxel de de-fringing, conservando morados internos.
        from PIL import ImageFilter
        adjacent = removed.filter(ImageFilter.MaxFilter(3)).tobytes()
        fringe = bytes(255 if near and (
            (r > 170 and b > 170 and g < 85 and r-g > 100 and b-g > 100)
            or (r > 70 and b > 70 and g <= 12 and abs(r-b) <= 20)
            or (r >= 232 and b >= 232 and g <= 125 and abs(r-b) <= 18)) else 0
                       for (r, g, b, _), near in zip(pixels, adjacent))
        removed = ImageChops.lighter(removed, Image.frombytes("L", image.size, fringe))
    alpha = ImageChops.subtract(image.getchannel("A"), removed)
    image.putalpha(alpha)
    # RGB cero en transparencia: no quedan colores mate ocultos en los bordes.
    result = Image.new("RGBA", image.size)
    result.paste(image, mask=alpha.point(lambda a: 255 if a else 0))
    return result


def source(name):
    with Image.open(CONCEPTS / name) as image:
        return clean_background(image)


def ink(image):
    return image.getchannel("A").point(lambda a: 255 if a else 0)


def projections(image):
    x, y = [0] * image.width, [0] * image.height
    for group in components(ink(image)):
        for row, left, right in group["runs"]:
            y[row] += right - left
            for col in range(left, right):
                x[col] += 1
    return x, y


def valley_cuts(projection, divisions, radius=.16):
    """Busca separación real cerca del pitch, sin asumir celdas enteras."""
    length = len(projection)
    pitch = length / divisions
    cuts = [0]
    for i in range(1, divisions):
        nominal = i * pitch
        low = max(cuts[-1] + 1, round(nominal - pitch * radius))
        high = min(length - 1, round(nominal + pitch * radius))
        cuts.append(min(range(low, high + 1),
                        key=lambda p: projection[p] + abs(p - nominal) * .08))
    return cuts + [length]


def split_rows(name, columns, counts, key="magenta", adaptive=True):
    with Image.open(CONCEPTS / name) as original:
        image = clean_background(original, key)
    _, vertical = projections(image)
    ys = valley_cuts(vertical, len(counts)) if adaptive else [
        round(i * image.height / len(counts)) for i in range(len(counts) + 1)]
    rows, crops = [], []
    for row, count in enumerate(counts):
        band = image.crop((0, ys[row], image.width, ys[row + 1]))
        horizontal, _ = projections(band)
        xs = valley_cuts(horizontal, columns) if adaptive else [
            round(i * image.width / columns) for i in range(columns + 1)]
        frames = []
        for col in range(count):
            box = (xs[col], ys[row], xs[col + 1], ys[row + 1])
            frame = clean_background(image.crop(box), key)
            groups = components(ink(frame))
            # Polvo de compresión aislado no cuenta como parte de otra pose.
            kept = [c for c in groups if c["area"] >= (2 if key == "black" else 4)]
            frame.putalpha(ImageChops.multiply(frame.getchannel("A"),
                                               component_mask(frame.size, kept)))
            frames.append(frame)
            crops.append({"row": row, "column": col, "box": box,
                          "components": len(kept)})
        rows.append(frames)
    REGISTRATION[name] = {"source_crops": crops, "source_size": list(image.size),
                          "columns": columns}
    return rows


def foot_root(image):
    groups = components(ink(image))
    if not groups:
        raise ValueError("Frame sin silueta")
    main = groups[0]
    left, top, right, bottom = main["box"]
    feet = [(a, b) for y, a, b in main["runs"]
            if y >= bottom - max(2, round((bottom - top) * .025))]
    return ((min(a for a, _ in feet) + max(b for _, b in feet)) / 2, bottom)


def hat_width(image):
    """Unidad de escala que no se acorta al doblar las rodillas."""
    box = image.getbbox()
    top = box[1]
    end = top + round((box[3] - top) * .27)
    band = image.crop((0, top, image.width, end))
    data = band.convert("RGBA")
    pixels = data.get_flattened_data() if hasattr(data, "get_flattened_data") else data.getdata()
    mask = Image.frombytes("L", band.size, bytes(
        255 if a and r > 105 and g > 65 and r > 1.13*g and g > 1.14*b else 0
        for r, g, b, a in pixels))
    bb = mask.getbbox()
    if bb is None:
        raise ValueError("No se detectó el sombrero de Yun")
    return bb[2] - bb[0]


def registered_roots(name, rows, use_hat=False):
    """Raíz X común en la cuadrícula AUTORADA, no el centro de cada pose.

    Los pies alternan al correr y no deben arrastrar el lienzo a izquierda/derecha.
    Las cajas adaptativas solo cambian el recorte, nunca la referencia original.
    """
    spec = REGISTRATION[name]
    pitch = spec["source_size"][0] / spec["columns"]
    boxes = {(c["row"], c["column"]): c["box"] for c in spec["source_crops"]}
    offsets = []
    for c, frame in enumerate(rows[0]):
        if use_hat:
            bb = frame.getbbox()
            # El sombrero es una referencia estable en carrera/salto.
            band = frame.crop((0, bb[1], frame.width,
                               bb[1] + max(1, round((bb[3]-bb[1])*.12))))
            hb = band.getbbox()
            x = (hb[0] + hb[2]) / 2
        else:
            x = foot_root(frame)[0]
        offsets.append(boxes[(0, c)][0] + x - c * pitch)
    base = statistics.median(offsets)
    roots = [[(base + c*pitch - boxes[(r, c)][0], foot_root(f)[1])
              for c, f in enumerate(row)] for r, row in enumerate(rows)]
    spec["authored_root_x"] = base
    spec["frame_roots"] = [[list(p) for p in row] for row in roots]
    return roots


def limit_scale(image, root, size, anchor):
    left, top, right, bottom = image.getbbox()
    limits = []
    for extent, room in ((root[0] - left, anchor[0] - 1),
                         (right - root[0], size[0] - anchor[0] - 1),
                         (root[1] - top, anchor[1]),
                         (bottom - root[1], size[1] - anchor[1] - 1)):
        if extent > 0:
            limits.append(room / extent)
    return min(limits)


def place(image, size, anchor, scale, root=None, allow_clip=False):
    box = image.getbbox()
    canvas = Image.new("RGBA", size)
    if box is None:
        return canvas
    root = root or foot_root(image)
    crop = image.crop(box)
    width = max(1, round(crop.width * scale))
    height = max(1, round(crop.height * scale))
    resized = crop.resize((width, height), NEAREST)
    x = round(anchor[0] - (root[0] - box[0]) / crop.width * width)
    y = round(anchor[1] - (root[1] - box[1]) / crop.height * height)
    if not allow_clip and (x < 0 or y < 0 or x + width > size[0] or y + height > size[1]):
        raise ValueError(f"Silueta fuera del lienzo: {size}, {(x, y, width, height)}")
    canvas.alpha_composite(resized, (x, y))
    return canvas


def save(path, image, **details):
    target = ASSETS / path
    if target.resolve().is_relative_to(CONCEPTS.resolve()):
        raise ValueError("Los originales de concepts son de solo lectura")
    target.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGBA").save(target)
    OUTPUTS[path] = {"size": list(image.size), **details}


def atlas(path, rows, cell, columns=None, **details):
    columns = columns or max(map(len, rows))
    image = Image.new("RGBA", (columns * cell[0], len(rows) * cell[1]))
    bounds = []
    for r, row in enumerate(rows):
        for c, frame in enumerate(row):
            assert frame.size == cell
            image.alpha_composite(frame, (c * cell[0], r * cell[1]))
            bounds.append({"row": r, "column": c, "bounds": frame.getbbox()})
    save(path, image, cell=list(cell), counts=list(map(len, rows)),
         frame_bounds=bounds, **details)


def characters():
    definitions = [
        ("yun-idle-six-frames.png", 6, [6], ["idle"]),
        ("yun-run-eight-frames.png", 8, [8], ["run"]),
        ("yun-jump-four-frames.png", 4, [4], ["jump"]),
        ("yun-sword-combo-18-frames.png", 6, [6, 6, 6], ["attack_sword"]),
        ("yun-chi-talisman-hurt-defeat.png", 6, [4, 6, 2, 6],
         ["cast_chi", "talisman", "hurt", "death"]),
    ]
    prepared = []
    for name, columns, counts, states in definitions:
        rows = split_rows(name, columns, counts)
        # Una calibración por HOJA a unidades corporales comunes, nunca por pose.
        # El sombrero mantiene su anchura al flexionar piernas o inclinar el torso.
        reference = rows[0][1] if states == ["jump"] else rows[0][0]
        hats = [hat_width(f) for f in rows[0]] if states in (["idle"], ["run"]) else [hat_width(reference)]
        unit = statistics.median(hats)
        normalizer = 20 / unit
        roots = registered_roots(name, rows, use_hat=states in (["run"], ["jump"]))
        prepared.append((name, rows, states, normalizer, unit, roots))
    # Un único ajuste global de seguridad conserva la misma unidad corporal
    # incluso si el alcance de una espada limita el espacio horizontal.
    shared = min(1., min(limit_scale(frame, root, (64, 64), (32, 56)) / scale
                         for _, rows, _, scale, _, roots in prepared
                         for row, root_row in zip(rows, roots) for frame, root in zip(row, root_row)))
    for name, rows, states, scale, unit, roots in prepared:
        scale *= shared
        converted = [[place(f, (64, 64), (32, 56), scale, root) for f, root in zip(row, root_row)]
                     for row, root_row in zip(rows, roots)]
        REGISTRATION[name].update(source_hat_width=unit, scale=scale,
                                  shared_hat_width=20 * shared, anchor=[32, 56])
        if states == ["jump"]:
            # Fuente: preparación, ascenso, ápice, caída/aterrizaje.
            converted = [[converted[0][i] for i in (1, 2, 3, 0)]]
        if states == ["attack_sword"]:
            converted = [[f for row in converted for f in row]]
        for state, row in zip(states, converted):
            atlas(f"sprites/player/yun/{state}.png", [row], (64, 64),
                  source=name, anchor=[32, 56], common_hat_width=20 * shared)
    for name, size, anchor, columns, counts, target_height, folder in (
        ("lancer", (64, 64), (32, 56), 8, [6, 8, 8, 2, 6], 44, "enemies"),
        ("archer", (64, 64), (32, 56), 8, [6, 8, 8, 2, 6], 44, "enemies"),
        ("shield_guard", (64, 64), (32, 56), 8, [6, 8, 8, 2, 6], 48, "enemies"),
        ("mei", (80, 80), (40, 72), 12, [6, 8, 12, 2, 8], 56, "bosses"),
        ("shen", (80, 80), (40, 72), 12, [6, 8, 12, 2, 8], 64, "bosses"),
        ("bao", (80, 80), (40, 72), 12, [6, 8, 12, 2, 8], 64, "bosses"),
    ):
        rows = split_rows(name + ".png", columns, counts)
        roots = registered_roots(name + ".png", rows)
        bb = rows[0][0].getbbox()
        scale = min(target_height / (bb[3] - bb[1]),
                    min(limit_scale(f, root, size, anchor) for row, rr in zip(rows, roots)
                        for f, root in zip(row, rr)))
        converted = [[place(f, size, anchor, scale, root) for f, root in zip(row, rr)]
                     for row, rr in zip(rows, roots)]
        atlas(f"sprites/{folder}/{name}.png", converted, size, columns,
              source=name + ".png", anchor=list(anchor), scale=scale)


def talismans():
    row = split_rows("talisman_pickups.png", 4, [4])[0]
    frames = []
    for name, image in zip(("rabbit", "ox", "rooster", "dragon"), row):
        bb = image.getbbox()
        root = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
        scale = min(22 / (bb[2] - bb[0]), 22 / (bb[3] - bb[1]))
        frame = place(image, (24, 24), (12, 12), scale, root)
        frames.append(frame)
        save(f"ui/talisman_{name}.png", frame, source="talisman_pickups.png")
    atlas("sprites/props/talisman_pickups.png", [frames], (24, 24),
          source="talisman_pickups.png", order=["rabbit", "ox", "rooster", "dragon"])


def effects():
    rows = split_rows("combat-vfx-sheet.png", 6, [6, 6, 6, 6, 4], key="black", adaptive=False)
    for row, path, size, anchor in zip(rows,
        ("effects/sword_slash", "effects/dragon_flame", "effects/ox_impact",
         "effects/rooster_aura", "projectiles/chi_bolt"),
        ((64, 64), (96, 48), (96, 64), (64, 96), (16, 16)),
        ((0, 44), (0, 36), (48, 56), (32, 88), (8, 8))):
        boxes = [f.getbbox() for f in row]
        union = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                 max(b[2] for b in boxes), max(b[3] for b in boxes))
        if path.endswith("chi_bolt"):
            root = (114.5, 114.5)
        else:
            root = (union[0] if anchor[0] == 0 else (union[0] + union[2]) / 2, union[3])
        # Un píxel de margen salvo los emisores situados exactamente en x=0.
        limits = []
        for f in row:
            l, t, r, b = f.getbbox()
            if root[0] > l: limits.append(max(1, anchor[0] - 1) / (root[0] - l))
            if r > root[0]: limits.append((size[0] - anchor[0] - 1) / (r - root[0]))
            if root[1] > t: limits.append(anchor[1] / (root[1] - t))
            if b > root[1]: limits.append((size[1] - anchor[1] - 1) / (b - root[1]))
        scale = min(limits)
        atlas(f"sprites/{path}.png", [[place(f, size, anchor, scale, root) for f in row]],
              size, source="combat-vfx-sheet.png", anchor=list(anchor))

    # La hoja no incluye Conejo dedicado: reutilizar las cintas mint de viento.
    # Giro de 90°: el pivote queda a la derecha y la estela se extiende hacia atrás.
    # No activa levitación ni el Talismán del Gallo; solo anima el dash ya existente.
    with Image.open(ASSETS / "sprites/effects/rooster_aura.png") as wind:
        rabbit = [wind.crop((i * 64, 0, (i + 1) * 64, 96))
                  .transpose(Image.Transpose.ROTATE_90) for i in range(6)]
    atlas("sprites/effects/rabbit_trail.png", [rabbit], (96, 64),
          source="combat-vfx-sheet.png", source_row=4, anchor=[88, 32],
          transform="mint wind ribbons rotated 90 degrees; horizontal rabbit dash")


def props():
    image = source("props-traps-sheet.png")
    # Recompone un tallo con material auténtico, sin estirar el grupo ancho.
    material = image.crop((173, 75, 209, 155)).resize((12, 27), NEAREST)
    cap = image.crop((173, 18, 209, 74)).resize((12, 19), NEAREST)
    bamboo = []
    for index, height in enumerate((88, 88, 52, 20)):
        frame = Image.new("RGBA", (32, 96))
        top = 96 - height
        for y in range(top, 96, material.height):
            strip = material.crop((0, 0, 12, min(material.height, 96 - y)))
            frame.alpha_composite(strip, (10, y))
        if index == 0:
            frame.alpha_composite(cap, (10, 8))
            leaf = image.crop((216, 32, 284, 93))
            leaf = leaf.resize((16, 14), NEAREST)
            frame.alpha_composite(leaf, (16, 27))
            frame.alpha_composite(leaf.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (0, 55))
        else:
            # Fibras rotas de la pose correspondiente, no una grieta dibujada.
            c = index * 362
            patch = image.crop((c + 166, 110 if index == 3 else 65,
                                c + 218, 164 if index == 3 else 119))
            patch = patch.resize((16, 17), NEAREST)
            frame.alpha_composite(patch, (8, top))
        bamboo.append(frame)
    atlas("sprites/props/bamboo.png", [bamboo], (32, 96), anchor=[16, 96],
          source="props-traps-sheet.png", composition="vertical original-material stalk")

    walls = []
    for col in (0, 1):
        frame = Image.new("RGBA", (64, 128))
        dx = col * 362
        stone = image.crop((77 + dx, 322, 288 + dx, 467))
        stone = stone.resize((64, round(stone.height * 64 / stone.width)), NEAREST)
        for y in range(0, 128, stone.height):
            frame.alpha_composite(stone.crop((0, 0, 64, min(stone.height, 128-y))), (0, y))
        for box, y in (((64+dx, 257, 302+dx, 321), 0),
                       ((64+dx, 470, 302+dx, 514), 116)):
            part = image.crop(box)
            part = part.resize((64, round(part.height * 64 / part.width)), NEAREST)
            frame.alpha_composite(part, (0, y))
        walls.append(frame)
    rubble = image.crop((744, 351, 1068, 516))
    bb = rubble.getbbox()
    walls.append(place(rubble, (64, 128), (32, 128), 62 / (bb[2] - bb[0])))
    atlas("sprites/props/cracked_wall.png", [walls], (64, 128), anchor=[32, 128],
          source="props-traps-sheet.png", composition="stacked unwarped stone blocks")

    # Filas manuales: sus alturas NO siguen una cuadrícula 4x5.
    for path, band, size, anchor in (
        ("traps/spikes", (520, 682), (32, 32), (16, 32)),
        ("traps/arrow_launcher", (696, 887), (32, 32), (16, 16)),
    ):
        row = [image.crop((362*c, band[0], 362*(c+1), band[1])) for c in range(4)]
        if "launcher" in path:
            # Proyectil separado: nunca se hornea otra flecha en el mecanismo.
            row[2].paste((0, 0, 0, 0), (226, 0, 362, row[2].height))
        boxes = [f.getbbox() for f in row]
        scale = min(min((size[0]-2)/(b[2]-b[0]), (size[1]-2)/(b[3]-b[1])) for b in boxes)
        frames = []
        for f, b in zip(row, boxes):
            root = ((b[0]+b[2])/2, b[3] if anchor[1] == 32 else (b[1]+b[3])/2)
            frames.append(place(f, size, anchor, scale, root))
        atlas(f"sprites/{path}.png", [frames], size, source="props-traps-sheet.png")
    arrow = image.crop((951, 787, 1081, 818))
    bb = arrow.getbbox()
    arrow = place(arrow, (16, 8), (8, 4), min(14/(bb[2]-bb[0]), 6/(bb[3]-bb[1])),
                  ((bb[0]+bb[2])/2, (bb[1]+bb[3])/2))
    save("sprites/projectiles/arrow.png", arrow, source="props-traps-sheet.png")

    platforms = []
    for c in range(4):
        slab = image.crop((362*c + 12, 946, 362*(c+1) - 12, 1086))
        # Registra la superficie en y=0; la celda de 16 px no reserva espacio
        # para toda la caída de escombros del concepto original.
        scaled = slab.resize((64, round(slab.height * 64 / slab.width)), NEAREST)
        frame = Image.new("RGBA", (64, 16))
        frame.alpha_composite(scaled.crop((0, 0, 64, 16)))
        platforms.append(frame)
    atlas("sprites/traps/crumbling_platform.png", [platforms], (64, 16),
          source="props-traps-sheet.png", anchor=[32, 0])


def tiger():
    destination = ASSETS / "sprites/bosses/spirit_tiger.png"
    original = ASSETS / "sources/spirit_tiger.original.png"
    original.parent.mkdir(parents=True, exist_ok=True)
    if not original.exists():
        shutil.copy2(destination, original)
    with Image.open(original) as sheet:
        if sheet.size != (3072, 1536):
            raise ValueError("El atlas preparado del Tigre debe medir 3072x1536")
        rows = []
        for r, count in enumerate((6, 8, 12, 12, 8, 6, 12, 12)):
            row = []
            for c in range(count):
                frame = clean_background(sheet.crop((c*256, r*192, (c+1)*256, (r+1)*192)))
                grounded = (r in (0, 1, 2, 3, 5) or (r == 4 and c in (0, 1, 5, 6, 7))
                            or (r == 6 and c >= 4) or (r == 7 and c < 5))
                if grounded and frame.getbbox():
                    shift = 176 - frame.getbbox()[3]
                    aligned = Image.new("RGBA", TIGER_FRAME)
                    aligned.alpha_composite(frame, (0, shift))
                    frame = aligned
                if r == 7 and c == 11:
                    frame = row[-1].copy()
                row.append(frame)
            rows.append(row)
    atlas("sprites/bosses/spirit_tiger.png", rows, TIGER_FRAME, 12,
          source="sources/spirit_tiger.original.png", anchor=list(TIGER_ANCHOR),
          grounded_rows=[0, 1, 2, 3, 5], death_last_frame="duplicate column 10")
    metadata_path = destination.with_suffix(".json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata.update(background="transparent RGBA", death_last_frame_empty=False,
                    occupied_cells=76, empty_cells=20, body=[84, 40, 88, 136],
                    hurtbox=[76, 36, 104, 140], core_right=[124, 82, 32, 36],
                    core_left=[100, 82, 32, 36], chest_multiplier=1.5,
                    preparation="RGBA key; grounded baseline 176; terminal death frame held")
    metadata["frame_bounds"] = OUTPUTS["sprites/bosses/spirit_tiger.png"]["frame_bounds"]
    metadata["frame_bounds_format"] = "left, top, right, bottom (exclusive)"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def background():
    with Image.open(ASSETS / "backgrounds/forest/forest-background.png") as original:
        half = original.convert("RGBA").resize((FOREST_PANORAMA_SIZE[0] // 2, 360), NEAREST)
    # El espejo garantiza continuidad exacta sin fundidos ni nuevos colores.
    panorama = Image.new("RGBA", FOREST_PANORAMA_SIZE)
    panorama.alpha_composite(half)
    panorama.alpha_composite(half.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (half.width, 0))
    save("backgrounds/forest/panorama.png", panorama,
         source="backgrounds/forest/forest-background.png", loop="original + horizontal mirror")


def concept_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(CONCEPTS.iterdir())
            if p.is_file()}


def check(manifest):
    if concept_hashes() != manifest["concepts_sha256"]:
        raise ValueError("Los originales de concepts difieren de los registrados")
    for path, spec in manifest["outputs"].items():
        with Image.open(ASSETS / path) as image:
            if image.mode != "RGBA" or list(image.size) != spec["size"]:
                raise ValueError(f"Modo o dimensiones incorrectos: {path}")
            alpha = image.getchannel("A")
            if "backgrounds/" not in path and alpha.getextrema()[0] != 0:
                raise ValueError(f"Falta transparencia: {path}")
    with Image.open(ASSETS / "sprites/bosses/spirit_tiger.png") as image:
        for r, count in ((0, 6), (1, 8), (2, 12), (3, 12), (5, 6)):
            for c in range(count):
                if image.crop((c*256, r*192, (c+1)*256, (r+1)*192)).getbbox()[3] != 176:
                    raise ValueError(f"Baseline Tigre: {r}, {c}")
        if image.crop((2816, 1344, 3072, 1536)).tobytes() != image.crop((2560, 1344, 2816, 1536)).tobytes():
            raise ValueError("La muerte final debe sostener el último frame")
    print(f"OK: {len(manifest['outputs'])} PNG RGBA, tamaños y registro; concepts intacto.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Solo verificar las exportaciones existentes")
    args = parser.parse_args()
    if args.check:
        check(json.loads(MANIFEST.read_text(encoding="utf-8")))
        return
    before = concept_hashes()
    for operation in (characters, talismans, effects, props, tiger, background):
        print(operation.__name__, flush=True)
        operation()
    if concept_hashes() != before:
        raise RuntimeError("Se modificó un original")
    manifest = {"resampling": "Image.NEAREST", "concepts_sha256": before,
                "registration": REGISTRATION, "outputs": OUTPUTS,
                "unavailable": ["yun.dash", "fx.hit", "projectile.wave",
                                "prop.checkpoint", "tiles", "separated parallax layers"]}
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    check(manifest)


if __name__ == "__main__":
    main()
