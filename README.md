# Evals — an evaluation harness for the RAG

**One line:** 50 questions for the RAG, a scorer, and a readable
report saying how many it got right — e.g. **50/50**.

An AI feature is only as good as its measurements. This harness
takes the RAG from project 2 (`../rag-from-scratch`), asks it 50
questions, and scores every answer.

## What's in the test set

`questions.json` — 50 questions, each tagged with the document it
comes from:

- **45 fact questions** — things the RAG's documents actually
  contain (e.g. "Which planet is known as the Red Planet?",
  "How long is a year on Mars?"). Each one lists the keywords a
  correct answer must contain.
- **5 abstention questions** — things the documents do *not*
  contain (e.g. "What is the capital of France?"). These pass
  only when the RAG honestly says it does not know. A correct
  refusal counts exactly as much as a correct answer.

## How scoring works

- Fact question: **pass** when the answer contains every expected
  keyword (case-insensitive).
- Abstention question: **pass** when the answer says "I don't know".
- The report shows the total score (e.g. 50/50), accuracy, separate
  fact/abstention counts, every question with its answer and source,
  and a failures list with the reason each one failed.

## Tech stack

- Python 3.10+ standard library only — no third-party packages
- Imports the RAG directly (`../rag-from-scratch/rag.py`), so the
  score always measures the real system, not a copy of it

## Run it

```bash
cd evals

# Run all 50 questions and print the report
python3 evaluate.py

# The same report is also saved to eval_report.md
```

## Latest result

**Score: 50/50 (100.0%)** — 45/45 fact questions correct,
5/5 correct refusals. See `eval_report.md` for the full report
(regenerated on every run).

## Project structure

```
evals/
├── evaluate.py       # runs the questions, scores, prints + saves the report
├── questions.json    # the 50-question test set
├── eval_report.md    # latest report (regenerated on every run)
├── requirements.txt  # empty — standard library only
└── README.md
```

## HTTP backend

`backend/` serves the evaluation harness over HTTP with FastAPI +
uvicorn. `POST /run` executes the real `evaluate.py` (all 50
questions, scored by its own `score_answer`) and returns the score
plus per-question results; `GET /report` returns the last saved
report without re-running anything.

```bash
cd evals
# The harness itself is stdlib-only; the backend adds FastAPI + uvicorn:
pip install -r backend/requirements.txt

# Start the server
uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Endpoints:

| Endpoint | What it does |
|---|---|
| `GET /health` | Status and whether a report has been saved |
| `POST /run` | Run the full 50-question evaluation; returns score, accuracy, fact/abstention splits, per-question results, and the report text (also saves `eval_report.md`) |
| `GET /report` | Return the last saved `eval_report.md` (404 until the first run) |

```bash
curl -X POST http://127.0.0.1:8000/run
# -> {"score": 50, "total": 50, "accuracy": 100.0,
#     "fact_correct": 45, "fact_total": 45,
#     "abstain_correct": 5, "abstain_total": 5,
#     "results": [{"id": 1, "type": "fact", "question": "...",
#                  "passed": true, "answer": "...", "source": "sun.txt"}, ...]}

curl http://127.0.0.1:8000/report
# -> {"score": 50, "total": 50, "report": "# RAG Evaluation Report\n\n**Score: 50/50 ..."}
```

Note: each `POST /run` re-runs the whole harness and overwrites
`eval_report.md`, exactly like running `python3 evaluate.py`.

## Honest limits

- Keyword matching is a rough check: an answer can contain the
  right keyword in a wrong sentence and still pass, and a right
  answer worded unusually can fail. It measures retrieval, not
  deep understanding.
- The test set only covers the sample solar-system documents. Add
  your own questions to `questions.json` when the documents change.
