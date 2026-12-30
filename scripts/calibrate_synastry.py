"""
Reproduce the human-synastry score calibration (astro_calculator.py,
SYNASTRY_CENTER / SYNASTRY_SCALE and the *_UNTIMED pair).

    venv/bin/python scripts/calibrate_synastry.py [--pairs 2000] [--seed 20261229]

Recipe: random births 1950–2009 (uniform day), random place (lat −50…60,
lon −180…180, offset = round(lon / 15)). Timed set: both birth times random.
Untimed set: half the pairs with one unknown time, half with both unknown
(either → no angles, an unknown Moon counts half). For each set the totals
(synastry_total) are mapped with raw = 50 + 50·tanh((total − c) / s), and
(c, s) is fitted so the four harmony bands come closest to the
timed set's target 14 / 37 / 34 / 15 % (learning / growing / natural /
soulmates) — see fit(). Prints the medians, the chosen constants and the band split.
"""

import argparse
import math
import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from astro_calculator import (calculate_natal_chart, calculate_synastry,   # noqa: E402
                              synastry_total)
import astro_calculator as ac   # noqa: E402
import scoring   # noqa: E402

TARGET = {"learning": 0.14, "growing": 0.37, "natural": 0.34, "soulmates": 0.15}


def _chart(rng, timed):
    d = date(1950, 1, 1) + timedelta(days=rng.randrange((date(2009, 12, 31) - date(1950, 1, 1)).days))
    lon = rng.uniform(-180, 180)
    t = f"{rng.randrange(24):02d}:{rng.randrange(60):02d}" if timed else None
    from datetime import datetime
    return calculate_natal_chart(birth_date=datetime(d.year, d.month, d.day), birth_time=t,
                                 latitude=rng.uniform(-50, 60), longitude=lon,
                                 timezone_offset=round(lon / 15))


def totals(n, seed, untimed):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        if untimed:
            t1, t2 = (False, False) if i % 2 else (True, False)
        else:
            t1 = t2 = True
        syn = calculate_synastry(_chart(rng, t1), _chart(rng, t2), "romantic")
        out.append(synastry_total(syn["synastry_aspects"]))
    return out


def bands(tots, c, s):
    cnt = dict.fromkeys(TARGET, 0)
    for t in tots:
        raw = 50 + 50 * math.tanh((t - c) / s)
        cnt[scoring.band(scoring.display(raw))] += 1
    return {k: v / len(tots) for k, v in cnt.items()}


def fit(tots):
    """Band edges on the total axis are t = c + s·atanh((raw − 50) / 50) for
    the raw edges of the display bands (display = round(60 + 0.4·raw): 70, 80
    and 90 start at raw 23.75, 48.75, 73.75). Put them at the quantiles of the
    target split and solve c, s by least squares (3 equations, 2 unknowns)."""
    srt = sorted(tots)
    q = lambda f: srt[min(len(srt) - 1, int(f * len(srt)))]   # noqa: E731
    edges = [(23.75, TARGET["learning"]),
             (48.75, TARGET["learning"] + TARGET["growing"]),
             (73.75, 1 - TARGET["soulmates"])]
    xs = [math.atanh((r - 50) / 50) for r, _ in edges]
    ys = [q(f) for _, f in edges]
    mx, my = sum(xs) / 3, sum(ys) / 3
    s = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    c = my - s * mx
    c, s = round(c, 1), round(s, 1)
    return None, c, s, bands(tots, c, s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261229)
    a = ap.parse_args()
    for untimed in (False, True):
        tots = totals(a.pairs, a.seed + untimed, untimed)
        med = sorted(tots)[len(tots) // 2]
        err, c, s, b = fit(tots)
        label = "untimed (either time unknown)" if untimed else "timed (both times known)"
        print(f"{label}: median total {med:.1f} → fitted centre {c} / scale {s}: "
              + " / ".join(f"{k} {v:.0%}" for k, v in b.items()))
        cur = ((ac.SYNASTRY_CENTER_UNTIMED, ac.SYNASTRY_SCALE_UNTIMED) if untimed
               else (ac.SYNASTRY_CENTER, ac.SYNASTRY_SCALE))
        b = bands(tots, *cur)
        print(f"    with the shipped {cur[0]} / {cur[1]}: "
              + " / ".join(f"{k} {v:.0%}" for k, v in b.items()))
        b = bands(tots, ac.SYNASTRY_CENTER, ac.SYNASTRY_SCALE)
        print(f"    with the timed {ac.SYNASTRY_CENTER} / {ac.SYNASTRY_SCALE}: "
              + " / ".join(f"{k} {v:.0%}" for k, v in b.items()))


if __name__ == "__main__":
    main()
