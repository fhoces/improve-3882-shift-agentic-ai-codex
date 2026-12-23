"""Run the scripts end to end on small made-up files, compare with a second calculation in R, and see whether planted
errors are caught. Results go to test/RESULT.txt as passed or failed only. The made-up files are deleted at the end.

  python3 test/run_test.py

The prompt in the test is a made-up sentence, not the one of the paper.
"""
import argparse, csv, glob, importlib.util, json, os, random, re, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")
HEAD = "# MADE UP, FOR EXECUTION ONLY\n"
SHARE = "0.6"
TEST_PROMPT = "Made-up prompt for the test. Give a number."
# Quotes, line breaks, a # in a field that a CSV writer leaves without quotes, a lone carriage return.
TEXTS = ['request {}, "quoted"\nsecond line, naïve 日本', "request {} fix issue #12 in the app", "# heading of request {}",
         "request {} first\rsecond"]


def run(code, script, *args):
    return subprocess.run([sys.executable, os.path.join(code, script), *map(str, args)], capture_output=True, text=True)


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write(HEAD)
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def make(folder):
    """Accounts of every kind, threads that cross months, times in several zones, rows out of order, awkward text."""
    rng = random.Random(3882)
    accounts, turns, truth = [], [], {}
    zones = [timezone.utc, timezone(timedelta(hours=-8)), timezone(timedelta(hours=9))]
    n = 0
    for i in range(500):
        u = f"acct-{i:04d}"
        plan = rng.choice(["Free", "Go", "Plus", "Pro", "Plus", "Pro", "Business", "Enterprise"])
        accounts.append([u, plan, int(rng.random() < 0.8), int(rng.random() < 0.05)])
        for k in range(rng.randint(1, 4)):
            when = datetime(2025, 10, 15, tzinfo=timezone.utc) + timedelta(minutes=rng.randint(0, 340_000))
            for j in range(rng.randint(1, 8)):
                n += 1
                turn = f"t{n:06d}"
                z = rng.choice(zones)
                stamp = when.astimezone(z).isoformat().replace("+00:00", "Z")
                turns.append([turn, f"{u}-th{k}", u, stamp, rng.choice(TEXTS).format(turn)])
                truth[turn] = rng.choice([0, 0, 5, 20, 29.5, 30, 45, 60, 60, 120, 239, 240, 300, 480, 480, 900])
                # Whole seconds and strictly later, so the order in a thread is never a tie. Some steps cross a month.
                when += timedelta(seconds=rng.randint(60, 1_500_000))
    rng.shuffle(turns)
    write(f"{folder}/accounts.csv", ["user_id", "plan", "training_opt_in", "openai_staff"], accounts)
    write(f"{folder}/turns.csv", ["turn_id", "thread_id", "user_id", "sent_at", "text"], turns)
    ps = []
    for i in range(60):
        d = rng.randint(8, 35)
        base = np.exp(d / 10 + rng.gauss(0, 0.6))
        ps.append([i, round(5 * np.exp(d / 12 + rng.gauss(0, 0.5)), 1), d * 100] + [round(base * (1 + 0.1 * j), 2) for j in range(5)])
    write(f"{folder}/problems.csv", ["problem_id", "minutes", "rating"] + [f"fastest_{i}" for i in range(1, 6)], ps)
    return truth


def good_answer(k, v):
    return {"custom_id": k, "error": None, "response": {"status_code": 200, "body": {"status": "completed", "output": [
        {"type": "reasoning", "summary": []},
        {"type": "message", "content": [{"type": "output_text", "text": json.dumps({"minutes": v})}]}]}}}


def answer(folder, truth):
    """Made-up answers in the interface's format. Every seventh fails, in each way the reader must notice."""
    keys = [json.loads(l)["custom_id"] for p in sorted(glob.glob(f"{folder}/requests/*.jsonl")) for l in open(p, encoding="utf-8")]
    first, second, rated = [], [], {}
    for i, k in enumerate(sorted(keys)):
        g = good_answer(k, truth[k])
        if i % 7:
            first.append(g); rated[k] = truth[k]
            continue
        kind = (i // 7) % 7
        if kind == 0:
            continue                                                             # no answer at all
        b = json.loads(json.dumps(g))
        if kind == 1:
            b["response"]["body"]["output"][1]["content"] = [{"type": "refusal", "refusal": "no"}]
        elif kind == 2:
            b["response"]["body"]["status"] = "incomplete"
        elif kind == 3:
            b["error"], b["response"] = {"code": "batch_expired", "message": "late"}, None
        elif kind == 4:
            b["response"]["body"]["output"][1]["content"][0]["text"] = '{"minutes": -5}'
        elif kind == 5:
            b["response"]["body"]["output"][1]["content"][0]["text"] = "about an hour"
        else:                                                                    # fails first, works on the second try
            b["response"]["status_code"] = 500
            second.append(g); rated[k] = truth[k]
        first.append(b)
    os.makedirs(f"{folder}/answers")
    for name, rows in (("a1", first), ("a2", second)):
        with open(f"{folder}/answers/{name}.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    write(f"{folder}/truth.csv", ["turn_id", "minutes"], sorted(rated.items()))
    return rated


def close(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a.shape == b.shape and np.allclose(a, b, rtol=0, atol=1e-8)


def checks(code, folder):
    """All checks with one copy of the code. Returns {name: True or False}."""
    out = {}
    truth = make(folder)
    r = run(code, "01_sample.py", "--accounts", f"{folder}/accounts.csv", "--turns", f"{folder}/turns.csv",
            "--out", f"{folder}/sample.csv", "--share", SHARE)
    if r.returncode:
        return {"the scripts run end to end": False}
    s = pd.read_csv(f"{folder}/sample.csv", dtype=str)
    raw = pd.read_csv(f"{folder}/turns.csv", dtype=str, skiprows=1)
    acc = pd.read_csv(f"{folder}/accounts.csv", dtype=str, skiprows=1).set_index("user_id")
    # The accounts that should be in the draw, worked out again here.
    import hashlib
    should = {u for u, x in acc.iterrows() if x.plan in ("Free", "Go", "Plus", "Pro") and x.training_opt_in == "1"
              and x.openai_staff == "0" and int(hashlib.sha256(f"1:{u}".encode()).hexdigest()[:13], 16) / 16 ** 13 < float(SHARE)}
    open(f"{folder}/picked.txt", "w").write("\n".join(sorted(should)) + "\n")
    out["only eligible accounts are sampled, with all their requests"] = set(s.user_id) == should and \
        set(s.turn_id) == set(raw.turn_id[raw.user_id.isin(should)])

    open(f"{folder}/prompt.txt", "w", encoding="utf-8").write(TEST_PROMPT.replace(" for", "\n,\u2192\nfor") + "\n")   # broken as in the paper
    r = run(code, "02_prepare_requests.py", "--sample", f"{folder}/sample.csv", "--out-dir", f"{folder}/requests",
            "--prompt", f"{folder}/prompt.txt")
    rt = run(code, "02_prepare_requests.py", "--sample", f"{folder}/sample.csv", "--out-dir", f"{folder}/thread",
             "--prompt", f"{folder}/prompt.txt", "--context", "thread", "--effort", "minimal")
    if r.returncode or rt.returncode:
        return {"the scripts run end to end": False}
    asked = {q["custom_id"]: q["body"] for p in glob.glob(f"{folder}/requests/*.jsonl") for q in map(json.loads, open(p, encoding="utf-8"))}
    window = set(s.turn_id[pd.to_datetime(raw.set_index("turn_id").sent_at.loc[s.turn_id], utc=True, format="ISO8601").values
                           >= np.datetime64("2025-11-01")])
    text = raw.set_index("turn_id").text
    out["one request per user request since November 2025, with its own text"] = set(asked) == window and \
        all(b["input"] == text[k] and b["model"] == "gpt-5-mini" and "reasoning" not in b for k, b in asked.items())
    everything = "".join(open(p, encoding="utf-8").read() for p in glob.glob(f"{folder}/*/requests_*.jsonl"))
    out["no account id in the request files"] = "acct-" not in everything
    th = {q["custom_id"]: q["body"] for p in glob.glob(f"{folder}/thread/*.jsonl") for q in map(json.loads, open(p, encoding="utf-8"))}
    when = pd.to_datetime(raw.sent_at, utc=True, format="ISO8601")
    order = {h: list(g.turn_id) for h, g in raw.assign(when=when).sort_values("when").groupby("thread_id")}
    home = raw.set_index("turn_id").thread_id
    out["the thread option shows the earlier requests of the same thread and no later one"] = set(th) == window and all(
        re.findall(r"request (t\d{6})", b["input"]) == order[home[k]][:order[home[k]].index(k) + 1]
        and b["reasoning"] == {"effort": "minimal"} for k, b in th.items())
    out["the pasted prompt is in every request, on one line"] = {b["instructions"] for b in [*asked.values(), *th.values()]} == {TEST_PROMPT}

    rated = answer(folder, truth)
    r = run(code, "03_read_answers.py", "--sample", f"{folder}/sample.csv", "--answers", *sorted(glob.glob(f"{folder}/answers/*.jsonl")),
            "--out", f"{folder}/ratings.csv", "--failed", f"{folder}/failed.csv")
    if r.returncode:
        return {**out, "the scripts run end to end": False}
    got = pd.read_csv(f"{folder}/ratings.csv", dtype={"turn_id": str}).set_index("turn_id").minutes.to_dict()
    bad = set(pd.read_csv(f"{folder}/failed.csv", dtype=str).turn_id)
    out["every answer is read, and every failure is listed"] = got == {k: float(v) for k, v in rated.items()} and bad == set(asked) - set(rated)

    for name, opts, strict, zero in (("default", [], "0", "keep"), ("--strict", ["--strict"], "1", "keep"),
                                     ("--zero drop", ["--zero", "drop"], "0", "drop")):
        d = f"{folder}/res_{strict}_{zero}"
        r = run(code, "04_figure6.py", "--sample", f"{folder}/sample.csv", "--ratings", f"{folder}/ratings.csv", "--out-dir", d,
                *opts, *([] if name == "default" else ["--no-plot"]))
        q = subprocess.run(["Rscript", f"{HERE}/second.R", folder, strict, zero], capture_output=True, text=True)
        same = r.returncode == 0 and q.returncode == 0
        if same:
            A, B = pd.read_csv(f"{d}/figure6a.csv"), pd.read_csv(f"{d}/figure6b.csv")
            cols = ["30m+", "1h+", "4h+", "8h+"]
            same = close(A[["users"] + cols], np.loadtxt(f"{folder}/r_a.txt")) and close(B[["requests"] + cols], np.loadtxt(f"{folder}/r_b.txt"))
            same = same and list(A.month) == ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]
            if name == "default":
                t = open(f"{d}/text_numbers.txt").read()
                a = A.set_index("month")["8h+"]
                same = same and f"8h+: 2025-12 {a['2025-12']:.1f}%, 2026-05 {a['2026-05']:.1f}%" in t
        out[f"both panels equal the second calculation in R ({name})"] = bool(same)
    r = run(code, "05_validation.py", "--problems", f"{folder}/problems.csv")
    c = np.loadtxt(f"{folder}/r_c.txt")
    out["the two validation correlations equal R's"] = re.findall(r"correlation (-?[\d.]+)", r.stdout) == [f"{x:.2f}" for x in c]
    out["the scripts run end to end"] = True
    return out


def stops(code, folder):
    """Files with a mistake must stop the scripts."""
    base = dict(acc=[["a", "Plus", 1, 0]], turns=[["t1", "h", "a", "2026-05-01T00:00:00Z", "x"]])
    def sample(acc, turns):
        write(f"{folder}/x.csv", ["user_id", "plan", "training_opt_in", "openai_staff"], acc)
        write(f"{folder}/y.csv", ["turn_id", "thread_id", "user_id", "sent_at", "text"], turns)
        return run(code, "01_sample.py", "--accounts", f"{folder}/x.csv", "--turns", f"{folder}/y.csv", "--out", f"{folder}/z.csv", "--share", 1)
    fine = sample(**base).returncode == 0
    cases = [dict(base, acc=[["a", "Team", 1, 0]]), dict(base, acc=base["acc"] * 2), dict(base, turns=base["turns"] * 2),
             dict(base, turns=[["t1", "h", "a", "yesterday", "x"]])]
    caught = all("STOPPED" in sample(**c).stderr for c in cases)
    sample(**base)
    def read(rows):
        open(f"{folder}/w.jsonl", "w").writelines(json.dumps(r) + "\n" for r in rows)
        return run(code, "03_read_answers.py", "--sample", f"{folder}/z.csv", "--answers", f"{folder}/w.jsonl", "--out", f"{folder}/v.csv", "--failed", f"{folder}/u.csv")
    fine = fine and read([good_answer("t1", 5)]).returncode == 0
    caught = caught and "STOPPED" in read([good_answer("t9", 5)]).stderr and "STOPPED" in read([good_answer("t1", 5)] * 2).stderr
    write_prompt = lambda text: open(f"{folder}/p.txt", "w", encoding="utf-8").write(text)
    ask = lambda n: run(code, "02_prepare_requests.py", "--sample", f"{folder}/z.csv", "--out-dir", f"{folder}/q{n}", "--prompt", f"{folder}/p.txt")
    write_prompt(TEST_PROMPT); fine = fine and ask(0).returncode == 0
    write_prompt("PASTE HERE the prompt"); caught = caught and "STOPPED" in ask(1).stderr
    write_prompt("\n"); caught = caught and "STOPPED" in ask(2).stderr
    return fine and caught


# One planted error per line: file, text, replacement.
ERRORS = [
    ("common.py", '"plus", "pro"}', '"plus", "pro", "business"}'),
    ("common.py", '("8h+", 480)', '("8h+", 420)'),
    ("02_prepare_requests.py", '"instructions": prompt', '"instructions": ""'),
    ("common.py", "skiprows=int(note)", 'comment="#"'),
    ("01_sample.py", '(acc.training_opt_in == "1")', '(acc.training_opt_in != "2")'),
    ("01_sample.py", ' & (acc.openai_staff == "0")', ""),
    ("01_sample.py", '["thread_id", "when", "turn_id"]', '["thread_id", "sent_at", "turn_id"]'),
    ("01_sample.py", ".cumcount() + 1", ".cumcount()"),
    ("01_sample.py", "local = t.when.dt.tz_convert(a.timezone)", 'local = t.when.dt.tz_convert("Asia/Tokyo")'),
    ("02_prepare_requests.py", "thread, earlier = r.thread_id, []", "thread = r.thread_id"),
    ("02_prepare_requests.py", "if r.in_window != 1:", "if False:"),
    ("03_read_answers.py", " or value < 0", ""),
    ("03_read_answers.py", 'if b.get("status") != "completed":', "if False:"),
    ("03_read_answers.py", 'bad[k] = "no answer"', "pass"),
    ("04_figure6.py", "minutes >= limit", "minutes > limit"),
    ("04_figure6.py", '["month", "user_id"]).minutes.max()', '["month", "user_id"]).minutes.mean()'),
    ("04_figure6.py", "clip(upper=5)", "clip(upper=4)"),
    ("04_figure6.py", "d = d[d.minutes > 0]", "pass"),
    ("05_validation.py", "f(d.minutes[ok])", "d.minutes[ok]"),
]


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    root = tempfile.mkdtemp()
    def fresh(name):
        d = os.path.join(root, name); os.makedirs(d); return d
    try:
        lines = ["On made-up files. Passed or failed only; no number from these files is reported anywhere.", ""]
        res = checks(CODE, fresh("base"))
        res["files with a mistake, or a prompt that is not filled in, stop the scripts (8 cases)"] = stops(CODE, fresh("stops"))
        sys.path.insert(0, CODE)
        spec = importlib.util.spec_from_file_location("s", os.path.join(CODE, "01_sample.py"))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        hits = sum(m.draw(f"id{i}", "1") < 0.001 for i in range(1_000_000))
        res["the draw takes 1 in 1,000 of a million made-up ids, within 4 standard errors"] = abs(hits - 1000) < 127
        lines += [f"{'passed' if v else 'FAILED'}: {k}" for k, v in res.items()]
        lines += ["", "Planted errors (passed = the tests above catch it):"]
        for i, (name, old, new) in enumerate(ERRORS):
            c = os.path.join(root, f"code{i}")
            shutil.copytree(CODE, c, ignore=shutil.ignore_patterns("__pycache__"))
            t = open(f"{c}/{name}").read()
            assert t.count(old) == 1, (name, old, t.count(old))
            open(f"{c}/{name}", "w").write(t.replace(old, new))
            r = checks(c, fresh(f"d{i}"))
            lines.append(f"{'passed' if not all(r.values()) else 'FAILED'}: {name}: {old.strip()} -> {new.strip() or 'removed'}")
        open(f"{HERE}/RESULT.txt", "w").write("\n".join(lines) + "\n")
        print("\n".join(lines))
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main()
