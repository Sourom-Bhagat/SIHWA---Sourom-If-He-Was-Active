import pandas as pd
import numpy as np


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


def detect_statistical_outliers(df, columns=None, method="iqr", z_threshold=3.0):
    """
    Detects statistical outliers across numeric columns using IQR or Z-Score.

    Args:
        df:           DataFrame to scan.
        columns:      List of columns to check. Defaults to all numeric columns.
        method:       "iqr" (Interquartile Range) or "zscore".
        z_threshold:  Z-score cutoff (only used when method="zscore").

    Returns:
        A plain-text summary string ready to be injected into an LLM prompt.
        Returns an empty string if no outliers are found.
    """
    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns.tolist()

    findings = []

    for col in columns:
        series = df[col].dropna()
        if len(series) < 10:
            continue  # Too few data points for meaningful outlier detection

        if method == "iqr":
            q1 = series.quantile(0.25)
            q3 = series.quantile(0.75)
            iqr = q3 - q1
            if iqr == 0:
                continue
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            outlier_mask = (series < lower) | (series > upper)
        else:  # zscore
            z_scores = (series - series.mean()) / series.std()
            outlier_mask = z_scores.abs() > z_threshold
            lower = series.mean() - z_threshold * series.std()
            upper = series.mean() + z_threshold * series.std()

        outlier_count = outlier_mask.sum()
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

    header = f"Statistical Outlier Report ({method.upper()} method):\n"
    return header + "\n".join(findings)
