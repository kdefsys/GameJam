"""Crop/nearest-neighbor preparation and review of individually generated art.

Does not draw replacement artwork. Source PNGs and prompts are kept in artifacts.
Run with system Python (Pillow): python tools/prepare_generated_art.py
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import shutil

from PIL import Image, ImageChops, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/yun-art-production'
NEAREST = Image.Resampling.NEAREST


def crop_visible(image, threshold=160):
    box = image.getchannel('A').point(lambda a: 255 if a >= threshold else 0).getbbox()
    if box is None:
        raise ValueError('Empty generated image')
    return image.crop(box), list(box)


def fit(image, size, cover=False):
    scale = (max if cover else min)(size[0] / image.width, size[1] / image.height)
    image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), NEAREST)
    canvas = Image.new('RGBA', size)
    canvas.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return canvas


def prepare_sheet(image, spec):
    count = spec['count']
    fw, fh = spec['frame']
    crops, boxes = [], []
    for i in range(count):
        cell = image.crop((round(i * image.width / count), 0, round((i + 1) * image.width / count), image.height))
        crop, box = crop_visible(cell)
        crops.append(crop)
        boxes.append(box)
    name = spec['id']
    if name == 'dash':
        # Shared scale preserves head/hat size between poses; lower foot at y=55.
        scale = min(52 / max(c.height for c in crops), 60 / max(c.width for c in crops))
    elif name == 'checkpoint':
        scale = min(62 / max(c.height for c in crops), 42 / max(c.width for c in crops))
    elif name == 'rabbit_trail':
        # Leave room behind the right-hand pivot; never spill into an adjacent cell.
        scale = min(84 / max(c.width for c in crops), 56 / max(c.height for c in crops))
    elif name == 'forest_story':
        # Keep original narrative prop sizes and placement in the 96px cells.
        targets = [(56, 27, 4, 46), (34, 24, 12, 46), (30, 32, 14, 46), (91, 44, 1, 47)]
        sheet = Image.new('RGBA', tuple(spec['size']))
        for i, (crop, (w, h, x, baseline)) in enumerate(zip(crops, targets)):
            scale = min(w / crop.width, h / crop.height)
            small = crop.resize((max(1, round(crop.width * scale)), max(1, round(crop.height * scale))), NEAREST)
            sheet.paste(small, (i * fw + x, baseline - small.height))
        return sheet, boxes
    elif name == 'digits':
        sheet = Image.new('RGBA', tuple(spec['size']))
        for i, crop in enumerate(crops):
            small = fit(crop, (6, 7))
            sheet.paste(small, (i * 8 + 1, 0))
        return sheet, boxes
    else:
        # Single scale across all frames: an impact must expand then disappear.
        scale = min((fw - 4) / max(c.width for c in crops), (fh - 4) / max(c.height for c in crops))
    sheet = Image.new('RGBA', tuple(spec['size']))
    for i, crop in enumerate(crops):
        small = crop.resize((max(1, round(crop.width * scale)), max(1, round(crop.height * scale))), NEAREST)
        x = (fw - small.width) // 2
        y = (fh - small.height) // 2
        if name == 'dash':
            y = 56 - small.height
        elif name == 'checkpoint':
            y = 64 - small.height
        elif name == 'ground_wave':
            y = 32 - small.height
        elif name == 'rabbit_trail':
            x = 89 - small.width
            y = 32 - small.height // 2
        sheet.paste(small, (i * fw + x, y))
    if name == 'checkpoint':
        # Assemble the generated flame crops into ONE unchanged generated fixture.
        base = sheet.crop((0, 0, fw, fh))
        window = (21, 25, 28, 37)
        for i in range(1, count):
            flame = sheet.crop((i * fw + window[0], window[1], i * fw + window[2], window[3]))
            fixed = base.copy()
            fixed.paste(flame, window[:2])
            sheet.paste(fixed, (i * fw, 0))
    return sheet, boxes


def prepare_bar(image, size, is_frame):
    crop, box = crop_visible(image)
    w, h = size
    if is_frame:
        # Crop/scale original gold border, retaining an exact transparent opening.
        scaled = fit(crop, size, cover=True)
        result = Image.new('RGBA', size)
        result.paste(scaled.crop((0, 0, w, 2)), (0, 0))
        result.paste(scaled.crop((0, h - 2, w, h)), (0, h - 2))
        left = fit(crop.crop((0, 0, max(1, round(crop.height * .15)), crop.height)), (2, h), cover=True)
        right = fit(crop.crop((crop.width - max(1, round(crop.height * .15)), 0, crop.width, crop.height)), (2, h), cover=True)
        result.paste(left, (0, 0))
        result.paste(right, (w - 2, 0))
    else:
        # Find the actual strip instead of retaining stray generated glow pixels.
        alpha = crop.getchannel('A')
        rows = [y for y in range(crop.height) if sum(v > 160 for v in alpha.crop((0, y, crop.width, y + 1)).tobytes()) > crop.width * .85]
        if rows:
            crop = crop.crop((0, min(rows), crop.width, max(rows) + 1))
        result = fit(crop, size, cover=True)
        # A croppable fill samples opaque material, without transparent end caps.
        result.putalpha(255)
    return result, [box]


def prepare(spec):
    name = spec['id']
    source = Path(spec['source'])
    raw = OUT / 'raw' / (name + '.png')
    raw.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() != raw.resolve():
        shutil.copy2(source, raw)
    image = Image.open(raw).convert('RGBA')
    boxes = []
    size = tuple(spec['size'])
    if spec.get('count'):
        final, boxes = prepare_sheet(image, spec)
    elif name in ('chi_frame', 'boss_bar_frame', 'chi_fill', 'boss_bar_fill'):
        final, boxes = prepare_bar(image, size, name.endswith('frame'))
    elif spec.get('atlas'):
        # Remove the generator's separator strokes BEFORE constructing native cells.
        final = Image.new('RGBA', size)
        for row in range(16):
            for col in range(16):
                left, top = round(col * image.width / 16), round(row * image.height / 16)
                right, bottom = round((col + 1) * image.width / 16), round((row + 1) * image.height / 16)
                inset = max(1, round(min(right - left, bottom - top) * .045))
                tile = image.crop((left + inset, top + inset, right - inset, bottom - inset))
                final.paste(fit(tile, (16, 16), cover=True), (col * 16, row * 16))
        final.putalpha(255)
    elif spec.get('opaque') or spec.get('layer'):
        final = fit(image, size, cover=True)
        if spec.get('layer'):
            # Mirror closure uses generated pixels only; both wrap edges identical.
            half = final.crop((0, 0, size[0] // 2, size[1]))
            final.paste(ImageOps.mirror(half), (size[0] // 2, 0))
        if spec.get('opaque') or spec.get('atlas'):
            final.putalpha(255)
    else:
        crop, box = crop_visible(image)
        boxes = [box]
        padding = 1 if name not in ('forest_cover', 'leaf', 'ember', 'petal') else 0
        small = fit(crop, (size[0] - padding * 2, size[1] - padding * 2))
        final = Image.new('RGBA', size)
        final.paste(small, (padding, padding))
    # Hard alpha for pixel art silhouettes. Generated wind retains discrete alpha.
    if not spec.get('opaque') and not spec.get('layer') and not spec.get('atlas'):
        alpha = final.getchannel('A')
        if name in ('rabbit_trail', 'hit_spark', 'ground_wave'):
            alpha = alpha.point(lambda a: 0 if a < 96 else min(255, round(a / 51) * 51))
        else:
            alpha = alpha.point(lambda a: 255 if a >= 160 else 0)
        final.putalpha(alpha)
    if spec.get('layer'):
        # Discard nearly invisible RGB debris from generated alpha extraction.
        final.putalpha(final.getchannel('A').point(lambda a: 0 if a < 16 else (255 if a >= 240 else a)))
    visible = final.getchannel('A').point(lambda a: 255 if a else 0)
    final = Image.composite(final, Image.new('RGBA', final.size), visible)
    target = ROOT / 'assets' / spec['path']
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = OUT / 'originals' / spec['path']
    if name in ('forest_tiles', 'forest_cover', 'forest_story', 'forest_outro', 'rabbit_trail') and target.exists() and not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup)
    final.save(target)
    frame_bounds = []
    if spec.get('frame'):
        fw, fh = spec['frame']
        frame_bounds = [dict(row=0, column=i, bounds=final.crop((i * fw, 0, (i + 1) * fw, fh)).getbbox()) for i in range(spec['count'])]
    return dict(id=name, path=spec['path'], size=list(final.size), source=str(raw.relative_to(ROOT)),
                source_size=list(image.size), crops=boxes, frame=spec.get('frame'), count=spec.get('count', 1),
                frame_bounds=frame_bounds,
                sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                alpha_extrema=list(final.getchannel('A').getextrema()),
                method='crop + uniform nearest-neighbor; generated pixels only',
                mirrored_repeat=bool(spec.get('layer')), status=spec.get('review_status', 'prepared; awaiting visual review'))


def gallery(records):
    panorama = Image.open(ROOT / 'assets/backgrounds/forest/panorama.png').convert('RGBA')
    rows = []
    cards = []
    for item in records:
        im = Image.open(ROOT / 'assets' / item['path']).convert('RGBA')
        fw, fh = item['frame'] or im.size
        count = item['count']
        if item['frame']:
            tiles = [im.crop((i * fw, 0, (i + 1) * fw, fh)) for i in range(count)]
        else:
            tiles = [im]
        factor = max(1, min(5, 110 // fh, 920 // max(1, im.width))) if fh < 160 else 1
        preview = im.resize((im.width * factor, im.height * factor), NEAREST)
        if preview.width > 920 or preview.height > 210:
            preview.thumbnail((920, 210), NEAREST)
        rowheight = max(100, preview.height + 36)
        for backdrop in ('neutral', 'forest'):
            canvas = Image.new('RGBA', (1000, rowheight), (43, 47, 53, 255))
            if backdrop == 'forest':
                bg = panorama.crop((0, 130, min(panorama.width, 1000), min(panorama.height, 130 + rowheight)))
                canvas.paste(bg, (0, 30))
            ImageDraw.Draw(canvas).text((12, 9), item['path'], fill=(243, 224, 177))
            canvas.alpha_composite(preview, (20, 32))
            rows.append((backdrop, canvas))
        rel = '../../assets/' + item['path']
        if item['frame'] and count > 1:
            display = f'<div class="anim" style="width:{fw}px;height:{fh}px;background-image:url({rel});--w:{im.width}px;--n:{count};background-size:{im.width}px {fh}px"></div>'
        else:
            display = f'<img src="{rel}" alt="{html.escape(item["id"])}">'
        cards.append(f'<article><h2>{html.escape(item["path"])}</h2><p>{im.width} × {im.height} · {count} frame(s)</p><div class="samples"><div>{display}</div><div class="forest">{display}</div></div><img class="sheet" src="{rel}" alt="Hoja completa"></article>')
        if count > 1 and item['frame']:
            gif = []
            for tile in tiles:
                panel = Image.new('RGBA', tile.size, (43, 47, 53, 255))
                panel.alpha_composite(tile)
                gif.append(panel.convert('RGB').resize((fw * 4, fh * 4), NEAREST))
            gif[0].save(OUT / (item['id'] + '.gif'), save_all=True, append_images=gif[1:], duration=110, loop=0)
    for backdrop in ('neutral', 'forest'):
        panels = [im for kind, im in rows if kind == backdrop]
        # Split large contact sheets to keep all rows visually inspectable.
        for start in range(0, len(panels), 12):
            batch = panels[start:start + 12]
            sheet = Image.new('RGBA', (1000, sum(p.height for p in batch)))
            y = 0
            for panel in batch:
                sheet.paste(panel, (0, y))
                y += panel.height
            sheet.convert('RGB').save(OUT / f'gallery-{backdrop}-{start // 12 + 1}.png')
    css = 'body{background:#171e21;color:#eee5cf;font:15px system-ui;margin:28px}h1{font-size:26px}h2{font-size:15px}article{border:1px solid #596252;padding:16px;margin:18px 0;overflow:auto}img{image-rendering:pixelated;max-width:100%}.sheet{margin-top:20px;min-height:24px;object-fit:contain;object-position:left}.samples{display:flex;gap:18px}.samples>div{min-width:180px;min-height:130px;background:#30343b;display:grid;place-items:center;padding:12px}.samples>div.forest{background-image:url(../../assets/backgrounds/forest/panorama.png);background-position:0 -130px}.samples img{max-height:180px}.anim{image-rendering:pixelated;transform:scale(2);animation:play 0.8s steps(var(--n)) infinite}@keyframes play{to{background-position:calc(-1 * var(--w)) 0}}'
    content = '<!doctype html><html lang="es"><meta charset="utf-8"><title>Yun · revisión de arte</title><style>' + css + '</style><h1>Yun · revisión de sprites y texturas</h1><p>PNG finales, fondo neutro y panorama del juego. Animaciones en bucle. Escalado nearest-neighbor.</p>' + ''.join(cards)
    (OUT / 'gallery.html').write_text(content, encoding='utf-8')


def layer_previews():
    cards = []
    for zone in ('forest', 'temple', 'fortress'):
        sky_path = ROOT / 'assets' / ('candidates/backgrounds/forest/sky.png' if zone == 'forest' else f'backgrounds/{zone}/sky.png')
        sky = Image.open(sky_path).convert('RGBA')
        stack = Image.new('RGBA', (1280, 360))
        stack.paste(sky, (0, 0))
        stack.paste(sky, (640, 0))
        for layer in ('far', 'mid', 'foreground'):
            stack.alpha_composite(Image.open(ROOT / 'assets' / f'backgrounds/{zone}/{layer}.png').convert('RGBA'))
        # Two repeated strips expose both the central and wrap joins.
        repeated = Image.new('RGBA', (2560, 360))
        repeated.paste(stack, (0, 0))
        repeated.paste(stack, (1280, 0))
        name = f'{zone}-layers-repeat.png'
        repeated.save(OUT / name)
        cards.append(f'<article><h2>{zone}: capas apiladas, dos repeticiones</h2><p>{"Candidato sin activar: las capas antiguas del bosque dejan mucho cielo visible." if zone == "forest" else "Cierre por recorte y reflejo de píxeles generados; extremos coincidentes."}</p><img src="{name}" alt="Capas {zone}"></article>')
    page = OUT / 'gallery.html'
    page.write_text(page.read_text(encoding='utf-8') + '<h1>Capas y uniones</h1>' + ''.join(cards), encoding='utf-8')
    detail = Image.new('RGBA', (1024, 560), (43, 47, 53, 255))
    draw = ImageDraw.Draw(detail)
    for row, (label, path, count) in enumerate((('Yun original idle', 'sprites/player/yun/idle.png', 4), ('Yun original run', 'sprites/player/yun/run.png', 4), ('Dash final: sombrero y silueta ajustados', 'sprites/player/yun/dash.png', 4))):
        draw.text((8, row * 180 + 5), label, fill=(243, 224, 177))
        image = Image.open(ROOT / 'assets' / path).convert('RGBA')
        for i in range(count):
            frame = image.crop((i * 64, 0, (i + 1) * 64, 64)).resize((128, 128), NEAREST)
            detail.alpha_composite(frame, (12 + i * 240, row * 180 + 30))
    detail.save(OUT / 'yun-comparison.png')
    page.write_text(page.read_text(encoding='utf-8') + '<article><h2>Comparación del personaje</h2><img src="yun-comparison.png" alt="Comparación de Yun"></article>', encoding='utf-8')


def main():
    specs = json.loads((OUT / 'requests.json').read_text(encoding='utf-8-sig'))
    records = [prepare(spec) for spec in specs]
    # Both health states use the same silhouette; trim to their shared alpha.
    paths = [ROOT / 'assets/ui' / (name + '.png') for name in ('health_full', 'health_empty')]
    if all(p.exists() for p in paths):
        images = [Image.open(p).convert('RGBA') for p in paths]
        mask = ImageChops.darker(*(im.getchannel('A') for im in images))
        for p, im in zip(paths, images):
            im.putalpha(mask)
            im.save(p)
        for record in records:
            if record['id'].startswith('health_'):
                record['sha256'] = hashlib.sha256((ROOT / 'assets' / record['path']).read_bytes()).hexdigest()
    gallery(records)
    layer_previews()
    (OUT / 'manifest.json').write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding='utf-8')
    for manifest_name in ('forest_manifest.json', 'processed_manifest.json'):
        path = ROOT / 'assets' / manifest_name
        manifest = json.loads(path.read_text(encoding='utf-8'))
        for record in records:
            if record['path'] in manifest['outputs']:
                metadata = manifest['outputs'][record['path']]
                metadata.update(size=record['size'], sha256=record['sha256'],
                                art_source=record['source'], art_pipeline='tools/prepare_generated_art.py')
                if record['frame_bounds']:
                    metadata['frame_bounds'] = record['frame_bounds']
                if record['id'] == 'rabbit_trail':
                    metadata.pop('source_row', None)
                    metadata.update(source=record['source'], transform='six generated horizontal jade-wind frames; nearest-neighbor')
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'prepared': len(records), 'gallery': str(OUT / 'gallery.html')}))


if __name__ == '__main__':
    main()
