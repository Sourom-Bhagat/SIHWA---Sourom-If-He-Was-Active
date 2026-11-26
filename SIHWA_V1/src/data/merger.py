import pandas as pd
import streamlit as st


def auto_merge_dfs(dfs):
    """Attempts to intelligently merge multiple uploaded dataframes based on overlapping columns."""
    if not dfs: return pd.DataFrame()
    if len(dfs) == 1: return dfs[0]

    merged_df = dfs[0]
    for next_df in dfs[1:]:
        common_cols = list(set(merged_df.columns).intersection(set(next_df.columns)))
        try:
            if common_cols:
                # A7: Check cardinality before merging
                max_rows = max(len(merged_df), len(next_df))
                cardinality_ok = any(merged_df[c].nunique() < 0.3 * max_rows for c in common_cols)

                if cardinality_ok:
                    merged_df = pd.merge(merged_df, next_df, on=common_cols, how='outer')
                else:
                    st.warning("High-cardinality join keys detected. Falling back to concatenation to avoid cartesian explosion.")
                    merged_df = pd.concat([merged_df, next_df], axis=0, ignore_index=True)
            else:
                merged_df = pd.concat([merged_df, next_df], axis=1)
        except Exception as e:
            st.warning(f"Error merging datasets: {str(e)}")

    if merged_df.empty:
        st.warning("Merge resulted in an empty dataframe. Please check your data overlap.")

    # Check sparsity post-merge
    null_ratio = merged_df.isna().sum().sum() / (merged_df.shape[0] * merged_df.shape[1] + 1e-9)
    if null_ratio > 0.6:
        st.warning(f"High data sparsity detected ({null_ratio:.1%} nulls).")

    return merged_df
