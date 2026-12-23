"""Read the points of Figure 6 from the authors' picture files, and compare them with the numbers in their text.

  python3 code/read_figure6.py --source arxiv-source.tar.gz --out-dir out

The source is https://arxiv.org/src/2606.26959v1. One pixel is about 0.16 points in panel A and 0.12 in panel B.
"""
import argparse, io, os, tarfile
import numpy as np
import pandas as pd
from PIL import Image

FOLDER = "outputs/figures/complexity/"
COLOURS = {"30m+": (163, 190, 250), "1h+": (126, 150, 208), "4h+": (89, 111, 166), "8h+": (52, 71, 124)}
PANELS = {
    "a": ("codex_request_complexity_user_threshold_shares_consumer_monthly.png", 20,
          ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]),
    "b": ("codex_request_complexity_threshold_shares_by_turn_index_2026_05.png", 10, ["1", "2", "3", "4", "5+"]),
}


def pairs(hits):
    """Centres of runs of neighbouring pixel positions."""
    runs = []
    for h in hits:
        if runs and h - runs[-1][-1] == 1:
            runs[-1].append(h)
        else:
            runs.append([h])
    return [float(np.mean(r)) for r in runs]


def disc(shape, x, y, r):
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    return (xx - x) ** 2 + (yy - y) ** 2 <= r * r


def read(image, step, names):
    a = np.array(image.convert("RGB")).astype(int)
    grey = np.abs(a - 230).max(axis=2) <= 3
    rows = pairs([y for y in range(a.shape[0]) if grey[y].sum() > 400])
    zero, per_point = rows[-1], (rows[-1] - rows[0]) / (step * (len(rows) - 1))
    dark = np.abs(a - 110).max(axis=2) <= 25                          # the small tick marks under the axis
    band = dark[int(zero) + 3:int(zero) + 8].all(axis=0)
    ticks = pairs(list(np.where(band)[0]))[-len(names):]
    out = {}
    for line, colour in COLOURS.items():
        mask = np.abs(a - np.array(colour)).max(axis=2) <= 12
        values = []
        for x in ticks:
            ys = np.arange(rows[0] - 40, zero + 5, 0.5)
            # The marker is the place where a disc of 7 pixels holds the most of the line's colour.
            box = slice(int(x) - 9, int(x) + 11)
            part = mask[:, box]
            score = [part[disc(part.shape, x - box.start, y, 7)].sum() for y in ys]
            best = np.mean(ys[np.array(score) == max(score)])
            values.append((zero - best) / per_point)
        out[line] = values
    t = pd.DataFrame(out, index=names).round(1)
    return t, 1 / per_point


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True)
    p.add_argument("--out-dir", default="out")
    args = p.parse_args()
    tar = tarfile.open(args.source)
    T = {}
    for k, (name, step, names) in PANELS.items():
        T[k], pixel = read(Image.open(io.BytesIO(tar.extractfile(FOLDER + name).read())), step, names)
        T[k].index.name = {"a": "month", "b": "turn_index"}[k]
        T[k].to_csv(os.path.join(args.out_dir, f"figure6{k}_read.csv"))
    A, B = T["a"], T["b"]
    lines = ["Points read from the picture of Figure 6, against the numbers the authors print. In percent.", ""]
    printed = [("2025-12", "1h+", 35.4, "text, page 12"), ("2026-05", "1h+", 70.2, "text, page 12, and label"),
               ("2025-12", "8h+", 2.1, "text, page 13"), ("2026-05", "8h+", 25.6, "text, page 13, and label"),
               ("2026-05", "30m+", 80.6, "label in the figure"), ("2026-05", "4h+", 42.4, "label in the figure")]
    for month, line, value, where in printed:
        got = A.loc[month, line]
        lines.append(f"{month} {line}: read {got:.1f}, printed {value} ({where}): "
                     f"{'agrees within 0.3' if abs(got - value) <= 0.3 else 'DIFFERS'}")
    lines += ["", f"The 8-hour shares printed on page 13, May 2026 over December 2025: 25.6 / 2.1 = {25.6 / 2.1:.1f}. Page 1 says nearly "
                  f"tenfold since the start of the year."]
    open(os.path.join(args.out_dir, "checks_printed.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines)); print(A); print(B)


if __name__ == "__main__":
    main()
