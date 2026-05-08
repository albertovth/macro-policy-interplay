from pathlib import Path

import pandas as pd
import streamlit as st


APP_TITLE = "Policy-Mix Scenario Simulator"
APP_CAVEAT = (
    "This is a conditional scenario simulator, not an autonomous forecast model. "
    "It applies estimated historical relationships to user-defined assumptions. "
    "It does not include endogenous feedback from inflation to future rates, "
    "from output gap to future demand, or from long-term regimes to trend GDP."
)

MODEL_DATASET_PATH = Path("data/model_dataset.csv")
COEFFICIENTS_PATH = Path("results/estimated_coefficients.csv")
COEFFICIENT_DETAILS_PATH = Path("results/estimated_coefficients_detailed.csv")
MODEL_ESTIMATES_PATH = Path("results/model_estimates.csv")

REQUIRED_DATASET_COLUMNS = [
    "date",
    "output_gap_pct",
    "inflation_pct",
    "exp_inflation",
    "r",
    "g",
    "c",
    "i",
    "nx",
    "inflation_surprise",
]
REQUIRED_MODEL_ESTIMATE_COLUMNS = REQUIRED_DATASET_COLUMNS + [
    "r_avg12",
    "output_gap_fitted",
    "inflation_surprise_fitted",
]
OUTPUT_GAP_TERMS = ["const", "r_avg12", "g", "c", "i", "nx"]
INFLATION_SURPRISE_TERMS = ["const", "r_avg12", "g", "c", "i", "nx", "output_gap_pct"]

FISCAL_STANCE_MAP = {
    "tighter than normal": -1.0,
    "neutral": 0.0,
    "moderately expansionary": 1.0,
    "strongly expansionary": 2.0,
}
PRIVATE_DEMAND_MAP = {
    "weak": {"c": -1.0, "i": -2.0, "nx": 0.0},
    "normal": {"c": 0.0, "i": 0.0, "nx": 0.0},
    "strong": {"c": 1.0, "i": 1.5, "nx": 0.0},
}
NEUTRAL_VALUES = {
    "r_avg12": 0.0,
    "g": 0.0,
    "c": 0.0,
    "i": 0.0,
    "nx": 0.0,
    "exp_inflation": 2.0,
}


def require_file(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")


def require_columns(df: pd.DataFrame, path: Path, expected: list[str]) -> None:
    missing = [column for column in expected if column not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing required columns {missing}. Found: {df.columns.tolist()}")


@st.cache_data
def load_inputs() -> dict[str, pd.DataFrame]:
    require_file(MODEL_DATASET_PATH)
    require_file(COEFFICIENTS_PATH)
    require_file(COEFFICIENT_DETAILS_PATH)
    require_file(MODEL_ESTIMATES_PATH)

    model_dataset = pd.read_csv(MODEL_DATASET_PATH)
    require_columns(model_dataset, MODEL_DATASET_PATH, REQUIRED_DATASET_COLUMNS)

    coefficient_df = pd.read_csv(COEFFICIENTS_PATH, index_col=0)
    require_columns(coefficient_df.reset_index(), COEFFICIENTS_PATH, ["output_gap", "inflation_surprise"])
    missing_terms = [term for term in INFLATION_SURPRISE_TERMS if term not in coefficient_df.index]
    if missing_terms:
        raise ValueError(
            f"{COEFFICIENTS_PATH} is missing required coefficient names {missing_terms}. "
            "Regenerate canonical results with estimate_model_rolling_avg_r.py."
        )

    coefficient_details = pd.read_csv(COEFFICIENT_DETAILS_PATH, index_col=0)
    require_columns(
        coefficient_details.reset_index(),
        COEFFICIENT_DETAILS_PATH,
        [
            "coef_output_gap",
            "se_output_gap",
            "pval_output_gap",
            "coef_infl_surprise",
            "se_infl_surprise",
            "pval_infl_surprise",
        ],
    )

    model_estimates = pd.read_csv(MODEL_ESTIMATES_PATH)
    require_columns(model_estimates, MODEL_ESTIMATES_PATH, REQUIRED_MODEL_ESTIMATE_COLUMNS)

    return {
        "model_dataset": model_dataset,
        "coefficients": coefficient_df,
        "coefficient_details": coefficient_details,
        "model_estimates": model_estimates,
    }


def compute_output_gap(coefficients: pd.DataFrame, assumptions: dict[str, float]) -> float:
    return sum(coefficients.at[term, "output_gap"] * assumptions.get(term, 0.0) for term in OUTPUT_GAP_TERMS)


def compute_inflation_surprise(
    coefficients: pd.DataFrame, assumptions: dict[str, float], output_gap_pct: float
) -> float:
    total = sum(
        coefficients.at[term, "inflation_surprise"] * assumptions.get(term, 0.0)
        for term in INFLATION_SURPRISE_TERMS
        if term != "output_gap_pct"
    )
    total += coefficients.at["output_gap_pct", "inflation_surprise"] * output_gap_pct
    return total


def interpolate_value(start: float, end: float, step_index: int, total_steps: int) -> float:
    if total_steps <= 1:
        return start
    weight = step_index / (total_steps - 1)
    return start + (end - start) * weight


def scenario_assumption_sequence(
    scenario_path: str, horizon: int, assumptions: dict[str, float]
) -> list[dict[str, float]]:
    if scenario_path == "constant":
        return [assumptions.copy() for _ in range(horizon)]

    if scenario_path == "gradual normalization":
        sequence = []
        for idx in range(horizon):
            row = {"const": 1.0}
            for key, neutral in NEUTRAL_VALUES.items():
                row[key] = interpolate_value(assumptions[key], neutral, idx, horizon)
            sequence.append(row)
        return sequence

    shock_months = max(1, horizon // 3)
    normalize_months = max(1, horizon - shock_months)
    sequence = []
    for idx in range(horizon):
        if idx < shock_months:
            sequence.append(assumptions.copy())
            continue
        row = {"const": 1.0}
        normalize_idx = idx - shock_months
        for key, neutral in NEUTRAL_VALUES.items():
            row[key] = interpolate_value(assumptions[key], neutral, normalize_idx, normalize_months)
        sequence.append(row)
    return sequence


def make_scenario_frame(
    horizon: int, scenario_path: str, assumptions: dict[str, float], coefficients: pd.DataFrame
) -> pd.DataFrame:
    rows = []
    for period, period_assumptions in enumerate(
        scenario_assumption_sequence(scenario_path, horizon, assumptions), start=1
    ):
        output_gap_pct = compute_output_gap(coefficients, period_assumptions)
        inflation_surprise = compute_inflation_surprise(coefficients, period_assumptions, output_gap_pct)
        inflation_pct = period_assumptions["exp_inflation"] + inflation_surprise
        rows.append(
            {
                "period": period,
                "r_avg12": period_assumptions["r_avg12"],
                "g": period_assumptions["g"],
                "c": period_assumptions["c"],
                "i": period_assumptions["i"],
                "nx": period_assumptions["nx"],
                "exp_inflation": period_assumptions["exp_inflation"],
                "output_gap_pct": output_gap_pct,
                "inflation_surprise": inflation_surprise,
                "inflation_pct": inflation_pct,
            }
        )
    return pd.DataFrame(rows)


def assumptions_table(
    mode: str,
    scenario_path: str,
    policy_rate: float | None,
    fiscal_stance: str | None,
    private_context: str | None,
    assumptions: dict[str, float],
) -> pd.DataFrame:
    rows = []
    if mode == "Simple":
        rows.extend(
            [
                {"item": "policy rate, %", "value": policy_rate},
                {"item": "expected inflation, %", "value": assumptions["exp_inflation"]},
                {"item": "implied r_avg12", "value": assumptions["r_avg12"]},
                {"item": "scenario path", "value": scenario_path},
                {"item": "fiscal stance", "value": fiscal_stance},
                {"item": "implied g", "value": assumptions["g"]},
                {"item": "private demand context", "value": private_context},
                {"item": "implied c", "value": assumptions["c"]},
                {"item": "implied i", "value": assumptions["i"]},
                {"item": "implied nx", "value": assumptions["nx"]},
            ]
        )
    else:
        rows.append({"item": "scenario path", "value": scenario_path})
        for key in ["r_avg12", "g", "c", "i", "nx", "exp_inflation"]:
            rows.append({"item": key, "value": assumptions[key]})
    return pd.DataFrame(rows)


def scenario_path_summary(scenario: pd.DataFrame) -> pd.DataFrame:
    first_row = scenario.iloc[0]
    last_row = scenario.iloc[-1]
    rows = []
    for column in [
        "r_avg12",
        "g",
        "c",
        "i",
        "nx",
        "exp_inflation",
        "output_gap_pct",
        "inflation_surprise",
        "inflation_pct",
    ]:
        rows.append(
            {
                "variable": column,
                "month_1": first_row[column],
                f"month_{len(scenario)}": last_row[column],
            }
        )
    return pd.DataFrame(rows)


st.set_page_config(page_title=APP_TITLE, layout="wide")
st.title(APP_TITLE)
st.warning(APP_CAVEAT, icon=":material/info:")

try:
    app_inputs = load_inputs()
except Exception as exc:
    st.error(str(exc))
    st.stop()

model_dataset = app_inputs["model_dataset"]
model_estimates = app_inputs["model_estimates"]
coefficients = app_inputs["coefficients"]

default_policy_rate = float(model_dataset["r"].mean() + model_dataset["exp_inflation"].mean() + 1.0)
default_expected_inflation = float(model_dataset["exp_inflation"].mean())

with st.sidebar:
    st.header("Scenario Controls")
    mode = st.radio("Interface mode", ["Simple", "Advanced"], index=0)
    horizon = st.selectbox("Scenario horizon", [12, 24, 36], index=0)
    scenario_path = st.selectbox(
        "Scenario path",
        ["constant", "gradual normalization", "temporary shock"],
        index=0,
    )

    policy_rate = None
    fiscal_stance = None
    private_context = None

    if mode == "Simple":
        policy_rate = st.slider("Policy rate, %", min_value=-1.0, max_value=8.0, value=round(default_policy_rate, 2), step=0.1)
        exp_inflation = st.slider(
            "Expected inflation, %",
            min_value=0.0,
            max_value=6.0,
            value=round(default_expected_inflation, 2),
            step=0.1,
        )
        fiscal_stance = st.selectbox("Fiscal stance / budget impulse", list(FISCAL_STANCE_MAP.keys()), index=1)
        private_context = st.selectbox("Private demand context", list(PRIVATE_DEMAND_MAP.keys()), index=1)

        mapped = PRIVATE_DEMAND_MAP[private_context]
        assumptions = {
            "const": 1.0,
            "r_avg12": policy_rate - exp_inflation - 1.0,
            "g": FISCAL_STANCE_MAP[fiscal_stance],
            "c": mapped["c"],
            "i": mapped["i"],
            "nx": mapped["nx"],
            "exp_inflation": exp_inflation,
        }

        st.caption(f"Implied model variable: r_avg12 = {assumptions['r_avg12']:.2f} percentage points")
        st.caption(
            f"Implied model variable: government demand gap = {assumptions['g']:+.1f}% above empirical trend"
        )
        st.caption(
            "This is an intuitive fiscal-stance mapping to the model’s government demand gap. "
            "A direct mapping from oil-money use or fiscal impulse would require an additional empirical bridge."
        )
    else:
        assumptions = {
            "const": 1.0,
            "r_avg12": st.slider(
                "r_avg12: 12-month average real interest-rate gap",
                min_value=-5.0,
                max_value=5.0,
                value=round(float(model_estimates["r_avg12"].mean()), 2),
                step=0.1,
            ),
            "g": st.slider(
                "g: government demand gap, % above/below empirical trend",
                min_value=-4.0,
                max_value=4.0,
                value=round(float(model_dataset["g"].mean()), 2),
                step=0.1,
            ),
            "c": st.slider(
                "c: consumption gap, % above/below empirical trend",
                min_value=-4.0,
                max_value=4.0,
                value=round(float(model_dataset["c"].mean()), 2),
                step=0.1,
            ),
            "i": st.slider(
                "i: investment gap, % above/below empirical trend",
                min_value=-6.0,
                max_value=6.0,
                value=round(float(model_dataset["i"].mean()), 2),
                step=0.1,
            ),
            "nx": st.slider(
                "nx: net export gap, % above/below empirical trend",
                min_value=-12.0,
                max_value=12.0,
                value=round(float(model_dataset["nx"].mean()), 2),
                step=0.1,
            ),
            "exp_inflation": st.slider(
                "exp_inflation: expected inflation, %",
                min_value=0.0,
                max_value=6.0,
                value=round(float(model_dataset["exp_inflation"].mean()), 2),
                step=0.1,
            ),
        }

scenario = make_scenario_frame(horizon, scenario_path, assumptions, coefficients)

metric_col1, metric_col2, metric_col3 = st.columns(3)
metric_col1.metric("Estimated output gap", f"{scenario['output_gap_pct'].iloc[0]:.2f}%")
metric_col2.metric("Estimated inflation surprise", f"{scenario['inflation_surprise'].iloc[0]:.2f} pp")
metric_col3.metric("Estimated inflation", f"{scenario['inflation_pct'].iloc[0]:.2f}%")

chart_data = scenario.set_index("period")
st.subheader("Conditional scenario path under selected assumptions")
st.caption("This is a conditional scenario path under selected assumptions, not a forecast.")

chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.caption("Output gap path")
    st.line_chart(chart_data[["output_gap_pct"]], use_container_width=True)
with chart_col2:
    st.caption("Inflation surprise path")
    st.line_chart(chart_data[["inflation_surprise"]], use_container_width=True)

st.caption("Inflation path")
st.line_chart(chart_data[["inflation_pct"]], use_container_width=True)

st.subheader("Scenario assumptions")
st.dataframe(
    assumptions_table(mode, scenario_path, policy_rate, fiscal_stance, private_context, assumptions),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Scenario path summary")
st.dataframe(
    scenario_path_summary(scenario),
    use_container_width=True,
    hide_index=True,
)

with st.expander("Canonical inputs"):
    st.write(
        {
            "model_dataset_rows": len(model_dataset),
            "model_estimates_rows": len(model_estimates),
            "coefficient_terms": coefficients.index.tolist(),
        }
    )
