# -*- mode: python ; coding: utf-8 -*-
import os
from pathlib import Path
import sys

ROOT = Path(SPECPATH).resolve()
sys.path.insert(0, str(ROOT))
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from assets_loader import AUDIO_CATALOG, CATALOG
from opening import SHOTS


assets = ROOT / "assets"
asset_paths = {
    assets / spec.path
    for key, spec in CATALOG.items()
    if key != "bg.forest.candidate"
    and not key.startswith("bg.temple.")
    and key != "tiles.temple"
}
asset_paths.update(assets / path for key, path in AUDIO_CATALOG.items() if key != "music.temple")
asset_paths.add(assets / "audio/music/forest_ambience.wav")
if not (assets / CATALOG["bg.forest.panorama"].path).is_file():
    asset_paths.add(assets / "backgrounds/forest/forest-background.png")
for extension in ("*.ttf", "*.otf"):
    asset_paths.update((assets / "fonts").glob(extension))

opening_frames = [ROOT / "animacion" / shot.file for shot in SHOTS]
missing = [path.name for path in opening_frames if not path.is_file()]
if missing:
    raise SystemExit("Faltan imágenes de la introducción: " + ", ".join(missing))

files = sorted(path for path in asset_paths if path.is_file()) + opening_frames
datas = [(str(path), path.parent.relative_to(ROOT).as_posix()) for path in files]

analysis = Analysis([str(ROOT / "main.py")], pathex=[str(ROOT)], datas=datas,
                    excludes=["art_review"])
archive = PYZ(analysis.pure)
exe = EXE(archive, analysis.scripts, analysis.binaries, analysis.datas, [],
          name="Yun", console=False, upx=False, icon=str(assets / "ui/yun_icon.ico"))
