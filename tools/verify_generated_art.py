"""Checks the prepared PNG contract; artistic review remains a separate step."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/yun-art-production'


def main():
    specs = json.loads((ROOT / 'assets/art-specs.json').read_text(encoding='utf-8'))
    results = []
    for spec in specs:
        path = ROOT / 'assets' / spec['path']
        image = Image.open(path)
        assert image.format == 'PNG' and image.mode == 'RGBA', path
        assert list(image.size) == spec['size'], (path, image.size)
        alpha = image.getchannel('A')
        solid = spec.get('opaque') or spec.get('atlas') or spec['id'].endswith('_fill')
        assert alpha.getextrema()[1] == 255, path
        if not solid:
            assert alpha.getextrema()[0] == 0, path
        frames = []
        if spec.get('count'):
            fw, fh = spec['frame']
            assert image.size == (fw * spec['count'], fh)
            for index in range(spec['count']):
                frame = image.crop((index * fw, 0, (index + 1) * fw, fh))
                assert frame.getbbox(), (path, index)
                frames.append(frame)
            assert len({f.tobytes() for f in frames}) == spec['count'], path
        if spec['id'] == 'dash':
            assert all(f.getbbox()[3] == 56 for f in frames)
        if spec['id'] == 'checkpoint':
            assert all(f.getbbox()[3] == 64 for f in frames)
            fixtures = []
            for frame in frames:
                fixture = frame.copy()
                # Exclude only the flame opening from the fixture comparison.
                fixture.paste((0, 0, 0, 0), (21, 25, 28, 37))
                fixtures.append(fixture.tobytes())
            assert len(set(fixtures)) == 1, 'Checkpoint fixture moves'
        if spec['id'] == 'ground_wave':
            assert all(f.getbbox()[3] == 32 for f in frames)
        if spec['id'] == 'rabbit_trail':
            assert all(f.getbbox()[2] <= 89 for f in frames)
        if spec['id'] in ('chi_frame', 'boss_bar_frame'):
            assert alpha.crop((2, 2, image.width - 2, image.height - 2)).getbbox() is None
        if spec.get('layer'):
            assert image.crop((0, 0, 1, image.height)).tobytes() == image.crop((image.width - 1, 0, image.width, image.height)).tobytes()
            assert image.crop((image.width // 2 - 1, 0, image.width // 2, image.height)).tobytes() == image.crop((image.width // 2, 0, image.width // 2 + 1, image.height)).tobytes()
        results.append(dict(path=spec['path'], dimensions=list(image.size),
                            alpha_extrema=list(alpha.getextrema()), frames=len(frames) or 1,
                            frame_bounds=[f.getbbox() for f in frames],
                            seam_checked=bool(spec.get('layer')), contract='passed'))
    full = Image.open(ROOT / 'assets/ui/health_full.png').getchannel('A')
    empty = Image.open(ROOT / 'assets/ui/health_empty.png').getchannel('A')
    assert ImageChops.difference(full, empty).getbbox() is None
    assert not (ROOT / 'assets/backgrounds/forest/sky.png').exists(), 'Forest candidate activated'
    legacy = json.loads((ROOT / 'assets/processed_manifest.json').read_text(encoding='utf-8'))
    for name, digest in legacy['concepts_sha256'].items():
        assert hashlib.sha256((ROOT / 'assets/concepts' / name).read_bytes()).hexdigest() == digest, name
    report = dict(png_count=len(results), dimensions='passed', transparency='passed',
                  alignment='passed', distinct_frames='passed',
                  health_silhouette='identical', checkpoint_fixture='identical',
                  forest_sky='candidate only; not activated', concepts='unchanged', results=results)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'results'}))


if __name__ == '__main__':
    main()
