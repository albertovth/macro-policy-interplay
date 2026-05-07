import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm

from pipeline_utils import ensure_parent_dir, fetch_ssb_single_series, save_csv_report, validate_source_dataframe

# === Parameters ===
# SSB table 11721, government consumption in fixed prices, seasonally adjusted.
# Tid uses from(...) on purpose so new months are picked up automatically.
TABLE_ID = "11721"
SSB_PARAMS = {
    "lang": "no",
    "valueCodes[Makrost]": "koo.nroff",
    "valueCodes[ContentsCode]": "FastePriserSesJust",
    "valueCodes[Tid]": "from(2016M01)",
}
HP_LAMBDA = 14400

# === Load and clean ===
df = fetch_ssb_single_series(TABLE_ID, SSB_PARAMS, "generate_gov_demand_gap.py SSB government demand source")
df = df.rename(columns={"time_code": "month", "value": "gov_demand"})
df['month'] = pd.to_datetime(df['month'], format='%YM%m')
df['gov_demand'] = pd.to_numeric(df['gov_demand'], errors='coerce')
df.dropna(inplace=True)
validate_source_dataframe(df, "generate_gov_demand_gap.py parsed government demand data", required_columns=['month', 'gov_demand'])
df.set_index('month', inplace=True)

# === HP filter to get gap ===
cycle, trend = sm.tsa.filters.hpfilter(df['gov_demand'], lamb=HP_LAMBDA)
df['g_gap_pct'] = 100 * (df['gov_demand'] - trend) / trend

# === Save outputs ===
save_csv_report(df[['gov_demand', 'g_gap_pct']], "data/gov_demand_gap.csv")

# === Plot ===
plt.figure(figsize=(10, 5))
plt.plot(df.index, df['g_gap_pct'], label='Government Demand Gap (%)')
plt.axhline(0, color='black', linestyle='--', linewidth=1)
plt.title("Deviation in Government Demand (HP filter λ=14400)")
plt.xlabel("Date")
plt.ylabel("Percent")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/gov_demand_gap_plot.png"))
plt.close()
