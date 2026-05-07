import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt

from pipeline_utils import ensure_parent_dir, fetch_ssb_single_series, save_csv_report, validate_source_dataframe


# === Parameters ===
# SSB table 11721, mainland GDP in fixed prices, seasonally adjusted. Tid uses from(...) on purpose so new months are picked up automatically.
TABLE_ID = "11721"
SSB_PARAMS = {
    "lang": "no",
    "valueCodes[Makrost]": "bnpb.nr23_9fn",
    "valueCodes[ContentsCode]": "FastePriserSesJust",
    "valueCodes[Tid]": "from(2016M01)",
}
HP_LAMBDA = 14400

# === Load and clean ===
df = fetch_ssb_single_series(TABLE_ID, SSB_PARAMS, "output_gap.py SSB mainland GDP source")
df = df.rename(columns={"time_code": "month", "value": "gdp"})

# DEBUG: show raw columns
print("Raw columns:", df.columns.tolist())

# Parse month format like "2016M01" into datetime
df['month'] = pd.to_datetime(df['month'], format='%YM%m')
df['gdp'] = pd.to_numeric(df['gdp'], errors='coerce')
df.dropna(inplace=True)
validate_source_dataframe(df, "output_gap.py parsed mainland GDP data", required_columns=['month', 'gdp'])
df.set_index('month', inplace=True)

# DEBUG: show cleaned data
print("Preview of parsed data:")
print(df.head(10))
print("\nData shape:", df.shape)
print("Any missing values?\n", df.isna().sum())

# === Apply HP filter ===
cycle, trend = sm.tsa.filters.hpfilter(df['gdp'], lamb=HP_LAMBDA)
df['output_gap_pct'] = 100 * (df['gdp'] - trend) / trend

# === Save output ===
save_csv_report(df, "data/output_gap_monthly.csv")

# === Plot ===
plt.figure(figsize=(10, 5))
plt.plot(df.index, df['output_gap_pct'], label='Output Gap (%)')
plt.axhline(0, color='black', linestyle='--', linewidth=1)
plt.title("Estimated Output Gap (Monthly, HP filter λ=14400)")
plt.xlabel("Date")
plt.ylabel("Percent")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/output_gap_monthly.png"))
plt.close()
