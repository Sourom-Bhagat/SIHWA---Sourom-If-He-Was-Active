import pandas as pd
import numpy as np


# Strategy labels used in the sidebar selectbox
MISSING_DATA_STRATEGIES = [
    "Smart Default (Recommended)",
    "Impute: Mean",
    "Impute: Median",
    "Impute: Mode (Most Frequent)",
    "Zero-Fill (0 / Unassigned)",
    "Strict Drop (Complete Cases)",
]


def handle_missing_data(df, strategy="Smart Default (Recommended)"):
    """
    Applies a missing-data handling strategy across the entire dataframe.

    Args:
        df:        The input DataFrame (will not be mutated).
        strategy:  One of MISSING_DATA_STRATEGIES.

    Returns:
        (cleaned_df, audit_string)
        - cleaned_df:    DataFrame with the strategy applied.
        - audit_string:  Human-readable summary of what was done, suitable
                         for injection into the LLM ground truth prompt.
    """
    result = df.copy()

    total_nulls_before = int(result.isna().sum().sum())
    if total_nulls_before == 0:
        return result, "Missing Data Policy: No missing values detected — no action needed."

    numeric_cols = result.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = result.select_dtypes(include=['object', 'category']).columns.tolist()

    num_filled = 0
    cat_filled = 0
    rows_dropped = 0

    # ── Strategy 1: Smart Default ──
    if strategy == "Smart Default (Recommended)":
        # Categorical groupby keys → "Unassigned" (prevents silent row drops in groupby)
        for col in categorical_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                result[col] = result[col].fillna("Unassigned")
                cat_filled += count
        # Numeric columns are left as NaN; Pandas aggregation functions skip them naturally.
        audit = (
            f"Missing Data Policy: Smart Default — "
            f"filled {cat_filled} categorical nulls with 'Unassigned'; "
            f"numeric nulls left as-is for natural aggregation skipping."
        )

    # ── Strategy 2: Impute Mean ──
    elif strategy == "Impute: Mean":
        for col in numeric_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                mean_val = result[col].mean()
                result[col] = result[col].fillna(mean_val)
                num_filled += count
        for col in categorical_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                result[col] = result[col].fillna("Unassigned")
                cat_filled += count
        audit = (
            f"Missing Data Policy: Impute Mean — "
            f"filled {num_filled} numeric nulls with column mean; "
            f"filled {cat_filled} categorical nulls with 'Unassigned'."
        )

    # ── Strategy 3: Impute Median ──
    elif strategy == "Impute: Median":
        for col in numeric_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                median_val = result[col].median()
                result[col] = result[col].fillna(median_val)
                num_filled += count
        for col in categorical_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                result[col] = result[col].fillna("Unassigned")
                cat_filled += count
        audit = (
            f"Missing Data Policy: Impute Median — "
            f"filled {num_filled} numeric nulls with column median; "
            f"filled {cat_filled} categorical nulls with 'Unassigned'."
        )

    # ── Strategy 4: Impute Mode ──
    elif strategy == "Impute: Mode (Most Frequent)":
        for col in numeric_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                mode_val = result[col].mode()
                if not mode_val.empty:
                    result[col] = result[col].fillna(mode_val.iloc[0])
                    num_filled += count
        for col in categorical_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                mode_val = result[col].mode()
                fill_val = mode_val.iloc[0] if not mode_val.empty else "Unassigned"
                result[col] = result[col].fillna(fill_val)
                cat_filled += count
        audit = (
            f"Missing Data Policy: Impute Mode — "
            f"filled {num_filled} numeric nulls and {cat_filled} categorical nulls with column mode."
        )

    # ── Strategy 3: Zero-Fill ──
    elif strategy == "Zero-Fill (0 / Unassigned)":
        for col in numeric_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                result[col] = result[col].fillna(0)
                num_filled += count
        for col in categorical_cols:
            count = int(result[col].isna().sum())
            if count > 0:
                result[col] = result[col].fillna("Unassigned")
                cat_filled += count
        audit = (
            f"Missing Data Policy: Zero-Fill — "
            f"filled {num_filled} numeric nulls with 0; "
            f"filled {cat_filled} categorical nulls with 'Unassigned'."
        )

    # ── Strategy 4: Strict Drop ──
    elif strategy == "Strict Drop (Complete Cases)":
        rows_before = len(result)
        result = result.dropna()
        rows_dropped = rows_before - len(result)
        audit = (
            f"Missing Data Policy: Strict Drop — "
            f"dropped {rows_dropped} rows with any null value "
            f"({rows_dropped / rows_before * 100:.1f}% of rows). "
            f"{len(result)} complete-case rows remain."
        )

    else:
        audit = "Missing Data Policy: Unknown strategy — no action taken."

    return result, audit


def summarize_missing_impact(df, strategy="Smart Default (Recommended)"):
    """
    Returns a short caption string previewing the impact of the chosen strategy
    WITHOUT actually modifying the data. Used for the live sidebar preview.
    """
    total_nulls = int(df.isna().sum().sum())
    if total_nulls == 0:
        return "✅ No missing values detected."

    null_cols = int((df.isna().sum() > 0).sum())
    base = f"📊 {total_nulls} missing cells across {null_cols} column(s)."

    if strategy == "Strict Drop (Complete Cases)":
        rows_with_nulls = int(df.isna().any(axis=1).sum())
        pct = rows_with_nulls / len(df) * 100 if len(df) > 0 else 0
        return f"{base} ⚠️ Would drop {rows_with_nulls} of {len(df)} rows ({pct:.1f}%)."

    return base
