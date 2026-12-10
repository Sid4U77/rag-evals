#!/usr/bin/env python3
"""Evals — an evaluation harness for the RAG (project 2).

It asks the RAG 50 questions from questions.json and scores it:
- "fact" questions pass when the answer contains every expected
  keyword (case-insensitive).
- "abstain" questions pass when the RAG says it does not know
  (a correct refusal is worth as much as a correct answer).

Prints a readable report (X/50, accuracy, per-question results)
and writes the same report to eval_report.md next to this script.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
RAG_DIR = HERE.parent / "rag-from-scratch"

sys.path.insert(0, str(RAG_DIR))
from rag import RAG  # noqa: E402


def score_answer(question, result):
    """Return (passed, reason)."""
    answer = result["answer"].lower()
    if question["type"] == "abstain":
        if "don't know" in answer:
            return True, "correctly said it does not know"
        return False, "answered instead of saying it does not know"
    missing = [kw for kw in question["expected"] if kw.lower() not in answer]
    if not missing:
        return True, "all expected keywords present"
    return False, f"missing keyword(s): {', '.join(missing)}"


def main():
    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    rag = RAG(RAG_DIR / "docs")
    print(f"Evaluating RAG over {len(questions)} questions "
          f"({len(rag.chunks)} facts indexed)\n")

    rows = []
    correct = 0
    for q in questions:
        result = rag.answer(q["question"])
        passed, reason = score_answer(q, result)
        correct += int(passed)
        rows.append({
            "id": q["id"],
            "type": q["type"],
            "question": q["question"],
            "passed": passed,
            "reason": reason,
            "answer": result["answer"],
            "source": result["source"],
        })

    total = len(questions)
    accuracy = 100.0 * correct / total if total else 0.0

    lines = []
    lines.append("# RAG Evaluation Report\n")
    lines.append(f"**Score: {correct}/{total} ({accuracy:.1f}%)**\n")
    lines.append(f"Fact questions: "
                 f"{sum(r['passed'] for r in rows if r['type'] == 'fact')}/"
                 f"{sum(1 for r in rows if r['type'] == 'fact')} correct")
    lines.append(f"Abstention questions: "
                 f"{sum(r['passed'] for r in rows if r['type'] == 'abstain')}/"
                 f"{sum(1 for r in rows if r['type'] == 'abstain')} correct refusals\n")
    lines.append("## Per-question results\n")
    for r in rows:
        mark = "PASS" if r["passed"] else "FAIL"
        lines.append(f"{r['id']:>2}. [{mark}] ({r['type']}) {r['question']}")
        lines.append(f"    -> {r['answer']}"
                     + (f"  (Source: {r['source']})" if r["source"] else ""))
        if not r["passed"]:
            lines.append(f"    !! {r['reason']}")
    failures = [r for r in rows if not r["passed"]]
    lines.append("\n## Failures\n")
    if failures:
        for r in failures:
            lines.append(f"- Q{r['id']}: {r['question']} — {r['reason']}")
    else:
        lines.append("None — every question passed.")

    report = "\n".join(lines)
    print(report)
    (HERE / "eval_report.md").write_text(report, encoding="utf-8")
    print(f"\nReport saved to {HERE / 'eval_report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
