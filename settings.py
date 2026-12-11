"""Contrato técnico aprobado: todas las distancias son píxeles internos."""
from pathlib import Path
from forest_balance import LEVEL, CAPTAIN

ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / "assets"
INTERNAL_WIDTH, INTERNAL_HEIGHT = 640, 360
INTERNAL_SIZE = (INTERNAL_WIDTH, INTERNAL_HEIGHT)
WINDOW_SIZE = (1280, 720)
# Se prefieren fuentes instaladas con serif; assets/fonts permite distribuirlas.
UI_FONT_FAMILIES = ("cambria", "georgia", "dejavuserif", "liberationserif")
UI_TITLE_FONT_FAMILIES = ("palatinolinotype", "bookantiqua", "georgia", "dejavuserif")
FIXED_DT = 1 / 120
TARGET_FPS = 60
TILE_SIZE = 16
WORLD_WIDTH, WORLD_HEIGHT = LEVEL["width"], 384
BLOCK1_WIDTH = LEVEL["width"]
GROUND_Y = 320
CAMERA_Y = 24

RUN_SPEED = 160.0
GRAVITY = 900.0
MAX_FALL_SPEED = 600.0
JUMP_VELOCITY = -340.0
JUMP_RELEASE_FACTOR = 0.5
COYOTE_TIME = 0.10
JUMP_BUFFER = 0.12
DASH_SPEED = 360.0
DASH_DURATION = 0.16
from progression_balance import EFFECTS
DASH_COOLDOWN = EFFECTS["rabbit"][0]
DASH_INVULNERABILITY = 0.10
RABBIT_VFX_DURATION = .30
RABBIT_VFX_BODY_OFFSET = 20
PLAYER_FRAME = (64, 64)
PLAYER_ANCHOR = (32, 56)
PLAYER_BODY = (22, 22, 20, 34)
PLAYER_HEALTH = 5
DAMAGE_INVULNERABILITY = 0.9
SWORD_DAMAGE = (18, 18, 30)
SWORD_DURATION = (0.20, 0.20, 0.30)
SWORD_ACTIVE = (0.30, 0.65)
SWORD_BUFFER = 0.15
CHI_MAX = 100.0
CHI_COST = 6.0
CHI_DAMAGE = 10
CHI_INTERVAL = 0.20
CHI_SPEED = 420.0
CHI_LIFETIME = 1.5
CHI_REGEN = 12.0
CHI_REGEN_DELAY = 1.2
SWORD_CHI_GAIN = 3.0
REFLECT_CHI_GAIN = 8.0
REFLECT_DAMAGE = 30
REFLECT_SPEED = 360.0
GUARDIAN_HEALTH = CAPTAIN["health"]  # alias histórico; balance en forest_balance.py
HITSTOP = .025
FINISHER_HITSTOP = .060
TALISMAN_ORDER = ("rabbit", "ox", "rooster", "dragon")
# Reservados para los bloques siguientes; no activan poderes en el Bloque 1.
TALISMAN_SETTINGS = {
    "rabbit": dict(cost=15, cooldown=1.5, speed=800, duration=0.22, invulnerability=0.10),
    "ox": dict(cost=25, cooldown=3.0, damage=80, windup=0.15, active=0.10,
               recovery=0.25, fall_speed=500),
    "rooster": dict(cost=20, cooldown=2.5, impulse=-400, glide=0.60, fall_cap=40),
    "dragon": dict(cost=35, cooldown=4.5, damage=120, duration=0.30, reach=96),
}
TRAP_SETTINGS = {
    "spikes": dict(warning=0.5, active=0.8, rest=1.2),
    "launcher": dict(warning=0.6, interval=0.18, rest=1.4, speed=260),
    "platform": dict(delay=0.7, respawn=3.0),
}
TIGER_ATLAS = "sprites/bosses/spirit_tiger_redraw.png"
TIGER_ANIMATIONS = (("idle", 0, 6), ("walk", 1, 8), ("claw", 2, 12),
                    ("breath", 3, 12), ("leap", 4, 8), ("stagger", 5, 6),
                    ("appear", 6, 12), ("death", 7, 12))
TIGER_FRAME = (256, 192)
TIGER_ANCHOR = (128, 176)
TIGER_BODY = (84, 40, 88, 136)
TIGER_HURTBOX = (76, 36, 104, 140)
TIGER_CORE = (124, 82, 32, 36)
TIGER_CORE_LEFT = (TIGER_FRAME[0] - TIGER_CORE[0] - TIGER_CORE[2], *TIGER_CORE[1:])
FOREST_PANORAMA_SIZE = (2160, 360)
COLORS = dict(ink=(22, 32, 39), jade=(88, 231, 181), gold=(245, 202, 112),
              text=(238, 235, 213), red=(237, 99, 100))
