import streamlit as st

from carbon_calc import (
    generate_dummy_data,
    validate_and_fill_defaults,
    compute_per_patient,
    compute_aggregates,
    TRANSPORT_EF,
)

st.set_page_config(page_title="Per-Patient Table", page_icon="📋", layout="wide")

st.title("📋 Per-Patient Table")
st.caption("Individual ΔE (CO₂ saved) calculation for every teleconsultation episode.")

if "result_df" not in st.session_state:
    # Fallback in case this page is loaded directly without visiting Home first
    raw_df = generate_dummy_data()
    clean_df, _, _ = validate_and_fill_defaults(raw_df)
    st.session_state.result_df = compute_per_patient(clean_df)

# Keep a separate "working copy" that edits apply to, so the original
# uploaded/dummy data in result_df is never overwritten.
if "edited_df" not in st.session_state:
    st.session_state.edited_df = st.session_state.result_df.copy()

df = st.session_state.edited_df.copy()

INPUT_COLS = [
    "patient_id",
    "consultation_date",
    "triage_outcome",
    "transport_mode",
    "accompanying_persons",
    "distance_to_vc_km",
    "distance_to_alternative_km",
]

# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

st.subheader("Filters")
f1, f2, f3 = st.columns(3)

triage_options = sorted(df["triage_outcome"].dropna().unique().tolist())
selected_triage = f1.multiselect("Triage outcome", triage_options, default=triage_options)

transport_options = sorted(df["transport_mode"].dropna().unique().tolist())
selected_transport = f2.multiselect("Transport mode", transport_options, default=transport_options)

show_negative_only = f3.checkbox("Show only negative ΔE (edge cases)", value=False)

# ---------------------------------------------------------------------------
# Editable table
# ---------------------------------------------------------------------------

st.subheader("Edit patient data")
st.caption(
    "Double-click any cell below to edit it. CO₂ saved recalculates "
    "automatically as soon as you change a value. Edits apply only to this "
    "browser session — refreshing the page resets everything back to the "
    "original data."
)

visible_mask = df["triage_outcome"].isin(selected_triage) & df["transport_mode"].isin(selected_transport)
if show_negative_only:
    visible_mask = visible_mask & (df["is_negative"])

editable_view = df.loc[visible_mask, INPUT_COLS]

edited = st.data_editor(
    editable_view,
    use_container_width=True,
    height=420,
    num_rows="fixed",
    disabled=["patient_id", "consultation_date"],
    column_config={
        "triage_outcome": st.column_config.SelectboxColumn(
            "Triage", options=["Green", "Yellow", "Red"]
        ),
        "transport_mode": st.column_config.SelectboxColumn(
            "Transport mode", options=list(TRANSPORT_EF.keys())
        ),
        "accompanying_persons": st.column_config.NumberColumn(
            "Accompanying persons", min_value=0, max_value=10, step=1
        ),
        "distance_to_vc_km": st.column_config.NumberColumn(
            "Distance to VC (km)", min_value=0.0, step=0.5, format="%.1f"
        ),
        "distance_to_alternative_km": st.column_config.NumberColumn(
            "Distance to alternative (km)", min_value=0.0, step=0.5, format="%.1f"
        ),
    },
    key="patient_data_editor",
)

# Write edits back into the full working copy (only visible/filtered rows were editable)
df.loc[visible_mask, INPUT_COLS] = edited
st.session_state.edited_df = df

if st.button("↩️ Reset all edits to original data"):
    st.session_state.edited_df = st.session_state.result_df.copy()
    st.rerun()

# ---------------------------------------------------------------------------
# Recalculate CO2 live from the edited values
# ---------------------------------------------------------------------------

recalculated = compute_per_patient(df)
st.session_state.edited_df = recalculated  # keep computed columns in sync too

visible_recalc = recalculated.loc[visible_mask]

st.subheader("Recalculated CO₂ Impact")
agg = compute_aggregates(visible_recalc) if len(visible_recalc) else None
if agg:
    m1, m2, m3 = st.columns(3)
    m1.metric("Total CO₂ saved (shown rows)", f"{agg['total_co2_saved_kg']:,.1f} kg")
    m2.metric("🌳 Trees equivalent", f"{agg['trees_equivalent']:,.1f}")
    m3.metric("Avg per consultation", f"{agg['avg_co2_saved_per_consultation_kg']:.2f} kg")

display_cols = [
    "patient_id",
    "consultation_date",
    "triage_outcome",
    "transport_mode",
    "distance_to_vc_km",
    "distance_to_alternative_km",
    "CO2_saved_kg",
    "trees_equivalent",
]

table_df = visible_recalc[display_cols].rename(
    columns={
        "CO2_saved_kg": "CO2 saved (kg)",
        "trees_equivalent": "Trees equivalent",
    }
)


def highlight_negative(row):
    is_neg = row["CO2 saved (kg)"] < 0
    return ["background-color: #ffcccc" if is_neg else "" for _ in row]


styled = table_df.style.apply(highlight_negative, axis=1).format(
    {"CO2 saved (kg)": "{:.2f}", "Trees equivalent": "{:.3f}"}
)

st.dataframe(styled, use_container_width=True, height=420)

st.caption(
    "🔴 Rows highlighted in red have **negative** CO₂ savings — the patient "
    "lives closer to the alternative in-person facility than to the Vision "
    "Centre, so travelling to the VC did not reduce emissions in this "
    "simplified model."
)

st.download_button(
    "⬇️ Download edited table as CSV",
    data=table_df.to_csv(index=False).encode("utf-8"),
    file_name="per_patient_co2_savings_edited.csv",
    mime="text/csv",
)
