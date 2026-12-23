"""Write one rating request per user request, in the file format of OpenAI's Batch API. Nothing is sent.

  python3 code/02_prepare_requests.py --sample sample.csv --out-dir requests

First paste the prompt of Appendix F (page 49 of the paper) into code/prompt.txt. The script stops when it is not there.

Whoever holds the records uploads the files, or sends the same body through an internal pipeline. The account id is not
in the files. The text of the request is.
"""
import argparse, hashlib, json, os
import pandas as pd
from common import MODEL, PROMPT_SHA256, stop, need

SCHEMA = {"type": "object", "properties": {"minutes": {"type": "number"}}, "required": ["minutes"],
          "additionalProperties": False}
PER_FILE, BYTES_PER_FILE = 50_000, 190_000_000            # the interface takes 50,000 requests and 200 MB per file


def read_prompt(path):
    """The pasted prompt on one line, without the arrows that mark a broken line in the paper."""
    with open(path, encoding="utf-8") as f:
        text = " ".join(f.read().replace(",\u2192", " ").split())
    if not text or text.startswith("PASTE HERE"):
        stop(f"{path}: paste the prompt of Appendix F of the paper (page 49) first")
    same = hashlib.sha256(text.encode()).hexdigest() == PROMPT_SHA256
    print("prompt: the text of page 49" if same else "prompt: NOT the text of page 49")
    return text


def body(prompt, text, effort):
    b = {"model": MODEL, "instructions": prompt, "input": text,
         "text": {"format": {"type": "json_schema", "name": "human_minutes", "strict": True, "schema": SCHEMA}}}
    if effort:
        b["reasoning"] = {"effort": effort}
    return b


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sample", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--prompt", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompt.txt"))
    p.add_argument("--context", choices=["turn", "thread"], default="turn",
                   help="turn: the request alone. thread: the earlier requests of the thread come first")
    p.add_argument("--effort", default="", help="reasoning effort; empty leaves the model's default")
    a = p.parse_args()
    prompt = read_prompt(a.prompt)

    s = pd.read_csv(a.sample, dtype={"turn_id": str, "thread_id": str, "user_id": str, "text": str}, keep_default_na=False)
    need(s, ["turn_id", "thread_id", "turn_index", "in_window", "text"], "sample")
    s = s.sort_values(["thread_id", "turn_index"], kind="stable")
    os.makedirs(a.out_dir, exist_ok=True)
    if os.listdir(a.out_dir):
        stop(f"{a.out_dir} is not empty")
    n = files = size = 0
    out, thread, earlier = None, None, []
    for r in s.itertuples():
        if r.thread_id != thread:
            thread, earlier = r.thread_id, []
        earlier.append(r.text)
        if r.in_window != 1:
            continue
        text = r.text if a.context == "turn" else "\n\n".join(f"User: {x}" for x in earlier)
        line = json.dumps({"custom_id": r.turn_id, "method": "POST", "url": "/v1/responses",
                           "body": body(prompt, text, a.effort)}, ensure_ascii=False) + "\n"
        long = len(line.encode())
        if out is None or n % PER_FILE == 0 or size + long > BYTES_PER_FILE:
            if out:
                out.close()
            files, size, n = files + 1, 0, 0
            out = open(os.path.join(a.out_dir, f"requests_{files:04d}.jsonl"), "w", encoding="utf-8")
        out.write(line)
        n, size = n + 1, size + long
    if out:
        out.close()
    print(f"files written {files}")


if __name__ == "__main__":
    main()
