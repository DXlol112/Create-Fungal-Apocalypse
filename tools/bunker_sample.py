"""Count candidates for Minecraft 1.20.1 random_spread with the default frequency rule."""

import argparse
import json
from pathlib import Path


PLACEMENT = Path(__file__).resolve().parents[1] / (
    "overrides/config/paxi/datapacks/cfa_bunkers/data/underground_bunkers/worldgen/structure_set/minor_structures.json"
)
RANDOM_MULTIPLIER = 0x5DEECE66D
RANDOM_MASK = (1 << 48) - 1


class WorldgenRandom:
    def __init__(self, seed, x, z, salt):
        region_seed = seed + x * 341873128712 + z * 132897987541 + salt
        self.seed = (region_seed ^ RANDOM_MULTIPLIER) & RANDOM_MASK

    def bits(self, count):
        self.seed = (self.seed * RANDOM_MULTIPLIER + 11) & RANDOM_MASK
        return self.seed >> (48 - count)

    def bounded(self, bound):
        if bound & (bound - 1) == 0:
            return (bound * self.bits(31)) >> 31
        while True:
            bits = self.bits(31)
            value = bits % bound
            if bits - value + bound - 1 < 1 << 31:
                return value


def candidates(seed, radius):
    placement = json.loads(PLACEMENT.read_text(encoding="utf-8"))["placement"]
    spacing = placement["spacing"]
    spread = spacing - placement["separation"]
    salt = placement["salt"]
    for cell_x in range(-radius, radius):
        for cell_z in range(-radius, radius):
            region = WorldgenRandom(seed, cell_x, cell_z, salt)
            chunk_x = cell_x * spacing + region.bounded(spread)
            chunk_z = cell_z * spacing + region.bounded(spread)
            threshold = WorldgenRandom(seed, chunk_x, chunk_z, salt).bits(24) / (1 << 24)
            yield (chunk_x * 16, chunk_z * 16, threshold < placement["frequency"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seeds", type=int, nargs="+", help="world seeds")
    parser.add_argument("--radius", type=int, default=25, help="radius in placement cells")
    args = parser.parse_args()
    if args.radius < 1:
        parser.error("--radius must be positive")
    print("seed,before,after,reduction_percent")
    for seed in args.seeds:
        before = (args.radius * 2) ** 2
        after = sum(keep for _, _, keep in candidates(seed, args.radius))
        print(f"{seed},{before},{after},{100 * (1 - after / before):.2f}")


if __name__ == "__main__":
    main()
