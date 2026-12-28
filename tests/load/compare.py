"""Compare two local Forge Bench CSVs. Never pair unlike phases or incomplete windows."""
import argparse
import csv
import math
from pathlib import Path
import statistics


def samples(path):
    runs = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            phase = record.pop("phase")
            if phase == "idle":
                continue
            ticks = runs.setdefault(phase, {})
            tick = int(record["tick"])
            if tick in ticks:
                raise ValueError(f"{path}: duplicate {phase} tick {tick}")
            ticks[tick] = {k: float(v) for k, v in record.items()}
    return runs


def summary(phase, ticks):
    begin, end = {
        "fight": (201, 600), "factory": (201, 600), "colony": (201, 600),
        "cleanup": (401, 800), "natural": (201, 400), "transport": (201, 600),
        "mixed": (101, 400), "emergency": (301, 700),
        **{f"convoy{n}": (201, 380) for n in (100, 300, 500, 1000)},
    }.get(phase, (101, 300))
    before = ticks[begin - 1]
    rows = [ticks[i] for i in range(begin, end + 1)]
    for tick, row in enumerate([before, *rows], begin - 1):
        if not all(math.isfinite(value) for value in row.values()):
            raise ValueError(f"{phase} tick {tick}: non-finite sample")
        if tick >= begin and (row["elapsed"] <= 0 or row["ms"] <= 0):
            raise ValueError(f"{phase} tick {tick}: invalid tick duration")
    durations = sorted(row["ms"] for row in rows)
    last = rows[-1]

    def delta(name):
        return last[name] - before[name]

    return dict(first=begin, last=end, mspt=statistics.mean(durations),
                p95=durations[math.ceil(0.95 * len(rows)) - 1], peak=max(durations),
                tps=min(20, 1000 / statistics.mean(row["elapsed"] for row in rows)),
                slow=sum(x > 50 for x in durations), searches=int(delta("calls")),
                failed=int(delta("failed")), finder_ms_per_tick=delta("pathNs") / 1e6 / len(rows),
                arrivals_avg=statistics.mean(row["arrived"] for row in rows),
                stationary_end=int(last["stalled"]), removed=int(delta("removed")),
                hits=int(delta("hits")), reverse=int(delta("reverse")), distance=delta("meters"),
                heap_peak_mib=int(max(row["usedMiB"] for row in rows)))


def compare(before, after, out):
    left, right = samples(before), samples(after)
    if not left or left.keys() != right.keys():
        raise ValueError("Phase mismatch")
    stats = []
    for name in left:
        base, candidate = summary(name, left[name]), summary(name, right[name])
        for version, metrics in (("before", base), ("after", candidate)):
            stats.append(dict(phase=name, version=version,
                              **{k: round(v, 4) for k, v in metrics.items()}))
        print(f"{name:12} {base['mspt']:6.2f} {candidate['mspt']:6.2f} "
              f"{(candidate['mspt'] / base['mspt'] - 1) * 100:+6.1f}% "
              f"p95 {base['p95']:6.2f} {candidate['p95']:6.2f} "
              f"TPS {base['tps']:5.2f} {candidate['tps']:5.2f} "
              f"searches {base['searches']} {candidate['searches']}")
    with out.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=stats[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("before", "after", "out"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    compare(args.before, args.after, args.out)
