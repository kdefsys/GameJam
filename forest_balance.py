"""Balance exclusivo del Nivel 1. Distancias en px internos; tiempos en segundos.

Los tramos son espaciales: target_seconds documenta ritmo, nunca impone un reloj.
Los valores afectan exclusivamente al bosque; no hay selector de dificultad.
"""

LEVEL = dict(width=13280, checkpoint_x=8192, captain_checkpoint_x=12288,
             arena_left=12416, arena_right=13136, captain_x=12992, exit_x=13216,
             intro_seconds=4.0, exit_delay=1.0)
INTRO = "Se llevaron a Lian. Con el Talismán del Conejo podré alcanzarlos. Shift: impulso del Conejo."
STAGES = (
    (0, 4096, (0, 25), "EL IMPULSO DEL CONEJO"),
    (4096, 8192, (25, 60), "ACERO ENTRE BAMBÚ"),
    (8192, 12288, (60, 100), "DEVUELVE LA TORMENTA"),
    (12288, 13280, (100, 120), "EL CAPITÁN DEL PASO"),
)
COMMON = dict(health=dict(lancer=36, archer=24, shield_guard=90), damage=1,
              hurt=.18, strike=.18, separation=38, vertical_tolerance=44,
              aim_height=23, arrow_speed=310.0, arrow_lifetime=3.0,
              max_attackers=1, squad_cooldown=.20, attack_stagger=.22)
SOLDIER = dict(detect=350, leash=560, speed=96, attack_range=78,
               reach=58, windup=.46, recovery=.52, step=.48, pause=.12,
               retreat_slot=106, support_slot=40, retreat_margin=20, retreat_speed_factor=.65,
               pressure_margin=38, aggression=1.12)
ARCHER = dict(detect=440, leash=260, minimum=170, optimal=255, maximum=460,
              retreat_speed=112, approach_speed=58, windup=.65,
              recovery=.82, reposition=.32, aim_lock=.20, comfort=45, aggression=1.1)
CAPTAIN = dict(health=630, detect=390, speed=94, charge_range=185,
               windup=.72, charge_speed=340, charge_duration=.40, reach=48,
               recovery=1.05, guard_duration=.52, guard_break=1.4,
               ranged_windup=.85, volley_interval=.24, volley_count=3,
               aim_lock=.20, aggression=1.0, phase1_volley=1, phase2_recovery=.85)

# Presentar, practicar, combinar. El claro carece de enemigos; el jefe va solo.
ENCOUNTERS = (
    ("lancer", (4528, 320), "acero_solo"),
    ("lancer", (5008, 320), "acero_pareja"),
    ("lancer", (5136, 320), "acero_pareja"),
    ("lancer", (5584, 320), "acero_practica"),
    ("lancer", (5712, 320), "acero_practica"),
    ("lancer", (5840, 320), "acero_practica"),
    ("lancer", (6160, 320), "acero_escudo"),
    ("lancer", (6288, 320), "acero_escudo"),
    ("shield_guard", (6416, 320), "acero_escudo"),
    ("lancer", (6864, 320), "acero_refuerzo"),
    ("lancer", (6992, 320), "acero_refuerzo"),
    ("lancer", (7120, 320), "acero_refuerzo"),
    ("lancer", (7568, 320), "acero_trio"),
    ("lancer", (7696, 320), "acero_trio"),
    ("lancer", (7824, 320), "acero_trio"),
    ("archer", (8672, 320), "flecha_sola"),
    ("lancer", (9136, 320), "flechas_altura"),
    ("archer", (9344, 272), "flechas_altura"),
    ("lancer", (9616, 320), "flechas_mixtas"),
    ("lancer", (9744, 320), "flechas_mixtas"),
    ("archer", (9904, 320), "flechas_mixtas"),
    ("archer", (10304, 320), "flechas_pareja"),
    ("archer", (10432, 320), "flechas_pareja"),
    ("lancer", (10720, 320), "flechas_refuerzo"),
    ("lancer", (10848, 320), "flechas_refuerzo"),
    ("archer", (11008, 272), "flechas_refuerzo"),
    ("lancer", (11328, 320), "flechas_practica"),
    ("lancer", (11456, 320), "flechas_practica"),
    ("archer", (11616, 320), "flechas_practica"),
    ("lancer", (11904, 320), "flechas_escudo"),
    ("shield_guard", (12032, 320), "flechas_escudo"),
    ("archer", (12192, 272), "flechas_escudo"),
)
BAMBOO_FEET = ((4160, 320), (5504, 320), (6736, 320), (8000, 320))
GAPS = ((512, 576), (896, 960), (1600, 1664), (2304, 2448))
PLATFORMS = ((352, 272, 96, 16), (1152, 272, 128, 16),
             (2912, 272, 128, 16), (3104, 240, 160, 16),
             (3552, 288, 160, 16), (6656, 272, 160, 16),
             (9216, 272, 304, 16), (10880, 272, 304, 16), (12064, 272, 304, 16))
# Troncos solides de 48 px: protección contra flechas y salto completo por encima.
COVERS = ((8384, 272, 32, 48), (8912, 272, 32, 48), (9440, 272, 32, 48),
          (10016, 272, 32, 48), (10560, 272, 32, 48),
          (11168, 272, 32, 48), (11744, 272, 32, 48))
CHECKPOINTS = (LEVEL["checkpoint_x"], LEVEL["captain_checkpoint_x"])

# ID estable, material, cantidad, pies. Presupuestos: 4/2/0/0,
# 3/3/4/2 y 2/4/5/5 por tramo. Sin azar ni cambios de geometría.
MATERIAL_PICKUPS = (
    ("fiber_160", "bamboo_fiber", 1, (160, 320)),
    ("fiber_320", "bamboo_fiber", 1, (320, 320)),
    ("jade_704", "jade_dust", 1, (704, 320)),
    ("fiber_1320", "bamboo_fiber", 2, (1320, 320)),
    ("jade_2700", "jade_dust", 1, (2700, 320)),
    ("jade_4800", "jade_dust", 2, (4800, 320)),
    ("ink_7300", "spirit_ink", 2, (7300, 320)),
    ("jade_8500", "jade_dust", 2, (8500, 320)),
    ("fiber_9000", "bamboo_fiber", 2, (9000, 320)),
    ("ink_10100", "spirit_ink", 2, (10100, 320)),
    ("jade_11250", "jade_dust", 2, (11250, 320)),
)
# ID de emisor en los catálogos fijos, material, cantidad.
MATERIAL_REWARDS = (
    ("bamboo.0", "bamboo_fiber", 2),
    ("bamboo.1", "jade_dust", 1),
    ("bamboo.2", "bamboo_fiber", 1),
    ("enemy.0", "bronze_fragment", 2),
    ("enemy.8", "bronze_fragment", 2),
    ("enemy.15", "bronze_fragment", 2),
    ("enemy.20", "spirit_ink", 3),
    ("enemy.30", "bronze_fragment", 3),
)
