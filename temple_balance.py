"""Balance y recorrido del Nivel 2: Mercado de los Faroles."""

LEVEL = dict(width=10240, exit_x=10000, intro_seconds=5.0, exit_delay=1.0)
INTRO = ("El mercado está tomado. Rompe las carretillas con J; para las murallas, "
         "mantén J hasta llenar la barra y suéltalo.")
STAGES = (
    (0, 2048, "EL MERCADO AL AMANECER"),
    (2048, 4096, "MÁSCARAS ENTRE FAROLES"),
    (4096, 6656, "LA MURALLA DE PIEDRA"),
    (6656, 10240, "LA ÚLTIMA ESCOLTA"),
)
ENCOUNTERS = (
    ("lancer", (768, 320), "mercado_entrada"),
    ("shield_guard", (896, 320), "mercado_entrada"),
    ("lancer", (1088, 320), "mercado_solo"),
    ("lancer", (1536, 320), "mercado_pareja"),
    ("lancer", (1664, 320), "mercado_pareja"),
    ("archer", (1728, 320), "calle_tejados"),
    ("lancer", (1856, 320), "calle_tejados"),
    ("archer", (2208, 320), "calle_arqueros"),
    ("dragon_knight", (2784, 320), "porton"),
    ("shield_guard", (2912, 320), "porton"),
    ("lancer", (3504, 320), "muralla_escort"),
    ("archer", (3632, 320), "muralla_escort"),
    ("shield_guard", (3824, 320), "patio_entrada"),
    ("archer", (3952, 320), "patio_entrada"),
    ("dragon_knight", (4208, 320), "patio"),
    ("lancer", (4336, 320), "patio"),
    ("archer", (4976, 320), "faroles"),
    ("shield_guard", (5104, 320), "faroles"),
    ("dragon_knight", (5792, 320), "mercado_final"),
    ("lancer", (5920, 320), "mercado_final"),
    ("archer", (6400, 320), "mercado_final_dos"),
    ("dragon_knight", (6528, 320), "mercado_final_dos"),
    ("dragon_knight", (6800, 320), "guardia_final"),
    ("shield_guard", (6928, 320), "guardia_final"),
    ("dragon_knight", (7488, 320), "guardia_final"),
)
DRAGON_KNIGHT = dict(
    health=108, damage=1, detect=380, leash=520, speed=78, attack_range=82,
    reach=62, windup=.66, recovery=.82, step=.48, pause=.16,
    retreat_slot=116, support_slot=44, retreat_margin=20,
    retreat_speed_factor=.55, pressure_margin=36, aggression=1.0,
)
CART_FEET = (576, 1408, 3328, 5520, 8160)
STONE_WALL_X = (2528, 4816, 7248)
CHECKPOINTS = (3200, 6400)
PLATFORMS = ((1888, 272, 128, 16), (4544, 272, 160, 16),
             (7008, 272, 160, 16), (8832, 272, 128, 16))
