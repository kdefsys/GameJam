"""Nivel 2: dificultad alta por composición, altura y ataques coordinados.

Parámetros exclusivos del mercado. No cambia las estadísticas de Yun ni el bosque.
"""
from copy import deepcopy
import forest_balance as forest

LEVEL = dict(width=14528, exit_x=14464, intro_seconds=4.0, exit_delay=0.0,
             checkpoint_x=5632, captain_checkpoint_x=11840)
INTRO = "Separa a las patrullas, devuelve flechas y rodea los escudos con el Conejo."
STAGES = ((0, 4096, (0, 40), "LA CALLE TOMADA"),
          (4096, 8192, (40, 90), "FUEGO ENTRE TEJADOS"),
          (8192, 11264, (90, 140), "EL CERCO DEL MERCADO"),
          (11264, 13824, (140, 180), "LA ÚLTIMA ESCOLTA"),
          (13824, LEVEL["width"], (180, 195), "LA CINTA DE LIAN"))
COMMON, SOLDIER, ARCHER, CAPTAIN = (deepcopy(getattr(forest, name))
                                  for name in ("COMMON", "SOLDIER", "ARCHER", "CAPTAIN"))
# Dos amenazas como máximo: una de espada y otra de arco, o dos arcos
# escalonados. La dirección y la puntería siguen comprometidas tras el aviso.
COMMON.update(max_attackers=2, attack_stagger=.30, squad_cooldown=.16,
              arrow_speed=350.0)
SOLDIER.update(speed=112, windup=.46, recovery=.50, pause=.10, aggression=1.18)
ARCHER.update(detect=480, windup=.64, recovery=.72, aim_lock=.22,
              retreat_speed=120, aggression=1.12)
MAX_MELEE_ATTACKERS = 1

# Formaciones diferentes; los controles quedan ANTES de las tres murallas.
# La entrada da espacio seguro para leer el mercado y romper la primera carreta.
_FORMATIONS = (
    ("market.entry1", (("lancer", 1152, 320), ("archer", 1456, 320))),
    ("market.entry2", (("dragon_knight", 1856, 320), ("shield_guard", 2000, 320),
                       ("archer", 2176, 320))),
    ("market.west1", (("dragon_knight", 4528, 320), ("lancer", 4672, 320),
                      ("archer", 4960, 272))),
    ("market.west2", (("lancer", 6464, 320), ("shield_guard", 6592, 320),
                      ("archer", 6784, 320), ("archer", 6896, 256))),
    ("market.middle1", (("dragon_knight", 7248, 320), ("lancer", 7392, 320),
                        ("archer", 7600, 272))),
    ("market.middle2", (("dragon_knight", 8064, 320), ("shield_guard", 8192, 320),
                        ("archer", 8400, 320), ("archer", 8544, 256))),
    ("market.east1", (("dragon_knight", 9280, 320), ("lancer", 9408, 320),
                      ("archer", 9616, 272), ("archer", 9744, 320))),
    ("market.east2", (("lancer", 10240, 320), ("shield_guard", 10368, 320),
                      ("archer", 10560, 320), ("archer", 10704, 256))),
    ("market.escort", (("dragon_knight", 12640, 320), ("shield_guard", 12784, 320),
                       ("lancer", 12912, 320), ("archer", 13072, 320),
                       ("lancer", 13216, 320), ("archer", 13360, 256))),
)
ENCOUNTERS = tuple((kind, (x, y), squad) for squad, actors in _FORMATIONS
                   for kind, x, y in actors)
BAMBOO_FEET = ()
GAPS = ()
PLATFORMS = ((4848, 272, 256, 16), (6784, 256, 224, 16),
             (7504, 272, 224, 16), (8448, 256, 224, 16),
             (9504, 272, 224, 16), (10608, 256, 224, 16),
             (13136, 288, 112, 16), (13248, 256, 256, 16))
COVERS = tuple((x, 288, 32, 32) for x in
               (704, 2528, 4080, 5360, 6304, 7040, 7808, 8912, 9968, 12032, 12448))
CHECKPOINTS = (LEVEL["checkpoint_x"], LEVEL["captain_checkpoint_x"], 14160)
# Curación limitada a mitad del tramo más exigente; los faroles restauran todo.
SUPPLIES_HEALTH = 2
SUPPLIES_CHI = 24
STALLS = tuple((x, 320, i % 3) for i, x in enumerate(range(320, 13440, 288)))
ESCORT_GATE_X = 13576
CLUE_X = 13856
CLUE_TEXT = "La cinta roja de Lian, atada al carro de prisioneros. Va hacia la Fortaleza del Tigre."
MATERIAL_PICKUPS = (
    ("market.fiber.entry", "bamboo_fiber", 2, (448, 320)),
    ("market.jade.west", "jade_dust", 2, (4080, 320)),
    ("market.ink.middle", "spirit_ink", 1, (7552, 320)),
    ("market.fiber.escort", "bamboo_fiber", 1, (11632, 320)),
    ("market.jade.escort", "jade_dust", 1, (11688, 320)),
)
MATERIAL_REWARDS = (("enemy.10", "bronze_fragment", 2),
                    ("enemy.28", "bronze_fragment", 2))
# Los lanzadores del borrador previo quedan fuera de este recorrido.
LAUNCHER = dict(warning=.6, rest=1.4, speed=260.0, damage=1, lifetime=3.0)
LAUNCHERS = ()

# Mecánicas del prototipo remoto adaptadas al recorrido actual.
DRAGON_KNIGHT = dict(
    health=108, damage=1, detect=420, leash=520, speed=92, attack_range=82,
    reach=62, windup=.66, recovery=.76, step=.48, pause=.12,
    retreat_slot=116, support_slot=44, retreat_margin=20,
    retreat_speed_factor=.55, pressure_margin=36, aggression=1.0,
)
CART_FEET = (576, 3600, 6208, 7904, 11520)
STONE_WALL_X = (2304, 5200, 8704)
CHARGE_DURATION = 1.2
