import streamlit as st
import pandas as pd
import plotly.express as px

from carbon_calc import (
    generate_dummy_data,
    validate_and_fill_defaults,
    compute_per_patient,
    compute_aggregates,
    EXPECTED_COLUMNS,
    EXISTING_EYESMART_COLUMNS,
    NEW_PROPOSED_COLUMNS,
)

st.set_page_config(
    page_title="Tele-ophthalmology Carbon Footprint Calculator",
    page_icon="🌱",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Load data into session state (shared across all pages)
# ---------------------------------------------------------------------------

if "raw_df" not in st.session_state:
    st.session_state.raw_df = generate_dummy_data()
    st.session_state.using_dummy = True

st.title("🌱 Tele-ophthalmology Carbon Footprint Calculator")
st.caption("LV Prasad Eye Institute · GPR Vision Centre, Kismathpur, Hyderabad")

st.markdown(
    """
    This proof-of-concept estimates the CO₂ saved for every teleconsultation
    episode at GPR Vision Centre, compared with the counterfactual of the
    patient travelling to an in-person facility. It demonstrates what
    **eyeSmart** could display natively if integrated by LVPEI's IT team.
    """
)

with st.expander("📁 Upload your own eyeSmart CSV export (optional)"):
    st.write(
        "If you don't upload a file, the app runs on 50 rows of realistic "
        "dummy data so you can explore it immediately."
    )
    uploaded_file = st.file_uploader("Upload eyeSmart CSV export", type=["csv"])
    if uploaded_file is not None:
        st.session_state.raw_df = pd.read_csv(uploaded_file)
        st.session_state.using_dummy = False
        st.success(f"Loaded {len(st.session_state.raw_df)} rows from uploaded file.")
    if st.button("↩️ Reset to dummy data"):
        st.session_state.raw_df = generate_dummy_data()
        st.session_state.using_dummy = True
        st.rerun()

if st.session_state.using_dummy:
    st.info(
        "ℹ️ Currently showing **dummy demo data** (50 simulated patients). "
        "Upload a real eyeSmart CSV export above to replace it.",
        icon="🧪",
    )

raw_df = st.session_state.raw_df

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

clean_df, missing_columns, rows_defaulted = validate_and_fill_defaults(raw_df)

st.subheader("Data Validation")
col_a, col_b, col_c = st.columns(3)
col_a.metric("Rows detected", len(raw_df))
col_b.metric("Expected columns found", f"{len(EXPECTED_COLUMNS) - len(missing_columns)}/{len(EXPECTED_COLUMNS)}")
col_c.metric("Values defaulted", rows_defaulted)

if missing_columns:
    st.warning(
        f"⚠️ Missing column(s), defaults applied for the entire column: "
        f"**{', '.join(missing_columns)}**"
    )
else:
    st.success("✅ All expected columns present.")

with st.expander("Column reference"):
    st.write("**Already in eyeSmart:**", ", ".join(EXISTING_EYESMART_COLUMNS))
    st.write("**New proposed fields:**", ", ".join(NEW_PROPOSED_COLUMNS))

# ---------------------------------------------------------------------------
# Compute
# ---------------------------------------------------------------------------

result_df = compute_per_patient(clean_df)
st.session_state.result_df = result_df  # share with other pages
agg = compute_aggregates(result_df)

# ---------------------------------------------------------------------------
# Big impact numbers
# ---------------------------------------------------------------------------

st.subheader("Cumulative Impact")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total CO₂ saved", f"{agg['total_co2_saved_kg']:,.1f} kg", f"{agg['total_co2_saved_tonnes']:.3f} tonnes")
m2.metric("🌳 Trees equivalent", f"{agg['trees_equivalent']:,.1f}", "trees / year")
m3.metric("🚗 Car km avoided", f"{agg['car_km_equivalent']:,.0f} km")
m4.metric("✈️ Flights avoided", f"{agg['flights_avoided']:,.2f}", "Delhi–Hyderabad equiv.")

st.metric("Average CO₂ saved per consultation", f"{agg['avg_co2_saved_per_consultation_kg']:.2f} kg")

if agg["negative_count"] > 0:
    st.warning(
        f"⚠️ {agg['negative_count']} consultation(s) show **negative** CO₂ savings "
        "(patient lives closer to the alternative facility than to the Vision "
        "Centre). See the Per-Patient Table page for details."
    )

st.caption(
    "Travel avoidance drives the overwhelming majority of savings — device "
    "electricity and digital data transfer are intentionally tiny "
    "(~0.024 kg and ~0.0002 kg CO₂ per consultation respectively)."
)

# ---------------------------------------------------------------------------
# Triage breakdown chart
# ---------------------------------------------------------------------------

st.subheader("Breakdown by Triage Category")

by_triage = agg["by_triage"]
c1, c2 = st.columns(2)

fig_count = px.bar(
    by_triage,
    x="triage_outcome",
    y="consultations",
    color="triage_outcome",
    color_discrete_map={"Green": "#2ecc71", "Yellow": "#f1c40f", "Red": "#e74c3c"},
    title="Consultations by Triage Outcome",
    labels={"consultations": "Consultations", "triage_outcome": "Triage"},
)
fig_count.update_layout(showlegend=False)
c1.plotly_chart(fig_count, use_container_width=True)

fig_co2 = px.bar(
    by_triage,
    x="triage_outcome",
    y="co2_saved_kg",
    color="triage_outcome",
    color_discrete_map={"Green": "#2ecc71", "Yellow": "#f1c40f", "Red": "#e74c3c"},
    title="CO₂ Saved by Triage Outcome (kg)",
    labels={"co2_saved_kg": "CO₂ saved (kg)", "triage_outcome": "Triage"},
)
fig_co2.update_layout(showlegend=False)
c2.plotly_chart(fig_co2, use_container_width=True)

st.divider()
st.caption(
    "Use the sidebar to navigate to the **Per-Patient Table** and "
    "**Assumptions & Methodology** pages."
)
