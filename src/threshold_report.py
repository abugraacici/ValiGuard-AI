from pathlib import Path
from typing import Dict, List, Sequence

try:
    from src.data_gen import generate_credit_datasets
    from src.drift_metrics import evaluate_model_health, save_json_report
except ModuleNotFoundError:
    from data_gen import generate_credit_datasets
    from drift_metrics import evaluate_model_health, save_json_report


def optimize_cutoff(
    scores: Sequence[float],
    targets: Sequence[float],
    loss_fn: float = 10.0,
    cost_fp: float = 1.0,
    thresholds: Sequence[float] | None = None,
) -> Dict[str, object]:
    if thresholds is None:
        thresholds = [round(0.10 + 0.02 * i, 2) for i in range(41)]

    n = len(scores)
    if n == 0 or len(targets) != n:
        return {"best_cutoff": 0.5, "best_expected_loss": 0.0, "candidates": []}

    best_entry: Dict[str, float] | None = None
    candidates: List[Dict[str, float]] = []

    for cut in thresholds:
        tp = fp = tn = fn = 0
        for s, y in zip(scores, targets):
            pred_bad = 1 if s >= cut else 0
            actual_bad = 1 if y >= 0.5 else 0
            if pred_bad == 1 and actual_bad == 1:
                tp += 1
            elif pred_bad == 1 and actual_bad == 0:
                fp += 1
            elif pred_bad == 0 and actual_bad == 0:
                tn += 1
            else:
                fn += 1

        expected_loss = (fn * loss_fn + fp * cost_fp) / n
        reject_rate = (tp + fp) / n
        bad_capture_rate = tp / (tp + fn) if (tp + fn) > 0 else 0.0

        row = {
            "cutoff": round(cut, 4),
            "reject_rate": round(reject_rate, 4),
            "bad_capture_rate": round(bad_capture_rate, 4),
            "fp_count": float(fp),
            "fn_count": float(fn),
            "expected_loss_per_loan": round(expected_loss, 4),
        }
        candidates.append(row)

        if best_entry is None or row["expected_loss_per_loan"] < best_entry["expected_loss_per_loan"]:
            best_entry = row

    assert best_entry is not None
    return {
        "best_cutoff": best_entry["cutoff"],
        "best_expected_loss_per_loan": best_entry["expected_loss_per_loan"],
        "reject_rate_at_best": best_entry["reject_rate"],
        "bad_capture_rate_at_best": best_entry["bad_capture_rate"],
        "candidates": candidates,
    }


def build_markdown_report(
    health: Dict[str, object],
    cutoff_info: Dict[str, object],
) -> str:
    lines: List[str] = [
        "# ValiGuard-AI — Model Validasyon ve Esik Analiz Raporu",
        "",
        "## 1. Yonetici Ozeti",
        f"- **Genel Aksiyon:** `{health['overall_action']}`",
        f"- **Kritik Drift Degisken Sayisi:** `{health['critical_drift_features']}` | **Izleme:** `{health['watch_drift_features']}`",
        f"- **Gini (Referans -> Guncel):** `{health['ref_gini']}` -> `{health['cur_gini']}` (`Delta: {health['gini_delta']}`)",
        f"- **Ortalama PD vs. Gerceklesen Temerrut (ODR):** `{health['cur_avg_pd']}` vs. `{health['cur_observed_default_rate']}` (`Kalibrasyon Farki: {health['calibration_gap']}`)",
        f"- **Onerilen Karar Esigi (Cutoff):** `{cutoff_info['best_cutoff']}` (`Tahmini Ret Orani: {cutoff_info['reject_rate_at_best']}`, `Temerrut Yakalama: {cutoff_info['bad_capture_rate_at_best']}`)",
        "",
        "## 2. Degisken Bazli Istikrarlilik (PSI & KS)",
        "| Degisken | Referans Ort. | Guncel Ort. | PSI | KS | Durum |",
        "|---|---:|---:|---:|---:|---|",
    ]

    features: List[Dict[str, object]] = health["features"]  # type: ignore[assignment]
    for feat in features:
        lines.append(
            f"| `{feat['feature']}` | {feat['ref_mean']} | {feat['cur_mean']} | "
            f"{feat['psi']} | {feat['ks']} | **{feat['status']}** |"
        )

    lines.extend(
        [
            "",
            "## 3. Validasyon Yorumu",
            "- `PSI < 0.10` normal dagilim, `0.10 - 0.25` yakindan izleme, `> 0.25` kritik kayma olarak degerlendirilir.",
            "- Kalibrasyon farki ve kritik drift tespit edildiginde esik optimizasyonunun tek basina yeterli olmadigi, model yeniden kalibrasyonu/egitimi gerektigi raporlanir.",
        ]
    )
    return "\n".join(lines) + "\n"


def save_markdown_report(markdown_text: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown_text, encoding="utf-8")


if __name__ == "__main__":
    ref_rows, cur_rows = generate_credit_datasets()
    health_summary = evaluate_model_health(ref_rows, cur_rows)

    cur_scores = [float(r["pd_score"]) for r in cur_rows]
    cur_targets = [float(r["default_flag"]) for r in cur_rows]
    cutoff_summary = optimize_cutoff(cur_scores, cur_targets)

    save_json_report(health_summary, Path("reports/health_report.json"))
    md_content = build_markdown_report(health_summary, cutoff_summary)
    save_markdown_report(md_content, Path("reports/validation_report.md"))

    print("Raporlar olusturuldu: reports/health_report.json ve reports/validation_report.md")
    print(
        f"En iyi esik (cutoff): {cutoff_summary['best_cutoff']} | "
        f"Beklenen kayip: {cutoff_summary['best_expected_loss_per_loan']}"
    )
