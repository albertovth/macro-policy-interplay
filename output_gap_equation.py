import matplotlib.pyplot as plt
import pandas as pd
import os

from pipeline_utils import ensure_parent_dir, load_model_dataset

os.makedirs("results", exist_ok=True)

# Load the current merged dataset rather than the optional final_model_data artifact.
df = load_model_dataset(set_index=False)
df["fitted_output_gap"] = (
    -0.1397
    + 0.0685 * df["r"]
    + 0.3462 * df["g"]
)

plt.figure(figsize=(12, 6))
plt.plot(df["date"], df["output_gap_pct"], label="Observed Output Gap", color="tab:blue")
plt.plot(df["date"], df["fitted_output_gap"], label="Fitted Output Gap", color="tab:orange", linestyle="--")
plt.axhline(0, color="gray", linestyle=":")
plt.title("Output Gap: Observed vs Fitted")
plt.xlabel("Date")
plt.ylabel("Percent")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig(ensure_parent_dir("results/output_gap_equation_fit_vs_actual.png"))
plt.close()
