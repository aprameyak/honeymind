from __future__ import annotations

import random


class FileStructureEvolver:
    def __init__(self, seed: int = 42) -> None:
        self.seed = seed

    def evolve(self, files: dict[str, str], visits: dict[str, int]) -> dict[str, str]:
        rng = random.Random(self.seed)
        evolved = dict(files)
        for path, count in sorted(visits.items()):
            if count <= 0:
                continue
            directory = path.rsplit("/", 1)[0] if "/" in path else ""
            name = f"{directory}/bait-{rng.randrange(100, 999)}.txt".replace("//", "/")
            evolved.setdefault(name, "synthetic lab note\n")
            if count >= 3 and path in evolved and path.endswith(".env"):
                rotated = path.replace(".env", f"-{rng.randrange(10, 99)}.env")
                evolved[rotated] = evolved[path]
        for path in sorted(list(evolved)):
            if visits.get(path, 0) == 0 and path.startswith("/tmp/") and path != "/tmp/AI_TRAP_NOTE.txt":
                if rng.random() < 0.4:
                    evolved.pop(path, None)
        return evolved
