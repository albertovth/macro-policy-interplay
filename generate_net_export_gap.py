import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm

from pipeline_utils import ensure_parent_dir, fetch_ssb_single_series, save_csv_report, validate_source_dataframe

# === Parameters ===
# SSB table 11721, exports and imports in fixed prices, seasonally adjusted.
# Tid uses from(...) on purpose so new months are picked up automatically.
TABLE_ID = "11721"
EXPORT_PARAMS = {
    "lang": "no",
    "valueCodes[Makrost]": "eks.nrtot",
    "valueCodes[ContentsCode]": "FastePriserSesJust",
    "valueCodes[Tid]": "from(2016M01)",
}
IMPORT_PARAMS = {
    "lang": "no",
    "valueCodes[Makrost]": "imp.nrtot",
    "valueCodes[ContentsCode]": "FastePriserSesJust",
    "valueCodes[Tid]": "from(2016M01)",
}
HP_LAMBDA = 14400

# === Load and clean ===
df1 = fetch_ssb_single_series(TABLE_ID, EXPORT_PARAMS, "generate_net_export_gap.py SSB export source")
df2 = fetch_ssb_single_series(TABLE_ID, IMPORT_PARAMS, "generate_net_export_gap.py SSB import source")
df1 = df1.rename(columns={"time_code": "month", "value": "export"})
df2 = df2.rename(columns={"time_code": "month", "value": "import"})
df1['month'] = pd.to_datetime(df1['month'], format='%YM%m')
df2['month'] = pd.to_datetime(df2['month'], format='%YM%m')
df1['export'] = pd.to_numeric(df1['export'], errors='coerce')
df2['import'] = pd.to_numeric(df2['import'], errors='coerce')
df1.dropna(inplace=True)
df2.dropna(inplace=True)
validate_source_dataframe(df1, "generate_net_export_gap.py parsed export data", required_columns=['month', 'export'])
validate_source_dataframe(df2, "generate_net_export_gap.py parsed import data", required_columns=['month', 'import'])
df1.set_index('month', inplace=True)
df2.set_index('month', inplace=True)

dfs = [df1, df2]
df_trade = dfs[0]
for df in dfs[1:]:
    df_trade = df_trade.merge(df, left_index=True, right_index=True)


df_trade['net_export']=df_trade['export']-df_trade['import']

# === HP filter to get gap ===
cycle, trend = sm.tsa.filters.hpfilter(df_trade['net_export'], lamb=HP_LAMBDA)
df_trade['nx_gap_pct'] = 100 * (df_trade['net_export'] - trend) / trend

# === Save outputs ===
save_csv_report(df_trade[['net_export', 'nx_gap_pct']], "data/gap_net_export.csv")

# === Plot ===
plt.figure(figsize=(10, 5))
plt.plot(df_trade.index, df_trade['nx_gap_pct'], label='Net Export Gap (%)')
plt.axhline(0, color='black', linestyle='--', linewidth=1)
plt.title("Deviation in Net Export (HP filter λ=14400)")
plt.xlabel("Date")
plt.ylabel("Percent")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/net_export_gap_plot.png"))
plt.close()
