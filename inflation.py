import pandas as pd
import matplotlib.pyplot as plt

from pipeline_utils import ensure_parent_dir, fetch_ssb_single_series, save_csv_report, validate_source_dataframe

# SSB table 14700, total CPI index. Tid uses from(...) on purpose so new months are picked up automatically.
TABLE_ID = "14700"
SSB_PARAMS = {
    "lang": "no",
    "valueCodes[VareTjenesteGrp]": "00",
    "valueCodes[ContentsCode]": "KpiIndMnd",
    "valueCodes[Tid]": "from(2015M01)",
}

# === Load CPI directly from SSB API v2
df = fetch_ssb_single_series(TABLE_ID, SSB_PARAMS, "inflation.py SSB KPI source")
df = df.rename(columns={"time_code": "month_str", "value": "kpi"})

# === Rens KPI-verdier ===
df["kpi"] = (
    df["kpi"]
    .astype(str)
    .str.replace(r"\s+", "", regex=True)
    .str.replace(",", ".", regex=False)
)
df["kpi"] = pd.to_numeric(df["kpi"], errors="coerce")

def parse_month(s):
    s = str(s).strip()
    if len(s) != 7 or s[4] != "M":
        raise ValueError(f"Unexpected SSB monthly time code: {s}")
    return pd.Timestamp(year=int(s[:4]), month=int(s[5:7]), day=1)

# === Bruk egendefinert parser
df["month"] = df["month_str"].apply(parse_month)
df.dropna(subset=["kpi"], inplace=True)
validate_source_dataframe(df, "inflation.py parsed KPI data", required_columns=["month", "kpi"])
df = df[["month", "kpi"]].sort_values("month")
df.set_index("month", inplace=True)

# === Årsendring i KPI
df["inflation_pct"] = df["kpi"].pct_change(12) * 100

# === Plott KPI
plt.figure(figsize=(12, 6))
plt.plot(df.index, df["kpi"], label="KPI (2015=100)")
plt.title("Konsumprisindeks (2015=100)")
plt.xlabel("Dato")
plt.ylabel("Indeksverdi")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/kpi_index.png"))
plt.close()

# === Plott inflasjon
plt.figure(figsize=(12, 6))
plt.plot(df.index, df["inflation_pct"], label="Inflasjon (år/år)", color="orange")
plt.axhline(0, color="black", linestyle="--", linewidth=1)
plt.title("Årsvekst i KPI (Inflasjon)")
plt.xlabel("Dato")
plt.ylabel("Prosent")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(ensure_parent_dir("data/kpi_inflation_pct.png"))
plt.close()

# === Lagre data
save_csv_report(df, "data/kpi_cleaned.csv")
