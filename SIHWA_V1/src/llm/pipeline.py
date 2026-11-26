import json
import time
import streamlit as st

from src.config import PERSONA_CONFIGS
from src.llm.client import create_client, call_gemini_json
from src.llm.prompts import (
    build_router_prompt,
    build_architect_prompt,
    build_validator_prompt,
    build_critic_prompt,
    build_writer_prompt,
)
from src.data.profiler import score_columns, extract_schema_context, extract_temporal_context, detect_statistical_outliers
from src.transformation.engine import execute_transformation, rebuild_after_critic, build_ground_truth


@st.cache_data
def get_routed_persona(query, columns, api_key):
    """Determines the persona using LLM, cached so identical queries don't re-route."""
    try:
        client = create_client(api_key)
        prompt = build_router_prompt(query, columns)
        result = call_gemini_json(client, prompt, temperature=0.0)
        return json.loads(result).get("persona", "general").lower()
    except Exception as e:
        st.warning(f"Routing failed, defaulting to 'general'. ({str(e)})")
        return "general"


def run_analysis_pipeline(api_safe_df, business_context, business_rules, persona_override, chat_history, api_key, missing_data_audit=""):
    """
    Runs the full multi-pass Gemini analysis pipeline.

    Returns:
        dict with keys: insights, config, agg_df, chart_x, y_col, color_col,
                        y2_col, chart_type, agg_method, api_safe_df, active_persona
    """
    client = create_client(api_key)

    past_context_str = "\n".join([f"Q: {c['query']} \nA: {c.get('summary','')}" for c in chat_history[-3:]])
    top_cols = score_columns(api_safe_df, business_context)
    schema_context = extract_schema_context(api_safe_df, top_cols)
    temporal_context = extract_temporal_context(api_safe_df)

    with st.status("Running Data Pipeline...", expanded=True) as pipeline_status:

        # ── PASS 0: Router ──
        st.write("Step 1: Routing Query...")
        if persona_override != "Auto-Route":
            active_persona = persona_override
        else:
            active_persona = get_routed_persona(business_context, top_cols, api_key)

        persona_cfg = PERSONA_CONFIGS.get(active_persona, PERSONA_CONFIGS["general"])

        # ── PASS 1: Architect ──
        st.write(f"Step 2: Designing Architecture ({active_persona.title()} Lens)...")
        architect_prompt = build_architect_prompt(
            persona_cfg, past_context_str, business_context,
            schema_context, temporal_context, business_rules,
        )

        config = {}
        for attempt in range(3):
            try:
                result = call_gemini_json(client, architect_prompt, temperature=0.1)
                config = json.loads(result)
                break
            except Exception as e:
                if attempt == 2:
                    pipeline_status.update(label="Pipeline Failed", state="error")
                    st.error(f"Failed to generate architecture after 3 attempts. Error: {str(e)}")
                    return None
                time.sleep(2 ** attempt)

        filter_query = config.get("Filter_Query", "")

        # ── PASS 1.5: Query Validation ──
        st.write("Step 3: Validating Logic...")
        if filter_query:
            try:
                val_prompt = build_validator_prompt(filter_query, top_cols)
                val_result = call_gemini_json(client, val_prompt, temperature=0.0)
                validation = json.loads(val_result)
                if not validation.get("is_valid", True):
                    config["Filter_Query"] = validation.get("corrected_query", filter_query)
            except Exception as e:
                st.warning(f"Query validation failed, proceeding with original query. ({str(e)})")

        # ── PASS 2: Pandas Execution ──
        st.write("Step 4: Executing Pandas Transformations...")
        working_df, agg_df, groupby_col, pop_string, filter_error, agg_error = execute_transformation(api_safe_df, config)

        if filter_error:
            st.error(filter_error)
        if agg_error:
            st.warning(agg_error)

        # ── B1: Stage 1 Critic — Self-Correction Loop ──
        if config.get("Filter_Query") and len(agg_df) < 5:
            st.write("Step 4.5: Critic Logic Review...")
            try:
                critic_prompt = build_critic_prompt(
                    business_context,
                    config.get("Filter_Query"),
                    len(agg_df),
                    agg_df.head(3).to_string(),
                )
                critic_result = call_gemini_json(client, critic_prompt, temperature=0.1)
                critic_json = json.loads(critic_result)
                if not critic_json.get("looks_correct", True) and critic_json.get("corrected_query"):
                    corrected_query = critic_json.get("corrected_query")
                    st.write(f"Critic intervened. Retrying with new filter: {corrected_query}")
                    working_df, agg_df, groupby_col, pop_string, _, _ = rebuild_after_critic(
                        api_safe_df, corrected_query, config
                    )
            except Exception:
                pass  # Critic is advisory; failures are non-fatal

        # ── PASS 3: Writer ──
        st.write("Step 5: Generating Insights...")

        # Run statistical outlier detection on the relevant numeric columns from the aggregated result
        y_col_pipeline = config.get("Chart_Y_Axis")
        y2_col_pipeline = config.get("Chart_Y2_Axis")
        outlier_cols = [c for c in [y_col_pipeline, y2_col_pipeline] if c and c in agg_df.columns]
        outlier_report = detect_statistical_outliers(agg_df, columns=outlier_cols if outlier_cols else None)

        ground_truth_data = build_ground_truth(working_df, agg_df, len(api_safe_df), pop_string, outlier_report, missing_data_audit)
        writer_prompt = build_writer_prompt(persona_cfg, business_context, ground_truth_data)

        try:
            writer_result = call_gemini_json(client, writer_prompt, temperature=0.3)
            insights = json.loads(writer_result)
        except Exception as e:
            st.error(f"Failed to generate final insights: {str(e)}")
            insights = {
                "Executive_Summary": ["Failed to generate insights."],
                "Situation": "Error", "Complication": "Error", "Resolution": "Error",
            }

        pipeline_status.update(label="Analysis Complete!", state="complete", expanded=False)

    # ── Return all results ──
    x_col = config.get("Chart_X_Axis")
    y_col = config.get("Chart_Y_Axis")

    return {
        "insights": insights,
        "config": config,
        "agg_df": agg_df,
        "chart_x": groupby_col if groupby_col in agg_df.columns else x_col,
        "y_col": y_col,
        "color_col": config.get("Chart_Color_Dimension"),
        "y2_col": config.get("Chart_Y2_Axis"),
        "chart_type": config.get("Chart_Type", "bar").lower(),
        "agg_method": config.get("Aggregation_Method", "sum").lower(),
        "api_safe_df": api_safe_df,
        "active_persona": active_persona,
    }
