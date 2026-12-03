import json
import math
from pathlib import Path
from typing import Dict, List, Sequence

try:
    from src.data_gen import generate_credit_datasets
except ModuleNotFoundError:
    from data_gen import generate_credit_datasets


def compute_psi(expected: Sequence[float], actual: Sequence[float], bins: int = 10) -> float:
    if not expected or not actual:
        return 0.0

    exp_sorted = sorted(expected)
    n_exp = len(exp_sorted)
    n_act = len(actual)

    edges: List[float] = [exp_sorted[0] - 1e-9]
    for b in range(1, bins):
        idx = min(n_exp - 1, int(b * n_exp / bins))
        val = exp_sorted[idx]
        if val > edges[-1]:
            edges.append(val)
    edges.append(max(exp_sorted[-1], max(actual)) + 1e-9)

    num_bins = len(edges) - 1
    exp_counts = [0] * num_bins
    act_counts = [0] * num_bins

    for x in expected:
        for i in range(num_bins):
            if edges[i] <= x < edges[i + 1]:
                exp_counts[i] += 1
                break

    for x in actual:
        for i in range(num_bins):
            if edges[i] <= x < edges[i + 1]:
                act_counts[i] += 1
                break

    eps = 1e-6
    psi = 0.0
    for c_exp, c_act in zip(exp_counts, act_counts):
        p_exp = max(eps, c_exp / n_exp)
        p_act = max(eps, c_act / n_act)
        psi += (p_act - p_exp) * math.log(p_act / p_exp)

    return round(max(0.0, psi), 4)


def compute_ks(sample_a: Sequence[float], sample_b: Sequence[float]) -> float:
    if not sample_a or not sample_b:
        return 0.0

    a_sorted = sorted(sample_a)
    b_sorted = sorted(sample_b)
    na, nb = len(a_sorted), len(b_sorted)

    i = j = 0
    max_diff = 0.0
    while i < na and j < nb:
        if a_sorted[i] <= b_sorted[j]:
            i += 1
        else:
            j += 1
        diff = abs((i / na) - (j / nb))
        if diff > max_diff:
            max_diff = diff

    return round(max_diff, 4)


def compute_gini_from_scores(scores: Sequence[float], targets: Sequence[float]) -> float:
    pairs = sorted(zip(scores, targets), key=lambda pair: pair[0])
    n = len(pairs)
    total_bad = sum(1 for _, y in pairs if y >= 0.5)
    total_good = n - total_bad
    if total_bad == 0 or total_good == 0:
        return 0.0

    cum_good = 0
    cum_bad = 0
    prev_fpr = 0.0
    prev_tpr = 0.0
    auc = 0.0

    for _, y in reversed(pairs):
        if y >= 0.5:
            cum_bad += 1
        else:
            cum_good += 1
        fpr = cum_good / total_good
        tpr = cum_bad / total_bad
        auc += (fpr - prev_fpr) * (tpr + prev_tpr) / 2.0
        prev_fpr, prev_tpr = fpr, tpr

    gini = 2.0 * auc - 1.0
    return round(max(-1.0, min(1.0, gini)), 4)


def psi_status(psi: float) -> str:
    if psi < 0.10:
        return "NORMAL"
    if psi < 0.25:
        return "IZLEME"
    return "KRITIK_DRIFT"


def evaluate_model_health(
    ref_rows: List[Dict[str, float]],
    cur_rows: List[Dict[str, float]],
    features: Sequence[str] = (
        "age",
        "monthly_income",
        "debt_to_income",
        "credit_utilization",
        "pd_score",
    ),
) -> Dict[str, object]:
    feature_reports = []
    for feat in features:
        ref_vals = [float(r[feat]) for r in ref_rows if feat in r]
        cur_vals = [float(r[feat]) for r in cur_rows if feat in r]
        psi = compute_psi(ref_vals, cur_vals)
        ks = compute_ks(ref_vals, cur_vals)
        ref_mean = sum(ref_vals) / len(ref_vals) if ref_vals else 0.0
        cur_mean = sum(cur_vals) / len(cur_vals) if cur_vals else 0.0

        feature_reports.append(
            {
                "feature": feat,
                "ref_mean": round(ref_mean, 4),
                "cur_mean": round(cur_mean, 4),
                "psi": psi,
                "ks": ks,
                "status": psi_status(psi),
            }
        )

    ref_pd = [float(r["pd_score"]) for r in ref_rows]
    cur_pd = [float(r["pd_score"]) for r in cur_rows]
    ref_y = [float(r["default_flag"]) for r in ref_rows]
    cur_y = [float(r["default_flag"]) for r in cur_rows]

    ref_gini = compute_gini_from_scores(ref_pd, ref_y)
    cur_gini = compute_gini_from_scores(cur_pd, cur_y)

    cur_avg_pd = sum(cur_pd) / len(cur_pd) if cur_pd else 0.0
    cur_odr = sum(cur_y) / len(cur_y) if cur_y else 0.0
    calibration_gap = round(abs(cur_avg_pd - cur_odr), 4)

    critical_count = sum(1 for item in feature_reports if item["status"] == "KRITIK_DRIFT")
    watch_count = sum(1 for item in feature_reports if item["status"] == "IZLEME")

    if critical_count > 0 or calibration_gap > 0.05:
        overall_action = "RECALIBRATE_OR_RETRAIN"
    elif watch_count > 0:
        overall_action = "INCREASE_MONITORING"
    else:
        overall_action = "APPROVE_AS_IS"

    return {
        "overall_action": overall_action,
        "critical_drift_features": critical_count,
        "watch_drift_features": watch_count,
        "ref_gini": ref_gini,
        "cur_gini": cur_gini,
        "gini_delta": round(cur_gini - ref_gini, 4),
        "cur_avg_pd": round(cur_avg_pd, 4),
        "cur_observed_default_rate": round(cur_odr, 4),
        "calibration_gap": calibration_gap,
        "features": feature_reports,
    }


def save_json_report(report: Dict[str, object], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    ref, cur = generate_credit_datasets()
    summary = evaluate_model_health(ref, cur)
    save_json_report(summary, Path("reports/health_report.json"))
    print("Genel Aksiyon:", summary["overall_action"])
