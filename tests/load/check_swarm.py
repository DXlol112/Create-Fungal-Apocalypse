"""Check paired Forge contact probes and the six head-on ship encounters."""
import argparse
import math
from pathlib import Path
import re


def check(path, swarm):
    contacts = {}
    frames = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("CFA_BENCH ") and " probe " in line:
            match = re.search(r" (contact=\d+ size=\d+|split) ab=(\S+) ba=(\S+)", line)
            if match:
                key = match[1]
                if key in contacts:
                    raise ValueError(f"{path}: duplicate {key}")
                contacts[key] = (float(match[2]), float(match[3]))
        if line.startswith("CFA_HULL "):
            _, tick, ship, x, y, z, speed = line.split()
            if 140 <= int(tick) <= 400:
                if not all(math.isfinite(float(n)) for n in (x, y, z, speed)):
                    raise ValueError(f"{path}: nonfinite physics state")
                frames[int(tick), int(ship)] = float(x)

    expected = {"contact=0 size=2", "contact=1 size=4", "contact=2 size=5",
                "contact=3 size=5", "contact=4 size=32", "split"}
    if contacts.keys() != expected:
        raise ValueError(f"{path}: unexpected probes {contacts.keys()}")
    for key, pair in contacts.items():
        suppressed = swarm and key in {"contact=1 size=4", "contact=4 size=32"}
        for impulse in pair:
            if not math.isfinite(impulse) or (impulse != 0 if suppressed else impulse <= 0):
                raise ValueError(f"{path}: {key} {pair}")

    # Hull length is 11 blocks along X. Check that the ships approach without
    # swapping sides. Center separation alone cannot prove contact geometry.
    minima = []
    for left in range(0, 12, 2):
        gaps = [frames[t, left + 1] - frames[t, left] for t in range(140, 401, 5)]
        # Five-tick sampling can miss the precise instant of contact. Require
        # convergence to within half a block of contact followed by separation.
        if gaps[0] < 23 or not 0 < min(gaps) <= 11.5 or gaps[-1] <= min(gaps):
            raise ValueError(f"{path}: invalid encounter {left // 2}: {min(gaps)}")
        minima.append(min(gaps))
    return contacts, minima


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    for log, active in ((args.before, False), (args.after, True)):
        probes, gaps = check(log, active)
        print(f"{log}: {len(probes)} contact probes, {len(gaps)} ship pairs, min separation {min(gaps):.4f}")

