"""Datos compartidos por inventario, habilidades y presentación."""
STACK_LIMIT = 9
SLOT_COUNT = 4
MATERIALS = {
    "bamboo_fiber": ("Fibra de bambú", (156, 205, 105)),
    "jade_dust": ("Polvo de jade", (99, 231, 179)),
    "bronze_fragment": ("Fragmento de bronce", (204, 143, 76)),
    "spirit_ink": ("Tinta espiritual", (153, 125, 209)),
}
RECIPES = {
    "rabbit": ("Nudo del Conejo", "bamboo_fiber", "jade_dust"),
    "channel": ("Sello de canalización", "jade_dust", "spirit_ink"),
    "return": ("Filo de retorno", "bronze_fragment", "spirit_ink"),
}
COSTS = ((2, 1), (3, 2), (4, 3))
PILL_NAME = "Píldora de jade"
PILL_INGREDIENTS = ("bamboo_fiber", "jade_dust")
PILL_COSTS = (1, 1)
PILL_LIMIT = 3
PILL_HEAL = 1
EFFECTS = {"rabbit": (4.0, 3.5, 3.0, 2.5),
           "channel": (6.0, 5.5, 5.0, 4.5), "return": (3, 4, 5, 6)}
ROMAN = ("0", "I", "II", "III")
