from pathlib import Path

import pandas as pd
import requests


def looks_like_html(value):
    text = str(value).strip().lower()
    return text.startswith("<!doctype") or text.startswith("<html") or "<head>" in text or "<body" in text


def validate_source_dataframe(df, source_name, required_columns=None):
    if df.empty:
        raise ValueError(f"{source_name}: source data is empty")

    html_columns = [col for col in df.columns if looks_like_html(col)]
    html_cells = df.head(5).astype(str).apply(lambda col: col.map(looks_like_html)).any().any()
    if html_columns or html_cells:
        raise ValueError(f"{source_name}: source appears to be HTML, not CSV data")

    if required_columns:
        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            raise ValueError(
                f"{source_name}: missing expected columns {missing}; got {df.columns.tolist()}"
            )


def fetch_ssb_single_series(table_id, params, source_name):
    url = f"https://data.ssb.no/api/pxwebapi/v2/tables/{table_id}/data"
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    content_type = response.headers.get("content-type", "").lower()
    if "json" not in content_type:
        raise ValueError(f"{source_name}: expected JSON from SSB API, got {content_type or 'unknown content type'}")

    data = response.json()
    if "value" not in data or "dimension" not in data or "Tid" not in data["dimension"]:
        raise ValueError(f"{source_name}: unexpected SSB API response shape")

    time_codes = list(data["dimension"]["Tid"]["category"]["index"].keys())
    values = data["value"]
    if not time_codes or not values or len(time_codes) != len(values):
        raise ValueError(f"{source_name}: invalid or empty SSB time series payload")

    df = pd.DataFrame({"time_code": time_codes, "value": values})
    validate_source_dataframe(df, source_name, required_columns=["time_code", "value"])
    return df


def normalize_model_dataset_columns(df):
    if "exp_inflation" not in df.columns and "inflation_expected" in df.columns:
        df = df.rename(columns={"inflation_expected": "exp_inflation"})
    return df


def load_model_dataset(path="data/model_dataset.csv", set_index=True):
    df = pd.read_csv(path, parse_dates=["date"])
    df = normalize_model_dataset_columns(df)
    if set_index and "date" in df.columns:
        df = df.set_index("date")
    return df


def ensure_parent_dir(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save_csv_report(df, path, **to_csv_kwargs):
    path = ensure_parent_dir(path)
    df.to_csv(path, **to_csv_kwargs)
    print(f"\nWrote CSV: {path}")
    print(f"Shape: {df.shape}")
    print(f"Columns: {df.reset_index().columns.tolist() if to_csv_kwargs.get('index', True) else df.columns.tolist()}")
    print("Preview:")
    print(df.head())
