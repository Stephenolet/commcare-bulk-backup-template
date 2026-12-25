"""Write one backup run: raw JSON, flat CSV and Excel files, a field dictionary and a run summary."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


def write_dataset(run_dir: Path, name: str, records: List[Dict[str, Any]]):
    import pandas as pd

    raw = run_dir / "raw-json"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / f"{name}.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    if not records:
        return None

    df = pd.json_normalize(records)
    (run_dir / "csv").mkdir(exist_ok=True)
    df.to_csv(run_dir / "csv" / f"{name}.csv", index=False)

    # The dictionary lists field names, types and completeness only. It does not copy
    # sample values, so it can be shared with people who should not see records.
    rows = []
    for col in df.columns:
        s = df[col]
        non_null = s.dropna()
        rows.append({"dataset": name, "field": col,
                     "type": type(non_null.iloc[0]).__name__ if len(non_null) else "empty",
                     "non_missing": int(s.notna().sum()), "missing": int(s.isna().sum())})
    (run_dir / "data-dictionary").mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(run_dir / "data-dictionary" / f"{name}-fields.csv", index=False)
    return df


def write_forms_by_type(run_dir: Path, forms) -> int:
    if forms is None or forms.empty:
        return 0
    col = next((c for c in ["form.@xmlns", "xmlns", "form.xmlns"] if c in forms.columns), None)
    if col is None:
        return 0
    out = run_dir / "forms-by-type"
    out.mkdir(exist_ok=True)
    index = []
    for i, (xmlns, sub) in enumerate(forms.groupby(col, dropna=False), start=1):
        sub.to_csv(out / f"form-{i:03d}.csv", index=False)
        index.append({"file": f"form-{i:03d}.csv", "xmlns": xmlns, "records": len(sub)})
    import pandas as pd
    pd.DataFrame(index).to_csv(out / "index.csv", index=False)
    return len(index)


def write_workbook(run_dir: Path, datasets: Dict[str, Optional[Any]]) -> Path:
    import pandas as pd

    path = run_dir / "backup-workbook.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        wrote = False
        for name, df in datasets.items():
            if df is not None and not df.empty:
                df.to_excel(w, sheet_name=name[:31], index=False)
                wrote = True
        if not wrote:
            pd.DataFrame({"note": ["No records were returned"]}).to_excel(w, sheet_name="empty", index=False)
    return path
