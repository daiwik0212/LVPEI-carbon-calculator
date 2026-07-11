# Tele-ophthalmology Carbon Footprint Calculator

Proof-of-concept built for the LVPEI GPR Vision Centre PS-I project.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app launches with 50 rows of dummy demo data pre-loaded, so it runs
immediately with no setup. Use the file uploader on the Home page to load a
real eyeSmart CSV export (or any CSV with the same columns) instead.

## Files
- `app.py` — Home page: CSV upload, column validation, cumulative impact
  dashboard (CO₂ saved, trees, car km, flights), triage breakdown charts
- `pages/1_Per_Patient_Table.py` — sortable/filterable per-patient ΔE table,
  with negative-savings edge cases highlighted in red
- `pages/2_Assumptions_Methodology.py` — every locked assumption, the master
  equation, GHG Scope 1/2/3 classification, and literature references
- `carbon_calc.py` — calculation engine and dummy data generator (all
  emission factors and locked assumptions live here in one place)

## Expected CSV columns
Already in eyeSmart: `patient_id`, `consultation_date`, `triage_outcome`

New proposed fields: `transport_mode`, `accompanying_persons`,
`distance_to_vc_km`, `distance_to_alternative_km`

Any missing column or missing per-row value is auto-filled with the locked
defaults described in the Assumptions & Methodology page, and flagged in the
UI so it's clear what's measured vs. estimated.

## Updating placeholder values
When real device and DICOM data arrives from the GPR technician, only two
things in `carbon_calc.py` need updating:
- `DEVICE_WATTAGE_DEFAULTS` (currently totals 205 W)
- `DICOM_SIZE_MB_DEFAULT` (currently 5 MB)

Everything downstream (per-patient ΔE, aggregates, charts) recalculates
automatically.
