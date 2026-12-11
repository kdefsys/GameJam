"""Balance and route layout for the final fortress level."""
from copy import deepcopy
import market_balance as market


THRONE_X = 9280
LIAN_X = THRONE_X + 96

LEVEL = dict(
    width=10176,
    exit_x=10064,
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
    prison_gate_x=9120,
    lian_x=LIAN_X,
)
INTRO = "Pulsa E junto a cada sello. Conejo → Dragón → Tigre."
BOSS_GUIDANCE = ("Sal de las zonas marcadas y salta sobre el aliento y las ondas. "
                 "Ataca con J cuando la marca bajo el Tigre se vuelva verde.")
MASTERS_BOUT = dict(duration=10.0, arena=(7936, 8512), first_turn=.62, turn_gap=.10,
                    hit_reaction=.20, arrow_speed=276, arrow_lifetime=2.0)
MASTERS = {
    "mei": dict(offset=-94, speed=184, reach=71, aim_gap=112,
                windup=.46, strike=.23, recover=.65, color=(239, 113, 161)),
    "shen": dict(offset=104, speed=172, reach=205, aim_gap=165,
                 windup=.63, strike=.16, recover=.74, color=(116, 215, 224)),
    "bao": dict(offset=0, speed=125, reach=102, aim_gap=42,
                windup=.72, strike=.25, recover=.97, color=(248, 184, 101)),
}
FUSION = dict(plant=.70, charge_cut=1.48, converge=1.60, land=2.70, reveal=3.40, roar=3.40,
              duration=4.0, music_volume=.65, charge_volume=.17, silence=.06,
              formation=((-104, 0), (0, -13), (104, 0)), yun_spacing=154, grace=.62)
# Exclusive silhouette sheet. Values are the end time of each cell in seconds.
FUSION_FRAME_ENDS = (1.70, 1.79, 1.88, 1.98, 2.08, 2.18, 2.27, 2.35,
                     2.43, 2.51, 2.58, 2.64, 2.70, 2.78, 2.87, 2.98,
                     3.12, 3.27, 3.40, 3.56, 3.78, 4.00)
BOSS = dict(
    health=480, phase_thresholds=(.70, .35), appear=.96,
    reflect_bonus=.22, wave_speed=210, wave_life=2.8, leap_distance=282,
    leap_height=60, leap_flight=.72, damage=1,
    memory_seconds=6.0, movement_sample=.20, history_size=3, repeat_weight=.38,
    edge_space=112, dash_lead=20, max_lead=76, min_leap_gap=78, feint_reuse=3.0,
    missed_leap_recover=1.32, chain_recover=1.18,
    death_collapse=.84, death_fade_start=.96, death_duration=1.50,
)
BOSS_PHASES = (
    dict(speed=128, windup=1.0, recovery=1.0, lead=.10, adaptation=.45,
         chain_limit=1, chain_chance=0, link=.30, feint_chance=0, feint=.40),
    dict(speed=146, windup=.92, recovery=.85, lead=.20, adaptation=.85,
         chain_limit=2, chain_chance=.78, link=.28, feint_chance=.32, feint=.40),
    dict(speed=166, windup=.82, recovery=.72, lead=.30, adaptation=1.25,
         chain_limit=3, chain_chance=.91, link=.22, feint_chance=.44, feint=.34),
)
# Los rectángulos de cada ataque se usan tanto para avisar como para hacer daño.
BOSS_ATTACKS = {
    "claw": dict(windup=.65, start=.06, end=.29, duration=.41, recover=.85, reuse=2.05,
                 trigger=124, reach=112, offset=0, top=48, height=48, sound="melee_warning"),
    "breath": dict(windup=.84, start=.06, end=.34, duration=.48, recover=.97, reuse=2.65,
                   trigger=250, reach=224, offset=34, top=38, height=26, sound="tiger_roar"),
    "leap": dict(windup=.79, start=0, end=.13, duration=.20, recover=.82, reuse=3.15,
                 trigger=328, reach=64, top=32, height=32, sound="tiger_roar"),
}
STAGES = (
    (0, 2048, (0, 35), "LA ESCALINATA IMPERIAL"),
    (2048, 4096, (35, 75), "GALERÍA DE GUARDIA"),
    (4096, 6960, (75, 120), "LOS TRES SELLOS"),
    (6960, 8048, (120, 135), "ANTE EL TRONO"),
    (8048, 9120, (135, 175), "EL TIGRE ESPIRITUAL"),
    (9120, 10176, (175, 195), "LA HUIDA"),
)
LESSONS = dict(zip((stage[3] for stage in STAGES), (
    "Salta hacia los bordes iluminados. Pulsa E para activar el sello del Conejo.",
    "La flecha sigue la línea del aviso. Cúbrete, salta o devuélvela con J.",
    "Activa Dragón y Tigre con E. Un error conserva los sellos ya encendidos.",
    "El farol guarda los sellos. Descansa antes de cruzar al salón.",
    "Garra y aliento se esquivan. Las ondas se pueden devolver con J.",
    "Usa la llave en la reja con E y llega a la salida con Lian.",
)))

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
    ("archer", (4152, 272), "fort.rampart"),
    ("lancer", (4688, 320), "fort.rampart"),
    ("shield_guard", (5312, 320), "fort.seals"),
    ("archer", (5568, 240), "fort.seals"),
    ("dragon_knight", (6048, 320), "fort.seals"),
    ("lancer", (6416, 320), "fort.seals"),
)

BAMBOO_FEET = ()
GAPS = ((704, 800), (1664, 1760), (2704, 2864), (3664, 3776),
        (4544, 4656), (5680, 5792), (6448, 6560))
PLATFORMS = (
    (608, 272, 192, 16), (1120, 272, 224, 16), (1248, 224, 144, 16),
    (1792, 272, 144, 16), (2296, 256, 176, 16),
    (2944, 272, 288, 16), (3184, 224, 128, 16),
    (3808, 272, 160, 16), (4080, 272, 176, 16),
    (4496, 272, 208, 16), (5152, 272, 176, 16),
    (5424, 288, 112, 16), (5504, 240, 192, 16),
    (5936, 272, 144, 16), (6544, 272, 208, 16),
)
COVERS = (
    (2160, 272, 32, 48), (4384, 272, 32, 48), (4776, 272, 32, 48),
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

SEAL_NAMES = {"rabbit": "Conejo", "dragon": "Dragón", "tiger": "Tigre"}
SEAL_SEQUENCE = tuple(SEAL_NAMES)
SEALS = (
    ("rabbit", (1520, 320)),
    ("dragon", (4192, 272)),
    ("tiger", (6256, 320)),
)
TRAPS = (
    ("spikes", 1360, 320, .64, .58, 2.00, 0),
    ("launcher", 2576, 300, .78, .15, 2.55, -1),
    ("spikes", 3968, 320, .68, .65, 2.20, 0),
    ("launcher", 5008, 300, .82, .15, 2.65, -1),
    ("spikes", 6112, 320, .68, .60, 2.20, 0),
)
TRAP_RADIUS = 250
TRAP_ARROW_LIFETIME = .85
LIAN_SPEED = 180
ESCAPE_DISTANCE = 70
