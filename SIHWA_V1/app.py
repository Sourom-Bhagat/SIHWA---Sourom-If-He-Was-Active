import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import os
from datetime import datetime
import warnings

from src.config import PERSONA_CONFIGS, VERCEL_CSS
from src.data.pii_sanitizer import strip_pii
from src.data.merger import auto_merge_dfs
from src.data.cleaner import handle_missing_data, summarize_missing_impact, MISSING_DATA_STRATEGIES
from src.data.profiler import OUTLIER_STRATEGIES, summarize_outlier_impact
from src.llm.pipeline import run_analysis_pipeline
from src.visualization.charts import build_chart, apply_dark_theme, apply_light_theme
from src.reports.docx_exporter import generate_word_report
from src.utils.session import save_history, clear_history, init_session_state
from src.utils.audio import transcribe_audio

# Suppress yellow exception/warning bars for a clean UI
warnings.filterwarnings('ignore')

# ── PAGE SETUP ─────────────────────────────────────────────────────────────────
st.set_page_config(page_title="SIHWA Co-Pilot", layout="wide")
st.markdown(VERCEL_CSS, unsafe_allow_html=True)
init_session_state()

# ── TOP ROW UI ─────────────────────────────────────────────────────────────────
col1, col2 = st.columns([0.85, 0.15])
with col1:
    st.title("SIHWA: Sourom If He Was Active")
    if st.session_state.current_persona != "general":
        st.caption(f"🧠 Currently operating as: **{st.session_state.current_persona.title()}**")
with col2:
    st.write("")
    manual_run_button = st.button("🚀 Run Pipeline", type="primary", use_container_width=True, disabled=st.session_state.is_running)
    if st.button("💾 Save Session", use_container_width=True, disabled=st.session_state.is_running or not st.session_state.chat_history):
        save_history(st.session_state.chat_history)
        st.toast("Session history saved successfully!", icon="✅")

run_pipeline = manual_run_button or st.session_state.trigger_run
if run_pipeline:
    st.session_state.trigger_run = False
    st.session_state.is_running = True

# ── SIDEBAR CONFIGURATION ─────────────────────────────────────────────────────
st.sidebar.header("1. API Configuration")

env_key = os.environ.get("GEMINI_API_KEY", "")
try: secret_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception: secret_key = ""
default_api_key = env_key or secret_key

api_key = st.sidebar.text_input("Enter Gemini API Key", value=default_api_key, type="password", disabled=st.session_state.is_running)
if api_key and len(api_key) < 20:
    st.sidebar.warning("API key looks malformed (too short).")

st.sidebar.header("2. Data Ingestion")
uploaded_files = st.sidebar.file_uploader("Upload CSV/Excel (Multi-file supported)", type=["csv", "xlsx"], accept_multiple_files=True, disabled=st.session_state.is_running)

st.sidebar.header("3. Business Context Engine")
text_slot = st.sidebar.empty()
audio_slot = st.sidebar.empty()

audio_context = audio_slot.audio_input("Or ask via voice:", key=f"voice_{st.session_state.audio_key}", disabled=st.session_state.is_running)

if audio_context is not None and not st.session_state.is_running:
    if not api_key:
        st.sidebar.warning("Please enter your API key to use voice input.")
    else:
        audio_slot.empty()
        with st.sidebar.status("Transcribing voice...", expanded=True) as status:
            result = transcribe_audio(audio_context.getvalue(), audio_context.type, api_key)
            if result:
                st.session_state.text_context_input = result
                st.session_state.trigger_run = True
                st.session_state.audio_key += 1
                status.update(label="Transcription complete!", state="complete", expanded=False)
                st.rerun()
            else:
                status.update(label="Failed", state="error")

text_context = text_slot.text_area("Ask your question:", key="text_context_input", disabled=st.session_state.is_running)
business_context = st.session_state.text_context_input

st.sidebar.header("4. Advanced Overrides")
persona_override = st.sidebar.selectbox("Override Persona Lens", ["Auto-Route", "marketing", "sales"], index=0, disabled=st.session_state.is_running)
missing_data_strategy = st.sidebar.selectbox(
    "Missing Data Handling",
    MISSING_DATA_STRATEGIES,
    index=0,
    disabled=st.session_state.is_running,
    help="Controls how null/missing values are treated before analysis runs.",
)
outlier_strategy = st.sidebar.selectbox(
    "Outlier Handling",
    OUTLIER_STRATEGIES,
    index=0,
    disabled=st.session_state.is_running,
    help="Controls how statistical outliers (IQR method) are treated before analysis runs.",
)
business_rules = st.sidebar.text_area("Manual Overrides (one per line):", placeholder="Reach = impressions_count", disabled=st.session_state.is_running)

st.sidebar.button("🧹 Clear Chat History", on_click=clear_history, disabled=st.session_state.is_running)

# ── CHAT HISTORY ───────────────────────────────────────────────────────────────
if st.session_state.chat_history:
    st.markdown("### Session History")
    for chat in st.session_state.chat_history[-4:]:
        st.markdown(f"<div class='chat-bubble chat-user'><b>You:</b> {chat['query']}</div>", unsafe_allow_html=True)
        if 'summary' in chat:
            st.markdown(f"<div class='chat-bubble chat-assistant'><b>Assistant:</b> {chat['summary']}</div>", unsafe_allow_html=True)
    st.divider()

# ── MAIN WORKFLOW ──────────────────────────────────────────────────────────────
if uploaded_files:
    current_file_hash = "-".join([f.name for f in uploaded_files])
    if 'raw_df' not in st.session_state or st.session_state.get('uploaded_files_hash') != current_file_hash:
        raw_dfs = []
        for f in uploaded_files:
            try:
                if f.name.endswith('.csv'): raw_dfs.append(pd.read_csv(f))
                else: raw_dfs.append(pd.read_excel(f))
            except Exception as e:
                st.error(f"Error reading {f.name}: {e}")
        st.session_state.raw_df = auto_merge_dfs(raw_dfs)
        st.session_state.uploaded_files_hash = current_file_hash

    df = st.session_state.raw_df
    cleaned_df = df.drop_duplicates().reset_index(drop=True).copy()

    with st.expander("Raw Data & Quality Preview (Click to Expand)", expanded=False):
        c1, c2, c3 = st.columns(3)
        c1.metric("Rows", df.shape[0])
        c2.metric("Columns", df.shape[1])
        c3.metric("Missing Values", df.isna().sum().sum())
        dtypes_counts = df.dtypes.astype(str).value_counts().to_dict()
        st.caption(f"**Data Types:** {', '.join([f'{k}: {v}' for k, v in dtypes_counts.items()])}")
        # Live preview of the missing data strategy impact
        impact_preview = summarize_missing_impact(cleaned_df, missing_data_strategy)
        st.caption(f"**Missing Data ({missing_data_strategy}):** {impact_preview}")
        # Live preview of the outlier strategy impact
        outlier_preview = summarize_outlier_impact(cleaned_df, outlier_strategy)
        st.caption(f"**Outliers ({outlier_strategy}):** {outlier_preview}")
        st.dataframe(df.head())

    # ── PIPELINE EXECUTION ──
    if run_pipeline:
        if not api_key:
            st.error("Please enter your Gemini API Key.")
            st.session_state.is_running = False
            st.rerun()
        elif not business_context:
            st.info("Please ask a question.")
            st.session_state.is_running = False
            st.rerun()
        else:
            api_safe_df = strip_pii(cleaned_df)
            api_safe_df, missing_data_audit = handle_missing_data(api_safe_df, missing_data_strategy)
            results = run_analysis_pipeline(
                api_safe_df, business_context, business_rules,
                persona_override, st.session_state.chat_history, api_key,
                missing_data_audit=missing_data_audit,
                outlier_strategy=outlier_strategy,
            )

            if results is None:
                st.session_state.is_running = False
                st.stop()

            st.session_state.is_running = False
            st.session_state.last_run_time = datetime.now().strftime("%I:%M:%S %p")
            st.session_state.current_persona = results["active_persona"]

            exec_summary_text = " ".join(results["insights"].get("Executive_Summary", []))

            # Don't persist failed runs to session history
            is_failed = "Failed to generate insights" in exec_summary_text
            if not is_failed:
                new_chat = {"query": business_context, "summary": exec_summary_text}
                st.session_state.chat_history.append(new_chat)

            st.session_state.latest_results = results
            st.rerun()

    # ── OUTPUT TABS RENDERING ──
    if "latest_results" in st.session_state:
        res = st.session_state.latest_results
        insights = res["insights"]
        config = res["config"]
        agg_df = res["agg_df"]
        chart_x = res["chart_x"]
        y_col = res["y_col"]
        color_col = res["color_col"]
        y2_col = res["y2_col"]
        chart_type = res["chart_type"]
        agg_method = res["agg_method"]
        api_safe_df = res["api_safe_df"]

        if st.session_state.last_run_time:
            st.caption(f"⏱️ **Last Run:** {st.session_state.last_run_time}")

        dax_commands = config.get("DAX_Commands", [])

        # A5: Added Data Profile Tab
        tabs_list = ["Executive Summary", "S-C-R Summary", "Visualization", "Cleaned Data (PII Safe)", "Data Profile"]
        if dax_commands: tabs_list.insert(3, "DAX Commands")
        _tabs = st.tabs(tabs_list)

        # ── Tab 0: Executive Summary ──
        with _tabs[0]:
            col_a, col_b = st.columns([0.8, 0.2])
            with col_a: st.subheader("Executive Summary")
            with col_b: st.button("📋 Copy Text", key="copy_btn", help="Highlight text below to copy")

            for i, b in enumerate(insights.get("Executive_Summary", [])):
                clean_b = str(b).replace('$', r'\$')
                if i == 0: st.markdown(f"### **{clean_b}**")
                else: st.markdown(f"- {clean_b}")

            if insights.get("Anomalies"):
                st.markdown("#### 🚨 Detected Anomalies")
                for a in insights.get("Anomalies", []):
                    clean_a = str(a).replace('$', r'\$')
                    st.markdown(f"- {clean_a}")

        # ── Tab 1: S-C-R Summary ──
        with _tabs[1]:
            st.write(f"**Situation:** {insights.get('Situation')}")
            st.write(f"**Complication:** {insights.get('Complication')}")
            st.write(f"**Resolution:** {insights.get('Resolution')}")

        # ── Tab 2: Visualization ──
        with _tabs[2]:
            st.markdown(f"### {config.get('Chart_Title', 'Analysis')}")

            fig = build_chart(agg_df, chart_type, chart_x, y_col, color_col, y2_col, agg_method)
            if fig:
                apply_dark_theme(fig)
                st.plotly_chart(fig, use_container_width=True)

                try:
                    export_fig = apply_light_theme(fig)
                    doc_bytes = generate_word_report(insights, config, agg_df, chart_x, y_col, export_fig)
                    st.download_button("📄 Export Word Report", data=doc_bytes, file_name="analytics.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
                except Exception as e:
                    st.warning(f"Word export generation failed: {str(e)}")
            else:
                st.info("Chart requires valid axes mappings. Check available columns.")

        # ── Tab 3 (optional): DAX Commands ──
        if dax_commands:
            with _tabs[3]:
                for measure in dax_commands:
                    st.markdown(f"**{measure['Measure_Name']}**")
                    st.code(measure['DAX_Code'], language='dax')
                    st.write(f"*Why:* {measure['Explanation']}")

        # ── Tab: Cleaned Data ──
        data_tab_idx = 4 if dax_commands else 3
        with _tabs[data_tab_idx]:
            st.dataframe(api_safe_df)
            st.download_button("Download Safe CSV", data=api_safe_df.to_csv(index=False).encode('utf-8'), file_name='safe_data.csv', mime='text/csv')

        # ── Tab: Data Profile ──
        profile_tab_idx = 5 if dax_commands else 4
        with _tabs[profile_tab_idx]:
            st.subheader("Data Profile & Distributions")
            st.dataframe(api_safe_df.describe(include='all'))

            numeric_df = api_safe_df.select_dtypes(include=[np.number])
            if not numeric_df.empty and len(numeric_df.columns) > 1:
                st.markdown("#### Numeric Correlation Heatmap")
                corr = numeric_df.corr()
                fig_corr = px.imshow(corr, text_auto=True, aspect="auto", color_continuous_scale='RdBu_r')
                st.plotly_chart(fig_corr, use_container_width=True)
