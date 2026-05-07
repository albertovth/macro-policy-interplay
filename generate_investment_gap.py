import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm

from pipeline_utils import ensure_parent_dir, fetch_ssb_single_series, save_csv_report, validate_source_dataframe

# === Parameters ===
# SSB table 11721, gross fixed capital formation in fixed prices, seasonally adjusted.
# Tid uses from(...) on purpose so new months are picked up automatically.
TABLE_ID = "11721"
SSB_PARAMS = {
    "lang": "no",
    "valueCodes[Makrost]": "bif.nr83_6",
    "valueCodes[ContentsCode]": "FastePriserSesJust",
    "valueCodes[Tid]": "from(2016M01)",
}
HP_LAMBDA = 14400

# === Load and clean ===
df = fetch_ssb_single_series(TABLE_ID, SSB_PARAMS, "generate_investment_gap.py SSB investment source")
df = df.rename(columns={"time_code": "month", "value": "investment"})
df['month'] = pd.to_datetime(df['month'], format='%YM%m')
df['investment'] = pd.to_numeric(df['investment'], errors='coerce')
df.dropna(inplace=True)
validate_source_dataframe(df, "generate_investment_gap.py parsed investment data", required_columns=['month', 'investment'])
df.set_index('month', inplace=True)

# === HP filter to get gap ===
cycle, trend = sm.tsa.filters.hpfilter(df['investment'], lamb=HP_LAMBDA)
df['i_gap_pct'] = 100 * (df['investment'] - trend) / trend

# === Save outputs ===
save_csv_report(df[['investment', 'i_gap_pct']], "data/gap_investment.csv")

# === Plot ===
plt.figure(figsize=(10, 5))
plt.plot(df.index, df['i_gap_pct'], label='Investment Gap (%)')
plt.axhline(0, color='black', linestyle='--', linewidth=1)
plt.title("Deviation in Investment (HP filter λ=14400)")
plt.xlabel("Date")
plt.ylabel("Percent")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/investment_gap_plot.png"))
plt.close()
