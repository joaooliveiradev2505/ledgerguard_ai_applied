from evals.run_evals import run_evaluation_suite


def test_golden_dataset_evals_meet_quality_gates() -> None:
    summary = run_evaluation_suite()
    m = summary["metrics"]

    assert m["total_cases"] == 18
    assert m["schema_adherence_rate_pct"] == 100.0
    assert m["discrepancy_recall_pct"] >= 95.0
    assert m["false_positive_rate_pct"] == 0.0
    assert m["evidence_grounding_rate_pct"] == 100.0
