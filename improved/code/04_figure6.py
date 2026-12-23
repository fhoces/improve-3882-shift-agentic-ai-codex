"""Figure 6 of the paper, and the numbers its text quotes.

  python3 code/04_figure6.py --sample sample.csv --ratings ratings.csv --out-dir results

Panel A: by month, the share of active sampled users with at least one request at or over 30 minutes, 1, 4 and 8 hours.
Panel B: for May 2026, the share of requests at or over each threshold, by position in the thread.
"""
import argparse, os
import pandas as pd
from common import THRESHOLDS, FIRST_MONTH, LAST_MONTH, PANEL_B_MONTH, stop


def over(minutes, limit, strict):
    return minutes > limit if strict else minutes >= limit


def panel_a(d, first, last, strict):
    d = d[(d.month >= first) & (d.month <= last)]
    peak = d.groupby(["month", "user_id"]).minutes.max().reset_index()
    out = pd.DataFrame({name: over(peak.minutes, limit, strict).groupby(peak.month).mean() * 100
                        for name, limit in THRESHOLDS})
    out.insert(0, "users", peak.groupby("month").size())
    out.insert(1, "days_with_requests", d.groupby("month").day.nunique())
    return out


def panel_b(d, month, strict):
    d = d[d.month == month]
    place = d.turn_index.clip(upper=5)
    out = pd.DataFrame({name: over(d.minutes, limit, strict).groupby(place).mean() * 100 for name, limit in THRESHOLDS})
    out.insert(0, "requests", d.groupby(place).size())
    out.index = [str(i) if i < 5 else "5+" for i in out.index]
    out.index.name = "turn_index"
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sample", required=True)
    p.add_argument("--ratings", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--first-month", default=FIRST_MONTH)
    p.add_argument("--last-month", default=LAST_MONTH)
    p.add_argument("--strict", action="store_true", help="count a request only when it is above the threshold")
    p.add_argument("--zero", choices=["keep", "drop"], default="keep",
                   help="keep: a request rated 0 minutes counts as activity. drop: it is left out of everything")
    p.add_argument("--no-plot", action="store_true")
    a = p.parse_args()

    s = pd.read_csv(a.sample, dtype={"turn_id": str, "user_id": str, "month": str, "day": str},
                    usecols=["turn_id", "user_id", "month", "day", "turn_index", "in_window"])
    r = pd.read_csv(a.ratings, dtype={"turn_id": str})
    if not set(r.turn_id) <= set(s.turn_id):
        stop("ratings of requests that are not in the sample")
    asked = s[s.in_window == 1]
    d = asked.merge(r, on="turn_id", how="inner", validate="one_to_one")
    if a.zero == "drop":
        d = d[d.minutes > 0]
    A, B = panel_a(d, a.first_month, a.last_month, a.strict), panel_b(d, PANEL_B_MONTH, a.strict)
    os.makedirs(a.out_dir, exist_ok=True)
    A.to_csv(os.path.join(a.out_dir, "figure6a.csv"))
    B.to_csv(os.path.join(a.out_dir, "figure6b.csv"))

    lines = [f"requests in the window {len(asked)}, with no rating {len(asked) - int(asked.turn_id.isin(r.turn_id).sum())}"]
    for name in ("1h+", "8h+"):
        if {a.first_month, a.last_month} <= set(A.index):
            x, y = A.loc[a.first_month, name], A.loc[a.last_month, name]
            ratio = f", ratio {y / x:.2f}" if x > 0 else ""
            lines.append(f"users with a request of {name}: {a.first_month} {x:.1f}%, {a.last_month} {y:.1f}%{ratio}")
    if {"1", "4"} <= set(B.index) and B.loc["4", "1h+"] > 0:
        lines.append(f"requests of 1h+, first turn over fourth turn: {B.loc['1', '1h+'] / B.loc['4', '1h+']:.2f}")
    open(os.path.join(a.out_dir, "text_numbers.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

    if not a.no_plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        for table, label, name in ((A, "Share of users above human-time threshold (%)", "figure6a.png"),
                                   (B, "Share of turns above human-time threshold (%)", "figure6b.png")):
            fig, ax = plt.subplots(figsize=(6, 4.2))
            for t, _ in THRESHOLDS:
                ax.plot(table.index, table[t], marker="o", label=t)
            ax.set_ylabel(label)
            ax.set_ylim(bottom=0)
            ax.legend()
            fig.tight_layout()
            fig.savefig(os.path.join(a.out_dir, name), dpi=150)


if __name__ == "__main__":
    main()
