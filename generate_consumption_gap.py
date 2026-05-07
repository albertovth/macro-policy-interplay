import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm

from pipeline_utils import ensure_parent_dir, fetch_ssb_single_series, save_csv_report, validate_source_dataframe

# === Parameters ===
# SSB table 11721, household and NPISH consumption in fixed prices, seasonally adjusted.
# Tid uses from(...) on purpose so new months are picked up automatically.
TABLE_ID = "11721"
SSB_PARAMS = {
    "lang": "no",
    "valueCodes[Makrost]": "koh.nrpriv",
    "valueCodes[ContentsCode]": "FastePriserSesJust",
    "valueCodes[Tid]": "from(2016M01)",
}
HP_LAMBDA = 14400

# === Load and clean ===
df = fetch_ssb_single_series(TABLE_ID, SSB_PARAMS, "generate_consumption_gap.py SSB consumption source")
df = df.rename(columns={"time_code": "month", "value": "consumption"})
df['month'] = pd.to_datetime(df['month'], format='%YM%m')
df['consumption'] = pd.to_numeric(df['consumption'], errors='coerce')
df.dropna(inplace=True)
validate_source_dataframe(df, "generate_consumption_gap.py parsed consumption data", required_columns=['month', 'consumption'])
df.set_index('month', inplace=True)

# === HP filter to get gap ===
cycle, trend = sm.tsa.filters.hpfilter(df['consumption'], lamb=HP_LAMBDA)
df['c_gap_pct'] = 100 * (df['consumption'] - trend) / trend

# === Save outputs ===
save_csv_report(df[['consumption', 'c_gap_pct']], "data/gap_consumption.csv")

# === Plot ===
plt.figure(figsize=(10, 5))
plt.plot(df.index, df['c_gap_pct'], label='Consumption Gap (%)')
plt.axhline(0, color='black', linestyle='--', linewidth=1)
plt.title("Deviation in Consumption (HP filter λ=14400)")
plt.xlabel("Date")
plt.ylabel("Percent")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/consumption_gap_plot.png"))
plt.close()
