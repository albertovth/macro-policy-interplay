import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
import os

from pipeline_utils import ensure_parent_dir, load_model_dataset, save_csv_report

RESULT_PREFIX = "results/rolling_avg_r"

# === Load dataset ===
df = load_model_dataset()

# === Create 12-month rolling average of r ===
df["r_avg12"] = df["r"].rolling(window=12).mean()

# Drop missing rows caused by rolling mean
df_model = df.dropna().copy()

# === Ensure output folder exists ===
os.makedirs("results", exist_ok=True)

# === Regression 1: Output gap ===
X1 = df_model[["r_avg12", "g", "c", "i", "nx"]]
X1 = sm.add_constant(X1)
y1 = df_model["output_gap_pct"]
model1 = sm.OLS(y1, X1).fit()
model1_hac = model1.get_robustcov_results(cov_type='HAC', maxlags=1)

# === Regression 2: Inflation surprise ===
X2 = df_model[["r_avg12", "g", "c", "i", "nx", "output_gap_pct"]]
X2 = sm.add_constant(X2)
y2 = df_model["inflation_surprise"]
model2 = sm.OLS(y2, X2).fit()
model2_hac = model2.get_robustcov_results(cov_type='HAC', maxlags=1)

# === Show summaries ===
print("\n=== OUTPUT GAP REGRESSION (Newey-West, r_avg12) ===")
print(model1_hac.summary())

print("\n=== INFLATION SURPRISE REGRESSION (Newey-West, r_avg12) ===")
print(model2_hac.summary())

# === Plot fitted vs actual ===
plt.figure(figsize=(12, 5))
plt.plot(df_model.index, y1, label="Actual Output Gap")
plt.plot(df_model.index, model1_hac.fittedvalues, label="Fitted Output Gap", linestyle="--")
plt.legend(); plt.grid(); plt.title("Output Gap: Actual vs Fitted")
plt.tight_layout(); plt.savefig(ensure_parent_dir(f"{RESULT_PREFIX}_output_gap_fit.png"))
plt.savefig(ensure_parent_dir("results/output_gap_fit.png"))
plt.close()

plt.figure(figsize=(12, 5))
plt.plot(df_model.index, y2, label="Actual Inflation Surprise")
plt.plot(df_model.index, model2_hac.fittedvalues, label="Fitted Inflation Surprise", linestyle="--")
plt.legend(); plt.grid(); plt.title("Inflation Surprise: Actual vs Fitted")
plt.tight_layout(); plt.savefig(ensure_parent_dir(f"{RESULT_PREFIX}_inflation_surprise_fit.png"))
plt.savefig(ensure_parent_dir("results/inflation_surprise_fit.png"))
plt.close()

# === Save coefficients ===
# Canonical files intentionally mirror the rolling-average-rate specification for app use.
coef1 = pd.Series(model1_hac.params, index=X1.columns, name="output_gap")
coef2 = pd.Series(model2_hac.params, index=X2.columns, name="inflation_surprise")
coef_df = pd.concat([coef1, coef2], axis=1)
coef_df.index.name = "term"
save_csv_report(coef_df, f"{RESULT_PREFIX}_estimated_coefficients.csv")
save_csv_report(coef_df, "results/estimated_coefficients.csv")

# === Save detailed stats ===
stats1 = pd.DataFrame({
    "coef_output_gap": model1_hac.params,
    "se_output_gap": model1_hac.bse,
    "pval_output_gap": model1_hac.pvalues,
}, index=X1.columns)
stats2 = pd.DataFrame({
    "coef_infl_surprise": model2_hac.params,
    "se_infl_surprise": model2_hac.bse,
    "pval_infl_surprise": model2_hac.pvalues,
}, index=X2.columns)
stats_df = stats1.join(stats2, how="outer")
stats_df.index.name = "term"
save_csv_report(stats_df, f"{RESULT_PREFIX}_estimated_coefficients_detailed.csv")
save_csv_report(stats_df, "results/estimated_coefficients_detailed.csv")

# === Save fitted values ===
df_model["output_gap_fitted"] = model1_hac.fittedvalues
df_model["inflation_surprise_fitted"] = model2_hac.fittedvalues
save_csv_report(df_model, f"{RESULT_PREFIX}_model_estimates.csv")
save_csv_report(df_model, "results/model_estimates.csv")

print("\n✔️ Regressions complete. Results saved in 'results/' folder.")
