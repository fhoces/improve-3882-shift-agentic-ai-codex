"""Draw the sample behind Figure 6: a 0.1 percent random sample of individual accounts that allow training on their data,
and every request those accounts sent.

  python3 code/01_sample.py --accounts accounts.csv --turns turns.csv --out sample.csv

The draw uses a hash of the account id and a seed, so the same files and the same seed give the same sample.
"""
import argparse, hashlib
import pandas as pd
from common import INDIVIDUAL_PLANS, ORGANIZATION_PLANS, SAMPLE_SHARE, FIRST_DAY, stop, need, read_table


def draw(user_id, seed):
    """A number in [0, 1) that depends only on the account id and the seed."""
    return int(hashlib.sha256(f"{seed}:{user_id}".encode()).hexdigest()[:13], 16) / 16 ** 13


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--accounts", required=True)
    p.add_argument("--turns", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--share", type=float, default=SAMPLE_SHARE)
    p.add_argument("--seed", default="1")
    p.add_argument("--first-day", default=FIRST_DAY)
    p.add_argument("--timezone", default="UTC", help="the clock that decides a request's month")
    a = p.parse_args()

    acc = read_table(a.accounts, dtype=str, keep_default_na=False)
    need(acc, ["user_id", "plan", "training_opt_in", "openai_staff"], "accounts")
    if acc.user_id.duplicated().any():
        stop("an account appears twice")
    acc["plan"] = acc.plan.str.strip().str.lower()
    unknown = set(acc.plan) - INDIVIDUAL_PLANS - ORGANIZATION_PLANS
    if unknown:
        stop(f"plans the paper does not name: {sorted(unknown)}")
    for c in ("training_opt_in", "openai_staff"):
        if not acc[c].isin(["0", "1"]).all():
            stop(f"{c} must be 0 or 1")
    frame = acc[acc.plan.isin(INDIVIDUAL_PLANS) & (acc.training_opt_in == "1") & (acc.openai_staff == "0")]
    picked = set(frame.user_id[[draw(u, a.seed) < a.share for u in frame.user_id]])
    print(f"accounts {len(acc)}, individual with training allowed {len(frame)}, sampled {len(picked)}")

    parts = []
    for part in read_table(a.turns, dtype=str, keep_default_na=False, chunksize=200_000):
        need(part, ["turn_id", "thread_id", "user_id", "sent_at", "text"], "turns")
        parts.append(part[part.user_id.isin(picked)])
    t = pd.concat(parts, ignore_index=True)
    if t.turn_id.duplicated().any():
        stop("a turn appears twice")
    if (t.groupby("thread_id").user_id.nunique() > 1).any():
        stop("a thread belongs to more than one account")
    when = pd.to_datetime(t.sent_at, utc=True, errors="coerce", format="ISO8601")
    if when.isna().any():
        stop(f"{int(when.isna().sum())} requests with no readable time")
    t["when"] = when
    # The position counts from the first message of the thread, so it is set before any request is left out by date.
    t = t.sort_values(["thread_id", "when", "turn_id"], kind="stable")
    t["turn_index"] = t.groupby("thread_id").cumcount() + 1
    local = t.when.dt.tz_convert(a.timezone)
    t["month"], t["day"] = local.dt.strftime("%Y-%m"), local.dt.strftime("%Y-%m-%d")
    t["in_window"] = (t.day >= a.first_day).astype(int)
    t[["turn_id", "thread_id", "user_id", "month", "day", "turn_index", "in_window", "text"]].to_csv(a.out, index=False)
    print(f"requests of the sampled accounts {len(t)}, since {a.first_day} {int(t.in_window.sum())}")


if __name__ == "__main__":
    main()
