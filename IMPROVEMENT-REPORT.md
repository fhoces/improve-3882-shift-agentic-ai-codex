# Improvement report: the complexity of requests to Codex

| | |
|---|---|
| Study | The Shift to Agentic AI: Evidence from Codex |
| Authors | Drew Johnston, David Holtz, Alex Martin Richmond, Christopher Ong, Prasanna Tambe and Aaron Chatterji, 2026 |
| Version used | arXiv 2606.26959, version 1, 25 June 2026, https://arxiv.org/abs/2606.26959v1 |
| Census score before | 3 of 7: code and data not published; the data are OpenAI's private records |
| Census score after | 4 of 7, mark "our code": code now exists, and it cannot run without the private records |
| Date | 23 December 2026 |
| Done by | Claude Opus 5.6, under the census project's improvement protocol |
| Cost | 3.43 dollars at API list prices: 2.10 for the searches, the code and its checks and 1.33 for the second check and this repository |

## 1. Summary
The authors published neither code nor data. This work adds Python code, written from the paper, that goes from Codex usage records to the share of users with a request worth 8 hours of human work. The score moves to 4 because code now exists that a holder of the records can run. No result of the paper has been reproduced.

## 2. What the authors published
The paper and its TeX source on arXiv. The source holds the figures as pictures and a file of the numbers printed in the text. Places searched on 23 December 2026:
- DataCite, which covers Harvard Dataverse, openICPSR, Zenodo and Dryad: no candidate.
- GitHub: three repository searches found one report on the paper by another person. OpenAI's own repositories and four accounts that carry an author's name: nothing for this paper.
- Zenodo: unrelated records only.
- Hugging Face, the data sets of OpenAI: none on Codex use.
- arXiv: version 1 only, with no link to code or data.
- The web pages of Drew Johnston, David Holtz and Prasanna Tambe: no code or data for this paper.
- OpenAI Signals, the company's page for its economic research: a link to the paper only.
- OSF: not asked, since it refuses scripts. A search on 22 December 2026 gave no answer.

## 3. What was improved
- The code (`improved/code/`): the sample of accounts, the rating requests, the reading of the answers, and both panels of Figure 6. The rating step prepares files for the model and reads its answers. No call was made. The prompt is the one of Appendix F (page 49 of the paper). It is the authors' text and is not in the repository: `improved/code/prompt.txt` is a placeholder to fill from that page.
- The two correlations of the authors' validation on Codeforces problems (Figure A9), from a table of rated problems.
- The input layout (`improved/out/layout.md`) and the list of choices (`improved/out/choices.tsv`).
- The points of the printed Figure 6, read from the authors' picture files (`improved/out/figure6a_read.csv` and `figure6b_read.csv`). They give a holder of the records all 44 points to compare with. The text prints four.

## 4. How it was checked
By the agent that wrote the code, and again on the same day by a second agent that did not write it:
- On the printed figure (`improved/out/checks_printed.txt`). The six points of Figure 6a that the authors print as numbers were read from the picture within 0.1 of the printed value. For the main output: 2.1 read and 2.1 printed for December 2025, 25.7 read and 25.6 printed for May 2026.
- A second reading of the 44 points, with another method, gives the same values within 0.2.
- The two 8-hour shares printed on page 13 give 25.6 / 2.1 = 12.2, from December 2025 to May 2026. The abstract (page 1) says "nearly tenfold" since the start of the year.
- These checks use the authors' results. They show how the text follows from the figure, not that the figure follows from the records. They add nothing to the score.
- On made-up files (`improved/test/RESULT.txt`): 13 tests, all passed. Both panels equal a second calculation in R, under three settings. The test uses a made-up prompt. Nineteen errors planted in copies of the code are all caught. No number from these files is reported.
- The prompt, copied from page 49 of the paper into the placeholder, was accepted by the script as the text of that page.
- The second agent found one error and corrected it: a request with a # in it could be cut at that sign, or stop the script. The test now holds such requests, and the earlier code fails it.

Not checked: any result of the paper on real records, and the format of the rating requests against the live service. The format follows OpenAI's published interface files.

## 5. What it does not do
- It does not reproduce the 2.1 and 25.6 percent, or any other result.
- It is not the authors' program, which may differ in ways the paper does not say.
- It does not cover the paper's first number, the fivefold growth in active users, nor its results on tasks, personas, skills, run time or parallel agents.
- It does not say whether the model's estimates of human time are right.

## 6. Choices the paper does not state
Details are in `improved/out/choices.tsv`. The ones that can move the share:
- The model sees each request alone. With --context thread it also sees the earlier requests of the thread.
- The reasoning effort is the model's default. The paper gives none for this prompt.
- A request at exactly 8 hours counts. The switch --strict leaves it out. The text says "at least" for one hour, and the abstract says "more than eight hours".
- A user whose only requests are rated 0 minutes counts as active. The switch --zero drop leaves such requests out.
- February and March 2026 are partial in the paper, which does not say which days are missing.

## 7. How to get the data
- The usage records are held by OpenAI. The paper names no way to ask for them. None was requested.
- The ratings need paid calls to gpt-5-mini on the text of the requests.
- The scores and solve times of Codeforces problems are public, at https://codeforces.com/apiHelp. They were not fetched.
- A place to look for similar public records is SWE-chat, a set of real coding sessions that the paper cites (https://huggingface.co/datasets/SALT-NLP/SWE-chat). It covers developers who share their sessions and several tools, not a sample of Codex users. It was not used.

The repository holds no data.

## 8. How to run it
Python 3 with numpy, pandas, matplotlib and Pillow; R for the test. First paste the prompt of Appendix F (page 49) into `code/prompt.txt`. Tested with Python 3.11. From the folder `improved/`:

```
python3 code/01_sample.py --accounts accounts.csv --turns turns.csv --out sample.csv
python3 code/02_prepare_requests.py --sample sample.csv --out-dir requests
python3 code/03_read_answers.py --sample sample.csv --answers answers/*.jsonl --out ratings.csv --failed failed.csv
python3 code/04_figure6.py --sample sample.csv --ratings ratings.csv --out-dir results
python3 code/read_figure6.py --source inputs/arxiv-source.tar.gz --out-dir out
python3 test/run_test.py
```

The first four lines need OpenAI's records, and the third needs the model's answers. The fifth needs the paper's source from https://arxiv.org/src/2606.26959v1. The last needs no input.

## 9. Files
- `improved/code/`: the scripts, and the placeholder for the prompt. `improved/test/`: the tests and their result. `improved/out/`: the input layout, the choices, the points of the figure and the check on them. `improved/inputs/SOURCES.tsv`: the addresses of the files that were read.
- Nothing of the authors is here: they published no code or data. The paper, with its prompt, is at the address above.
