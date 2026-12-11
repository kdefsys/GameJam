"""Registro de niveles y progresión de campaña, independiente de SDL."""
from dataclasses import dataclass
from types import ModuleType
import forest_balance
import market_balance
import fortress_balance


@dataclass(frozen=True)
class LevelDefinition:
    id: str
    number: int
    title: str
    visual_zone: str
    balance: ModuleType
    boss_title: str | None
    outro_title: str
    outro_text: str
    exit_message: str
    description: str
    next_level: str | None = None
    spawn: tuple = (72, 320)
    height: int = 384
    stumps: tuple = ()
    supplies: tuple = (10776, 296, 20, 24)


FOREST_DEFINITION = LevelDefinition(
    "forest", 1, "Bosque de bambú", "forest", forest_balance, "CAPITÁN DEL PASO",
    "EL PASO ESTÁ LIBRE", "El transporte va al mercado. Yun sigue tras Lian.",
    "El transporte va al mercado. ¡Tras Lian!",
    "Aprende el impulso del Conejo y cruza el paso vigilado.", "market",
    stumps=(224, 2176, 3008, 3488))
MARKET_DEFINITION = LevelDefinition(
    "market", 2, "Mercado ocupado", "market", market_balance, None,
    "RUMBO A LA FORTALEZA", "La cinta de Lian señala la Fortaleza del Tigre. El Conejo me ayudará a llegar hasta ella.",
    "La pista lleva a la Fortaleza del Tigre. El rescate continúa allí.",
    "Abre camino entre barricadas y sigue la pista de Lian.", "fortress",
    supplies=(7504, 296, 20, 24))
FORTRESS_DEFINITION = LevelDefinition(
    "fortress", 3, "Fortaleza del Tigre", "fortress", fortress_balance,
    "TIGRE ESPIRITUAL", "LIAN ESTÁ A SALVO",
    "Los maestros han caído. Yun y Lian escapan juntos de la fortaleza.",
    "La reja está abierta. ¡Escapa de la fortaleza con Lian!",
    "Activa los sellos y enfrenta al Tigre Espiritual.",
    spawn=(72, 320), height=384, supplies=(4848, 296, 20, 24))
LEVELS = {definition.id: definition for definition in
          (FOREST_DEFINITION, MARKET_DEFINITION, FORTRESS_DEFINITION)}
