"""Progresión de sesión independiente del motor gráfico."""
from progression_balance import (
    STACK_LIMIT, SLOT_COUNT, RECIPES, COSTS, EFFECTS, PILL_INGREDIENTS, PILL_COSTS, PILL_LIMIT,
)


class Progression:
    def __init__(self):
        self.slots = [None] * SLOT_COUNT
        self.levels = dict.fromkeys(RECIPES, 0)
        self.pill_count = 0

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
        if recipe == "pill":
            if self.pill_count >= PILL_LIMIT or not self._spend(PILL_INGREDIENTS, PILL_COSTS):
                return False
            self.pill_count += 1
            return True
        level = self.levels[recipe]
        if level == 3 or not self._spend(RECIPES[recipe][1:], COSTS[level]):
            return False
        self.levels[recipe] += 1
        return True

    def _spend(self, materials, costs):
        if any(self.count(m) < q for m, q in zip(materials, costs)):
            return False
        # Validación completa antes de mutar; conserva los huecos y el orden.
        for material, quantity in zip(materials, costs):
            index = next(i for i, s in enumerate(self.slots) if s and s[0] == material)
            remaining = self.slots[index][1] - quantity
            self.slots[index] = (material, remaining) if remaining else None
        return True

    def consume_pill(self):
        if not self.pill_count:
            return False
        self.pill_count -= 1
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
                "levels": self.levels.copy(), "pill_count": self.pill_count}

    def restore(self, state):
        slots = state["slots"]
        levels = state["levels"]
        pill_count = state.get("pill_count", 0)
        if (len(slots) != SLOT_COUNT or any(s and (len(s) != 2 or not isinstance(s[1], int)
                or not 1 <= s[1] <= STACK_LIMIT) for s in slots)
                or len({s[0] for s in slots if s}) != sum(s is not None for s in slots)
                or set(levels) != set(RECIPES)
                or any(not isinstance(v, int) or not 0 <= v <= 3 for v in levels.values())
                or type(pill_count) is not int or not 0 <= pill_count <= PILL_LIMIT):
            raise ValueError("Snapshot inválido")
        self.slots = [tuple(s) if s else None for s in slots]
        self.levels = levels.copy()
        self.pill_count = pill_count
