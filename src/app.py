import streamlit as st

try:
    from src.data_gen import generate_credit_datasets
    from src.drift_metrics import evaluate_model_health
    from src.threshold_report import optimize_cutoff
except ModuleNotFoundError:
    from data_gen import generate_credit_datasets
    from drift_metrics import evaluate_model_health
    from threshold_report import optimize_cutoff


st.set_page_config(page_title="ValiGuard-AI", layout="wide")
st.title("ValiGuard-AI - Model Validasyon & Drift Izleme")

with st.sidebar:
    st.header("Simulasyon Parametreleri")
    n_ref = st.slider("Referans Veri Boyutu", min_value=500, max_value=5000, value=2000, step=500)
    n_cur = st.slider("Guncel Veri Boyutu", min_value=500, max_value=5000, value=1500, step=500)
    drift_severity = st.slider("Kayma Siddeti (Drift)", min_value=0.0, max_value=2.0, value=1.0, step=0.1)
    loss_fn = st.number_input("Temerrut Kacirma Maliyeti (FN)", min_value=1.0, max_value=50.0, value=10.0, step=1.0)
    cost_fp = st.number_input("Gereksiz Ret Maliyeti (FP)", min_value=0.1, max_value=20.0, value=1.0, step=0.5)

ref_rows, cur_rows = generate_credit_datasets(
    n_ref=n_ref,
    n_cur=n_cur,
    drift_severity=drift_severity,
)
health = evaluate_model_health(ref_rows, cur_rows)

cur_scores = [float(r["pd_score"]) for r in cur_rows]
cur_targets = [float(r["default_flag"]) for r in cur_rows]
cutoff_info = optimize_cutoff(cur_scores, cur_targets, loss_fn=loss_fn, cost_fp=cost_fp)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Genel Aksiyon", str(health["overall_action"]))
col2.metric("Gini (Ref -> Cur)", f"{health['ref_gini']} -> {health['cur_gini']}", f"{health['gini_delta']}")
col3.metric("Kalibrasyon Farki", str(health["calibration_gap"]), f"PD: {health['cur_avg_pd']} | ODR: {health['cur_observed_default_rate']}")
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
