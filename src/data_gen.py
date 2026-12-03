import csv
import io
import math
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _box_muller_normal(rng: random.Random, mean: float, std: float) -> float:
    u1 = max(1e-12, rng.random())
    u2 = rng.random()
    z0 = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
    return mean + z0 * std


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def generate_credit_datasets(
    n_ref: int = 2000,
    n_cur: int = 1500,
    seed: int = 42,
    drift_severity: float = 1.0,
) -> Tuple[List[Dict[str, float]], List[Dict[str, float]]]:
    rng = random.Random(seed)

    def make_rows(n: int, is_current: bool) -> List[Dict[str, float]]:
        shift = drift_severity if is_current else 0.0
        rows: List[Dict[str, float]] = []

        for _ in range(n):
            age = max(21.0, min(75.0, _box_muller_normal(rng, 39.0 - 3.5 * shift, 10.5)))
            income = max(12000.0, _box_muller_normal(rng, 52000.0 - 6500.0 * shift, 16000.0))
            dti = max(0.05, min(0.95, _box_muller_normal(rng, 0.34 + 0.09 * shift, 0.12)))
            util = max(0.01, min(1.0, _box_muller_normal(rng, 0.42 + 0.14 * shift, 0.20)))

            logit = (
                -3.2
                + 2.4 * dti
                + 1.6 * util
                - 0.015 * ((income - 50000.0) / 1000.0)
                - 0.02 * (age - 40.0)
            )
            true_prob = _sigmoid(logit)

            score_logit = logit + (0.28 * shift)
            pd_score = round(max(0.001, min(0.999, _sigmoid(score_logit))), 4)
            default_flag = 1 if rng.random() < true_prob else 0

            rows.append(
                {
                    "age": round(age, 2),
                    "monthly_income": round(income, 2),
                    "debt_to_income": round(dti, 4),
                    "credit_utilization": round(util, 4),
                    "pd_score": pd_score,
                    "default_flag": default_flag,
                }
            )
        return rows

    return make_rows(n_ref, is_current=False), make_rows(n_cur, is_current=True)


def save_csv(rows: List[Dict[str, float]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def parse_csv_content(
    csv_text: str,
    score_col: str = "pd_score",
    target_col: str = "default_flag",
) -> Tuple[List[Dict[str, float]], List[str], Optional[str]]:
    """
    CSV metnini okur; sayisal sutunlari float'a cevirir.
    Donus: (satirlar, sayisal_ozellik_sutunlari, hata_mesaji)
    """
    cleaned_text = csv_text.lstrip("\ufeff").strip()
    if not cleaned_text:
        return [], [], "CSV dosyasi bos."

    reader = csv.DictReader(io.StringIO(cleaned_text))
    if not reader.fieldnames:
        return [], [], "CSV baslik satiri bulunamadi."

    headers = [h.strip() for h in reader.fieldnames if h and h.strip()]
    if score_col not in headers:
        return [], [], f"Skor sutunu '{score_col}' bulunamadi. Mevcut sutunlar: {', '.join(headers)}"
    if target_col not in headers:
        return [], [], f"Hedef sutun '{target_col}' bulunamadi. Mevcut sutunlar: {', '.join(headers)}"

    numeric_candidates = [h for h in headers if h != target_col]
    parsed_rows: List[Dict[str, float]] = []
    valid_numeric_cols: List[str] = []

    for row in reader:
        normalized_row: Dict[str, float] = {}
        try:
            score_val = float(str(row.get(score_col, "")).strip())
            target_val = float(str(row.get(target_col, "")).strip())
            if math.isnan(score_val) or math.isnan(target_val):
                continue
            normalized_row[score_col] = score_val
            normalized_row[target_col] = target_val

            for col in numeric_candidates:
                if col == score_col:
                    continue
                raw_val = str(row.get(col, "")).strip()
                if raw_val == "":
                    continue
                try:
                    num_val = float(raw_val)
                    if not math.isnan(num_val):
                        normalized_row[col] = num_val
                        if col not in valid_numeric_cols:
                            valid_numeric_cols.append(col)
                except ValueError:
                    continue

            parsed_rows.append(normalized_row)
        except (ValueError, TypeError):
            continue

    if not parsed_rows:
        return [], [], "Gecerli sayisal satir okunamadi. Skor ve hedef sutunlarinin sayisal oldugunu kontrol edin."

    feature_cols = [c for c in valid_numeric_cols if c != target_col]
    if not feature_cols:
        feature_cols = [score_col]

    return parsed_rows, feature_cols, None


def load_csv_file(
    file_path: Path,
    score_col: str = "pd_score",
    target_col: str = "default_flag",
) -> Tuple[List[Dict[str, float]], List[str], Optional[str]]:
    if not file_path.exists():
        return [], [], f"Dosya bulunamadi: {file_path}"
    text = file_path.read_text(encoding="utf-8", errors="replace")
    return parse_csv_content(text, score_col=score_col, target_col=target_col)


if __name__ == "__main__":
    ref_data, cur_data = generate_credit_datasets()
    save_csv(ref_data, Path("data/reference_sample.csv"))
    save_csv(cur_data, Path("data/current_sample.csv"))
    print(f"Uretildi -> Referans: {len(ref_data)} satir | Guncel: {len(cur_data)} satir")
