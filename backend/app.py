"""Evals — FastAPI backend.

Runs the real evaluation harness in ``../evaluate.py`` (which scores
the RAG from ``../rag-from-scratch`` over all 50 questions in
``questions.json``) and serves the report it writes.

``POST /run`` executes the full evaluation and returns the score plus
per-question results, parsed from the ``eval_report.md`` the harness
itself saves. ``GET /report`` returns the last saved report without
re-running anything.
"""

import io
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

HERE = Path(__file__).parent
PROJECT_DIR = HERE.parent
sys.path.insert(0, str(PROJECT_DIR))

import evaluate  # noqa: E402

REPORT_PATH = PROJECT_DIR / "eval_report.md"

app = FastAPI(
    title="Evals",
    description="50-question evaluation harness for the RAG, over HTTP.",
)

_SCORE_RE = re.compile(r"\*\*Score: (\d+)/(\d+) \(([\d.]+)%\)\*\*")
_ROW_RE = re.compile(r"^\s*(\d+)\. \[(PASS|FAIL)\] \((\w+)\) (.+)$")
_ANSWER_RE = re.compile(r"^\s+-> (.+?)(?:\s+\(Source: (.+)\))?$")


class QuestionResult(BaseModel):
    id: int
    type: str
    question: str
    passed: bool
    answer: str | None = None
    source: str | None = None


class RunResponse(BaseModel):
    score: int
    total: int
    accuracy: float
    fact_correct: int
    fact_total: int
    abstain_correct: int
    abstain_total: int
    results: list[QuestionResult]
    report: str


class ReportResponse(BaseModel):
    report: str
    score: int | None = None
    total: int | None = None


def _parse_report(text: str) -> dict:
    """Parse the markdown report the harness writes into structured data."""
    score_m = _SCORE_RE.search(text)
    score = int(score_m.group(1)) if score_m else 0
    total = int(score_m.group(2)) if score_m else 0
    accuracy = float(score_m.group(3)) if score_m else 0.0

    results: list[QuestionResult] = []
    current: QuestionResult | None = None
    for line in text.splitlines():
        row_m = _ROW_RE.match(line)
        if row_m:
            current = QuestionResult(
                id=int(row_m.group(1)),
                type=row_m.group(3),
                question=row_m.group(4),
                passed=row_m.group(2) == "PASS",
            )
            results.append(current)
            continue
        ans_m = _ANSWER_RE.match(line)
        if ans_m and current is not None and current.answer is None:
            current.answer = ans_m.group(1)
            current.source = ans_m.group(2)
    return {
        "score": score,
        "total": total,
        "accuracy": accuracy,
        "results": results,
    }


def _split_counts(results: list[QuestionResult]) -> dict:
    fact = [r for r in results if r.type == "fact"]
    abstain = [r for r in results if r.type == "abstain"]
    return {
        "fact_correct": sum(r.passed for r in fact),
        "fact_total": len(fact),
        "abstain_correct": sum(r.passed for r in abstain),
        "abstain_total": len(abstain),
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "report_exists": REPORT_PATH.exists(),
        "report_path": str(REPORT_PATH),
    }


@app.post("/run", response_model=RunResponse)
def run_evaluation():
    # Run the real harness: it prints the report and saves it to
    # eval_report.md. Capture its stdout so the HTTP log stays clean.
    buf = io.StringIO()
    with redirect_stdout(buf):
        evaluate.main()
    report = REPORT_PATH.read_text(encoding="utf-8")
    parsed = _parse_report(report)
    counts = _split_counts(parsed["results"])
    return RunResponse(
        score=parsed["score"],
        total=parsed["total"],
        accuracy=parsed["accuracy"],
        results=parsed["results"],
        report=report,
        **counts,
    )


@app.get("/report", response_model=ReportResponse)
def get_report():
    if not REPORT_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="No report saved yet — call POST /run first.",
        )
    report = REPORT_PATH.read_text(encoding="utf-8")
    parsed = _parse_report(report)
    return ReportResponse(
        report=report, score=parsed["score"], total=parsed["total"]
    )
