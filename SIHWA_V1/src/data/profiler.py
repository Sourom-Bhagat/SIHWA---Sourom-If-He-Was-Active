import pandas as pd
import numpy as np


# Outlier strategy labels used in the sidebar selectbox
OUTLIER_STRATEGIES = [
    "Flag Only (Keep All)",
    "Cap / Winsorize (IQR)",
    "Remove Outliers (IQR)",
]


def score_columns(df, query):
    """A6: Smart Column Prioritization — ranks columns by relevance to the query."""
    scores = {}
    q_lower = query.lower()
    for col in df.columns:
        s = 1.0
        # Boost if column name appears in the query
        if col.lower() in q_lower: s += 3.0
        # Boost for non-null rate
        s += df[col].notna().mean()
        scores[col] = s
    return sorted(scores, key=scores.get, reverse=True)[:30]


def extract_schema_context(df, columns):
    """A1: Builds enriched schema context for the LLM from prioritized columns."""
    return {
        col: {
            "dtype": str(df[col].dtype),
            "top_values": df[col].value_counts().head(5).index.tolist() if df[col].dtype == 'object' else None,
            "range": [float(df[col].min()), float(df[col].max())] if pd.api.types.is_numeric_dtype(df[col]) else None,
            "null_pct": round(df[col].isna().mean() * 100, 1)
        }
        for col in columns
    }


def extract_temporal_context(df):
    """Extracts date range information from the dataframe."""
    date_cols = df.select_dtypes(include=['datetime64', 'datetimetz']).columns
    if len(date_cols) > 0:
        return f"Time ranges from {df[date_cols[0]].min().strftime('%Y-%m-%d')} to {df[date_cols[0]].max().strftime('%Y-%m-%d')} via '{date_cols[0]}'."
    return "No dates found."


def _compute_iqr_bounds(series):
    """Helper: returns (q1, q3, lower_bound, upper_bound) for a numeric series."""
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    return q1, q3, q1 - 1.5 * iqr, q3 + 1.5 * iqr, iqr


def detect_statistical_outliers(df, columns=None):
    """
    Detects statistical outliers across numeric columns using IQR.
    Runs on BOTH raw filtered data and aggregated data.

    Returns:
        A plain-text summary string ready to be injected into an LLM prompt.
        Returns an empty string if no outliers are found.
    """
    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns.tolist()

    findings = []

    for col in columns:
        series = df[col].dropna()
        if len(series) < 4:
            continue  # Need at least 4 data points for quartiles

        _, _, lower, upper, iqr = _compute_iqr_bounds(series)
        if iqr == 0:
            continue

        outlier_mask = (series < lower) | (series > upper)
        outlier_count = int(outlier_mask.sum())
        if outlier_count == 0:
            continue

        outlier_values = series[outlier_mask]
        pct = round(outlier_count / len(series) * 100, 1)
        findings.append(
            f"  - '{col}': {outlier_count} outliers ({pct}% of rows) "
            f"outside range [{lower:,.2f}, {upper:,.2f}]. "
            f"Extreme values: min={outlier_values.min():,.2f}, max={outlier_values.max():,.2f}."
        )

    if not findings:
        return ""

    header = "Statistical Outlier Report (IQR method):\n"
    return header + "\n".join(findings)


def handle_outliers(df, strategy="Flag Only (Keep All)", columns=None):
    """
    Applies an outlier handling strategy to numeric columns.

    Args:
        df:        Input DataFrame (will not be mutated).
        strategy:  One of OUTLIER_STRATEGIES.
        columns:   List of numeric columns to process. Defaults to all numeric columns.

    Returns:
        (cleaned_df, audit_string)
    """
    result = df.copy()

    if columns is None:
        columns = result.select_dtypes(include=[np.number]).columns.tolist()

    if strategy == "Flag Only (Keep All)":
        # Detection only — no modification
        report = detect_statistical_outliers(result, columns)
        audit = "Outlier Policy: Flag Only — outliers detected and reported but kept in data."
        if not report:
            audit = "Outlier Policy: Flag Only — no statistical outliers detected."
        return result, audit

    total_capped = 0
    total_removed = 0
    col_details = []

    for col in columns:
        series = result[col].dropna()
        if len(series) < 4:
            continue

        _, _, lower, upper, iqr = _compute_iqr_bounds(series)
        if iqr == 0:
            continue

        outlier_mask = (result[col] < lower) | (result[col] > upper)
        outlier_count = int(outlier_mask.sum())
        if outlier_count == 0:
            continue

        if strategy == "Cap / Winsorize (IQR)":
            result[col] = result[col].clip(lower=lower, upper=upper)
            total_capped += outlier_count
            col_details.append(f"'{col}': {outlier_count} values capped to [{lower:,.2f}, {upper:,.2f}]")

        elif strategy == "Remove Outliers (IQR)":
            result = result[~outlier_mask]
            total_removed += outlier_count
            col_details.append(f"'{col}': {outlier_count} outlier rows removed")

    if strategy == "Cap / Winsorize (IQR)":
        detail_str = "; ".join(col_details) if col_details else "no outliers found"
        audit = f"Outlier Policy: Winsorize (IQR) — capped {total_capped} extreme values. Details: {detail_str}."
    elif strategy == "Remove Outliers (IQR)":
        detail_str = "; ".join(col_details) if col_details else "no outliers found"
        audit = (
            f"Outlier Policy: Remove (IQR) — dropped {total_removed} outlier rows. "
            f"{len(result)} rows remain. Details: {detail_str}."
        )
    else:
        audit = "Outlier Policy: Unknown strategy — no action taken."

    return result, audit


def summarize_outlier_impact(df, strategy="Flag Only (Keep All)", columns=None):
    """
    Returns a short caption string previewing the impact of the chosen outlier strategy
    WITHOUT actually modifying the data. Used for the live sidebar preview.
    """
    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns.tolist()

    total_outliers = 0
    affected_cols = 0

    for col in columns:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        _, _, lower, upper, iqr = _compute_iqr_bounds(series)
        if iqr == 0:
            continue
        count = int(((series < lower) | (series > upper)).sum())
        if count > 0:
            total_outliers += count
            affected_cols += 1

    if total_outliers == 0:
        return "✅ No statistical outliers detected."

    base = f"📊 {total_outliers} outlier values across {affected_cols} column(s)."

    if strategy == "Remove Outliers (IQR)":
        return f"{base} ⚠️ Would remove up to {total_outliers} rows."
    elif strategy == "Cap / Winsorize (IQR)":
        return f"{base} Values will be capped to IQR bounds."
    return base
