from pathlib import Path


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
