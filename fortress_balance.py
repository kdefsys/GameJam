"""Balance and route layout for the final fortress level."""
from copy import deepcopy
import market_balance as market


THRONE_X = 8896
LIAN_X = THRONE_X - 208

LEVEL = dict(
    width=10880,
    exit_x=10768,
    intro_seconds=5.0,
    exit_delay=0.0,
    checkpoint_x=3520,
    throne_checkpoint_x=7200,
    puzzle_gate_x=6960,
    throne_trigger_x=8048,
    throne_x=THRONE_X,
    boss_x=8224,
    arena_left=7824,
    arena_right=9008,
    prison_gate_x=9200,
    lian_x=LIAN_X,
)
INTRO = "La fortaleza está en alerta. Supera sus plataformas y activa los sellos en el orden de la inscripción."
STAGES = (
    (0, 2048, (0, 35), "LA ESCALINATA IMPERIAL"),
    (2048, 4096, (35, 75), "GALERÍA DE GUARDIA"),
    (4096, 6960, (75, 120), "LOS TRES SELLOS"),
    (6960, 8048, (120, 135), "ANTE EL TRONO"),
    (8048, 9200, (135, 175), "EL TIGRE ESPIRITUAL"),
    (9200, 10880, (175, 195), "LA HUIDA"),
)

COMMON, SOLDIER, ARCHER = (deepcopy(getattr(market, name))
                           for name in ("COMMON", "SOLDIER", "ARCHER"))
COMMON.update(max_attackers=2, attack_stagger=.32, squad_cooldown=.18,
              arrow_speed=330.0)
SOLDIER.update(speed=106, windup=.50, recovery=.56, aggression=1.08)
ARCHER.update(detect=460, windup=.70, recovery=.82, aim_lock=.24,
              retreat_speed=116, aggression=1.05)

DRAGON_KNIGHT = deepcopy(market.DRAGON_KNIGHT)
DRAGON_KNIGHT.update(health=120, speed=94, windup=.70, recovery=.80)

ENCOUNTERS = (
    ("lancer", (960, 320), "fort.entry"),
    ("archer", (1248, 272), "fort.entry"),
    ("shield_guard", (1888, 320), "fort.stairs"),
    ("dragon_knight", (2048, 320), "fort.stairs"),
    ("archer", (2384, 256), "fort.gallery"),
    ("lancer", (2960, 320), "fort.gallery"),
    ("shield_guard", (3280, 320), "fort.gallery"),
    ("dragon_knight", (3920, 320), "fort.rampart"),
    ("archer", (4160, 256), "fort.rampart"),
    ("lancer", (4688, 320), "fort.rampart"),
    ("shield_guard", (5312, 320), "fort.seals"),
    ("archer", (5568, 240), "fort.seals"),
    ("dragon_knight", (6048, 320), "fort.seals"),
    ("lancer", (6416, 320), "fort.seals"),
)

BAMBOO_FEET = ()
GAPS = ((704, 800), (1664, 1760), (2704, 2800), (3664, 3776),
        (4544, 4656), (5680, 5792), (6448, 6560), (10016, 10112))
PLATFORMS = (
    (608, 272, 192, 16), (960, 240, 176, 16), (1392, 272, 208, 16),
    (1792, 272, 192, 16), (2144, 240, 176, 16), (2464, 272, 192, 16),
    (2816, 272, 224, 16), (3168, 240, 176, 16), (3488, 272, 192, 16),
    (3824, 272, 208, 16), (4144, 240, 192, 16), (4496, 272, 208, 16),
    (4816, 240, 192, 16), (5168, 272, 208, 16), (5504, 240, 192, 16),
    (5840, 272, 208, 16), (6208, 240, 192, 16), (6576, 272, 192, 16),
    (7008, 272, 224, 16), (7424, 256, 224, 16),
    (9680, 272, 224, 16), (10096, 256, 208, 16),
)
COVERS = (
    (2240, 272, 32, 48), (4384, 272, 32, 48),
    (6048, 272, 32, 48), (7040, 272, 32, 48),
)
CHECKPOINTS = (3520, 7200)
SUPPLIES_HEALTH = 2
SUPPLIES_CHI = 30
MATERIAL_PICKUPS = (
    ("fortress.fiber", "bamboo_fiber", 2, (1584, 320)),
    ("fortress.jade", "jade_dust", 2, (4288, 320)),
    ("fortress.ink", "spirit_ink", 2, (6272, 320)),
)
MATERIAL_REWARDS = (("enemy.5", "bronze_fragment", 2),
                    ("enemy.12", "spirit_ink", 1))

SEAL_SEQUENCE = ("rabbit", "dragon", "tiger")
SEALS = (
    ("rabbit", (1520, 320)),
    ("dragon", (4192, 320)),
    ("tiger", (6256, 320)),
)
TRAPS = (
    ("spikes", 1344, 320, .55, .82, 1.55),
    ("launcher", 2576, 280, .75, .12, 1.8),
    ("spikes", 3968, 320, .65, .90, 1.7),
    ("launcher", 5008, 264, .70, .12, 1.7),
    ("spikes", 6112, 320, .55, .85, 1.65),
)
