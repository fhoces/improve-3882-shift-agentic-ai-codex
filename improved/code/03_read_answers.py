"""Read the model's answers into minutes per request.

  python3 code/03_read_answers.py --sample sample.csv --answers answers/*.jsonl --out ratings.csv --failed failed.csv

An answer that is missing, cut, refused or not a number of 0 or more is a failure. It is listed, never guessed.
"""
import argparse, json, math
import pandas as pd
from common import stop


def answer_text(b):
    """The text of the answer in the body of a Responses call."""
    if b.get("status") != "completed":
        raise ValueError(f"status {b.get('status')}")
    texts = []
    for item in b.get("output", []):
        if item.get("type") != "message":
            continue
        for c in item.get("content", []):
            if c.get("type") == "refusal":
                raise ValueError("refusal")
            if c.get("type") == "output_text":
                texts.append(c["text"])
    if not texts:
        raise ValueError("no text")
    return "".join(texts)


def minutes(record):
    if record.get("error"):
        raise ValueError(f"error {record['error'].get('code')}")
    response = record.get("response") or {}
    if response.get("status_code") != 200:
        raise ValueError(f"status code {response.get('status_code')}")
    try:
        value = json.loads(answer_text(response["body"]))["minutes"]
    except (KeyError, TypeError, json.JSONDecodeError):
        raise ValueError("answer not in the schema")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("not a number of 0 or more")
    return float(value)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sample", required=True)
    p.add_argument("--answers", required=True, nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--failed", required=True)
    a = p.parse_args()

    s = pd.read_csv(a.sample, dtype={"turn_id": str}, usecols=["turn_id", "in_window"])
    asked = set(s.turn_id[s.in_window == 1])
    good, bad = {}, {}
    for path in a.answers:
        for line in open(path, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            k = r["custom_id"]
            if k not in asked:
                stop(f"an answer to a request that is not in the sample: {k}")
            if k in good:
                stop(f"two answers to one request: {k}")
            try:
                good[k] = minutes(r)
                bad.pop(k, None)                          # a second try that worked replaces the failed one
            except ValueError as e:
                bad[k] = str(e)
    for k in asked - set(good) - set(bad):
        bad[k] = "no answer"
    pd.DataFrame(sorted(good.items()), columns=["turn_id", "minutes"]).to_csv(a.out, index=False)
    pd.DataFrame(sorted(bad.items()), columns=["turn_id", "why"]).to_csv(a.failed, index=False)
    print(f"requests {len(asked)}, rated {len(good)}, failed {len(bad)}")


if __name__ == "__main__":
    main()
