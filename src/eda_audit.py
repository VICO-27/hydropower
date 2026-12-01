"""Exploratory data audit for the Hydropower Climate Optimisation Challenge.

Inspects:
1. Train date range in Data.csv vs. test date range in SampleSubmission.csv.
2. Whether `kwh` is incremental per 5-min interval or cumulative, plus null/zero/phase stats.
3. Exact overlap between `Source` in Data.csv and target users in SampleSubmission.csv.
4. Date range, granularity, and missing values in Kalam Climate Data.xlsx.
"""

from __future__ import annotations

from pathlib import Path
import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DATA_CSV = RAW_DIR / "Data.csv"
SAMPLE_SUB_CSV = RAW_DIR / "SampleSubmission.csv"
CLIMATE_XLSX = RAW_DIR / "Climate Data" / "Kalam Climate Data.xlsx"


def get_duckdb_conn() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(database=":memory:")
    con.execute("SET preserve_insertion_order = false;")
    return con


def audit_sample_submission(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    print("=" * 80)
    print("1. SAMPLE SUBMISSION AUDIT")
    print("=" * 80)

    sub_df = pd.read_csv(SAMPLE_SUB_CSV)
    print(f"Rows: {len(sub_df):,} | Columns: {list(sub_df.columns)}")
    print(f"Nulls:\n{sub_df.isna().sum().to_string()}")

    # ID format: YYYY-MM-DD_consumer_device_X_data_user_Y
    extracted = sub_df["ID"].str.extract(
        r"^(\d{4}-\d{2}-\d{2})_(consumer_device_(\d+)_data_user_(\d+))$"
    )
    unmatched = extracted.isna().any(axis=1).sum()
    print(f"Unmatched ID format rows: {unmatched}")

    sub_df["date"] = pd.to_datetime(extracted[0])
    sub_df["source"] = extracted[1]
    sub_df["device_id"] = extracted[2].astype(int)
    sub_df["user_id"] = extracted[3].astype(int)

    print(
        f"Test date range: {sub_df['date'].min().date()} to {sub_df['date'].max().date()} "
        f"({sub_df['date'].nunique()} unique dates)"
    )
    print(f"Unique target sources: {sub_df['source'].nunique()}")
    print(f"Unique devices in test: {sorted(sub_df['device_id'].unique().tolist())}")
    print(
        f"Unique data_user IDs in test: {sub_df['user_id'].nunique()} "
        f"(min={sub_df['user_id'].min()}, max={sub_df['user_id'].max()})"
    )

    per_source = (
        sub_df.groupby("source")
        .agg(
            n_days=("date", "count"),
            n_unique_days=("date", "nunique"),
            min_date=("date", "min"),
            max_date=("date", "max"),
        )
        .reset_index()
    )
    per_source["span_days"] = (
        per_source["max_date"] - per_source["min_date"]
    ).dt.days + 1
    per_source["is_contiguous"] = per_source["n_unique_days"] == per_source["span_days"]

    print("\nTest days per target source distribution:")
    print(per_source["n_days"].value_counts().sort_index().to_string())
    print(
        f"All test target windows contiguous: {per_source['is_contiguous'].all()} "
        f"(non-contiguous count={(~per_source['is_contiguous']).sum()})"
    )
    print("\nTest window start/end combinations:")
    print(
        per_source.groupby(["min_date", "max_date", "n_days"])
        .size()
        .reset_index(name="n_sources")
        .to_string(index=False)
    )
    return sub_df


def audit_telemetry(
    con: duckdb.DuckDBPyConnection, sub_df: pd.DataFrame
) -> pd.DataFrame:
    print("\n" + "=" * 80)
    print("2. DATA.CSV TELEMETRY AUDIT (DUCKDB STREAMING)")
    print("=" * 80)

    schema = con.execute(
        f"DESCRIBE SELECT * FROM read_csv('{DATA_CSV}', header=true, all_varchar=false, sample_size=20000);"
    ).fetchdf()
    print("Detected CSV schema (default inference):")
    print(schema[["column_name", "column_type"]].to_string(index=False))

    # Read with explicit types so v_blue and v_yellow are safely parsed with TRY_CAST
    base_cte = f"""
    WITH raw AS (
        SELECT
            TRY_CAST(date_time AS TIMESTAMP) AS ts,
            date_time AS raw_date_time,
            TRY_CAST(v_red AS DOUBLE) AS v_red,
            TRY_CAST(current AS DOUBLE) AS current,
            TRY_CAST(power_factor AS DOUBLE) AS power_factor,
            TRY_CAST(kwh AS DOUBLE) AS kwh,
            Source AS source,
            TRY_CAST(v_blue AS DOUBLE) AS v_blue,
            TRY_CAST(v_yellow AS DOUBLE) AS v_yellow,
            TRY_CAST(consumer_device_9 AS BIGINT) AS consumer_device_9,
            TRY_CAST(consumer_device_x AS BIGINT) AS consumer_device_x
        FROM read_csv(
            '{DATA_CSV}',
            header=true,
            columns={{
                'date_time': 'VARCHAR',
                'v_red': 'VARCHAR',
                'current': 'VARCHAR',
                'power_factor': 'VARCHAR',
                'kwh': 'VARCHAR',
                'Source': 'VARCHAR',
                'v_blue': 'VARCHAR',
                'v_yellow': 'VARCHAR',
                'consumer_device_9': 'VARCHAR',
                'consumer_device_x': 'VARCHAR'
            }}
        )
    )
    """

    overview = con.execute(
        base_cte
        + """
        SELECT
            COUNT(*) AS total_rows,
            COUNT(ts) AS valid_ts_rows,
            MIN(ts) AS min_ts,
            MAX(ts) AS max_ts,
            COUNT(DISTINCT source) AS n_sources,
            COUNT(DISTINCT DATE_TRUNC('day', ts)) AS n_days,
            SUM(CASE WHEN kwh IS NULL THEN 1 ELSE 0 END) AS kwh_nulls,
            SUM(CASE WHEN kwh = 0 THEN 1 ELSE 0 END) AS kwh_zeros,
            SUM(CASE WHEN kwh < 0 THEN 1 ELSE 0 END) AS kwh_negatives,
            SUM(CASE WHEN kwh > 0 THEN 1 ELSE 0 END) AS kwh_positives,
            MIN(kwh) AS kwh_min,
            QUANTILE_CONT(kwh, 0.25) AS kwh_p25,
            QUANTILE_CONT(kwh, 0.50) AS kwh_p50,
            QUANTILE_CONT(kwh, 0.75) AS kwh_p75,
            QUANTILE_CONT(kwh, 0.99) AS kwh_p99,
            MAX(kwh) AS kwh_max,
            AVG(kwh) AS kwh_mean,
            SUM(CASE WHEN v_red IS NULL THEN 1 ELSE 0 END) AS v_red_nulls,
            SUM(CASE WHEN v_red = 0 THEN 1 ELSE 0 END) AS v_red_zeros,
            SUM(CASE WHEN v_blue IS NOT NULL THEN 1 ELSE 0 END) AS v_blue_nonnull,
            SUM(CASE WHEN v_yellow IS NOT NULL THEN 1 ELSE 0 END) AS v_yellow_nonnull,
            SUM(CASE WHEN current IS NULL THEN 1 ELSE 0 END) AS current_nulls,
            SUM(CASE WHEN current = 0 THEN 1 ELSE 0 END) AS current_zeros,
            SUM(CASE WHEN power_factor IS NULL THEN 1 ELSE 0 END) AS pf_nulls,
            SUM(CASE WHEN power_factor = 0 THEN 1 ELSE 0 END) AS pf_zeros
        FROM raw;
        """
    ).fetchdf()
    print("\nOverall Data.csv summary:")
    for col in overview.columns:
        print(f"  {col}: {overview.iloc[0][col]}")

    # Check incremental vs cumulative kwh:
    # 1) Fraction of consecutive intervals where kwh decreases (cumulative meter only resets rarely; incremental fluctuates constantly)
    # 2) Comparison against instantaneous energy estimate (V * I * PF * 5/60 / 1000 for 1-phase, or (V_r + V_b + V_y)... check correlation/ratio)
    kwh_behavior = con.execute(
        base_cte
        + """
        , ordered AS (
            SELECT
                source,
                ts,
                kwh,
                v_red,
                v_blue,
                v_yellow,
                current,
                power_factor,
                consumer_device_9,
                consumer_device_x,
                LAG(kwh) OVER (PARTITION BY source ORDER BY ts) AS prev_kwh,
                DATE_DIFF('second', LAG(ts) OVER (PARTITION BY source ORDER BY ts), ts) AS dt_sec
            FROM raw
            WHERE ts IS NOT NULL
        )
        SELECT
            COUNT(*) AS total_rows,
            SUM(CASE WHEN prev_kwh IS NOT NULL THEN 1 ELSE 0 END) AS lag_pairs,
            SUM(CASE WHEN kwh > prev_kwh THEN 1 ELSE 0 END) AS n_strict_increase,
            SUM(CASE WHEN kwh = prev_kwh THEN 1 ELSE 0 END) AS n_equal,
            SUM(CASE WHEN kwh < prev_kwh THEN 1 ELSE 0 END) AS n_strict_decrease,
            SUM(CASE WHEN dt_sec = 300 THEN 1 ELSE 0 END) AS n_dt_300s,
            SUM(CASE WHEN dt_sec = 0 THEN 1 ELSE 0 END) AS n_dt_0s_dup,
            SUM(CASE WHEN dt_sec > 300 THEN 1 ELSE 0 END) AS n_dt_gap_gt_300s,
            SUM(CASE WHEN dt_sec IS NOT NULL AND dt_sec < 300 AND dt_sec > 0 THEN 1 ELSE 0 END) AS n_dt_lt_300s,
            AVG(ABS(kwh - (COALESCE(v_red, v_blue, v_yellow) * current * power_factor / 12000.0))) AS mae_kwh_formula,
            MAX(ABS(kwh - (COALESCE(v_red, v_blue, v_yellow) * current * power_factor / 12000.0))) AS max_err_kwh_formula,
            SUM(CASE WHEN consumer_device_9 = 1 THEN 1 ELSE 0 END) AS dev9_ones,
            COUNT(DISTINCT consumer_device_x) AS uniq_devx
        FROM ordered;
        """
    ).fetchdf()
    print("\nkWh incremental vs cumulative & timestamp step check:")
    for col in kwh_behavior.columns:
        print(f"  {col}: {kwh_behavior.iloc[0][col]}")

    # Per-source summary
    per_source = con.execute(
        base_cte
        + """
        SELECT
            source,
            COUNT(*) AS n_rows,
            MIN(ts) AS min_ts,
            MAX(ts) AS max_ts,
            COUNT(DISTINCT DATE_TRUNC('day', ts)) AS n_days,
            SUM(CASE WHEN v_red IS NOT NULL THEN 1 ELSE 0 END) AS v_red_nonnull,
            SUM(CASE WHEN v_blue IS NOT NULL THEN 1 ELSE 0 END) AS v_blue_nonnull,
            SUM(CASE WHEN v_yellow IS NOT NULL THEN 1 ELSE 0 END) AS v_yellow_nonnull,
            SUM(kwh) AS total_kwh,
            AVG(kwh) AS mean_interval_kwh,
            SUM(CASE WHEN kwh = 0 THEN 1 ELSE 0 END) AS kwh_zero_rows
        FROM raw
        GROUP BY source
        ORDER BY source;
        """
    ).fetchdf()
    return per_source


def audit_overlap(
    train_sources: pd.DataFrame, sub_df: pd.DataFrame
) -> None:
    print("\n" + "=" * 80)
    print("3. SOURCE OVERLAP & REFERENCE DEVICES AUDIT")
    print("=" * 80)

    test_agg = (
        sub_df.groupby("source")
        .agg(
            test_days=("date", "count"),
            test_min_date=("date", "min"),
            test_max_date=("date", "max"),
        )
        .reset_index()
    )

    merged = train_sources.merge(test_agg, on="source", how="outer")
    merged["in_train"] = merged["n_rows"].notna()
    merged["in_test"] = merged["test_days"].notna()

    def _phase(row: pd.Series) -> str:
        phases = []
        if (row.get("v_red_nonnull") or 0) > 0:
            phases.append("red")
        if (row.get("v_blue_nonnull") or 0) > 0:
            phases.append("blue")
        if (row.get("v_yellow_nonnull") or 0) > 0:
            phases.append("yellow")
        return "+".join(phases) if phases else "none"

    merged["phase"] = merged.apply(_phase, axis=1)

    # Parse device and user IDs
    parts = merged["source"].str.extract(
        r"^consumer_device_(\d+)_data_user_(\d+)$"
    )
    merged["device_id"] = pd.to_numeric(parts[0], errors="coerce")
    merged["user_id"] = pd.to_numeric(parts[1], errors="coerce")

    n_train = merged["in_train"].sum()
    n_test = merged["in_test"].sum()
    n_both = (merged["in_train"] & merged["in_test"]).sum()
    n_ref = (merged["in_train"] & ~merged["in_test"]).sum()
    n_test_only = (~merged["in_train"] & merged["in_test"]).sum()

    print(f"Total unique sources in Data.csv: {n_train}")
    print(f"Total unique target sources in SampleSubmission.csv: {n_test}")
    print(f"Intersection (train & test target): {n_both}")
    print(f"Reference sources (in train ONLY, no test targets): {n_ref}")
    print(f"Test-only sources (in test ONLY, not in train): {n_test_only}")
    print(f"Total consumer_device_X IDs in train: {merged.loc[merged['in_train'], 'device_id'].nunique()}")
    print(f"Total consumer_device_X IDs with test targets: {merged.loc[merged['in_test'], 'device_id'].nunique()}")

    # Phase breakdown
    print("\nPhase breakdown across train sources:")
    print(
        merged[merged["in_train"]]
        .groupby(["in_test", "phase"])
        .size()
        .reset_index(name="n_sources")
        .to_string(index=False)
    )

    # Gap between train max date and test min date for target sources
    both_df = merged[merged["in_train"] & merged["in_test"]].copy()
    both_df["train_max_date"] = pd.to_datetime(both_df["max_ts"]).dt.normalize()
    both_df["train_min_date"] = pd.to_datetime(both_df["min_ts"]).dt.normalize()
    both_df["gap_days"] = (
        both_df["test_min_date"] - both_df["train_max_date"]
    ).dt.days
    print("\nTrain-to-Test date gap (test_min_date - train_max_date) for target sources:")
    print(both_df["gap_days"].value_counts().sort_index().to_string())

    print("\nTrain min/max date & days range across target sources:")
    print(
        f"  min_ts range: {both_df['min_ts'].min()} to {both_df['min_ts'].max()}"
    )
    print(
        f"  max_ts range: {both_df['max_ts'].min()} to {both_df['max_ts'].max()}"
    )
    print(
        f"  train n_days: min={both_df['n_days'].min()}, median={both_df['n_days'].median()}, max={both_df['n_days'].max()}"
    )

    # Device ID summary (train vs test)
    print("\nDevice ID summary (train vs test):")
    dev_summary = (
        merged.groupby("device_id")
        .agg(
            n_train=("in_train", "sum"),
            n_test=("in_test", "sum"),
            n_ref=("in_test", lambda s: (~s).sum()),
            n_red=("phase", lambda s: (s == "red").sum()),
            n_blue=("phase", lambda s: (s == "blue").sum()),
            n_yellow=("phase", lambda s: (s == "yellow").sum()),
            min_ts=("min_ts", "min"),
            max_ts=("max_ts", "max"),
        )
        .reset_index()
    )
    print(dev_summary.to_string(index=False))


def audit_climate() -> None:
    print("\n" + "=" * 80)
    print("4. KALAM CLIMATE DATA.XLSX AUDIT")
    print("=" * 80)

    raw_xl = pd.read_excel(CLIMATE_XLSX, sheet_name="Sheet1")
    print(f"Raw Excel shape: {raw_xl.shape}")

    # Identify completely empty columns (likely Excel formatting artifacts)
    empty_cols = [c for c in raw_xl.columns if raw_xl[c].isna().all()]
    non_empty_cols = [c for c in raw_xl.columns if c not in empty_cols]
    print(f"Completely empty columns ({len(empty_cols)}): {empty_cols}")
    print(f"Populated columns ({len(non_empty_cols)}): {non_empty_cols}")

    df = raw_xl[non_empty_cols].copy()
    # Drop completely empty rows if any
    all_na_rows = df.isna().all(axis=1).sum()
    print(f"Completely empty rows: {all_na_rows}")
    df = df.dropna(how="all").copy()

    df["Date Time"] = pd.to_datetime(df["Date Time"])
    df = df.sort_values("Date Time")

    print(
        f"Climate date range: {df['Date Time'].min()} to {df['Date Time'].max()} "
        f"(rows={len(df):,}, unique timestamps={df['Date Time'].nunique():,})"
    )

    diffs = df["Date Time"].diff().dropna()
    print("\nTimestamp step distribution:")
    print(diffs.value_counts().sort_index().to_string())

    print("\nMissing values per populated column:")
    miss = pd.DataFrame(
        {
            "non_null": df.notna().sum(),
            "null_count": df.isna().sum(),
            "null_pct": (df.isna().mean() * 100).round(4),
            "dtype": df.dtypes.astype(str),
        }
    )
    print(miss.to_string())

    print("\nNumeric summary statistics:")
    print(df.drop(columns=["Date Time"]).describe().T.to_string())


def main() -> None:
    con = get_duckdb_conn()
    try:
        sub_df = audit_sample_submission(con)
        train_sources = audit_telemetry(con, sub_df)
        audit_overlap(train_sources, sub_df)
        audit_climate()
    finally:
        con.close()


if __name__ == "__main__":
    main()
