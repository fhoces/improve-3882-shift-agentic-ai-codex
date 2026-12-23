# Input files

Both are CSV files with a header line. OpenAI holds the records behind them. The column names are ours.

## accounts.csv, one line per account

| Column | Meaning | Paper |
|---|---|---|
| user_id | the account | |
| plan | Free, Go, Plus or Pro (individual); Business or Enterprise (organization) | footnote 3, page 2 |
| training_opt_in | 1 if the user allows the data to be used for model training, else 0 | section 4.2, page 12 |
| openai_staff | 1 for OpenAI workers, a separate group in the paper, else 0 | page 2 |

## turns.csv, one line per user request to Codex

| Column | Meaning | Paper |
|---|---|---|
| turn_id | the request, unique | |
| thread_id | the thread it belongs to; one thread has one account | Figure 6b, page 14 |
| user_id | the account | |
| sent_at | date and time, ISO 8601 with the offset; a time with no offset is read as UTC | |
| text | what the user sent, as logged. The prompt tells the model to ignore wrapper text, so it need not be cleaned | page 49 |

Give every request of a thread, also those before November 2025. The position in the thread counts from its first message.

## problems.csv, for the validation (Figure A9), one line per Codeforces problem

problem_id; minutes (the estimate of gpt-5-mini); rating (the difficulty score); fastest_1 to fastest_5 (the five shortest solve times, in minutes). The scores and times are public at https://codeforces.com/apiHelp. The estimates need paid model calls.

# Files between the steps

| File | Written by | Holds |
|---|---|---|
| sample.csv | 01_sample.py | the requests of the sampled accounts, with month, day and position in the thread |
| requests/requests_0001.jsonl and on | 02_prepare_requests.py | one rating request per user request, in OpenAI's Batch API format |
| answers | OpenAI's Batch API | not made here: the call is paid and the text is private |
| ratings.csv, failed.csv | 03_read_answers.py | minutes per request; requests with no usable answer, with the reason |
| figure6a.csv, figure6b.csv, text_numbers.txt | 04_figure6.py | the two panels and the numbers of the text |
