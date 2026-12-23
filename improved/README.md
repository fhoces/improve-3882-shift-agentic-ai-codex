# The share of Codex users who hand over a day of work

Code written from the paper "The Shift to Agentic AI: Evidence from Codex" (Johnston, Holtz, Martin Richmond, Ong, Tambe and Chatterji, 2026, https://arxiv.org/abs/2606.26959). The authors published no code and no data. This is not their program. The full account is in [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

The paper finds that 2.1 percent of active sampled individual users sent Codex a request worth 8 hours of human work in December 2025, and 25.6 percent in May 2026 (Figure 6a). The code goes from OpenAI's usage records to that figure. It cannot run without those records, which are private. No result of the paper has been reproduced here.

## Steps

| Script | What it does |
|---|---|
| `code/01_sample.py` | draws 0.1 percent of the individual accounts that allow training on their data, and keeps all their requests |
| `code/02_prepare_requests.py` | writes one rating request to gpt-5-mini per user request, with the prompt you paste into `code/prompt.txt`. It sends nothing |
| `code/prompt.txt` | a placeholder. Paste here the prompt of Appendix F (page 49 of the paper). It is the authors' text and is not copied here |
| `code/03_read_answers.py` | reads the model's answers into minutes, and lists every failure |
| `code/04_figure6.py` | both panels of Figure 6 and the numbers of the text |
| `code/05_validation.py` | the two correlations of Figure A9, from a table of rated Codeforces problems |
| `code/read_figure6.py` | reads the points of the printed Figure 6 from the authors' picture files and compares them with the text |
| `test/run_test.py` | runs steps 1 to 5 on made-up files and a made-up prompt, with a second calculation in R and planted errors |

## Run

Python 3 with numpy, pandas, matplotlib and Pillow. The test also needs R. First paste the prompt into `code/prompt.txt`. Step 2 stops when it is not there, and says whether it is the text of page 49.

```
python3 code/01_sample.py --accounts accounts.csv --turns turns.csv --out sample.csv
python3 code/02_prepare_requests.py --sample sample.csv --out-dir requests
```

Then send the files in `requests/` to the model. This is a paid call, and the files hold users' text. Put the answers in `answers/`.

```
python3 code/03_read_answers.py --sample sample.csv --answers answers/*.jsonl --out ratings.csv --failed failed.csv
python3 code/04_figure6.py --sample sample.csv --ratings ratings.csv --out-dir results
```

These two need no private data. The source file comes from https://arxiv.org/src/2606.26959v1.

```
python3 code/read_figure6.py --source inputs/arxiv-source.tar.gz --out-dir out
python3 test/run_test.py
```

The test takes about two minutes.

## Inputs, switches, targets

- `out/layout.md`: the input files, column by column.
- `out/choices.tsv`: every choice the paper does not state, and its switch.
- `out/figure6a_read.csv`, `out/figure6b_read.csv`: the points of the printed figure, as targets for whoever holds the records.
- `out/checks_printed.txt`: the figure against the text.
- For `05_validation.py`: the paper prints 0.65 for the solve times and 0.69 for the difficulty score (page 50).
- Access to the records: OpenAI decides. The paper names no way to ask. Its corresponding author is Drew Johnston.
