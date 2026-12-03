import streamlit as st

try:
    from src.data_gen import generate_credit_datasets, parse_csv_content
    from src.drift_metrics import evaluate_model_health
    from src.threshold_report import optimize_cutoff
except ModuleNotFoundError:
    from data_gen import generate_credit_datasets, parse_csv_content
    from drift_metrics import evaluate_model_health
    from threshold_report import optimize_cutoff


st.set_page_config(page_title="ValiGuard-AI", layout="wide")
st.title("ValiGuard-AI - Model Validasyon & Drift Izleme")

with st.sidebar:
    st.header("Veri Kaynagi")
    data_mode = st.radio(
        "Kaynak Secimi",
        options=["Sentetik Veri", "CSV Dosyasi Yukle"],
        index=0,
    )

    ref_rows = []
    cur_rows = []
    features_to_eval = None
    csv_error = None

    if data_mode == "Sentetik Veri":
        st.header("Simulasyon Parametreleri")
        n_ref = st.slider("Referans Veri Boyutu", min_value=500, max_value=5000, value=2000, step=500)
        n_cur = st.slider("Guncel Veri Boyutu", min_value=500, max_value=5000, value=1500, step=500)
        drift_severity = st.slider("Kayma Siddeti (Drift)", min_value=0.0, max_value=2.0, value=1.0, step=0.1)
        ref_rows, cur_rows = generate_credit_datasets(
            n_ref=n_ref,
            n_cur=n_cur,
            drift_severity=drift_severity,
        )
    else:
        score_col = st.text_input("Skor Sutunu (PD)", value="pd_score").strip() or "pd_score"
        target_col = st.text_input("Hedef Sutun (0/1)", value="default_flag").strip() or "default_flag"
        ref_file = st.file_uploader("Referans CSV Dosyasi", type=["csv"])
        cur_file = st.file_uploader("Guncel CSV Dosyasi", type=["csv"])

        if ref_file is not None and cur_file is not None:
            ref_text = ref_file.getvalue().decode("utf-8", errors="replace")
            cur_text = cur_file.getvalue().decode("utf-8", errors="replace")

            ref_rows, ref_cols, ref_err = parse_csv_content(ref_text, score_col=score_col, target_col=target_col)
            cur_rows, cur_cols, cur_err = parse_csv_content(cur_text, score_col=score_col, target_col=target_col)

            if ref_err:
                csv_error = f"Referans CSV: {ref_err}"
            elif cur_err:
                csv_error = f"Guncel CSV: {cur_err}"
            else:
                common_cols = [c for c in ref_cols if c in cur_cols]
                if score_col not in common_cols:
                    common_cols.append(score_col)
                features_to_eval = common_cols
        else:
            st.info("Analiz icin hem Referans hem Guncel CSV dosyasini yukleyin.")

    st.header("Eslik Maliyetleri")
    loss_fn = st.number_input("Temerrut Kacirma Maliyeti (FN)", min_value=1.0, max_value=50.0, value=10.0, step=1.0)
    cost_fp = st.number_input("Gereksiz Ret Maliyeti (FP)", min_value=0.1, max_value=20.0, value=1.0, step=0.5)

if csv_error:
    st.error(csv_error)
elif not ref_rows or not cur_rows:
    st.warning("Goruntulenecek veri bulunmuyor. Sol menuden sentetik veri secin veya gecerli CSV dosyalari yukleyin.")
else:
    if features_to_eval is not None:
        health = evaluate_model_health(ref_rows, cur_rows, features=features_to_eval)
    else:
        health = evaluate_model_health(ref_rows, cur_rows)

    score_key = "pd_score" if "pd_score" in cur_rows[0] else next(iter(cur_rows[0].keys()))
    target_key = "default_flag" if "default_flag" in cur_rows[0] else list(cur_rows[0].keys())[-1]

    cur_scores = [float(r[score_key]) for r in cur_rows if score_key in r]
    cur_targets = [float(r[target_key]) for r in cur_rows if target_key in r]
    cutoff_info = optimize_cutoff(cur_scores, cur_targets, loss_fn=loss_fn, cost_fp=cost_fp)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Genel Aksiyon", str(health["overall_action"]))
    col2.metric("Gini (Ref -> Cur)", f"{health['ref_gini']} -> {health['cur_gini']}", f"{health['gini_delta']}")
    col3.metric(
        "Kalibrasyon Farki",
        str(health["calibration_gap"]),
        f"PD: {health['cur_avg_pd']} | ODR: {health['cur_observed_default_rate']}",
    )
    col4.metric("Onerilen Cutoff", str(cutoff_info["best_cutoff"]), f"Ret: {cutoff_info['reject_rate_at_best']}")

    st.subheader("Degisken Bazli Istikrarlilik (PSI & KS)")
    lines = [
        "| Degisken | Referans Ort. | Guncel Ort. | PSI | KS | Durum |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for item in health["features"]:  # type: ignore[attr-defined]
        lines.append(
            f"| `{item['feature']}` | {item['ref_mean']} | {item['cur_mean']} | "
            f"{item['psi']} | {item['ks']} | **{item['status']}** |"
        )
    st.markdown("\n".join(lines))

    selected_cut = st.slider(
        "Eslik Degerini Manuel Test Et",
        min_value=0.10,
        max_value=0.90,
        value=float(cutoff_info["best_cutoff"]),
        step=0.02,
    )
    candidates = cutoff_info["candidates"]  # type: ignore[assignment]
    matched = min(candidates, key=lambda item: abs(float(item["cutoff"]) - selected_cut))
    st.write(
        f"**Secili Cutoff ({matched['cutoff']}):** "
        f"Ret Orani = `{matched['reject_rate']}` | "
        f"Temerrut Yakalama = `{matched['bad_capture_rate']}` | "
        f"Beklenen Kayip = `{matched['expected_loss_per_loan']}`"
    )
