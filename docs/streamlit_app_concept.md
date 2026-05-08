# Policy-Mix Scenario Simulator

## 1. Purpose

The app should be a policy-mix scenario simulator built on the estimated macro-policy model in this repository. It should help users explore how different combinations of monetary and fiscal assumptions map into output-gap and inflation outcomes under the historical relationships estimated from the data.

It is not a full autonomous forecast model. It should not claim to generate a complete macro forecast from first principles.

Instead, it should apply estimated historical relationships to user-defined assumptions and display the implied conditional scenario paths.

## 2. Canonical model

The rolling-average real-rate model should be the canonical app-facing model.

The app should rely primarily on:
- `data/model_dataset.csv`
- `results/model_estimates.csv`
- `results/estimated_coefficients.csv`
- `results/estimated_coefficients_detailed.csv`

These canonical result files are produced by `estimate_model_rolling_avg_r.py`.

## 3. Model variables

The app should explain the model variables in intuitive terms:

- `r_avg12`: 12-month average real interest-rate gap
- `g`: government demand gap, % above/below empirical HP-filter trend
- `c`: consumption gap, % above/below empirical HP-filter trend
- `i`: investment gap, % above/below empirical HP-filter trend
- `nx`: net export gap, % above/below empirical HP-filter trend
- `exp_inflation`: expected inflation
- `output_gap_pct`: estimated output gap
- `inflation_surprise`: inflation above/below expected inflation
- `inflation_pct`: expected inflation plus inflation surprise

## 4. User interface structure

### A. Simple mode

- Policy panel:
  - Policy rate, %
  - Expected inflation, %
  - Fiscal stance / budget impulse
- Context panel:
  - Private demand context: weak / normal / strong
  - Optionally expose consumption, investment, and net export assumptions through simple presets

The app should translate intuitive controls into model variables and show the implied model values.

### B. Advanced mode

- Direct controls for:
  - real interest-rate gap / `r_avg12`
  - government demand gap / `g`
  - consumption gap / `c`
  - investment gap / `i`
  - net export gap / `nx`
  - expected inflation / `exp_inflation`

## 5. Short-term simulator

- Horizon: 12, 24, or 36 months
- User supplies assumptions or paths.
- The model applies the estimated coefficients to each period.

Output charts:
- estimated output gap path
- estimated inflation surprise path
- estimated inflation path

The app should label these results clearly as: `conditional scenario path under selected assumptions`.

## 6. Long-term regime comparison

This should be treated as a later or secondary module.

It should not pretend to be a full structural forecast.

It can compare regimes such as:
- high rates + high public demand
- high rates + tight fiscal stance
- neutral rates + neutral fiscal stance
- low rates + weak private demand

Outputs should be aggregated indicators:
- average output gap
- average inflation
- average inflation surprise
- private domestic demand pressure = `c + i`
- non-government demand pressure = `c + i + nx`
- public-private demand balance = `g` versus `c+i+nx`

## 7. Fiscal-policy usability compromise

The model uses `g`, the government demand gap, but users may prefer more intuitive fiscal concepts.

Simple mode should use fiscal-stance labels such as:
- tighter than normal
- neutral
- moderately expansionary
- strongly expansionary

The app should show the implied `g` value underneath.

Later, the app may map fiscal impulse or oil-money-use concepts to `g`, but that requires an additional empirical bridge.

## 8. Caveats

- The app is a scenario simulator, not a forecast.
- It does not include endogenous feedback from inflation to future rates, from output gap to future demand, or from long-term policy regimes to trend GDP.
- Long-term outputs should be interpreted as stress-test or regime indicators, not forecasts.
