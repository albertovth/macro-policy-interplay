import pandas as pd

from pipeline_utils import save_csv_report

# === Load dataset ===
df = pd.read_csv("data/model_dataset.csv", parse_dates=["date"])
if "exp_inflation" not in df.columns and "inflation_expected" in df.columns:
    df = df.rename(columns={"inflation_expected": "exp_inflation"})
df.set_index("date", inplace=True)

# === Select relevant variables ===
df_final = df[[
    "output_gap_pct",
    "inflation_pct",
    "exp_inflation",   # this is 2-year expected inflation
    "r",               # real interest rate
    "g",               # fiscal gap
    "inflation_surprise"
]].copy()

# Optional: rename for clarity or backward compatibility
df_final.rename(columns={"exp_inflation": "kpi_2y_exp"}, inplace=True)

# === Save final model dataset ===
save_csv_report(df_final.reset_index(), "data/final_model_data.csv", index=False)
