"""
Shared execution state for Pyfake
"""

import random
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


class Context:
    def __init__(self, seed: int | None = None, now: datetime | None = None):
        self.seed = seed
        self.random = random.Random(seed)

        # Reference point for values relative to "now" (PastDate, FutureDatetime, time based UUIDs).
        # Defaults to the start of the current UTC day, so seeded output is the same all day.
        if now is None:
            now = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        self.now = now


@dataclass(frozen=True)
class GeneratorContext:
    """
    What a custom generator or a callable field override receives as its first argument.

    Attributes:
        random: The seeded random stream. Draw every random value from it, so seeded
            output stays reproducible.
        now: The reference point for values relative to "now": the start of the current
            UTC day.
        path: The path of the field being generated, such as `"User.avatar"` or
            `"User.tags[]"`.
        type: The type the generator was registered for, or the field's annotation for
            an override.
    """

    random: random.Random
    now: datetime
    path: str
    type: Any
