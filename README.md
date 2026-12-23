# Improvement of "The Shift to Agentic AI: Evidence from Codex" (Johnston, Holtz, Martin Richmond, Ong, Tambe and Chatterji)

arXiv 2606.26959, version 1, 25 June 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from Codex usage records to the share of users who send a request worth 8 hours of human work (Figure 6). The
records are private, so no result of the paper has been reproduced. Everything is in `improved/`. It holds none of the authors' materials and no
input data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2606.26959v1. The authors published no code and no data for it. Section 2 of the report lists the places
  searched.
- **The figures as pictures**: in the paper's source, https://arxiv.org/src/2606.26959v1.
- **The rating prompt**: Appendix F of the paper, page 49. It is the authors' text and is not copied here. Paste it into
  `improved/code/prompt.txt`.
- **The usage records**: private, held by OpenAI. The paper names no way to ask for them.
- **The ratings**: they need paid calls to gpt-5-mini on the text of the requests.
- **Codeforces problems**, for the validation in Figure A9 (public): https://codeforces.com/apiHelp.

## Running

Python 3 with numpy, pandas, matplotlib and Pillow, and R for the test. From `improved/`, with the paper's source in `inputs/`:

    python3 code/read_figure6.py --source inputs/arxiv-source.tar.gz --out-dir out   # the points of the printed Figure 6
    python3 test/run_test.py                                                         # made-up files, about two minutes

The steps that need the private records are in `improved/README.md`.
