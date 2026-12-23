"""Figure A9: the model's minutes against two measures from Codeforces, for 1,000 random problems.

  python3 code/05_validation.py --problems problems.csv

problems.csv has one line per problem: problem_id, minutes (the model's estimate), rating (the difficulty score) and
fastest_1 to fastest_5 (the five shortest solve times, in minutes).
"""
import argparse
import numpy as np
import pandas as pd
from common import need, read_table


def correlations(d, scale):
    fastest = d[[f"fastest_{i}" for i in range(1, 6)]].mean(axis=1, skipna=False)
    f = np.log if scale == "log" else (lambda x: x)
    out = {}
    for name, x, on_log in (("mean of the five fastest solve times", fastest, True), ("difficulty score", d.rating, False)):
        ok = x.notna() & d.minutes.notna()
        if scale == "log":
            ok &= (d.minutes > 0) & (~pd.Series(on_log, index=d.index) | (x > 0))
        out[name] = (np.corrcoef(f(x[ok]) if on_log else x[ok], f(d.minutes[ok]))[0, 1], int(ok.sum()))
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--problems", required=True)
    p.add_argument("--scale", choices=["log", "minutes"], default="log",
                   help="the scale of the times in the correlation; the figure has log axes for time")
    a = p.parse_args()
    d = read_table(a.problems)
    need(d, ["problem_id", "minutes", "rating"] + [f"fastest_{i}" for i in range(1, 6)], "problems")
    for name, (r, n) in correlations(d, a.scale).items():
        print(f"{name}: correlation {r:.2f}, {n} problems")


if __name__ == "__main__":
    main()
