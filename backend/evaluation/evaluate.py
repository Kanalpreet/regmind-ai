"""Four-label evaluation of /detect-conflict.

Usage (API server must be running):
    python -m backend.evaluation.evaluate                     # validated dataset
    python -m backend.evaluation.evaluate --dataset original  # original labels

Results go to results_4label_<dataset>.json. The original results.json
(binary evaluation, 2026-07-18) is never overwritten.

The datasets are small (11 or 13 cases). Report the counts, not an accuracy
claim.
"""

import argparse
import datetime
import json
from collections import Counter
from pathlib import Path

LABELS = ["CONFLICT", "STRICTER", "ALIGNED", "UNCLEAR"]

API_URL = "http://127.0.0.1:8000/detect-conflict"

HERE = Path(__file__).parent

DATASETS = {
    "validated": HERE / "ground_truth_validated.json",
    "original": HERE / "ground_truth.json",
}


def predicted_label(prediction):
    """Classification from an API response.

    Responses without a valid classification count as UNCLEAR, never as a
    "no conflict" label.
    """

    label = prediction.get("classification")

    return label if label in LABELS else "UNCLEAR"


def score(cases, predictions):
    """cases: list of {id, label}; predictions: {id: api_response or None}."""

    rows = []
    confusion = {e: Counter() for e in LABELS}
    binary = Counter()

    for case in cases:

        expected = case["label"]
        prediction = predictions.get(case["id"])

        if prediction is None:
            rows.append({"id": case["id"], "expected": expected, "predicted": None,
                         "outcome": "REQUEST_FAILED"})
            continue

        predicted = predicted_label(prediction)
        confusion[expected][predicted] += 1

        exp_conflict = expected == "CONFLICT"
        pred_conflict = predicted == "CONFLICT"
        binary[("T" if exp_conflict == pred_conflict else "F") + ("P" if pred_conflict else "N")] += 1

        rows.append({
            "id": case["id"],
            "expected": expected,
            "predicted": predicted,
            "outcome": "MATCH" if predicted == expected else "MISMATCH",
            "needs_review": prediction.get("needs_review"),
            "validation_errors": prediction.get("validation_errors", []),
            "cited_source_ids": prediction.get("cited_source_ids", []),
            "risk_level": prediction.get("risk_level"),
            "reason": prediction.get("reason"),
        })

    scored = [r for r in rows if r["outcome"] != "REQUEST_FAILED"]

    summary = {
        "cases": len(cases),
        "scored": len(scored),
        "request_failed": len(rows) - len(scored),
        "exact_label_matches": sum(r["outcome"] == "MATCH" for r in scored),
        "validation_failures": sum(bool(r["validation_errors"]) for r in scored),
        "uncited_non_unclear": sum(
            r["predicted"] != "UNCLEAR" and not r["cited_source_ids"] for r in scored
        ),
        "confusion_matrix_expected_by_predicted": {
            e: {p: confusion[e][p] for p in LABELS} for e in LABELS
        },
        "binary_conflict_counts": {k: binary[k] for k in ("TP", "FP", "TN", "FN")},
    }

    return summary, rows


def main():

    import requests

    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=DATASETS, default="validated")
    args = parser.parse_args()

    data = json.loads(DATASETS[args.dataset].read_text(encoding="utf-8"))
    cases = data["clauses"]

    predictions = {}

    for case in cases:
        print(f"Evaluating {case['id']}...")
        try:
            response = requests.post(API_URL, json={"query": case["internal_clause"]}, timeout=120)
            predictions[case["id"]] = response.json() if response.status_code == 200 else None
            if response.status_code != 200:
                print(f"  request failed: HTTP {response.status_code}")
        except requests.RequestException as e:
            predictions[case["id"]] = None
            print(f"  request failed: {e}")

    summary, rows = score(cases, predictions)

    print("\n" + "=" * 50)
    print(f"RegMind AI four-label evaluation ({args.dataset} dataset)")
    print("=" * 50)
    print(f"Cases scored        : {summary['scored']} of {summary['cases']}")
    print(f"Exact label matches : {summary['exact_label_matches']}")
    print(f"Validation failures : {summary['validation_failures']}")
    print("Expected -> predicted:")
    for e, row in summary["confusion_matrix_expected_by_predicted"].items():
        print(f"  {e:9} " + "  ".join(f"{p}={n}" for p, n in row.items()))
    print("Note: small dataset; these counts are a regression check, not an accuracy estimate.")

    out = HERE / f"results_4label_{args.dataset}.json"
    out.write_text(json.dumps({
        "run_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "dataset": str(DATASETS[args.dataset].name),
        "summary": summary,
        "predictions": rows,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Results saved to {out}")


if __name__ == "__main__":
    main()
