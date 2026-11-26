import pandas as pd
from src.config import PERIOD_FORMATS
from src.data.profiler import handle_outliers, detect_statistical_outliers


def execute_transformation(df, config, outlier_strategy="Flag Only (Keep All)"):
    """
    Runs the full Pandas transformation pipeline:
    filtering, outlier handling, time bucketing, full-table aggregation, then truncation.

    Returns:
        (working_df, agg_df, groupby_col, pop_string, filter_error, agg_error, outlier_report)
    """
    filter_query = config.get("Filter_Query", "")
    x_col = config.get("Chart_X_Axis")
    y_col = config.get("Chart_Y_Axis")
    y2_col = config.get("Chart_Y2_Axis")
    color_col = config.get("Chart_Color_Dimension")
    agg_method = config.get("Aggregation_Method", "sum").lower()
    time_grouping = config.get("Time_Grouping", "none").lower()

    working_df = df.copy()
    filter_error = None

    # ── Apply filter ──
    if filter_query:
        try:
            working_df = working_df.query(filter_query)
        except Exception as e:
            filter_error = f"Pandas .query() failed on string: `{filter_query}`. Error: {str(e)}"
            working_df = working_df.head(10)

    # ── Fix 1: Fill categorical nulls on groupby keys so no rows are silently dropped ──
    categorical_cols = [c for c in [x_col, color_col] if c and c in working_df.columns]
    for col in categorical_cols:
        if working_df[col].dtype == object or str(working_df[col].dtype) == 'category':
            working_df[col] = working_df[col].fillna("Unassigned")

    # ── Fix 2: Drop rows where the primary metric (Y_Axis) is null so aggregations are valid ──
    if y_col and y_col in working_df.columns:
        working_df = working_df.dropna(subset=[y_col])

    # ── Outlier Handling (on raw filtered rows BEFORE aggregation so charts & totals reflect it) ──
    outlier_cols = [c for c in [y_col, y2_col] if c and c in working_df.columns]
    target_outlier_cols = outlier_cols if outlier_cols else None
    raw_outlier_report = detect_statistical_outliers(working_df, columns=target_outlier_cols)
    working_df, outlier_audit = handle_outliers(working_df, strategy=outlier_strategy, columns=target_outlier_cols)
    outlier_report = outlier_audit + ("\n" + raw_outlier_report if raw_outlier_report else "")

    # ── Time Bucketing ──
    groupby_col = x_col
    if time_grouping != "none" and time_grouping in PERIOD_FORMATS:
        fmt, freq = PERIOD_FORMATS[time_grouping]
        date_series = pd.to_datetime(working_df[x_col], errors='coerce')
        if pd.api.types.is_datetime64_any_dtype(date_series):
            period_col = f"{x_col}_{time_grouping.capitalize()}"
            working_df[period_col] = date_series.dt.to_period(freq).astype(str) if freq else date_series.dt.strftime(fmt)
            groupby_col = period_col

    # ── Fix 3: Aggregation on FULL filtered dataset first, then truncate ──
    # (old code sampled 500 rows BEFORE groupby, distorting business totals)
    agg_df = None
    pop_string = ""
    agg_error = None

    try:
        safe_agg = agg_method if agg_method in ('sum', 'mean', 'count', 'max', 'min') else 'sum'
        group_cols = [groupby_col]
        if color_col and color_col in working_df.columns:
            group_cols.append(color_col)

        agg_dict = {y_col: safe_agg}
        if y2_col and y2_col in working_df.columns:
            agg_dict[y2_col] = safe_agg

        # Aggregate over the ENTIRE filtered dataset — no pre-sampling
        agg_df = working_df.groupby(group_cols, as_index=False).agg(agg_dict)

        # Period-over-Period delta (computed on full aggregation)
        if time_grouping != "none" and not color_col:
            agg_df = agg_df.sort_values(groupby_col)
            if len(agg_df) > 1:
                latest_val = agg_df.iloc[-1][y_col]
                prev_val = agg_df.iloc[-2][y_col]
                delta = ((latest_val - prev_val) / prev_val * 100) if prev_val else 0
                pop_string = f"\nPeriod-over-Period Delta ({time_grouping}): {delta:+.2f}% on {y_col}."

        sort_ascending = (time_grouping != "none")
        agg_df = agg_df.sort_values(by=groupby_col if sort_ascending else y_col, ascending=sort_ascending)

        # Truncate the aggregated result rows for LLM context & chart readability,
        # NOT the raw working_df. Business totals are already correct at this point.
        if not sort_ascending and not color_col:
            agg_df = agg_df.head(15)

    except Exception as e:
        agg_error = f"Aggregation logic failed, falling back to raw sample. ({str(e)})"
        agg_df = working_df.head(10)
        groupby_col = x_col
        pop_string = ""

    return working_df, agg_df, groupby_col, pop_string, filter_error, agg_error, outlier_report


def rebuild_after_critic(df, filter_query, config, outlier_strategy="Flag Only (Keep All)"):
    """Re-runs transformation after the Critic corrects the filter query."""
    corrected_config = dict(config)
    corrected_config["Filter_Query"] = filter_query
    return execute_transformation(df, corrected_config, outlier_strategy=outlier_strategy)


def build_ground_truth(working_df, agg_df, total_rows, pop_string, outlier_report="", missing_data_audit=""):
    """A3/A4: Row-based truncation and row-count transparency for the Writer.
    Now also includes the statistical outlier report and missing-data audit when available."""
    agg_str = agg_df.head(25).to_string(index=False)
    outlier_section = f"\n\n{outlier_report}" if outlier_report else ""
    audit_section = f"\n{missing_data_audit}" if missing_data_audit else ""
    return (
        f"Rows matched: {len(working_df)} out of {total_rows} total rows\n"
        f"({(len(working_df) / total_rows * 100) if total_rows > 0 else 0:.1f}% of dataset)\n"
        f"{audit_section}\n"
        f"Aggregated Data:\n{agg_str}{pop_string}{outlier_section}"
    )
