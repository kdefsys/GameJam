"""Progresión de sesión independiente del motor gráfico."""
from progression_balance import STACK_LIMIT, SLOT_COUNT, RECIPES, COSTS, EFFECTS


class Progression:
    def __init__(self):
        self.slots = [None] * SLOT_COUNT
        self.levels = dict.fromkeys(RECIPES, 0)

    def count(self, material):
        return next((s[1] for s in self.slots if s and s[0] == material), 0)

    def add(self, material, quantity):
        if not isinstance(quantity, int) or quantity < 0:
            raise ValueError("Cantidad inválida")
        for index, slot in enumerate(self.slots):
            if slot and slot[0] == material:
                accepted = min(quantity, STACK_LIMIT - slot[1])
                self.slots[index] = (material, slot[1] + accepted)
                return quantity - accepted
        if quantity and None in self.slots:
            index = self.slots.index(None)
            self.slots[index] = (material, min(quantity, STACK_LIMIT))
            return max(0, quantity - STACK_LIMIT)
        return quantity

    def craft(self, recipe):
        level = self.levels[recipe]
        if level == 3:
            return False
        materials = RECIPES[recipe][1:]
        costs = COSTS[level]
        if any(self.count(m) < q for m, q in zip(materials, costs)):
            return False
        # Validación completa antes de mutar; conserva los huecos y el orden.
        for material, quantity in zip(materials, costs):
            index = next(i for i, s in enumerate(self.slots) if s and s[0] == material)
            remaining = self.slots[index][1] - quantity
            self.slots[index] = (material, remaining) if remaining else None
        self.levels[recipe] += 1
        return True

    def effect(self, recipe):
        return EFFECTS[recipe][self.levels[recipe]]

    @property
    def dash_cooldown(self):
        return self.effect("rabbit")

    @property
    def chi_cost(self):
        return self.effect("channel")

    @property
    def sword_chi_gain(self):
        return self.effect("return")

    def snapshot(self):
        return {"slots": [list(s) if s else None for s in self.slots],
                "levels": self.levels.copy()}

    def restore(self, state):
        slots = state["slots"]
        levels = state["levels"]
        if (len(slots) != SLOT_COUNT or any(s and (len(s) != 2 or not isinstance(s[1], int)
                or not 1 <= s[1] <= STACK_LIMIT) for s in slots)
                or len({s[0] for s in slots if s}) != sum(s is not None for s in slots)
                or set(levels) != set(RECIPES)
                or any(not isinstance(v, int) or not 0 <= v <= 3 for v in levels.values())):
            raise ValueError("Snapshot inválido")
        self.slots = [tuple(s) if s else None for s in slots]
        self.levels = levels.copy()
