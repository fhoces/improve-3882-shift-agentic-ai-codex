"""Values shared by the scripts. Page and section numbers refer to arXiv 2606.26959, version 1."""
import sys
import pandas as pd

INDIVIDUAL_PLANS = {"free", "go", "plus", "pro"}          # footnote 3, page 2
ORGANIZATION_PLANS = {"business", "enterprise"}           # footnote 3, page 2
SAMPLE_SHARE = 0.001                                      # section 4.2, page 12; note of Figure 6, page 14
FIRST_DAY = "2025-11-01"                                  # "turns since November 2025", page 12
FIRST_MONTH, LAST_MONTH = "2025-12", "2026-05"            # the months drawn in Figure 6a
PANEL_B_MONTH = "2026-05"                                 # note of Figure 6
THRESHOLDS = [("30m+", 30), ("1h+", 60), ("4h+", 240), ("8h+", 480)]   # the four lines of Figure 6, in minutes
MODEL = "gpt-5-mini"                                      # Appendix F, page 49

# The prompt of Appendix F (page 49) is the authors' text and is not in this repository: see code/prompt.txt. This is the sha256 of the text the
# census project used, 75 words on one line.
PROMPT_SHA256 = "ea749b898af237feb54951dfa87e3f164d4712af5cd7376becec03fe47c84ac4"


def stop(message):
    sys.exit("STOPPED: " + message)


def read_table(path, **options):
    """A CSV file as it is. A # inside a request or an id is text, not a comment. Only the test files start with a note."""
    with open(path, encoding="utf-8") as f:
        note = f.readline().startswith("# MADE UP")
    return pd.read_csv(path, skiprows=int(note), **options)


def need(frame, columns, name):
    missing = [c for c in columns if c not in frame.columns]
    if missing:
        stop(f"{name} lacks the columns {missing}")
